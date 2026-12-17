# -*- coding: utf-8 -*-
"""场景：三层视差背景、程序化霓虹城市、雨与暗角。"""
import math
import random

import pygame

from . import settings as S

THEMES = {
    "city": ("bg/sky.png", "bg/midground.png", "bg/ground.png"),
    "highway": ("bg/sky_highway.png", "bg/mid_highway.png", "bg/ground_highway.png"),
    "core": ("bg/sky_core.png", "bg/mid_core.png", "bg/ground_core.png"),
}


class Scene:
    def __init__(self, assets, width, height, ground_y):
        self.assets = assets
        self.width = width
        self.height = height
        self.ground_y = ground_y
        self.sky_off = 0.0
        self.mid_off = 0.0
        self.ground_off = 0.0
        self.theme = None
        self._themes = {}
        self.set_theme("city")
        self._build_vignette()
        self.rain = []
        rng = random.Random(2026)
        for _ in range(max(40, width // 18)):
            self.rain.append({
                "x": rng.uniform(0, width + 200),
                "y": rng.uniform(0, height),
                "speed": rng.uniform(430, 760),
                "len": rng.uniform(8, 20),
                "alpha": rng.uniform(0.35, 0.8),
            })
        self.embers = []
        for _ in range(24):
            self.embers.append({
                "x": rng.uniform(0, width),
                "y": rng.uniform(0, ground_y),
                "vy": rng.uniform(12, 34),
                "phase": rng.uniform(0, math.tau),
                "color": S.CYAN if rng.random() < 0.6 else S.MAGENTA,
                "r": rng.randint(1, 2),
            })

    # ---------- 构建 ----------
    def set_theme(self, name):
        name = name if name in THEMES else "city"
        if name == self.theme:
            return
        layers = self._themes.get(name)
        if layers is None:
            layers = self._build_theme(name)
            self._themes[name] = layers
        self.sky, self.mid, self.mid_flip, self.ground, self.ground_flip = layers
        self.theme = name

    def _build_theme(self, name):
        sky_path, mid_path, ground_path = THEMES[name]
        sky = self._build_sky(sky_path)
        mid, mid_flip = self._build_mid(mid_path)
        ground, ground_flip = self._build_ground(ground_path)
        return sky, mid, mid_flip, ground, ground_flip

    def _build_sky(self, rel_path):
        img = self.assets.background(rel_path)
        if img is not None:
            return self._cover(img, self.width, self.height)
        w, h = self.width, self.height
        rng = random.Random(3)
        sky = pygame.Surface((w, h))
        top = (9, 12, 30)
        mid = (34, 18, 58)
        horizon = (92, 36, 74)
        for y in range(h):
            k = y / max(1, h - 1)
            if k < 0.62:
                t = k / 0.62
                c = tuple(int(top[i] + (mid[i] - top[i]) * t) for i in range(3))
            else:
                t = (k - 0.62) / 0.38
                c = tuple(int(mid[i] + (horizon[i] - mid[i]) * t) for i in range(3))
            pygame.draw.line(sky, c, (0, y), (w, y))
        # 星点与光晕
        for _ in range(110):
            x, y = rng.randint(0, w - 1), rng.randint(0, int(h * 0.55))
            c = (rng.randint(90, 170), rng.randint(120, 190), rng.randint(160, 230))
            sky.set_at((x, y), c)
        sx, sy = int(w * 0.72), int(h * 0.24)
        for radius, alpha in ((int(h * 0.16), 18), (int(h * 0.12), 26), (int(h * 0.09), 40)):
            glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*S.MAGENTA, alpha), (radius, radius), radius)
            sky.blit(glow, (sx - radius, sy - radius))
        pygame.draw.circle(sky, (255, 196, 210), (sx, sy), int(h * 0.052))
        pygame.draw.circle(sky, (255, 226, 236), (sx - 8, sy - 6), int(h * 0.036))
        # 远景楼群
        for layer, color, base, hmax in (
            (0, (24, 20, 46), 0.60, 0.22),
            (1, (17, 16, 36), 0.66, 0.30),
        ):
            x = -40
            while x < w + 40:
                bw = rng.randint(int(w * 0.035), int(w * 0.085))
                bh = rng.randint(int(h * 0.06), int(h * hmax))
                top_y = int(h * base) - bh
                pygame.draw.rect(sky, color, (x, top_y, bw, bh + 10))
                if layer == 1:
                    for wx in range(x + 6, x + bw - 4, 10):
                        for wy in range(top_y + 8, int(h * base) - 6, 14):
                            if rng.random() < 0.16:
                                pygame.draw.rect(sky, (rng.randint(80, 150), rng.randint(110, 190), 200),
                                                 (wx, wy, 3, 4))
                x += bw + rng.randint(4, 22)
        # 地平雾
        for i in range(70):
            a = int(2 + i * 1.2)
            fog = pygame.Surface((w, 1), pygame.SRCALPHA)
            fog.fill((120, 70, 120, min(80, a)))
            sky.blit(fog, (0, int(h * 0.55) + i))
        return sky

    def _build_mid(self, rel_path):
        img = self.assets.background(rel_path, key=True)
        layer_h = int(self.height * 0.62)
        if img is not None:
            mid = self._scale_to_h(img, layer_h)
            return mid, pygame.transform.flip(mid, True, False)
        w = self.width
        layer_h = int(self.height * 0.62)
        mid = pygame.Surface((w, layer_h), pygame.SRCALPHA)
        rng = random.Random(8)
        base = layer_h
        # 后一层楼
        x = -30
        while x < w + 30:
            bw = rng.randint(int(w * 0.05), int(w * 0.10))
            bh = rng.randint(int(layer_h * 0.25), int(layer_h * 0.52))
            y = base - bh
            pygame.draw.rect(mid, (18, 22, 44, 255), (x, y, bw, bh))
            pygame.draw.line(mid, (58, 40, 82, 255), (x + 5, y), (x + bw - 5, y), 2)
            x += bw + rng.randint(8, 26)
        # 前一层楼 + 霓虹
        x = -20
        sign_colors = (S.CYAN, S.MAGENTA, S.ORANGE)
        while x < w + 20:
            bw = rng.randint(int(w * 0.06), int(w * 0.13))
            bh = rng.randint(int(layer_h * 0.22), int(layer_h * 0.46))
            y = base - bh
            pygame.draw.rect(mid, (11, 16, 33, 255), (x, y, bw, bh))
            pygame.draw.line(mid, (40, 38, 62), (x, y), (x + bw, y), 2)
            for wx in range(x + 8, x + bw - 6, 15):
                for wy in range(y + 12, base - 10, 20):
                    if rng.random() < 0.22:
                        col = rng.choice(((30, 90, 100), (100, 40, 80), (110, 80, 40)))
                        pygame.draw.rect(mid, (*col, 255), (wx, wy, 5, 7))
            if rng.random() < 0.65:
                sy = y + rng.randint(10, max(12, bh // 3))
                sw = rng.randint(14, min(40, bw - 10))
                col = rng.choice(sign_colors)
                glow = pygame.Surface((sw + 20, 24), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*col, 28), (0, 0, sw + 20, 24), border_radius=4)
                pygame.draw.rect(glow, (*col, 210), (10, 8, sw, 6), border_radius=2)
                mid.blit(glow, (x + 4, sy))
            if rng.random() < 0.35:
                ax = x + rng.randint(4, max(5, bw - 6))
                pygame.draw.line(mid, (60, 60, 80), (ax, y), (ax, y - rng.randint(12, 34)), 2)
            x += bw + rng.randint(6, 24)
        # 管线与栏杆
        for y in (base - 18, base - 10):
            pygame.draw.line(mid, (30, 32, 54), (0, y), (w, y), 3)
        for i in range(0, w, 46):
            pygame.draw.line(mid, (30, 32, 54), (i, base - 18), (i, base - 10), 2)
        # 边缘青色光
        pygame.draw.line(mid, (40, 120, 126), (0, base - 3), (w, base - 3), 2)
        return mid, pygame.transform.flip(mid, True, False)

    def _build_ground(self, rel_path):
        img = self.assets.background(rel_path, key=True)
        gh = self.height - self.ground_y
        if img is not None:
            ground = self._scale_to_h(img, gh)
            return ground, pygame.transform.flip(ground, True, False)
        tile_w = 640
        gh = self.height - self.ground_y
        g = pygame.Surface((tile_w, gh), pygame.SRCALPHA)
        g.fill((15, 22, 36))
        pygame.draw.rect(g, (24, 34, 52), (0, 10, tile_w, gh - 10))
        pygame.draw.line(g, S.CYAN, (0, 3), (tile_w, 3), 3)
        pygame.draw.line(g, (30, 90, 100), (0, 7), (tile_w, 7), 1)
        for i in range(0, tile_w, 80):
            pygame.draw.rect(g, (19, 28, 44), (i + 4, 14, 72, gh - 24), border_radius=3)
            pygame.draw.line(g, (34, 48, 70), (i + 4, 14), (i + 76, 14), 1)
            pygame.draw.circle(g, (52, 70, 92), (i + 14, 24), 2)
            pygame.draw.circle(g, (52, 70, 92), (i + 66, 24), 2)
        for i in range(0, tile_w, 160):
            pygame.draw.rect(g, (34, 28, 20), (i + 30, gh - 26, 90, 8))
            for k in range(0, 90, 16):
                pygame.draw.line(g, (90, 68, 30), (i + 30 + k, gh - 26), (i + 38 + k, gh - 18), 4)
        pygame.draw.line(g, (45, 40, 56), (0, gh - 4), (tile_w, gh - 4), 3)
        return g, pygame.transform.flip(g, True, False)

    def _build_vignette(self):
        v = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        band = 90
        for i in range(band):
            a = int(80 * (1 - i / band) ** 2)
            pygame.draw.line(v, (0, 0, 0, a), (0, i), (self.width, i))
            pygame.draw.line(v, (0, 0, 0, a), (0, self.height - 1 - i), (self.width, self.height - 1 - i))
        for i in range(70):
            a = int(55 * (1 - i / 70) ** 2)
            pygame.draw.line(v, (0, 0, 0, a), (i, 0), (i, self.height))
            pygame.draw.line(v, (0, 0, 0, a), (self.width - 1 - i, 0), (self.width - 1 - i, self.height))
        for y in range(0, self.height, 3):
            pygame.draw.line(v, (0, 0, 0, 8), (0, y), (self.width, y))
        self.vignette = v

    @staticmethod
    def _scale_to_h(img, target_h):
        scale = target_h / img.get_height()
        return pygame.transform.smoothscale(img, (max(1, int(img.get_width() * scale)), target_h))

    @staticmethod
    def _cover(img, w, h):
        scale = max(w / img.get_width(), h / img.get_height())
        scaled = pygame.transform.smoothscale(img, (int(img.get_width() * scale) + 1, int(img.get_height() * scale) + 1))
        rect = pygame.Rect((scaled.get_width() - w) // 2, (scaled.get_height() - h) // 2, w, h)
        return scaled.subsurface(rect).copy()

    # ---------- 更新/绘制 ----------
    def update(self, dt):
        self.sky_off += 6 * dt
        self.mid_off += 26 * dt
        self.ground_off += 118 * dt
        for drop in self.rain:
            drop["y"] += drop["speed"] * dt
            drop["x"] -= drop["speed"] * 0.16 * dt
            if drop["y"] > self.height:
                drop["y"] = -20
                drop["x"] = random.uniform(0, self.width + 200)
        for e in self.embers:
            e["y"] -= e["vy"] * dt
            e["x"] += math.sin(e["phase"] + e["y"] * 0.01) * 8 * dt
            if e["y"] < 40:
                e["y"] = self.ground_y
                e["x"] = random.uniform(0, self.width)

    def _tiled(self, screen, layer, flip, offset, y):
        w = layer.get_width()
        period = w * 2
        x = (offset % period) - period
        while x < self.width:
            screen.blit(layer, (int(x), int(y)))
            screen.blit(flip, (int(x + w), int(y)))
            x += period

    def draw_back(self, screen):
        screen.blit(self.sky, (0, 0))
        self._tiled(screen, self.mid, self.mid_flip, self.mid_off, self.ground_y - self.mid.get_height())
        for e in self.embers:
            c = e["color"]
            pygame.draw.circle(screen, (c[0] // 2, c[1] // 2, c[2] // 2),
                               (int(e["x"]), int(e["y"])), e["r"] + 2)
            pygame.draw.circle(screen, c, (int(e["x"]), int(e["y"])), e["r"])
        for drop in self.rain:
            color = (70, 110, 150)
            pygame.draw.line(screen, color, (int(drop["x"]), int(drop["y"])),
                             (int(drop["x"] - drop["len"] * 0.25), int(drop["y"] + drop["len"])), 1)

    def draw_ground(self, screen):
        self._tiled(screen, self.ground, self.ground_flip, self.ground_off, self.ground_y)
        pygame.draw.line(screen, S.CYAN, (0, self.ground_y + 2), (self.width, self.ground_y + 2), 2)
        pygame.draw.line(screen, (25, 90, 96), (0, self.ground_y + 8), (self.width, self.ground_y + 8), 1)

    def draw_vignette(self, screen):
        screen.blit(self.vignette, (0, 0))