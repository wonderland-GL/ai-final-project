"""核心逻辑测试：存储、语义、组队优化。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import seed, store  # noqa: E402
from core.matcher import MatchingEngine, requirements  # noqa: E402
from core.models import Student  # noqa: E402
from core.text import TfidfIndex, normalize_skill, tokenize  # noqa: E402

DB = ROOT / "data" / "_test_teamup.db"


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if DB.exists():
            DB.unlink()
        seed.seed_demo(DB, force=True)
        cls.students = store.list_students(DB)
        cls.projects = store.list_projects(DB)
        cls.competitions = store.list_competitions(DB)
        cls.engine = MatchingEngine(cls.students, cls.projects, cls.competitions)
        cls.math_project = next(p for p in cls.projects if "数学建模" in p.title)
        cls.secondhand_project = next(p for p in cls.projects if "二手" in p.title)
        cls.canteen_project = next(p for p in cls.projects if "食堂" in p.title)

    @classmethod
    def tearDownClass(cls):
        if DB.exists():
            DB.unlink()


class TestText(unittest.TestCase):
    def test_tokenize_chinese_bigrams(self):
        tokens = tokenize("校园二手循环")
        self.assertIn("校园", tokens)
        self.assertIn("二手", tokens)

    def test_skill_alias(self):
        self.assertEqual(normalize_skill("ML"), "机器学习")
        self.assertEqual(normalize_skill("前端开发"), "前端")

    def test_tfidf_similarity(self):
        index = TfidfIndex([
            tokenize("数学建模 竞赛 论文"),
            tokenize("数学建模 Python 论文"),
            tokenize("前端 设计 小程序"),
        ])
        first = index.cosine(index.vectors[0], index.vectors[1])
        second = index.cosine(index.vectors[0], index.vectors[2])
        self.assertGreater(first, second)


class TestStore(Base):
    def test_seed_counts(self):
        counts = store.counts(DB)
        self.assertGreaterEqual(counts["students"], 12)
        self.assertEqual(counts["projects"], 5)
        self.assertEqual(counts["competitions"], 6)

    def test_add_and_update_student(self):
        student = Student(None, "测试同学", "计算机", "大一", ["Python"], 3,
                          ["竞赛"], "", 6, ["周一晚"], ["算法"])
        student_id = store.add_student(student, DB)
        self.assertGreater(student_id, 0)
        student.id = student_id
        student.hours = 12
        store.update_student(student, DB)
        loaded = [item for item in store.list_students(DB) if item.id == student_id][0]
        self.assertEqual(loaded.hours, 12)

        project = store.list_projects(DB)[0]
        self.assertTrue(store.join_project(project.id, student_id, DB))
        self.assertFalse(store.join_project(project.id, student_id, DB))
        applications = store.list_applications(DB)
        self.assertTrue(any(
            item["project_id"] == project.id and item["student_id"] == student_id
            for item in applications
        ))
        self.assertTrue(store.leave_project(project.id, student_id, DB))
        self.assertFalse(store.leave_project(project.id, student_id, DB))


class TestMatcher(Base):
    def test_requirements_weights(self):
        project = self.math_project
        required = requirements(project)
        self.assertEqual(required["数学建模"], 1.0)
        self.assertEqual(required["统计分析"], 0.5)

    def test_candidate_scores(self):
        project = self.math_project
        ranked = self.engine.candidate_scores(project)
        self.assertEqual(len(ranked), 12)
        self.assertGreaterEqual(ranked[0]["score"], ranked[-1]["score"])

    def test_team_covers_core_skills(self):
        project = self.math_project
        teams = self.engine.match_team(project, top_k=3)
        self.assertEqual(len(teams), 3)
        best = teams[0]
        self.assertEqual(len(best.members), 3)
        self.assertGreaterEqual(best.breakdown["技能覆盖"], 0.6)
        self.assertGreater(best.score, 0.45)
        self.assertTrue(best.reasons)

    def test_team_not_just_similar_people(self):
        project = self.secondhand_project
        teams = self.engine.match_team(project, top_k=3)
        best = teams[0]
        names = {member.name for member in best.members}
        self.assertGreaterEqual(len(names), 4)
        majors = {member.major for member in best.members}
        self.assertGreaterEqual(len(majors), 2)

    def test_team_result_fields(self):
        project = self.canteen_project
        best = self.engine.match_team(project, top_k=1)[0]
        self.assertIn("技能覆盖", best.breakdown)
        self.assertIn("团队互补", best.breakdown)
        self.assertTrue(best.covered_skills)

        baseline = self.engine.baseline_team(project)
        self.assertEqual(len(baseline.members), project.team_size)
        self.assertTrue(baseline.reasons)


if __name__ == "__main__":
    unittest.main(verbosity=2)
