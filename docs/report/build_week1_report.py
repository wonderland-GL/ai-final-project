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


def set_paragraph_spacing(p_format, before=0, after=0.5, line=1.22):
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
    p.add_run("选题方向：校园学习生活助手　｜　周次：第 14 周　｜　本周范围：发布竞赛招募、寻找竞赛队友")
    p2 = doc.add_paragraph(style="Meta")
    p2.add_run("成员：________、________　｜　学号：________、________　｜　2026-12-__")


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
            set_run_font(r, 8.4, False, INK)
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


def add_figure(doc, filename, caption, width=6.0):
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
    set_style_font(normal, 9.9, False, INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0.5)
    normal.paragraph_format.line_spacing = 1.22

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
    set_style_font(heading1, 13, True, NAVY, east_font="微软雅黑")
    heading1.paragraph_format.space_before = Pt(8)
    heading1.paragraph_format.space_after = Pt(3)
    heading1.paragraph_format.keep_with_next = True

    heading2 = styles["Heading 2"]
    set_style_font(heading2, 10.8, True, BLUE, east_font="微软雅黑")
    heading2.paragraph_format.space_before = Pt(4)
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
    r = hp.add_run("组队吧 · 第一周项目进展报告")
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
    p.add_run("校园竞赛组队平台「组队吧」")
    p = doc.add_paragraph(style="Report Subtitle")
    p.add_run("第一周项目进展报告：从一条竞赛招募帖，到可本地运行的组队页面")
    add_cover_meta(doc)
    p = doc.add_paragraph(style="No Indent")
    add_bottom_border(p, "CBD5E1", 8)

    add_callout(
        doc, "本周摘要",
        "我们是一个两人开发小组，均为大一学生。我在高中阶段接触过 Python，具备基础语法和脚本编写能力。"
        "本周在“校园学习生活助手”方向下，聚焦竞赛组队场景，完成两个功能：发布竞赛招募、寻找竞赛队友。"
        "目标：发起人 5 分钟内发布一条招募，同学 3 分钟内判断一个竞赛是否适合自己。"
    )

    doc.add_heading("一、选题背景与意义", level=1)
    doc.add_heading("1. 从一条校园墙帖子发现需求", level=2)
    add_body(doc,
             "9 月 12 日晚上，我在学校校园墙“镜月湖畔”看到一条招募帖：“华为杯研究生数学建模竞赛"
             "有没有想参加的，一起组队。希望是数统学院内部的研究生一起。”截图显示浏览 1561 次、"
             "发布时间 21:34。")
    add_body(doc,
             "作为大一学生，我最初不确定自己是否适合参加研究生竞赛。帖子只注明“研究生”和“数统学院”，"
             "没有说明缺什么角色、每周需要投入多少时间；信息不完整，低年级学生很难判断自己能否参与。")
    add_body(doc,
             "我和队友请教高年级同学后，了解到数学建模通常需要建模、编程、论文写作三类角色；大一学生"
             "也可以从资料整理、数据清洗、排版等工作切入。核心问题不是“谁最厉害”，而是“团队缺的角色"
             "是否有人补位”。")

    # 真实帖子截图
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ASSETS / "post_math.png"), width=Cm(14.8))
    cap = doc.add_paragraph(style="Report Caption")
    cap.add_run("帖子截图（头像/昵称已打码）")

    doc.add_heading("2. 目标用户与选题价值", level=2)
    add_body(doc,
             "目标用户有两类：一是想参加竞赛但不确定自己能做什么的低年级学生；二是缺角色、需要快速招人的"
             "竞赛发起人。核心需求是：看懂缺什么、知道要投入多少时间、能快速加入或退出。")
    add_body(doc, "选题价值体现在三个方面：")
    add_bullet(doc, "• 对学生：降低信息差，帮助低年级学生找到可补位的角色；")
    add_bullet(doc, "• 对团队：把“缺什么”写清楚，减少无效沟通；")
    add_bullet(doc, "• 对平台：用团队组合而非个人相似度做匹配，提高能力覆盖。")

    doc.add_heading("二、功能设计与实现", level=1)
    doc.add_heading("1. 功能范围与验收标准", level=2)
    add_body(doc,
             "我们先把需求写成一段文字，让 AI 拆解页面。第一版列出档案、竞赛库、数据看板等多个页面，范围明显过大；"
             "我们随后收缩为两个入口：发布竞赛招募、寻找竞赛队友。")
    add_body(doc,
             "我在高中阶段学过 Python，能读懂基础代码；我们两人一起做需求定义、页面验收和问题定位，"
             "具体实现借助 AI 完成，遇到问题共同讨论。")
    add_table(
        doc,
        "表 1  第一周功能设计",
        ["功能", "输入", "处理与输出", "目标用户"],
        [
            ("发布竞赛招募",
             "竞赛名称、简介、缺失角色、人数、每周时间、截止日期",
             "必填校验 → 写入本地数据库 → 生成招募卡片",
             "竞赛发起人"),
            ("寻找竞赛队友",
             "当前学生、全部在招竞赛、加入/退出操作",
             "个人评分 → 候选池 → 组合枚举 → 3 套方案与缺口说明",
             "想参赛的学生"),
        ],
        [2.6, 5.0, 6.0, 3.0],
    )

    doc.add_heading("2. AI 辅助开发记录", level=2)
    add_body(doc,
             "我们让 AI 拆过发布招募字段，也让它调整过导航和按钮。例如，我们提出“学生档案放右上角、"
             "首页只保留寻找组队”，AI 返回了修改结果。")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ASSETS / "ai_chat_crop.png"), width=Cm(14.0))
    cap = doc.add_paragraph(style="Report Caption")
    cap.add_run("AI 交互截图：提出首页调整需求，AI 返回修改结果")

    doc.add_heading("3. 技术路线与结构", level=2)
    add_body(doc,
             "实现采用 Python + Streamlit 搭建界面，SQLite 保存本地数据，不依赖外部服务；界面和数据部分"
             "查阅 Streamlit、Python 官方文档与开源示例。匹配部分没有调用大模型：先对学生的技能、兴趣、"
             "时间和角色做个人评分，再通过候选池与组合枚举生成团队，并以“个人分前 N 名”作为对照组。")

    doc.add_heading("4. 发布竞赛招募：把“缺什么角色”写清楚", level=2)
    add_body(doc,
             "表单只保留发起人必须回答的字段：竞赛名称、目标、缺失角色、人数、每周时间、截止日期。"
             "核心技能与加分技能分开，便于匹配时区分“必要项”和“加分项”。")
    add_figure(doc, "fig1_crop.png", "图 1  发布竞赛招募：把技能、角色、人数和每周时间写清楚")
    add_body(doc,
             "发布后招募立即进入“寻找竞赛队友”列表，无需审核；页面做必填校验，数据写入本地数据库。")

    doc.add_heading("5. 寻找竞赛队友：把“时间”和“组合”摆出来", level=2)
    add_body(doc,
             "列表展示全部在招竞赛，每个竞赛标注“需要 X 小时/周”；学生先选择“我是谁”，再决定加入或暂不，"
             "加入后可退出。")
    add_body(doc, "点“查看组队方案”进入独立页面，仅展示当前竞赛。匹配过程分三步：")
    add_bullet(doc, "• 个人评分：根据技能、兴趣、时间、角色计算个人匹配分；")
    add_bullet(doc, "• 候选池：保留个人分靠前者，并补充每个核心技能和角色的代表；")
    add_bullet(doc, "• 组合枚举：按团队人数枚举组合，按技能覆盖、角色完整、时间投入、共同空闲、成员贡献、互补性等指标加权，输出 3 套方案。")
    add_body(doc,
             "同时保留“个人分前 N 名”对照组。华为杯示例中，直接取个人分前 N 名仅覆盖 88% 的必需能力，"
             "组合优化后达到 100%，说明团队级匹配能补上角色缺口。")
    add_figure(doc, "fig3_crop.png", "图 2  竞赛组队结果：三套方案 vs 个人分前 N 名对照")

    doc.add_heading("6. 测试与本地部署", level=2)
    add_body(doc,
             "部署环境为 Windows 10/11：解压 TeamUp-Windows.zip，双击 TeamUpApp.exe，浏览器访问"
             " 127.0.0.1:8765；数据保存在同目录 data/teamup.db。也可在源码目录运行 python standalone_app.py。")
    add_body(doc,
             "我们逐一测试加入、退出、切换竞赛、查看方案等流程；另编写 10 个单元测试，覆盖数据存储、"
             "团队人数、切换竞赛不串结果等关键点。初始数据为 12 名学生、5 个竞赛招募、6 个竞赛资料。")

    doc.add_heading("三、问题发现与解决", level=1)
    add_body(doc, "以下四个问题均通过逐页点击、切换竞赛和对照结果发现，修复后才达到可演示状态。")
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    add_table(
        doc,
        "表 2  第一周主要问题与修复",
        ["问题", "原因", "修复"],
        [
            ("首页信息层级混乱",
             "早期将学生档案与核心功能并列",
             "档案移至右上角，首页仅保留两个入口"),
            ("退出操作无响应",
             "confirm 弹窗被浏览器拦截",
             "移除 confirm，直接调用退出接口，按钮显示“退出中…”"),
            ("组队页出现其他竞赛",
             "异步请求返回顺序不确定",
             "请求序号 + 竞赛 id 双重校验，离开页面清空"),
            ("AI 幻觉：接口与字段不一致",
             "生成代码调用未实现方法，id 类型不统一",
             "先定义数据表与接口，再生成页面；补充单元测试"),
        ],
        [3.4, 6.2, 7.0],
    )
    add_body(doc,
             "最典型的一次，AI 在页面中调用了未实现的 leave_project() 函数，点击退出即报错；另一次将"
             "竞赛 id 作为字符串传入匹配接口，导致候选池为空。后续改为先明确数据表与接口契约，再让 AI "
             "生成页面，并逐项测试。")
    add_body(doc,
             "按钮位置也做过调整：最初“已加入”占据主按钮位置，用户不易发现退出入口；后将状态改为标题旁"
             "标签，将“退出”设为红色按钮，主操作保留为“查看组队方案”。")

    doc.add_heading("四、收获与下一步", level=1)
    add_body(doc,
             "作为大一学生团队，我们最大的收获不是掌握了多少技术，而是学会把模糊想法拆成可验收的需求："
             "谁使用、在什么场景、完成什么动作、看到什么结果。")
    add_body(doc,
             "AI 能显著提高实现速度，但它不会自动理解需求边界；需求不清时，它会生成不存在的接口或字段。"
             "只有通过测试和实际点击，才能把这些问题暴露并修正。")
    add_body(doc,
             "团队级匹配能补上角色缺口；下一步补充到 20 名学生、10 个竞赛招募。")

    # 让 Word 打开时刷新页码字段
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    doc.core_properties.title = "组队吧第一周项目进展报告"
    doc.core_properties.subject = "校园创新项目组队平台"
    doc.core_properties.author = "________"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
