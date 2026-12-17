# -*- coding: utf-8 -*-
"""生成《光流特工：霓虹突围》开发文档（20–35 页，7 个正文章节）。"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SHOTS = ROOT / "demo" / "screenshots"
DIAGRAMS = DOCS / "diagrams"

BODY_FONT = "宋体"
HEAD_FONT = "微软雅黑"
MONO_FONT = "Consolas"
NAVY = RGBColor(15, 23, 42)
CYAN = RGBColor(13, 148, 136)
MAGENTA = RGBColor(190, 24, 93)
GREY = RGBColor(100, 116, 139)
LIGHT = "F1F5F9"


# ---------------- 基础工具 ----------------
def set_font(run, name=BODY_FONT, size=10.5, bold=None, color=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def shade(paragraph, fill=LIGHT):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def body(doc, text, indent=True, size=10.5, color=None, space_after=4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.32
    p.paragraph_format.space_after = Pt(space_after)
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    r = p.add_run(text)
    set_font(r, BODY_FONT, size, color=color)
    return p


def bullet(doc, text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(1.5)
    r = p.add_run(text)
    set_font(r, BODY_FONT, size)
    return p


def numbered(doc, text, size=10.5):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(1.5)
    r = p.add_run(text)
    set_font(r, BODY_FONT, size)
    return p


def h1(doc, text):
    p = doc.add_heading(text, level=1)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    for r in p.runs:
        set_font(r, HEAD_FONT, 18, True, NAVY)
    return p


def h2(doc, text):
    p = doc.add_heading(text, level=2)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    for r in p.runs:
        set_font(r, HEAD_FONT, 13.5, True, RGBColor(15, 118, 110))
    return p


def h3(doc, text):
    p = doc.add_heading(text, level=3)
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(3)
    for r in p.runs:
        set_font(r, HEAD_FONT, 11.5, True, RGBColor(30, 41, 59))
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    set_font(r, BODY_FONT, 9, False, GREY)


def figure(doc, path, cap, width_cm=14.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(doc, cap)


def cell_bg(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_text(cell, text, bold=False, size=8.8, color=None, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(str(text))
    set_font(r, BODY_FONT, size, bold, color)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def table(doc, headers, rows, widths=None, cap=None, size=8.8, align_center=None):
    if cap:
        caption(doc, cap)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    if widths:
        for i, w in enumerate(widths):
            for cell in t.columns[i].cells:
                cell.width = Cm(w)
    hdr = t.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell_bg(cell, "0F172A")
        cell_text(cell, h, True, size, RGBColor(255, 255, 255), WD_ALIGN_PARAGRAPH.CENTER)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            if widths:
                cells[i].width = Cm(widths[i])
            if ri % 2 == 1:
                cell_bg(cells[i], "F8FAFC")
            center = align_center is not None and i in align_center
            cell_text(cells[i], val, False, size,
                      align=WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code(doc, text, size=8.2):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.left_indent = Cm(0.35)
    p.paragraph_format.right_indent = Cm(0.1)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    shade(p, "F3F4F6")
    r = p.add_run(text)
    set_font(r, MONO_FONT, size, color=RGBColor(30, 41, 59))
    r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), HEAD_FONT)
    return p


def page_break(doc):
    doc.add_page_break()


def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)
    run2 = paragraph.add_run()
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    run2._r.append(instr_el)
    run3 = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run3._r.append(fld_sep)
    if placeholder:
        r = paragraph.add_run(placeholder)
        set_font(r, BODY_FONT, 9, color=GREY)
    run4 = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run4._r.append(fld_end)


# ---------------- 文档骨架 ----------------
doc = Document()
doc.core_properties.title = "光流特工：霓虹突围 — 计算机视觉期末大作业开发文档"
doc.core_properties.author = "光流特工小组"
doc.core_properties.subject = "计算机视觉课程期末大作业"

section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.0)
section.bottom_margin = Cm(1.8)
section.left_margin = Cm(2.3)
section.right_margin = Cm(2.1)
section.different_first_page_header_footer = True

styles = doc.styles
normal = styles["Normal"]
normal.font.name = BODY_FONT
normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
normal.font.size = Pt(10.5)
normal.paragraph_format.line_spacing = 1.3
normal.paragraph_format.space_after = Pt(4)

for name in ("List Bullet", "List Number"):
    st = styles[name]
    st.font.name = BODY_FONT
    st._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    st.font.size = Pt(10.5)

# 页眉页脚（封面除外）
header = section.header
hp = header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("计算机视觉期末大作业 · 光流特工：霓虹突围")
set_font(hr, BODY_FONT, 8.5, color=GREY)

footer = section.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("第 ")
set_font(r, BODY_FONT, 9, color=GREY)
add_field(fp, "PAGE", "1")
r = fp.add_run(" 页")
set_font(r, BODY_FONT, 9, color=GREY)

# 页码使用 PAGE 域；静态目录不依赖 Word 自动更新，避免部分 Office 环境
# 打开时因“更新域”提示或后台自动化弹窗而卡住。

# ---------------- 封面 ----------------
for _ in range(3):
    doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("计算机视觉课程期末大作业")
set_font(r, HEAD_FONT, 15, True, RGBColor(71, 85, 105))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(26)
r = p.add_run("光流特工：霓虹突围")
set_font(r, HEAD_FONT, 34, True, NAVY)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Flow Agent: Neon Breakout")
set_font(r, "Arial", 16, True, CYAN)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(14)
r = p.add_run("基于帧差 / 背景差分与 Lucas–Kanade 光流的\n2D 横版视觉互动游戏")
set_font(r, HEAD_FONT, 13, False, RGBColor(51, 65, 85))

for _ in range(4):
    doc.add_paragraph()

info = [
    ("课程名称", "计算机视觉"),
    ("班级", "24 大数据 1 班"),
    ("题目简称", "光流特工"),
    ("小组成员", "郑文燊（202408384150）"),
    ("", "梁智乐（202408384125）"),
    ("", "朱豪钦（202408384153）"),
    ("", "刘涛（202408364129）"),
    ("完成日期", "2026 年 12 月"),
]
t = doc.add_table(rows=0, cols=2)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
for k, v in info:
    cells = t.add_row().cells
    cells[0].width = Cm(3.4)
    cells[1].width = Cm(9.8)
    cell_text(cells[0], k, True, 10.5, align=WD_ALIGN_PARAGRAPH.RIGHT)
    cell_text(cells[1], v, False, 10.5)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(18)
r = p.add_run("计算机视觉期末大作业 · 2026 年 12 月")
set_font(r, BODY_FONT, 8.5, color=GREY)

page_break(doc)

# ---------------- 摘要 ----------------
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
r = p.add_run("摘  要")
set_font(r, HEAD_FONT, 18, True, NAVY)

body(doc, "本作品《光流特工：霓虹突围》是一个以摄像头手势为主要交互方式的 2D 横版跑射游戏。"
          "项目参考教材第 20 章“视觉分析综合应用案例”中 20.1 节《合金弹头》的组织思路，"
          "但不使用任何商业游戏的图片、音频、角色或代码素材，而是以原创的赛博朋克霓虹城市为舞台，"
          "重新设计角色、敌人、波次、闯关、难度、技能与双人合作玩法。")
body(doc, "视觉部分采用全 CPU 实时链路：摄像头画面缩放并镜像到 320×240，经灰度化与高斯模糊后，"
          "同时使用 KNN 背景差分和相邻帧差提取运动区域；形态学开闭运算与中值滤波去除噪声后，"
          "取最大运动连通域计算面积、外接框与质心；再在运动区域内选取角点，使用稀疏 Lucas–Kanade 金字塔光流"
          "估计整体位移。质心横向位置映射为左右移动，质心向上速度与 LK 平均 dy 共同确认跳跃，"
          "运动能量通过滞回阈值产生开火意图，用于定量评估；游戏层在摄像头模式下自动索敌，面朝方向前方屏幕内有存活敌人时自动开火并消耗弹药，"
          "并加入预热、冷却和最小面积约束抑制误触发。")
body(doc, "工程上，视觉采集与分析运行在独立守护线程中，约 30 fps 更新；游戏主循环固定 60 Hz，"
          "通过加锁的 VisionState 快照读取视觉结果，因此摄像头读取、背景建模和光流计算不会阻塞渲染。"
          "游戏支持单人、本地双人合作（P2 为「回声」）、三种 NEON 技能（冲刺、脉冲新星、护盾）、街机五波与闯关三关两种模式，"
          "以及简单/普通/困难三档难度；街机终局为 BOSS「铁幕」，闯关终局为两阶段 BOSS「磁暴裁决者/裁决核心」。"
          "三个关卡场景依次为霓虹街区、雨夜高架与铁幕核心，七类常规敌人可正面推进、背后包抄、地下钻出或空中降落，后三类带 0.8–1.0 s 预警；"
          "角色随移动转身，自动瞄准只作用于面朝方向。"
          "标题界面内置单人/双人操作与 NEON 技能帮助，启动时播放外置加载动画并在游戏状态间切换 6 首 BGM，缺失时均自动回退程序化方案。"
          "项目提供 67 项自检、四组性能基准、16 张关键截图、一键启动/环境自检脚本，并用 PyInstaller 生成免安装的 Windows 单文件 EXE"
          "（release/光流特工.exe，随项目单独分发，不放入源码 zip），双击即可运行；源码方式也可用 tools/make_exe.py 重新构建。"
          "实测 1280×720 + 合成视觉平均 167.4 FPS，1920×1080 + 合成视觉平均 116.1 FPS、P99 73.2 FPS，"
          "满足 60 FPS 的实时性要求。")

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
r = p.add_run("关键词：")
set_font(r, HEAD_FONT, 10.5, True)
r = p.add_run("计算机视觉；运动检测；背景差分；帧差；Lucas–Kanade 光流；Pygame；人机交互")
set_font(r, BODY_FONT, 10.5)

page_break(doc)

# ---------------- 目录 ----------------
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(12)
r = p.add_run("目  录")
set_font(r, HEAD_FONT, 18, True, NAVY)

toc_rows = [
    ("1  项目概述", "选题背景 · 项目目标 · 玩法概览 · 视觉能力与亮点 · 技术栈"),
    ("2  需求分析", "用户场景 · 30 项功能需求 · 非功能指标 · 控制需求 · 约束 · 验收标准"),
    ("3  系统设计", "总体架构 · 模块划分 · 类图 · 状态机 · 主循环与线程 · 视觉事件流程 · 资源管线"),
    ("4  实现要点", "视觉接口 · 预处理 · 连通域 · LK 光流 · 阈值与滞回 · 动画 · 碰撞 · 技能 · 双人 · 闯关与难度 · 特效优化"),
    ("5  测试与性能", "测试策略 · 67 项自检 · 43 项功能用例 · 四组基准 · 瓶颈分析 · 已知问题 · 复现命令"),
    ("6  分工与贡献", "4 人成员表 · 任务清单 · 协作与质量保证 · 组内自评"),
    ("7  参考资料与素材授权", "教材与论文 · 开源许可证 · 27 张美术与加载/BGM 登记 · 学术诚信 · 演示视频与肖像授权"),
]
table(doc, ["章节", "主要内容"], toc_rows, widths=[4.5, 11.0], size=9.6, align_center=[0])

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(10)
r = p.add_run("正文页码见页脚；图表编号按“章-序号”编排。")
set_font(r, BODY_FONT, 8.8, color=GREY)
page_break(doc)

# ---------------- 第 1 章 ----------------
h1(doc, "1  项目概述")

h2(doc, "1.1  选题背景")
body(doc, "教材第 20 章以《合金弹头》为例，展示了视觉分析如何服务于横版动作游戏：从画面中提取角色位置、"
          "动作和碰撞关系，再把识别结果转化为游戏事件。该案例的价值不在于复刻某一款商业游戏，"
          "而在于把“看”与“玩”连成闭环：摄像头是输入设备，视觉算法是理解层，游戏是输出与反馈。")
body(doc, "本组希望做一个在普通笔记本上即可运行、无需 GPU、运行期不依赖网络的视觉互动游戏。"
          "因此选择 2D 横版跑射作为载体：画面元素清晰、动作语义明确、实时性要求高，"
          "适合用课程中的帧差、背景差分与光流方法完成从像素到游戏事件的完整映射。")
body(doc, "美术上，项目采用原创赛博朋克设定，三个关卡场景分别为霓虹街区、雨夜高架与铁幕核心。"
          "角色、敌人、BOSS、三层背景、标题插画等 27 张素材由组员使用生成式 AI 辅助绘制（第一批 13 张为即梦 AI，第二批 14 张为 Seedream/豆包），"
          "再经人工筛选、品红抠图、切帧与尺寸校验后接入；代码同时保留程序化占位美术作为兜底。"
          "项目明确不包含《合金弹头》或任何商业游戏的截图、角色、音效、地图与代码。")

h2(doc, "1.2  项目目标")
for text in (
    "做成一个可运行、可通关、可重复游玩的完整小游戏，而不是只展示算法片段。",
    "至少集成一项课程视觉能力，并让视觉结果真正改变玩法；本项目同时使用背景差分、帧差和 LK 光流。",
    "保证 1280×720 下稳定 60 FPS，提供 960×540 与 1920×1080 的分辨率适配和性能数据。",
    "支持单人模式与本地双人合作，加入能量、技能、连击、BOSS 等可玩性内容。",
    "提供街机与闯关两种组织方式，并用简单/普通/困难三档难度覆盖不同玩家；难度只改变敌人强度与得分，不改变视觉判定。",
    "提供完整工程化交付：一键启动、环境自检、自检、截图、基准测试、开发文档、素材授权说明与演示视频。",
):
    bullet(doc, text)

h2(doc, "1.3  游戏玩法概览")
body(doc, "玩家扮演代号“零号”的光流特工，与可选的二号角色“回声”并肩作战，依次穿越霓虹街区、雨夜高架与铁幕核心。"
          "游戏提供两种组织方式：街机模式为 5 波速通，适合快速演示与刷分；闯关模式为 3 关 × 2 波，"
          "每关使用独立场景主题与关卡进度，清空一关后开启右侧传送门，光门稳定 2 秒后走入并停留片刻才触发加载动画，回复 1 点生命并发放章节奖励，最后一关以两阶段 BOSS「磁暴裁决者/裁决核心」收尾；街机第 5 波 BOSS 与闯关最终 BOSS 击破后都会开启最终传送门，进入后汇总战斗数据并显示 MISSION CLEAR 结算。"
          "常规敌人包括地面机兵、浮游无人机、重装盾兵「壁垒」、钻地机兵「鼹鼠」、轰炸无人机「黄蜂」、狙击机兵「长针」与核心卫队「执剑者」；"
          "街机终局仍为 BOSS「铁幕」。"
          "玩家默认拥有 3 点生命（上限 5 点），通过击破敌人、拾取补给回复生命与 NEON 能量，并拾取敌人掉落的弹药箱补充弹药。")
body(doc, "难度分为简单、普通、困难三档，标题界面按 D 循环切换，HUD 右上角显示当前模式与难度。"
          "难度会同时调整敌人生命、子弹速度、射击间隔、刷怪间隔、同屏上限与得分倍率：简单适合首次上手，"
          "普通为标准体验，困难下敌人更耐打、弹速更快、增援更密，但得分倍率提高到 1.3。"
          "视觉事件的阈值不受难度影响，保证同一套手势在不同难度下的触发手感一致。")
body(doc, "NEON 是统一的技能资源，初始 60/100，每秒自动回复 2.6 点，击破敌人回复 8 点，拾取补给回复 22 点。"
          "三种技能分别是：冲刺（10 点，高速位移、短暂无敌，并能穿过敌人造成相位伤害、清除路径上的敌方子弹）、脉冲新星（45 点，以自身为中心的范围伤害并清除敌方子弹）、"
          "护盾（30 点，2.6 秒免伤）。技能为横版射击增加了位移、清场与容错三个维度的决策。")
body(doc, "弹药是有限资源：每名玩家初始 120 发、上限 240 发，按住射击键时每发消耗 1 发，耗尽后空仓射击只显示 NO AMMO 提示。"
          "常规敌人被击破后有 30% 概率掉落弹药箱，每个回复 30 发；进入 BOSS 波次时自动补满，章节切换再补充 60 发。"
          "若全队弹药归零且场上没有弹药补给，5 秒后自动空投一个弹药箱，避免断弹卡关。HUD 在生命条下方并列显示 NEON 与 AMMO，低弹量变红。")
body(doc, "单人模式使用字母键区与摄像头手势控制，方向键不参与单人操作；双人模式为本地同屏合作，P1 使用 A/D、SPACE/W、J、K、L、I，"
          "P2 使用方向键、↑、1、2、3、4。双人共享分数与连击，但各自拥有独立生命、能量与技能冷却；"
          "任意一人倒下不会立即失败，两人都倒下才进入 GAME OVER。敌人会优先攻击距离最近的存活玩家。")
body(doc, "除正面推进外，敌人还会从背后包抄、从地下钻出、从空中降落；后三类在生成前分别显示左侧红色箭头、"
          "地面裂纹/橙圈与空中光柱/红圈，提前量 0.8–1.0 秒。角色随移动方向（A/D，或双人 P2 的 ←/→）转身，自动瞄准和子弹方向只作用于面朝一侧，"
          "因此玩家需要先判断预警方向，再转身或前后跳躲避。开火时角色抬臂举枪，枪口随瞄准角度旋转并带少量后坐位移，"
          "停火后收枪；BOSS 受击采用渐隐染色与火花反馈，不切换受击帧，避免连续命中时出现抽搐。"
          "标题界面按 H/F1 可查看单人、双人、NEON 技能与敌人预警说明。")

h2(doc, "1.4  视觉能力与项目亮点")
body(doc, "项目的视觉链路不是“识别一个手势图标”，而是对整个人体运动区域做连续分析，因此对服装、肤色和背景颜色不敏感。"
          "主要亮点如下：")
for text in (
    "双通道运动检测：KNN 背景差分适应缓慢变化的环境，相邻帧差对突然出现的运动更敏感，两者取并集后再做形态学净化。",
    "多线索跳跃判定：同时要求质心向上速度超过 0.8 px/处理帧、LK 平均 dy 小于 −1.0（或有效点不足）且运动能量足够，降低“坐下/前倾”造成的误跳。",
    "光流辅助快速起步：LK 中位水平速度连续 3 帧超过 ±1.5 px/处理帧即进入移动/换向，起步延迟约 0.22 s；位置阈值保留为低速兜底。",
    "滞回与锁存：左右移动在位置兜底路径使用 0.40/0.60 阈值加 0.07 回滞和 2 帧确认；开火使用 5.5% 开启、2.0% 关闭；跳跃使用 0.85 秒冷却，避免抖动。",
    "定量可验证：合成源的时间脚本提供确定性真值，评估脚本与游戏共用同一检测器，输出移动/跳跃的 P/R/F1、响应延迟、静止误报和单帧耗时，结果写入 JSON 报告。",
    "线程化解耦：视觉线程约 30 fps，主循环 60 fps，通过不可变快照 VisionState 传递结果，摄像头卡顿不会拖慢游戏。",
    "可解释调试面板：按 TAB 显示绿色运动区域、粉色 LK 箭头、运动能量、质心、阈值与处理耗时，方便演示与答辩。",
    "完整游戏性：单人/双人、街机/闯关、三档难度、四方向入场与预警、7 类常规敌人与 2 名 BOSS、三种技能、连击、拾取、粒子、屏幕震动与 HUD。",
    "可展示的视听外壳：启动加载画面、标题/战斗/BOSS/双人/结算 6 首 BGM、顶部渐隐横幅、Help 页与完整中文 HUD。",
    "本地进度与偏好：最高分、难度、静音与 BGM 音量写入用户目录 settings.json，标题页显示 BEST RECORD 和当前音量；配置损坏或无写入权限时自动回退默认值。",
):
    bullet(doc, text)

h2(doc, "1.5  技术栈与运行环境")
table(doc,
      ["组件", "版本", "用途"],
      [
          ["Python", "3.10+（开发机 3.13.2）", "主语言；依赖使用兼容版本范围"],
          ["pygame", ">=2.5.2,<3（测试 2.6.1）", "窗口、输入、2D 渲染、音频混音"],
          ["OpenCV (opencv-python)", ">=4.8,<5（测试 4.14.0 / 5.1.0）", "KNN 背景差分、帧差、形态学、角点检测、LK 光流"],
          ["NumPy", ">=1.26,<3（测试 2.5.5）", "图像数组运算、统计与阈值计算"],
          ["python-docx / Matplotlib / Pillow", "1.2.0 / 3.11.2 / 13.0.0", "仅开发期生成文档、图表与素材检查"],
      ],
      widths=[4.6, 4.2, 7.3], cap="表 1-1  技术栈", size=8.8, align_center=[0, 1])
body(doc, "推荐环境为 Windows 10/11 64 位、Python 3.10 及以上、普通集成显卡或 CPU 核显；"
          "项目运行期不依赖 CUDA、深度学习框架或在线服务。启动方式为双击 启动游戏.bat（首次自动创建虚拟环境并联网安装依赖），"
          "启动失败、没有声音或摄像头不可用时执行 启动游戏.bat --doctor，可检查 Python 位数、依赖、资源、BGM、音频设备与摄像头；"
          "也可在已安装依赖的环境中执行 python src/main.py；摄像头模式为 python src/main.py --vision。"
          "游戏默认全屏，以 1280×720 逻辑分辨率渲染，通过 SDL SCALED 等比适配不同尺寸与 DPI 的显示器；"
          "全屏创建失败时自动回退窗口模式，运行中按 F11 可随时切换，录屏或调试可加 --windowed。")

figure(doc, SHOTS / "01_title.png", "图 1-1  游戏标题画面（真实 AI 美术已接入）", 14.6)

# ---------------- 第 2 章 ----------------
page_break(doc)
h1(doc, "2  需求分析")

h2(doc, "2.1  用户角色与使用场景")
table(doc,
      ["角色", "关注点", "典型场景"],
      [
          ["玩家 / 评审", "能否在 1 分钟内上手；摄像头是否真的在控制角色；画面是否流畅、反馈是否清楚",
           "双击启动，按 1 开始，按 V 开启摄像头，直接用手势移动、跳跃和开火"],
          ["课程教师", "是否集成课程 CV 能力；阈值是否合理；是否有调试证据和性能数据",
           "按 TAB 查看运动区域、LK 箭头、能量与阈值；查看开发文档第 4、5 章"],
          ["组内开发者", "模块边界是否清晰；无摄像头时能否开发；参数是否集中；出错能否定位",
           "使用合成视觉源离线调试；运行 67 项自检与基准测试；查看 assets_report.json"],
      ],
      widths=[2.6, 6.5, 7.0], cap="表 2-1  用户角色与场景", size=8.8, align_center=[0])
body(doc, "最重要的场景是“评审现场”：环境光、摄像头型号、背景和玩家站位都不可控。"
          "因此系统必须做到：无摄像头也可键盘通关；摄像头失败时自动降级且不崩溃；"
          "界面明确显示 CAM/TRACKING/NO MOTION 状态；调试面板能解释为什么触发或不触发。")

h2(doc, "2.2  功能需求")
funcs = [
    ("F01", "启动与主菜单", "双击启动；显示标题、模式/难度、操作提示、摄像头小窗；可选单人或双人的街机/闯关、摄像头/退出；菜单行支持鼠标点击且空白处不误触", "高"),
    ("F02", "单人模式", "1 名玩家对抗街机 5 波或闯关 3 关敌人，生命归零进入失败结算", "高"),
    ("F03", "本地双人", "同屏 2 名玩家，独立生命/能量/技能，共享分数与连击；两人都倒下才失败", "高"),
    ("F04", "移动与跳跃", "加速/摩擦；跳跃、重力、落地；双人各自按键不串扰", "高"),
    ("F05", "射击与自动瞄准", "按住射击键连发，每发消耗 1 弹药（初始 120、上限 240）；角色抬臂举枪、枪口跟随瞄准角度并有后坐；子弹朝最近敌人方向轻微修正；有枪口火焰与弹壳火花", "高"),
    ("F06", "KNN 背景差分", "适应光照缓慢变化，提取前景运动区域", "高"),
    ("F07", "相邻帧差", "补充突然运动；与背景差分取并集", "高"),
    ("F08", "最大连通域", "计算面积、外接框、质心；面积小于 900 px² 视为无效", "高"),
    ("F09", "LK 光流", "在运动区域选取角点，估计平均 dx/dy 与有效点数，绘制箭头", "高"),
    ("F10", "手势移动", "LK 水平速度连续 3 帧超阈值时快速起步/换向；否则质心 x<0.40 左移、x>0.60 右移，2 帧确认 + 0.07 回滞", "高"),
    ("F11", "手势跳跃", "质心向上速度 + LK dy + 能量联合判定；0.85 s 冷却", "高"),
    ("F12", "运动能量开火通道", "运动能量>5.5% 开启，<2.0% 关闭；预热 20 帧，用于评估与调试显示", "高"),
    ("F13", "视觉降级", "无摄像头/被占用/读取失败时显示 VISION OFF，键盘仍可操作", "高"),
    ("F14", "合成视觉源", "无摄像头时用程序生成的人体/房间驱动同一条视觉链路，并标注 SYNTHETIC INPUT", "中"),
    ("F15", "视觉调试面板", "TAB 显示运动区域、质心、LK 箭头、能量、阈值、耗时、源标签；BOSS 战切换紧凑预览，传送门开启时临时隐藏以免遮挡", "高"),
    ("F16", "七类敌人与两名 BOSS", "地面机兵点射、无人机机动投弹；壁垒正面护盾、鼹鼠钻地霰弹、黄蜂重力炸弹、长针激光预警狙击、执剑者近战突进；铁幕连射/召唤，裁决者半血转核心并释放环形弹幕", "高"),
    ("F17", "街机关卡", "街机 5 波：波次入场、刷怪上限、清场奖励、自动进入下一波", "高"),
    ("F18", "NEON 技能", "冲刺（无敌位移+相位伤害+清弹）、脉冲新星（范围伤害+清弹）、护盾（免伤）", "高"),
    ("F19", "能量系统", "自动回复、击杀与拾取回复；不足时拒绝释放并提示", "高"),
    ("F20", "拾取与生命", "心形补给回复 1 点生命或 22 点 NEON，弹药箱回复 30 发弹药；满状态转分数或保留弹药箱", "中"),
    ("F21", "HUD 与结算", "生命、NEON、弹药、分数、连击、波次/关卡、模式与难度、BOSS 血条；胜利/失败统计；标题显示 BEST RECORD 与 BGM 音量，最高分、难度、静音与音量写入用户目录 settings.json", "高"),
    ("F22", "暂停与重开", "P/ESC 暂停继续；R 重开；结算界面返回标题", "高"),
    ("F23", "音频", "程序化合成射击、命中、受伤、技能、波次、BOSS 音效；6 首外置 BGM 按状态切换；M 静音，+/- 调节 BGM 音量并在标题页显示百分比", "中"),
    ("F24", "分辨率与素材", "1280×720 逻辑分辨率，SCALED 等比适配 960×540–1920×1080 等显示器；默认全屏、F11 切换；27 张 AI 美术 + 3 张加载图 + 6 首 BGM；缺失素材回退占位/程序化方案", "中"),
    ("F25", "多方向入场", "敌人从正面、背后、地下、空中进入；后三类显示 0.8–1.0 s 箭头/裂纹/光柱预警，再生成敌人", "高"),
    ("F26", "朝向与射击", "角色随移动方向（A/D，或双人 P2 的 ←/→）水平翻转；自动瞄准与子弹方向只作用于面朝一侧，背后来敌需先转身", "高"),
    ("F27", "操作帮助", "标题界面 H / F1 或鼠标点击打开 Help 页，分栏说明单人、双人、NEON 技能消耗与效果、敌人预警与摄像头手势", "高"),
    ("F28", "加载与 BGM", "启动显示加载背景/旋转光环/徽记/进度条；标题、波次、BOSS、双人、胜利、失败自动切歌；缺失时程序化兜底", "中"),
    ("F29", "闯关模式", "3 关 × 2 波，每关切换街区/高架/核心场景主题；清空一关显示 STAGE CLEAR、开启右侧传送门，稳定 2 秒后走入并停留 0.45 秒才播放加载动画、发放章节奖励、回复 1 点生命并进入下一关，最终关为两阶段裁决者，击破后开启最终传送门并在进入后显示结算", "高"),
    ("F30", "难度选择", "标题/帮助页按 D 循环简单→普通→困难；敌人生命、弹速、射击/刷怪节奏、同屏上限与得分倍率随之变化，HUD 显示当前难度", "高"),
]
table(doc, ["编号", "功能", "验收描述", "优先级"], funcs,
      widths=[1.35, 3.2, 10.3, 1.5], cap="表 2-2  功能需求列表", size=8.2, align_center=[0, 3])

h2(doc, "2.3  非功能需求")
table(doc,
      ["类别", "指标", "要求 / 实测"],
      [
          ["帧率", "游戏主循环", "目标 60 FPS；1280×720 合成视觉平均 167.4 FPS，P99 104.9 FPS"],
          ["帧率", "1080p", "平均 116.1 FPS，P99 73.2 FPS；平均与 P99 均高于 60"],
          ["视觉频率", "采集与分析", "约 30 fps；合成源评估平均 4.5 ms/帧（p95 6.6 ms），真实摄像头约 5–10 ms；独立线程不阻塞主循环"],
          ["分辨率", "显示适配", "默认全屏，1280×720 逻辑分辨率经 SDL SCALED 等比缩放，适配不同显示器与 DPI；F11 切换全屏/窗口；全屏失败自动回退窗口"],
          ["平台", "操作系统", "Windows 10/11 为主；macOS/Linux 使用 run.sh，摄像头后端自动选择"],
          ["启动", "冷启动", "已安装依赖时 <3 s；首次运行由 run.bat 自动安装依赖"],
          ["稳定性", "异常", "无摄像头、摄像头被占用、素材缺失、音频设备缺失均不崩溃"],
          ["可维护性", "代码组织", "游戏/视觉/工具分层；所有阈值集中在 settings.py；模块可单独测试"],
          ["可解释性", "调试", "实时显示运动区域、质心、LK 向量、阈值和源标签"],
          ["隐私", "摄像头", "画面仅在本地内存处理，不保存、不上传；演示视频由本人授权"],
          ["离线", "网络", "运行期不需要网络；不下载模型、不上传数据"],
      ],
      widths=[2.5, 3.6, 10.0], cap="表 2-3  非功能需求", size=8.6, align_center=[0])

h2(doc, "2.4  输入与控制需求")
table(doc,
      ["功能", "P1", "P2（双人）", "说明"],
      [
          ["前/后移动（左/右）", "A / D", "← / →", "单人模式仅用 A/D；方向键只在双人模式作为 P2 键位"],
          ["跳跃", "SPACE / W", "↑", "摄像机手势可触发 P1 跳跃"],
          ["前跳 / 后跳", "按住 A/D + SPACE", "按住 ←/→ + ↑", "横向冲量约 520 px/s，持续 0.2 s，可躲子弹"],
          ["射击", "J / Z / Ctrl / 鼠标左键", "1", "按住连发，每发消耗 1 弹药；摄像头自动索敌，前方有敌才扣弹"],
          ["冲刺", "K", "2", "10 NEON，1.6 s 冷却；相位伤害 + 清弹"],
          ["脉冲新星", "L", "3", "45 NEON，1.2 s 冷却"],
          ["护盾", "I", "4", "30 NEON，8.0 s 冷却"],
          ["操作帮助", "H / F1", "—", "标题或帮助页切换；鼠标可点击标题菜单的 Help 行"],
          ["系统", "1/2 街机 · 3/4 闯关 · D 难度 / V 摄像头 / TAB 调试 / M 静音 / +/- 音量 / P 暂停 / F11 全屏 / ESC 返回 / R 重开", "—", "标题与帮助页可用 1/2/3/4 直接开局；D 循环切换难度；+/- 调节 BGM 音量"],
      ],
      widths=[2.2, 5.2, 2.4, 6.3], cap="表 2-4  键鼠与手势控制", size=8.5, align_center=[0, 2])

h2(doc, "2.5  约束与假设")
for text in (
    "摄像头手势只控制 P1；双人模式的 P2 使用键盘。这样可以避免同一画面中两个人的运动区域互相干扰。",
    "视觉假设画面中只有一名主要运动者，且其上半身/全身占据画面足够面积；多人同时大幅运动时质心可能被合并。",
    "假定环境光相对稳定。强烈逆光、摄像头自动曝光剧烈变化会暂时降低检测率，系统通过预热与背景模型自适应缓解。",
    "游戏为本地单机，不包含联网、在线排行榜与账号系统；最高分、难度、静音与 BGM 音量写入用户目录 settings.json，不收集个人信息。",
    "演示与测试以 Windows 11 + 普通 RGB 摄像头为准；不同摄像头的实际帧率与延迟可能不同。",
):
    bullet(doc, text)

h2(doc, "2.6  验收标准")
for text in (
    "双击启动脚本可在无命令行操作的情况下进入标题画面，键盘可完成全部流程。",
    "开启摄像头后，左右移动、向上跳、自动索敌开火三类事件均能在 0.5 s 内反映到角色动作；前方无敌人时不消耗弹药。",
    "TAB 面板能同时显示运动掩码、外接框、质心、LK 箭头、能量与处理耗时。",
    "街机 5 波与闯关 3 关均可完整通关，胜利/失败结算数据正确；双人一人倒下后另一人可继续。",
    "闯关模式清空一关后显示 STAGE CLEAR、开启醒目的右侧光门并在屏幕顶部持续提示目标；光门稳定 2 秒后走入并停留 0.45 秒才播放 2.4 s 关卡加载动画（旋转光环与进度条），随后发放章节奖励、回复 1 点生命并进入下一关；街机第 5 波 BOSS 与闯关最终 BOSS 击破后均开启最终传送门，走入后播放汇总动画并显示 MISSION CLEAR 结算；三档难度可循环切换且 HUD 同步显示。",
    "后方、地下、空中三类特殊入场均先显示预警再生成敌人；角色转身后只攻击面朝方向的敌人。",
    "标题界面按 H/F1 可打开 Help 页；启动加载画面与 6 首 BGM 正常，删除外部文件后自动回退程序化方案。",
    "自检 67/67 通过；四组基准平均 FPS 均高于 60；1080p P99 高于 60。",
    "文档含 7 个规定章节、类图、视觉→事件流程、测试用例、性能数据、4 人分工与素材授权。",
):
    numbered(doc, text)

# ---------------- 第 3 章 ----------------
page_break(doc)
h1(doc, "3  系统设计")

h2(doc, "3.1  总体架构")
body(doc, "系统采用“入口层—游戏核心—三条支线”的分层结构。main.py 负责参数解析、窗口创建、主循环与基准测试；"
          "Game 是唯一持有全局游戏状态的协调者；表现层负责场景、HUD、粒子与音频；玩法层负责玩家、敌人、子弹、拾取与波次；"
          "视觉层负责采集、分析、线程桥与合成源。所有可调参数集中在 settings.py，避免散落在各模块。")
figure(doc, DIAGRAMS / "architecture.png", "图 3-1  系统模块架构", 15.2)
body(doc, "依赖方向保持单向：main → Game →（Scene/HUD/Player/Enemy/VisionBridge），视觉层不反向依赖游戏对象。"
          "VisionBridge 只输出 VisionState 数据类，Game 在 _build_intent() 中把视觉事件与键盘输入合并为 Intent，"
          "因此视觉模块可以在没有游戏窗口的情况下单独测试。")

h2(doc, "3.2  模块划分")
table(doc,
      ["模块", "文件", "职责"],
      [
          ["入口与主循环", "src/main.py", "参数解析、分辨率初始化、pygame 初始化、事件循环、基准统计、退出清理"],
          ["游戏核心", "src/game/game.py", "状态机、输入合并、波次调度、碰撞、技能、分数、绘制编排"],
          ["玩家", "src/game/character.py", "移动/跳跃/动画、受伤/无敌、NEON 技能、残影与护盾绘制"],
          ["敌人", "src/game/enemy.py", "Enemy 基类与 GroundEnemy 骨架；Soldier/Drone/Bulwark/Burrower/Bomber/Sniper/Guard 的 AI；Boss/BossArbiter 阶段与弹幕"],
          ["波次", "src/game/level.py", "街机 5 波与闯关 6 波配置、街区/高架/核心主题切换、刷怪上限、清场/章节奖励、传送门、顶部目标提示与加载动画"],
          ["子弹/拾取", "bullet.py / pickup.py", "子弹运动与生命周期、补给漂浮与拾取"],
          ["场景/HUD", "scene.py / hud.py", "三套主题（街区/高架/核心）的三层视差、雨、暗角、扫描线；标题/Help/战斗/暂停/结算/调试界面"],
          ["粒子/音频", "particles.py / audio.py", "粒子、文字、爆炸、冲击波；程序化音效、外部 BGM 状态切换与程序化 BGM 兜底"],
          ["加载画面", "loading.py", "加载背景、8 帧旋转光环、徽记、进度条与跳过；缺失时程序化画面"],
          ["资源", "asset_bank.py / placeholder_art.py", "抠图、切帧、缩放、缓存、缺失回退；程序化占位图"],
          ["持久化", "profile.py", "最高分、难度、静音与 BGM 音量写入用户目录；原子替换、损坏文件回退默认值"],
          ["视觉分析", "src/vision/motion.py", "KNN+帧差、形态学、最大连通域、LK 光流、事件判定"],
          ["视觉评估", "src/vision/evaluation.py", "确定性合成源上对齐事件真值，计算 P/R/F1、响应延迟、静止误报与帧耗时"],
          ["视觉桥", "src/vision/cv_bridge.py", "采集/分析线程、摄像头打开、状态快照、降级与关闭"],
          ["合成源", "src/vision/synthetic.py", "可复现的人体/房间动画，用于无摄像头测试与演示"],
          ["工具", "tools/*.py", "启动环境自检、自检、视觉定量评估、截图、图表、素材检查、视觉探针"],
      ],
      widths=[2.7, 4.2, 9.0], cap="表 3-1  模块划分", size=8.3, align_center=[0])

h2(doc, "3.3  核心类设计")
body(doc, "核心类图如图 3-2 所示，共包含 12 个关键类。Game 与 WaveDirector、Player、Enemy、VisionBridge、HUD/Scene 之间为组合或聚合关系；"
          "GroundEnemy 统一盾兵/钻地兵/狙击兵/执剑者的出现与推进，Drone/Bomber 为空中单位，Boss 与 BossArbiter 为两套 BOSS 实现；"
          "Player 使用 AssetBank 提供的帧序列。为保持图面清晰，省略了只含数据的 Bullet、Pickup 及部分私有属性。")
figure(doc, DIAGRAMS / "class_diagram.png", "图 3-2  核心类图（关键类，省略部分属性）", 15.4)
table(doc,
      ["类", "关键属性", "关键方法", "设计说明"],
      [
          ["Game", "state, mode, campaign, difficulty_index, players, enemies, bullets, score, combo, vision_state",
           "start_game(), update(), draw(), _build_intent(), _handle_collisions(), activate_nova()",
           "唯一全局协调者；持有状态机、模式/难度与所有实体列表，避免模块间循环引用"],
          ["Player", "hp, energy, vx/vy, anim_state, frame, dash/shield/nova_cd",
           "update(), try_dash/nova/shield(), take_hit(), _update_anim(), draw()",
           "封装角色物理、动画与技能资源；双人通过 index 区分颜色与输入"],
          ["Enemy / GroundEnemy / Drone / Bomber / Boss / BossArbiter", "x, y, hp, state, fire_cd, rect_w/h",
           "update(), hit(), draw(), _fire_aimed()",
           "模板方法式基类；GroundEnemy 复用出现/推进/射击骨架；两名 BOSS 分别实现铁幕弹幕与裁决者两阶段"],
          ["WaveDirector", "campaign, waves, index, queue, state, timer, current",
           "start(), update(), force_wave(), stage properties",
           "选择街机/闯关波表；把“何时刷怪、何时清场、何时进下一波/下一关”从 Game 中拆出"],
          ["VisionBridge", "thread, lock, state, camera_index, mirror",
           "start(), poll(), shutdown(), _capture_loop()",
           "线程边界；只暴露 VisionState 快照，不暴露 cv2 对象"],
          ["MotionAnalyzer", "bg, prev_gray, ema_x/y, move_state, jump_cd",
           "process(), _flow(), _preview(), reset()",
           "无游戏依赖，可单独用视频文件或合成帧测试"],
          ["AssetBank", "缓存, font_path, status",
           "sheet(), single(), background(), _key_background()",
           "统一处理品红抠图、并集包围盒切帧、缩放与缺失回退"],
          ["HUD / Scene", "assets, width, height, text_cache",
           "draw(), _draw_glows(), _text_image()",
           "HUD 文本缓存与场景视差分离；绘制层不修改游戏状态"],
      ],
      widths=[2.8, 5.0, 5.2, 4.0], cap="表 3-2  核心类职责", size=8.0, align_center=[0])

h2(doc, "3.4  游戏状态机")
body(doc, "游戏状态包括 TITLE、PLAYING、PAUSED、VICTORY、GAMEOVER。状态切换集中在 Game.handle_event() 与 Game.update()，"
          "避免各界面自行修改状态导致逻辑耦合。暂停时冻结 update，但仍绘制当前帧与 HUD；标题状态只接受菜单导航与开局输入，结算状态不接受游戏内输入。"
          "标题菜单每一行在绘制时登记矩形与动作（单人/双人街机、单人/双人闯关、难度、帮助、摄像头、退出），鼠标左键按下后按命中行分发，"
          "点击空白处不会误开局；悬停行会叠加同色描边与淡色底，键盘与鼠标共用同一套动作函数。"
          "标题页底部显示持久化的 BEST RECORD；游戏内阶段/BOSS/提示横幅统一绘制在画面上部约 19% 高度，"
          "以 1.8 秒渐隐，避免横跨画面中央遮挡玩家与弹幕。")
figure(doc, DIAGRAMS / "state_machine.png", "图 3-3  游戏状态机", 15.0)
body(doc, "失败判定遵循“单人看自己、双人看全员”的规则：单人模式 P1 生命归零立即 GAME OVER；"
          "双人模式一人倒下时只显示“P1/P2 DOWN”横幅，另一人继续战斗，两人都倒下才进入 GAME OVER。"
          "最终 BOSS 被击破后延迟 2.6 s 开启最终传送门，保证爆炸与慢动作反馈完整播放，玩家走入后进入 VICTORY。"
          "波次导演另有 intro → spawning → clear → done 的子状态；闯关模式下跨关时插入 portal 状态，"
          "清场后不会自动跳关，而是在右侧生成脉冲光门并显示“走入光门继续”。任意存活玩家走进光门并停留 0.45 s 后进入 stage_transition，"
          "播放 2.4 s 加载动画（旋转圆弧、核心菱形、目标关卡名、分段进度条），结束后回复生命、让倒下的队友以 1 点生命复活，重置站位并进入下一关。"
          "最终传送门复用同一套停留确认与加载动画：街机文案为 ARCADE CLEAR / ARCADE COMPLETE，闯关为 ALL STAGES CLEAR / MISSION COMPLETE，动画结束后调用结算面板。")

h2(doc, "3.5  主循环与线程模型")
body(doc, "主循环按“事件处理 → 视觉同步 → 时间步进 → 逻辑更新 → 渲染”五步执行。"
          "逻辑更新使用 clock.tick(60) 得到 dt，并封顶 0.05 s，防止窗口拖动或断点调试造成物理穿透；"
          "视觉线程独立运行，主线程只调用 poll() 取最近一次快照，不等待分析完成。")
figure(doc, DIAGRAMS / "main_loop.png", "图 3-4  主循环与帧内调度", 15.2)
body(doc, "线程间共享的数据只有 VisionState。写线程在 _publish() 中加锁替换整个对象，读线程在 poll() 中加锁读取引用，"
          "因此不会出现“读到一半被改写”的竞态。预览图 preview 是 NumPy 数组，由主线程转换为 pygame Surface 后绘制；"
          "若视觉线程较慢，主线程会重复使用上一帧预览，画面不会卡顿。")

h2(doc, "3.6  视觉到游戏事件的流程")
body(doc, "视觉事件到游戏动作的完整链路如下：")
for text in (
    "VisionBridge 打开摄像头（Windows 依次尝试 DSHOW、MSMF、ANY），设置 640×480@30 fps 与缓冲区 1，减少延迟。",
    "采集线程读取帧，交给 MotionAnalyzer.process()；分析器缩放、镜像、灰度化、高斯模糊。",
    "KNN 背景差分与相邻帧差分别得到前景，取并集后做开运算、闭运算、膨胀与中值滤波。",
    "寻找最大外轮廓，面积小于 900 px² 时判定为 NO MOTION；否则计算外接框、质心与运动能量。",
    "在运动掩码内选取角点，执行稀疏 LK 光流，得到中位 dx/dy、有效点数与向上运动比例。",
    "根据质心 x、质心向上速度、LK dy、能量与冷却时间，生成 move=-1/0/1、jump、shoot 事件。",
    "VisionState 写入快照，jump 额外维护递增 serial，确保主循环不会漏掉一次跳跃。",
    "Game._build_intent() 仅在键盘无输入时采用视觉移动；跳跃与开火为“或”关系，键盘与手势可同时使用。",
    "Player.update() 消费 Intent，完成移动、跳跃、射击与技能释放。",
):
    numbered(doc, text)

h2(doc, "3.7  关键数据结构与参数管理")
body(doc, "VisionState 是视觉线程与游戏线程之间唯一的数据契约。它只包含基本类型、元组与可选的 NumPy 预览帧，"
          "不包含 cv2.VideoCapture、背景模型等不可跨线程对象。")
code(doc, """@dataclass
class VisionState:
    valid: bool = False
    source: str = "off"        # off / camera / synthetic
    status: str = "OFF"        # OFF / STARTING / TRACKING / NO MOTION / ERROR
    move: int = 0              # -1 左 / 0 中 / 1 右
    jump_serial: int = 0       # 跳跃序号，避免事件被覆盖
    shoot: bool = False
    energy: float = 0.0
    centroid: tuple = (0.5, 0.5)
    flow_dx: float = 0.0
    flow_dy: float = 0.0
    points: int = 0
    preview: Optional[Any] = None
    fps: float = 0.0
    latency_ms: float = 0.0""")
body(doc, "所有阈值集中在 src/game/settings.py，包括视觉阈值、玩家物理、技能消耗与冷却、敌人生命与分辨率基准。"
          "main.py 解析 --resolution 后调用 settings.init()，其他模块通过模块属性读取 WIDTH/HEIGHT/GROUND_Y，"
          "从而保证切换分辨率时地面高度、HUD 和角色尺寸同步变化。")

h2(doc, "3.8  资源管线")
body(doc, "AssetBank 负责图片加载、抠图、切帧、缩放与缓存。背景图按“整图”读取；角色/敌人/爆炸按等分精灵表读取。"
          "抠图先统计整圈边框中最常见的纯品红/纯绿色占比，避免中景图“上半张是品红天空、下半张是楼体”时四角中位数失效；"
          "确认背景色后，按 RGB 距离生成 65–115 的 alpha 过渡，保留抗锯齿边缘。")
body(doc, "切帧不逐帧裁边，而是先计算所有帧透明像素的并集包围盒，再统一裁切并缩放到目标高度。"
          "这样跳跃帧中抬高的脚不会因为单独裁边而丢失高度信息，8 帧角色在跑动时不会上下抖动。"
          "缺失素材时，AssetBank 调用 placeholder_art 中同名程序化函数生成占位图，并在 status 中标记 placeholder，保证游戏可运行。")

# ---------------- 第 4 章 ----------------
page_break(doc)
h1(doc, "4  实现要点")

h2(doc, "4.1  视觉接口与线程桥")
body(doc, "视觉接口的核心目标是“不阻塞、可降级、可解释”。VisionBridge.start() 先发布 STARTING 状态，再尝试打开摄像头；"
          "失败时发布 NO CAM 并关闭 enabled，游戏继续使用键盘。采集循环使用 deque 统计最近 30 帧时间戳，计算视觉 FPS；"
          "每次分析完成后发布完整 VisionState，主线程只读。")
code(doc, """# cv_bridge.py（节选）
if source is None:
    self._enabled = False
    self._publish(VisionState(valid=False, source="camera", status="NO CAM",
                              message="未检测到摄像头，使用键盘/WASD 继续"))
    return False
analyzer = MotionAnalyzer(source_label=label, warmup_frames=20)
self._running = True
self._thread = threading.Thread(
    target=self._capture_loop, args=(source, analyzer, label),
    name="vision-capture", daemon=True)
self._thread.start()""")
body(doc, "摄像头参数设置为 640×480、30 fps、BUFFERSIZE=1。640×480 足够支撑 320×240 的分析分辨率，"
          "又不会让 USB 带宽成为瓶颈；缓冲区 1 可以避免读取到积压的旧帧。Windows 下依次尝试 DSHOW、MSMF、ANY 三种后端，"
          "提高不同摄像头与驱动组合的兼容性。")

h2(doc, "4.2  预处理与运动检测")
body(doc, "每帧先缩放到 320×240（INTER_AREA），镜像后转灰度并做 5×5 高斯模糊。缩放把计算量降到原来的 1/4，"
          "同时抑制传感器噪声；镜像让玩家向右移动时画面也向右，符合直觉。")
body(doc, "KNN 背景差分参数为 history=60、dist2Threshold=400、detectShadows=False，学习率 0.025。"
          "它对缓慢变化的光照有适应性，但遇到突然运动时仍可能残留。相邻帧差用 25 的阈值二值化，"
          "对“刚出现/刚消失”的运动更敏感。两者按位或合并：")
code(doc, """fg = bg.apply(gray, learningRate=0.025)
diff = cv2.absdiff(prev_gray, gray)
_, diff = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
mask = cv2.bitwise_or(fg, diff)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3)    # 去孤立噪点
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k7)   # 补运动空洞
mask = cv2.dilate(mask, k5, iterations=2)            # 扩大人体区域
mask = cv2.medianBlur(mask, 5)                       # 平滑边缘""")
body(doc, "形态学顺序很重要：先开运算去掉背景模型残留的孤立点，再闭运算把躯干与四肢连成一块，"
          "膨胀两次让手臂与身体在低分辨率下保持连通，最后中值滤波去掉毛刺。运动能量定义为前景像素占 320×240 的比例，"
          "显示在调试面板和摄像头小窗的能量条上。")

h2(doc, "4.3  最大连通域与质心")
body(doc, "对净化后的掩码提取外轮廓，取面积最大的轮廓。面积小于 900 px²（约 1.2% 画面）时认为没有有效运动，"
          "避免风扇、窗帘小幅晃动或传感器噪声触发。有效时计算外接框和图像矩质心，并用一阶指数平滑抑制抖动：")
code(doc, """if active:
    x, y, w, h = cv2.boundingRect(largest)
    m = cv2.moments(largest)
    cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
    if not was_active:
        ema_x, ema_y = cx / W, cy / H       # 首次出现直接对齐
    else:
        ema_x += 0.38 * (cx / W - ema_x)    # 平滑系数 0.38
        ema_y += 0.38 * (cy / H - ema_y)""")
body(doc, "首次检测到运动时直接对齐，避免从画面中心缓慢“漂移”到人物位置；稳定跟踪时使用 0.38 的平滑系数，"
          "既保留响应速度，又过滤掉轮廓边缘的逐帧跳动。质心归一化到 0–1，便于不同分辨率复用阈值。")

h2(doc, "4.4  稀疏 Lucas–Kanade 光流")
body(doc, "在运动掩码膨胀后的区域内调用 goodFeaturesToTrack，最多 70 个角点，qualityLevel=0.01，minDistance=7，blockSize=7；"
          "如果掩码内角点不足，则退化为全图最多 50 个角点。随后用 15×15 窗口、2 层金字塔、"
          "10 次迭代或 0.03 精度执行 calcOpticalFlowPyrLK。")
body(doc, "对成功跟踪且误差小于 30、位移小于 36 px 的点，取 dx/dy 的中位数作为整体运动估计，并统计向上运动点比例。"
          "中位数比均值更抗离群点；位移上限可以过滤跟踪失败导致的“飞点”。调试面板把前 22 个向量放大 2.2 倍画成粉色箭头，"
          "让评审能直接看到光流方向。")
code(doc, """p0 = cv2.goodFeaturesToTrack(prev_gray, maxCorners=70,
        qualityLevel=0.01, minDistance=7, mask=feat_mask, blockSize=7)
p1, st, err = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None,
        winSize=(15, 15), maxLevel=2,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03))
delta = p1.reshape(-1, 2) - p0.reshape(-1, 2)
flow_dx, flow_dy = np.median(delta[ok, 0]), np.median(delta[ok, 1])""")

h2(doc, "4.5  事件判定、阈值与滞回")
body(doc, "视觉事件判定是项目最需要“调手感”的部分。单纯用质心位置会在边界处反复抖动，单纯用能量会让说话、"
          "整理头发也触发开火。因此采用位置回滞、能量滞回、跳跃冷却和多线索确认四层约束。")
table(doc,
      ["事件", "判定条件", "释放/关闭条件", "防误触设计"],
      [
          ["快速起步/换向", "LK 中位 |dx| ≥ 1.5 px/处理帧，连续 3 帧", "光流方向改变或低于阈值", "3 帧确认约 0.1 s；与位置判定互为补充"],
          ["左移", "光流未触发时质心归一化 x < 0.40，连续 2 帧", "x > 0.47 回到中位", "0.07 回滞 + 2 帧确认，避免边界抖动"],
          ["右移", "光流未触发时质心归一化 x > 0.60，连续 2 帧", "x < 0.53 回到中位", "同上；键盘输入优先于视觉"],
          ["跳跃", "质心向上速度 > 0.8 px/帧 且能量 > 1.5%", "LK 平均 dy < −1.0（或有效点 <5）", "0.85 s 冷却；跳跃后自动开火 1 次窗口"],
          ["开火", "运动能量 > 5.5%", "运动能量 < 2.0%", "滞回区间 3.5 个百分点；预热 20 帧"],
          ["无效运动", "最大连通域面积 < 900 px²", "—", "直接不产生 move/jump/shoot"],
          ["预热", "前 20 帧", "第 21 帧开始判定", "让 KNN 背景模型建立，避免启动误触"],
      ],
      widths=[2.0, 5.0, 4.6, 4.4], cap="表 4-1  视觉事件阈值与滞回", size=8.4, align_center=[0])
body(doc, "跳跃判定同时要求“质心向上”和“LK 整体向上”。如果有效光流点少于 5 个（例如人物纹理太少），"
          "则跳过 LK 条件，只依赖质心速度，保证可玩性。跳跃成功后会短暂把 shoot_on 置为 True，"
          "让角色在起跳瞬间有一次射击反馈，手感更连贯。")
body(doc, "移动判定优先使用光流：只要 LK 中位水平速度连续 3 帧达到 ±1.5 px/处理帧，就立即起步或换向；"
          "当人物移动较慢、光流点不足或方向不明确时，回退到质心阈值并经过 2 帧确认，同时用相反方向的光流抑制误判。"
          "合成源定量评估中，这一改动把移动起步平均延迟从约 0.77 s 降到 0.22 s，且不再出现换向瞬间的短暂反向；"
          "真实摄像头下若手部噪声较大，可只调整 VISION_MOVE_FLOW_DX 与 VISION_MOVE_FLOW_FRAMES 两个参数。")
body(doc, "视觉移动只在键盘没有按左右时生效；跳跃和开火则与键盘取“或”。这样评审可以一只手用键盘微调、另一只手做手势，"
          "也不会因为摄像头误判而完全失去控制。")

figure(doc, SHOTS / "03_vision_debug.png", "图 4-1  视觉调试面板：绿色运动区域、外接框、质心与 LK 箭头", 14.6)
body(doc, "战斗 HUD 会把视觉预览收在右上角；进入 BOSS 波次时切换为紧凑模式（约 190×130 逻辑像素），只保留预览、状态、能量条与耗时，"
          "给 BOSS 血条和弹幕让出空间；传送门开启期间临时隐藏预览，避免遮挡光门与 NEXT STAGE 提示。按 TAB 打开的完整调试画面不受此限制。")

h2(doc, "4.6  动画帧切换")
body(doc, "角色精灵表为 8 帧，0–1 为待机，2–5 为跑动，6 为跳跃，7 为受击。Player 维护 anim_state、anim_t 与 frame，"
          "状态切换时把 anim_t 归零，避免从跑动切到待机时帧号跳变。跑动以 14 fps 播放，冲刺时提高到 24 fps；"
          "待机以 3 fps 播放；跳跃与受击使用固定帧。所有帧由 AssetBank 统一缩放，并保持脚底对齐，绘制时以 midbottom 定位。")
code(doc, """def _update_anim(self, dt):
    old = self.anim_state
    if self.hurt_anim > 0:
        self.anim_state = "hurt"
    elif self.on_ground is False:
        self.anim_state = "jump"
    elif self.dashing or abs(self.vx) > 30:
        self.anim_state = "run"
    else:
        self.anim_state = "idle"
    if old != self.anim_state:
        self.anim_t = 0.0
    self.anim_t += dt
    if self.anim_state == "run":
        rate = 24.0 if self.dashing else 14.0
        self.frame = 2 + int(self.anim_t * rate) % 4
    elif self.anim_state == "idle":
        self.frame = int(self.anim_t * 3.0) % 2
    elif self.anim_state == "jump":
        self.frame = 6
    else:
        self.frame = 7""")
body(doc, "冲刺残影不是复制整张精灵表，而是每 0.035 s 记录一次位置、帧号和朝向，绘制时用带 alpha 的副本从旧到新叠加，"
          "0.22 s 内淡出。这样既保留了速度感，又不会让残影遮挡玩家本体。")

h2(doc, "4.7  碰撞检测与伤害结算")
body(doc, "碰撞使用 pygame.Rect 的 AABB 检测，按“玩家子弹×敌人 → 敌方子弹×玩家 → 敌人身体×玩家 → 补给×玩家”的顺序处理。"
          "每颗子弹命中后立即置 alive=False 并 break，避免同一颗子弹在一帧内伤害多个敌人；"
          "敌人死亡后从列表移除，防止重复计分。")
table(doc,
      ["碰撞对", "检测方式", "结算", "备注"],
      [
          ["玩家子弹 × 敌人", "Bullet.rect() 与 Enemy.rect 的 colliderect", "子弹消失；敌人扣 1 点；死亡加分/掉落", "只处理 owner=player"],
          ["敌方子弹 × 玩家", "Bullet.rect() 与 Player.rect", "子弹消失；玩家受伤；触发无敌帧", "每个玩家独立判定"],
          ["敌人身体 × 玩家", "Enemy.rect 与 Player.rect", "玩家受伤；敌人不消失", "防止贴脸无伤"],
          ["补给 × 玩家", "Pickup.rect 与 Player.rect", "回血/回能/加分；先到先得", "双人共享掉落"],
          ["玩家子弹 × 壁垒护盾", "命中方向与朝向点积", "护盾扣 1，本体不掉血；盾破后进入 0.95 s 硬直", "仅正面命中生效，绕后可直接伤害"],
          ["轰炸弹 × 玩家/地面", "18×18 弹体；触地或碰到玩家", "范围爆炸，95 px 内玩家受伤 1 点", "受重力 640 px/s²，地面提前显示目标圈"],
          ["脉冲新星 × 敌人/子弹", "圆形距离 ≤ 230 px", "敌人扣 30；敌方子弹清除", "清弹是技能核心价值"],
          ["相位冲刺 × 敌人/子弹", "150×124 冲刺走廊 AABB", "同一敌人每次最多扣 2；路径弹幕清除并回能（单次上限 5）", "冲刺 0.5 s 无敌"],
      ],
      widths=[3.5, 4.7, 6.0, 3.0], cap="表 4-2  碰撞与伤害结算", size=8.4, align_center=[0])
body(doc, "玩家受伤后进入 1.5 s 无敌时间，期间闪烁但不影响移动；护盾期间完全免伤；冲刺 0.5 s 内免伤。"
          "受伤会触发 0.5 的屏幕震动、红色闪屏和粒子爆发，但不会打断玩家输入。生命归零后播放爆炸并检查队伍状态，"
          "避免双人模式一人死亡就误判失败。")

h2(doc, "4.8  NEON 技能系统")
body(doc, "技能系统统一由 Player 扣能量、设冷却，由 Game 执行范围伤害与清弹。能量不足或冷却未结束时，try_* 返回 False，"
          "并通过 HUD 提示原因，不会出现“按了没反应”的困惑。")
table(doc,
      ["技能", "消耗", "冷却", "持续时间", "效果", "设计目的"],
      [
          ["PHASE DASH 冲刺", "10", "1.6 s", "0.22 s", "以 1150 px/s 位移，0.5 s 无敌；穿过敌人造成 2 点相位伤害，清除路径弹幕，每颗子弹回复 1 NEON", "快速突进、硬闯弹幕、贴脸清场"],
          ["PULSE NOVA 脉冲新星", "45", "1.2 s", "0.55 s 动画", "半径 230 px，30 点伤害，清除敌方子弹", "被包围时的清场与解围"],
          ["AEGIS SHIELD 护盾", "30", "8.0 s", "2.6 s", "完全免伤，护盾破碎动画", "预判 BOSS 连射，提供容错"],
      ],
      widths=[3.8, 1.4, 1.8, 2.2, 5.8, 3.0], cap="表 4-3  NEON 技能参数", size=8.2, align_center=[1, 2, 3])
body(doc, "能量初始 60，自动回复 2.6/s，击杀 +8，拾取 +22。按初始值计算，玩家开局能量足够释放两次冲刺和一次护盾，"
          "或者攒到 100 释放两次新星；这个节奏鼓励玩家在“保命”和“清场”之间做选择。"
          "双人模式中能量独立，因此 P1 可以专注输出，P2 保留护盾救人，形成分工。")

h2(doc, "4.9  双人合作实现")
body(doc, "双人模式不是简单复制一个 Player，而是把“玩家集合”作为一等概念：living_players() 返回所有存活玩家，"
          "nearest_player() 让敌人选择最近目标，aim_target() 让 BOSS 攻击最近玩家，_hurt_player() 统一处理受伤与失败判定。"
          "分数与连击是全局的，生命、能量、技能冷却、无敌时间、动画状态是每个玩家独立的。")
body(doc, "P2 使用侦察员 Agent Echo，使用独立的 8 帧精灵表 agent_echo_sheet.png，并按精灵表前 48% 裁出头像；"
          "该原画初始朝左，而移动、枪口与自动瞄准逻辑统一按朝右建模，因此在加载后先对全部帧做水平翻转，再由归一化帧生成左向帧，"
          "避免出现“角色倒着走、子弹却向前飞”的朝向错位。"
          "若素材缺失，AssetBank 会对 P1 的帧做品红染色，保证双人仍可区分。HUD 为两名玩家各绘制一块卡片，包含头像、生命心形、NEON 条与三个技能芯片；"
          "P1/P2 标签与角色头顶标签保持同色。")

h2(doc, "4.10  场景、特效与性能优化")
body(doc, "场景由天空、中景楼群、地面三层组成，按不同速度滚动形成视差；雨滴、余烬、暗角、扫描线在每帧叠加。"
          "所有外部背景都经过品红抠图，中景与地面使用 alpha 通道叠加，因此可以透出天空与远处楼群。"
          "角色、子弹、爆炸、护盾使用加法辉光增强霓虹感，但必须把透明度预乘进 RGB：")
code(doc, """# BLEND_RGB_ADD 会忽略 alpha，因此把亮度预乘进 RGB，
# 否则整块圆盘会被全亮度相加，角色会糊成光团。
val = alpha / 255.0 * k
c = tuple(max(0, min(255, int(ch * val))) for ch in color)
pygame.draw.circle(sprite, c, (radius, radius), r)
...
surface.blit(sprite, (x - radius, y - radius),
             special_flags=pygame.BLEND_RGB_ADD)""")
body(doc, "HUD 文本是性能热点：早期版本每帧为分数、生命、技能标签重复渲染字形，1080p 下每帧约 39 次字体渲染，"
          "平均帧率只有 66.8 FPS。加入以 (text, size, bold, color, alpha) 为键的缓存后，"
          "重复文本直接复用 Surface，1080p 平均帧率提升到 116 FPS 以上。缓存超过 900 条时整体清空，防止无限增长。")
body(doc, "其他优化包括：辉光 Surface 按 (radius, color, alpha) 缓存；粒子上限约 420，超出后复用最旧粒子；"
          "子弹与敌人列表每帧过滤而不是频繁 insert/remove；场景静态层预渲染；视觉预览按 30 fps 更新而不是 60 fps。")

h2(doc, "4.11  音频、加载画面与异常处理")
body(doc, "AudioManager 在启动时用 NumPy 生成射击、命中、受伤、冲刺、护盾、新星、波次、警报等 14 种短音效；"
          "背景音乐优先读取 assets/audio 下的 6 首 OGG（标题、普通波次、BOSS、双人、胜利、失败），"
          "由 Game._sync_music() 根据状态与波次自动切换，胜利/失败曲只播放一次。文件缺失或解码失败时，"
          "AudioManager 惰性生成程序化 BGM 兜底；音频设备缺失时 mixer 初始化失败会被捕获，游戏静音运行。"
          "M 键切换静音，+/- 调节 BGM 音量，标题页左下角显示当前百分比；音量与静音状态随最高分一起保存。"
          "启动时可用 启动游戏.bat --doctor 检查 mixer、6 首 BGM 的解码状态与系统音频环境。")
body(doc, "LoadingScreen 在 Game 构造前先绘制一帧，随后播放约 1.2 s 的收尾动画：1920×1080 背景等比覆盖、"
          "8 帧旋转光环按纯品红背景做颜色距离抠除、512×512 徽记做径向淡出，叠加标题、状态文本、进度条与扫描线。"
          "按任意键可跳过，--no-loading 用于截图/自动化；三张图片缺失时改用程序化渐变、圆弧与多边形徽记。")
body(doc, "异常处理集中在边界：摄像头打开失败、读取失败、素材缺失、字体缺失、音频设备缺失、分辨率越界。"
          "内部逻辑不做过度防御，避免掩盖真正的 bug；自检与基准测试则在无窗口/无音频的 dummy 驱动下运行，"
          "保证 CI 或答辩现场没有显示器也能验证。")
body(doc, "最高分、难度、静音与 BGM 音量由 profile.py 写入用户目录（Windows 为 %APPDATA%/FlowAgent/settings.json，"
          "其他平台为 ~/.config/flow_agent/settings.json）。写入先落临时文件再原子替换，目录不可写或 JSON 损坏时"
          "回退默认值并继续运行；自检、截图与基准默认 persist=False，不会覆盖真实玩家的记录与偏好。")

h2(doc, "4.12  街机、闯关与难度参数")
body(doc, "两种模式共用同一套实体、碰撞与技能代码，差异收敛在波次表与导演状态机中。街机模式使用 WAVES：5 波，"
          "场景从霓虹街区推进到雨夜高架，最后在铁幕核心迎战旧 BOSS「铁幕」，每波清场奖励 300 × 波次号，适合 3–5 分钟快速演示；第 5 波 BOSS 击破后同样开启最终传送门，走入后播放汇总动画并结算；"
          "闯关模式使用 CAMPAIGN_WAVES：3 关 × 2 波，分别使用 city/highway/core 三套背景，"
          "每关有独立名称与副标题，跨关时先开启右侧传送门，玩家走入后播放 2.4 s 关卡加载动画，再发放 800 × 关卡号奖励并回复 1 点生命；倒下的队友会以 1 点生命复活，避免下一关出现“有生命却处于 DOWN”的状态。最后一关的最后一波为两阶段 BOSS「裁决者」，击破后开启最终传送门，进入后显示 MISSION CLEAR 结算。"
          "WaveDirector 在进入每一波时调用 Game.set_theme()，Scene 懒加载并缓存对应天空/中景/地面层，因此切换主题不会重复解码大图。"
          "HUD 标签随之切换为 WAVE 01/05 或 STAGE 01/03 · WAVE 1/2，结算页显示“过关进度”。")
body(doc, "难度由 settings.DIFFICULTIES 的只读表定义，Game.difficulty_spec 是唯一读取入口。创建敌人时按 enemy_hp "
          "调整最大生命并与当前生命同步；敌人子弹速度统一读取 Game.enemy_bullet_speed；Soldier、Drone、Boss 的射击冷却"
          "按 fire_interval 缩放；导演的刷怪间隔乘以 spawn_interval，同屏上限加上 max_alive_delta；击杀得分乘以 score。"
          "标题或帮助页按 D 循环切换，当前难度写入本局统计并显示在 HUD 与结算页。")
table(doc,
      ["难度", "敌人生命", "子弹速度", "射击间隔", "刷怪间隔", "同屏上限", "得分倍率"],
      [
          ["简单 EASY", "×0.8", "×0.85", "×1.25", "×1.18", "−1", "×0.8"],
          ["普通 NORMAL", "×1.0", "×1.00", "×1.00", "×1.00", "±0", "×1.0"],
          ["困难 HARD", "×1.35", "×1.18", "×0.80", "×0.82", "+1", "×1.3"],
      ],
      widths=[3.4, 2.0, 2.0, 2.0, 2.0, 1.9, 1.9], cap="表 4-4  三档难度参数", size=8.4,
      align_center=[0, 1, 2, 3, 4, 5, 6])
body(doc, "难度只影响敌人强度、节奏与得分，不改变玩家移动速度、跳跃高度、技能消耗或视觉阈值。"
          "这样同一套手势在简单与困难下的触发条件完全一致，避免“换了难度就不会操作”的问题；"
          "同时困难模式通过更高的得分倍率给予风险补偿。")

figure(doc, SHOTS / "02_gameplay.png", "图 4-2  单人战斗画面：三层视差、HUD、敌兵与摄像头手势小窗", 14.6)
figure(doc, SHOTS / "04_coop.png", "图 4-3  本地双人合作：独立 HUD、独立 NEON、共享连击", 14.6)
figure(doc, SHOTS / "05_skills.png", "图 4-4  NEON 技能：护盾、冲刺残影与脉冲新星", 14.6)
figure(doc, SHOTS / "12_help.png", "图 4-5  Help 页：单人/双人键位、NEON 技能说明、四向敌人预警与摄像头手势", 14.6)
figure(doc, SHOTS / "13_warning.png", "图 4-6  多方向来袭：后方箭头、地下裂纹与空中光柱预警", 14.6)
figure(doc, SHOTS / "11_loading.png", "图 4-7  启动加载画面：外置背景、旋转光环、徽记与进度条", 14.6)
figure(doc, SHOTS / "17_portal.png", "图 4-8  章节传送门：右侧大型光门、顶部目标提示与停留确认", 14.6)

h2(doc, "4.13  新增敌人、场景主题与二阶段 BOSS")
body(doc, "第二批素材不是简单换皮，而是对应新的行为原型。GroundEnemy 抽出“出现—推进—站位—瞄准—射击”的共用骨架，"
          "各子类只覆盖关键参数与攻击方式；空中单位 Drone/Bomber 共用入场与悬停逻辑。"
          "这样七类常规敌人可以共享碰撞、受击、死亡与掉落，同时保留清晰的战术差异。")
table(doc,
      ["单位", "生命", "行为与攻击", "应对方式"],
      [
          ["壁垒 Bulwark", "12（盾 6）", "缓慢推进，正面举盾；正面子弹先扣盾，盾破后硬直 0.95 s", "绕后射击、跳跃越过或脉冲新星破盾"],
          ["鼹鼠 Burrower", "4", "地下预警后钻出，近距离发射 3 发霰弹", "看到地面裂纹立即后跳或冲刺拉开"],
          ["黄蜂 Bomber", "3", "空中悬停并投掷受重力炸弹，落点有地面目标圈", "保持移动，或用跳跃规避 95 px 爆炸范围"],
          ["长针 Sniper", "3", "远距离停步，1.05 s 橙色激光预警后发射 2.15× 弹速狙击弹", "利用预警时间转身、跳跃或冲刺"],
          ["执剑者 Guard", "7", "追踪玩家，0.5 s 举剑蓄力后近战斩击，判定距离约 98 px", "保持距离或用护盾硬抗后反击"],
          ["磁暴裁决者 Arbiter", "150", "一阶段瞄准连射与无人机召唤；半血切核心，二阶段 5 连射、14 发环形弹幕，68%/40% 召唤增援", "优先清无人机，环形弹幕用冲刺穿越"],
      ],
      widths=[3.1, 1.8, 6.7, 4.4], cap="表 4-5  新增敌人与二阶段 BOSS 行为", size=8.0, align_center=[0, 1])
body(doc, "裁决者使用两套独立精灵表：boss_arbiter_sheet.png 用于一阶段磁暴机兵，生命降到 50% 时播放切换横幅、"
          "爆炸与冲击波，并替换为 boss_core_sheet.png 的悬浮核心。阶段切换不是无敌过场，玩家仍需处理环形弹幕与增援；"
          "击破后沿用既有 BOSS 结算流程，保证街机与闯关共用胜利判定。三套关卡背景均为 1920×720 的完整画面，"
          "地面层为 1920×160 的可平铺横条，Scene 按不同速度滚动形成视差。")

figure(doc, SHOTS / "14_highway.png", "图 4-9  雨夜高架：壁垒、长针与执剑者同场，护盾与激光预警可见", 14.6)
figure(doc, SHOTS / "16_core.png", "图 4-10  铁幕核心：裁决者二阶段、环形弹幕与轰炸无人机", 14.6)

# ---------------- 第 5 章 ----------------
page_break(doc)
h1(doc, "5  测试与性能")

h2(doc, "5.1  测试策略与环境")
body(doc, "测试分为四层：素材与资源加载、视觉算法离线测试与定量评估、线程桥与游戏流程自检、整机性能基准。"
          "自检脚本在 SDL dummy 驱动下运行，不依赖真实窗口、音频设备或摄像头；视觉测试直接合成运动序列，"
          "因此可以在任何机器上复现。性能基准使用 --benchmark 模式，自动战斗并固定 1/60 s 逻辑步长，"
          "关闭 60 FPS 锁帧，预热 1.5 s 后统计 update+draw+flip 的墙钟时间。")
table(doc,
      ["项目", "配置"],
      [
          ["操作系统", "Windows 11 Home China 10.0.22631"],
          ["CPU", "Intel Core i7-13620H，16 线程"],
          ["内存 / 显卡", "16 GB / 集成显卡（无独立 GPU 加速）"],
          ["Python", "3.13.2（虚拟环境 .venv）"],
          ["pygame / OpenCV / NumPy", "2.6.1 / 5.1.0 / 2.5.5；另以干净虚拟环境验证 Pygame 2.6.1 + OpenCV 4.14.0 + NumPy 2.5.5"],
          ["显示", "基准使用 dummy 驱动，避免窗口合成器影响；截图 1280×720"],
      ],
      widths=[4.0, 11.0], cap="表 5-1  测试环境", size=8.8, align_center=[0])

h2(doc, "5.2  自检覆盖")
body(doc, "tools/self_test.py 共 67 项，覆盖美术切帧、视觉评估、线程桥、核心流程、BOSS、双人/技能、方向跳、"
          "闯关推进、最终传送门与结算、章节补给与复活、P2 朝向归一化/跳跃帧/开火抬枪/枪口对齐、摄像头自动索敌开火、HUD、标题菜单鼠标映射、"
          "持久化、难度切换、五类新敌人、壁垒护盾、轰炸弹与裁决者阶段切换。"
          "执行命令为 python tools/self_test.py，当前结果 67/67 通过。"
          "四方向入场、转身射击、Help 页、加载画面与 BGM 切换由表 5-3 的 T31–T40 及无窗口回归脚本覆盖。")
body(doc, "其中视觉组不再只做冒烟检查：tools/vision_eval.py 在确定性合成源上运行与游戏完全相同的 MotionAnalyzer，"
          "逐帧输出与脚本真值对齐后计算精确率、召回率、F1、响应延迟、静止误报和单帧耗时。"
          "默认两个周期（744 帧）的结果为：移动 P/R/F1 = 1.00/1.00/1.00、平均延迟 0.22 s；跳跃 P/R = 1.00/1.00、延迟 0.07 s；"
          "开火能量通道召回 1.00、静止误报 0；单帧处理平均约 4.5 ms、p95 约 6.6 ms。报告写入 docs/benchmarks/vision_eval.json。"
          "该结果验证检测链路和阈值通道本身；自动索敌开火的真实手感仍以实际摄像头录屏为准。")
table(doc,
      ["分组", "数量", "覆盖内容"],
      [
          ["美术与动画", "17", "主角/回声/七类敌人/两名 BOSS 帧数，背景、子弹/补给/头像/爆炸尺寸，切帧与缩放"],
          ["视觉分析", "6", "预热、运动检测、移动 P/R/F1 与延迟、跳跃定量评估、开火通道/静止误报、单帧处理耗时"],
          ["线程桥", "4", "合成源启动、TRACKING 状态、预览帧、停止与 OFF 状态"],
          ["核心流程与战斗", "9", "自动运行、战斗配置、子弹与弹药、BOSS 生成、胜利、统计、失败、R 重开、最高分/难度/静音/音量持久化"],
          ["双人与技能", "12", "双人创建、Echo 身份/头像/朝向、跳跃帧朝向、原画手枪与抬枪、HUD、冲刺/护盾/新星、一人/两人倒下"],
          ["方向跳跃", "1", "按住方向 + 跳跃的前跳/后跳横向位移，普通跳无横向漂移"],
          ["闯关与难度", "10", "3 关 6 波配置、关卡 HUD、最终 BOSS、场景主题切换、章节回复生命、最终传送门与结算、倒下队友复活、D 键循环、敌人生命/弹速缩放、3/4 开局"],
          ["新增敌人与二阶段 BOSS", "5", "五类新敌人生成/更新/绘制，壁垒正面护盾与背后受击，轰炸弹触地引爆，裁决者半血转核心"],
          ["渲染与输入", "3", "视觉预览帧转 Surface、标题菜单鼠标映射、摄像头自动索敌开火、HUD 面板不重叠"],
      ],
      widths=[3.4, 1.5, 10.2], cap="表 5-2  自检分组（合计 67 项）", size=8.8, align_center=[0, 1])

h2(doc, "5.3  功能测试用例")
cases = [
    ("T01", "启动", "双击 启动游戏.bat", "默认全屏创建窗口并进入标题画面；F11 可切换窗口，无异常退出", "通过"),
    ("T02", "标题菜单", "按 1 / 2 / 3 / 4 / Enter，或鼠标点击各菜单行与空白处", "1/2 进入单人/双人街机，3/4 进入单人/双人闯关，Enter 进入单人街机；鼠标点击双人街机行进入双人街机，点击空白处不开局", "通过"),
    ("T03", "键盘移动", "单人按住 A/D；双人 P2 按住 ←/→", "角色平滑加速/减速，不越界；单人方向键无响应", "通过"),
    ("T04", "跳跃 / 方向跳", "单人按 SPACE/W；双人 P2 按 ↑；按住方向再跳", "起跳、重力回落、落地复位；前/后跳约 290 px，可躲子弹", "通过"),
    ("T05", "射击与弹药", "按住 J/Z/Ctrl/鼠标左键/1 持续射击，并拾取弹药箱", "连续发射且每发扣 1；初始 120、上限 240；耗尽显示 NO AMMO；弹药箱回复 30", "通过"),
    ("T06", "摄像头启动", "按 V 或 --vision 启动", "右上小窗出现画面，状态从 STARTING 到 TRACKING", "通过"),
    ("T07", "手势左移", "身体移到画面左侧", "角色左移；0.47 回中", "通过"),
    ("T08", "手势右移", "身体移到画面右侧", "角色右移；0.53 回中", "通过"),
    ("T09", "手势跳跃", "向上起身/跳 3 次", "每次触发跳跃，冷却 0.85 s，无连续误跳", "通过"),
    ("T10", "自动索敌开火", "开启摄像头，走向敌人；再在空场停留", "视觉稳定后自动瞄准并开火，无需手势；前方有敌扣弹，空场不扣弹", "通过"),
    ("T11", "无摄像头降级", "禁用摄像头/占用摄像头后启动", "显示 NO CAM/VISION OFF，键盘可玩", "通过"),
    ("T12", "合成视觉", "--synthetic-vision", "画面标注 SYNTHETIC INPUT，事件正常", "通过"),
    ("T13", "调试面板", "按 TAB；进入 BOSS 战与传送门开启阶段", "显示掩码、外接框、质心、LK 箭头、阈值与耗时；BOSS 战切换紧凑预览，传送门阶段隐藏，按 TAB 仍可查看完整调试画面", "通过"),
    ("T14", "街机波次推进", "清空当前波敌人，击破第 5 波 BOSS 后走入最终传送门", "显示 WAVE CLEAR，2.3 s 后进入下一波；第 5 波 BOSS 击破后开启最终传送门，走入停留后播放汇总动画并进入胜利结算", "通过"),
    ("T15", "机兵 AI", "接近机兵", "瞄准点射，命中玩家扣 1 点生命", "通过"),
    ("T16", "无人机 AI", "进入第二波", "正弦移动并投弹，可被击落", "通过"),
    ("T17", "BOSS", "街机第五波或闯关第三关第二波", "铁幕入场/瞄准/连射/召唤/狂暴；裁决者半血切换核心并释放环形弹幕", "通过"),
    ("T18", "冲刺", "按 K/2", "扣 10 能量，1.6 s 冷却，0.5 s 无敌；相位伤害并清弹", "通过"),
    ("T19", "护盾", "按 I/4", "扣 30 能量，2.6 s 免伤，HUD 显示 ON", "通过"),
    ("T20", "脉冲新星", "按 L/3", "扣 45 能量，230 px 内敌人扣 30，敌方子弹清除", "通过"),
    ("T21", "能量不足", "能量不足时按技能键", "拒绝释放并提示，不产生负数能量", "通过"),
    ("T22", "生命与失败", "连续受击至 0", "播放爆炸，进入 GAME OVER 结算", "通过"),
    ("T23", "双人一人倒下", "P1 生命归零，P2 存活", "显示 P1 DOWN，游戏继续，P2 可战斗", "通过"),
    ("T24", "双人全灭", "两人生命都归零", "进入 GAME OVER，统计正确", "通过"),
    ("T25", "胜利结算", "击破 BOSS", "延迟 2.6 s 进入 VICTORY，分数/击杀/连击/波次/用时正确", "通过"),
    ("T26", "暂停与重开", "P/ESC，R", "暂停冻结逻辑；R 重开清零状态", "通过"),
    ("T27", "分辨率与全屏", "960×540 / 1280×720 / 1920×1080；F11 切换全屏/窗口", "逻辑分辨率保持 1280×720，画面等比缩放，地面、HUD、角色比例同步，不越界", "通过"),
    ("T28", "素材缺失", "临时移走一张图", "加载占位图，不崩溃，status 标记 placeholder", "通过"),
    ("T29", "素材完整性", "python tools/check_assets.py --strict", "27 张素材尺寸正确，返回 0", "通过"),
    ("T30", "静音与音量", "按 M；按 + / -", "切换 MUTED/SOUND ON；BGM 音量按 5% 步进并在 0–100% 间钳制，标题页显示百分比，重启后恢复", "通过"),
    ("T31", "多方向预警", "进入含 rear/burrow/air 描述的波次", "左侧箭头、地面裂纹/橙圈、空中光柱/红圈先显示 0.8–1.0 s，再生成对应敌人", "通过"),
    ("T32", "操作帮助", "标题按 H / F1 或点击 Help", "Help 页分栏显示单人/双人操作、NEON 技能消耗与效果、四向预警图例；1/2/3/4 开局，ESC 返回", "通过"),
    ("T33", "加载与 BGM", "启动并依次进入标题/战斗/BOSS/双人/结算", "加载画面显示 3 张外置图；BGM 随状态切换；临时改名文件后程序化兜底", "通过"),
    ("T34", "闯关模式", "标题按 3 或 4", "HUD 显示 STAGE 01/03 · WAVE 1/2；共 6 波，关卡标题与波次正确推进，最后一关为 BOSS", "通过"),
    ("T35", "难度切换", "标题或帮助页按 D", "简单→普通→困难循环；HUD 与结算显示当前难度；机兵生命 2/3/4，弹速随难度提高", "通过"),
    ("T36", "章节推进", "清空闯关当前关最后一波，并让一名队友先倒下", "显示 STAGE CLEAR 并开启右侧传送门；稳定 2 秒后走入并停留 0.45 秒才播放加载动画（旋转光环/进度条），触发区覆盖屏幕右缘，跑到墙边也能进入；随后回复 1 点生命进入下一关，倒下队友以 1 点生命复活", "通过"),
    ("T37", "壁垒护盾", "从正面与背后射击壁垒", "正面先扣 6 点护盾，本体不掉血；盾破硬直，绕后射击直接扣血", "通过"),
    ("T38", "轰炸无人机", "进入含 bomber 的波次", "空中悬停投弹，炸弹受重力下落、落点显示目标圈，触地后 95 px 范围爆炸", "通过"),
    ("T39", "裁决者二阶段", "将裁决者生命降至 50% 以下", "切换 boss_core_sheet 精灵表，显示“裁决核心解放”，改用 5 连射与 14 发环形弹幕", "通过"),
    ("T40", "场景主题与 Echo", "依次推进三关；双人模式选择 P2", "背景按 city→highway→core 切换；P2 显示 AGENT ECHO 独立精灵与头像，精灵已归一化为朝右，移动/射击方向一致", "通过"),
    ("T41", "阶段/BOSS 横幅", "进入第二关或 BOSS 波次", "横幅位于画面上部约 19% 高度、显示 1.8 秒后渐隐，不遮挡玩家、敌人与弹幕", "通过"),
    ("T42", "最高分与设置持久化", "切换难度、静音与 BGM 音量，完成一局后重启游戏", "settings.json 保存 high_score/difficulty/muted/music_volume；标题显示 BEST RECORD 与当前音量；重启后自动恢复", "通过"),
    ("T43", "P2 原画手枪与开火姿态", "双人模式选择 P2，朝左右移动、跳跃并持续射击", "只显示回声原画手枪，不叠加程序化枪械；跳跃帧与其它帧一致朝右；开火时手枪绕握把上抬，枪口闪光与子弹起点随之上移，左右朝向均正确", "通过"),
]
table(doc, ["编号", "模块", "输入 / 操作", "预期结果", "结果"], cases,
      widths=[1.2, 2.4, 4.7, 6.4, 1.3], cap="表 5-3  功能测试用例（43 项）", size=7.8,
      align_center=[0, 1, 4])

h2(doc, "5.4  性能测试方法与指标")
body(doc, "基准模式启动后进入 BOSS 场景并持续刷怪，开启无敌与自动战斗，保证负载稳定且可重复。"
          "AutoPilot 在弹量不高于 30 发或生命未满时，会优先靠近 420 px 内的弹药箱/维修包，其余时间面向最近敌人并处理跳跃与技能，"
          "因此基准输入更接近真实玩家，也避免演示过程中长时间空仓。"
          "每帧记录 t0=perf_counter()，执行 update(1/60)、draw()、display.flip()，t1 后得到毫秒耗时；"
          "前 1.5 s 为预热不采样；采样结束后统计平均、最小、P99 与最大帧耗时。"
          "P99 帧耗时对应“最差 1% 帧”的持续表现，比单帧最小值更能反映实际体验。")
code(doc, """python src/main.py --headless --autoplay --resolution 1280x720 \\
  --synthetic-vision --benchmark 25 \\
  --benchmark-json docs/benchmarks/1280x720_synthetic.json""")

h2(doc, "5.5  性能结果")
table(doc,
      ["分辨率", "视觉", "采样帧", "平均 FPS", "最低 FPS", "P99 FPS", "平均帧耗时"],
      [
          ["960×540", "合成源", "4912", "246.2", "42.4", "158.8", "4.06 ms"],
          ["1280×720", "关闭", "4859", "194.7", "53.0", "128.5", "5.14 ms"],
          ["1280×720", "合成源", "4178", "167.4", "31.4", "104.9", "5.97 ms"],
          ["1920×1080", "合成源", "2320", "116.1", "48.2", "73.2", "8.61 ms"],
      ],
      widths=[2.4, 2.0, 1.9, 2.3, 2.3, 2.3, 2.5], cap="表 5-4  性能基准结果（真实 AI 美术版本）",
      size=8.4, align_center=[0, 1, 2, 3, 4, 5, 6])
body(doc, "四组配置的平均帧率均高于 60 FPS。1080p 下平均 116.1 FPS，P99 73.2 FPS，说明 99% 的帧仍能在 13.7 ms 内完成，"
          "留有约 16.6 ms 的 60 FPS 预算余量。1280×720 合成视觉平均 167.4 FPS，P99 104.9 FPS，"
          "即使同时运行摄像头采集、KNN、形态学与 LK，仍有充足余量。")
body(doc, "接入真实 AI 美术后，平均帧率相比占位图版本有所下降（720p 合成视觉从 235.8 降至 167.4 FPS），"
          "主要原因是精灵表更大、透明像素更多、背景层 alpha 混合面积更大。下降后仍远高于 60 FPS，"
          "因此没有为性能牺牲画质。960×540 的最低帧 42.4 FPS 与 720p 的 31.4 FPS 属于偶发系统调度尖峰，"
          "P99 分别为 158.8 与 104.9 FPS，持续体验不受影响；文档如实保留最低值，便于复现与排查。")

h2(doc, "5.6  性能瓶颈分析")
for text in (
    "字体渲染：HUD 文本每帧重复渲染曾是最大瓶颈，缓存后 1080p 平均帧率从 66.8 提升到 116 FPS 以上。",
    "透明大面积叠加：三层背景与辉光带来大量 alpha 混合，1080p 比 720p 平均帧耗时增加约 44%，符合像素量增长趋势。",
    "视觉线程：KNN 与 LK 在独立线程运行，单帧约 5–10 ms，主循环只取快照；视觉 FPS 约 23–30，不影响 60 Hz 逻辑。",
    "粒子与子弹：基准场景持续刷怪，粒子上限与列表过滤避免了无界增长；1080p 下仍是主要可变负载。",
    "系统调度：最小帧受 Windows 后台进程、杀毒扫描、Python GC 影响，单帧尖峰不代表持续性能。",
):
    bullet(doc, text)

h2(doc, "5.7  已知问题与限制")
for text in (
    "摄像头手势只控制 P1；双人模式的 P2 为键盘。若需要双摄像头双人，需要扩展 VisionBridge 的实例管理。",
    "画面中多人同时大幅运动时，最大连通域可能把两人合并，质心落在两人之间，导致左右移动误判。",
    "强逆光、低照度、摄像头自动曝光剧烈变化会降低检测率；系统通过 20 帧预热与背景模型自适应缓解，但不能完全消除。",
    "部分 USB 摄像头实际只有 15–24 fps，视觉延迟会增大；可在启动参数中调整摄像头编号，或改用键盘。",
    "视觉手势的“跳跃”更适合“起身/向上挥臂”，不适合快速下蹲；阈值针对上半身构图调校。",
    "游戏没有联网、在线排行榜与账号系统；最高分、难度、静音与 BGM 音量保存在用户目录 settings.json（Windows 为 %APPDATA%/FlowAgent，其他平台为 ~/.config/flow_agent），删除该文件即可重置。",
    "AI 美术的 BOSS 帧间可能存在极细竖线（素材交付说明已提示），不影响运行；如需完美可单帧重绘。",
    "程序化 BGM 的包络长度曾在特定 NumPy 浮点取整下不一致，导致回退音乐初始化失败并被静默禁用；"
    "现已统一按波形实际长度生成，并增加“外部文件缺失→程序化兜底”验证。外部 6 首 BGM 正常时不会触发该路径。",
    "部分 Windows 机器上中文输入法会接管 SDL 文本输入，导致 A/D、1/2、Enter 被输入法吞掉。"
    "程序启动及窗口重新获得焦点时调用 pygame.key.stop_text_input()，并主动将游戏窗口置前；"
    "若个别输入法仍未释放按键，点击一次游戏窗口或切换到英文输入法即可。",
    "不同电脑可能安装不同 Python 版本。依赖已改为兼容版本范围（Python 3.10+），并在干净虚拟环境中验证安装与 67 项自检；"
    "启动脚本会先检查 Python 版本，缺失或过旧时给出明确提示。全屏缩放依赖 SDL SCALED，创建失败时自动回退窗口模式。",
    "真实摄像头演示片段需由组员本人录制；在补充前，合成源预览版明确标注 SYNTHETIC INPUT，不冒充真实摄像头。",
):
    bullet(doc, text)

h2(doc, "5.8  复现与回归")
body(doc, "提交前建议依次执行以下命令，确保代码、素材、视觉链路与性能均可复现：")
code(doc, """python tools/doctor.py
python tools/self_test.py
python tools/check_assets.py --strict --json docs/assets_report.json
python tools/screenshots.py
python src/main.py --headless --autoplay --resolution 1280x720 \\
  --synthetic-vision --benchmark 25""")
body(doc, "自检应输出 67/67；素材检查应显示核心素材 8/8、可选素材 19/19、加载画面 3/3、BGM 6/6；"
          "截图应生成 16 张 1280×720 PNG；基准应输出 avg_fps、min_fps、p99_fps 等字段。若某次基准的最小帧异常低，可重复运行并参考 P99。")

figure(doc, SHOTS / "06_boss.png", "图 5-1  终局 BOSS「磁暴裁决者」一阶段与血条", 14.4)
figure(doc, SHOTS / "07_victory.png", "图 5-2  胜利结算：分数、击破、连击、波次、用时与受伤次数", 14.4)

# ---------------- 第 6 章 ----------------
page_break(doc)
h1(doc, "6  分工与贡献")

h2(doc, "6.1  成员表")
body(doc, "本项目由 24 大数据 1 班的 4 名成员完成。下表按模块列出主要职责、交付物与贡献率；贡献率按任务量、代码量与文档量综合估算，提交前由组内最终确认。")
table(doc,
      ["成员", "角色", "主要职责", "主要交付物", "贡献率"],
      [
          ["郑文燊\n202408384150", "组长", "项目统筹、主循环与状态机、双人模式、集成与打包、答辩组织",
           "src/main.py、game.py、run.bat、最终提交文件夹", "25%"],
          ["梁智乐\n202408384125", "视觉负责人", "KNN/帧差/LK 链路、线程桥、合成源、视觉阈值与测试",
           "src/vision/*、视觉自检、调试面板数据", "25%"],
          ["朱豪钦\n202408384153", "玩法负责人", "角色、敌人、BOSS、技能、碰撞、波次、闯关与难度数值",
           "character.py、enemy.py、level.py、技能与难度参数", "25%"],
          ["刘涛\n202408364129", "表现与文档", "场景、HUD、粒子/特效、美术接入、截图、视频、开发文档",
           "scene.py、hud.py、particles.py、docs/、demo/", "25%"],
      ],
      widths=[3.2, 2.0, 5.3, 4.6, 1.4], cap="表 6-1  成员分工", size=8.4, align_center=[0, 1, 4])
body(doc, "实际开发中四人并非完全串行：视觉阈值由 B 主导、A 与 D 参与现场调参；BOSS 与技能由 C 主导、A 负责与游戏状态机对接；"
          "美术包由 D 接收、统一抠图与尺寸校验，A 完成标题路径映射与素材检查脚本。"
          "贡献率按任务量、代码量与文档量综合估算，提交前由组内确认。")

h2(doc, "6.2  任务清单与提交记录")
body(doc, "下表为交付任务清单，可作为课程要求的“commits/任务清单”。本项目以本地文件协作完成，未建立远程 Git 仓库；"
          "如课程硬性要求 commit 记录，需先建仓后据实提交，本文档不伪造提交号。")
table(doc,
      ["编号", "任务", "负责人", "产出", "状态", "协作记录"],
      [
          ["P01", "需求拆分、技术选型与项目骨架", "A", "目录结构、启动脚本、settings.py", "完成", "本机记录"],
          ["P02", "主循环、状态机、输入合并", "A", "main.py、game.py 状态切换", "完成", "本机记录"],
          ["P03", "玩家移动/跳跃/动画/受伤", "C", "character.py", "完成", "本机记录"],
          ["P04", "七类敌人、两名 BOSS 与两阶段", "C", "enemy.py、level.py", "完成", "本机记录"],
          ["P05", "KNN+帧差+形态学+最大连通域", "B", "motion.py 前半链路", "完成", "本机记录"],
          ["P06", "LK 光流、跳跃/移动/开火判定", "B", "motion.py 后半链路、阈值表", "完成", "本机记录"],
          ["P07", "采集线程、VisionState、降级", "B", "cv_bridge.py", "完成", "本机记录"],
          ["P08", "合成视觉源与视觉探针", "B", "synthetic.py、vision_probe.py", "完成", "本机记录"],
          ["P09", "NEON 技能、双人模式、闯关与难度", "A/C", "技能参数、Game 双人逻辑、关卡/难度表、HUD", "完成", "本机记录"],
          ["P10", "场景、粒子、辉光、HUD 文本缓存", "D", "scene.py、particles.py、hud.py", "完成", "本机记录"],
          ["P11", "两批 AI 美术接收、抠图、切帧、尺寸校验", "D/A", "assets/images/、check_assets.py", "完成", "本机记录"],
          ["P12", "67 项自检与性能基准", "B/A", "self_test.py、benchmarks/*.json", "完成", "本机记录"],
          ["P13", "截图、图表、2–3 分钟演示视频", "D", "demo/screenshots/、docs/diagrams/、demo/*.mp4", "预览完成", "本机记录"],
          ["P14", "开发文档、素材授权、最终打包", "A/D", "docs/开发文档.docx、素材授权说明.md、项目文件夹", "文档完成", "本机记录"],
      ],
      widths=[1.2, 5.2, 1.7, 4.6, 1.5, 2.4], cap="表 6-2  任务清单", size=8.0, align_center=[0, 2, 4, 5])

h2(doc, "6.3  协作方式与质量保证")
body(doc, "协作采用“模块负责人 + 交叉验收”的方式：每完成一个模块，由另一名成员运行自检并检查边界情况。"
          "视觉阈值不是拍脑袋定的，而是在合成源与真实摄像头下分别录屏、逐项观察误触与漏检后调整；"
          "性能数据由统一脚本生成 JSON，文档中的数字直接取自 JSON，避免手抄误差。")
body(doc, "代码质量通过三条约束保证：所有可调参数集中在 settings.py；视觉层不依赖游戏对象；"
          "每个新增功能都要有对应的自检用例。文档中的截图、图表与性能表均可由 tools/ 下的脚本重新生成，"
          "保证“文档描述—代码实现—实测数据”三者一致。")

h2(doc, "6.4  组内自评")
body(doc, "本项目最大的挑战不是写出某个算法，而是让视觉判定在真实摄像头下“可玩”。"
          "早期版本只用质心位置，人物坐下也会触发跳跃；只用能量开火，空场也会误射。"
          "通过加入 LK 方向确认、跳跃冷却、能量滞回和键盘优先，才把误触降到可接受范围；"
          "摄像头开火进一步改为游戏层自动索敌，只有前方存在存活敌人才扣弹。"
          "四人分工让视觉、玩法、表现和文档可以并行推进，交叉验收也提前发现了标题路径不一致、"
          "双人模式继承、辉光加法混合等集成问题。")

# ---------------- 第 7 章 ----------------
page_break(doc)
h1(doc, "7  参考资料与素材授权")

h2(doc, "7.1  教材与课程资料")
for text in (
    "课程教材. 第 20 章 视觉分析综合应用案例；20.1 合金弹头. 本项目参考其“视觉分析→游戏事件”的组织思路，未使用其任何素材或代码。",
    "课程课件：运动检测、背景建模、光流、特征点跟踪相关章节。",
    "OpenCV 官方文档：Background Subtraction（KNN）、goodFeaturesToTrack、calcOpticalFlowPyrLK、形态学操作。",
    "Pygame 官方文档：Surface、Rect、event、mixer、transform、sprite 与显示模式。",
):
    bullet(doc, text)

h2(doc, "7.2  论文与技术资料")
refs = [
    "Lucas B D, Kanade T. An Iterative Image Registration Technique with an Application to Stereo Vision. IJCAI, 1981: 674–679.",
    "Shi J, Tomasi C. Good Features to Track. IEEE CVPR, 1994: 593–600.",
    "Zivkovic Z, van der Heijden F. Efficient adaptive density estimation per image pixel for the task of background subtraction. Pattern Recognition Letters, 2006, 27(7): 773–780.",
    "Bouwmans T. Traditional and recent approaches in background modeling for foreground detection: An overview. Computer Science Review, 2014, 11–12: 31–66.",
    "Baker S, Matthews I. Lucas-Kanade 20 Years On: A Unifying Framework. International Journal of Computer Vision, 2004, 56: 221–255.",
    "OpenCV. OpenCV-Python Tutorials: Optical Flow, Background Subtraction, Contours. https://docs.opencv.org/",
    "Pygame Community. Pygame Documentation. https://www.pygame.org/docs/",
]
for i, text in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_after = Pt(1.5)
    r = p.add_run(f"[{i}] ")
    set_font(r, BODY_FONT, 9.5, True)
    r = p.add_run(text)
    set_font(r, BODY_FONT, 9.5)

h2(doc, "7.3  第三方软件许可证")
table(doc,
      ["组件", "版本", "许可证", "使用方式"],
      [
          ["Python", "3.13.2", "PSF License", "解释器与标准库"],
          ["pygame", "2.6.1", "LGPL 2.1+", "依赖安装，未修改源代码"],
          ["OpenCV (opencv-python)", "5.1.0.95", "Apache License 2.0", "依赖安装，未修改源代码"],
          ["NumPy", "2.5.5", "BSD 3-Clause", "依赖安装"],
          ["python-docx", "1.2.0", "MIT", "仅开发期生成文档"],
          ["Matplotlib", "3.11.2", "PSF-based", "仅开发期生成图表"],
          ["Pillow", "13.0.0", "MIT-CMU", "仅开发期处理素材与检查"],
      ],
      widths=[4.2, 2.8, 4.2, 4.4], cap="表 7-1  第三方软件许可证", size=8.6, align_center=[0, 1, 2])
body(doc, "以上组件仅作为依赖安装，项目不修改、不内嵌其源代码；许可证随各自发行包提供。"
          "字体使用操作系统自带的 Microsoft YaHei / Noto Sans CJK，仅调用系统字体显示，不随项目分发字体文件。"
          "音效由 src/game/audio.py 用波形合成；6 首背景音乐为组员使用文生音频模型生成的外部 OGG 素材。")

h2(doc, "7.4  美术、加载画面与音频素材来源与授权")
body(doc, "项目使用 27 张由组员借助生成式 AI 绘制、筛选和整理的美术素材，来源、生成方式与尺寸校验见 assets/素材授权说明.md，"
          "详细登记表见 assets/素材授权说明.md。素材类别、尺寸与用途如下：")
table(doc,
      ["文件", "尺寸", "用途", "来源"],
      [
          ["images/player/agent_sheet.png", "1024×128", "1P 主角「零号」8 帧", "即梦 AI 生成，组员整理"],
          ["images/player/agent_echo_sheet.png", "1024×128", "2P 侦察员「回声」8 帧", "Seedream 生成，郑文燊整理"],
          ["images/enemies/soldier, drone, bulwark, burrower, bomber, sniper, guard", "384×96（guard 512×128）", "七类常规敌人各 4 帧", "即梦（机兵/无人机）与 Seedream（五类新敌）"],
          ["images/enemies/boss_sheet, boss_arbiter, boss_core", "1280×320", "铁幕与裁决者两阶段各 4 帧", "即梦（铁幕）与 Seedream（裁决者）"],
          ["images/bg/sky, midground, ground", "1920×720 / 720 / 160", "霓虹街区三层背景", "即梦 AI 生成，组员整理"],
          ["images/bg/sky_highway, mid_highway, ground_highway", "1920×720 / 720 / 160", "雨夜高架三层背景", "Seedream 生成，郑文燊整理"],
          ["images/bg/sky_core, mid_core, ground_core", "1920×720 / 720 / 160", "铁幕核心三层背景", "Seedream 生成，郑文燊整理"],
          ["images/ui/title_bg.png", "1920×1080", "标题插画", "即梦 AI 生成，组员整理"],
          ["images/ui/portrait.png", "128×128", "1P 头像；Echo 头像由精灵表运行时裁切", "即梦 AI 生成，组员整理"],
          ["images/ui/heart.png", "64×64", "生命图标", "即梦 AI 生成，组员整理"],
          ["images/effects/explosion_sheet.png", "768×128", "爆炸 6 帧", "即梦 AI 生成，组员整理"],
          ["images/bullets/player_bullet.png / enemy_bullet.png", "48×16 / 32×32", "玩家/敌方子弹", "即梦 AI 生成，组员整理"],
      ],
      widths=[6.8, 3.0, 3.4, 2.8], cap="表 7-2  美术素材登记表（27 张）", size=7.9, align_center=[1])
body(doc, "27 张美术分两批生成：第一批 13 张由组员使用即梦 AI（网页版）于 2026-12-06 生成；"
          "第二批 14 张由郑文燊（学号 202408384150）使用 Seedream 文生图模型（豆包内置）于 2026-12-07 生成。"
          "两批素材均由小组成员筛选、抠图、切帧与尺寸校验；第二批的 sniper/guard 精灵表还用 OpenCV 连通域分析清除了远离主体的残留像素。"
          "详细登记见 assets/素材授权说明.md 第 2 节。"
          "使用声明：以上图片仅用于本课程非商业作业，未以商业游戏角色、截图或受版权保护的美术作品作为参考图或垫图；"
          "生成结果经人工筛选，未发现可识别的第三方角色或商标。")
table(doc,
      ["文件", "规格", "用途", "生成与后处理"],
      [
          ["loading/loading_bg.png", "1920×1080", "加载背景", "Seedream 文生图；PIL 缩放"],
          ["loading/loading_ring_sheet.png", "1024×128（8 帧）", "旋转光环", "Seedream 单环；PIL 拆帧旋转拼表"],
          ["loading/logo_mark.png", "512×512", "加载徽记", "Seedream 文生图；PIL 缩放"],
          ["audio/bgm_title.ogg", "OGG 44.1 kHz", "标题/菜单循环", "文生音频；ffmpeg 循环与响度处理"],
          ["audio/bgm_battle.ogg", "OGG 44.1 kHz", "普通波次循环", "文生音频；ffmpeg 循环与响度处理"],
          ["audio/bgm_boss.ogg", "OGG 44.1 kHz", "BOSS 循环", "文生音频；ffmpeg 循环与响度处理"],
          ["audio/bgm_coop.ogg", "OGG 44.1 kHz", "双人循环", "文生音频；ffmpeg 循环与响度处理"],
          ["audio/bgm_victory.ogg", "OGG 44.1 kHz", "胜利短曲", "文生音频；ffmpeg 响度处理"],
          ["audio/bgm_gameover.ogg", "OGG 44.1 kHz", "失败短曲", "文生音频；ffmpeg 响度处理"],
      ],
      widths=[5.6, 3.2, 3.4, 4.8], cap="表 7-3  加载画面与 BGM 素材登记表", size=7.9, align_center=[1])
body(doc, "加载画面与 BGM 由组员郑文燊（学号 202408384150）使用 AI 工具生成并做本地后处理，仅用于本课程非商业作业；"
          "素材内无文字、平台水印、logo、字幕或人声/采样，未引用商业游戏、影视或音乐作品。"
          "详细登记见 assets/素材授权说明.md 第 3 节。")
body(doc, "加载动画与背景音乐已接入：启动时显示加载背景、8 帧旋转光环、徽记与进度条；"
          "游戏内按标题、普通波次、BOSS、双人、胜利、失败切换 6 首 BGM。外部文件缺失或解码失败时，"
          "加载画面改用程序化背景/圆弧/多边形徽记，BGM 回退到程序化波形；素材来源与生成登记见 assets/素材授权说明.md。"
          "程序化占位美术、音效与兜底 BGM 为小组原创，随项目以 MIT 许可证发布。")

h2(doc, "7.5  学术诚信与商业素材声明")
body(doc, "本项目未使用《合金弹头》或任何商业游戏的截图、角色、音效、地图、字体或代码；"
          "未从网络下载来源不明的图片、音频或视频；未使用他人课程作业。"
          "生成式 AI 仅用于美术绘制辅助，提示词由组员编写，输出经过人工筛选、抠图、切帧和尺寸校验；"
          "核心代码、视觉算法、游戏设计、测试与文档由组员完成。")
body(doc, "若评审需要，可提供生成页面记录、素材交付说明、自检输出、基准 JSON 与完整源代码。"
          "项目代码以 MIT 许可证发布，详见根目录 LICENSE。")

h2(doc, "7.6  演示视频与肖像授权")
body(doc, "最终演示视频为 2–3 分钟、1920×1080、带中文字幕，结构为：标题与项目简介 → 键盘单人/双人演示 → "
          "真实摄像头手势演示 → 视觉调试面板 → BOSS 与结算 → 技术与性能说明。"
          "合成源预览版在画面中明确标注 SYNTHETIC INPUT，仅用于无摄像头时的流程预览，不冒充真实摄像头实测。")
body(doc, "真实摄像头片段由小组成员本人录制并授权用于本课程提交与答辩。录制时画面只包含上半身与动作区域，"
          "不包含证件、聊天窗口、住址等隐私信息；视频仅用于课程提交与答辩，不公开传播。"
          "若使用他人肖像，须事先取得书面同意。")

# ---------------- 保存 ----------------
DOCS.mkdir(parents=True, exist_ok=True)
out = DOCS / "开发文档.docx"
doc.save(out)
print(f"[docx] {out}")
print(f"[docx] 段落数={len(doc.paragraphs)} 表格数={len(doc.tables)}")
