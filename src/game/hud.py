# -*- coding: utf-8 -*-
"""HUD、标题页、暂停/结算页与视觉调试面板。"""
import math

import pygame

from . import placeholder_art as ph
from . import settings as S


class HUD:
    def __init__(self, assets, width, height):
        self.assets = assets
        self.width = width
        self.height = height
        self.s = height / 720.0
        self.panels = {}
        self.heart = assets.single("ui/heart.png", int(30 * self.s), ph.heart_icon)
        self.portrait = assets.single("ui/portrait.png", int(74 * self.s), ph.portrait)
        self._title_gradient = self._make_gradient()
        self._text_cache = {}
        self._hint_bar = pygame.Surface((self.width, max(int(32 * self.s), 24)), pygame.SRCALPHA)
        self._hint_bar.fill((3, 7, 14, 175))

    # ---------- 基础绘制 ----------
    def _font(self, size, bold=False):
        return self.assets.font(max(10, int(size * self.s)), bold)

    def _text_image(self, txt, size, color, bold=False, alpha=255):
        key = (txt, int(size * self.s), bool(bold), tuple(color), int(alpha))
        img = self._text_cache.get(key)
        if img is None:
            img = self._font(size, bold).render(txt, True, color)
            if alpha < 255:
                img = img.copy()
                img.set_alpha(alpha)
            if len(self._text_cache) > 900:
                self._text_cache.clear()
            self._text_cache[key] = img
        return img

    def text(self, screen, txt, size, color, pos, anchor="topleft", bold=False,
             shadow=True, alpha=255, glow=0):
        txt = str(txt)
        img = self._text_image(txt, size, color, bold, alpha)
        rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
        if glow:
            gsurf = self._text_image(txt, size, color, bold, glow)
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
                screen.blit(gsurf, rect.move(dx, dy))
        if shadow:
            sh = self._text_image(txt, size, S.DARK, bold, 210 if alpha > 210 else alpha)
            screen.blit(sh, rect.move(int(2 * self.s) + 1, int(2 * self.s) + 1))
        screen.blit(img, rect)
        return rect

    def _panel_surface(self, w, h):
        key = (int(w), int(h))
        if key in self.panels:
            return self.panels[key]
        surf = pygame.Surface((int(w), int(h)), pygame.SRCALPHA)
        pygame.draw.rect(surf, (7, 13, 23, 212), surf.get_rect(), border_radius=10)
        pygame.draw.rect(surf, (*S.CYAN_DIM, 120), surf.get_rect(), 1, border_radius=10)
        pygame.draw.line(surf, S.CYAN, (12, 0), (int(w * 0.34), 0), 2)
        pygame.draw.line(surf, S.MAGENTA, (int(w * 0.66), int(h) - 1), (int(w) - 12, int(h) - 1), 2)
        self.panels[key] = surf
        return surf

    def panel(self, screen, x, y, w, h):
        screen.blit(self._panel_surface(w, h), (int(x), int(y)))

    def _make_gradient(self):
        w, h = int(self.width * 0.62), self.height
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for x in range(w):
            a = int(225 * (1 - x / max(1, w)) ** 1.4)
            pygame.draw.line(surf, (4, 7, 13, a), (x, 0), (x, h))
        return surf

    def key_chip(self, screen, key, x, y, color=S.CYAN):
        img = self._text_image(key, 14, color, True, 255)
        w, h = img.get_width() + int(18 * self.s), int(28 * self.s)
        rect = pygame.Rect(int(x), int(y), w, h)
        pygame.draw.rect(screen, (10, 20, 30), rect, border_radius=5)
        pygame.draw.rect(screen, (*color, 180), rect, 1, border_radius=5)
        screen.blit(img, img.get_rect(center=rect.center))
        return w + int(9 * self.s)

    def bar(self, screen, x, y, w, h, value, color=S.CYAN, bg=(30, 42, 56)):
        value = max(0.0, min(1.0, value))
        pygame.draw.rect(screen, bg, (int(x), int(y), int(w), int(h)), border_radius=max(1, h // 2))
        if value > 0:
            pygame.draw.rect(screen, color, (int(x), int(y), int(w * value), int(h)),
                             border_radius=max(1, h // 2))

    def status_dot(self, screen, x, y, color, r=4):
        pygame.draw.circle(screen, color, (int(x), int(y)), int(r + 2))
        pygame.draw.circle(screen, (*color, 255), (int(x), int(y)), int(r))

    # ---------- 主入口 ----------
    def draw(self, screen, game):
        if game.state in ("title", "help"):
            self.draw_title(screen, game)
            if game.state == "help":
                self.draw_help(screen, game)
            elif game.show_cv_debug:
                self._draw_debug(screen, game)
            return
        self._draw_play(screen, game)
        if game.state == "paused":
            self._draw_pause(screen, game)
        elif game.state == "gameover":
            self._draw_end(screen, game, victory=False)
        elif game.state == "victory":
            self._draw_end(screen, game, victory=True)

    # ---------- 游戏中 HUD ----------
    def _draw_play(self, screen, game):
        s = self.s
        top = int(14 * s)
        self._draw_player_panel(screen, game, game.players[0], int(22 * s), top)
        if game.coop and len(game.players) > 1:
            self._draw_player_panel(screen, game, game.players[1], int(22 * s), top + int(142 * s))

        # 右上：分数
        score = f"{game.score:07d}"
        self.text(screen, "SCORE", 13, S.GREY, (self.width - int(24 * s), int(18 * s)), anchor="topright")
        self.text(screen, score, 30, S.WHITE, (self.width - int(24 * s), int(36 * s)),
                  anchor="topright", bold=True, glow=30)
        fps_col = S.GREEN if game.fps >= 55 else (S.ORANGE if game.fps >= 40 else S.RED)
        self.text(screen, f"{game.fps:4.1f} FPS", 12, fps_col,
                  (self.width - int(24 * s), int(74 * s)), anchor="topright")
        self.text(screen, f"x{game.combo} COMBO", 12, S.ORANGE if game.combo > 1 else S.GREY,
                  (self.width - int(24 * s), int(90 * s)), anchor="topright")
        mode_tag = "CO-OP" if game.coop else "SOLO"
        diff_tag = game.difficulty_spec["tag"]
        diff_col = S.RED if diff_tag == "HARD" else (S.GREEN if diff_tag == "EASY" else S.GREY)
        tag_x, tag_y = self._mode_tag_anchor()
        self.text(screen, f"{mode_tag} · {diff_tag}", 11, diff_col,
                  (tag_x, tag_y), anchor="topright", bold=True)

        # 顶部中央：波次
        wave_text = getattr(game, "wave_label", "WAVE 01 / 05")
        name = getattr(game, "wave_name", "")
        wpanel_w = int(330 * s)
        self.panel(screen, self.width / 2 - wpanel_w / 2, int(16 * s), wpanel_w, int(54 * s))
        self.text(screen, wave_text, 16, S.CYAN, (self.width / 2, int(25 * s)), anchor="midtop", bold=True)
        self.text(screen, name, 12, S.GREY, (self.width / 2, int(47 * s)), anchor="midtop")

        # BOSS 血条
        boss = next((e for e in game.enemies if getattr(e, "kind", "") == "boss" and e.alive), None)
        if boss is not None and boss.state != "enter":
            bw = int(min(640, self.width * 0.5) * 1.0)
            bx, by = self.width / 2 - bw / 2, int(82 * s)
            self.text(screen, f"BOSS // {getattr(boss, 'display_name', '铁幕')}",
                      13, S.MAGENTA, (bx, by - int(18 * s)), bold=True)
            self.bar(screen, bx, by, bw, int(10 * s), boss.hp / boss.max_hp, S.MAGENTA, (42, 20, 34))
            self.text(screen, f"{max(0, boss.hp)} / {boss.max_hp}", 11, S.WHITE,
                      (bx + bw, by - int(18 * s)), anchor="topright")

        # 视觉面板：BOSS 战用紧凑预览；传送门开启时隐藏，避免挡住光门与 NEXT STAGE。
        portal_open = bool(getattr(game, "portal", None)) and game.state == "playing"
        if not game.show_cv_debug and not portal_open:
            if game.vision.enabled or game.vision_state.status in ("NO CAM", "ERROR"):
                self._draw_vision_panel(screen, game, compact=boss is not None)
            else:
                self._draw_vision_off_badge(screen, game)

        # 底部按键提示
        if game.coop:
            hints = ("P1  A/D 前后移动  SPACE 跳跃  J 射击  K/L/I 技能      "
                     "P2  ←/→ 前后移动  ↑ 跳跃  1 射击  2/3/4 技能      V 摄像头  P 暂停")
        else:
            hints = ("A/D 前后移动   A/D+SPACE 前/后跳   J 射击   K 冲刺   L 脉冲   I 护盾   "
                     "V 摄像头   TAB 调试   P 暂停")
        screen.blit(self._hint_bar, (0, self.height - self._hint_bar.get_height()))
        self.text(screen, hints, 11, S.WHITE, (self.width / 2, self.height - int(18 * s)),
                  anchor="midbottom", alpha=225)

        if game.tutorial_timer > 0:
            alpha = 235 if game.tutorial_timer > 1.0 else int(235 * game.tutorial_timer)
            tip = "按住 A/D（P2：←/→）再按跳跃 = 前跳 / 后跳，用横向位移躲子弹"
            f = self.assets.font(12, True)
            tw, th = f.size(tip)
            px = int(self.width / 2 - tw / 2 - 14 * s)
            py = int(self.height - 40 * s - th - 7 * s)
            bg = pygame.Surface((int(tw + 28 * s), int(th + 14 * s)), pygame.SRCALPHA)
            pygame.draw.rect(bg, (6, 10, 20, 205), bg.get_rect(), border_radius=6)
            pygame.draw.rect(bg, (*S.CYAN, 90), bg.get_rect(), 1, border_radius=6)
            screen.blit(bg, (px, py))
            self.text(screen, tip, 12, S.CYAN, (self.width / 2, self.height - int(40 * s)),
                      anchor="midbottom", bold=True, alpha=alpha, glow=45)

        # 横幅
        self._draw_banner(screen, game)
        if game.show_cv_debug:
            self._draw_debug(screen, game)

    def _draw_player_panel(self, screen, game, p, x, y):
        s = self.s
        w, h = int(332 * s), int(134 * s)
        self.panel(screen, x, y, w, h)
        accent = p.color
        pygame.draw.rect(screen, (*accent, 80 if p.alive else 30), (x, y, w, h), 1, border_radius=10)
        pygame.draw.line(screen, accent, (x + 10, y), (x + int(74 * s), y), 2)

        img = getattr(p, "portrait_img", None)
        if img is None:
            img = self.portrait
        if img is not None:
            size = int(74 * s)
            if img.get_size() != (size, size):
                img = pygame.transform.smoothscale(img, (size, size))
            pr = img.get_rect(center=(int(x + 42 * s), int(y + 42 * s)))
            screen.blit(img, pr)
            pygame.draw.rect(screen, (*accent, 160), pr.inflate(int(8 * s), int(8 * s)), 1, border_radius=6)

        tag = "P2" if p.index == 2 else "P1"
        self.text(screen, p.name, 13, accent, (x + int(82 * s), y + int(8 * s)), bold=True)
        self.text(screen, p.callsign, 11, S.WHITE if p.alive else S.RED,
                  (x + int(82 * s), y + int(25 * s)))
        if game.coop:
            self.text(screen, tag, 10, accent, (x + w - int(12 * s), y + int(9 * s)),
                      anchor="topright", bold=True)
        if not p.alive:
            self.text(screen, "DOWN", 10, S.RED, (x + w - int(12 * s), y + int(25 * s)),
                      anchor="topright", bold=True)

        hx, hy = x + int(84 * s), y + int(40 * s)
        gap = int(26 * s)
        for i in range(p.max_hp):
            if i < p.hp:
                if self.heart:
                    screen.blit(self.heart, (hx + i * gap, hy))
                else:
                    pygame.draw.circle(screen, accent, (hx + i * gap + int(12 * s), hy + int(13 * s)), 8)
            else:
                pygame.draw.circle(screen, (40, 58, 70), (hx + i * gap + int(12 * s), hy + int(13 * s)),
                                   int(9 * s), 1)

        ex, ey, ew = x + int(84 * s), y + int(86 * s), w - int(102 * s)
        bw = int((ew - 12 * s) / 2)
        self.text(screen, "NEON", 8, S.GREY, (ex, ey - int(11 * s)))
        self.text(screen, f"{p.energy:3.0f}", 9, accent,
                  (ex + bw - int(4 * s), ey - int(11 * s)), anchor="topright", bold=True)
        self.bar(screen, ex, ey, bw, int(5 * s), p.energy / S.ENERGY_MAX, accent, (30, 42, 52))
        ax = ex + bw + int(12 * s)
        ammo_col = S.RED if p.ammo <= 20 else (S.ORANGE if p.ammo <= 60 else S.WHITE)
        self.text(screen, "AMMO", 8, S.GREY, (ax, ey - int(11 * s)))
        self.text(screen, f"{p.ammo:3d}", 9, ammo_col,
                  (ax + bw, ey - int(11 * s)), anchor="topright", bold=True)
        self.bar(screen, ax, ey, bw, int(5 * s), p.ammo / S.PLAYER_MAX_AMMO,
                 ammo_col, (30, 42, 52))

        sy = y + int(98 * s)
        chip_w = int((w - 24 * s - 10 * s) / 3)
        gap_x = int(5 * s)
        self._draw_skill_chip(screen, x + int(12 * s), sy, chip_w, int(27 * s),
                              "K" if p.index == 1 else "2", "冲刺", S.DASH_COST, p.dash_cd,
                              p.energy, accent)
        self._draw_skill_chip(screen, x + int(12 * s) + chip_w + gap_x, sy, chip_w, int(27 * s),
                              "L" if p.index == 1 else "3", "脉冲", S.NOVA_COST, p.nova_cd,
                              p.energy, accent)
        shield_cd = p.shield_timer if p.shield_timer > 0 else p.shield_cd
        self._draw_skill_chip(screen, x + int(12 * s) + 2 * (chip_w + gap_x), sy, chip_w, int(27 * s),
                              "I" if p.index == 1 else "4", "护盾", S.SHIELD_COST, shield_cd,
                              p.energy, accent, active=p.shield_timer > 0)

    def _draw_skill_chip(self, screen, x, y, w, h, key, label, cost, cd, energy, color, active=False):
        s = self.s
        ready = cd <= 0 and energy >= cost
        border = color if ready or active else ((160, 70, 80) if energy < cost else (54, 68, 82))
        pygame.draw.rect(screen, (10, 18, 28), (x, y, w, h), border_radius=4)
        pygame.draw.rect(screen, border, (x, y, w, h), 1, border_radius=4)
        txt_col = color if ready or active else S.GREY
        self.text(screen, key, 9, txt_col, (x + int(5 * s), y + int(5 * s)), bold=True, shadow=False)
        self.text(screen, label, 10, S.WHITE if ready or active else S.GREY,
                  (x + int(17 * s), y + int(4 * s)), shadow=False)
        if active:
            status, scol = "ON", color
        elif cd > 0:
            status, scol = f"{cd:.1f}", S.GREY
        elif energy < cost:
            status, scol = f"{int(cost)}", (230, 100, 110)
        else:
            status, scol = f"{int(cost)}", S.GREY
        self.text(screen, status, 9, scol, (x + w - int(5 * s), y + int(6 * s)),
                  anchor="topright", shadow=False)

    def _vision_colors(self, state):
        if state.status == "TRACKING":
            return S.GREEN
        if state.status == "CALIBRATING":
            return S.ORANGE
        if state.status in ("NO CAM", "ERROR"):
            return S.RED
        return S.GREY

    def _draw_vision_preview(self, screen, game, state, px, py, pw, phh, col):
        preview = game.preview_surface
        if preview:
            screen.blit(pygame.transform.smoothscale(preview, (int(pw), int(phh))), (int(px), int(py)))
        else:
            pygame.draw.rect(screen, (10, 18, 28), (px, py, pw, phh), border_radius=4)
            self.text(screen, "NO CAMERA FEED" if state.status in ("OFF", "NO CAM", "ERROR") else "STARTING...",
                      13, S.GREY, (px + pw / 2, py + phh / 2), anchor="center")
            for i in range(1, 4):
                pygame.draw.line(screen, (24, 40, 52), (px, py + phh * i / 4), (px + pw, py + phh * i / 4), 1)
            for i in range(1, 5):
                pygame.draw.line(screen, (24, 40, 52), (px + pw * i / 5, py), (px + pw * i / 5, py + phh), 1)
        pygame.draw.rect(screen, (*col, 120), (px, py, pw, phh), 1, border_radius=3)

    def _mode_tag_anchor(self):
        s = self.s
        return self.width - int(300 * s), int(106 * s)

    def _vision_panel_rect(self, compact=False):
        s = self.s
        if compact:
            w = int(190 * s)
            ph_ = int(130 * s)
            h = int(24 * s) + ph_ + int(28 * s)
        else:
            w = int(266 * s)
            ph_ = int(182 * s)
            h = int(26 * s) + ph_ + int(58 * s)
        return pygame.Rect(self.width - w - int(22 * s), int(104 * s), w, h)

    def _draw_vision_panel(self, screen, game, compact=False):
        if compact:
            self._draw_vision_compact(screen, game)
            return
        s = self.s
        state = game.vision_state
        x, y, w, h = self._vision_panel_rect()
        ph_ = h - int(26 * s) - int(58 * s)
        self.panel(screen, x, y, w, h)
        col = self._vision_colors(state)
        self.status_dot(screen, x + int(14 * s), y + int(13 * s), col, 3.5 * s)
        self.text(screen, "VISION // 手势输入", 12, S.WHITE, (x + int(25 * s), y + int(5 * s)), bold=True)
        self.text(screen, state.status, 10, col, (x + w - int(10 * s), y + int(6 * s)), anchor="topright")

        px, py = x + int(10 * s), y + int(26 * s)
        pw, phh = w - int(20 * s), ph_
        self._draw_vision_preview(screen, game, state, px, py, pw, phh, col)

        fy = py + phh + int(6 * s)
        self.text(screen, "动作能量", 10, S.GREY, (px, fy))
        self.text(screen, f"{state.energy * 100:4.1f}%", 10, S.WHITE, (px + pw, fy), anchor="topright")
        self.bar(screen, px, fy + int(14 * s), pw, int(6 * s), state.energy / 0.15,
                 S.CYAN if state.shoot else S.CYAN_DIM, (30, 42, 52))
        my = fy + int(26 * s)
        move = state.move
        for dx in (-1, 0, 1):
            center_x = px + pw * (0.32 + (dx + 1) * 0.18)
            active = (move == dx and not (dx == 0 and state.status != "TRACKING"))
            c = S.CYAN if active else (50, 66, 78)
            cy = my + int(8 * s)
            r = int(7 * s)
            if active:
                pygame.draw.circle(screen, S.CYAN_DIM, (int(center_x), cy), int(13 * s), 1)
            if dx < 0:
                pygame.draw.polygon(screen, c, [(center_x + r, cy - r),
                                                (center_x + r, cy + r),
                                                (center_x - r, cy)])
            elif dx > 0:
                pygame.draw.polygon(screen, c, [(center_x - r, cy - r),
                                                (center_x - r, cy + r),
                                                (center_x + r, cy)])
            else:
                pygame.draw.rect(screen, c, (int(center_x - r * 0.6), cy - r,
                                             int(r * 1.2), r * 2), border_radius=1)
        ready = game.camera_fire_ready(state)
        fire_col = S.ORANGE if ready else S.GREY
        self.text(screen, "AUTO" if ready else "SCAN", 10, fire_col,
                  (px + pw, my), anchor="topright", bold=ready)
        self.text(screen, f"LK {state.flow_dx:+.1f},{state.flow_dy:+.1f}  {state.points}pt  "
                          f"{state.latency_ms:.1f}ms", 9, S.GREY,
                  (px, my + int(22 * s)))

    def _draw_vision_compact(self, screen, game):
        s = self.s
        state = game.vision_state
        x, y, w, h = self._vision_panel_rect(compact=True)
        ph_ = h - int(24 * s) - int(28 * s)
        self.panel(screen, x, y, w, h)
        col = self._vision_colors(state)
        self.status_dot(screen, x + int(11 * s), y + int(11 * s), col, 3 * s)
        self.text(screen, "VISION // 手势输入", 11, S.WHITE,
                  (x + int(21 * s), y + int(4 * s)), bold=True)
        self.text(screen, state.status, 9, col,
                  (x + w - int(8 * s), y + int(5 * s)), anchor="topright")

        px, py = x + int(8 * s), y + int(24 * s)
        pw, phh = w - int(16 * s), ph_
        self._draw_vision_preview(screen, game, state, px, py, pw, phh, col)

        fy = py + phh + int(5 * s)
        self.text(screen, "动作能量", 9, S.GREY, (px, fy))
        self.text(screen, f"{state.energy * 100:4.1f}%", 9, S.WHITE,
                  (px + pw, fy), anchor="topright")
        ready = game.camera_fire_ready(state)
        fire_col = S.ORANGE if ready else S.GREY
        self.text(screen, "AUTO" if ready else "SCAN", 9, fire_col,
                  (px + pw, fy + int(11 * s)), anchor="topright", bold=ready)
        self.bar(screen, px, fy + int(11 * s), pw - int(34 * s), max(3, int(5 * s)),
                 state.energy / 0.15, S.CYAN if ready else S.CYAN_DIM, (30, 42, 52))

    def _draw_vision_off_badge(self, screen, game):
        s = self.s
        text = "VISION OFF · 按 V 开启摄像头"
        f = self._font(12)
        w = f.size(text)[0] + int(34 * s)
        x = self.width - w - int(22 * s)
        y = int(104 * s)
        self.panel(screen, x, y, w, int(34 * s))
        self.status_dot(screen, x + int(14 * s), y + int(17 * s), S.GREY, 3.5 * s)
        self.text(screen, text, 12, S.GREY, (x + int(26 * s), y + int(9 * s)))
        if game.vision_state.status in ("NO CAM", "ERROR"):
            self.text(screen, game.vision_state.message or "摄像头不可用，键盘仍可操作", 10, S.RED,
                      (x + int(12 * s), y + int(40 * s)))

    def _draw_debug(self, screen, game):
        s = self.s
        shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shade.fill((2, 5, 10, 120))
        screen.blit(shade, (0, 0))
        w, h = int(min(self.width - 80 * s, 640 * s)), int(min(self.height - 40 * s, 630 * s))
        x, y = (self.width - w) / 2, (self.height - h) / 2
        self.panel(screen, x, y, w, h)
        self.text(screen, "VISION DEBUG // 视觉调试", 18, S.CYAN, (x + 18 * s, y + 12 * s), bold=True)
        self.text(screen, "TAB 关闭 · 画面中的绿色区域=运动掩码，粉色箭头=稀疏 LK 光流", 11, S.GREY,
                  (x + 18 * s, y + 38 * s))
        state = game.vision_state
        preview = game.preview_surface
        pw = w - int(36 * s)
        phh = int(pw * 0.75)
        px, py = x + int(18 * s), y + int(62 * s)
        if preview:
            screen.blit(pygame.transform.smoothscale(preview, (int(pw), int(phh))), (int(px), int(py)))
        else:
            pygame.draw.rect(screen, (9, 16, 24), (px, py, pw, phh), border_radius=4)
            self.text(screen, "尚未开启视觉：按 V 打开摄像头；或使用 --synthetic-vision 回放测试源",
                      12, S.GREY, (px + pw / 2, py + phh / 2), anchor="center")
        pygame.draw.rect(screen, S.CYAN_DIM, (px, py, pw, phh), 1)
        ty = py + phh + int(10 * s)
        lines = [
            f"状态 {state.status}   源 {state.source}   FPS {state.fps:.1f}   处理耗时 {state.latency_ms:.2f} ms",
            f"能量 {state.energy * 100:.1f}%   质心 ({state.centroid[0]:.2f},{state.centroid[1]:.2f})   "
            f"LK dx={state.flow_dx:+.2f} dy={state.flow_dy:+.2f} pts={state.points}",
            "阈值：diff=25  min_area=900(320×240)  移动 0.40/0.60  ",
            "射击能量开/关=5.5%/2.0%  自动开火=前方有敌   跳跃质心=0.8px/帧  cooldown=0.85s",
            "KNN history=60  lr=0.025  detectShadows=False   形态学 开→闭→膨胀",
        ]
        for i, line in enumerate(lines):
            self.text(screen, line, 11, S.WHITE if i < 2 else S.GREY, (px, ty + i * int(17 * s)))

    # ---------- 横幅 ----------
    def _draw_banner(self, screen, game):
        banner = getattr(game, "banner", None)
        if not banner or banner["timer"] <= 0:
            return
        s = self.s
        timer = banner["timer"]
        total = banner["total"]
        k = min(1.0, timer / 0.35, (total - timer) / 0.35 + 0.35) if total > 0 else 1
        alpha = int(235 * max(0.0, min(1.0, k)))
        color = banner.get("color", S.CYAN)
        cy = int(self.height * 0.19)
        self.text(screen, banner["text"], 38, color, (self.width / 2, cy), anchor="center",
                  bold=True, alpha=alpha, glow=40)
        if banner.get("sub"):
            self.text(screen, banner["sub"], 16, S.WHITE, (self.width / 2, cy + int(38 * s)),
                      anchor="center", alpha=alpha)
        line_w = int(230 * s)
        pygame.draw.line(screen, color, (self.width / 2 - line_w / 2, cy + int(60 * s)),
                         (self.width / 2 - int(40 * s), cy + int(60 * s)), 2)
        pygame.draw.line(screen, color, (self.width / 2 + int(40 * s), cy + int(60 * s)),
                         (self.width / 2 + line_w / 2, cy + int(60 * s)), 2)

    # ---------- 标题页 ----------
    def draw_title(self, screen, game):
        s = self.s
        screen.blit(self._title_gradient, (0, 0))
        x = int(74 * s)
        y = int(150 * s)
        self.text(screen, "CV POWERED  //  MOTION CONTROL", 13, S.CYAN, (x + int(4 * s), y), bold=True)
        self.text(screen, "光流特工", 88, S.WHITE, (x, y + int(28 * s)), bold=True, glow=70)
        self.text(screen, "N E O N   B R E A K O U T", 21, S.CYAN, (x + int(5 * s), y + int(132 * s)),
                  bold=True)
        pygame.draw.line(screen, S.MAGENTA, (x + int(4 * s), y + int(170 * s)),
                         (x + int(330 * s), y + int(170 * s)), 2)
        pygame.draw.line(screen, S.CYAN, (x + int(4 * s), y + int(170 * s)),
                         (x + int(120 * s), y + int(170 * s)), 4)
        self.text(screen, "摄像头手势 × 本地双人 × 赛博横版射击", 22, S.WHITE,
                  (x + int(5 * s), y + int(188 * s)))
        self.text(screen, "帧差 + 背景差分 + Lucas–Kanade 光流，动作即操作。", 14, S.GREY,
                  (x + int(5 * s), y + int(222 * s)))

        menu_y = y + int(255 * s)
        menu_w, menu_h = int(600 * s), int(180 * s)
        self.panel(screen, x, menu_y, menu_w, menu_h)
        game.title_hitboxes = []
        left_rows = [
            ("1", "单人任务 · 街机", S.CYAN),
            ("2", "双人合作 · 街机", S.MAGENTA),
            ("3", "单人闯关 · 3 关", S.CYAN),
            ("4", "双人闯关 · 3 关", S.MAGENTA),
        ]
        right_rows = [
            ("D", f"难度：{game.difficulty_spec['name']}", S.ORANGE),
            ("H / F1", "操作帮助 HELP", S.GREEN),
            ("V / TAB", "摄像头 / 视觉调试",
             S.ORANGE if not game.vision.enabled else S.GREEN),
            ("ESC", "退出游戏", S.GREY),
        ]
        left_actions = ("solo_arcade", "coop_arcade", "solo_campaign", "coop_campaign")
        right_actions = ("difficulty", "help", "vision", "quit")
        mouse_pos = pygame.mouse.get_pos()
        for col, rows in enumerate((left_rows, right_rows)):
            rx = x + int((24 + col * 300) * s)
            ry = menu_y + int(16 * s)
            actions = left_actions if col == 0 else right_actions
            for idx, (key, label, color) in enumerate(rows):
                row_rect = pygame.Rect(int(rx - int(8 * s)), int(ry - int(4 * s)),
                                       int(menu_w * 0.46), int(30 * s))
                game.title_hitboxes.append((row_rect, actions[idx]))
                if row_rect.collidepoint(mouse_pos):
                    hover = pygame.Surface(row_rect.size, pygame.SRCALPHA)
                    hover.fill((*color, 22))
                    pygame.draw.rect(hover, (*color, 80), hover.get_rect(), 1, border_radius=5)
                    screen.blit(hover, row_rect.topleft)
                cw = self.key_chip(screen, key, rx, ry, color)
                self.text(screen, label, 16, S.WHITE, (rx + cw + int(10 * s), ry + int(4 * s)))
                ry += int(34 * s)

        note = ("摄像头控制 1P：身体左右移动 / 起身跳跃 / 自动索敌开火（前方有敌人才消耗弹药）；键盘 A/D 同时可用"
                if game.vision.enabled else
                "A/D 前后移动并转身；按住 A/D + SPACE = 前跳 / 后跳。")
        self.text(screen, note, 13, S.CYAN if game.vision.enabled else S.GREY,
                  (x + int(5 * s), menu_y + menu_h + int(8 * s)))
        self.text(screen, "敌人可从后方 / 地下 / 空中出现；NEON：K 冲刺 · L 脉冲 · I 护盾", 12, S.MAGENTA,
                  (x + int(5 * s), menu_y + menu_h + int(27 * s)))
        self.text(screen, "街机 5 波 · 闯关 3 关（霓虹街区 → 雨夜高架 → 铁幕核心）· D 切换难度", 12, S.ORANGE,
                  (x + int(5 * s), menu_y + menu_h + int(46 * s)))
        self.text(screen, "新敌人：壁垒 / 鼹鼠 / 黄蜂 / 长针 / 执剑者 · 终局 BOSS「磁暴裁决者」", 12, S.MAGENTA,
                  (x + int(5 * s), menu_y + menu_h + int(65 * s)))
        self.text(screen, "弹药有限：J 每发消耗 1 发；击破敌人有概率掉落弹药箱。", 12, S.ORANGE,
                  (x + int(5 * s), menu_y + menu_h + int(84 * s)))

        # 右上摄像头小窗，标题页也能确认视觉是否就绪
        if game.vision.enabled or game.vision_state.status in ("NO CAM", "ERROR"):
            pw, phh = int(280 * s), int(210 * s)
            px = self.width - pw - int(40 * s)
            py = int(78 * s)
            self.panel(screen, px - 10, py - 34, pw + 20, phh + 60)
            self.status_dot(screen, px, py - 20, self._vision_colors(game.vision_state), 4 * s)
            self.text(screen, f"CAMERA // {game.vision_state.status}", 12, S.WHITE, (px + 12 * s, py - 27 * s),
                      bold=True)
            if game.preview_surface:
                screen.blit(pygame.transform.smoothscale(game.preview_surface, (pw, phh)), (px, py))
            else:
                pygame.draw.rect(screen, (8, 15, 24), (px, py, pw, phh))
                self.text(screen, "打开中..." if game.vision.enabled else game.vision_state.status,
                          14, S.GREY, (px + pw / 2, py + phh / 2), anchor="center")
            pygame.draw.rect(screen, (*self._vision_colors(game.vision_state), 170),
                             (px, py, pw, phh), 1)
        else:
            self.text(screen, "VISION OFF", 12, S.GREY, (self.width - int(40 * s), int(44 * s)),
                      anchor="topright", bold=True)

        if game.audio.muted:
            audio = "BGM MUTED · M 恢复"
            audio_color = S.RED
        else:
            audio = f"BGM {int(round(game.audio.music_volume * 100))}% · M 静音"
            audio_color = S.GREY
        self.text(screen, f"计算机视觉 · 期末大作业   |   {self.width}×{self.height} · 60 FPS   |   "
                          f"{audio} · +/- 音量 · F11 全屏",
                  12, audio_color, (int(30 * s), self.height - int(24 * s)), anchor="bottomleft")
        if game.high_score:
            self.text(screen, f"BEST RECORD {game.high_score:07d}", 12, S.ORANGE,
                      (self.width / 2, self.height - int(24 * s)), anchor="midbottom", bold=True)
        self.text(screen, S.VERSION, 11, S.GREY, (self.width - int(24 * s), self.height - int(24 * s)),
                  anchor="bottomright")

    # ---------- 操作帮助 ----------
    def draw_help(self, screen, game):
        s = self.s
        shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shade.fill((2, 5, 10, 226))
        screen.blit(shade, (0, 0))

        w = min(int(1120 * s), self.width - int(32 * s))
        h = min(int(620 * s), self.height - int(28 * s))
        x, y = (self.width - w) // 2, (self.height - h) // 2
        self.panel(screen, x, y, w, h)
        self.text(screen, "OPERATION MANUAL", 11, S.CYAN,
                  (x + int(32 * s), y + int(18 * s)), bold=True)
        self.text(screen, "操作帮助", 34, S.WHITE, (x + int(32 * s), y + int(34 * s)),
                  bold=True, glow=40)
        self.text(screen, "单人 / 双人操作一览 · D 切换难度 · 键盘与摄像头可以同时使用", 13, S.GREY,
                  (x + int(32 * s), y + int(76 * s)))

        left_x = x + int(34 * s)
        right_x = x + int(w * 0.52)
        top = y + int(112 * s)
        self.text(screen, "单人模式  SOLO", 18, S.CYAN, (left_x, top), bold=True)
        pygame.draw.line(screen, S.CYAN_DIM, (left_x, top + int(27 * s)),
                         (left_x + int(w * 0.39), top + int(27 * s)), 1)
        solo = [
            ("A / D", "左右移动，角色自动转身"),
            ("SPACE / W", "原地跳跃"),
            ("A / D + SPACE", "前跳 / 后跳，用来躲子弹"),
            ("J", "射击 · 每发消耗 1 弹药，自动瞄准"),
            ("K / L / I", "冲刺 / 脉冲新星 / 护盾"),
            ("V / TAB", "摄像头开关 / 视觉调试"),
            ("P / R", "暂停 / 重新开始"),
            ("M / + -", "静音 / BGM 音量 · F11 全屏"),
        ]
        ry = top + int(38 * s)
        for key, desc in solo:
            self.text(screen, key, 13, S.CYAN, (left_x, ry), bold=True)
            self.text(screen, desc, 12, S.WHITE, (left_x + int(142 * s), ry + int(1 * s)))
            ry += int(29 * s)

        self.text(screen, "本地双人  CO-OP", 18, S.MAGENTA, (right_x, top), bold=True)
        pygame.draw.line(screen, (150, 45, 100), (right_x, top + int(27 * s)),
                         (right_x + int(w * 0.43), top + int(27 * s)), 1)
        p1 = [("A / D", "移动转向"), ("SPACE", "跳跃"), ("J", "射击"), ("K / L / I", "技能")]
        p2 = [("← / →", "移动转向"), ("↑", "跳跃"), ("1", "射击"), ("2 / 3 / 4", "技能")]
        self.text(screen, "P1", 14, S.CYAN, (right_x, top + int(38 * s)), bold=True)
        self.text(screen, "P2", 14, S.MAGENTA, (right_x + int(250 * s), top + int(38 * s)), bold=True)
        for i, ((k1, d1), (k2, d2)) in enumerate(zip(p1, p2)):
            yy = top + int(64 * s) + i * int(29 * s)
            self.text(screen, k1, 12, S.CYAN, (right_x, yy), bold=True)
            self.text(screen, d1, 11, S.WHITE, (right_x + int(80 * s), yy + int(1 * s)))
            self.text(screen, k2, 12, S.MAGENTA, (right_x + int(250 * s), yy), bold=True)
            self.text(screen, d2, 11, S.WHITE, (right_x + int(326 * s), yy + int(1 * s)))
        self.text(screen, "共享分数与连击；生命、NEON 各自独立；一人倒下另一人继续。", 11, S.GREY,
                  (right_x, top + int(196 * s)))

        warn_y = y + int(378 * s)
        self.text(screen, "敌人会从四个方向出现 · 先看预警再行动", 15, S.ORANGE,
                  (x + int(34 * s), warn_y), bold=True)
        warns = [
            ("前方", "右侧进入", S.CYAN),
            ("后方", "左侧红色箭头", S.RED),
            ("地下", "地面橙圈裂纹", S.ORANGE),
            ("空中", "落点光柱 / 红圈", S.MAGENTA),
        ]
        for i, (name, desc, color) in enumerate(warns):
            wx = x + int(42 * s) + i * int(w * 0.245)
            self.text(screen, name, 14, color, (wx, warn_y + int(32 * s)), bold=True)
            self.text(screen, desc, 11, S.WHITE, (wx + int(54 * s), warn_y + int(34 * s)))

        self.text(screen, "摄像头手势（1P）：身体左右移动 / 起身跳跃 / 自动索敌开火；"
                          "仅当前方有存活敌人时消耗弹药，并自动瞄准最近敌人。",
                  12, S.CYAN if game.vision.enabled else S.GREY,
                  (x + int(34 * s), warn_y + int(72 * s)))
        self.text(screen, "目标：清完当前模式；技能消耗 NEON，击破敌人和拾取补给可以回复。",
                  12, S.GREY, (x + int(34 * s), warn_y + int(94 * s)))
        self.text(screen, "弹药有限：初始 120 发，射击消耗 1 发；击破敌人有概率掉落弹药箱，耗尽后会自动空投。",
                  11, S.ORANGE, (x + int(34 * s), warn_y + int(112 * s)))
        self.text(screen, "NEON 技能", 13, S.ORANGE,
                  (x + int(34 * s), warn_y + int(136 * s)), bold=True)
        skills = [
            ("冲刺 K / 2", "10 NEON · 无敌 / 相位清弹", S.CYAN),
            ("脉冲新星 L / 3", "45 NEON · 范围伤害 + 清弹", S.MAGENTA),
            ("护盾 I / 4", "30 NEON · 2.6 秒免伤", S.GREEN),
        ]
        for i, (name, desc, color) in enumerate(skills):
            sx = x + int(34 * s) + i * int(w * 0.31)
            self.text(screen, name, 11, color, (sx, warn_y + int(158 * s)), bold=True)
            self.text(screen, desc, 10, S.WHITE,
                      (sx + int(126 * s), warn_y + int(159 * s)))
        self.text(screen, "模式：1/2 街机（5 波）· 3/4 闯关（3 关，每关 2 波）；"
                          "闯关清场后走到右侧光门并停留 0.5 秒进入下一关。",
                  12, S.ORANGE, (x + int(34 * s), warn_y + int(176 * s)))
        self.text(screen, "H / ESC / ENTER 返回标题      1 / 2 街机      3 / 4 闯关",
                  13, S.WHITE, (self.width // 2, y + h - int(24 * s)),
                  anchor="midbottom", bold=True)

    # ---------- 暂停/结算 ----------
    def _draw_pause(self, screen, game):
        s = self.s
        shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shade.fill((2, 5, 10, 165))
        screen.blit(shade, (0, 0))
        w, h = int(500 * s), int(300 * s)
        x, y = (self.width - w) / 2, (self.height - h) / 2
        self.panel(screen, x, y, w, h)
        self.text(screen, "PAUSED", 44, S.CYAN, (self.width / 2, y + 26 * s), anchor="midtop", bold=True, glow=40)
        self.text(screen, "任务暂停", 15, S.WHITE, (self.width / 2, y + 84 * s), anchor="midtop")
        lines = [
            ("P / ESC", "继续游戏"),
            ("R", "重新开始"),
            ("V", "摄像头开关"),
            ("TAB", "视觉调试"),
            ("Q", "返回标题"),
        ]
        ly = y + 120 * s
        for key, label in lines:
            cw = self.key_chip(screen, key, x + 74 * s, ly, S.CYAN)
            self.text(screen, label, 16, S.WHITE, (x + 74 * s + cw + 12 * s, ly + 3 * s))
            ly += 30 * s
        self.text(screen, "P1 技能 K / L / I      2P 技能 2 / 3 / 4", 10, S.GREY,
                  (x + 74 * s, y + 276 * s))

    def _draw_end(self, screen, game, victory):
        s = self.s
        shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shade.fill((2, 5, 10, 190))
        screen.blit(shade, (0, 0))
        w, h = int(620 * s), int(420 * s)
        x, y = (self.width - w) / 2, (self.height - h) / 2
        self.panel(screen, x, y, w, h)
        color = S.CYAN if victory else S.RED
        title = "MISSION CLEAR" if victory else "MISSION FAILED"
        if game.coop:
            sub = ("双人小队清除了霓虹城区的威胁" if victory else "两名特工均失去战斗能力")
        else:
            sub = ("霓虹城区的威胁已被清除" if victory else "特工零号失去战斗能力")
        stats = getattr(game, "stats", {})
        sub = f"{sub} · 难度 {stats.get('difficulty', game.difficulty_name)}"
        self.text(screen, title, 42, color, (self.width / 2, y + 28 * s), anchor="midtop", bold=True, glow=50)
        self.text(screen, sub, 15, S.WHITE, (self.width / 2, y + 84 * s), anchor="midtop")
        if game.coop:
            self.text(screen, "CO-OP // 双人合作", 11, S.MAGENTA, (x + 30 * s, y + 22 * s),
                      bold=True)
        items = [
            ("最终得分", f"{stats.get('score', game.score):,}"),
            ("击破单位", str(stats.get("kills", 0))),
            ("最高连击", f"x{stats.get('max_combo', 1)}"),
            ("过关进度", (f"STAGE {stats.get('stage', 1)} / {stats.get('stage_total', 1)}"
                         if stats.get("campaign") else
                         f"WAVE {stats.get('wave', 1)} / 5")),
            ("任务用时", f"{stats.get('time', 0):.1f}s"),
            ("受伤次数", str(stats.get("damage", 0))),
        ]
        gx, gy = x + 44 * s, y + 128 * s
        for i, (label, value) in enumerate(items):
            col = i % 3
            row = i // 3
            ix = gx + col * 176 * s
            iy = gy + row * 78 * s
            self.text(screen, label, 12, S.GREY, (ix, iy))
            self.text(screen, value, 26, S.WHITE, (ix, iy + 18 * s), bold=True)
        self.text(screen, "ENTER 再战一次     R 重新开始     ESC 返回标题", 14, S.CYAN,
                  (self.width / 2, y + h - 44 * s), anchor="midtop")
        if victory:
            self.text(screen, "NEW RECORD" if stats.get("new_record") else "", 13, S.ORANGE,
                      (x + w - 30 * s, y + 22 * s), anchor="topright", bold=True)