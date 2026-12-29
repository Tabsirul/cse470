"""Put starter data into the database.

Run it from the backend folder, with the virtual environment active:

    python seed.py          adds the course list and a grade rule
    python seed.py --demo   also adds a demo admin, tutor and student (on your own computer only)

It is safe to run again: it never creates the same thing twice.
"""

import sys
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.database import SessionLocal, engine
from app.models.course import Course
from app.models.syllabus import Syllabus
from app.models.study_spot import StudySpot
from app.models.prerequisite import Prerequisite
from app.models.tutor_course import TutorCourse
from app.models.tutor_profile import TutorProfile
from app.models.user import User
from app.services.auth_service import hash_password

COURSES = [
    ("CSE101", "Introduction to Computer Science"),
    ("CSE110", "Programming Language I"),
    ("CSE111", "Programming Language II"),
    ("CSE161", "Computer Programming"),
    ("CSE220", "Data Structures"),
    ("CSE221", "Algorithms"),
    ("CSE230", "Discrete Mathematics"),
    ("CSE250", "Circuits and Electronics"),
    ("CSE251", "Electronic Devices and Circuits"),
    ("CSE260", "Digital Logic Design"),
    ("CSE320", "Data Communications"),
    ("CSE321", "Operating System"),
    ("CSE330", "Numerical Methods"),
    ("CSE331", "Automata and Computability"),
    ("CSE340", "Computer Architecture"),
    ("CSE341", "Microprocessors"),
    ("CSE350", "Digital Electronics and Pulse Techniques"),
    ("CSE360", "Computer Interfacing"),
    ("CSE370", "Database Systems"),
    ("CSE391", "Programming for the Internet"),
    ("CSE400", "Final Year Design Project"),
    ("CSE419", "Programming Languages and Competitive Programming"),
    ("CSE420", "Compiler Design"),
    ("CSE421", "Computer Networks"),
    ("CSE422", "Artificial Intelligence"),
    ("CSE423", "Computer Graphics"),
    ("CSE424", "Pattern Recognition"),
    ("CSE425", "Neural Networks"),
    ("CSE426", "Advanced Algorithms"),
    ("CSE427", "Machine Learning"),
    ("CSE428", "Image Processing"),
    ("CSE431", "Natural Language Processing"),
    ("CSE437", "Data Science"),
    ("CSE440", "Natural Language Processing II"),
    ("CSE443", "Bioinformatics I"),
    ("CSE446", "Blockchain and Cryptocurrencies"),
    ("CSE447", "Cryptography and Cryptanalysis"),
    ("CSE449", "Parallel, Distributed, and High Performance Computing"),
    ("CSE460", "VLSI Design"),
    ("CSE461", "Introduction to Robotics"),
    ("CSE470", "Software Engineering"),
    ("CSE471", "System Analysis and Design"),
    ("CSE472", "Human Computer Interface"),
    ("CSE490", "Special Topics in Computer Science"),
    ("CSE491", "Independent Study"),
]


# course code -> lowest grade a tutor needs to teach it
GRADE_RULES = {"CSE470": "B", "CSE220": "B+"}
SYLLABI = [
    (
        "CSE470",
        "Software process models, agile and scrum, requirements engineering, UML diagrams",
        "Use case modelling, class diagrams, project proposal",
        "Git and GitHub, unit testing, REST API with FastAPI",
    ),
]
CAMPUS_LAT = 23.78
CAMPUS_LNG = 90.41

# name, kind, description, opening hours, rooms total, rooms free, degrees north, degrees east
# (0.001 degrees is about 110 metres). All of this is sample data.
STUDY_SPOTS = [
    ("Library Group Study Rooms", "library_room", "Rooms for groups of 3 to 6.", "8:00 - 20:00", 6, 2, 0.0008, -0.0012),
    ("Library Private Study Pods", "library_room", "Quiet pods for one person.", "8:00 - 20:00", 4, 0, 0.0006, -0.0009),
    ("Block A Study Zone", "study_zone", "Open tables near the classrooms.", "7:30 - 21:00", 0, 0, 0.0010, 0.0006),
    ("Courtyard Study Corner", "study_zone", "Outdoor benches with shade.", "7:00 - 18:00", 0, 0, 0.0000, 0.0000),
    ("Campus Coffee Corner", "coffee_shop", "Coffee and snacks, fast wifi.", "9:00 - 19:00", 0, 0, -0.0006, 0.0010),
    ("Food Court Cafe", "coffee_shop", "Tea, coffee and light meals.", "8:00 - 20:00", 0, 0, -0.0010, 0.0004),
]

DEMO_PASSWORD = "password123"
DEMO_USERS = [
    ("Demo Admin", "admin@example.com", "admin"),
    ("Demo Tutor", "tutor@example.com", "tutor"),
    ("Demo Student", "student@example.com", "student"),
]


def is_local_database(url: str) -> bool:
    """Demo accounts have a known password, so only allow them on your own computer."""
    return make_url(url).host in (None, "", "localhost", "127.0.0.1", "::1")


def seed_courses(db) -> None:
    for code, title in COURSES:
        if db.scalar(select(Course).where(Course.code == code)) is None:
            db.add(Course(code=code, title=title))
            print(f"  added course {code}")
    db.commit()

    for code, min_grade in GRADE_RULES.items():
        course = db.scalar(select(Course).where(Course.code == code))
        if db.scalar(select(Prerequisite).where(Prerequisite.course_id == course.id)) is None:
            db.add(Prerequisite(course_id=course.id, min_grade=min_grade))
            print(f"  added rule: {code} needs at least {min_grade}")
    db.commit()

def seed_syllabi(db) -> None:
    for code, midterm, assignments, labs in SYLLABI:
        course = db.scalar(select(Course).where(Course.code == code))
        if course is None:
            continue
        if db.scalar(select(Syllabus).where(Syllabus.course_id == course.id)) is None:
            db.add(
                Syllabus(
                    course_id=course.id,
                    midterm_topics=midterm,
                    assignment_modules=assignments,
                    lab_requirements=labs,
                )
            )
            print(f"  added syllabus for {code}")
    db.commit()

def seed_study_spots(db) -> None:
    for name, kind, description, hours, total, free, north, east in STUDY_SPOTS:
        if db.scalar(select(StudySpot).where(StudySpot.name == name)) is None:
            db.add(
                StudySpot(
                    name=name,
                    kind=kind,
                    description=description,
                    opening_hours=hours,
                    rooms_total=total,
                    rooms_free=free,
                    latitude=round(CAMPUS_LAT + north, 6),
                    longitude=round(CAMPUS_LNG + east, 6),
                )
            )
            print(f"  added study spot {name}")
    db.commit()

def seed_demo(db) -> None:
    users = {}
    for name, email, role in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(name=name, email=email, password_hash=hash_password(DEMO_PASSWORD), role=role)
            db.add(user)
            db.commit()
            print(f"  added {role} {email}")
        users[role] = user

    course = db.scalar(select(Course).where(Course.code == "CSE470"))
    tutor, admin = users["tutor"], users["admin"]

    if db.scalar(select(TutorProfile).where(TutorProfile.user_id == tutor.id)) is None:
        db.add(TutorProfile(user_id=tutor.id, hourly_rate=300, bio="Demo tutor for CSE470."))
        print("  added the demo tutor's profile (300 taka per hour)")

    if db.scalar(
        select(TutorCourse).where(TutorCourse.tutor_id == tutor.id, TutorCourse.course_id == course.id)
    ) is None:
        db.add(
            TutorCourse(
                tutor_id=tutor.id,
                course_id=course.id,
                claimed_grade="A",
                status="approved",
                reason="Demo data",
                reviewed_by_id=admin.id,
                reviewed_at=datetime.now(),
            )
        )
        print("  approved the demo tutor for CSE470 with grade A")
    db.commit()


def main() -> None:
    demo = "--demo" in sys.argv
    if demo and not is_local_database(str(engine.url)):
        print("Refusing to add demo accounts: this database is not on your own computer.")
        sys.exit(1)

    with SessionLocal() as db:
        print("Courses and grade rules:")
        seed_courses(db)
        print("Syllabi:")
        seed_syllabi(db)
        print("Study spots:")
        seed_study_spots(db)
        if demo:
            print("Demo accounts:")
            seed_demo(db)
            print(f"\nLog in with the password '{DEMO_PASSWORD}' for:")
            for _, email, role in DEMO_USERS:
                print(f"  {role:8} {email}")
    print("\nDone.")


if __name__ == "__main__":
    main()