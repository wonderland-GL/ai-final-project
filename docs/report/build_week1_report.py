"""生成《组队吧》第一周周报 DOCX。"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
OUT = BASE / "第一周周报_组队吧.docx"

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
NAVY = RGBColor(0x1F, 0x38, 0x64)


def set_run_font(run, size=10.5, bold=None, color=None, italic=None,
                 ascii_font="Times New Roman", east_font="宋体"):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), east_font)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)


def set_style_font(style, size, bold=False, color=INK,
                   ascii_font="Times New Roman", east_font="宋体"):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), east_font)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)


def set_paragraph_spacing(p_format, before=0, after=2, line=1.3):
    p_format.space_before = Pt(before)
    p_format.space_after = Pt(after)
    p_format.line_spacing = line


def add_bottom_border(paragraph, color="CBD5E1", size=6):
    p_pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    p_pr.append(borders)


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=50, start=75, bottom=50, end=75):
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tc_pr.append(mar)


def set_table_borders(table, color="CBD5E1", size=4):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.append(borders)


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def add_page_field(paragraph, field):
    run = paragraph.add_run()
    run.font.size = Pt(8.2)
    run.font.color.rgb = MUTED
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = field
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)


def add_cover_meta(doc):
    p = doc.add_paragraph(style="Meta")
    p.add_run("项目：AI 创意孵化与人才匹配　｜　周次：第 14 周　｜　本周范围：寻找组队、发布项目")
    p2 = doc.add_paragraph(style="Meta")
    p2.add_run("姓名：____________　　学号：____________　　日期：2026 年 12 月 ____ 日")


def add_callout(doc, label, text, fill="EAF2FF", border="BFDBFE"):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Cm(16.2)
    cell = table.cell(0, 0)
    cell.width = Cm(16.2)
    shade_cell(cell, fill)
    set_cell_margins(cell, 100, 140, 100, 140)
    set_table_borders(table, border, 6)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(label + "｜")
    set_run_font(r, 9.5, True, BLUE, east_font="微软雅黑")
    r2 = p.add_run(text)
    set_run_font(r2, 9.5, False, INK)
    doc.add_paragraph(style="TinyGap")


def add_table(doc, caption, headers, rows, widths, header_fill="D9E2F3"):
    cap = doc.add_paragraph(style="TableCaption")
    cap.add_run(caption)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
    set_table_borders(table)
    header_row = table.rows[0]
    prevent_row_split(header_row)
    set_repeat_header(header_row)
    for index, header in enumerate(headers):
        cell = header_row.cells[index]
        cell.width = Cm(widths[index])
        shade_cell(cell, header_fill)
        set_cell_margins(cell)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(header)
        set_run_font(r, 9.2, True, NAVY)
    for row_values in rows:
        row = table.add_row()
        prevent_row_split(row)
        for index, value in enumerate(row_values):
            cell = row.cells[index]
            cell.width = Cm(widths[index])
            set_cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(value)
            set_run_font(r, 8.6, False, INK)
    doc.add_paragraph(style="TinyGap")


def add_body(doc, text, style="Report Body"):
    p = doc.add_paragraph(style=style)
    p.add_run(text)


def add_bullet(doc, text):
    p = doc.add_paragraph(style="Report Bullet")
    p.add_run(text)


def add_dialogue(doc, speaker, text):
    p = doc.add_paragraph(style="Dialogue")
    r = p.add_run(speaker + "：")
    set_run_font(r, 10.0, True, BLUE, east_font="微软雅黑")
    r2 = p.add_run(text)
    set_run_font(r2, 10.0, False, INK)


def add_figure(doc, filename, caption, width=7.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ASSETS / filename), width=Cm(width))
    cap = doc.add_paragraph(style="Report Caption")
    cap.add_run(caption)


def build():
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)

    styles = doc.styles
    normal = styles["Normal"]
    set_style_font(normal, 10.2, False, INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(2)
    normal.paragraph_format.line_spacing = 1.3

    body_style = styles.add_style("Report Body", WD_STYLE_TYPE.PARAGRAPH)
    body_style.base_style = normal
    body_style.paragraph_format.first_line_indent = Cm(0.74)
    body_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_paragraph_spacing(body_style.paragraph_format)

    no_indent = styles.add_style("No Indent", WD_STYLE_TYPE.PARAGRAPH)
    no_indent.base_style = normal
    no_indent.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_paragraph_spacing(no_indent.paragraph_format)

    dialogue = styles.add_style("Dialogue", WD_STYLE_TYPE.PARAGRAPH)
    dialogue.base_style = normal
    dialogue.paragraph_format.left_indent = Cm(0.55)
    dialogue.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_paragraph_spacing(dialogue.paragraph_format, 0, 2, 1.3)

    bullet = styles.add_style("Report Bullet", WD_STYLE_TYPE.PARAGRAPH)
    bullet.base_style = normal
    bullet.paragraph_format.left_indent = Cm(0.85)
    bullet.paragraph_format.first_line_indent = Cm(-0.38)
    bullet.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_paragraph_spacing(bullet.paragraph_format, 0, 2, 1.3)

    tiny = styles.add_style("TinyGap", WD_STYLE_TYPE.PARAGRAPH)
    tiny.base_style = normal
    tiny.paragraph_format.space_before = Pt(0)
    tiny.paragraph_format.space_after = Pt(0)
    tiny.paragraph_format.line_spacing = 1.0
    tiny.font.size = Pt(2)

    heading1 = styles["Heading 1"]
    set_style_font(heading1, 13.5, True, NAVY, east_font="微软雅黑")
    heading1.paragraph_format.space_before = Pt(9)
    heading1.paragraph_format.space_after = Pt(3)
    heading1.paragraph_format.keep_with_next = True

    heading2 = styles["Heading 2"]
    set_style_font(heading2, 11, True, BLUE, east_font="微软雅黑")
    heading2.paragraph_format.space_before = Pt(5)
    heading2.paragraph_format.space_after = Pt(1)
    heading2.paragraph_format.keep_with_next = True

    title_style = styles.add_style("Report Title", WD_STYLE_TYPE.PARAGRAPH)
    title_style.base_style = normal
    title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_style.paragraph_format.space_before = Pt(4)
    title_style.paragraph_format.space_after = Pt(2)
    set_style_font(title_style, 19, True, NAVY, east_font="微软雅黑")

    subtitle = styles.add_style("Report Subtitle", WD_STYLE_TYPE.PARAGRAPH)
    subtitle.base_style = normal
    subtitle.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_before = Pt(0)
    subtitle.paragraph_format.space_after = Pt(8)
    set_style_font(subtitle, 10.5, False, MUTED, east_font="微软雅黑")

    meta = styles.add_style("Meta", WD_STYLE_TYPE.PARAGRAPH)
    meta.base_style = normal
    meta.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.paragraph_format.space_before = Pt(0)
    meta.paragraph_format.space_after = Pt(1)
    set_style_font(meta, 9, False, MUTED)

    caption = styles.add_style("Report Caption", WD_STYLE_TYPE.PARAGRAPH)
    caption.base_style = normal
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(0)
    caption.paragraph_format.space_after = Pt(6)
    set_style_font(caption, 8.8, False, MUTED, east_font="微软雅黑")

    table_caption = styles.add_style("TableCaption", WD_STYLE_TYPE.PARAGRAPH)
    table_caption.base_style = normal
    table_caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    table_caption.paragraph_format.space_before = Pt(4)
    table_caption.paragraph_format.space_after = Pt(2)
    table_caption.paragraph_format.keep_with_next = True
    set_style_font(table_caption, 8.8, False, MUTED, east_font="微软雅黑")

    # 页眉页脚
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = hp.add_run("组队吧 · 第一周开发报告")
    set_run_font(r, 8.2, False, MUTED, east_font="微软雅黑")
    r2 = hp.add_run("　｜　第 14 周")
    set_run_font(r2, 8.2, False, MUTED, east_font="微软雅黑")
    add_bottom_border(hp)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 ")
    set_run_font(r, 8.2, False, MUTED)
    add_page_field(fp, "PAGE")
    r = fp.add_run(" 页 / 共 ")
    set_run_font(r, 8.2, False, MUTED)
    add_page_field(fp, "NUMPAGES")
    r = fp.add_run(" 页")
    set_run_font(r, 8.2, False, MUTED)

    # 标题
    p = doc.add_paragraph(style="Report Title")
    p.add_run("校园创新项目组队平台「组队吧」")
    p = doc.add_paragraph(style="Report Subtitle")
    p.add_run("第一周开发报告：从一条校园墙招募帖，到可运行的组队 MVP")
    add_cover_meta(doc)
    p = doc.add_paragraph(style="No Indent")
    add_bottom_border(p, "CBD5E1", 8)

    add_callout(
        doc, "本周摘要",
        "只做两个功能：发布项目、寻找组队。发起人写清“缺什么、每周多少时间”，学生看完项目决定加入或退出；"
        "匹配只作为寻找组队的一部分。"
    )

    doc.add_heading("一、创意构思来源", level=1)
    doc.add_heading("1. 一条校园墙帖子", level=2)
    add_body(doc,
             "周一晚上，我在学校校园墙“镜月湖畔”看到一条招募帖：发帖人想做一个校园二手循环小程序，"
             "缺前端、后端和内容，要求每周至少 8 小时，周三晚能线下讨论。帖子下面很快有二十多条回复，"
             "但真正能对上角色的不多：有人说“我会 Python”，有人问“还缺人吗”，也有人直接发简历。"
             "发帖人反复解释：“我们不是缺写代码的，是缺一个能长期做内容的人。”")
    add_body(doc,
             "第二天我又翻了几个帖子，发现同样的场景反复出现：发起人不知道缺谁，学生不知道要投多少时间。"
             "“发帖—加好友—聊两句—不合适”成了常态。")

    # 帖子还原
    post = doc.add_table(rows=1, cols=1)
    post.alignment = WD_TABLE_ALIGNMENT.CENTER
    post.autofit = False
    post.columns[0].width = Cm(15.2)
    cell = post.cell(0, 0)
    cell.width = Cm(15.2)
    shade_cell(cell, "F8FAFC")
    set_cell_margins(cell, 90, 130, 90, 130)
    set_table_borders(post, "E2E8F0", 4)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("校园墙帖子（文字还原）")
    set_run_font(r, 9.0, True, MUTED, east_font="微软雅黑")
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(1)
    r = p2.add_run("【组队】校园二手循环小程序")
    set_run_font(r, 9.5, True, INK)
    p3 = cell.add_paragraph()
    p3.paragraph_format.space_after = Pt(1)
    r = p3.add_run("缺：前端 1 人、后端 1 人、内容 1 人；每周至少 8 小时，周三晚能线下讨论，能坚持四周。")
    set_run_font(r, 9.2, False, INK)
    p4 = cell.add_paragraph()
    p4.paragraph_format.space_after = Pt(0)
    r = p4.add_run("（为保护隐私，文字有删改）")
    set_run_font(r, 8.5, False, MUTED, italic=True)
    doc.add_paragraph(style="TinyGap")

    doc.add_heading("2. 从“找相似的人”到“组合一个团队”", level=2)
    add_body(doc,
             "现有校园组队大多按“同专业、同技能、同兴趣”推荐，结果往往是几个都会 Python 的人凑在一起，"
             "缺设计、缺内容、缺路演。真正缺的不是“最像项目的人”，而是“能补位的人”。")
    add_body(doc, "于是我把问题改成：给定一个项目所需的技能、角色和每周时间，能不能从候选人里组合出一支覆盖最完整的团队？这带来三个产品判断：")
    add_bullet(doc, "• 项目必须结构化：核心技能、加分技能、角色、人数、每周时间、截止日期；")
    add_bullet(doc, "• 学生必须能表达投入：每周小时、空闲时段、偏好角色；")
    add_bullet(doc, "• 结果必须可解释：谁补了什么、还缺什么、为什么不是个人分前几名。")

    doc.add_heading("3. 一段需求对话（情境还原，非逐字记录）", level=2)
    add_dialogue(doc, "我", "我在镜月湖畔看到一条组队帖，下面几十条回复，发帖人还是没凑齐人。")
    add_dialogue(doc, "AI", "那第一周不要做“人才库”，先做两个动作：把项目缺什么写清楚，把项目要多少时间摆出来。")
    add_dialogue(doc, "我", "先做“发布项目”和“寻找组队”，匹配藏在寻找组队里面。")
    add_dialogue(doc, "AI", "同意，第一周只验收这两个入口。")

    doc.add_heading("二、制作过程", level=1)
    doc.add_heading("1. 先做减法：第一周只留两个入口", level=2)
    add_body(doc,
             "我先给 AI 一段自然语言描述，让它拆页面和数据表；第一版拆得太全，出现了档案、竞赛库、看板等一堆页面。"
             "我随后做减法：第一周只保留两个功能，其他只作为支撑字段。")
    add_dialogue(doc, "我", "我先给你一段文字，你帮我拆页面和数据表。")
    add_dialogue(doc, "AI", "可以，但先定第一周不做什么。")
    add_dialogue(doc, "我", "不做聊天、权限、登录，先本地单机，把闭环跑通。")

    add_table(
        doc,
        "表 1  第一周两个功能的验收标准",
        ["功能", "关键输入", "输出与验收"],
        [
            ("发布项目",
             "标题、类型、简介、核心技能、加分技能、角色、人数、每周时间、截止日期",
             "项目卡片进入“寻找组队”；必填校验；核心技能至少 1 个；卡片直接显示每周时间"),
            ("寻找组队",
             "当前学生、全部在招项目、加入/退出",
             "项目列表；3 套团队方案；覆盖/缺口解释；方案只属于当前项目"),
        ],
        [2.7, 6.8, 7.1],
    )

    doc.add_heading("2. 技术选型与结构", level=2)
    add_body(doc,
             "第一周用 Python + Streamlit 快速搭界面，后补零依赖 HTTP 版；数据用 SQLite 单文件；"
             "语义匹配用中文二元组 + TF-IDF，不依赖外部 API，断网也能跑。")
    add_bullet(doc, "• 页面层：两个入口（发布项目、寻找组队）；")
    add_bullet(doc, "• 匹配层：个人分 + 候选池 + 团队枚举 + 个人前 N 对照；")
    add_bullet(doc, "• 存储层：SQLite 单文件，applications 表记录加入/退出。")

    doc.add_heading("3. 发布项目：把“缺什么”写结构化", level=2)
    add_body(doc,
             "表单只保留发起人真正要回答的问题：做什么、缺什么、要几个人、每周投入多少、什么时候截止。"
             "核心技能和加分技能分开，是为了让匹配层知道“缺了做不成”和“有更好”。")
    add_figure(doc, "fig1_crop.png", "图 1  发布项目：把核心技能、角色、人数和每周时间结构化")
    add_body(doc,
             "发布后项目立刻进入“寻找组队”列表，不需要审核；前端做必填校验，后端统一转成 Project 对象，"
             "技能和角色用 JSON 存 SQLite。")

    doc.add_heading("4. 寻找组队：把“时间”和“组合”摆到台面上", level=2)
    add_body(doc,
             "列表展示全部在招项目，每个都标“需要 X 小时/周”，用“我是谁”确定当前学生。"
             "学生可加入、暂不、退出；加入记录写入 SQLite，重复加入不重复计数。")
    add_figure(doc, "fig2_crop.png", "图 2  寻找组队：全部项目、每周时间、加入/暂不/查看方案")
    add_body(doc, "点“查看组队方案”进入独立页面，只显示当前项目的方案。匹配分三步：")
    add_bullet(doc, "• 个人分：语义 35% + 技能 30% + 兴趣 10% + 时间 15% + 角色 10%；")
    add_bullet(doc, "• 候选池：个人分前 8 + 每个核心技能代表 + 角色代表，最多 22 人；")
    add_bullet(doc, "• 团队枚举：按人数枚举组合，按技能覆盖 42%、个人均分 18%、角色完整 14%、时间 10%、共同空闲 9%、成员贡献 4%、互补 3% 打分，输出 3 套。")
    add_body(doc,
             "同时保留“个人分前 N 名”对照组。演示项目里，二手循环的组合优化覆盖率 100%，个人前 N 只有 80%，"
             "这是团队级匹配和简单相似推荐的区别。")
    add_figure(doc, "fig3_crop.png", "图 3  组队结果：个人前 N 对照 + 团队覆盖/缺口解释")

    doc.add_heading("5. 测试与交付", level=2)
    add_body(doc,
             "10 个单元测试覆盖分词、别名、TF-IDF、种子数据、增改查、加入/退出、个人分、团队覆盖、"
             "非相似性和对照组，全部通过。交付一个可运行 App（源码版 + Windows 免安装包），"
             "首次启动自动写入 12 名学生、5 个项目、6 个竞赛。")

    doc.add_heading("三、修复部分问题", level=1)
    add_body(doc, "第一周不是一次成型。下面四个问题都是实际点击和联调中暴露的，修复后才达到可演示状态。")
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    add_table(
        doc,
        "表 2  第一周主要问题与修复",
        ["问题", "原因", "修复"],
        [
            ("档案与主功能混排",
             "早期所有能力都当主入口",
             "主菜单只留两个功能；档案移到右上角"),
            ("“退出”点了没反应",
             "confirm 在嵌入浏览器被拦截",
             "去掉 confirm；点击立即调 /api/leave；按钮显示“退出中…”"),
            ("组队页串项目",
             "异步返回顺序不定，结果容器复用",
             "请求序号 + 项目 id 校验；离开清空结果"),
            ("AI 幻觉：接口/字段对不上",
             "调用了未实现接口，id 类型不一致",
             "先定表和 API；id 转 int；补测试"),
        ],
        [3.4, 6.2, 7.0],
    )
    add_body(doc,
             "最典型的一次，AI 在页面里写了 store.leave_project()，但 store 只有 join_project()，"
             "点击直接报错；还有一次把项目 id 当字符串传给匹配接口，候选池为空。后来先把数据表/接口契约"
             "写清楚，再让 AI 生成页面，联调成本明显下降。")
    add_body(doc,
             "按钮位置也调整过：一开始“已加入”占了主按钮位置，用户不知道还能退出；后来把状态做成标题旁的 "
             "badge，把“退出”做成红色按钮，主操作变成“查看组队方案”。")

    doc.add_heading("四、收获感悟", level=1)
    add_body(doc,
             "第一周最大的收获不是“做了多少功能”，而是学会把一句话需求拆成可验收的闭环：谁在什么场景、"
             "完成什么动作、看到什么结果。")
    add_body(doc,
             "AI 是加速器，不是产品经理。它能在几分钟内生成页面，但需求不清时，它会“自信地”补出"
             "不存在的字段和接口；只有用测试和真实点击去校验，才能把幻觉变成可修复的问题。")
    add_body(doc,
             "团队级匹配的价值在数据里：个人前 N 名不一定覆盖项目最需要的角色，组合优化能补上这个缺口。"
             "下周把团队优化做到 v2，补到 20 名学生/10 个项目，找 3 位同学试用。")

    # 让 Word 打开时刷新页码字段
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    doc.core_properties.title = "组队吧第一周开发报告"
    doc.core_properties.subject = "校园创新项目组队平台"
    doc.core_properties.author = "________"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
