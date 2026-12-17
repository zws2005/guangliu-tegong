# -*- coding: utf-8 -*-
"""玩家角色：移动、跳跃、射击、NEON 技能、动画状态机与受伤无敌帧。"""
import math
import random

import numpy as np
import pygame

from . import settings as S


def _approach(value, target, delta):
    if value < target:
        return min(target, value + delta)
    return max(target, value - delta)


def _shadow(screen, x, y, w, alpha=80):
    surf = pygame.Surface((w, max(6, w // 5)), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, alpha), surf.get_rect())
    screen.blit(surf, (int(x - w / 2), int(y - surf.get_height() / 2)))


def _ring(screen, x, y, w, color, alpha=110):
    surf = pygame.Surface((w, max(8, w // 4)), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (*color, alpha), surf.get_rect(), 2)
    screen.blit(surf, (int(x - w / 2), int(y - surf.get_height() / 2)))


def _angle_lerp(a, b, k):
    d = (b - a + math.pi) % math.tau - math.pi
    return a + d * k


def _make_gun(color):
    """程序化像素手枪：枪口朝右，握把位于 72×72 画布中心。"""
    surf = pygame.Surface((72, 72), pygame.SRCALPHA)
    dark = (14, 20, 32)
    body = (38, 50, 68)
    metal = (120, 138, 158)
    light = (220, 232, 242)
    pygame.draw.polygon(surf, dark, [(24, 33), (36, 34), (36, 41), (24, 40)])
    pygame.draw.rect(surf, dark, (35, 31, 16, 11))
    pygame.draw.rect(surf, body, (36, 33, 14, 6))
    pygame.draw.rect(surf, color, (39, 28, 15, 3))
    pygame.draw.rect(surf, metal, (50, 33, 16, 5))
    pygame.draw.rect(surf, light, (63, 34, 5, 3))
    pygame.draw.rect(surf, dark, (65, 31, 3, 9))
    pygame.draw.rect(surf, color, (38, 39, 7, 5))
    pygame.draw.rect(surf, light, (40, 40, 3, 3))
    pygame.draw.polygon(surf, dark, [(37, 41), (45, 41), (42, 53), (35, 52)])
    pygame.draw.line(surf, body, (38, 44), (44, 48), 2)
    return surf


def _tint_frames(frames, color):
    """给 1P 精灵做色调重映射，得到可辨识的 2P 占位外观。"""
    out = []
    for frame in frames:
        f = frame.copy()
        arr = pygame.surfarray.pixels3d(f)
        r = arr[..., 0].astype(np.int16)
        g = arr[..., 1].astype(np.int16)
        b = arr[..., 2].astype(np.int16)
        arr[..., 0] = np.clip(r * 0.55 + b * 0.95 + 12, 0, 255)
        arr[..., 1] = np.clip(g * 0.58 + r * 0.08, 0, 255)
        arr[..., 2] = np.clip(b * 0.72 + r * 0.52 + 8, 0, 255)
        del arr
        out.append(f)
    return out


# 回声原画待机帧中「手 + 手枪」的裁切区域与转轴（116px 精灵统一坐标）。
# 开火时只让这块像素绕握把抬起，避免整条手臂旋转产生断口。
P2_GUN_BOX = pygame.Rect(66, 39, 28, 23)
P2_GUN_PIVOT = (69.0, 54.0)
P2_GUN_TIP_VECTOR = (21.5, -3.0)
P2_GUN_PIVOT_LOCAL = (15.5, -57.0)
P2_RAISE_MAX = 22.0


def _build_gun_layers(frames):
    """拆出待机帧的身体与手枪图层，供开火抬枪动画使用。"""
    layers = {}
    for idx in (0, 1):
        if idx >= len(frames):
            continue
        frame = frames[idx]
        box = P2_GUN_BOX.clip(frame.get_rect())
        if box.width <= 2 or box.height <= 2:
            continue
        body = frame.copy()
        body.fill((0, 0, 0, 0), box)
        gun = frame.copy()
        mask = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
        mask.fill((255, 255, 255, 255), box)
        gun.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        layers[idx] = (body, gun)
    return layers



def _head_portrait(frames, size=128):
    if not frames:
        return None
    img = frames[0]
    rect = img.get_bounding_rect(min_alpha=8)
    if rect.width < 4 or rect.height < 4:
        return None
    side = max(8, int(rect.height * 0.48))
    box = pygame.Rect(rect.centerx - side // 2, rect.top, side, side).clip(img.get_rect())
    crop = img.subsurface(box).copy()
    return pygame.transform.smoothscale(crop, (size, size))


class Player:
    def __init__(self, x, y, assets, game, index=1):
        self.assets = assets
        self.game = game
        self.index = index
        self.is_p2 = index == 2
        self.name = "AGENT ECHO" if self.is_p2 else "AGENT ZERO"
        self.callsign = "回声 · 侦察员" if self.is_p2 else "零号 · 光流特工"
        self.color = S.MAGENTA if self.is_p2 else S.CYAN
        self.base = assets.sheet("player/agent_sheet.png", 8, "agent", S.PLAYER_SPRITE_H)
        self.art_weapon = False
        self._raise_layers = {}
        self._raise_cache = {}
        if self.is_p2:
            alt = assets.sheet("player/agent_echo_sheet.png", 8, "agent", S.PLAYER_SPRITE_H)
            if alt and assets.status.get("player/agent_echo_sheet.png") == "asset":
                # 回声原画朝左，先统一成朝右，动画/枪口/残影才和朝向一致。
                alt = [pygame.transform.flip(f, True, False) for f in alt]
                # 第 6 帧（跳跃）原画本身就是朝右，上面统一翻转后反而朝左，需要翻回来。
                if len(alt) > 6:
                    alt[6] = pygame.transform.flip(alt[6], True, False)
                self.art_weapon = True
                self._raise_layers = _build_gun_layers(alt)
            else:
                alt = []
            self.frames = alt if alt else _tint_frames(self.base, self.color)
        else:
            self.frames = self.base
        self.frames_left = [pygame.transform.flip(f, True, False) for f in self.frames]
        self.portrait_img = _head_portrait(self.frames) if self.is_p2 else None
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = True
        self.hp = S.PLAYER_START_HP
        self.max_hp = S.PLAYER_MAX_HP
        self.invuln = 0.0
        self.hurt_anim = 0.0
        self.fire_cd = 0.0
        self.muzzle = 0.0
        self.muzzle_pos = (self.x, self.y - 50)
        self.aim_angle = 0.0
        self.aim_pose = 0.0
        self.aim_hold = 0.0
        self.gun_angle = 0.55
        self.gun_img = _make_gun(self.color)
        self.anim_state = "idle"
        self.anim_t = 0.0
        self.frame = 0
        self.alive = True
        self.was_airborne = False
        self.land_dust = 0.0
        self.facing = 1
        self.coyote = S.PLAYER_COYOTE_TIME
        self.jump_buffer = 0.0
        self.jump_boost = 0.0
        self.jump_dir = 0

        # NEON 技能
        self.energy = S.ENERGY_START
        self.ammo = S.PLAYER_START_AMMO
        self.dry_cd = 0.0
        self.dash_cd = 0.0
        self.nova_cd = 0.0
        self.shield_cd = 0.0
        self.dash_timer = 0.0
        self.dash_dir = 1
        self.shield_timer = 0.0
        self.notice_cd = 0.0
        self.afterimages = []
        self._after_timer = 0.0
        self._dash_hits = set()
        self._dash_bullet_gain = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - S.PLAYER_HITBOX_W / 2),
                           int(self.y - S.PLAYER_HITBOX_H),
                           S.PLAYER_HITBOX_W, S.PLAYER_HITBOX_H)

    @property
    def center(self):
        return self.x, self.y - S.PLAYER_HITBOX_H * 0.55

    @property
    def dashing(self):
        return self.dash_timer > 0

    def heal(self):
        if self.hp < self.max_hp:
            self.hp += 1
            return True
        return False

    def revive(self, hp=1):
        if self.alive:
            return False
        self.alive = True
        self.hp = max(1, min(self.max_hp, hp))
        self.invuln = max(self.invuln, S.INVULN_TIME)
        self.hurt_anim = 0.0
        return True

    def add_energy(self, amount):
        before = self.energy
        self.energy = max(0.0, min(S.ENERGY_MAX, self.energy + amount))
        return self.energy - before

    def add_ammo(self, amount):
        before = self.ammo
        self.ammo = max(0, min(S.PLAYER_MAX_AMMO, self.ammo + int(amount)))
        return self.ammo - before

    def _deny(self, reason):
        if self.notice_cd > 0:
            return
        self.notice_cd = 0.65
        text = "冷却中" if reason == "cd" else "NEON 不足"
        self.game.particles.text(self.x, self.y - 112, text, S.ORANGE, 0.55, 0.8)
        self.game.audio.play("ui", 0.25)

    def try_dash(self):
        if not self.alive:
            return False
        if self.dash_cd > 0:
            self._deny("cd")
            return False
        if self.energy < S.DASH_COST:
            self._deny("energy")
            return False
        self.energy -= S.DASH_COST
        self.dash_cd = S.DASH_CD
        self.dash_timer = S.DASH_TIME
        self.dash_dir = self.facing or 1
        self.invuln = max(self.invuln, S.DASH_INVULN)
        self.afterimages.clear()
        self._after_timer = 0.0
        self._dash_hits.clear()
        self._dash_bullet_gain = 0.0
        self.game.screen_flash = max(self.game.screen_flash, 0.10)
        self.game.audio.play("dash", 0.55)
        self.game.particles.burst(self.x, self.y - 48, self.color, 18, 320, 0.45, 3.2, -40,
                                  spread=(math.pi * 0.7, math.pi * 1.3), drag=2.2)
        self.game.particles.text(self.x, self.y - 118, "PHASE DASH", self.color, 0.55, 0.82)
        self.game.add_ring(self.x, self.y - 46, 62, self.color, 0.3, 2)
        return True

    def try_nova(self):
        if not self.alive:
            return False
        if self.nova_cd > 0:
            self._deny("cd")
            return False
        if self.energy < S.NOVA_COST:
            self._deny("energy")
            return False
        self.energy -= S.NOVA_COST
        self.nova_cd = S.NOVA_CD
        self.game.activate_nova(self)
        return True

    def try_shield(self):
        if not self.alive:
            return False
        if self.shield_cd > 0:
            self._deny("cd")
            return False
        if self.energy < S.SHIELD_COST:
            self._deny("energy")
            return False
        self.energy -= S.SHIELD_COST
        self.shield_cd = S.SHIELD_CD
        self.shield_timer = S.SHIELD_TIME
        self.game.audio.play("shield", 0.6)
        self.game.particles.burst(self.x, self.y - 54, self.color, 16, 160, 0.5, 2.6, -20,
                                  spread=(0, math.tau), drag=1.8)
        self.game.particles.text(self.x, self.y - 118, "AEGIS SHIELD", self.color, 0.65, 0.85)
        self.game.add_ring(self.x, self.y - 48, 72, self.color, 0.35, 2)
        return True

    def take_hit(self, damage=1):
        if not self.alive:
            return False
        if self.shield_timer > 0:
            self.game.particles.sparks(self.x, self.y - 54, self.color, 8)
            self.game.add_ring(self.x, self.y - 50, 70, self.color, 0.22, 2)
            self.game.audio.play("hit", 0.2)
            return False
        if self.invuln > 0:
            return False
        self.hp -= damage
        self.invuln = S.INVULN_TIME
        self.hurt_anim = 0.42
        self.vy = min(self.vy, -180)
        self.on_ground = False
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return True

    def update(self, dt, intent, game):
        if not self.alive:
            return
        dashing_now = self.dash_timer > 0
        self.invuln = max(0.0, self.invuln - dt)
        self.hurt_anim = max(0.0, self.hurt_anim - dt)
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.muzzle = max(0.0, self.muzzle - dt)
        self.aim_hold = max(0.0, self.aim_hold - dt)
        raising = self.aim_hold > 0 or self.muzzle > 0
        want = 1.0 if raising else 0.0
        self.aim_pose += (want - self.aim_pose) * min(1.0, dt * 16.0)
        lowered = 0.55 if self.facing >= 0 else math.pi - 0.55
        target_angle = self.aim_angle if raising else lowered
        self.gun_angle = _angle_lerp(self.gun_angle, target_angle, min(1.0, dt * 18.0))
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.nova_cd = max(0.0, self.nova_cd - dt)
        self.shield_cd = max(0.0, self.shield_cd - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        self.notice_cd = max(0.0, self.notice_cd - dt)
        self.dry_cd = max(0.0, self.dry_cd - dt)
        self.energy = min(S.ENERGY_MAX, self.energy + S.ENERGY_REGEN * dt)
        self.coyote = max(0.0, self.coyote - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        self.jump_boost = max(0.0, self.jump_boost - dt)
        if self.on_ground:
            self.coyote = S.PLAYER_COYOTE_TIME
        if intent.jump:
            self.jump_buffer = S.PLAYER_JUMP_BUFFER

        for ghost in self.afterimages:
            ghost["life"] -= dt
        self.afterimages = [g for g in self.afterimages if g["life"] > 0]

        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            self.vx = self.dash_dir * S.DASH_SPEED
            self._after_timer -= dt
            if self._after_timer <= 0:
                self._after_timer = 0.035
                self.afterimages.append({"x": self.x, "y": self.y, "frame": self.frame,
                                         "life": 0.22, "max_life": 0.22, "dir": self.dash_dir})
                game.particles.trail(self.x - self.dash_dir * 18, self.y - 54, self.color, 2.6)
        else:
            speed = S.PLAYER_JUMP_HSPEED if self.jump_boost > 0 else S.PLAYER_SPEED
            target_vx = intent.move * speed
            if intent.move:
                self.vx = _approach(self.vx, target_vx, S.PLAYER_ACCEL * dt)
                self.facing = intent.move
            else:
                friction = S.PLAYER_FRICTION if self.on_ground else S.PLAYER_AIR_FRICTION
                self.vx = _approach(self.vx, 0, friction * dt)

        if self.jump_buffer > 0 and (self.on_ground or self.coyote > 0):
            direction = intent.move
            self.vy = S.PLAYER_JUMP_VY
            self.on_ground = False
            self.was_airborne = True
            self.coyote = 0.0
            self.jump_buffer = 0.0
            self.jump_dir = direction
            if direction:
                self.jump_boost = S.PLAYER_JUMP_BOOST_TIME
                self.vx = direction * S.PLAYER_JUMP_HSPEED
                self.facing = direction
            game.audio.play("jump", 0.7)
            game.particles.burst(self.x, self.y - 2, self.color, 9, 150, 0.3, 2.2, 260,
                                 spread=(math.pi, math.tau))
            intent.jump = False

        self.vy += S.GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.x = max(36, min(game.width - 48, self.x))
        if self.y >= game.ground_y:
            if not self.on_ground and self.vy > 350:
                game.particles.burst(self.x, game.ground_y, S.GREY, 8, 140, 0.35, 2.4, 420,
                                     spread=(math.pi, math.tau))
                game.audio.play("hit", 0.18)
            self.y = game.ground_y
            self.vy = 0
            self.on_ground = True
            self.was_airborne = False

        if dashing_now:
            game.resolve_dash(self)

        if intent.shoot and self.fire_cd <= 0:
            if self.ammo > 0:
                self.ammo -= 1
                self.fire_cd = S.PLAYER_FIRE_CD
                self.muzzle = 0.07
                game.player_fire(self)
            elif self.dry_cd <= 0:
                self.dry_cd = 0.65
                game.particles.text(self.x, self.y - 118, "NO AMMO", S.ORANGE, 0.6, 0.9)
                game.audio.play("ui", 0.25)

        self._update_anim(dt)

        if game.frame_count % 3 == 0:
            game.particles.trail(self.x - 8, self.y - 2, self.color, 1.2)

    def _update_anim(self, dt):
        old = self.anim_state
        if self.hurt_anim > 0:
            self.anim_state = "hurt"
        elif not self.on_ground:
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
            self.frame = 7
        if self.frames:
            self.frame = min(self.frame, len(self.frames) - 1)

    def _draw_shield(self, screen):
        if self.shield_timer <= 0:
            return
        t = pygame.time.get_ticks() / 1000.0
        k = min(1.0, self.shield_timer / 0.35, (S.SHIELD_TIME - self.shield_timer) / 0.25 + 0.3)
        alpha = int(150 * max(0.25, k))
        r = int(58 + math.sin(t * 4.0) * 3)
        cx, cy = int(self.x), int(self.y - 52)
        bubble = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
        b = r + 4
        pygame.draw.circle(bubble, (*self.color, 18), (b, b), r)
        pygame.draw.circle(bubble, (*self.color, 65), (b, b), r, 2)
        pygame.draw.circle(bubble, (*S.WHITE, alpha // 3), (b, b), r - 7, 1)
        for i in range(6):
            a0 = t * 1.7 + i * math.tau / 6
            p1 = (b + math.cos(a0) * (r - 2), b + math.sin(a0) * (r - 2))
            p2 = (b + math.cos(a0 + 0.44) * (r - 2), b + math.sin(a0 + 0.44) * (r - 2))
            pygame.draw.line(bubble, (*self.color, 190), p1, p2, 2)
            mid = (b + math.cos(a0 + 0.22) * (r + 4), b + math.sin(a0 + 0.22) * (r + 4))
            pygame.draw.circle(bubble, (*self.color, 110), mid, 2)
        screen.blit(bubble, (cx - b, cy - b))

    def _raise_angle(self):
        if not self.art_weapon:
            return 0.0
        kick = (self.muzzle / 0.07) * 4.0 if self.muzzle > 0 else 0.0
        return self.aim_pose * P2_RAISE_MAX + kick

    def _raised_frame(self, angle):
        """返回抬枪后的整帧图像；当前动画帧没有手枪图层时返回 None。"""
        if not self._raise_layers or angle < 0.5:
            return None
        layer = self._raise_layers.get(self.frame)
        if layer is None:
            return None
        step = max(0, min(30, int(round(angle))))
        key = (self.frame, step, self.facing)
        cached = self._raise_cache.get(key)
        if cached is not None:
            return cached
        body, gun = layer
        rot = pygame.transform.rotate(gun, step)
        center = pygame.math.Vector2(body.get_width() / 2, body.get_height() / 2)
        pivot = pygame.math.Vector2(P2_GUN_PIVOT)
        new_pivot = (pygame.math.Vector2(rot.get_width() / 2, rot.get_height() / 2)
                     + (pivot - center).rotate(-step))
        out = pygame.Surface(body.get_size(), pygame.SRCALPHA)
        out.blit(body, (0, 0))
        out.blit(rot, (pivot.x - new_pivot.x, pivot.y - new_pivot.y))
        if self.facing < 0:
            out = pygame.transform.flip(out, True, False)
        if len(self._raise_cache) > 160:
            self._raise_cache.clear()
        self._raise_cache[key] = out
        return out

    def _draw_gun(self, screen):
        # 回声原画已带手枪，再叠程序化枪械会出现双枪重叠。
        if self.art_weapon:
            return
        ax, ay = self.gun_anchor()
        kick = min(1.0, self.muzzle / 0.07) if self.muzzle > 0 else 0.0
        ax -= math.cos(self.gun_angle) * 3.0 * kick
        ay -= math.sin(self.gun_angle) * 3.0 * kick
        sx = self.x + self.facing * 5
        sy = self.y - 69
        ex = (sx + ax) * 0.5 - self.facing * 4
        ey = (sy + ay) * 0.5 + 3
        pygame.draw.lines(screen, (12, 18, 30), False, [(sx, sy), (ex, ey), (ax, ay)], 9)
        pygame.draw.lines(screen, self.color, False, [(sx, sy), (ex, ey), (ax, ay)], 3)
        img = pygame.transform.rotate(self.gun_img, -math.degrees(self.gun_angle))
        screen.blit(img, img.get_rect(center=(int(ax), int(ay))))
        pygame.draw.circle(screen, (12, 18, 30), (int(ax), int(ay)), 5)
        pygame.draw.circle(screen, self.color, (int(ax), int(ay)), 2)

    def gun_anchor(self):
        if self.art_weapon:
            # 原画握把位置，用于索敌与弹道角度计算。
            return (self.x + self.facing * 9,
                    self.y - 55.0)
        return (self.x + self.facing * 20,
                self.y - (52.0 + 4.0 * self.aim_pose))

    def gun_tip(self, angle=None):
        if self.art_weapon:
            # 抬枪时枪口绕握把上移，枪口闪光和子弹起点跟着一起抬。
            a = math.radians(self._raise_angle())
            vx, vy = P2_GUN_TIP_VECTOR
            dx = vx * math.cos(a) + vy * math.sin(a)
            dy = -vx * math.sin(a) + vy * math.cos(a)
            px, py = P2_GUN_PIVOT_LOCAL
            return (self.x + self.facing * (px + dx), self.y + py + dy)
        ax, ay = self.gun_anchor()
        a = self.aim_angle if angle is None else angle
        return ax + math.cos(a) * 32.0, ay + math.sin(a) * 32.0

    def draw(self, screen):
        if not self.alive:
            return
        # 冲刺残影
        for ghost in self.afterimages:
            ghost_frames = self.frames_left if ghost["dir"] < 0 else self.frames
            if not ghost_frames:
                break
            k = max(0.0, ghost["life"] / ghost["max_life"])
            img = ghost_frames[min(ghost["frame"], len(ghost_frames) - 1)].copy()
            img.set_alpha(int(95 * k))
            rect = img.get_rect(midbottom=(int(ghost["x"] - ghost["dir"] * 28 * (1 - k)), int(ghost["y"] + 5)))
            screen.blit(img, rect)
        _shadow(screen, self.x, self.game.ground_y + 4, 58, 90 if self.on_ground else 50)
        _ring(screen, self.x, self.game.ground_y + 2, 48, self.color, 120 if self.index == 1 else 175)

        blink = (self.invuln > 0 and self.hurt_anim <= 0 and self.dash_timer <= 0
                 and self.shield_timer <= 0 and int(self.invuln * 18) % 2 == 0)
        if not blink:
            if not self.frames:
                pygame.draw.rect(screen, self.color, self.rect)
            else:
                frames = self.frames_left if self.facing < 0 else self.frames
                img = frames[self.frame]
                if self.art_weapon:
                    raised = self._raised_frame(self._raise_angle())
                    if raised is not None:
                        img = raised
                if self.hurt_anim > 0:
                    img = img.copy()
                    img.fill((90, 15, 15, 0), special_flags=pygame.BLEND_RGB_ADD)
                rect = img.get_rect(midbottom=(int(self.x), int(self.y + 5)))
                screen.blit(img, rect)

            self._draw_gun(screen)

            if self.muzzle > 0:
                mx, my = self.muzzle_pos
                r = random.randint(4, 7)
                halo = pygame.Surface((44, 44), pygame.SRCALPHA)
                for rad, a in ((18, 20), (13, 35), (8, 70)):
                    pygame.draw.circle(halo, (*self.color, a), (22, 22), rad)
                screen.blit(halo, (int(mx) - 22, int(my) - 22))
                pygame.draw.circle(screen, S.WHITE, (int(mx), int(my)), r)
                pygame.draw.circle(screen, self.color, (int(mx), int(my)), r + 4, 2)
                for i in range(4):
                    a = self.aim_angle + (i - 1.5) * 0.28
                    pygame.draw.line(screen, self.color, (mx, my),
                                     (mx + math.cos(a) * (18 + i * 2), my + math.sin(a) * (18 + i * 2)), 2)

        self._draw_shield(screen)

        if self.game.coop:
            f = self.assets.font(11, True)
            tag = "P1" if self.index == 1 else "P2"
            img = f.render(tag, True, self.color)
            pill = pygame.Surface((img.get_width() + 12, img.get_height() + 4), pygame.SRCALPHA)
            pygame.draw.rect(pill, (5, 10, 18, 190), pill.get_rect(), border_radius=4)
            pygame.draw.rect(pill, (*self.color, 120), pill.get_rect(), 1, border_radius=4)
            pill.blit(img, (6, 2))
            screen.blit(pill, pill.get_rect(center=(int(self.x), int(self.y - S.PLAYER_SPRITE_H - 6))))