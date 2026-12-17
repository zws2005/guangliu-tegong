# -*- coding: utf-8 -*-
"""程序化占位美术。

所有美术资源都有两种来源：
1. assets/images/ 下的生成图（优先）；
2. 本文件用 pygame 图元绘制的占位图（缺图时兜底）。
占位图保持与正式素材相同的帧数与锚点，替换时无需改代码。
"""
import math
import random

import pygame

from . import settings as S

OUTLINE = (5, 8, 16)
SUIT_DARK = (24, 37, 56)
SUIT = (36, 55, 78)
SUIT_HI = (54, 82, 108)
BOOT = (18, 26, 40)
GUN = (46, 54, 70)
GUN_HI = (96, 112, 132)
RUST = (156, 76, 58)
RUST_DARK = (96, 48, 42)
IRON = (52, 58, 72)
IRON_DARK = (30, 35, 46)


def _canvas(w, h):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    return s


def _glow(surface, center, radius, color, alpha=70, layers=4):
    g = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for i in range(layers, 0, -1):
        r = max(1, int(radius * i / layers))
        a = max(8, int(alpha / i))
        pygame.draw.circle(g, (*color, a), (radius, radius), r)
    surface.blit(g, (int(center[0] - radius), int(center[1] - radius)))


def _thick_line(surf, color, p1, p2, width):
    pygame.draw.line(surf, OUTLINE, p1, p2, width + 4)
    pygame.draw.line(surf, color, p1, p2, width)


def _poly(surf, color, points):
    pygame.draw.polygon(surf, OUTLINE, points)
    inner = []
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    for x, y in points:
        inner.append((x + (cx - x) * 0.06, y + (cy - y) * 0.06))
    pygame.draw.polygon(surf, color, inner)


def _gun(surf, hand, angle_deg):
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    px, py = -dy, dx
    hx, hy = hand
    pts = [
        (hx + dx * 1 + px * 5, hy + dy * 1 + py * 5),
        (hx + dx * 23 + px * 5, hy + dy * 23 + py * 5),
        (hx + dx * 23 - px * 4, hy + dy * 23 - py * 4),
        (hx + dx * 1 - px * 4, hy + dy * 1 - py * 4),
    ]
    pygame.draw.polygon(surf, OUTLINE, pts)
    pygame.draw.polygon(surf, GUN, pts)
    pygame.draw.line(
        surf,
        GUN_HI,
        (hx + dx * 5, hy + dy * 5),
        (hx + dx * 18, hy + dy * 18),
        2,
    )
    pygame.draw.circle(surf, S.CYAN, (int(hx + dx * 10), int(hy + dy * 10)), 2)


def _agent_pose(pose):
    s = _canvas(128, 128)
    bob = pose.get("bob", 0)
    head_dx, head_dy = pose.get("head_dx", 0), pose.get("head_dy", 0)

    lhip = (53, 84 + bob)
    rhip = (71, 84 + bob)
    lfoot = pose.get("lfoot", (47, 120))
    rfoot = pose.get("rfoot", (76, 120))
    lknee = pose.get("lknee", (lhip[0] - 3, (lhip[1] + lfoot[1]) // 2))
    rknee = pose.get("rknee", (rhip[0] + 3, (rhip[1] + rfoot[1]) // 2))
    lhand = pose.get("lhand", (41, 74 + bob))
    rhand = pose.get("rhand", (103, 66 + bob))
    gun_angle = pose.get("gun_angle", 0)

    # 后臂与后腿先画，形成清晰的前后层次
    _thick_line(s, SUIT_DARK, (51, 58 + bob), lhand, 7)
    _thick_line(s, SUIT_DARK, lhip, lknee, 10)
    _thick_line(s, SUIT_DARK, lknee, lfoot, 9)
    pygame.draw.ellipse(s, OUTLINE, (lfoot[0] - 8, lfoot[1] - 4, 17, 10))
    pygame.draw.ellipse(s, BOOT, (lfoot[0] - 6, lfoot[1] - 3, 14, 8))

    _thick_line(s, SUIT, rhip, rknee, 11)
    _thick_line(s, SUIT, rknee, rfoot, 10)
    pygame.draw.ellipse(s, OUTLINE, (rfoot[0] - 8, rfoot[1] - 4, 18, 11))
    pygame.draw.ellipse(s, SUIT_HI, (rfoot[0] - 6, rfoot[1] - 3, 15, 9))

    # 背包
    pygame.draw.rect(s, OUTLINE, (36, 50 + bob, 16, 26), border_radius=4)
    pygame.draw.rect(s, S.ORANGE, (39, 53 + bob, 10, 20), border_radius=3)
    pygame.draw.line(s, S.WHITE, (41, 62 + bob), (47, 62 + bob), 2)

    # 躯干
    torso = [(46, 42 + bob), (78, 42 + bob), (82, 86 + bob), (44, 86 + bob)]
    _poly(s, SUIT, torso)
    pygame.draw.polygon(s, SUIT_HI, [(78, 44 + bob), (82, 86 + bob), (70, 86 + bob), (68, 44 + bob)])
    pygame.draw.line(s, S.CYAN, (49, 48 + bob), (53, 78 + bob), 3)
    pygame.draw.line(s, S.CYAN_DIM, (48, 64 + bob), (63, 64 + bob), 2)
    pygame.draw.circle(s, S.ORANGE, (63, 74 + bob), 3)

    # 头盔
    hx, hy = 62 + head_dx, 29 + bob + head_dy
    pygame.draw.circle(s, OUTLINE, (hx, hy), 18)
    pygame.draw.circle(s, SUIT, (hx, hy), 15)
    pygame.draw.circle(s, SUIT_HI, (hx - 2, hy - 3), 11)
    visor = [(hx - 10, hy - 6), (hx + 12, hy - 5), (hx + 14, hy + 4), (hx - 8, hy + 6)]
    pygame.draw.polygon(s, OUTLINE, visor)
    pygame.draw.polygon(s, S.CYAN, [(x, y) for x, y in visor])
    pygame.draw.line(s, S.WHITE, (hx + 1, hy - 2), (hx + 10, hy - 1), 2)
    pygame.draw.rect(s, S.NAVY, (hx - 6, hy + 7, 18, 6), border_radius=2)
    _glow(s, (hx + 2, hy), 22, S.CYAN, 55, 3)

    # 前臂与手枪
    _thick_line(s, SUIT, (76, 56 + bob), rhand, 8)
    pygame.draw.circle(s, OUTLINE, (int(rhand[0]), int(rhand[1])), 6)
    pygame.draw.circle(s, SUIT_HI, (int(rhand[0]), int(rhand[1])), 5)
    _gun(s, rhand, gun_angle)

    if pose.get("hurt"):
        for i in range(5):
            a = -2.4 + i * 0.45
            x0, y0 = 58 + math.cos(a) * 12, 58 + math.sin(a) * 12
            x1, y1 = 58 + math.cos(a) * (20 + i), 58 + math.sin(a) * (20 + i)
            pygame.draw.line(s, S.ORANGE, (x0, y0), (x1, y1), 2)
        _glow(s, (63, 45), 30, S.RED, 40, 3)
    return s


def agent_sheet():
    poses = [
        dict(),
        dict(bob=-1, rhand=(102, 64)),
        dict(bob=1, lfoot=(42, 119), rfoot=(83, 117), lknee=(47, 103), rknee=(77, 101),
             lhand=(34, 79), rhand=(105, 65)),
        dict(bob=-1, lfoot=(54, 117), rfoot=(72, 120), lknee=(60, 105), rknee=(72, 104),
             lhand=(44, 72), rhand=(100, 68)),
        dict(bob=1, lfoot=(79, 119), rfoot=(45, 117), lknee=(74, 103), rknee=(54, 102),
             lhand=(35, 77), rhand=(106, 66)),
        dict(bob=-1, lfoot=(58, 120), rfoot=(66, 116), lknee=(58, 104), rknee=(69, 103),
             lhand=(44, 74), rhand=(101, 66)),
        dict(bob=-2, lfoot=(44, 103), rfoot=(85, 101), lknee=(38, 94), rknee=(88, 93),
             lhand=(45, 64), rhand=(102, 55), gun_angle=-32),
        dict(bob=2, head_dx=-4, head_dy=1, lfoot=(44, 120), rfoot=(79, 120),
             lhand=(34, 64), rhand=(96, 80), gun_angle=24, hurt=True),
    ]
    sheet = _canvas(128 * len(poses), 128)
    for i, p in enumerate(poses):
        sheet.blit(_agent_pose(p), (i * 128, 0))
    return sheet


def _soldier_pose(kind):
    s = _canvas(96, 96)
    walk = -1 if kind == "walk_b" else (1 if kind == "walk_a" else 0)
    aim = kind == "aim"
    hit = kind == "hit"
    shake = 2 if hit else 0

    lfoot = (35 - walk * 5, 88)
    rfoot = (59 + walk * 5, 88)
    for hip, foot, col in (((42, 68), lfoot, RUST_DARK), ((57, 68), rfoot, RUST)):
        knee = ((hip[0] + foot[0]) // 2 + 2, (hip[1] + foot[1]) // 2)
        _thick_line(s, IRON_DARK, hip, knee, 8)
        _thick_line(s, col, knee, foot, 7)
        pygame.draw.ellipse(s, OUTLINE, (foot[0] - 6, foot[1] - 3, 14, 8))

    body_x = 28 + shake
    pygame.draw.rect(s, OUTLINE, (body_x - 2, 34, 44, 38), border_radius=5)
    pygame.draw.rect(s, RUST, (body_x, 36, 40, 34), border_radius=4)
    pygame.draw.rect(s, RUST_DARK, (body_x + 4, 55, 32, 12), border_radius=2)
    pygame.draw.line(s, S.ORANGE, (body_x + 6, 42), (body_x + 32, 42), 2)
    pygame.draw.circle(s, S.CYAN_DIM, (body_x + 22, 61), 3)

    head_y = 28
    pygame.draw.circle(s, OUTLINE, (body_x + 8, head_y), 13)
    pygame.draw.circle(s, IRON, (body_x + 8, head_y), 10)
    eye_color = S.RED if not hit else S.WHITE
    pygame.draw.circle(s, eye_color, (body_x + 2, head_y), 4)
    _glow(s, (body_x + 2, head_y), 12, S.RED, 90, 3)
    pygame.draw.line(s, S.ORANGE, (body_x + 8, 16), (body_x + 8, 8), 2)

    if aim:
        _thick_line(s, IRON, (body_x + 4, 46), (body_x - 14, 50), 6)
        pygame.draw.rect(s, OUTLINE, (body_x - 30, 45, 22, 10), border_radius=2)
        pygame.draw.rect(s, GUN, (body_x - 28, 47, 19, 6), border_radius=2)
        pygame.draw.circle(s, S.RED, (body_x - 28, 50), 3)
        _glow(s, (body_x - 28, 50), 12, S.RED, 60, 3)
    else:
        _thick_line(s, IRON, (body_x + 4, 46), (body_x - 8, 66), 6)
        pygame.draw.rect(s, OUTLINE, (body_x - 12, 63, 18, 8), border_radius=2)

    if hit:
        rnd = random.Random(7)
        for _ in range(9):
            x = body_x + rnd.randint(-2, 34)
            y = 38 + rnd.randint(0, 28)
            a = rnd.uniform(0, math.tau)
            pygame.draw.line(s, rnd.choice([S.ORANGE, S.WHITE, S.RED]),
                             (x, y), (x + math.cos(a) * 9, y + math.sin(a) * 9), 2)
        _glow(s, (body_x + 20, 50), 30, S.ORANGE, 35, 3)
    return s


def soldier_sheet():
    sheet = _canvas(96 * 4, 96)
    for i, kind in enumerate(("walk_a", "walk_b", "aim", "hit")):
        sheet.blit(_soldier_pose(kind), (i * 96, 0))
    return sheet


def _drone_pose(kind):
    s = _canvas(96, 96)
    cx, cy = 49, 44
    hit = kind == "hit"
    attack = kind == "attack"
    b = 1 if kind == "hover_b" else 0
    shake = 2 if hit else 0

    for i, (x, y) in enumerate(((28, 26), (70, 26), (28, 62), (70, 62))):
        pygame.draw.line(s, OUTLINE, (cx, cy), (x, y), 4)
        pygame.draw.line(s, IRON, (cx, cy), (x, y), 2)
        ang = (i * 0.8 + b * 0.25)
        dx, dy = math.cos(ang) * 11, math.sin(ang) * 4
        pygame.draw.ellipse(s, OUTLINE, (x - 11, y - 4, 22, 8), 3)
        pygame.draw.line(s, S.MAGENTA if attack else S.GREY, (x - dx, y - dy), (x + dx, y + dy), 2)

    pygame.draw.circle(s, OUTLINE, (cx + shake, cy), 22)
    pygame.draw.circle(s, (92, 40, 78), (cx + shake, cy), 19)
    pygame.draw.circle(s, S.MAGENTA, (cx + shake, cy), 13)
    pygame.draw.circle(s, (48, 24, 48), (cx + shake, cy), 9)
    pygame.draw.circle(s, S.MAGENTA, (cx - 11 + shake, cy - 2), 7)
    lens = S.WHITE if attack else (255, 190, 220)
    pygame.draw.circle(s, lens, (cx - 12 + shake, cy - 2), 4)
    _glow(s, (cx - 12 + shake, cy - 2), 16 if attack else 10, S.MAGENTA, 100, 3)

    pygame.draw.rect(s, OUTLINE, (cx - 8 + shake, 58, 18, 14), border_radius=3)
    pygame.draw.rect(s, GUN, (cx - 6 + shake, 60, 14, 10), border_radius=2)
    pygame.draw.circle(s, S.RED if attack else S.CYAN_DIM, (cx - 6 + shake, 65), 3)
    if attack:
        _glow(s, (cx - 8 + shake, 65), 14, S.RED, 80, 3)

    if hit:
        rnd = random.Random(11)
        for _ in range(8):
            x = cx + rnd.randint(-16, 16)
            y = cy + rnd.randint(-14, 14)
            a = rnd.uniform(0, math.tau)
            pygame.draw.line(s, rnd.choice([S.ORANGE, S.WHITE]), (x, y),
                             (x + math.cos(a) * 8, y + math.sin(a) * 8), 2)
        _glow(s, (cx, cy), 28, S.ORANGE, 30, 3)
        pygame.draw.circle(s, (40, 40, 45), (cx + 14, cy - 16), 5)
        pygame.draw.circle(s, (60, 60, 65), (cx + 18, cy - 21), 3)
    return s


def drone_sheet():
    sheet = _canvas(96 * 4, 96)
    for i, kind in enumerate(("hover_a", "hover_b", "attack", "hit")):
        sheet.blit(_drone_pose(kind), (i * 96, 0))
    return sheet


def _boss_pose(kind):
    s = _canvas(320, 320)
    aim = kind == "aim"
    damaged = kind == "damaged"
    dead = kind == "destroyed"
    sink = 18 if dead else 0

    # 腿与脚
    for hip, foot, col in (((122, 208), (100, 300), IRON_DARK), ((198, 208), (226, 300), IRON)):
        knee = ((hip[0] + foot[0]) // 2 - 6, (hip[1] + foot[1]) // 2)
        _thick_line(s, col, hip, (knee[0], knee[1] + sink), 22)
        _thick_line(s, col, (knee[0], knee[1] + sink), (foot[0], foot[1]), 18)
        pygame.draw.rect(s, OUTLINE, (foot[0] - 24, foot[1] - 10, 48, 18), border_radius=4)
        pygame.draw.rect(s, IRON, (foot[0] - 20, foot[1] - 8, 40, 12), border_radius=3)
        pygame.draw.circle(s, OUTLINE, knee, 13)
        pygame.draw.circle(s, S.ORANGE if damaged else S.CYAN_DIM, knee, 7)

    # 躯干
    torso = [(84, 96 + sink), (244, 96 + sink), (258, 216 + sink), (68, 216 + sink)]
    _poly(s, IRON, torso)
    pygame.draw.polygon(s, IRON_DARK, [(84, 96 + sink), (150, 96 + sink), (140, 216 + sink), (68, 216 + sink)])
    pygame.draw.line(s, S.ORANGE, (96, 112 + sink), (238, 112 + sink), 5)
    pygame.draw.line(s, S.GREY, (84, 200 + sink), (252, 200 + sink), 3)
    for x in (110, 146, 198, 230):
        pygame.draw.circle(s, OUTLINE, (x, 186 + sink), 4)
        pygame.draw.circle(s, S.GREY, (x, 186 + sink), 2)

    # 胸口反应炉
    core = S.WHITE if aim else (S.CYAN if not dead else (35, 70, 74))
    pygame.draw.circle(s, OUTLINE, (162, 152 + sink), 29)
    pygame.draw.circle(s, (10, 26, 34), (162, 152 + sink), 25)
    pygame.draw.circle(s, core, (162, 152 + sink), 15)
    pygame.draw.circle(s, S.WHITE, (158, 148 + sink), 6)
    _glow(s, (162, 152 + sink), 54 if not dead else 24, S.CYAN, 65 if not dead else 20, 4)

    # 头部
    pygame.draw.rect(s, OUTLINE, (84, 68 + sink, 70, 44), border_radius=6)
    pygame.draw.rect(s, IRON, (88, 72 + sink, 62, 36), border_radius=4)
    pygame.draw.rect(s, S.DARK, (92, 82 + sink, 38, 12), border_radius=2)
    eye = S.RED if not dead else (80, 30, 30)
    pygame.draw.circle(s, eye, (99, 88 + sink), 5)
    _glow(s, (99, 88 + sink), 18, S.RED, 80 if not dead else 20, 3)
    pygame.draw.line(s, S.ORANGE, (120, 68 + sink), (120, 52 + sink), 3)
    pygame.draw.circle(s, S.RED, (120, 50 + sink), 3)

    # 右臂导弹舱
    pygame.draw.rect(s, OUTLINE, (234, 118 + sink, 46, 32), border_radius=5)
    pygame.draw.rect(s, IRON_DARK, (238, 122 + sink, 38, 24), border_radius=4)
    for x in (246, 258, 270):
        pygame.draw.circle(s, S.ORANGE, (x, 134 + sink), 3)

    # 左臂巨炮
    shoulder = (96, 128 + sink)
    if aim:
        elbow, muzzle = (56, 140 + sink), (8, 140 + sink)
    else:
        elbow, muzzle = (50, 162 + sink), (14, 188 + sink)
    _thick_line(s, IRON, shoulder, elbow, 24)
    pygame.draw.circle(s, OUTLINE, elbow, 18)
    pygame.draw.circle(s, IRON_DARK, elbow, 13)
    barrel = [(elbow[0] - 10, elbow[1] - 17), (muzzle[0] + 4, muzzle[1] - 17),
              (muzzle[0] + 4, muzzle[1] + 17), (elbow[0] - 10, elbow[1] + 17)]
    _poly(s, IRON_DARK, barrel)
    pygame.draw.rect(s, OUTLINE, (muzzle[0] - 6, muzzle[1] - 20, 14, 40), border_radius=3)
    pygame.draw.rect(s, S.ORANGE if aim else GUN, (muzzle[0] - 3, muzzle[1] - 16, 8, 32), border_radius=2)
    if aim:
        pygame.draw.circle(s, S.WHITE, (muzzle[0] - 3, muzzle[1]), 7)
        _glow(s, (muzzle[0] - 3, muzzle[1]), 26, S.ORANGE, 95, 4)

    if damaged:
        rnd = random.Random(21)
        for _ in range(14):
            x = rnd.randint(90, 240)
            y = rnd.randint(100, 205)
            a = rnd.uniform(0, math.tau)
            pygame.draw.line(s, rnd.choice([S.ORANGE, S.WHITE, S.RED]), (x, y),
                             (x + math.cos(a) * 14, y + math.sin(a) * 14), 2)
        pygame.draw.line(s, OUTLINE, (190, 106), (176, 146), 3)
        pygame.draw.line(s, OUTLINE, (176, 146), (196, 168), 3)
        _glow(s, (185, 130), 36, S.ORANGE, 35, 3)
    if dead:
        for i in range(7):
            x = 130 + (i * 17) % 90
            y = 100 + (i * 29) % 80
            pygame.draw.circle(s, (58, 60, 64), (x, y), 12 + (i % 3) * 5)
            pygame.draw.circle(s, (78, 78, 82), (x - 3, y - 4), 8)
        pygame.draw.circle(s, (40, 42, 46), (100, 84), 16)
        pygame.draw.circle(s, (40, 42, 46), (232, 104), 20)
    return s


def boss_sheet():
    sheet = _canvas(320 * 4, 320)
    for i, kind in enumerate(("idle", "aim", "damaged", "destroyed")):
        sheet.blit(_boss_pose(kind), (i * 320, 0))
    return sheet


def explosion_sheet():
    sheet = _canvas(128 * 6, 128)
    rnd = random.Random(99)
    for f in range(6):
        s = _canvas(128, 128)
        radius = 14 + f * 9
        alpha = max(20, 230 - f * 38)
        colors = [(255, 255, 240), (255, 218, 120), (255, 145, 70), (210, 70, 50), (80, 70, 72)]
        for i in range(26):
            a = rnd.uniform(0, math.tau)
            r = rnd.uniform(0, radius * 0.75)
            x = 64 + math.cos(a) * r
            y = 64 + math.sin(a) * r
            size = int(rnd.uniform(radius * 0.22, radius * 0.5))
            color = colors[min(4, f + rnd.randint(-1, 1))]
            pygame.draw.circle(s, (*color, alpha), (int(x), int(y)), size)
        if f >= 3:
            pygame.draw.circle(s, (70, 70, 74, max(10, 90 - (f - 3) * 25)), (64, 58), 26 + f * 4)
        sheet.blit(s, (f * 128, 0))
    return sheet


def player_bullet():
    s = _canvas(48, 16)
    for i, (w, h, a) in enumerate(((46, 14, 35), (36, 10, 70), (24, 6, 140))):
        surf = _canvas(w, h)
        pygame.draw.ellipse(surf, (*S.CYAN, a), (0, 0, w, h))
        s.blit(surf, ((48 - w) // 2, (16 - h) // 2))
    pygame.draw.ellipse(s, (220, 255, 255), (5, 5, 38, 6))
    pygame.draw.ellipse(s, S.WHITE, (24, 6, 20, 4))
    return s


def enemy_bullet():
    s = _canvas(32, 32)
    _glow(s, (16, 16), 16, S.MAGENTA, 120, 4)
    pygame.draw.circle(s, S.MAGENTA, (16, 16), 8)
    pygame.draw.circle(s, (255, 200, 230), (14, 14), 4)
    pygame.draw.circle(s, S.WHITE, (13, 13), 2)
    return s


def heart_icon():
    s = _canvas(64, 64)
    for radius, alpha in ((30, 30), (24, 45), (18, 70)):
        g = _canvas(64, 64)
        pygame.draw.circle(g, (*S.CYAN, alpha), (22, 24), radius // 2)
        pygame.draw.circle(g, (*S.CYAN, alpha), (42, 24), radius // 2)
        pygame.draw.polygon(g, (*S.CYAN, alpha), [(9, 30), (55, 30), (32, 58)])
        s.blit(g, (0, 0))
    pygame.draw.circle(s, S.CYAN, (22, 24), 12)
    pygame.draw.circle(s, S.CYAN, (42, 24), 12)
    pygame.draw.polygon(s, S.CYAN, [(10, 27), (54, 27), (32, 55)])
    pygame.draw.circle(s, S.WHITE, (18, 19), 4)
    pygame.draw.circle(s, (180, 255, 250), (40, 20), 3)
    return s


def portrait():
    s = _canvas(128, 128)
    pygame.draw.rect(s, (10, 22, 34), (0, 0, 128, 128), border_radius=10)
    for y in range(0, 128, 6):
        pygame.draw.line(s, (18, 40, 56), (0, y), (128, y))
    pygame.draw.circle(s, OUTLINE, (64, 70), 40)
    pygame.draw.circle(s, SUIT, (64, 70), 35)
    pygame.draw.circle(s, SUIT_HI, (60, 62), 28)
    pygame.draw.polygon(s, OUTLINE, [(28, 62), (100, 60), (104, 82), (24, 84)])
    pygame.draw.polygon(s, S.CYAN, [(31, 64), (98, 62), (101, 78), (28, 80)])
    pygame.draw.line(s, S.WHITE, (47, 69), (82, 67), 3)
    pygame.draw.rect(s, S.NAVY, (40, 86, 48, 14), border_radius=5)
    pygame.draw.line(s, S.ORANGE, (96, 40), (108, 28), 4)
    pygame.draw.circle(s, S.ORANGE, (108, 28), 4)
    _glow(s, (64, 72), 40, S.CYAN, 35, 3)
    return s


PLACEHOLDERS = {
    "agent": agent_sheet,
    "soldier": soldier_sheet,
    "drone": drone_sheet,
    "boss": boss_sheet,
    "explosion": explosion_sheet,
    "player_bullet": player_bullet,
    "enemy_bullet": enemy_bullet,
    "heart": heart_icon,
    "portrait": portrait,
}