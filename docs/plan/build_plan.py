"""生成新选题的“产品介绍与推进计划”（DOCX）。

选题尚未确定，产品定义部分留空；流程与第 1 周 MVP 要求是硬性的。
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
    set_run(p.add_run("新选题 · 产品介绍与推进计划"), size=17, bold=True,
            chinese=HEAD, color=(0x14, 0x2B, 0x47))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    set_run(p.add_run("选题待定｜第 1 周必须跑通 MVP"), size=10.5, bold=True, chinese=HEAD)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    set_run(p.add_run("更新：重置后的第 1 版计划｜旧项目已归档，不在本仓库"),
            size=8, color=(0x66, 0x66, 0x66))

    para(doc,
         "给组员的话：旧项目已经整体归档，GitHub 仓库也清空了，我们从头开始。"
         "选题确定后 24 小时内只做三件事：定用户、定 3 个功能、把主流程用假数据跑通。"
         "下面的产品定义暂时留空，但时间表和“第 1 周必须能跑”的要求是硬的。",
         size=9, color=(0x55, 0x55, 0x55), after=3)

    # 一、当前状态
    heading(doc, "一、当前状态", before=2)
    add_table(
        doc,
        ["项目", "状态", "说明"],
        [
            ["旧项目", "已归档", "本地 zip + git tag 备份，不在 GitHub 仓库里"],
            ["GitHub 仓库", "已清空", "只保留 README 与本计划表"],
            ["新选题", "待定", "等你给题；收到后 24 小时内更新第二节"],
            ["第 1 周目标", "硬要求", "可运行 MVP：1 条主流程 + 2 个基本功能"],
        ],
        widths=[3.2, 2.6, 11.2],
    )

    # 二、产品定义
    heading(doc, "二、产品定义（选题确定后填写）")
    add_table(
        doc,
        ["字段", "内容"],
        [
            ["产品名", "【待定】"],
            ["目标用户", "【待定：一句话说清是谁、在什么场景下用】"],
            ["核心痛点", "【待定：为什么现有办法解决不了】"],
            ["一句话定位", "【待定：给谁，解决什么问题，输出什么】"],
            ["3 个核心功能", "【待定：每个功能写清输入 → 处理 → 输出】"],
            ["不做什么", "【待定：明确砍掉的范围，防止第一周做太大】"],
        ],
        widths=[3.2, 13.8],
    )

    # 三、第一周 MVP
    heading(doc, "三、第 1 周 MVP（硬要求）")
    para(doc,
         "第 1 周结束必须有一个能跑的软件，不是 PPT、不是空壳、不是只有登录页。"
         "先把一条主流程跑通，再谈功能和界面。", bold=True)
    add_table(
        doc,
        ["项目", "要求"],
        [
            ["主流程", "1 条完整链路：输入 → 处理 → 输出，能当场演示"],
            ["基本功能", "2 个，每个都有明确的输入、处理、输出"],
            ["运行方式", "全新环境 pip install -r requirements.txt + 一条命令启动"],
            ["数据", "内置演示数据；不依赖外部 API、模型或网络"],
            ["截图", "3 张：首页、主流程、结果"],
            ["第 1 周周报", "3–3.5 页，含截图与至少 1 张 AI 对话截图"],
            ["验收", "换一台电脑、断网也能跑；演示数据一键载入"],
        ],
        widths=[3.0, 14.0],
    )

    heading(doc, "第 1 周拆解（5 天）")
    add_table(
        doc,
        ["时间", "要做的事", "当天结束时的状态"],
        [
            ["Day 1–2", "定 3 个功能、画主流程、搭脚手架、用假数据跑通",
             "页面能打开，主流程有输入和输出"],
            ["Day 3–4", "做第 1、第 2 个功能；每个功能至少 1 条正常路径",
             "2 个功能能点通，结果能显示"],
            ["Day 5", "联调、补演示数据、截 3 张图、写第 1 周周报",
             "一条命令能启动，演示不翻车"],
        ],
        widths=[2.4, 9.6, 5.0],
    )
    para(doc,
         "如果 Day 4 还没跑通主流程：砍功能，不砍时间。宁可 2 个功能做完整，也不要 5 个功能都半成品。",
         size=8.5, bold=True, color=(0x99, 0x33, 0x33))

    # 四、时间表
    heading(doc, "四、五周时间表（到 1 月 6 日）")
    add_table(
        doc,
        ["周次 / 截止", "目标", "交付物", "验收标准"],
        [
            ["第 1 周\n（第 14 周）", "可运行 MVP：主流程 + 2 个基本功能",
             "可运行软件、3 张截图、3–3.5 页周报",
             "一条命令启动；换电脑能跑；演示数据可载入"],
            ["第 2 周\n（第 15 周）", "第 3 个功能 + 真实数据 + 异常处理",
             "3.5 页周报、真实数据对比、AI 踩坑记录",
             "3 个功能全通；真实数据能跑出结果"],
            ["第 3 周\n（第 16 周）", "测试、部署、报告导出（如需要）",
             "4 页周报、部署截图、5 条测试用例",
             "断网可运行；第二台电脑部署成功"],
            ["第 4 周\n（第 17 周）", "PPT 初稿 + 3–5 分钟录屏",
             "PPT v1、录屏脚本、演示视频",
             "每页一个观点；视频 3–5 分钟；数字与程序一致"],
        ],
        widths=[2.8, 6.4, 4.6, 3.2],
    )
    para(doc,
         "第 5 周（1 月 6 日 24:00）：在学习通提交 PPT、源码、视频；1 月 7 日课堂交流。",
         size=8.5, bold=True, color=(0x99, 0x33, 0x33))

    # 五、周报要求
    heading(doc, "五、三份周报的要求（不变）", before=0)
    add_table(
        doc,
        ["周次", "页数", "内容要点", "截图配额"],
        [
            ["第 1 周", "3–3.5 页",
             "背景/用户/功能/架构；MVP 跑通截图；AI 对话；记录方式",
             "4 张"],
            ["第 2 周", "3.5 页",
             "上周压缩成半页；功能迭代；AI 调 Bug；纠正 AI 幻觉；数据结构",
             "4 张"],
            ["第 3 周", "4 页",
             "前两周压缩成 1 页；本地部署；防幻觉策略；测试用例；项目心得",
             "4 张"],
        ],
        widths=[2.2, 1.8, 9.6, 3.4],
    )
    para(doc,
         "红线：三份周报是滚动累加的，但排版绝不能超过 4 页；每周新增截图不超过 4 张，超了就删旧内容。",
         size=8.5, color=(0x99, 0x33, 0x33), bold=True)

    # 六、提交红线
    heading(doc, "六、提交红线")
    for text in (
        "• 源码不含模型权重和实验数据（data/、models/ 已在 .gitignore）。",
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
            ["第 1 周做不完", "立刻砍到 1 条主流程 + 2 个功能；不砍截止时间"],
            ["选题太大、功能太多", "目标用户一句话；只留 3 个功能；其余写进“不做什么”"],
            ["没有真实数据", "内置演示数据 + 公开数据；第 2 周再补真实数据"],
            ["周报超过 4 页", "截图缩到 7–8cm；删旧内容；表格并排；先排版再写正文"],
            ["第二台电脑部署失败", "第 3 周提前试；requirements 固定版本；准备离线包"],
        ],
        widths=[5.2, 11.8],
    )

    # 八、选题确定后
    heading(doc, "八、选题确定后的 24 小时")
    for index, text in enumerate((
        "写一句话：给谁、解决什么问题、输出什么；再定 3 个核心功能。",
        "画主流程：输入 → 处理 → 输出，标出每一步用什么数据。",
        "搭脚手架：建目录、装依赖、用假数据把主流程跑通。",
        "更新本计划第二节的产品定义，然后开始做第 1 个功能。",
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
