"""命令行演示：打印每个项目的推荐团队与“个人分前 N 名”对照组。

运行：python scripts/demo_match.py
使用独立的 data/demo_teamup.db，不会动 app 的正式数据库。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import seed, store  # noqa: E402
from core.matcher import MatchingEngine  # noqa: E402

DEMO_DB = ROOT / "data" / "demo_teamup.db"


def main() -> int:
    seed.seed_demo(DEMO_DB, force=True)
    students = store.list_students(DEMO_DB)
    projects = store.list_projects(DEMO_DB)
    competitions = store.list_competitions(DEMO_DB)
    engine = MatchingEngine(students, projects, competitions)

    for project in projects:
        best = engine.match_team(project, top_k=1)[0]
        baseline = engine.baseline_team(project)
        print("=" * 72)
        print(f"{project.title}（{project.ptype}，{project.team_size} 人）")
        print(f"  组合优化：{best.score:.3f}  覆盖 {best.breakdown['技能覆盖']:.0%}  "
              f"成员 {[m.name for m in best.members]}")
        print(f"  个人前 N：{baseline.score:.3f}  覆盖 {baseline.breakdown['技能覆盖']:.0%}  "
              f"成员 {[m.name for m in baseline.members]}")
        if best.missing_skills:
            print("  仍缺：" + "、".join(best.missing_skills))
        print("  解释：" + "；".join(best.reasons[:3]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
