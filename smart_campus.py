from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from statistics import mean
from typing import Iterable


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
STUDENTS_FILE = DATA_DIR / "students.csv"
COURSES_FILE = DATA_DIR / "courses.csv"
ENROLLMENTS_FILE = DATA_DIR / "enrollments.csv"
ACADEMIC_FILE = DATA_DIR / "academic_records.json"

# Keep Matplotlib cache inside the project on locked-down Windows setups.
os.environ.setdefault("MPLCONFIGDIR", str(BASE_DIR / ".matplotlib"))


@dataclass
class Student:
    student_id: str
    name: str
    department: str
    semester: int
    email: str
    phone: str


@dataclass
class Course:
    course_id: str
    course_name: str
    credits: int
    fee_per_credit: float


@dataclass
class Enrollment:
    student_id: str
    course_id: str


class SmartCampusSystem:
    def __init__(self) -> None:
        DATA_DIR.mkdir(exist_ok=True)
        REPORTS_DIR.mkdir(exist_ok=True)
        (BASE_DIR / ".matplotlib").mkdir(exist_ok=True)
        self._ensure_files()

    def _ensure_files(self) -> None:
        if not STUDENTS_FILE.exists():
            self._write_csv(STUDENTS_FILE, Student.__annotations__.keys(), [])
        if not COURSES_FILE.exists():
            self._write_csv(COURSES_FILE, Course.__annotations__.keys(), [])
        if not ENROLLMENTS_FILE.exists():
            self._write_csv(ENROLLMENTS_FILE, Enrollment.__annotations__.keys(), [])
        if not ACADEMIC_FILE.exists():
            ACADEMIC_FILE.write_text("[]", encoding="utf-8")

    @staticmethod
    def _read_csv(path: Path) -> list[dict[str, str]]:
        if not path.exists():
            return []
        with path.open("r", newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    @staticmethod
    def _write_csv(path: Path, fieldnames: Iterable[str], rows: list[dict]) -> None:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(fieldnames))
            writer.writeheader()
            writer.writerows(rows)

    def add_student(self, student: Student) -> None:
        rows = self._read_csv(STUDENTS_FILE)
        if any(row["student_id"] == student.student_id for row in rows):
            raise ValueError(f"Student ID {student.student_id} already exists.")
        rows.append(asdict(student))
        self._write_csv(STUDENTS_FILE, Student.__annotations__.keys(), rows)

    def add_course(self, course: Course) -> None:
        rows = self._read_csv(COURSES_FILE)
        if any(row["course_id"] == course.course_id for row in rows):
            raise ValueError(f"Course ID {course.course_id} already exists.")
        rows.append(asdict(course))
        self._write_csv(COURSES_FILE, Course.__annotations__.keys(), rows)

    def enroll_student(self, student_id: str, course_id: str) -> None:
        if not self.find_student(student_id):
            raise ValueError("Student not found.")
        if not self.find_course(course_id):
            raise ValueError("Course not found.")

        rows = self._read_csv(ENROLLMENTS_FILE)
        duplicate = any(
            row["student_id"] == student_id and row["course_id"] == course_id
            for row in rows
        )
        if duplicate:
            raise ValueError("Student is already enrolled in this course.")

        rows.append(asdict(Enrollment(student_id, course_id)))
        self._write_csv(ENROLLMENTS_FILE, Enrollment.__annotations__.keys(), rows)

    def add_academic_record(
        self, student_id: str, subject: str, internal_marks: float, external_marks: float
    ) -> None:
        if not self.find_student(student_id):
            raise ValueError("Student not found.")
        total = internal_marks + external_marks
        record = {
            "student_id": student_id,
            "subject": subject,
            "internal_marks": internal_marks,
            "external_marks": external_marks,
            "total": total,
            "grade": self.evaluate_grade(total),
        }
        records = self.load_academic_records()
        records.append(record)
        ACADEMIC_FILE.write_text(json.dumps(records, indent=2), encoding="utf-8")

    def load_academic_records(self) -> list[dict]:
        try:
            return json.loads(ACADEMIC_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    @staticmethod
    def evaluate_grade(total: float) -> str:
        if total >= 90:
            return "A+"
        if total >= 80:
            return "A"
        if total >= 70:
            return "B"
        if total >= 60:
            return "C"
        if total >= 50:
            return "D"
        return "F"

    def find_student(self, student_id: str) -> dict[str, str] | None:
        return next(
            (row for row in self._read_csv(STUDENTS_FILE) if row["student_id"] == student_id),
            None,
        )

    def find_course(self, course_id: str) -> dict[str, str] | None:
        return next(
            (row for row in self._read_csv(COURSES_FILE) if row["course_id"] == course_id),
            None,
        )

    def search_students(self, keyword: str) -> list[dict[str, str]]:
        keyword = keyword.lower()
        return [
            row
            for row in self._read_csv(STUDENTS_FILE)
            if keyword in row["student_id"].lower()
            or keyword in row["name"].lower()
            or keyword in row["department"].lower()
        ]

    def view_students(self) -> list[dict[str, str]]:
        return self._read_csv(STUDENTS_FILE)

    def sort_students(self, key: str = "name") -> list[dict[str, str]]:
        valid_keys = set(Student.__annotations__.keys())
        if key not in valid_keys:
            raise ValueError(f"Sort key must be one of: {', '.join(sorted(valid_keys))}")
        return sorted(self._read_csv(STUDENTS_FILE), key=lambda row: row[key])

    def calculate_fee(self, student_id: str, scholarship_percent: float = 0) -> dict[str, float]:
        enrolled_course_ids = [
            row["course_id"]
            for row in self._read_csv(ENROLLMENTS_FILE)
            if row["student_id"] == student_id
        ]
        courses = {
            row["course_id"]: row
            for row in self._read_csv(COURSES_FILE)
            if row["course_id"] in enrolled_course_ids
        }
        tuition = sum(
            int(course["credits"]) * float(course["fee_per_credit"])
            for course in courses.values()
        )
        registration_fee = 1200.0
        lab_fee = 800.0 if enrolled_course_ids else 0.0
        gross_fee = tuition + registration_fee + lab_fee
        discount = gross_fee * (scholarship_percent / 100)
        net_fee = gross_fee - discount
        return {
            "tuition": tuition,
            "registration_fee": registration_fee,
            "lab_fee": lab_fee,
            "discount": discount,
            "net_fee": net_fee,
        }

    def scan_project_directory(self, directory: Path) -> list[dict[str, str | int]]:
        files: list[dict[str, str | int]] = []
        ignored_dirs = {".matplotlib", "__pycache__"}
        try:
            for path in directory.rglob("*"):
                try:
                    if any(part in ignored_dirs for part in path.parts):
                        continue
                    if path.is_file():
                        files.append(
                            {
                                "name": path.name,
                                "extension": path.suffix or "[no extension]",
                                "size_bytes": path.stat().st_size,
                                "path": str(path),
                            }
                        )
                except PermissionError:
                    files.append(
                        {
                            "name": path.name,
                            "extension": "[permission denied]",
                            "size_bytes": 0,
                            "path": str(path),
                        }
                    )
        except (FileNotFoundError, PermissionError, OSError) as exc:
            print(f"Directory scan failed: {exc}")
        return files

    def run_performance_analytics(self) -> tuple[Path, Path]:
        try:
            import numpy as np
            import pandas as pd
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError as exc:
            raise RuntimeError(
                "NumPy, Pandas, and Matplotlib are required for analytics."
            ) from exc

        students_df = pd.read_csv(STUDENTS_FILE)
        records_df = pd.DataFrame(self.load_academic_records())
        if students_df.empty or records_df.empty:
            raise ValueError("Add student and academic records before running analytics.")

        merged = records_df.merge(students_df, on="student_id", how="left")
        summary = (
            merged.groupby(["student_id", "name", "department"], as_index=False)
            .agg(
                average_score=("total", "mean"),
                highest_score=("total", "max"),
                lowest_score=("total", "min"),
                subjects=("subject", "count"),
            )
            .sort_values("average_score", ascending=False)
        )
        summary["performance_band"] = np.select(
            [
                summary["average_score"] >= 85,
                summary["average_score"] >= 70,
                summary["average_score"] >= 50,
            ],
            ["Excellent", "Good", "Needs Practice"],
            default="At Risk",
        )

        summary_path = REPORTS_DIR / "performance_summary.csv"
        chart_path = REPORTS_DIR / "performance_chart.png"
        summary.to_csv(summary_path, index=False)

        plt.figure(figsize=(9, 5))
        plt.bar(summary["name"], summary["average_score"], color="#2f7d6d")
        plt.title("Student Performance Analytics")
        plt.xlabel("Student")
        plt.ylabel("Average Marks")
        plt.ylim(0, 100)
        plt.xticks(rotation=25, ha="right")
        plt.tight_layout()
        plt.savefig(chart_path)
        plt.close()
        return summary_path, chart_path

    def seed_sample_data(self) -> None:
        students = [
            Student("S101", "Ananya Sharma", "Information Technology", 2, "ananya@example.com", "9876543210"),
            Student("S102", "Rahul Verma", "Computer Science", 2, "rahul@example.com", "9876501234"),
            Student("S103", "Meera Nair", "Information Technology", 2, "meera@example.com", "9876512345"),
        ]
        courses = [
            Course("PY201", "Python Programming", 4, 1500),
            Course("DB202", "Database Systems", 3, 1400),
            Course("ST203", "Statistics for Analytics", 3, 1300),
        ]
        for student in students:
            try:
                self.add_student(student)
            except ValueError:
                pass
        for course in courses:
            try:
                self.add_course(course)
            except ValueError:
                pass
        for enrollment in [
            ("S101", "PY201"),
            ("S101", "ST203"),
            ("S102", "PY201"),
            ("S102", "DB202"),
            ("S103", "PY201"),
            ("S103", "DB202"),
            ("S103", "ST203"),
        ]:
            try:
                self.enroll_student(*enrollment)
            except ValueError:
                pass

        existing_records = self.load_academic_records()
        if existing_records:
            return
        for student_id, subject, internal, external in [
            ("S101", "Python Programming", 28, 61),
            ("S101", "Statistics for Analytics", 25, 55),
            ("S102", "Python Programming", 21, 48),
            ("S102", "Database Systems", 24, 51),
            ("S103", "Python Programming", 29, 65),
            ("S103", "Database Systems", 26, 58),
            ("S103", "Statistics for Analytics", 27, 60),
        ]:
            self.add_academic_record(student_id, subject, internal, external)

    def demo(self) -> None:
        self.seed_sample_data()
        print("\nSMART CAMPUS INFORMATION SYSTEM - DEMO")
        print("=" * 48)

        print("\n1. Student registration and grade evaluation")
        for student in self._read_csv(STUDENTS_FILE):
            print(f"{student['student_id']} - {student['name']} ({student['department']})")
        print("Grade for 89 marks:", self.evaluate_grade(89))

        print("\n2. Course enrollment management")
        for enrollment in self._read_csv(ENROLLMENTS_FILE):
            print(f"{enrollment['student_id']} enrolled in {enrollment['course_id']}")

        print("\n3. Student record storage and management")
        print(f"Student records stored in: {STUDENTS_FILE}")
        print(f"Academic records stored in: {ACADEMIC_FILE}")

        print("\n4. Searching and sorting student data")
        print("Search 'Information':", [row["name"] for row in self.search_students("Information")])
        print("Sorted by name:", [row["name"] for row in self.sort_students("name")])

        print("\n5. Fee calculation using functions")
        fee = self.calculate_fee("S103", scholarship_percent=10)
        print("S103 fee after 10% scholarship:", fee)

        print("\n6. File-based academic record management")
        records = self.load_academic_records()
        print(f"Loaded {len(records)} academic records.")
        print("Average total marks:", round(mean(record["total"] for record in records), 2))

        print("\n7. Directory scanning with exception handling")
        scan = self.scan_project_directory(BASE_DIR)
        print(f"Scanned {len(scan)} files in {BASE_DIR}")
        for item in scan[:5]:
            print(f"{item['extension']} - {item['name']} ({item['size_bytes']} bytes)")

        print("\n8. Student performance analytics using NumPy, Pandas, and Matplotlib")
        summary_path, chart_path = self.run_performance_analytics()
        print(f"Analytics CSV created: {summary_path}")
        print(f"Performance chart created: {chart_path}")


def ask(prompt: str) -> str:
    return input(prompt).strip()


def menu() -> None:
    system = SmartCampusSystem()
    actions = {
        "1": "Register student",
        "2": "View registered students",
        "3": "Add course",
        "4": "Enroll student",
        "5": "Add academic record",
        "6": "Search students",
        "7": "Sort students",
        "8": "Calculate fee",
        "9": "Scan project directory",
        "10": "Run analytics",
        "11": "Run complete demo",
        "0": "Exit",
    }

    while True:
        print("\nSMART CAMPUS INFORMATION SYSTEM")
        for key, label in actions.items():
            print(f"{key}. {label}")
        choice = ask("Choose an option: ")

        try:
            if choice == "1":
                system.add_student(
                    Student(
                        ask("Student ID: "),
                        ask("Name: "),
                        ask("Department: "),
                        int(ask("Semester: ")),
                        ask("Email: "),
                        ask("Phone: "),
                    )
                )
                print("Student registered successfully.")
            elif choice == "2":
                students = system.view_students()
                if not students:
                    print("No students registered yet.")
                else:
                    print("\nREGISTERED STUDENTS")
                    print("-" * 80)
                    for row in students:
                        print(
                            f"{row['student_id']} | {row['name']} | "
                            f"{row['department']} | Semester {row['semester']} | "
                            f"{row['email']} | {row['phone']}"
                        )
            elif choice == "3":
                system.add_course(
                    Course(
                        ask("Course ID: "),
                        ask("Course name: "),
                        int(ask("Credits: ")),
                        float(ask("Fee per credit: ")),
                    )
                )
                print("Course added successfully.")
            elif choice == "4":
                system.enroll_student(ask("Student ID: "), ask("Course ID: "))
                print("Enrollment completed.")
            elif choice == "5":
                system.add_academic_record(
                    ask("Student ID: "),
                    ask("Subject: "),
                    float(ask("Internal marks: ")),
                    float(ask("External marks: ")),
                )
                print("Academic record saved.")
            elif choice == "6":
                for row in system.search_students(ask("Search keyword: ")):
                    print(row)
            elif choice == "7":
                for row in system.sort_students(ask("Sort by field: ")):
                    print(row)
            elif choice == "8":
                result = system.calculate_fee(
                    ask("Student ID: "), float(ask("Scholarship percentage: "))
                )
                print(result)
            elif choice == "9":
                path_text = ask("Directory path (blank for project folder): ")
                directory = Path(path_text) if path_text else BASE_DIR
                for item in system.scan_project_directory(directory):
                    print(item)
            elif choice == "10":
                summary_path, chart_path = system.run_performance_analytics()
                print(f"Created {summary_path}")
                print(f"Created {chart_path}")
            elif choice == "11":
                system.demo()
            elif choice == "0":
                print("Goodbye.")
                break
            else:
                print("Invalid choice.")
        except ValueError as exc:
            print(f"Input error: {exc}")
        except RuntimeError as exc:
            print(f"Runtime error: {exc}")


if __name__ == "__main__":
    menu()
