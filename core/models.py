"""数据模型：学生、项目、竞赛、组队结果。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Student:
    id: int | None
    name: str
    major: str
    grade: str
    skills: list[str] = field(default_factory=list)
    skill_level: int = 3
    interests: list[str] = field(default_factory=list)
    experience: str = ""
    hours: int = 8
    availability: list[str] = field(default_factory=list)
    roles: list[str] = field(default_factory=list)
    contact: str = ""


@dataclass
class Project:
    id: int | None
    title: str
    ptype: str
    description: str
    core_skills: list[str]
    bonus_skills: list[str]
    roles: list[str]
    team_size: int
    hours: int
    deadline: str
    competition_id: str | None = None
    creator: str = ""
    created_at: str = ""


@dataclass
class Competition:
    id: str
    name: str
    category: str
    intro: str
    timeline: list[dict]
    knowledge: list[str]
    books: list[dict]


@dataclass
class TeamResult:
    members: list[Student]
    score: float
    breakdown: dict[str, float]
    covered_skills: list[str]
    missing_skills: list[str]
    covered_roles: list[str]
    common_slots: list[str]
    reasons: list[str]
    valid: bool = True
