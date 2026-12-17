# -*- coding: utf-8 -*-
"""启动加载画面：外置背景 / 旋转光环 / 徽记，缺失时使用程序化兜底画面。"""
import math
import time
from pathlib import Path

import numpy as np
import pygame

from . import settings as S
from .asset_bank import AssetBank

LOADING_DIR = S.ASSETS_DIR / "loading"


class LoadingScreen:
    def __init__(self, screen, loading_dir=None):
        self.screen = screen
        self.width, self.height = screen.get_size()
        self.dir = Path(loading_dir) if loading_dir else LOADING_DIR
        self.fonts = AssetBank()
        self.bg = self._load_bg()
        self.rings = self._load_rings()
        self.logo = self._load_logo()
        self.scanlines = self._make_scanlines()
        self.overlay = self._make_overlay()
        self.frame_index = 0

    # ---------- 资源 ----------
    @staticmethod
    def _cover(image, width, height):
        iw, ih = image.get_size()
        scale = max(width / max(1, iw), height / max(1, ih))
        size = (max(1, int(iw * scale + 0.5)), max(1, int(ih * scale + 0.5)))
        scaled = pygame.transform.smoothscale(image, size)
        rect = scaled.get_rect(center=(width // 2, height // 2))
        return scaled.subsurface(rect).copy()

    def _load_bg(self):
        path = self.dir / "loading_bg.png"
        if path.exists():
            try:
                return self._cover(pygame.image.load(str(path)).convert(), self.width, self.height)
            except pygame.error:
                pass
        surf = pygame.Surface((self.width, self.height)).convert()
        top, bottom = (10, 14, 40), (55, 14, 66)
        for y in range(self.height):
            k = y / max(1, self.height - 1)
            surf.fill((int(top[0] + (bottom[0] - top[0]) * k),
                       int(top[1] + (bottom[1] - top[1]) * k),
                       int(top[2] + (bottom[2] - top[2]) * k)), (0, y, self.width, 1))
        rng = np.random.default_rng(2026)
        for _ in range(90):
            x, y = int(rng.integers(0, self.width)), int(rng.integers(0, self.height))
            pygame.draw.circle(surf, (60, 180, 220), (x, y), 1)
        return surf

    def _load_rings(self):
        path = self.dir / "loading_ring_sheet.png"
        frames = []
        if path.exists():
            try:
                sheet = pygame.image.load(str(path)).convert()
                fw = sheet.get_width() // 8
                fh = sheet.get_height()
                for i in range(8):
                    frame = pygame.Surface((fw, fh), pygame.SRCALPHA)
                    frame.blit(sheet, (0, 0), (i * fw, 0, fw, fh))
                    rgb = pygame.surfarray.pixels3d(frame).astype(np.int32)
                    dist = np.sqrt(((rgb - np.array((255, 0, 255), dtype=np.int32)) ** 2).sum(axis=2))
                    alpha = pygame.surfarray.pixels_alpha(frame)
                    alpha[:, :] = np.clip((dist - 32) / 56 * 255, 0, 255).astype(np.uint8)
                    del rgb, alpha
                    frames.append(frame)
            except (pygame.error, ValueError):
                frames = []
        if frames:
            return frames
        for i in range(8):
            frame = pygame.Surface((128, 128), pygame.SRCALPHA)
            base = i * math.tau / 8
            for j, (rad, color) in enumerate(((52, (60, 240, 255)), (44, (255, 60, 190)))):
                rect = pygame.Rect(64 - rad, 64 - rad, rad * 2, rad * 2)
                pygame.draw.arc(frame, color, rect, base + j * 0.7, base + j * 0.7 + 2.1, 3)
            pygame.draw.circle(frame, (255, 255, 255), (64, 64), 4)
            frames.append(frame)
        return frames

    def _load_logo(self):
        path = self.dir / "logo_mark.png"
        if path.exists():
            try:
                logo = pygame.image.load(str(path)).convert_alpha()
                w, h = logo.get_size()
                yy, xx = np.ogrid[:h, :w]
                radius = np.sqrt((xx - w / 2) ** 2 + (yy - h / 2) ** 2)
                fade = np.clip((w * 0.49 - radius) / (w * 0.075), 0.0, 1.0)
                alpha = pygame.surfarray.pixels_alpha(logo)
                alpha[:, :] = np.minimum(alpha, (fade.T * 255).astype(np.uint8))
                del alpha
                return logo
            except pygame.error:
                pass
        logo = pygame.Surface((256, 256), pygame.SRCALPHA)
        pygame.draw.circle(logo, (10, 20, 50, 230), (128, 128), 118)
        pygame.draw.circle(logo, (60, 240, 255, 255), (128, 128), 118, 2)
        pygame.draw.polygon(logo, (60, 240, 255), [(128, 42), (196, 132), (128, 206), (60, 132)], 3)
        pygame.draw.circle(logo, (255, 62, 157), (128, 128), 16, 2)
        return logo

    def _make_scanlines(self):
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        for y in range(0, self.height, 4):
            pygame.draw.line(surf, (0, 0, 0, 34), (0, y), (self.width, y))
        return surf

    def _make_overlay(self):
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        left = int(self.width * 0.66)
        for x in range(left):
            k = 1.0 - x / max(1, left)
            pygame.draw.line(surf, (3, 6, 16, int(110 + 90 * k)), (x, 0), (x, self.height))
        return surf

    # ---------- 绘制 ----------
    def _text(self, size, bold=False):
        return self.fonts.font(size, bold)

    def draw(self, progress=0.0, status="正在加载资源", t=None):
        t = time.perf_counter() if t is None else t
        w, h = self.width, self.height
        self.screen.blit(self.bg, (0, 0))
        self.screen.blit(self.overlay, (0, 0))
        self.screen.blit(self.scanlines, (0, 0))

        cx = int(w * 0.27)
        ring_size = int(min(w * 0.34, h * 0.50))
        ring = self.rings[int(t * 14) % len(self.rings)]
        ring = pygame.transform.smoothscale(ring, (ring_size, ring_size))
        bob = math.sin(t * 1.8) * 4
        ring_rect = ring.get_rect(center=(cx, int(h * 0.34 + bob)))
        self.screen.blit(ring, ring_rect)

        logo_size = int(ring_size * 0.62)
        logo = pygame.transform.smoothscale(self.logo, (logo_size, logo_size))
        self.screen.blit(logo, logo.get_rect(center=(cx, int(h * 0.34 + bob))))

        title = self._text(int(h * 0.064), True).render("光流特工", True, (238, 252, 255))
        self.screen.blit(title, title.get_rect(center=(cx, int(h * 0.605))))
        sub = self._text(int(h * 0.022), True).render("N E O N   B R E A K O U T", True, (80, 230, 255))
        self.screen.blit(sub, sub.get_rect(center=(cx, int(h * 0.665))))

        tag = self._text(int(h * 0.016)).render("FLOW AGENT // SYSTEM BOOT", True, (255, 62, 157))
        self.screen.blit(tag, (int(w * 0.045), int(h * 0.055)))
        code = self._text(int(h * 0.014)).render("CV PIPELINE · MOTION ANALYSIS · LOCAL BUILD 2026",
                                                 True, (120, 150, 180))
        self.screen.blit(code, (int(w * 0.045), int(h * 0.082)))

        bar_w = int(min(w * 0.40, 520))
        bar_h = max(5, int(h * 0.009))
        bx, by = cx - bar_w // 2, int(h * 0.755)
        frame = pygame.Surface((bar_w + 4, bar_h + 4), pygame.SRCALPHA)
        pygame.draw.rect(frame, (50, 80, 110, 180), frame.get_rect(), 1, border_radius=3)
        self.screen.blit(frame, (bx - 2, by - 2))
        pygame.draw.rect(self.screen, (18, 30, 48), (bx, by, bar_w, bar_h))
        fill = int(bar_w * max(0.0, min(1.0, progress)))
        if fill > 0:
            for x in range(fill):
                k = x / max(1, bar_w)
                color = (int(70 + 160 * k), int(235 - 80 * k), int(255 - 40 * k))
                pygame.draw.line(self.screen, color, (bx + x, by), (bx + x, by + bar_h - 1))
            glow = pygame.Surface((fill, bar_h + 8), pygame.SRCALPHA)
            glow.fill((70, 220, 255, 28))
            self.screen.blit(glow, (bx, by - 4))

        status_font = self._text(int(h * 0.020))
        msg = status_font.render(status, True, (205, 230, 245))
        self.screen.blit(msg, msg.get_rect(midleft=(bx, int(h * 0.715))))
        pct = status_font.render(f"{int(progress * 100):02d}%", True, (255, 255, 255))
        self.screen.blit(pct, pct.get_rect(midright=(bx + bar_w, int(h * 0.715))))

        tip = self._text(int(h * 0.015)).render(
            "首次启动会初始化视觉链路与音频，请稍候 · 按任意键跳过", True, (110, 145, 170))
        self.screen.blit(tip, tip.get_rect(center=(cx, int(h * 0.845))))

        for i in range(3):
            a = (t * 2.2 + i * 0.6) % 1.0
            alpha = int(220 * (1.0 - a))
            pygame.draw.circle(self.screen, (60, 240, 255), (int(w * 0.94), int(h * (0.90 + 0.015 * i))),
                               max(1, int(3 * (1 - a))))
            if alpha <= 0:
                break

    def draw_initial(self, status="正在加载美术与音频资源"):
        self.draw(0.02, status)

    def run(self, duration=1.15, start=0.60):
        """播放收尾动画；返回 False 表示用户在加载时关闭了窗口。"""
        clock = pygame.time.Clock()
        t0 = time.perf_counter()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return False
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    return True
            elapsed = time.perf_counter() - t0
            k = min(1.0, elapsed / max(1e-3, duration))
            eased = 1 - (1 - k) ** 3
            progress = start + (1.0 - start) * eased
            if progress < 0.78:
                status = "正在接入视觉链路 / LINKING VISION PIPELINE"
            elif progress < 0.93:
                status = "正在编译霓虹特效 / BUILDING NEON FX"
            else:
                status = "准备就绪 / READY"
            self.draw(progress, status, elapsed)
            pygame.display.flip()
            if k >= 1.0:
                return True
            clock.tick(60)
