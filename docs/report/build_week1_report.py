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


def set_paragraph_spacing(p_format, before=0, after=1.5, line=1.22):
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
    p.add_run("项目：AI 创意孵化与人才匹配　｜　周次：第 14 周　｜　本周范围：发布竞赛招募、寻找竞赛队友")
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
    set_style_font(normal, 9.9, False, INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(1.5)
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
    p.add_run("第一周开发报告：从一条校园墙招募帖，到能用的竞赛组队页面")
    add_cover_meta(doc)
    p = doc.add_paragraph(style="No Indent")
    add_bottom_border(p, "CBD5E1", 8)

    add_callout(
        doc, "本周摘要",
        "我是大一学生，第一次做完整的小软件。第一周只做两个功能：发布竞赛招募、寻找竞赛队友。"
        "目标不是做得很复杂，而是让同学能看懂：这个竞赛缺什么角色、每周要花多少时间、我能不能加入。"
    )

    doc.add_heading("一、创意构思来源", level=1)
    doc.add_heading("1. 一条校园墙帖子", level=2)
    add_body(doc,
             "9 月 12 日晚上，我在学校校园墙“镜月湖畔”看到一条招募帖：“华为杯研究生数学建模竞赛"
             "有没有想参加的，一起组队。希望是数统学院内部的研究生一起。”截图显示浏览 1561 次、"
             "发布时间 21:34。")
    add_body(doc,
             "我刚上大一，看到这条帖子第一反应是：这种研究生比赛，我是不是没戏？帖子只写了“研究生”和"
             "“数统学院”，没写缺什么角色、每周要花多少时间。像我这样的大一学生，不知道自己能做什么，"
             "也不知道该不该去问。")
    add_body(doc,
             "后来我问了学长，才知道数学建模一般要建模、编程、写论文三类人；大一也可以从查资料、整理数据、"
             "排版做起。问题不是“谁最厉害”，而是“缺的角色有没有人补”。")

    # 真实帖子截图
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ASSETS / "post_math.png"), width=Cm(14.8))
    cap = doc.add_paragraph(style="Report Caption")
    cap.add_run("帖子截图（头像/昵称已打码）")

    doc.add_heading("2. 从“找最厉害的人”到“找能补位的人”", level=2)
    add_body(doc,
             "我原来以为组队就是找几个成绩好的人。问了才知道，三个人都会建模、没人写论文，也很难做完。"
             "这条帖子就是例子：限定数统学院内部，把可能更擅长编程或写作的外院同学挡在外面。")
    add_body(doc, "所以我想做一个小工具：把竞赛缺什么、每周多少时间写清楚；同学能看到所有在招竞赛，再决定加入。三个简单判断：")
    add_bullet(doc, "• 招募写清楚：比赛、缺的角色、人数、每周时间、截止；")
    add_bullet(doc, "• 同学写清楚：会什么、每周几小时、想做什么角色；")
    add_bullet(doc, "• 结果能解释：谁补了什么、还缺什么。")

    doc.add_heading("3. 一段需求对话（情境还原，非逐字记录）", level=2)
    add_dialogue(doc, "我", "我在镜月湖畔看到华为杯组队帖，浏览 1561 次，但只限数统学院研究生。我是大一，不知道自己能做什么。")
    add_dialogue(doc, "AI", "那你觉得问题出在哪？")
    add_dialogue(doc, "我", "帖子没写缺什么角色、要多少时间；大一学生看不到自己的位置。")
    add_dialogue(doc, "AI", "第一周先做两个页面：一个发招募，一个看招募，可以吗？")
    add_dialogue(doc, "我", "可以，先让同学看懂，再谈复杂的匹配。")
    add_dialogue(doc, "AI", "好，第一周只验收这两个入口。")

    doc.add_heading("二、制作过程", level=1)
    doc.add_heading("1. 先做减法：第一周只留两个入口", level=2)
    add_body(doc,
             "我把想法写成一段话，让 AI 帮我拆页面。它一开始给我列了档案、竞赛库、数据看板很多页面，"
             "我一看就晕了。后来我删到只留两个：发布竞赛招募、寻找竞赛队友。")
    add_body(doc,
             "我代码基础还不强，主要做三件事：把需求说清楚、看 AI 做出来的页面、自己点一遍找问题。")
    add_body(doc,
             "验收标准只有两条：发布招募必须写清比赛名称、缺的角色、人数、每周时间和截止；"
             "寻找队友必须列出全部在招竞赛，并让方案只属于当前竞赛。")

    doc.add_heading("2. 用到的工具", level=2)
    add_body(doc,
             "页面用 Python 和现成的网页工具做，另做了一个不用安装环境也能打开的版本；数据存在本地文件里，"
             "不上传。匹配没有调用大模型，用的是关键词匹配 + 穷举组合：先看每个人会什么、每周能投入多久，"
             "再把不同的人组合起来试。")
    add_bullet(doc, "• 页面：两个入口（发布竞赛招募、寻找竞赛队友）；")
    add_bullet(doc, "• 匹配：先看个人，再试组合；")
    add_bullet(doc, "• 数据：本地文件，不上传。")

    doc.add_heading("3. 发布竞赛招募：把“缺什么角色”写清楚", level=2)
    add_body(doc,
             "表单只留发起人真正要回答的问题：比赛叫什么、缺什么角色、要几个人、每周投入多少、什么时候截止。"
             "核心技能和加分技能分开，是为了让系统知道“缺了做不成”和“有更好”。")
    add_figure(doc, "fig1_crop.png", "图 1  发布竞赛招募：把技能、角色、人数和每周时间写清楚")
    add_body(doc,
             "发布后竞赛立刻进入“寻找竞赛队友”列表，不需要审核；页面会检查必填项，数据存到本地。")

    doc.add_heading("4. 寻找竞赛队友：把“时间”和“组合”摆出来", level=2)
    add_body(doc,
             "列表展示全部在招竞赛，每个都标“需要 X 小时/周”，先选“我是谁”，再决定加入或暂不；"
             "加入后可以退出。")
    add_body(doc,
             "点“查看组队方案”进入单独页面，只显示当前竞赛。系统先看每个人会什么、每周能投入多久，"
             "再试着把不同的人组合起来，优先选技能全、角色齐、时间合适的，最后给三套方案：")
    add_bullet(doc, "• 先给每个人打分：会什么、每周时间、想做什么；")
    add_bullet(doc, "• 再试组合：技能全、角色齐、时间合适优先；")
    add_bullet(doc, "• 最后给三套，并说明缺什么。")
    add_body(doc,
             "它还会和“直接挑个人分最高的几个人”做对比。比如华为杯：直接挑个人分最高的，只能覆盖 88% 的"
             "必需能力；组合后 100%，因为补上了写论文/建模的人。")
    add_figure(doc, "fig3_crop.png", "图 2  竞赛组队结果：三套方案 vs 直接挑个人分最高的人")

    doc.add_heading("5. 测试与交付", level=2)
    add_body(doc,
             "我把加入、退出、换竞赛、看方案都点了一遍；另外写了 10 个小测试，检查数据能不能存、"
             "团队人数对不对、换竞赛会不会串结果。")
    add_body(doc,
             "交付一个能直接打开的网页版 + Windows 免安装包；打开就有 12 名学生、5 个竞赛招募、"
             "6 个竞赛资料。")

    doc.add_heading("三、修复部分问题", level=1)
    add_body(doc, "第一周不是一次成型。下面四个问题都是我自己点页面时发现的，改完才能正常演示。")
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    add_table(
        doc,
        "表 1  第一周主要问题与修复",
        ["问题", "原因", "怎么改"],
        [
            ("首页太乱",
             "一开始把档案、发布、组队都放一起",
             "档案移到右上角，首页只留两个功能"),
            ("“退出”点了没反应",
             "弹窗确认被浏览器拦截",
             "改成直接退出，按钮先显示“退出中…”"),
            ("点 A 竞赛出现 B 的结果",
             "AI 没清掉上一次结果",
             "每次只显示当前竞赛，切换时清空"),
            ("AI 会“编”",
             "写了一个不存在的按钮功能",
             "先列清楚页面和数据，再写；自己点一遍"),
        ],
        [3.4, 6.2, 7.0],
    )
    add_body(doc,
             "最典型的一次，AI 写了一个不存在的按钮功能，我点退出直接报错；还有一次把竞赛编号当成文字，"
             "结果找不到人。后来我先让它说清楚每个按钮背后做什么，再动手，并自己点一遍。")
    add_body(doc,
             "按钮位置也改过：一开始“已加入”占了主按钮，同学不知道还能退出；后来把状态放标题旁，"
             "把“退出”做成红色按钮。")

    doc.add_heading("四、收获感悟", level=1)
    add_body(doc,
             "我是大一，之前没做过完整软件。这次最大的收获不是学了多少技术，而是学会把想法说清楚："
             "谁用、在什么场景、点一下看到什么。")
    add_body(doc,
             "AI 做得很快，但它不知道我到底要什么，也会犯错；只有自己点一遍、写几个小测试，"
             "才知道哪里不对。")
    add_body(doc,
             "组队不是找最厉害的人，是找能补位的人。下一步想找 3 个同学试用，看看大一学生能不能看懂页面；"
             "再补充 20 名学生、10 个竞赛的数据。")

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
