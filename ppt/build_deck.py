"""Build the defense deck for task 3-A (cart-pole PD vs LQR).

Run with:  py -3.12 ppt/build_deck.py
Output   :  ppt/A_答辩.pptx

Notation: derivatives are written with a prime (x', theta') because combining
diacritics (x-dot) render inconsistently in PowerPoint/LibreOffice fonts.
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "fig"
OUT = Path(__file__).parent / "A_答辩.pptx"

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0x25, 0x63, 0xEB)
AMBER = RGBColor(0xD9, 0x77, 0x06)
RED = RGBColor(0xB9, 0x1C, 0x1C)
BG = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xE5, 0xE7, 0xEB)

FONT = "Microsoft YaHei"
W, H = Inches(13.333), Inches(7.5)


def _set_font(run, size, bold=False, color=INK, font=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", font)


def box(slide, x, y, w, h):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    return tb, tf


def text(slide, x, y, w, h, s, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.0):
    tb, tf = box(slide, x, y, w, h)
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = s
    _set_font(r, size, bold, color)
    return tb


def rich(slide, x, y, w, h, parts, size=20, bold=True, color=INK, align=PP_ALIGN.LEFT):
    """parts: [(text, is_superscript), ...]"""
    tb, tf = box(slide, x, y, w, h)
    p = tf.paragraphs[0]
    p.alignment = align
    for s, sup in parts:
        r = p.add_run()
        r.text = s
        _set_font(r, size * (0.62 if sup else 1.0), bold, color)
        if sup:
            r.font._rPr.set("baseline", "30000")
    return tb


def bullets(slide, x, y, w, h, items, size=16, color=INK, gap=8):
    tb, tf = box(slide, x, y, w, h)
    for i, item in enumerate(items):
        head, rest = item if isinstance(item, tuple) else (None, item)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.15
        if head:
            r = p.add_run()
            r.text = head
            _set_font(r, size, True, ACCENT)
        r2 = p.add_run()
        r2.text = ("  " if head else "") + rest
        _set_font(r2, size, False, color)
    return tb


def rect(slide, x, y, w, h, fill=BG, line=None):
    from pptx.enum.shapes import MSO_SHAPE
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    sh.adjustments[0] = 0.06
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(0.75)
    sh.shadow.inherit = False
    return sh


def new_slide(prs, title, subtitle=None, number=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bar = s.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.14), H)
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()
    bar.shadow.inherit = False
    text(s, Inches(0.55), Inches(0.38), Inches(11.4), Inches(0.7), title, 28, True)
    if subtitle:
        text(s, Inches(0.57), Inches(1.02), Inches(11.4), Inches(0.4), subtitle, 14, False, MUTED)
    if number is not None:
        text(s, Inches(12.35), Inches(6.95), Inches(0.8), Inches(0.3), str(number), 11,
             False, MUTED, PP_ALIGN.RIGHT)
    text(s, Inches(0.57), Inches(6.95), Inches(8.0), Inches(0.3),
         "Helios 27 电控组 · 任务三 A · 一阶倒立摆小车", 10, False, MUTED)
    return s


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def img(slide, name, x, y, width=None, height=None):
    return slide.shapes.add_picture(str(FIG / name), x, y, width=width, height=height)


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # 1 cover
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, Inches(0), Inches(0), W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    bg.line.fill.background()
    bg.shadow.inherit = False
    text(s, Inches(1.0), Inches(1.9), Inches(11.2), Inches(1.2), "一阶倒立摆小车", 54, True, WHITE)
    text(s, Inches(1.0), Inches(3.05), Inches(11.2), Inches(0.7),
         "建模 · PD 与 LQR 对比 · 三组实验", 26, False, RGBColor(0x93, 0xC5, 0xFD))
    ln = s.shapes.add_shape(1, Inches(1.02), Inches(3.95), Inches(3.2), Inches(0.05))
    ln.fill.solid()
    ln.fill.fore_color.rgb = AMBER
    ln.line.fill.background()
    ln.shadow.inherit = False
    text(s, Inches(1.0), Inches(4.25), Inches(11.2), Inches(0.5),
         "Helios 27 电控组招新考核 · 任务三 A（仿真）", 18, False, RGBColor(0xCB, 0xD5, 0xE1))
    text(s, Inches(1.0), Inches(6.3), Inches(11.2), Inches(0.4), "2026-11-29", 14, False,
         RGBColor(0x94, 0xA3, 0xB8))
    notes(s, "开场 20 秒：老师好，我做的是任务三 A，一阶倒立摆小车。"
             "四块内容：建模、两种控制器、三组实验、结论。"
             "一句话结论：PD 和 LQR 都能把 10 度压回零，LQR 更快更省力，两者对 20% 质量误差都不敏感。")

    # 2 one page
    s = new_slide(prs, "一页看懂", "建模 → 两种控制器 → 三组实验 → 结论", 2)
    cards = [
        ("① 建模", ["车 0.5 kg、杆 0.1 kg", "杆上无电机（欠驱动）", "线性化后 4 阶状态空间"]),
        ("② 控制", ["PD 串级：位置环给期望倾角", "内环做角度 PD", "LQR：四状态一起最优反馈"]),
        ("③ 实验", ["10° 阶跃", "0.1 s 脉冲扰动（8 N）", "杆质量 ±20%"]),
        ("④ 结论", ["LQR 快 10%、省 20%", "质量 ±20% 几乎无感", "带宽比参数精度重要"]),
    ]
    x0, y0, cw, ch, gap = Inches(0.6), Inches(1.75), Inches(3.0), Inches(3.05), Inches(0.22)
    for i, (head, body) in enumerate(cards):
        x = x0 + i * (cw + gap)
        rect(s, x, y0, cw, ch, BG, LINE)
        text(s, x + Inches(0.22), y0 + Inches(0.22), cw - Inches(0.4), Inches(0.5), head, 20, True, ACCENT)
        bullets(s, x + Inches(0.22), y0 + Inches(0.9), cw - Inches(0.4), ch - Inches(1.05),
                body, 14, INK, 8)
    text(s, Inches(0.6), Inches(5.25), Inches(12.1), Inches(1.0),
         "一句话：倒立摆本质不稳定（极点 +5.8），所以必须有反馈；两种反馈都能稳住，"
         "差别在“快 / 省”与“简单 / 最优”的取舍。", 16, False, MUTED)
    notes(s, "30 秒把整条线讲完。四个词：建模、控制、实验、结论。")

    # 3 model
    s = new_slide(prs, "建模：一个欠驱动系统", "杆上没有任何电机，唯一能控制的是车体水平推力 u", 3)
    bullets(s, Inches(0.6), Inches(1.7), Inches(6.3), Inches(3.6), [
        ("物理量", "M = 0.5 kg（车）、m = 0.1 kg（杆）、L = 0.5 m"),
        ("", "l = 0.25 m（铰链到质心）、J = m·L²/12"),
        ("方程", "(M+m)·x'' + m·l·θ''·cosθ − m·l·θ'²·sinθ = u"),
        ("", "m·l·x''·cosθ + (J + m·l²)·θ'' − m·g·l·sinθ = 0"),
        ("线性化", "θ≈0：sinθ≈θ、cosθ≈1、θ'²≈0 → 4 阶状态空间"),
        ("执行/传感", "力控 ±15 N；读 x、x'、θ、θ'；控制 200 Hz"),
    ], 14, INK, 9)
    rect(s, Inches(7.15), Inches(1.7), Inches(5.55), Inches(3.2), BG, LINE)
    text(s, Inches(7.4), Inches(1.9), Inches(5.1), Inches(0.4), "状态与参数", 15, True, ACCENT)
    rows = [("状态向量", "[x, x', θ, θ']"),
            ("A 的 (4,3) 项", "33.634"),
            ("B 的 (4,1) 项", "−5.714"),
            ("不稳定极点", "±5.799 rad/s"),
            ("杆绕质心惯量", "2.083×10⁻³ kg·m²")]
    y = Inches(2.42)
    for k, v in rows:
        text(s, Inches(7.4), y, Inches(2.4), Inches(0.32), k, 13, False, MUTED)
        text(s, Inches(9.7), y, Inches(2.9), Inches(0.32), v, 13, True, INK)
        y += Inches(0.46)
    text(s, Inches(0.6), Inches(5.45), Inches(6.3), Inches(0.4),
         "（' 表示对时间求导）", 12, False, MUTED)
    text(s, Inches(0.6), Inches(5.95), Inches(12.1), Inches(0.9),
         "“欠驱动”是这道题的关键：能控的输入只有 u，却要同时让 x 和 θ 收敛。", 15, False, MUTED)
    notes(s, "三点：1) 杆没有电机，只能推车；2) 两行方程来自拉格朗日，线性化就是小角度近似；"
             "3) 4 阶状态空间给出不稳定极点 5.8。")

    # 4 why hard
    s = new_slide(prs, "为什么难：右半平面极点 +5.8", "本质不稳定，不是调参能解决的问题", 4)
    rect(s, Inches(0.6), Inches(1.8), Inches(6.0), Inches(1.75),
         RGBColor(0xFE, 0xF3, 0xC7), RGBColor(0xFD, 0xE6, 0x8A))
    text(s, Inches(0.85), Inches(1.98), Inches(5.5), Inches(0.55), "d²θ/dt² = 33.6 · θ", 28, True, AMBER)
    rich(s, Inches(0.85), Inches(2.62), Inches(5.5), Inches(0.5),
         [("θ(t) = A·e", False), ("5.8t", True), (" + B·e", False), ("−5.8t", True)], 22, True, INK)
    bullets(s, Inches(0.6), Inches(3.85), Inches(6.0), Inches(2.4), [
        ("", "指数项 e^(5.8t) 会爆炸：每 0.17 s 放大 e ≈ 2.7 倍"),
        ("", "所以“松手必倒”，而且倒得很快 —— 反馈必须比它快"),
        ("", "闭环带宽 ≈ 1.5 Hz（9.4 rad/s），约为极点的 1.6 倍"),
    ], 15, INK, 12)
    img(s, "validate.png", Inches(6.9), Inches(1.75), width=Inches(5.9))
    text(s, Inches(6.9), Inches(5.15), Inches(5.9), Inches(0.7),
         "仿真与模型的 10° 释放曲线：形状一致，差异来自离散化与采样滞后", 12, False, MUTED)
    notes(s, "必问点。白板写 d²θ/dt²=33.6θ，解含 e^{5.8t}，每 0.17 秒放大 2.7 倍。"
             "闭环带宽 1.5 Hz，是它的 1.6 倍，所以稳得住。")

    # 5 controllers
    s = new_slide(prs, "两种控制器：一个分层，一个统一", "同一对象、同一限幅（±15 N）、同一控制频率（200 Hz）", 5)
    rect(s, Inches(0.6), Inches(1.8), Inches(6.0), Inches(3.55), BG, LINE)
    text(s, Inches(0.85), Inches(2.0), Inches(5.5), Inches(0.4), "PD 串级（4 个参数）", 18, True, ACCENT)
    text(s, Inches(0.85), Inches(2.55), Inches(5.5), Inches(0.5),
         "θ_ref = clip(k_x·(−x) − k_v·x', ±0.12)", 15, False, INK)
    text(s, Inches(0.85), Inches(3.1), Inches(5.5), Inches(0.5),
         "u = k_p·(θ − θ_ref) + k_d·θ'", 15, False, INK)
    bullets(s, Inches(0.85), Inches(3.8), Inches(5.5), Inches(1.4), [
        ("", "k_p = 60、k_d = 9、k_x = 0.10、k_v = 0.25"),
        ("", "外环输出是“期望倾角”，不是力"),
        ("", "外环要比内环慢 3 倍以上"),
    ], 13, INK, 6)
    rect(s, Inches(6.85), Inches(1.8), Inches(5.85), Inches(3.55), BG, LINE)
    text(s, Inches(7.1), Inches(2.0), Inches(5.4), Inches(0.4), "LQR（1 组权重）", 18, True, ACCENT)
    text(s, Inches(7.1), Inches(2.55), Inches(5.4), Inches(0.5),
         "u = −K·[x, x', θ, θ']ᵀ", 15, False, INK)
    text(s, Inches(7.1), Inches(3.1), Inches(5.4), Inches(0.5),
         "K = [−7.91, −9.08, −56.69, −7.53]", 14, True, INK)
    bullets(s, Inches(7.1), Inches(3.8), Inches(5.4), Inches(1.4), [
        ("", "Q = diag(50, 0.5, 1200, 1)、R = 0.8"),
        ("", "Q 大 = 更在乎偏差；R 大 = 更省力"),
        ("", "解 Riccati 方程得到 K"),
    ], 13, INK, 6)
    text(s, Inches(0.6), Inches(5.7), Inches(12.1), Inches(0.6),
         "同一个对象、同一个限幅、同一个初始条件 —— 这样的对比才有意义。", 15, False, MUTED)
    notes(s, "PD 强调“外环输出是期望倾角”；LQR 强调“Q/R 是偏好的数学表达”。"
             "公平性：两组都限幅 15 N，LQR 实测峰值反而更小。")

    # 6 tuning
    s = new_slide(prs, "参数怎么定的：两步，不能省第二步", "模型只能给初值，最终要在仿真对象上复整定", 6)
    rect(s, Inches(0.6), Inches(1.85), Inches(5.9), Inches(2.1), BG, LINE)
    text(s, Inches(0.85), Inches(2.05), Inches(5.4), Inches(0.4), "第一步：线性模型扫描", 16, True, ACCENT)
    bullets(s, Inches(0.85), Inches(2.55), Inches(5.4), Inches(1.2), [
        ("约束", "峰值推力 ≤ 11 N、行程 ≤ 0.35 m"),
        ("结果", "PD 0.76 s / LQR 1.50 s"),
    ], 13, INK, 6)
    rect(s, Inches(6.85), Inches(1.85), Inches(5.85), Inches(2.1), BG, LINE)
    text(s, Inches(7.1), Inches(2.05), Inches(5.4), Inches(0.4), "第二步：仿真上复整定", 16, True, ACCENT)
    bullets(s, Inches(7.1), Inches(2.55), Inches(5.4), Inches(1.2), [
        ("原因", "导轨柔性、5 ms 离散化、采样滞后"),
        ("结果", "PD 0.83 s / LQR 0.75 s"),
    ], 13, INK, 6)
    text(s, Inches(0.6), Inches(4.35), Inches(12.1), Inches(0.5),
         "反例：直接把模型增益搬到仿真 —— PD 的 k_v = 0.40 会出现 0.8 s 慢振荡（2.97 s 才收敛）",
         15, False, RED)
    text(s, Inches(0.6), Inches(5.05), Inches(12.1), Inches(0.8),
         "所以“模型给初值 + 对象上整定”这两步都要走；这也是这套工程能复现的原因。", 15, False, MUTED)
    notes(s, "体现工程判断。评委问“参数怎么来的”，答：模型扫初值，仿真复整定，并举反例。")

    # 7 step
    s = new_slide(prs, "实验一：10° 阶跃（松手）", "看收敛速度、超调、小车行程", 7)
    img(s, "release.png", Inches(0.55), Inches(1.65), height=Inches(5.1))
    x = Inches(6.75)
    rect(s, x, Inches(1.8), Inches(6.0), Inches(1.45), BG, LINE)
    text(s, x + Inches(0.2), Inches(1.95), Inches(2.6), Inches(0.4), "调节时间（±0.2°）", 12, False, MUTED)
    text(s, x + Inches(0.2), Inches(2.25), Inches(2.8), Inches(0.7), "0.83 s / 0.75 s", 22, True, INK)
    text(s, x + Inches(3.1), Inches(1.95), Inches(2.7), Inches(0.4), "峰值推力", 12, False, MUTED)
    text(s, x + Inches(3.1), Inches(2.25), Inches(2.7), Inches(0.7), "10.5 / 9.9 N", 22, True, INK)
    text(s, x + Inches(0.2), Inches(2.8), Inches(5.6), Inches(0.4), "PD 蓝 · LQR 橙", 11, False, MUTED)
    bullets(s, x, Inches(3.6), Inches(6.0), Inches(2.9), [
        ("三段式", "0–0.3 s 让路（车先跑 78 mm）→ 0.3–0.8 s 回摆 → 0.8–4 s 回中"),
        ("超调", "PD −2.9°、LQR −2.6°，都没有持续振荡"),
        ("差异", "LQR 省力（RMS 0.41 vs 0.50 N）、回中更快"),
    ], 14, INK, 10)
    notes(s, "先讲三段式（最容易被追问），再给数字。让路 78 mm 是物理必然，不是调参问题。")

    # 8 impulse
    s = new_slide(prs, "实验二：0.1 s 横向脉冲（8 N）", "冲量 0.8 N·s，两个控制器都吃满 ±15 N 限幅", 8)
    img(s, "impulse.png", Inches(0.55), Inches(1.65), height=Inches(5.1))
    x = Inches(6.75)
    bullets(s, x, Inches(1.85), Inches(6.0), Inches(2.9), [
        ("扰动", "t = 1 s 施加 8 N、0.1 s 横向力，小车被推走 0.17 m、杆被甩到 −11.4°"),
        ("饱和", "两者都触发 15 N 限幅，说明扰动确实够大"),
        ("恢复", "角度：LQR 约 1.2 s、PD 约 1.5 s；小车回中：PD 更快"),
    ], 14, INK, 12)
    rect(s, x, Inches(5.25), Inches(6.0), Inches(1.5), RGBColor(0xFE, 0xF2, 0xF2), RGBColor(0xFE, 0xCA, 0xCA))
    text(s, x + Inches(0.2), Inches(5.4), Inches(5.6), Inches(0.4),
         "这里有一个指标冲突（主动说）", 13, True, RED)
    text(s, x + Inches(0.2), Inches(5.8), Inches(5.6), Inches(0.9),
         "表里 PD 的“调节时间”更短（2.4 vs 4.1 s），但那是看小车回中；角度恢复其实是 LQR 更快。",
         12, False, INK)
    notes(s, "主动暴露“指标冲突”比被问出来好。结论：看姿态用 LQR，看回中用 PD。")

    # 9 mass
    s = new_slide(prs, "实验三：杆质量 ±20% —— 几乎无感", "角度最大偏差 0.085°（PD）/ 0.063°（LQR）", 9)
    img(s, "mass_overlay.png", Inches(0.55), Inches(1.7), width=Inches(7.5))
    bullets(s, Inches(8.3), Inches(1.8), Inches(4.5), Inches(3.6), [
        ("结果", "调节时间变化 < 3%，稳态误差与推力基本不变"),
        ("原因", "杆只有 0.1 kg，质量变化把极点从 5.8 挪到 5.0 / 6.2，闭环带宽远高于它"),
        ("意义", "对不稳定系统，带宽比参数精度更重要"),
    ], 13, INK, 12)
    text(s, Inches(0.55), Inches(4.7), Inches(7.5), Inches(0.8),
         "三条曲线几乎重合，所以画的是“与标称值的差”：最大偏差 0.085°，比真实传感器噪声还小。",
         12, False, MUTED)
    notes(s, "质量摄动几乎看不出来，所以用差分图。意义：带宽比参数精度重要。")

    # 10 robustness
    s = new_slide(prs, "鲁棒性：增益整体缩放还能稳多少", "把反馈乘一个系数 k，看闭环极点何时跑到右半平面", 10)
    img(s, "margins.png", Inches(0.55), Inches(1.75), width=Inches(7.4))
    bullets(s, Inches(8.2), Inches(1.85), Inches(4.6), Inches(3.4), [
        ("PD", "k ∈ [0.22, ≥100]"),
        ("LQR", "k ∈ [0.19, ≥100]"),
        ("下限更危险", "电机推力不足、电池掉压都等效于“增益变小”"),
        ("上限说明", "连续模型没有延迟，所以很高；真实系统受 5 ms 采样限制"),
    ], 13, INK, 10)
    text(s, Inches(0.55), Inches(5.55), Inches(12.1), Inches(0.9),
         "工程含义：额定增益只有 4–5 倍余量；建议 PD 不超过 2 倍、LQR 不超过 3 倍。", 14, False, MUTED)
    notes(s, "只报下限，因为那是现实里会遇到的。上限高是因为模型没有延迟。")

    # 11 conclusions
    s = new_slide(prs, "结论与局限", "三条结论 + 三条下一步", 11)
    rect(s, Inches(0.6), Inches(1.8), Inches(6.0), Inches(4.25), BG, LINE)
    text(s, Inches(0.85), Inches(2.0), Inches(5.5), Inches(0.4), "结论", 18, True, ACCENT)
    bullets(s, Inches(0.85), Inches(2.55), Inches(5.5), Inches(3.2), [
        ("1", "两种控制器都能稳定倒立：LQR 更快（0.75 vs 0.83 s）、更省力（9.9 vs 10.5 N）"),
        ("2", "杆质量 ±20% 影响 < 3%：对不稳定系统，带宽比参数精度更重要"),
        ("3", "指标要成对看：角度 LQR 好、回中 PD 好，只看一个数字会得出相反结论"),
    ], 13, INK, 12)
    rect(s, Inches(6.85), Inches(1.8), Inches(5.85), Inches(4.25), BG, LINE)
    text(s, Inches(7.1), Inches(2.0), Inches(5.4), Inches(0.4), "局限与下一步", 18, True, AMBER)
    bullets(s, Inches(7.1), Inches(2.55), Inches(5.4), Inches(3.2), [
        ("1", "传感器理想、无噪声：真车上 θ' 噪声会放大 k_d，需要先滤波"),
        ("2", "没有建模采样与通信延迟：增益上限被高估"),
        ("3", "只做单轴：下一步复用任务二的串级 + 前馈结构"),
    ], 13, INK, 12)
    text(s, Inches(0.6), Inches(6.3), Inches(12.1), Inches(0.5),
         "全部代码、8 组原始数据、6 张图、3 段演示视频都在仓库里，一条命令可复现。", 13, False, MUTED)
    notes(s, "主动讲局限，评委会觉得你知道边界在哪。最后一句给“可复现”。")

    # 12 backup
    s = new_slide(prs, "备查：工程与复现", "被问“代码在哪、怎么跑”时翻到这页", 12)
    bullets(s, Inches(0.6), Inches(1.7), Inches(6.6), Inches(4.0), [
        ("模型", "py/cartpole.urdf（质量、惯量、铰链位置）"),
        ("设计", "design/cartpole_model.py + plant.py（线性化 / RK4）"),
        ("仿真", "py/sim.py（200 Hz 控制、400 Hz 物理、CSV）"),
        ("整定", "py/tune.py（在仿真对象上扫增益）"),
        ("分析", "analysis/analyze.py（指标、曲线、鲁棒性）"),
        ("数据", "runs/*.csv（8 组）+ fig/*.png（6 张）+ 演示 mp4（3 段）"),
        ("引擎", "PyBullet（刚体物理）；另附 Webots 等价场景"),
    ], 13, INK, 9)
    rect(s, Inches(7.4), Inches(1.7), Inches(5.3), Inches(1.65), RGBColor(0x0F, 0x17, 0x2A), None)
    text(s, Inches(7.6), Inches(1.85), Inches(5.0), Inches(1.4),
         "py -3.12 py/sim.py\npy -3.12 analysis/analyze.py\npy -3.12 py/sim.py --video",
         13, False, RGBColor(0xA7, 0xF3, 0xD0))
    text(s, Inches(7.4), Inches(3.65), Inches(5.3), Inches(1.4),
         "16 个提交，按“模型→设计→仿真→实验→分析→文档”拆分；一条命令重跑全部数据。",
         13, False, MUTED)
    notes(s, "备查页，5 分钟讲不完可以跳过。")

    # 13 thanks
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, Inches(0), Inches(0), W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    bg.line.fill.background()
    bg.shadow.inherit = False
    text(s, Inches(1.0), Inches(2.4), Inches(11.2), Inches(1.0), "谢谢，欢迎提问", 46, True, WHITE)
    text(s, Inches(1.0), Inches(3.6), Inches(11.2), Inches(0.6),
         "演示视频：runs/demo_pd_release.mp4 · demo_lqr_release.mp4 · demo_pd_impulse.mp4",
         15, False, RGBColor(0x93, 0xC5, 0xFD))
    notes(s, "被要求现场演示：直接播 runs/demo_pd_release.mp4（30 秒），"
             "边放边说“蓝色 PD、橙色 LQR，都在 1 秒内把 10 度压回去”。")

    prs.save(str(OUT))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
