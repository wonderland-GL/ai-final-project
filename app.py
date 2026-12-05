"""AI 创意孵化与人才匹配平台（校园创新项目组队）。

第一周 MVP：
- 学生档案：技能、兴趣、经历、空闲时间
- 项目发布：科研 / 竞赛 / 创意
- 竞赛资料库：简介、时间、所需知识、推荐书籍
- 智能组队：语义匹配 + 团队级组合优化 + 缺口解释
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from core import seed, store  # noqa: E402
from core.matcher import MatchingEngine  # noqa: E402
from core.models import Project, Student  # noqa: E402
from core.text import normalize_skill  # noqa: E402

st.set_page_config(page_title="组队吧 · 校园创新项目", page_icon="🧩", layout="wide")

store.init_db()
seed.seed_demo()

PAGES = ["首页", "学生档案", "发布项目", "智能组队", "竞赛资料库", "数据概览"]


def go_match(project_id: int) -> None:
    st.session_state["page"] = "智能组队"
    st.session_state["match_project_id"] = project_id


def project_options(projects: list[Project]) -> dict[str, Project]:
    return {f"{item.title}（{item.ptype}）": item for item in projects}


# ---------------------------------------------------------------- 侧边栏
st.sidebar.title("🧩 组队吧")
st.sidebar.caption("AI 创意孵化 × 人才匹配")

if "page" not in st.session_state:
    st.session_state["page"] = PAGES[0]

page = st.sidebar.radio("导航", PAGES, key="page")

with st.sidebar.expander("演示数据"):
    st.caption("12 名学生、5 个项目、6 个竞赛。重置会清空你新增的数据。")
    if st.button("重置演示数据", use_container_width=True):
        seed.seed_demo(force=True)
        st.session_state.pop("match_results", None)
        st.session_state.pop("match_project_id", None)
        st.toast("已重置演示数据")
        st.rerun()

st.sidebar.divider()
st.sidebar.caption("第一周 MVP：档案 → 项目 → 智能组队 → 竞赛资料")

# ---------------------------------------------------------------- 首页
if page == "首页":
    counts = store.counts()
    st.title("把“找队友”变成一道团队组合题")
    st.caption("不是推荐最相似的人，而是从团队整体出发，补齐技能、角色和时间。")

    col_a, col_b, col_c, col_d = st.columns(4)
    col_a.metric("学生档案", counts["students"])
    col_b.metric("在招项目", counts["projects"])
    col_c.metric("竞赛资料", counts["competitions"])
    col_d.metric("匹配方式", "组合优化")

    st.markdown("### 三步开始")
    step_a, step_b, step_c = st.columns(3)
    with step_a:
        st.markdown("**① 填档案**")
        st.write("技能、兴趣、项目经历、每周可投入时间、空闲时段。")
    with step_b:
        st.markdown("**② 发项目**")
        st.write("科研、竞赛或创意项目；写清核心技能、角色和人数。")
    with step_c:
        st.markdown("**③ 生成团队**")
        st.write("系统枚举组合，按技能覆盖、角色完整、时间匹配和互补性打分。")

    st.markdown("### 正在招人的项目")
    projects = store.list_projects()
    for item in projects:
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.markdown(f"**{item.title}** · `{item.ptype}`")
                st.caption(item.description)
                st.write(
                    f"核心技能：{'、'.join(item.core_skills)}　"
                    f"需要角色：{'、'.join(item.roles)}　"
                    f"人数：{item.team_size}　每周：{item.hours}h"
                )
            with right:
                st.button("去组队", key=f"home_go_{item.id}",
                          on_click=go_match, args=(item.id,), use_container_width=True)

# ---------------------------------------------------------------- 学生档案
elif page == "学生档案":
    st.title("学生档案")
    st.caption("技能、兴趣、经历、时间——这四项决定了你能被怎么匹配。")

    students = store.list_students()
    options = [0] + [item.id for item in students]
    selected = st.selectbox(
        "选择已有档案，或新建",
        options,
        format_func=lambda value: "＋ 新建档案" if value == 0 else next(
            item.name for item in students if item.id == value
        ),
    )
    existing = next((item for item in students if item.id == selected), None)

    with st.form(f"profile_form_{selected}"):
        col1, col2, col3 = st.columns(3)
        name = col1.text_input("姓名", value=existing.name if existing else "")
        major = col2.text_input("专业", value=existing.major if existing else "")
        grade = col3.selectbox(
            "年级", ["大一", "大二", "大三", "大四", "研究生"],
            index=["大一", "大二", "大三", "大四", "研究生"].index(existing.grade)
            if existing and existing.grade in ["大一", "大二", "大三", "大四", "研究生"] else 1,
        )

        skills = st.multiselect("技能（可多选）", seed.SKILLS,
                                default=existing.skills if existing else [])
        level = st.slider("整体熟练度", 1, 5, existing.skill_level if existing else 3)
        interests = st.multiselect("兴趣方向", seed.INTERESTS,
                                   default=existing.interests if existing else [])
        experience = st.text_area(
            "项目经历（做过什么、负责什么、结果如何）",
            value=existing.experience if existing else "",
            height=100,
        )

        col4, col5 = st.columns(2)
        hours = col4.slider("每周可投入小时", 2, 20, existing.hours if existing else 8)
        availability = col5.multiselect("空闲时段", seed.AVAILABILITY,
                                        default=existing.availability if existing else [])
        roles = st.multiselect("偏好的团队角色", seed.ROLES,
                               default=existing.roles if existing else [])
        contact = st.text_input("联系方式（可留空）", value=existing.contact if existing else "")

        submitted = st.form_submit_button("保存档案", type="primary")
        if submitted:
            if not name.strip() or not major.strip():
                st.error("姓名和专业不能为空。")
            elif not skills:
                st.error("至少选一个技能。")
            else:
                student = Student(
                    id=existing.id if existing else None,
                    name=name.strip(), major=major.strip(), grade=grade,
                    skills=skills, skill_level=level, interests=interests,
                    experience=experience.strip(), hours=hours,
                    availability=availability, roles=roles, contact=contact.strip(),
                )
                if existing:
                    store.update_student(student)
                else:
                    store.add_student(student)
                st.toast("档案已保存")
                st.rerun()

    st.divider()
    st.markdown("### 现有档案")
    st.dataframe(
        [
            {
                "姓名": item.name, "专业": item.major, "年级": item.grade,
                "技能": "、".join(item.skills), "兴趣": "、".join(item.interests),
                "每周小时": item.hours, "角色": "、".join(item.roles),
            }
            for item in store.list_students()
        ],
        use_container_width=True, hide_index=True,
    )

# ---------------------------------------------------------------- 发布项目
elif page == "发布项目":
    st.title("发布项目")
    st.caption("写清“缺什么”，系统才知道该补谁。")

    competitions = store.list_competitions()
    comp_map = {item.id: item for item in competitions}

    with st.form("project_form"):
        col1, col2, col3 = st.columns([2, 1, 1])
        title = col1.text_input("项目标题")
        ptype = col2.selectbox("类型", ["科研", "竞赛", "创意"])
        team_size = col3.slider("团队人数", 2, 6, 4)

        description = st.text_area("项目简介（做什么、做到什么程度、为什么有意思）", height=110)
        col4, col5 = st.columns(2)
        core_skills = col4.multiselect("核心技能（缺了做不成）", seed.SKILLS)
        bonus_skills = col5.multiselect("加分技能（有更好）", seed.SKILLS)
        roles = st.multiselect("需要的角色", seed.ROLES)

        col6, col7, col8 = st.columns(3)
        hours = col6.slider("每周需要投入小时", 2, 20, 8)
        deadline = col7.text_input("截止日期（YYYY-MM-DD）", value="2026-01-31")
        competition_label = col8.selectbox(
            "关联竞赛（可选）",
            ["不关联"] + [item.name for item in competitions],
        )
        creator = st.text_input("发起人", value="")

        submitted = st.form_submit_button("发布项目", type="primary")
        if submitted:
            if not title.strip() or not description.strip():
                st.error("标题和简介不能为空。")
            elif not core_skills:
                st.error("至少选一个核心技能。")
            else:
                competition_id = None
                if competition_label != "不关联":
                    competition_id = next(
                        item.id for item in competitions if item.name == competition_label
                    )
                store.add_project(Project(
                    id=None, title=title.strip(), ptype=ptype,
                    description=description.strip(), core_skills=core_skills,
                    bonus_skills=[item for item in bonus_skills if item not in core_skills],
                    roles=roles, team_size=team_size, hours=hours,
                    deadline=deadline.strip(), competition_id=competition_id,
                    creator=creator.strip(),
                ))
                st.toast("项目已发布")
                st.rerun()

    st.divider()
    st.markdown("### 在招项目")
    for item in store.list_projects():
        with st.expander(f"{item.title} · {item.ptype} · {item.team_size} 人"):
            st.write(item.description)
            st.write(f"核心技能：{'、'.join(item.core_skills) or '—'}")
            st.write(f"加分技能：{'、'.join(item.bonus_skills) or '—'}")
            st.write(f"角色：{'、'.join(item.roles) or '—'}　每周：{item.hours}h　截止：{item.deadline}")
            if item.competition_id and item.competition_id in comp_map:
                competition = comp_map[item.competition_id]
                st.info(f"关联竞赛：{competition.name}｜{competition.intro}")
            st.button("为这个项目组队", key=f"post_go_{item.id}",
                      on_click=go_match, args=(item.id,))

# ---------------------------------------------------------------- 智能组队
elif page == "智能组队":
    st.title("智能组队")
    st.caption("先按个人匹配筛候选，再枚举团队组合：技能覆盖 42%、个人均分 20%、角色 14%、时间 19%、互补 5%。")

    projects = store.list_projects()
    if not projects:
        st.info("还没有项目，先去“发布项目”。")
        st.stop()

    option_map = project_options(projects)
    labels = list(option_map)
    default_id = st.session_state.get("match_project_id")
    default_index = next(
        (index for index, label in enumerate(labels) if option_map[label].id == default_id), 0
    )
    label = st.selectbox("选择项目", labels, index=default_index)
    project = option_map[label]

    competitions = {item.id: item for item in store.list_competitions()}
    competition = competitions.get(project.competition_id or "")

    left, right = st.columns([2, 1])
    with left:
        st.markdown(f"**{project.title}** · `{project.ptype}`")
        st.write(project.description)
        st.write(
            f"核心：{'、'.join(project.core_skills)}　"
            f"加分：{'、'.join(project.bonus_skills) or '—'}　"
            f"角色：{'、'.join(project.roles) or '—'}"
        )
    with right:
        st.metric("需要人数", project.team_size)
        st.metric("每周投入", f"{project.hours}h")
        st.metric("截止", project.deadline)

    if competition:
        with st.expander(f"关联竞赛：{competition.name}"):
            st.write(competition.intro)
            st.write("所需知识：" + "、".join(competition.knowledge))
            st.write("推荐书籍：" + "、".join(book["title"] for book in competition.books))

    if st.button("生成团队方案", type="primary"):
        students = store.list_students()
        preferred = {
            item["student_id"]
            for item in store.list_applications()
            if item["project_id"] == project.id
        }
        engine = MatchingEngine(students, projects, list(competitions.values()),
                                preferred_ids=preferred)
        candidates = engine.candidate_scores(project)
        teams = engine.match_team(project, top_k=3)
        baseline = engine.baseline_team(project)
        st.session_state["match_results"] = {
            "project_id": project.id,
            "candidates": candidates[:10],
            "teams": teams,
            "baseline": baseline,
        }

    state = st.session_state.get("match_results")
    if not state or state["project_id"] != project.id:
        st.info("点“生成团队方案”，系统会给出 3 套组合并解释每套的取舍。")
    else:
        st.markdown("### 候选池（个人分前 10）")
        st.dataframe(
            [
                {
                    "姓名": item["student"].name,
                    "专业": item["student"].major,
                    "个人分": round(item["score"], 3),
                    "语义": round(item["semantic"], 3),
                    "技能": round(item["skill"], 3),
                    "兴趣": round(item["interest"], 3),
                    "时间": round(item["hours"], 3),
                    "角色": round(item["role"], 3),
                }
                for item in state["candidates"]
            ],
            use_container_width=True, hide_index=True,
        )

        st.markdown("### 推荐团队")
        st.caption("每套方案都按“团队整体”打分；个人分最高的几个人不一定是最优组合。")

        baseline = state.get("baseline")
        best = state["teams"][0] if state["teams"] else None
        if baseline and best:
            with st.container(border=True):
                st.markdown("#### 为什么不是“个人分前 N 名”？")
                st.dataframe(
                    [
                        {
                            "方案": "直接取个人分前 N 名",
                            "团队分": round(baseline.score, 3),
                            "技能覆盖": f"{baseline.breakdown['技能覆盖']:.0%}",
                            "角色完整": f"{baseline.breakdown['角色完整']:.0%}",
                            "成员贡献": f"{baseline.breakdown['成员贡献']:.0%}",
                            "缺失技能": "、".join(baseline.missing_skills) or "无",
                        },
                        {
                            "方案": "组合优化（推荐）",
                            "团队分": round(best.score, 3),
                            "技能覆盖": f"{best.breakdown['技能覆盖']:.0%}",
                            "角色完整": f"{best.breakdown['角色完整']:.0%}",
                            "成员贡献": f"{best.breakdown['成员贡献']:.0%}",
                            "缺失技能": "、".join(best.missing_skills) or "无",
                        },
                    ],
                    use_container_width=True, hide_index=True,
                )
                if best.breakdown["技能覆盖"] > baseline.breakdown["技能覆盖"]:
                    st.success("组合优化用更完整的技能覆盖，换掉了“个人分高但不补位”的人。")
                else:
                    st.info("这套项目里两种方式覆盖相同，但组合优化仍然保证了角色和时间匹配。")

        for index, team in enumerate(state["teams"], 1):
            with st.container(border=True):
                head_left, head_right = st.columns([3, 1])
                head_left.markdown(
                    f"#### 方案 {index}｜综合得分 {team.score:.3f}"
                    + ("" if team.valid else "（核心技能覆盖不足）")
                )
                head_right.metric("技能覆盖", f"{team.breakdown['技能覆盖']:.0%}")

                st.dataframe(
                    [
                        {
                            "姓名": member.name,
                            "专业": member.major,
                            "角色": "、".join(member.roles) or "—",
                            "覆盖技能": "、".join(
                                skill for skill in team.covered_skills
                                if normalize_skill(skill) in {
                                    normalize_skill(s) for s in member.skills
                                }
                            ) or "—",
                            "每周小时": member.hours,
                        }
                        for member in team.members
                    ],
                    use_container_width=True, hide_index=True,
                )

                col_a, col_b = st.columns(2)
                with col_a:
                    for name, value in team.breakdown.items():
                        st.progress(min(1.0, max(0.0, value)), text=f"{name}　{value:.0%}")
                with col_b:
                    if team.common_slots:
                        st.write("**共同空闲**：" + "、".join(team.common_slots))
                    else:
                        st.write("**共同空闲**：没有完全重合，需要再约")
                    if team.missing_skills:
                        st.warning("仍缺：" + "、".join(team.missing_skills))
                    else:
                        st.success("核心技能已覆盖")
                    st.write("**为什么是这套**")
                    for reason in team.reasons:
                        st.write("· " + reason)

                if st.button("保存这个方案", key=f"save_team_{project.id}_{index}"):
                    store.save_match(project.id, team)
                    st.toast("方案已保存")

# ---------------------------------------------------------------- 竞赛资料库
elif page == "竞赛资料库":
    st.title("竞赛资料库")
    st.caption("项目发起前先看：这个比赛比什么、什么时候、要补什么知识、读什么书。")

    competitions = store.list_competitions()
    if not competitions:
        st.info("暂无竞赛资料。")
        st.stop()

    selected_name = st.selectbox("选择竞赛", [item.name for item in competitions])
    competition = next(item for item in competitions if item.name == selected_name)

    st.markdown(f"## {competition.name}")
    st.caption(competition.category)
    st.write(competition.intro)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("### 时间节点")
        st.dataframe(
            [{"阶段": item["stage"], "时间": item["time"]} for item in competition.timeline],
            use_container_width=True, hide_index=True,
        )
    with col2:
        st.markdown("### 需要的专业知识")
        st.write("、".join(competition.knowledge))
        st.markdown("### 推荐阅读")
        st.dataframe(
            [
                {"书名": book["title"], "作者": book["author"], "为什么读": book["why"]}
                for book in competition.books
            ],
            use_container_width=True, hide_index=True,
        )

    st.divider()
    st.markdown("### 全部竞赛")
    for item in competitions:
        with st.expander(f"{item.name} · {item.category}"):
            st.write(item.intro)
            st.write("时间：" + "；".join(f"{step['stage']} {step['time']}" for step in item.timeline))
            st.write("知识：" + "、".join(item.knowledge))
            st.write("书籍：" + "、".join(book["title"] for book in item.books))

# ---------------------------------------------------------------- 数据概览
elif page == "数据概览":
    st.title("数据概览")
    counts = store.counts()
    col1, col2, col3 = st.columns(3)
    col1.metric("学生", counts["students"])
    col2.metric("项目", counts["projects"])
    col3.metric("竞赛", counts["competitions"])

    students = store.list_students()
    projects = store.list_projects()

    st.markdown("### 技能供给")
    skill_counter = Counter(skill for student in students for skill in student.skills)
    st.dataframe(
        [{"技能": skill, "人数": count} for skill, count in skill_counter.most_common(15)],
        use_container_width=True, hide_index=True,
    )

    st.markdown("### 项目需求")
    demand = Counter(skill for project in projects for skill in project.core_skills)
    st.dataframe(
        [{"核心技能": skill, "项目数": count} for skill, count in demand.most_common(15)],
        use_container_width=True, hide_index=True,
    )

    st.caption(f"本地数据库：{store.DB_PATH}（已在 .gitignore 中排除）")
