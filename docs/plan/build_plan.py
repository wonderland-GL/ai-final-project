"""生成“组队吧”产品介绍与四周计划（DOCX）。

运行：python docs/plan/build_plan.py
输出：docs/plan/项目介绍与计划.docx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = Path(__file__).resolve().parent / "项目介绍与计划.docx"

BODY = "宋体"
HEAD = "黑体"
LATIN = "Times New Roman"


def set_run(run, size=9.5, bold=False, chinese=BODY, color=None):
    run.font.name = LATIN
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:eastAsia"), chinese)
    rfonts.set(qn("w:ascii"), LATIN)
    rfonts.set(qn("w:hAnsi"), LATIN)


def para(doc, text="", size=9.5, bold=False, indent=False, align=None,
         before=0, after=2, line=1.05, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Cm(0.67)
    if align is not None:
        p.alignment = align
    set_run(p.add_run(text), size=size, bold=bold, color=color)
    return p


def heading(doc, text, before=6):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    set_run(p.add_run(text), size=11, bold=True, chinese=HEAD, color=(0x1F, 0x3A, 0x5F))


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def table_borders(table, color="C9D3E0", size=4):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tblpr.append(borders)


def cell_margins(table, top=20, bottom=20, left=55, right=55):
    tblpr = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tblpr.append(margins)


def add_table(doc, headers, rows, widths, size=8.5, zebra=True):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)
    table_borders(table)
    cell_margins(table)

    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.width = Cm(widths[index])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        set_run(p.add_run(str(header)), size=size, bold=True, chinese=HEAD)
        shade(cell, "E8EEF7")

    header_trpr = table.rows[0]._tr.get_or_add_trPr()
    header_trpr.append(OxmlElement("w:tblHeader"))

    for row_index, values in enumerate(rows):
        row = table.add_row()
        for index, value in enumerate(values):
            cell = row.cells[index]
            cell.width = Cm(widths[index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if index == 0 else WD_ALIGN_PARAGRAPH.LEFT
            set_run(p.add_run(str(value)), size=size)
            if zebra and row_index % 2 == 1:
                shade(cell, "F7F9FC")

    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
    return table


def build() -> None:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.6)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = LATIN
    normal.font.size = Pt(9.5)
    normal.paragraph_format.space_after = Pt(2)
    normal.paragraph_format.line_spacing = 1.05

    # 标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    set_run(p.add_run("组队吧 · 产品介绍与四周计划"), size=17, bold=True,
            chinese=HEAD, color=(0x14, 0x2B, 0x47))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    set_run(p.add_run("AI 创意孵化 × 团队级人才匹配"), size=10.5, bold=True, chinese=HEAD)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    set_run(p.add_run(
        "2 人小组｜更新：第 1 周｜仓库：github.com/wonderland-GL/ai-final-project"
    ), size=8, color=(0x66, 0x66, 0x66))

    para(doc,
         "给组员的话：第 1 周的 MVP 已经能跑（6 个页面、12 名学生、5 个项目、6 个竞赛、"
         "10 个测试）。这周先按真实使用路径体验一遍，再决定第 2 周调什么；不要先改算法。",
         size=9, color=(0x55, 0x55, 0x55), after=3)

    # 一、产品是什么
    heading(doc, "一、产品是什么", before=2)
    para(doc,
         "一句话：学生填能力、兴趣、经历和空闲时间，项目发起人发项目，"
         "系统从团队整体出发，给出可解释的组队方案。", bold=True, indent=True)
    para(doc,
         "目标用户是想参加科研、竞赛或创意项目、但缺队友的本科生，以及需要快速搭班子的项目发起人。"
         "现在的组队主要靠熟人、群聊和“谁看起来厉害”：技能不透明、时间对不上、团队同质化，"
         "最后常常是几个相似的人做同一件事，缺的岗位一直缺。")
    para(doc,
         "产品的差异不是“推荐最像项目的人”，而是把组队当成组合优化：先按语义和技能筛候选，"
         "再枚举团队组合，按技能覆盖、角色完整、时间投入、共同空闲和互补性打分，"
         "输出 3 套方案，并明确“谁补了什么、还缺什么”。")
    para(doc,
         "AI 用在两处：一是把项目描述、竞赛知识和学生经历做成可比较的语义向量；"
         "二是把“为什么是这套”翻译成人能读懂的解释。所有打分可复现，不靠模型拍脑袋。")

    # 二、功能一览
    heading(doc, "二、功能一览")
    add_table(
        doc,
        ["功能", "输入", "输出"],
        [
            ["① 学生档案", "技能、熟练度、兴趣、项目经历、每周小时、空闲时段、偏好角色",
             "可被检索和匹配的能力画像"],
            ["② 项目发布", "标题、类型、简介、核心/加分技能、角色、人数、截止日期",
             "在招项目卡片，可一键去组队"],
            ["③ 竞赛资料库", "内置 6 个竞赛", "简介、时间节点、所需知识、推荐书籍"],
            ["④ 智能组队", "项目 + 学生池", "候选个人分、3 套团队方案、缺口、保存方案"],
            ["⑤ 数据看板", "学生与项目数据", "技能供给、项目需求、人数统计"],
        ],
        widths=[3.2, 8.4, 5.4],
    )

    # 三、第 1 周 MVP
    heading(doc, "三、第 1 周 MVP（已完成，可运行）")
    add_table(
        doc,
        ["项目", "状态"],
        [
            ["应用", "Streamlit 6 个页面：首页 / 学生档案 / 发布项目 / 智能组队 / 竞赛资料库 / 数据概览"],
            ["演示数据", "12 名学生、5 个项目、6 个竞赛；首次启动自动写入，侧边栏可重置"],
            ["匹配算法", "TF-IDF 语义 + 技能覆盖 + 团队组合枚举；输出覆盖率、互补度、缺口"],
            ["数据存储", "SQLite（data/teamup.db，已 gitignore）；方案可保存"],
            ["测试", "10 个核心测试：语义、存储、个人分、团队覆盖、非相似性"],
            ["运行", "pip install -r requirements.txt + streamlit run app.py"],
        ],
        widths=[3.0, 14.0],
    )
    para(doc,
         "验收标准：全新环境一条命令启动；不联网也能演示；换一台电脑能跑；"
         "演示数据一键载入；至少 3 张截图（首页、档案、组队结果）。",
         size=8.5, bold=True, color=(0x99, 0x33, 0x33))

    # 四、四周时间表
    heading(doc, "四、四周时间表（到 1 月 6 日）")
    add_table(
        doc,
        ["周次 / 截止", "目标", "交付物", "验收标准"],
        [
            ["第 1 周\n（第 14 周）", "可运行 MVP：档案、项目、竞赛库、基础组队",
             "可运行 App、3 张截图、3–3.5 页周报",
             "一条命令启动；演示数据可载入；组队结果可解释"],
            ["第 2 周\n（第 15 周）", "团队优化 v2：权重、缺口、真实用户试用",
             "3.5 页周报、20 名学生/10 个项目、试用记录",
             "至少 3 个真实同学走完流程；能说出为什么选/不选"],
            ["第 3 周\n（第 16 周）", "竞赛库扩充、数据看板、部署与导出",
             "4 页周报、部署截图、5 条测试用例",
             "断网可运行；第二台电脑部署成功"],
            ["第 4 周\n（第 17 周）", "PPT 初稿 + 3–5 分钟录屏 + 最终测试",
             "PPT v1、演示视频、最终版代码",
             "每页一个观点；视频 3–5 分钟；数字与程序一致"],
        ],
        widths=[2.8, 6.4, 4.6, 3.2],
    )
    para(doc,
         "第 18 周（1 月 6 日 24:00）：学习通提交 PPT、源码、视频；1 月 7 日课堂交流。",
         size=8.5, bold=True, color=(0x99, 0x33, 0x33))

    # 五、周报要求
    heading(doc, "五、三份周报的要求（不变）")
    add_table(
        doc,
        ["周次", "页数", "内容要点", "截图配额"],
        [
            ["第 1 周", "3–3.5 页",
             "背景/用户/功能/架构；MVP 跑通截图；AI 对话；记录方式",
             "4 张"],
            ["第 2 周", "3.5 页",
             "上周压缩成半页；优化与试用；AI 调 Bug；纠正 AI 幻觉；数据结构",
             "4 张"],
            ["第 3 周", "4 页",
             "前两周压缩成 1 页；本地部署；防幻觉策略；测试用例；项目心得",
             "4 张"],
        ],
        widths=[2.2, 1.8, 9.6, 3.4],
    )
    para(doc,
         "红线：三份周报滚动累加，但排版绝不能超过 4 页；每周新增截图不超过 4 张，超了删旧内容。",
         size=8.5, color=(0x99, 0x33, 0x33), bold=True)

    # 六、提交红线
    heading(doc, "六、提交红线")
    for text in (
        "• 源码不含数据库、模型权重和真实用户数据（data/、models/ 已 gitignore）。",
        "• 周报滚动累加，但最终不超过 4 页。",
        "• 项目介绍视频 3–5 分钟，展示本地运行和主要功能。",
        "• 1 月 6 日 24:00 前在学习通提交 PPT、源码、视频。",
        "• PPT 里的数字必须和程序输出一致，不能有 AI 幻觉。",
        "• 换一台电脑、断网也能跑通，才算“本地成功运行”。",
    ):
        para(doc, text, size=8.5, after=1)

    # 七、风险
    heading(doc, "七、主要风险与应对")
    add_table(
        doc,
        ["风险", "应对"],
        [
            ["第 1 周功能铺太大", "已收敛为 6 个页面 + 3 个核心功能；第 2 周只做优化，不加新模块"],
            ["匹配像“相似推荐”", "展示团队覆盖率、互补度、缺口；不展示个人排行榜当结果"],
            ["演示数据太少、显得假", "第 2 周扩到 20 名学生/10 个项目，并找 3 个真实同学试用"],
            ["周报超过 4 页", "截图缩到 7–8cm；删旧内容；表格并排；先排版再写正文"],
            ["第二台电脑部署失败", "第 3 周提前试；requirements 固定版本；准备离线包"],
        ],
        widths=[5.2, 11.8],
    )

    # 八、下一步
    heading(doc, "八、第 2 周先做四件事")
    for index, text in enumerate((
        "找 3 个真实同学，各走一遍“建档案 → 选项目 → 看方案”，记录原话。",
        "对比“个人分前 N 名”和“团队组合”的结果，写出一页差异分析。",
        "把学生扩到 20 人、项目扩到 10 个，补竞赛资料到 8–10 个。",
        "根据试用反馈调权重（技能覆盖 vs 时间 vs 互补），并补第 2 周周报。",
    ), 1):
        para(doc, f"{index}. {text}", size=9, after=2)

    # 保存
    zoom = doc.settings.element.find(qn("w:zoom"))
    if zoom is not None:
        for attr in list(zoom.attrib):
            del zoom.attrib[attr]
        zoom.set(qn("w:percent"), "100")

    doc.save(OUT)
    print(f"docx: {OUT}")


if __name__ == "__main__":
    build()
