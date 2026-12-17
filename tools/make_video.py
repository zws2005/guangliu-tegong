# -*- coding: utf-8 -*-
"""生成 2–3 分钟 1080p 演示视频（合成源预览版）。

视频明确标注 SYNTHETIC SOURCE PREVIEW；收到真实摄像头录屏后，
只需替换真人片段并把该标注改为 CAMERA INPUT，即可生成提交版。
"""
import math
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
SHOTS = DEMO / "screenshots"
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT = DEMO / "演示视频_合成源预览.mp4"
MUSIC = DEMO / "_demo_music.wav"

W, H = 1920, 1080
GAME_W, GAME_H = 1280, 720
FPS = 30
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
FONT_REG = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_MONO = Path(r"C:\Windows\Fonts\consola.ttf")
if not FONT_BOLD.exists():
    FONT_BOLD = FONT_REG
if not FONT_REG.exists():
    FONT_REG = Path(r"C:\Windows\Fonts\simhei.ttf")


# ---------------- 音频 ----------------
def make_music(duration, path):
    sr = 44100
    n = int(duration * sr)
    out = np.zeros((n, 2), dtype=np.float32)
    bpm = 112.0
    beat = 60.0 / bpm
    bar = beat * 4
    chords = [
        (220.00, 261.63, 329.63),   # Am
        (174.61, 220.00, 261.63),   # F
        (130.81, 164.81, 196.00),   # C
        (196.00, 246.94, 293.66),   # G
    ]
    rng = np.random.default_rng(2026)
    bars = int(math.ceil(duration / bar)) + 1
    for b in range(bars):
        t0 = b * bar
        if t0 >= duration:
            break
        start = int(t0 * sr)
        length = min(int(bar * sr), n - start)
        if length <= 0:
            break
        t = np.arange(length) / sr
        env = np.minimum(1.0, t / 0.35) * np.minimum(1.0, (bar - t) / 0.45)
        chord = chords[b % len(chords)]
        pad = np.zeros(length, dtype=np.float32)
        for f in chord:
            pad += np.sin(2 * math.pi * f * t).astype(np.float32)
            pad += 0.45 * np.sin(2 * math.pi * f * 1.006 * t + 0.7).astype(np.float32)
        pad *= 0.026 * env
        root = chord[0] / 2
        bass = (np.sin(2 * math.pi * root * t) * 0.10
                + np.sin(2 * math.pi * root * 2 * t) * 0.035) * env
        # 八分音符琶音
        arp = np.zeros(length, dtype=np.float32)
        for k in range(8):
            ts = k * beat / 2
            i0 = int(ts * sr)
            if i0 >= length:
                break
            seg = min(int(beat / 2 * sr), length - i0)
            tt = np.arange(seg) / sr
            f = chord[k % len(chord)] * (2 if k % 4 in (1, 2) else 1)
            arp[i0:i0 + seg] += (np.sin(2 * math.pi * f * tt) * 0.045
                                 * np.exp(-tt * 8.0)).astype(np.float32)
        # 底鼓与军鼓/踩镲
        drums = np.zeros(length, dtype=np.float32)
        for k in range(4):
            i0 = int((k * beat) * sr)
            if i0 >= length:
                break
            seg = min(int(0.18 * sr), length - i0)
            tt = np.arange(seg) / sr
            f = 58 * np.exp(-tt * 16) + 38
            drums[i0:i0 + seg] += (np.sin(2 * math.pi * f * tt) * 0.16
                                   * np.exp(-tt * 18)).astype(np.float32)
        for k in range(8):
            i0 = int((k * beat / 2) * sr)
            if i0 >= length:
                break
            seg = min(int(0.045 * sr), length - i0)
            if seg <= 0:
                break
            noise = rng.normal(0, 1, seg).astype(np.float32)
            drums[i0:i0 + seg] += noise * 0.018 * np.exp(-np.arange(seg) / (0.012 * sr))
        left = pad * 0.95 + bass + arp + drums
        right = pad * 1.05 + bass + arp * 0.9 + drums
        out[start:start + length, 0] += left
        out[start:start + length, 1] += right
    # 整体淡入淡出与归一化
    fade_in = int(2.5 * sr)
    fade_out = int(5.0 * sr)
    out[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)[:, None]
    out[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)[:, None]
    peak = float(np.max(np.abs(out))) or 1.0
    out = np.clip(out / peak * 0.55, -1, 1)
    pcm = (out * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(pcm.tobytes())
    print(f"[audio] {path} {duration:.1f}s")


# ---------------- 文字与画面 ----------------
def font(size, bold=True, mono=False):
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    if not Path(path).exists():
        path = FONT_REG
    return ImageFont.truetype(str(path), size)


def fit_image(path, contain=False):
    img = Image.open(path).convert("RGB")
    if contain:
        canvas = Image.new("RGB", (W, H), (7, 10, 20))
        img = ImageOps.contain(img, (W - 120, H - 180), Image.LANCZOS)
        canvas.paste(img, ((W - img.width) // 2, (H - img.height) // 2 + 20))
        return canvas
    return ImageOps.fit(img, (W, H), Image.LANCZOS, centering=(0.5, 0.5))


def dim(img, amount=0.5):
    black = Image.new("RGB", img.size, (4, 7, 14))
    return Image.blend(img, black, amount)


def rounded(draw, box, radius, fill, outline=None, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_chip(img, text="SYNTHETIC SOURCE PREVIEW", color=(255, 170, 80)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(22, True)
    tw = d.textlength(text, font=f)
    rounded(d, (42, 38, 42 + tw + 44, 88), 12, (8, 13, 24, 210), color + (220,), 2)
    d.ellipse((60, 55, 72, 67), fill=color)
    d.text((84, 48), text, font=f, fill=(245, 248, 252))
    img.alpha_composite(layer)


def draw_caption(img, text, subtitle=None):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(36, True)
    max_w = 1540
    lines = []
    line = ""
    for ch in text:
        if d.textlength(line + ch, font=f) > max_w:
            lines.append(line)
            line = ch
        else:
            line += ch
    if line:
        lines.append(line)
    fsub = font(24, False)
    lh = 48
    h = 34 + len(lines) * lh + (38 if subtitle else 0)
    y0 = H - h - 32
    rounded(d, (48, y0, W - 48, y0 + h), 16, (6, 10, 20, 205), (53, 242, 230, 120), 1)
    d.rectangle((48, y0, 56, y0 + h), fill=(53, 242, 230, 230))
    y = y0 + 18
    for ln in lines:
        d.text((80, y), ln, font=f, fill=(240, 248, 252))
        y += lh
    if subtitle:
        d.text((80, y + 2), subtitle, font=fsub, fill=(125, 211, 252))
    img.alpha_composite(layer)


def draw_progress(img, progress):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((0, H - 6, W, H), fill=(255, 255, 255, 24))
    d.rectangle((0, H - 6, int(W * progress), H), fill=(53, 242, 230, 210))
    img.alpha_composite(layer)


def decorate(frame, caption, subtitle, progress):
    if frame.shape[:2] != (H, W):
        frame = np.array(ImageOps.fit(Image.fromarray(frame), (W, H), Image.LANCZOS))
    img = Image.fromarray(frame, "RGB").convert("RGBA")
    draw_chip(img)
    if caption:
        draw_caption(img, caption, subtitle)
    draw_progress(img, progress)
    return np.array(img.convert("RGB"))


# ---------------- 静态卡片 ----------------
def card(path, title, bullets=(), duration=6, contain=False, dark=0.45):
    base = fit_image(path, contain=contain)
    base = dim(base, dark).convert("RGBA")
    d = ImageDraw.Draw(base)
    if title:
        f = font(64, True)
        d.text((90, 150), title, font=f, fill=(245, 250, 255))
        d.rectangle((90, 235, 90 + 160, 241), fill=(53, 242, 230))
    if bullets:
        f = font(34, False)
        y = 300
        for b in bullets:
            d.text((96, y), "•  " + b, font=f, fill=(225, 236, 245))
            y += 58
    return np.array(base.convert("RGB"))


# ---------------- 游戏录制 ----------------
def game_frame(game):
    game.draw()
    raw = pygame.image.tostring(game.screen, "RGB")
    return np.frombuffer(raw, dtype=np.uint8).reshape((GAME_H, GAME_W, 3)).copy()


def open_game(mode="solo"):
    screen = pygame.display.set_mode((GAME_W, GAME_H))
    game = Game(screen, vision_mode="synthetic", autoplay=True, mute=True, mode=mode)
    game.god_mode = True
    game.start_game(mode)
    game.god_mode = True
    return game


def record_game(game, seconds, caption, subtitle="", debug=False, prep=None, post=None):
    frames = int(seconds * FPS)
    if debug:
        game.show_cv_debug = True
    start = time.perf_counter()
    for i in range(frames):
        if prep:
            prep(game, i)
        game.update(1.0 / 60.0)
        game.update(1.0 / 60.0)
        if post:
            post(game, i)
        frame = game_frame(game)
        progress = video_progress[0] + seconds / total_duration * (i / max(1, frames - 1))
        emit(decorate(frame, caption, subtitle, progress))
        wait_until(start + (i + 1) / FPS)
    game.shutdown()


def wait_until(t):
    delay = t - time.perf_counter()
    if delay > 0:
        time.sleep(delay)


# ---------------- 主流程 ----------------
video_progress = [0.0]
total_duration = 136.0
segments = [
    ("title", 6),
    ("intro", 7),
    ("pipeline", 8),
    ("solo", 14),
    ("highway", 14),
    ("skills", 10),
    ("debug", 20),
    ("coop", 10),
    ("boss", 28),
    ("victory", 6),
    ("code", 5),
    ("outro", 8),
]
assert sum(s[1] for s in segments) == total_duration, sum(s[1] for s in segments)

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
sys.path.insert(0, str(ROOT / "src"))
from game import settings as S  # noqa: E402
S.init(GAME_W, GAME_H)
from game.game import Game  # noqa: E402
from game.controls import Intent  # noqa: E402

pygame.init()
pygame.mixer.init(44100, -16, 2, 512)

ffmpeg = shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
if not Path(ffmpeg).exists() and not shutil.which("ffmpeg"):
    raise SystemExit("ffmpeg not found")
make_music(total_duration + 1.0, MUSIC)

cmd = [
    ffmpeg, "-y", "-loglevel", "error",
    "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-i", str(MUSIC),
    "-c:v", "libx264", "-preset", "superfast", "-crf", "20",
    "-threads", "0",
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
    "-shortest", "-movflags", "+faststart", str(OUT),
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)


def emit(frame):
    if frame.shape != (H, W, 3):
        raise ValueError(f"bad frame shape {frame.shape}")
    proc.stdin.write(frame.tobytes())


def advance(seconds):
    video_progress[0] += seconds / total_duration


try:
    # 1. 标题卡
    advance(6)
    title_art = ROOT / "assets" / "images" / "ui" / "title_bg.png"
    base = fit_image(title_art if title_art.exists() else SHOTS / "01_title.png")
    base = base.convert("RGBA")
    d = ImageDraw.Draw(base)
    d.text((94, 126), "光流特工：霓虹突围", font=font(76, True), fill=(0, 0, 0, 190))
    d.text((90, 122), "光流特工：霓虹突围", font=font(76, True), fill=(245, 250, 255))
    d.text((94, 224), "FLOW AGENT : NEON BREAKOUT", font=font(28, False), fill=(0, 0, 0, 190))
    d.text((90, 220), "FLOW AGENT : NEON BREAKOUT", font=font(28, False), fill=(125, 235, 245))
    d.rectangle((0, H - 170, W, H), fill=(6, 10, 20, 190))
    d.text((90, H - 122), "2–3 分钟功能演示  ·  计算机视觉期末大作业", font=font(40, True),
           fill=(240, 248, 252))
    d.text((90, H - 70), "合成源预览：真实摄像头片段将在提交版替换本段", font=font(26, False),
           fill=(148, 163, 184))
    title_frame = np.array(base.convert("RGB"))
    for i in range(6 * FPS):
        emit(decorate(title_frame, "", "", i / (6 * FPS - 1) * (6 / total_duration)))
        wait_until(time.perf_counter() + 1.0 / FPS)

    # 2. 项目一览
    advance(7)
    intro_bg = ROOT / "assets" / "images" / "bg" / "sky.png"
    intro = card(intro_bg if intro_bg.exists() else SHOTS / "02_gameplay.png",
                 "光流特工：霓虹突围",
                 ["一个能玩的视觉作业：摄像头手势 × 横版射击 × 本地双人",
                  "街机 5 波 / 闯关 3 关 + 两阶段裁决者 + 3 种 NEON 技能",
                  "背景差分、帧差与 Lucas–Kanade 光流全部 CPU 实时"],
                 dark=0.58)
    for i in range(7 * FPS):
        emit(decorate(intro, "", "", 6 / total_duration + i / (7 * FPS - 1) * (7 / total_duration)))
        wait_until(time.perf_counter() + 1.0 / FPS)

    # 3. 视觉链路
    advance(8)
    pipe = card(DIAGRAMS / "vision_pipeline.png", "", (), contain=True, dark=0.18)
    for i in range(8 * FPS):
        emit(decorate(pipe, "320×240 → KNN + 帧差 → 形态学 → 最大连通域 → LK 光流 → 事件",
                      "全部 CPU 实时计算，分析线程约 30 fps，与 60 fps 主循环解耦",
                      13 / total_duration + i / (8 * FPS - 1) * (8 / total_duration)))
        wait_until(time.perf_counter() + 1.0 / FPS)

    # 4. 单人战斗
    advance(14)
    game = open_game("solo")
    game.director.force_wave(1)
    game.player.energy = 100
    record_game(game, 14,
                "单人模式：身体左右移动 / 起身跳跃 / 自动索敌开火",
                "绿色运动掩码驱动角色；键盘随时可以接管",
                debug=False)

    # 4b. 雨夜高架与新增敌人
    advance(14)
    game = open_game("solo")
    game.director.force_wave(2)
    game.player.energy = 100
    record_game(game, 14,
                "雨夜高架：壁垒举盾、长针激光预警、执剑者突进",
                "三套关卡主题与七类敌人；背后/地下/空中入场先显示预警",
                debug=False)

    # 5. 技能
    advance(10)
    game = open_game("solo")
    game.director.force_wave(2)

    def skills_prep(g, i):
        g.player.energy = 100.0
        if i == 20:
            g.player.try_shield()
        elif i == 70:
            g.player.try_nova()
        elif i == 120:
            g.player.try_dash()
        elif i == 200:
            g.player.try_nova()

    record_game(game, 10,
                "NEON 技能：冲刺 · 脉冲新星 · 护盾",
                "能量自动回复；击杀与拾取补给加速充能",
                debug=False, prep=skills_prep)

    # 6. 视觉调试
    advance(20)
    game = open_game("solo")
    game.director.force_wave(1)
    game.show_cv_debug = True
    record_game(game, 20,
                "TAB 调试：绿色运动区域 + 粉色 LK 光流 + 青色质心",
                "画面同时显示能量、阈值、质心位置与单帧处理耗时",
                debug=True)

    # 7. 双人
    advance(10)
    game = open_game("coop")
    game.director.force_wave(1)
    for p in game.players:
        p.energy = 80

    def coop_post(g, i):
        if len(g.players) > 1:
            p2 = g.players[1]
            p2.x = min(g.width - 80, max(80, g.player.x + 78 + 12 * math.sin(i * 0.05)))
            if i % 12 == 0:
                g.player_fire(p2)

    record_game(game, 10,
                "本地双人：独立 HUD 与能量，共享分数与连击",
                "任意一人倒下不会结束；两人都倒下才失败",
                debug=False, post=coop_post)

    # 8. BOSS
    advance(28)
    game = open_game("solo")
    game.start_game("solo", campaign=True)
    game.god_mode = True
    game.director.force_wave(5)
    game.player.energy = 100
    adjusted = [False]

    def boss_post(g, i):
        for e in g.enemies:
            if getattr(e, "kind", "") == "boss" and not adjusted[0]:
                e.max_hp = e.hp = 600
                adjusted[0] = True
        if i == 420:
            for e in g.enemies:
                if getattr(e, "kind", "") == "boss" and getattr(e, "phase", 1) == 1:
                    e.hp = int(e.max_hp * 0.45)
        if i % 90 == 0:
            g.player.energy = 100

    record_game(game, 28,
                "终局 BOSS「磁暴裁决者」：半血解放为「裁决核心」",
                "5 连射与 14 发环形弹幕；用护盾吃弹幕、用脉冲新星清场",
                debug=False, post=boss_post)

    # 9. 胜利结算
    advance(6)
    victory = card(SHOTS / "07_victory.png", "", (), dark=0.12)
    for i in range(6 * FPS):
        emit(decorate(victory, "完整流程：闯关三关 → 两阶段裁决者 → 结算",
                      "分数、击破数、最高连击、波次、任务用时与受伤次数",
                      120 / total_duration + i / (6 * FPS - 1) * (6 / total_duration)))
        wait_until(time.perf_counter() + 1.0 / FPS)

    # 10. 代码结构
    advance(5)
    code_card = card(SHOTS / "10_code_structure.png", "", (), dark=0.15)
    for i in range(5 * FPS):
        emit(decorate(code_card, "src/game · src/vision · assets · docs · demo · tools",
                      "67 项自检、四组性能基准、16 张关键截图均可复现",
                      126 / total_duration + i / (5 * FPS - 1) * (5 / total_duration)))
        wait_until(time.perf_counter() + 1.0 / FPS)

    # 11. 结尾
    advance(8)
    outro = card(title_art if title_art.exists() else SHOTS / "01_title.png", "技术指标", [
        "1280×720 合成视觉：平均 167.4 FPS / P99 104.9 FPS",
        "1920×1080 合成视觉：平均 116.1 FPS / P99 73.2 FPS",
        "67/67 自检通过；键盘与摄像头可同时操作",
        "1/2 街机 · 3/4 闯关 · D 难度 · V 摄像头",
    ], dark=0.62)
    for i in range(8 * FPS):
        emit(decorate(outro, "真实摄像头片段将在提交版替换本段合成源",
                      "SYNTHETIC INPUT 仅用于无摄像头时的流程演示，不冒充实测",
                      131 / total_duration + i / (8 * FPS - 1) * (8 / total_duration)))
        wait_until(time.perf_counter() + 1.0 / FPS)

finally:
    try:
        proc.stdin.close()
    except Exception:
        pass
    err = proc.stderr.read().decode("utf-8", errors="replace")
    code = proc.wait()
    if code != 0:
        print(err[-4000:])
        raise SystemExit(f"ffmpeg failed: {code}")
    print(f"[video] {OUT}")

try:
    MUSIC.unlink()
except OSError:
    pass
