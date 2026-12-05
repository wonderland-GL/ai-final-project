"""匹配引擎：语义相似度 + 技能覆盖 + 组合优化。

核心不是“找最像项目的人”，而是从候选池里枚举团队组合，
用团队覆盖率、角色完整度、时间匹配、互补性一起打分。
"""

from __future__ import annotations

from itertools import combinations
from statistics import mean

from .models import Competition, Project, Student, TeamResult
from .text import TfidfIndex, normalize, normalize_skill, tokenize


def student_document(student: Student) -> str:
    return " ".join([
        student.name, student.major, student.grade,
        " ".join(student.skills), " ".join(student.interests),
        " ".join(student.roles), student.experience,
    ])


def project_document(project: Project, competition: Competition | None = None) -> str:
    parts = [
        project.title, project.ptype, project.description,
        " ".join(project.core_skills), " ".join(project.bonus_skills),
        " ".join(project.roles),
    ]
    if competition:
        parts.extend([
            competition.name, competition.intro,
            " ".join(competition.knowledge),
            " ".join(book.get("title", "") for book in competition.books),
        ])
    return " ".join(parts)


def requirements(project: Project) -> dict[str, float]:
    """核心技能权重 1.0，加分技能 0.5；核心覆盖加分。"""
    result: dict[str, float] = {}
    for skill in project.bonus_skills:
        result[normalize_skill(skill)] = 0.5
    for skill in project.core_skills:
        result[normalize_skill(skill)] = 1.0
    return result


class MatchingEngine:
    def __init__(self, students: list[Student], projects: list[Project],
                 competitions: list[Competition],
                 preferred_ids: set[int] | None = None):
        self.students = list(students)
        self.projects = list(projects)
        self.competitions = {item.id: item for item in competitions}
        self.preferred_ids = set(preferred_ids or [])

        documents = [student_document(item) for item in self.students]
        documents += [
            project_document(item, self.competitions.get(item.competition_id or ""))
            for item in self.projects
        ]
        self.index = TfidfIndex([tokenize(text) for text in documents])
        self.student_vectors = {
            item.id: self.index.vectors[index]
            for index, item in enumerate(self.students)
        }
        offset = len(self.students)
        self.project_vectors = {
            item.id: self.index.vectors[offset + index]
            for index, item in enumerate(self.projects)
        }

    # ---------------------------------------------------------------- 个人分
    def skill_coverage(self, student: Student, required: dict[str, float]) -> float:
        total = sum(required.values()) or 1.0
        skills = {normalize_skill(item) for item in student.skills}
        covered = sum(weight for skill, weight in required.items() if skill in skills)
        return covered / total

    def interest_score(self, student: Student, project: Project) -> float:
        interests = {normalize(item) for item in student.interests}
        if not interests:
            return 0.0
        keywords = {normalize_skill(item) for item in project.core_skills + project.bonus_skills}
        keywords |= set(tokenize(project.title))
        hits = len(interests & keywords)
        return min(1.0, hits / max(1, min(3, len(interests))))

    def role_score(self, student: Student, project: Project) -> float:
        if not project.roles:
            return 1.0
        have = {normalize_skill(item) for item in student.roles}
        need = {normalize_skill(item) for item in project.roles}
        return len(have & need) / len(need)

    def score_student(self, student: Student, project: Project) -> dict:
        required = requirements(project)
        semantic = self.index.cosine(
            self.student_vectors.get(student.id, {}),
            self.project_vectors.get(project.id, {}),
        )
        skill = self.skill_coverage(student, required)
        interest = self.interest_score(student, project)
        hours = min(1.0, student.hours / max(1, project.hours))
        role = self.role_score(student, project)
        score = 0.35 * semantic + 0.30 * skill + 0.10 * interest + 0.15 * hours + 0.10 * role
        if student.id in self.preferred_ids:
            score += 0.05  # 已主动加入项目的人，给一点优先权
        score = min(1.0, score)
        return {
            "student": student,
            "score": score,
            "semantic": semantic,
            "skill": skill,
            "interest": interest,
            "hours": hours,
            "role": role,
        }

    def candidate_scores(self, project: Project) -> list[dict]:
        return sorted(
            (self.score_student(item, project) for item in self.students),
            key=lambda item: item["score"],
            reverse=True,
        )

    # ---------------------------------------------------------------- 团队分
    def _candidate_pool(self, project: Project, ranked: list[dict],
                        size: int = 22) -> list[Student]:
        pool: dict[int, Student] = {}
        for item in ranked[:8]:
            pool[item["student"].id] = item["student"]

        # 每个核心技能至少放一个最擅长的人，避免“都很像但缺关键技能”
        for skill in project.core_skills:
            skill_key = normalize_skill(skill)
            best = max(
                ranked,
                key=lambda item: 1.0 if skill_key in {
                    normalize_skill(s) for s in item["student"].skills
                } else 0.0,
            )
            pool[best["student"].id] = best["student"]

        # 每个角色放两个代表，避免团队里没人能承担论文/运营等角色
        for role in project.roles:
            role_key = normalize_skill(role)
            role_candidates = [
                item for item in ranked
                if role_key in {normalize_skill(r) for r in item["student"].roles}
            ]
            for item in role_candidates[:2]:
                pool[item["student"].id] = item["student"]

        ordered = sorted(pool.values(), key=lambda s: -(
            next((item["score"] for item in ranked if item["student"].id == s.id), 0.0)
        ))
        return ordered[:size]

    def _team_score(self, team: list[Student], project: Project,
                    ranked_by_id: dict[int, dict]) -> dict:
        required = requirements(project)
        total_weight = sum(required.values()) or 1.0

        covered = {
            skill for skill, _weight in required.items()
            if any(skill in {normalize_skill(s) for s in member.skills} for member in team)
        }
        coverage = sum(required[skill] for skill in covered) / total_weight

        covered_roles = {
            role for role in {normalize_skill(r) for r in project.roles}
            if any(role in {normalize_skill(r) for r in member.roles} for member in team)
        }
        role_coverage = len(covered_roles) / max(1, len(project.roles))
        hours_fit = min(1.0, min(member.hours for member in team) / max(1, project.hours))

        required_roles = {normalize_skill(r) for r in project.roles}
        contributors = 0
        for member in team:
            skills = {normalize_skill(s) for s in member.skills}
            roles = {normalize_skill(r) for r in member.roles}
            if (skills & set(required)) or (roles & required_roles):
                contributors += 1
        contribution = contributors / len(team)

        common = set(team[0].availability)
        for member in team[1:]:
            common &= set(member.availability)
        time_fit = min(1.0, len(common) / 3.0)

        average_individual = mean(ranked_by_id[member.id]["score"] for member in team)
        pairwise = []
        for left, right in combinations(team, 2):
            pairwise.append(self.index.cosine(
                self.student_vectors.get(left.id, {}),
                self.student_vectors.get(right.id, {}),
            ))
        diversity = 1.0 - (mean(pairwise) if pairwise else 0.0)

        score = (
            0.42 * coverage
            + 0.18 * average_individual
            + 0.14 * role_coverage
            + 0.10 * hours_fit
            + 0.09 * time_fit
            + 0.04 * contribution
            + 0.03 * diversity
        )

        return {
            "score": score,
            "breakdown": {
                "技能覆盖": coverage,
                "个人均分": average_individual,
                "角色完整": role_coverage,
                "时间投入": hours_fit,
                "共同空闲": time_fit,
                "成员贡献": contribution,
                "团队互补": diversity,
            },
            "covered_skills": sorted(covered),
            "missing_skills": sorted(set(required) - covered),
            "covered_roles": sorted(covered_roles),
            "common_slots": sorted(common),
            "valid": coverage >= 0.5 and contribution >= 1.0,
        }

    def baseline_team(self, project: Project) -> TeamResult:
        """对照组：直接取个人分前 N 名，不做团队组合。"""
        ranked = self.candidate_scores(project)
        ranked_by_id = {item["student"].id: item for item in ranked}
        team = [item["student"] for item in ranked[:project.team_size]]
        evaluated = self._team_score(team, project, ranked_by_id)
        reasons = ["直接取个人分前 N 名，没有考虑团队组合"]
        if evaluated["missing_skills"]:
            reasons.append("缺：" + "、".join(evaluated["missing_skills"]))
        return TeamResult(
            members=sorted(team, key=lambda m: -ranked_by_id[m.id]["score"]),
            score=evaluated["score"],
            breakdown=evaluated["breakdown"],
            covered_skills=evaluated["covered_skills"],
            missing_skills=evaluated["missing_skills"],
            covered_roles=evaluated["covered_roles"],
            common_slots=evaluated["common_slots"],
            reasons=reasons,
            valid=evaluated["valid"],
        )

    def match_team(self, project: Project, top_k: int = 3) -> list[TeamResult]:
        ranked = self.candidate_scores(project)
        pool = self._candidate_pool(project, ranked)
        ranked_by_id = {item["student"].id: item for item in ranked}

        results: list[TeamResult] = []
        for team_tuple in combinations(pool, min(project.team_size, len(pool))):
            team = list(team_tuple)
            evaluated = self._team_score(team, project, ranked_by_id)
            reasons = []
            for member in team:
                own = {
                    skill for skill in evaluated["covered_skills"]
                    if skill in {normalize_skill(s) for s in member.skills}
                }
                if own:
                    reasons.append(f"{member.name} 覆盖 {'、'.join(sorted(own))}")
            if evaluated["common_slots"]:
                reasons.append("共同空闲：" + "、".join(evaluated["common_slots"][:4]))
            if evaluated["missing_skills"]:
                reasons.append("仍缺：" + "、".join(evaluated["missing_skills"]))
            reasons.append(
                f"团队互补度 {evaluated['breakdown']['团队互补']:.2f}，"
                "不是简单找最相似的人"
            )
            results.append(TeamResult(
                members=sorted(team, key=lambda m: -ranked_by_id[m.id]["score"]),
                score=evaluated["score"],
                breakdown=evaluated["breakdown"],
                covered_skills=evaluated["covered_skills"],
                missing_skills=evaluated["missing_skills"],
                covered_roles=evaluated["covered_roles"],
                common_slots=evaluated["common_slots"],
                reasons=reasons,
                valid=evaluated["valid"],
            ))

        results.sort(key=lambda item: (not item.valid, -item.score))
        if not any(item.valid for item in results) and results:
            results[0].reasons.append("提示：没有组合能覆盖一半以上核心技能，建议拆分项目或放宽条件")
        return results[:top_k]
