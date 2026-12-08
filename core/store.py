"""SQLite 存储：学生、项目、竞赛、组队结果。"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from .models import Competition, Project, Student

ROOT = Path(__file__).resolve().parents[1]
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = ROOT
DB_PATH = Path(os.environ.get("TEAMUP_DB", str(BASE_DIR / "data" / "teamup.db")))

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    major TEXT NOT NULL,
    grade TEXT NOT NULL,
    skills TEXT NOT NULL,
    skill_level INTEGER NOT NULL DEFAULT 3,
    interests TEXT NOT NULL,
    experience TEXT NOT NULL DEFAULT '',
    hours INTEGER NOT NULL DEFAULT 8,
    availability TEXT NOT NULL,
    roles TEXT NOT NULL,
    contact TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    ptype TEXT NOT NULL,
    description TEXT NOT NULL,
    core_skills TEXT NOT NULL,
    bonus_skills TEXT NOT NULL,
    roles TEXT NOT NULL,
    team_size INTEGER NOT NULL,
    hours INTEGER NOT NULL,
    deadline TEXT NOT NULL,
    competition_id TEXT,
    creator TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS competitions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    intro TEXT NOT NULL,
    timeline TEXT NOT NULL,
    knowledge TEXT NOT NULL,
    books TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    score REAL NOT NULL,
    team_json TEXT NOT NULL,
    breakdown_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(project_id, student_id)
);
"""


@contextmanager
def connect(path: str | Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db(path: str | Path = DB_PATH) -> None:
    with connect(path) as connection:
        connection.executescript(SCHEMA)


def reset_db(path: str | Path = DB_PATH) -> None:
    path = Path(path)
    if path.exists():
        path.unlink()
    init_db(path)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _load_list(raw: str) -> list:
    try:
        value = json.loads(raw)
        return value if isinstance(value, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


def add_student(student: Student, path: str | Path = DB_PATH) -> int:
    init_db(path)
    with connect(path) as connection:
        cursor = connection.execute(
            "INSERT INTO students(name, major, grade, skills, skill_level, interests, "
            "experience, hours, availability, roles, contact, created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                student.name, student.major, student.grade,
                json.dumps(student.skills, ensure_ascii=False), student.skill_level,
                json.dumps(student.interests, ensure_ascii=False), student.experience,
                student.hours, json.dumps(student.availability, ensure_ascii=False),
                json.dumps(student.roles, ensure_ascii=False), student.contact, _now(),
            ),
        )
        return int(cursor.lastrowid)


def update_student(student: Student, path: str | Path = DB_PATH) -> None:
    if student.id is None:
        raise ValueError("更新学生需要 id")
    with connect(path) as connection:
        connection.execute(
            "UPDATE students SET name=?, major=?, grade=?, skills=?, skill_level=?, "
            "interests=?, experience=?, hours=?, availability=?, roles=?, contact=? "
            "WHERE id=?",
            (
                student.name, student.major, student.grade,
                json.dumps(student.skills, ensure_ascii=False), student.skill_level,
                json.dumps(student.interests, ensure_ascii=False), student.experience,
                student.hours, json.dumps(student.availability, ensure_ascii=False),
                json.dumps(student.roles, ensure_ascii=False), student.contact,
                student.id,
            ),
        )


def list_students(path: str | Path = DB_PATH) -> list[Student]:
    init_db(path)
    with connect(path) as connection:
        rows = connection.execute("SELECT * FROM students ORDER BY id").fetchall()
    return [
        Student(
            id=row["id"], name=row["name"], major=row["major"], grade=row["grade"],
            skills=_load_list(row["skills"]), skill_level=row["skill_level"],
            interests=_load_list(row["interests"]), experience=row["experience"],
            hours=row["hours"], availability=_load_list(row["availability"]),
            roles=_load_list(row["roles"]), contact=row["contact"],
        )
        for row in rows
    ]


def add_project(project: Project, path: str | Path = DB_PATH) -> int:
    init_db(path)
    with connect(path) as connection:
        cursor = connection.execute(
            "INSERT INTO projects(title, ptype, description, core_skills, bonus_skills, "
            "roles, team_size, hours, deadline, competition_id, creator, created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                project.title, project.ptype, project.description,
                json.dumps(project.core_skills, ensure_ascii=False),
                json.dumps(project.bonus_skills, ensure_ascii=False),
                json.dumps(project.roles, ensure_ascii=False),
                project.team_size, project.hours, project.deadline,
                project.competition_id, project.creator, _now(),
            ),
        )
        return int(cursor.lastrowid)


def list_projects(path: str | Path = DB_PATH) -> list[Project]:
    init_db(path)
    with connect(path) as connection:
        rows = connection.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
    return [
        Project(
            id=row["id"], title=row["title"], ptype=row["ptype"],
            description=row["description"],
            core_skills=_load_list(row["core_skills"]),
            bonus_skills=_load_list(row["bonus_skills"]),
            roles=_load_list(row["roles"]), team_size=row["team_size"],
            hours=row["hours"], deadline=row["deadline"],
            competition_id=row["competition_id"], creator=row["creator"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def add_competition(competition: Competition, path: str | Path = DB_PATH) -> None:
    init_db(path)
    with connect(path) as connection:
        connection.execute(
            "INSERT OR REPLACE INTO competitions(id, name, category, intro, timeline, "
            "knowledge, books) VALUES(?,?,?,?,?,?,?)",
            (
                competition.id, competition.name, competition.category,
                competition.intro,
                json.dumps(competition.timeline, ensure_ascii=False),
                json.dumps(competition.knowledge, ensure_ascii=False),
                json.dumps(competition.books, ensure_ascii=False),
            ),
        )


def list_competitions(path: str | Path = DB_PATH) -> list[Competition]:
    init_db(path)
    with connect(path) as connection:
        rows = connection.execute("SELECT * FROM competitions ORDER BY name").fetchall()
    return [
        Competition(
            id=row["id"], name=row["name"], category=row["category"],
            intro=row["intro"],
            timeline=json.loads(row["timeline"]),
            knowledge=_load_list(row["knowledge"]),
            books=_load_list(row["books"]),
        )
        for row in rows
    ]


def join_project(project_id: int, student_id: int,
                 path: str | Path = DB_PATH) -> bool:
    """加入项目；重复加入返回 False。"""
    init_db(path)
    with connect(path) as connection:
        cursor = connection.execute(
            "INSERT OR IGNORE INTO applications(project_id, student_id, created_at) "
            "VALUES(?,?,?)",
            (int(project_id), int(student_id), _now()),
        )
        return cursor.rowcount > 0


def leave_project(project_id: int, student_id: int,
                  path: str | Path = DB_PATH) -> bool:
    """退出项目；没加入过返回 False。"""
    init_db(path)
    with connect(path) as connection:
        cursor = connection.execute(
            "DELETE FROM applications WHERE project_id=? AND student_id=?",
            (int(project_id), int(student_id)),
        )
        return cursor.rowcount > 0


def list_applications(path: str | Path = DB_PATH) -> list[dict]:
    init_db(path)
    with connect(path) as connection:
        rows = connection.execute(
            "SELECT project_id, student_id, created_at FROM applications ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


def save_match(project_id: int, result, path: str | Path = DB_PATH) -> int:
    init_db(path)
    team = [
        {
            "id": member.id, "name": member.name, "major": member.major,
            "roles": member.roles, "skills": member.skills,
        }
        for member in result.members
    ]
    with connect(path) as connection:
        cursor = connection.execute(
            "INSERT INTO matches(project_id, score, team_json, breakdown_json, created_at) "
            "VALUES(?,?,?,?,?)",
            (
                project_id, result.score,
                json.dumps(team, ensure_ascii=False),
                json.dumps(result.breakdown, ensure_ascii=False),
                _now(),
            ),
        )
        return int(cursor.lastrowid)


def counts(path: str | Path = DB_PATH) -> dict[str, int]:
    init_db(path)
    with connect(path) as connection:
        return {
            "students": connection.execute("SELECT COUNT(*) FROM students").fetchone()[0],
            "projects": connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
            "competitions": connection.execute("SELECT COUNT(*) FROM competitions").fetchone()[0],
            "applications": connection.execute("SELECT COUNT(*) FROM applications").fetchone()[0],
        }
