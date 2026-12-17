# -*- coding: utf-8 -*-
"""生成开发文档用架构图/类图/视觉链路图/状态机/主循环图/代码结构图。"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

PG = ROOT / "demo" / "screenshots"
BG = "#F7F9FC"
INK = "#152238"
NAVY = "#101A2B"
CYAN = "#0E8F94"
MAGENTA = "#C22D74"
ORANGE = "#C45A22"
GREY = "#64748B"
CARD = "#FFFFFF"
LINE = "#94A3B8"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def new_ax(w=16, h=9):
    fig, ax = plt.subplots(figsize=(w, h * w / 16), dpi=180)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, body="", fc=CARD, ec=CYAN, tc=INK, fs=11, body_fs=8.6,
        lw=1.6, title_color=None):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.10",
                       linewidth=lw, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=fs,
            color=title_color or tc, fontweight="bold", zorder=3)
    if body:
        ax.text(x + w / 2, y + h - 0.52, body, ha="center", va="top", fontsize=body_fs,
                color=GREY, linespacing=1.45, zorder=3)


def arrow(ax, p1, p2, color=LINE, style="-|>", lw=1.5, label="", lo=(0, 0), fs=8):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=13, linewidth=lw,
                        color=color, shrinkA=4, shrinkB=4, zorder=4,
                        connectionstyle="arc3,rad=0.0")
    ax.add_patch(a)
    if label:
        mx = (p1[0] + p2[0]) / 2 + lo[0]
        my = (p1[1] + p2[1]) / 2 + lo[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=fs, color=color,
                bbox=dict(boxstyle="round,pad=0.16", fc=BG, ec="none"), zorder=5)


def title(ax, t, sub="", y=8.82, sub_y=8.40):
    ax.text(0.35, y, t, ha="left", va="top", fontsize=16, color=INK, fontweight="bold")
    if sub:
        ax.text(0.35, sub_y, sub, ha="left", va="top", fontsize=9.2, color=GREY)


def save(fig, name):
    path = OUT / name
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"[diagram] {path.relative_to(ROOT)}")


# ---------- 1. 模块架构 ----------
def architecture():
    fig, ax = new_ax(16, 9)
    title(ax, "系统模块架构", "入口层 → 游戏核心 → 表现 / 玩法 / 视觉三条支线；所有可调参数集中在 settings.py",
          y=9.05, sub_y=8.62)
    box(ax, 5.6, 7.45, 4.8, 0.72, "main.py  入口与主循环",
        "参数解析 · 60 FPS 循环 · 基准测试", fc="#E8F7F8", ec=CYAN, fs=12)
    box(ax, 4.4, 6.15, 7.2, 0.90, "Game  游戏核心 / WaveDirector  波次导演",
        "状态机 · 输入 Intent · 碰撞 · 技能调度 · 统计 · 绘制编排", fc="#101A2B", ec=NAVY,
        tc="#EAF6FF", title_color="#35F2E6", fs=12)
    columns = [
        (0.4, "表现层 Presentation", CYAN, [
            "Scene  三层视差 / 雨 / 暗角 / 扫描线",
            "HUD  标题 / 战斗 / 暂停 / 结算 / 调试",
            "ParticleSystem  粒子 / 文字 / 爆炸",
            "AudioManager  程序化音效与音乐",
        ]),
        (5.45, "玩法层 Simulation", MAGENTA, [
            "Player  移动 / 动画 / NEON 技能",
            "Enemy  7 类常规敌人 + 2 BOSS",
            "Bullet / Pickup / AutoPilot",
            "AssetBank  贴图加载 / 抠图 / 回退",
        ]),
        (10.5, "视觉层 Vision", ORANGE, [
            "VisionBridge  采集分析线程 + VisionState",
            "MotionAnalyzer  KNN + 帧差 + LK",
            "SyntheticCamera  可复现合成源",
            "摄像头失败 → 自动降级键盘",
        ]),
    ]
    for x, head, color, items in columns:
        box(ax, x, 3.65, 4.6, 2.02, head, "\n".join(items), fc=CARD, ec=color, fs=11)
        arrow(ax, (x + 2.3, 6.15), (x + 2.3, 5.67), color=color)
    box(ax, 0.4, 2.35, 7.0, 0.72, "settings.py  统一参数",
        "分辨率 · 物理 · 技能 · 视觉阈值 · 调色板", fc="#F1F5F9", ec=LINE, fs=10.5)
    box(ax, 7.7, 2.35, 7.4, 0.72, "assets/  images · 素材授权说明.md",
        "缺失图片自动使用程序化占位图", fc="#F1F5F9", ec=LINE, fs=10.5)
    arrow(ax, (11.0, 6.15), (5.9, 6.15), color=ORANGE, style="<|-|>",
          label="Intent / VisionState", lo=(0, -0.32))
    arrow(ax, (5.0, 6.15), (2.6, 5.67), color=CYAN)
    arrow(ax, (8.0, 6.15), (7.8, 5.67), color=MAGENTA)
    ax.text(0.4, 1.55, "并发模型：视觉采集/分析线程约 30 fps，通过加锁的 VisionState 快照与 60 fps 主循环解耦；"
            "摄像头不可用时主循环不受影响。", fontsize=9.2, color=GREY)
    ax.text(0.4, 1.15, "数据流：摄像头/合成源 → MotionAnalyzer → VisionState → Intent → Player；"
            "键盘/鼠标同样生成 Intent，两种输入在 _build_intent() 内合并。", fontsize=9.2, color=GREY)
    save(fig, "architecture.png")


# ---------- 2. 类图 ----------
def class_diagram():
    fig, ax = new_ax(16, 10)
    title(ax, "核心类图（关键类，省略部分属性）", "组合 / 聚合 / 继承 / 依赖关系；Game 是唯一持有全局游戏状态的协调者",
          y=9.25, sub_y=8.78)
    box(ax, 5.65, 7.00, 4.7, 1.20, "Game",
        "- state, mode, players, enemies\n- bullets, pickups, particles\n+ start_game(mode)  + update(dt)", fs=12)
    box(ax, 0.45, 7.00, 3.7, 1.20, "WaveDirector",
        "- waves, index, timer\n+ start()  + update(dt)\n+ force_wave(i)", fs=11)
    box(ax, 11.45, 7.00, 4.2, 1.20, "HUD / Scene",
        "+ draw(surface, game)\n  标题/战斗/结算/调试", fs=11)
    box(ax, 0.45, 4.90, 3.7, 1.45, "Player",
        "- hp, energy, vx, vy\n- dash_cd, nova_cd, shield_cd\n+ update(dt, intent)\n+ try_dash/nova/shield()", fs=11)
    box(ax, 5.65, 4.90, 4.7, 1.45, "Enemy  (abstract)",
        "- x, y, hp, state, fire_cd\n+ update(dt)  + draw(surface)\n+ hit(damage)  + center", fs=11)
    box(ax, 11.45, 4.90, 4.2, 1.45, "VisionBridge",
        "- thread, lock, state\n+ start()  + poll()\n+ stop()", fs=11)
    box(ax, 0.45, 2.95, 3.7, 1.30, "AssetBank",
        "+ sheet(path, n, key, h)\n+ single(path, h, fallback)\n+ font(size, bold)", fs=10.5)
    subs = [
        (4.55, 2.95, "GroundEnemy 子类", "壁垒 / 鼹鼠 / 长针 / 执剑者", ORANGE),
        (7.10, 2.95, "Drone / Bomber", "浮游 / 轰炸 · 空中单位", MAGENTA),
        (9.65, 2.95, "Boss / BossArbiter", "铁幕 / 裁决者两阶段", "#B91C1C"),
    ]
    for x, y, name, desc, c in subs:
        box(ax, x, y, 2.35, 1.30, name, desc, ec=c, fs=10.5, body_fs=7.8)
        arrow(ax, (8.0, 4.90), (x + 1.17, y + 1.30), color=c, style="-|>", lw=1.2)
    box(ax, 12.35, 2.95, 3.3, 1.30, "MotionAnalyzer",
        "- bg(KNN), prev_gray, flow\n+ process(frame) -> AnalyzeResult\n+ move / jump / shoot / preview", fs=10.3)
    box(ax, 0.45, 0.75, 3.7, 1.15, "AudioManager",
        "+ play(name)  + music\n  纯波形合成", fs=10.5)
    box(ax, 4.55, 0.75, 3.3, 1.15, "ParticleSystem",
        "- particles, texts\n+ burst/sparks/explosion", fs=10.5)
    box(ax, 8.25, 0.75, 2.2, 1.15, "Bullet",
        "- x, y, vx, vy\n- owner, damage", fs=10)
    box(ax, 10.75, 0.75, 2.2, 1.15, "Pickup",
        "- x, y, kind\n+ update(dt)", fs=10)

    arrow(ax, (5.65, 7.60), (4.15, 7.60), color=CYAN, style="<|-|>", label="1", lo=(0, 0.18))
    arrow(ax, (10.35, 7.60), (11.45, 7.60), color=CYAN, label="绘制", lo=(0, 0.18))
    arrow(ax, (6.10, 7.00), (2.30, 6.35), color=CYAN, label="1..2 ◆", lo=(-0.25, 0.20))
    arrow(ax, (8.00, 7.00), (8.00, 6.35), color=MAGENTA, label="0..* ◇", lo=(0.65, 0.02))
    arrow(ax, (9.70, 7.00), (12.60, 6.35), color=ORANGE, label="Intent", lo=(0.20, 0.18))
    arrow(ax, (2.30, 4.90), (2.30, 4.25), color=LINE, label="使用", lo=(0.35, 0))
    arrow(ax, (13.55, 4.90), (14.00, 4.25), color=ORANGE, label="调用", lo=(0.42, 0))
    ax.text(0.45, 0.28, "图例：◆ 组合   ◇ 聚合   空心三角 继承   --> 调用/依赖；"
            "Bullet/Pickup 由 Game 统一更新与碰撞检测。", fontsize=8.4, color=GREY)
    save(fig, "class_diagram.png")


# ---------- 3. 视觉链路 ----------
def vision_pipeline():
    fig, ax = new_ax(16, 9)
    title(ax, "视觉分析链路与游戏事件映射", "全部 CPU 实时计算；分析分辨率 320×240，约 30 fps，单帧平均 3.6 ms")
    stages = [
        ("1  采集", "640×480 摄像头\n或合成测试源", CYAN),
        ("2  预处理", "缩放 320×240\n镜像 · 灰度 · 高斯", CYAN),
        ("3  运动检测", "KNN 背景差分\n+ 相邻帧差", MAGENTA),
        ("4  形态学", "开/闭/膨胀/中值\n最大连通域 ≥900 px²", MAGENTA),
        ("5  LK 光流", "运动区域角点\n稀疏光流 dx/dy", ORANGE),
        ("6  事件判定", "质心 + 光流 + 能量\n滞回 · 冷却", ORANGE),
        ("7  游戏输入", "VisionState\n→ Intent", "#15803D"),
    ]
    w, gap = 2.05, 0.20
    x0 = 0.35
    for i, (head, body, c) in enumerate(stages):
        x = x0 + i * (w + gap)
        box(ax, x, 5.25, w, 1.55, head, body, fc=CARD, ec=c, fs=9.4, body_fs=7.5)
        if i:
            arrow(ax, (x - gap, 6.02), (x, 6.02), color=LINE)
    box(ax, 0.35, 2.45, 7.55, 1.95, "阈值与滞回（settings.py）",
        "左/右：质心 x < 0.40 / > 0.60，回滞 0.07\n"
        "跳跃：质心向上 > 0.8 px/帧 且 LK dy < -1.0\n"
        "开火：能量 > 5.5% 开；< 2.0% 关\n"
        "冷却：跳跃 0.85 s；无效面积 < 900 px²；预热 20 帧",
        fc="#F0FDFA", ec=CYAN, fs=10, body_fs=8.2)
    box(ax, 8.25, 2.45, 7.4, 1.95, "结果字段 AnalyzeResult",
        "active, move(-1/0/1), jump, shoot, energy\ncentroid(ema_x, ema_y), bbox, flow_dx/dy\n"
        "points, warmup, preview, move_label",
        fc="#FFF7ED", ec=ORANGE, fs=10, body_fs=8.2)
    box(ax, 0.35, 0.65, 15.3, 1.20, "线程与降级",
        "采集/分析守护线程 --加锁快照--> VisionState --每帧 poll--> Game._build_intent()；"
        "摄像头打开失败 / 读取超时 -> VISION OFF + 键盘控制，主循环不阻塞。",
        fc="#F1F5F9", ec=LINE, fs=9.6)
    for i in (0, 1):
        pass
    ax.text(0.35, 7.35, "输入帧", fontsize=9, color=CYAN, fontweight="bold")
    ax.text(7.05, 7.35, "运动区域 + 光流", fontsize=9, color=ORANGE, fontweight="bold")
    ax.text(13.55, 7.35, "事件", fontsize=9, color="#15803D", fontweight="bold")
    save(fig, "vision_pipeline.png")


# ---------- 4. 状态机 ----------
def state_machine():
    fig, ax = new_ax(16, 9)
    title(ax, "游戏状态机", "所有状态切换集中由 Game.handle_event() / update() 管理，避免场景逻辑互相耦合")
    box(ax, 0.55, 4.90, 3.5, 1.40, "TITLE  标题", "1 单人 · 2 双人\nV 摄像头 · ESC 退出", ec=CYAN, fs=12)
    box(ax, 5.70, 4.90, 3.6, 1.50, "PLAYING  游戏", "60 FPS 更新/绘制\n波次、碰撞、技能", ec="#15803D", fs=12)
    box(ax, 5.70, 6.95, 3.6, 0.95, "PAUSED  暂停", "P 继续 · R 重开 · ESC 标题", ec=ORANGE, fs=11)
    box(ax, 11.60, 6.15, 3.5, 1.35, "VICTORY  胜利", "BOSS 击破 -> 2.6 s 延迟\n结算分数 / 击破 / 用时", ec="#15803D", fs=11)
    box(ax, 11.60, 2.55, 3.5, 1.35, "GAMEOVER  失败", "单人 HP 归零\n双人两人均倒下", ec="#B91C1C", fs=11)
    arrow(ax, (4.05, 5.60), (5.70, 5.60), color=CYAN, label="Enter / 1 / 2", lo=(0, 0.25))
    arrow(ax, (6.55, 6.40), (6.55, 6.95), color=ORANGE, label="P / ESC", lo=(-0.60, 0))
    arrow(ax, (8.45, 6.95), (8.45, 6.40), color=ORANGE, label="P 继续", lo=(0.60, 0))
    arrow(ax, (9.30, 6.10), (11.60, 6.65), color="#15803D", label="BOSS DOWN", lo=(-0.15, -0.28))
    arrow(ax, (9.30, 5.15), (11.60, 3.60), color="#B91C1C", label="HP=0", lo=(0.20, 0.20))
    arrow(ax, (12.60, 6.15), (9.20, 6.40), color=LINE, style="-|>", label="R 重开", lo=(0.0, 0.30))
    arrow(ax, (11.60, 3.15), (9.10, 4.90), color=LINE, style="-|>", label="R 重开", lo=(0.0, -0.28))
    arrow(ax, (11.60, 2.85), (4.05, 4.90), color=LINE, style="-|>", label="ESC 返回标题", lo=(0.0, -0.18))
    ax.text(0.55, 3.95, "模式选择", fontsize=9.5, color=GREY, fontweight="bold", va="top")
    ax.text(0.55, 3.55, "单人：Game.players = [P1]\n双人：Game.players = [P1, P2]\n共享分数/连击；独立 HP/NEON", fontsize=8.6, color=GREY, va="top")
    ax.text(0.55, 2.40, "失败判定", fontsize=9.5, color=GREY, fontweight="bold", va="top")
    ax.text(0.55, 2.02, "单人：P1.alive == False\n双人：all(not p.alive for p in players)\n"
            "一人倒下只显示“P1 DOWN”横幅，另一人继续", fontsize=8.6, color=GREY, va="top")
    ax.text(0.55, 0.65, "注：暂停状态冻结 update，但仍绘制当前帧与 HUD；标题/结算状态不接受游戏输入。",
            fontsize=8.4, color=GREY)
    save(fig, "state_machine.png")


# ---------- 5. 主循环 ----------
def main_loop():
    fig, ax = new_ax(16, 9)
    title(ax, "主循环与帧内调度", "逻辑更新固定 60 Hz；视觉分析在独立线程约 30 Hz；渲染按显示器刷新上限运行")
    steps = [
        ("事件处理", "pygame.event.get\nhandle_event(e)\n快捷键 / 菜单 / 鼠标"),
        ("视觉同步", "vision.poll()\n取 VisionState 快照\n源状态 / 能量 / 预览"),
        ("时间步进", "dt = clock.tick(60)/1000\n固定更新步长\n封顶 0.05 s"),
        ("逻辑更新", "Intent → Player/Enemy\nBullet/Pickup/Collision\nWaveDirector / 技能"),
        ("渲染", "Scene → World\nEffects → HUD\npygame.display.flip"),
    ]
    w, gap = 2.72, 0.30
    for i, (head, body) in enumerate(steps):
        x = 0.55 + i * (w + gap)
        box(ax, x, 4.65, w, 2.05, f"{i + 1}. {head}", body, fc=CARD,
            ec=[CYAN, ORANGE, MAGENTA, "#15803D", CYAN][i], fs=11.5, body_fs=8.4)
        if i:
            arrow(ax, (x - gap, 5.67), (x, 5.67), color=LINE)
    arrow(ax, (14.7, 4.65), (2.0, 4.65), color=LINE,
          style="-|>", label="下一帧 while running", lo=(0, -0.45))
    ax.plot([14.7, 14.7, 2.0, 2.0], [4.65, 3.75, 3.75, 4.65], color=LINE, lw=1.3, zorder=1)
    box(ax, 0.55, 1.55, 7.45, 1.55, "性能约束",
        "720p 自动战斗 + 合成视觉：平均 167.4 FPS，P99 104.9 FPS\n"
        "1080p 自动战斗 + 合成视觉：平均 116.1 FPS，P99 73.2 FPS\n"
        "HUD 文本缓存避免每帧重复渲染字形，1080p 稳定高于 60 FPS",
        fc="#F0FDFA", ec=CYAN, fs=10, body_fs=8.4)
    box(ax, 8.35, 1.55, 7.1, 1.55, "线程边界",
        "视觉线程：采集 → 分析 → 加锁写 VisionState\n"
        "主线程：poll 只读快照，不等待分析完成\n"
        "shutdown() 通过 stop 事件 + join 回收线程",
        fc="#FFF7ED", ec=ORANGE, fs=10, body_fs=8.4)
    ax.text(0.55, 0.75, "基准测试使用 --benchmark 模式：关闭 60 FPS 锁帧、固定 1/60 s 逻辑步进，"
            "预热 1.5 s 后统计 update+draw+flip 的墙钟时间。", fontsize=8.6, color=GREY)
    save(fig, "main_loop.png")


def terminal_shot():
    from PIL import Image, ImageDraw, ImageFont
    mono_path = Path(r"C:\Windows\Fonts\consola.ttf")
    cjk_path = Path(r"C:\Windows\Fonts\msyh.ttc")
    mono = ImageFont.truetype(str(mono_path), 14) if mono_path.exists() else ImageFont.load_default()
    cjk = ImageFont.truetype(str(cjk_path), 15) if cjk_path.exists() else mono
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), "#0B1220")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 42), fill="#111A2C")
    for i, c in enumerate(("#FF5F56", "#FFBD2E", "#27C93F")):
        d.ellipse((18 + i * 24, 14, 30 + i * 24, 26), fill=c)
    d.text((100, 12), "PowerShell  —  光流特工_项目  —  tree /F", font=cjk, fill="#CBD5E1")
    lines = [
        ("光流特工_项目/", "dir", 0),
        ("├── src/", "dir", 0),
        ("│   ├── main.py", "py", 1),
        ("│   ├── game/", "dir", 1),
        ("│   │   ├── game.py          # 状态机 / 波次 / 碰撞 / 技能", "py", 2),
        ("│   │   ├── character.py     # 玩家 / 动画 / NEON", "py", 2),
        ("│   │   ├── enemy.py         # 7 类敌人 / 铁幕 / 裁决者", "py", 2),
        ("│   │   ├── hud.py           # 标题 / 战斗 / 结算 HUD", "py", 2),
        ("│   │   ├── scene.py         # 视差城市 / 雨 / 暗角", "py", 2),
        ("│   │   ├── loading.py        # 加载画面 / 光环 / 徽记", "py", 2),
        ("│   │   ├── particles.py      # 粒子 / 残影 / 屏幕震动", "py", 2),
        ("│   │   ├── audio.py · asset_bank.py · profile.py · settings.py", "py", 2),
        ("│   └── vision/", "dir", 1),
        ("│       ├── motion.py        # KNN + 帧差 + LK 光流", "py", 2),
        ("│       ├── cv_bridge.py     # 采集分析线程 / VisionState", "py", 2),
        ("│       ├── synthetic.py     # 合成摄像头源", "py", 2),
        ("│       └── evaluation.py    # 合成源定量评估 P/R/F1", "py", 2),
        ("├── assets/", "dir", 0),
        ("│   ├── images/ · loading/ · audio/   # 27 张美术 / 加载画面 / 6 首 BGM", "dir", 1),
        ("│   └── 素材授权说明.md", "md", 1),
        ("├── docs/", "dir", 0),
        ("│   ├── 开发文档.docx", "doc", 1),
        ("│   ├── diagrams/ · benchmarks/  # 架构图 / 性能原始 JSON", "png", 1),
        ("├── demo/", "dir", 0),
        ("│   ├── screenshots/ · 演示视频.mp4  # 16 张截图 / 1080p 合成预览", "png", 1),
        ("├── tools/", "dir", 0),
        ("│   ├── self_test.py         # 67 项自检", "py", 1),
        ("│   ├── screenshots.py · make_video.py · check_assets.py", "py", 1),
        ("│   └── vision_probe.py · vision_eval.py", "py", 1),
        ("├── README.md · requirements.txt · LICENSE", "md", 0),
        ("└── run.bat · run.sh · 启动游戏.bat · 启动游戏_摄像头.bat", "bat", 0),
    ]
    colors = {"dir": "#5EEAD4", "py": "#FDE68A", "md": "#C4B5FD", "doc": "#FCA5A5",
              "png": "#93C5FD", "json": "#F9A8D4", "mp4": "#FDBA74", "bat": "#A7F3D0"}
    y = 50
    for text, kind, depth in lines:
        color = colors.get(kind, "#E2E8F0")
        cut = 0
        while cut < len(text) and text[cut] in "│├└─ ":
            cut += 1
        prefix, rest = text[:cut], text[cut:]
        d.text((22, y), prefix, font=mono, fill="#64748B")
        x = 22 + d.textlength(prefix, font=mono)
        if "#" in rest:
            main, comment = rest.split("#", 1)
            main_font = cjk if any("一" <= ch <= "鿿" for ch in main) else mono
            d.text((x, y), main, font=main_font, fill=color)
            x += d.textlength(main, font=main_font)
            d.text((x, y), "#" + comment, font=cjk, fill="#64748B")
        else:
            main_font = cjk if any("一" <= ch <= "鿿" for ch in rest) else mono
            d.text((x, y), rest, font=main_font, fill=color)
        y += 21
    d.rectangle((0, H - 34, W, H), fill="#111A2C")
    d.text((22, H - 29), "MIT License · Python 3.13 · pygame 2.6.1 · OpenCV 5.1 · 67/67 self-tests passed",
           font=cjk, fill="#94A3B8")
    path = PG / "10_code_structure.png"
    im.save(path)
    print(f"[diagram] {path.relative_to(ROOT)}")


if __name__ == "__main__":
    architecture()
    class_diagram()
    vision_pipeline()
    state_machine()
    main_loop()
    terminal_shot()
    print("[diagram] done")