# -*- coding: utf-8 -*-
"""敌人：地面机兵、浮游无人机与 BOSS「铁幕」。"""
import math
import random

import pygame

from . import settings as S
from .bullet import Bullet


def _telegraph(screen, origin, target, color=(255, 70, 90)):
    ox, oy = origin
    tx, ty = target
    dist = math.hypot(tx - ox, ty - oy)
    if dist < 1:
        return
    dx, dy = (tx - ox) / dist, (ty - oy) / dist
    x, y = ox, oy
    step = 0
    while step < min(dist, 460):
        if int(step / 14) % 2 == 0:
            pygame.draw.line(screen, color, (int(x), int(y)), (int(x + dx * 6), int(y + dy * 6)), 1)
        x += dx * 14
        y += dy * 14
        step += 14


def _shadow(screen, x, y, w, alpha=60):
    surf = pygame.Surface((w, max(5, w // 6)), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, alpha), surf.get_rect())
    screen.blit(surf, (int(x - w / 2), int(y - surf.get_height() / 2)))


class Enemy:
    kind = "enemy"
    score_value = 100
    flash_add = (90, 90, 90)

    def __init__(self, assets, x, y, game):
        self.assets = assets
        self.game = game
        self.x = float(x)
        self.y = float(y)
        self.alive = True
        self.flash = 0.0
        self.anim_t = 0.0
        self.aim_timer = 0.0
        self.frames = []
        self.sprite_h = 90
        self.hp = 1
        self.max_hp = 1
        self.rect_w, self.rect_h = 40, 70
        self.frame = 0
        self.hit_frame = 0
        self.facing = -1       # 精灵默认朝左；需要朝右时在绘制阶段水平翻转
        self.move_dir = -1

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.rect_w / 2), int(self.y - self.rect_h),
                           self.rect_w, self.rect_h)

    @property
    def center(self):
        return self.x, self.y - self.rect_h * 0.52

    @property
    def muzzle_origin(self):
        side = 1 if self.facing > 0 else -1
        return self.x + side * self.rect_w * 0.55, self.y - self.rect_h * 0.55

    def face_target(self, game):
        target = game.aim_target(self.muzzle_origin)
        if target[0] > self.x + 5:
            self.facing = 1
        elif target[0] < self.x - 5:
            self.facing = -1

    def _fire_aimed(self, origin, target, speed, spread=0.06, damage=1):
        ox, oy = origin
        angle = math.atan2(target[1] - oy, target[0] - ox) + random.uniform(-spread, spread)
        self.game.bullets.add(Bullet(ox, oy, math.cos(angle) * speed, math.sin(angle) * speed,
                                     "enemy", damage))
        self.game.particles.sparks(ox, oy, S.MAGENTA, 3)

    def update(self, dt, game):
        self.anim_t += dt
        self.flash = max(0.0, self.flash - dt)

    def hit(self, damage=1, bullet=None):
        if not self.alive:
            return False
        self.hp -= damage
        self.flash = 0.11
        if self.hp <= 0:
            self.alive = False
            return True
        return False

    def draw(self, screen):
        if not self.alive or not self.frames:
            return
        img = self.frames[min(self.frame, len(self.frames) - 1)]
        if self.flash > 0:
            k = min(1.0, self.flash / 0.11)
            img = img.copy()
            img.fill(tuple(int(c * k) for c in self.flash_add), special_flags=pygame.BLEND_RGB_ADD)
        if self.facing > 0:
            img = pygame.transform.flip(img, True, False)
        screen.blit(img, img.get_rect(midbottom=(int(self.x), int(self.y) + 4)))


class Soldier(Enemy):
    kind = "soldier"
    score_value = 100

    def __init__(self, assets, x, y, game, facing=-1, stop_x=None, move_dir=None,
                 state="advance"):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet("enemies/soldier_sheet.png", 4, "soldier", 94)
        self.sprite_h = 94
        self.hp = self.max_hp = S.SOLDIER_HP
        self.rect_w, self.rect_h = 46, 76
        self.facing = facing
        self.move_dir = facing if move_dir is None else move_dir
        if stop_x is None:
            if self.move_dir > 0:
                self.stop_x = random.uniform(game.width * 0.18, game.width * 0.42)
            else:
                self.stop_x = random.uniform(game.width * 0.56, game.width * 0.88)
        else:
            self.stop_x = float(stop_x)
        self.fire_cd = random.uniform(0.9, 1.8)
        self.fire_interval = 1.75
        self.aiming = False
        self.state = state
        self.emerge_timer = 0.0
        self.emerge_duration = 0.55

    def update(self, dt, game):
        super().update(dt, game)

        if self.state == "emerge":
            self.emerge_timer = max(0.0, self.emerge_timer - dt)
            k = self.emerge_timer / max(0.001, self.emerge_duration)
            self.y = game.ground_y + 82 * k
            self.frame = 0
            if self.emerge_timer <= 0:
                self.y = game.ground_y
                self.state = "stand"
                self.fire_cd = random.uniform(0.55, 0.95)
                game.particles.burst(self.x, game.ground_y, S.ORANGE, 16, 210, 0.45, 3.0, 260,
                                     spread=(math.pi, math.tau))
                game.add_ring(self.x, game.ground_y, 64, S.ORANGE, 0.35, 2)
                game.audio.play("hit", 0.22)
            return

        if self.state == "advance":
            self.facing = self.move_dir or self.facing
            self.x += self.move_dir * 64 * dt
            self.frame = int(self.anim_t * 7) % 2
            arrived = ((self.move_dir < 0 and self.x <= self.stop_x)
                       or (self.move_dir > 0 and self.x >= self.stop_x))
            if arrived:
                self.x = self.stop_x
                self.state = "stand"
        else:
            self.face_target(game)
            if self.aim_timer > 0:
                self.aim_timer -= dt
                self.frame = 2
                if self.aim_timer <= 0:
                    self._fire_aimed(self.muzzle_origin, game.aim_target(self.muzzle_origin),
                                     self.game.enemy_bullet_speed, 0.05)
                    self.fire_cd = self.fire_interval
                    game.audio.play("hit", 0.22)
            else:
                self.frame = 2 if self.fire_cd < 0.45 else 0
                self.fire_cd -= dt
                if self.fire_cd <= 0:
                    self.aim_timer = 0.38
            self.anim_t += dt
        if self.flash > 0.02 and len(self.frames) > 3:
            self.frame = 3

    def draw(self, screen):
        if not self.alive:
            return
        if self.state != "emerge":
            _shadow(screen, self.x, self.game.ground_y + 4, 54, 70)
            if self.aim_timer > 0:
                _telegraph(screen, self.muzzle_origin, self.game.aim_target(self.muzzle_origin))
        super().draw(screen)


class Drone(Enemy):
    kind = "drone"
    score_value = 150

    def __init__(self, assets, x, y, game, stop_x=None, facing=-1,
                 from_air=False, target_y=None):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet("enemies/drone_sheet.png", 4, "drone", 88)
        self.sprite_h = 88
        self.hp = self.max_hp = S.DRONE_HP
        self.rect_w, self.rect_h = 54, 48
        self.facing = facing
        self.entering = bool(from_air)
        if from_air:
            self.x = float(x)
            self.y = -80.0
            self.base_y = float(target_y if target_y is not None else game.height * 0.4)
            self.stop_x = float(x)
        else:
            self.base_y = float(y)
            self.stop_x = (stop_x if stop_x is not None
                           else random.uniform(game.width * 0.58, game.width * 0.9))
        self.t = random.uniform(0, math.tau)
        self.fire_cd = random.uniform(1.0, 2.2)
        self.fire_interval = 2.35

    def update(self, dt, game):
        super().update(dt, game)
        if self.entering:
            self.y += 760 * dt
            self.frame = 0
            if game.frame_count % 2 == 0:
                game.particles.trail(self.x, max(0, self.y - 26), S.MAGENTA, 2.4)
            if self.y >= self.base_y:
                self.y = self.base_y
                self.entering = False
                self.fire_cd = max(self.fire_cd, 0.8)
                game.particles.sparks(self.x, self.y, S.MAGENTA, 12)
                game.add_ring(self.x, self.y, 58, S.MAGENTA, 0.35, 2)
            return

        self.face_target(game)
        self.t += dt
        target_y = self.base_y + math.sin(self.t * 2.2) * 13
        self.y += (target_y - self.y) * min(1.0, dt * 6)
        drift = self.stop_x - self.x
        if abs(drift) > 2:
            self.x += max(-58 * dt, min(58 * dt, drift))
        self.frame = int(self.t * 5) % 2
        if self.aim_timer > 0:
            self.aim_timer -= dt
            self.frame = 2
            if self.aim_timer <= 0:
                self._fire_aimed(self.muzzle_origin, game.aim_target(self.muzzle_origin),
                                 self.game.enemy_bullet_speed * 1.05, 0.08)
                self.fire_cd = self.fire_interval
        else:
            self.fire_cd -= dt
            if self.fire_cd <= 0:
                self.aim_timer = 0.42
        if self.flash > 0.02 and len(self.frames) > 3:
            self.frame = 3

    @property
    def center(self):
        return self.x, self.y - self.rect_h * 0.62

    @property
    def muzzle_origin(self):
        side = 1 if self.facing > 0 else -1
        return self.x + side * 18, self.y - 22

    def draw(self, screen):
        if not self.alive:
            return
        if self.entering:
            pygame.draw.line(screen, (140, 35, 100), (int(self.x), 0),
                             (int(self.x), max(0, int(self.y))), 2)
        elif self.aim_timer > 0:
            _telegraph(screen, self.muzzle_origin, self.game.aim_target(self.muzzle_origin))
        super().draw(screen)


class GroundEnemy(Enemy):
    """新地面单位共用的出现、推进与瞄准射击骨架。"""
    sheet_path = ""
    sheet_fallback = "soldier"
    sprite_target_h = 96
    base_hp = 3
    move_speed = 64
    score_value = 200
    hitbox = (50, 76)
    emerge_color = S.ORANGE

    def __init__(self, assets, x, y, game, facing=-1, stop_x=None, move_dir=None,
                 state="advance"):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet(self.sheet_path, 4, self.sheet_fallback,
                                   self.sprite_target_h)
        self.sprite_h = self.sprite_target_h
        self.hp = self.max_hp = self.base_hp
        self.rect_w, self.rect_h = self.hitbox
        self.facing = facing
        self.move_dir = facing if move_dir is None else move_dir
        if stop_x is None:
            if self.move_dir > 0:
                self.stop_x = random.uniform(game.width * 0.18, game.width * 0.42)
            else:
                self.stop_x = random.uniform(game.width * 0.56, game.width * 0.88)
        else:
            self.stop_x = float(stop_x)
        self.state = state
        self.emerge_timer = 0.0
        self.emerge_duration = 0.55
        self.aim_timer = 0.0
        self.fire_cd = random.uniform(0.8, 1.6)
        self.fire_interval = 2.0

    def _fire_angle(self, origin, target, speed, offset=0.0, spread=0.05, damage=1):
        ox, oy = origin
        angle = math.atan2(target[1] - oy, target[0] - ox) + offset
        angle += random.uniform(-spread, spread)
        self.game.bullets.add(Bullet(ox, oy, math.cos(angle) * speed,
                                     math.sin(angle) * speed, "enemy", damage))
        self.game.particles.sparks(ox, oy, S.MAGENTA, 3)

    def _update_emerge(self, dt, game):
        self.emerge_timer = max(0.0, self.emerge_timer - dt)
        k = self.emerge_timer / max(0.001, self.emerge_duration)
        self.y = game.ground_y + 82 * k
        self.frame = 0
        if self.emerge_timer <= 0:
            self.y = game.ground_y
            self.state = "stand"
            self.fire_cd = random.uniform(0.5, 0.9)
            game.particles.burst(self.x, game.ground_y, self.emerge_color, 18, 230, 0.5,
                                 3.2, 280, spread=(math.pi, math.tau))
            game.add_ring(self.x, game.ground_y, 70, self.emerge_color, 0.4, 2)
            game.audio.play("hit", 0.24)

    def _stand_ai(self, dt, game):
        self.face_target(game)
        if self.aim_timer > 0:
            self.aim_timer -= dt
            self.frame = 2
            if self.aim_timer <= 0:
                self._fire_angle(self.muzzle_origin, game.aim_target(self.muzzle_origin),
                                 self.game.enemy_bullet_speed)
                self.fire_cd = self.fire_interval
                game.audio.play("hit", 0.2)
        else:
            self.frame = 2 if self.fire_cd < 0.4 else 0
            self.fire_cd -= dt
            if self.fire_cd <= 0:
                self.aim_timer = 0.35

    def update(self, dt, game):
        super().update(dt, game)
        if self.state == "emerge":
            self._update_emerge(dt, game)
            return
        if self.state == "advance":
            self.facing = self.move_dir or self.facing
            self.x += self.move_dir * self.move_speed * dt
            self.frame = int(self.anim_t * 7) % 2
            arrived = ((self.move_dir < 0 and self.x <= self.stop_x)
                       or (self.move_dir > 0 and self.x >= self.stop_x))
            if arrived:
                self.x = self.stop_x
                self.state = "stand"
        else:
            self._stand_ai(dt, game)
        if self.flash > 0.02 and len(self.frames) > 3:
            self.frame = 3

    def draw(self, screen):
        if not self.alive:
            return
        if self.state != "emerge":
            _shadow(screen, self.x, self.game.ground_y + 4, 58, 70)
            if self.aim_timer > 0:
                _telegraph(screen, self.muzzle_origin, self.game.aim_target(self.muzzle_origin))
        super().draw(screen)


class Burrower(GroundEnemy):
    kind = "burrower"
    sheet_path = "enemies/burrower_sheet.png"
    sprite_target_h = 96
    base_hp = S.BURROWER_HP
    move_speed = 96
    score_value = 250
    hitbox = (54, 72)
    emerge_color = S.ORANGE

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fire_interval = 1.9
        self.fire_cd = random.uniform(0.6, 1.0)

    def _stand_ai(self, dt, game):
        self.face_target(game)
        if self.aim_timer > 0:
            self.aim_timer -= dt
            self.frame = 2
            if self.aim_timer <= 0:
                target = game.aim_target(self.muzzle_origin)
                speed = self.game.enemy_bullet_speed * 0.95
                for offset in (-0.17, 0.0, 0.17):
                    self._fire_angle(self.muzzle_origin, target, speed, offset, 0.04)
                self.fire_cd = self.fire_interval
                game.audio.play("hit", 0.24)
        else:
            self.frame = 2 if self.fire_cd < 0.35 else int(self.anim_t * 5) % 2
            self.fire_cd -= dt
            if self.fire_cd <= 0:
                self.aim_timer = 0.32


class Bulwark(GroundEnemy):
    kind = "bulwark"
    sheet_path = "enemies/bulwark_sheet.png"
    sprite_target_h = 120
    base_hp = S.BULWARK_HP
    move_speed = 30
    score_value = 320
    hitbox = (68, 88)
    emerge_color = S.CYAN

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.shield_max = 6
        self.shield_hp = self.shield_max
        self.shield_broken = False
        self.stagger = 0.0
        self.fire_interval = 2.4
        self.fire_cd = random.uniform(1.2, 2.0)

    def update(self, dt, game):
        if self.stagger > 0:
            self.stagger = max(0.0, self.stagger - dt)
            self.anim_t += dt
            self.flash = max(0.0, self.flash - dt)
            self.frame = 3 if len(self.frames) > 3 else 0
            return
        super().update(dt, game)

    def _stand_ai(self, dt, game):
        self.face_target(game)
        if self.aim_timer > 0:
            self.aim_timer -= dt
            self.frame = 2
            if self.aim_timer <= 0:
                target = game.aim_target(self.muzzle_origin)
                speed = self.game.enemy_bullet_speed * 0.95
                for offset in (-0.12, 0.0, 0.12):
                    self._fire_angle(self.muzzle_origin, target, speed, offset, 0.04)
                self.fire_cd = self.fire_interval
                game.audio.play("hit", 0.26)
        else:
            self.frame = 2 if self.fire_cd < 0.45 else int(self.anim_t * 4) % 2
            self.fire_cd -= dt
            if self.fire_cd <= 0:
                self.aim_timer = 0.48

    def hit(self, damage=1, bullet=None):
        if not self.alive:
            return False
        front_hit = (bullet is not None and bullet.vx * self.facing <= 0
                     and abs(bullet.x - self.x) > 8)
        if front_hit and not self.shield_broken:
            self.shield_hp -= damage
            self.flash = 0.08
            game = self.game
            game.particles.sparks(bullet.x, bullet.y, S.CYAN, 6)
            game.add_ring(bullet.x, bullet.y, 30, S.CYAN, 0.2, 1)
            if self.shield_hp <= 0:
                self.shield_broken = True
                self.stagger = 0.95
                game.particles.text(self.x, self.y - self.sprite_h, "SHIELD BREAK", S.CYAN, 0.8, 0.9)
                game.particles.burst(self.x + self.facing * 30, self.y - 55, S.CYAN, 20,
                                     260, 0.5, 3.0, 180)
                game.add_ring(self.x + self.facing * 30, self.y - 55, 90, S.CYAN, 0.4, 2)
                game.audio.play("wave", 0.3)
            return False
        return super().hit(damage)

    def draw(self, screen):
        super().draw(screen)
        if not self.alive or self.shield_broken:
            return
        w, h = 46, 104
        layer = pygame.Surface((w + 20, h + 20), pygame.SRCALPHA)
        rect = pygame.Rect(10, 10, w, h)
        alpha = 55 if self.shield_hp >= self.shield_max else 30
        pygame.draw.ellipse(layer, (*S.CYAN, alpha), rect)
        pygame.draw.ellipse(layer, (*S.CYAN, 185), rect, 2)
        pygame.draw.ellipse(layer, (*S.WHITE, 60), rect.inflate(-10, -28), 1)
        for i in range(3):
            yy = rect.top + 18 + i * 32
            pygame.draw.line(layer, (*S.CYAN, 90), (rect.left + 8, yy), (rect.right - 8, yy), 1)
        screen.blit(layer, layer.get_rect(center=(int(self.x + self.facing * 34),
                                                  int(self.y - 62))))


class Sniper(GroundEnemy):
    kind = "sniper"
    sheet_path = "enemies/sniper_sheet.png"
    sprite_target_h = 100
    base_hp = S.SNIPER_HP
    move_speed = 70
    score_value = 260
    hitbox = (50, 72)
    emerge_color = S.MAGENTA

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fire_interval = 3.2
        self.fire_cd = random.uniform(1.4, 2.4)
        self.aim_duration = 1.05

    def _stand_ai(self, dt, game):
        self.face_target(game)
        if self.aim_timer > 0:
            self.aim_timer -= dt
            self.frame = 2
            if self.aim_timer <= 0:
                target = game.aim_target(self.muzzle_origin)
                self._fire_angle(self.muzzle_origin, target,
                                 self.game.enemy_bullet_speed * 2.15, spread=0.008)
                self.fire_cd = self.fire_interval
                game.particles.sparks(self.muzzle_origin[0], self.muzzle_origin[1], S.RED, 10)
                game.shake(0.08)
                game.audio.play("hit", 0.35)
        else:
            self.frame = int(self.anim_t * 4) % 2
            self.fire_cd -= dt
            if self.fire_cd <= 0:
                self.aim_timer = self.aim_duration

    def draw(self, screen):
        super().draw(screen)
        if not self.alive or self.aim_timer <= 0:
            return
        target = self.game.aim_target(self.muzzle_origin)
        ox, oy = self.muzzle_origin
        dist = math.hypot(target[0] - ox, target[1] - oy)
        if dist < 1:
            return
        dx, dy = (target[0] - ox) / dist, (target[1] - oy) / dist
        color = S.RED if self.aim_timer < 0.4 else S.ORANGE
        step = 0
        while step < min(dist, 900):
            if int(step / 16) % 2 == 0:
                pygame.draw.line(screen, color, (int(ox + dx * step), int(oy + dy * step)),
                                 (int(ox + dx * (step + 8)), int(oy + dy * (step + 8))), 1)
            step += 16
        pygame.draw.circle(screen, color, (int(ox), int(oy)), 4, 2)


class Guard(Enemy):
    kind = "guard"
    score_value = 340

    def __init__(self, assets, x, y, game, facing=-1, stop_x=None, move_dir=None,
                 state="advance"):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet("enemies/guard_sheet.png", 4, "soldier", 128)
        self.sprite_h = 128
        self.hp = self.max_hp = S.GUARD_HP
        self.rect_w, self.rect_h = 62, 104
        self.facing = facing
        self.move_dir = facing if move_dir is None else move_dir
        self.stop_x = float(stop_x) if stop_x is not None else None
        self.state = state
        self.windup = 0.0
        self.slash_cd = random.uniform(0.4, 1.0)
        self.move_speed = 150.0

    def _slash(self, game):
        sx = self.x + self.facing * 58
        sy = self.y - 58
        game.add_ring(sx, sy, 100, S.CYAN, 0.32, 3)
        game.particles.burst(sx, sy, S.CYAN, 16, 280, 0.35, 3.0, 60,
                             spread=(-0.9, 0.9), drag=2.2)
        game.shake(0.18)
        game.audio.play("hit", 0.4)
        for p in game.living_players():
            if abs(p.x - sx) < 98 and abs((p.y - 42) - sy) < 90:
                game._hurt_player(p)
                break

    def update(self, dt, game):
        super().update(dt, game)
        target = game.nearest_player(self.center)
        dx = target.x - self.x
        self.facing = 1 if dx > 0 else -1
        if self.windup > 0:
            self.windup -= dt
            self.frame = 2
            if self.windup <= 0:
                self._slash(game)
                self.slash_cd = 1.55
            return
        self.slash_cd = max(0.0, self.slash_cd - dt)
        if abs(dx) < 120 and self.slash_cd <= 0:
            self.windup = 0.5
            self.frame = 2
            self.aim_timer = max(self.aim_timer, 0.5)
            game.audio.play("alarm", 0.2)
            return
        if abs(dx) > 64:
            step = min(self.move_speed * dt, abs(dx) - 52)
            self.x += (1 if dx > 0 else -1) * step
            self.frame = int(self.anim_t * 8) % 2
        else:
            self.frame = 0
        if self.flash > 0.02 and len(self.frames) > 3:
            self.frame = 3

    def draw(self, screen):
        if not self.alive:
            return
        _shadow(screen, self.x, self.game.ground_y + 4, 66, 76)
        if self.windup > 0:
            sx = self.x + self.facing * 56
            sy = self.y - 58
            pygame.draw.circle(screen, S.CYAN, (int(sx), int(sy)), 46, 2)
            pygame.draw.line(screen, S.CYAN, (int(self.x), int(self.y - 64)),
                             (int(sx), int(sy)), 2)
        elif self.slash_cd <= 0:
            _telegraph(screen, (self.x, self.y - 64),
                       self.game.aim_target((self.x, self.y - 64)), S.CYAN)
        super().draw(screen)


class Bomber(Enemy):
    kind = "bomber"
    score_value = 280

    def __init__(self, assets, x, y, game, stop_x=None, facing=-1,
                 from_air=False, target_y=None):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet("enemies/bomber_sheet.png", 4, "drone", 82)
        self.sprite_h = 82
        self.hp = self.max_hp = S.BOMBER_HP
        self.rect_w, self.rect_h = 86, 42
        self.facing = facing
        self.entering = bool(from_air)
        if from_air:
            self.x = float(x)
            self.y = -80.0
            self.base_y = float(target_y if target_y is not None else game.height * 0.34)
            self.stop_x = float(x)
        else:
            self.base_y = float(y)
            self.stop_x = (stop_x if stop_x is not None
                           else random.uniform(game.width * 0.58, game.width * 0.9))
        self.t = random.uniform(0, math.tau)
        self.fire_cd = random.uniform(1.2, 2.2)
        self.fire_interval = 2.9
        self.bomb_target = (self.x, game.ground_y)

    @property
    def center(self):
        return self.x, self.y - self.rect_h * 0.6

    @property
    def muzzle_origin(self):
        return self.x, self.y + 14

    def _drop_bomb(self, game):
        target = game.nearest_player(self.center)
        lead = 0.9
        gx = max(40.0, min(game.width - 40.0, target.x + target.vx * 0.25))
        vx = (gx - self.x) / lead
        bomb = Bullet(self.x, self.y + 20, vx, 30.0, "enemy", 1, bomb=True)
        game.bullets.add(bomb)
        self.bomb_target = (gx, game.ground_y)
        game.shake(0.06)
        game.audio.play("hit", 0.2)

    def update(self, dt, game):
        super().update(dt, game)
        if self.entering:
            self.y += 720 * dt
            self.frame = 0
            if game.frame_count % 2 == 0:
                game.particles.trail(self.x, max(0, self.y - 20), S.ORANGE, 2.4)
            if self.y >= self.base_y:
                self.y = self.base_y
                self.entering = False
                self.fire_cd = max(self.fire_cd, 0.9)
                game.particles.sparks(self.x, self.y, S.ORANGE, 10)
            return
        self.face_target(game)
        self.t += dt
        target_y = self.base_y + math.sin(self.t * 1.8) * 10
        self.y += (target_y - self.y) * min(1.0, dt * 5)
        drift = self.stop_x - self.x
        if abs(drift) > 2:
            self.x += max(-64 * dt, min(64 * dt, drift))
        self.frame = int(self.t * 6) % 2
        if self.aim_timer > 0:
            self.aim_timer -= dt
            self.frame = 2
            if self.aim_timer <= 0:
                self._drop_bomb(game)
                self.fire_cd = self.fire_interval
        else:
            self.fire_cd -= dt
            if self.fire_cd <= 0:
                self.aim_timer = 0.55
                target = game.nearest_player(self.center)
                self.bomb_target = (target.x, game.ground_y)
        if self.flash > 0.02 and len(self.frames) > 3:
            self.frame = 3

    def draw(self, screen):
        if not self.alive:
            return
        if self.entering:
            pygame.draw.line(screen, (170, 90, 30), (int(self.x), 0),
                             (int(self.x), max(0, int(self.y) - 16)), 2)
        elif self.aim_timer > 0:
            gx, gy = self.bomb_target
            pulse = 12 + int(4 * math.sin(self.t * 18))
            pygame.draw.ellipse(screen, S.ORANGE,
                                (int(gx - 44), int(gy - 12), 88, 24), 2)
            pygame.draw.ellipse(screen, (255, 180, 80),
                                (int(gx - pulse), int(gy - pulse / 3),
                                 pulse * 2, max(6, pulse // 2)), 1)
            pygame.draw.line(screen, (200, 100, 40), (int(self.x), int(self.y + 16)),
                             (int(gx), int(gy - 12)), 1)
        super().draw(screen)


class Boss(Enemy):
    kind = "boss"
    score_value = 5000
    flash_add = (55, 28, 34)
    display_name = "铁幕"

    def __init__(self, assets, x, y, game):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet("enemies/boss_sheet.png", 4, "boss", 302)
        self.sprite_h = 302
        self.hp = self.max_hp = S.BOSS_HP
        self.rect_w, self.rect_h = 180, 236
        self.stop_x = game.width * 0.77
        self.state = "enter"
        self.state_t = 0.0
        self.attack_cd = 2.4
        self.burst_left = 0
        self.burst_delay = 0.0
        self.summoned = [False, False]
        self.frame = 0

    @property
    def enraged(self):
        return self.hp <= self.max_hp * 0.4

    @property
    def muzzle_origin(self):
        w = self.frames[0].get_width() if self.frames else 260
        ratio = w / 302.0
        return self.x - 128 * ratio, self.y - 166 * ratio

    def _spawn_summons(self):
        for i in range(2):
            game = self.game
            d = Drone(self.assets, game.width + 60 + i * 90, game.height * 0.42 + i * 60,
                      game, stop_x=game.width * 0.62 + i * 100)
            game.enemies.append(d)
            game.particles.sparks(d.x, d.y - 30, S.MAGENTA, 10)

    def update(self, dt, game):
        super().update(dt, game)
        if self.state == "enter":
            self.x -= 105 * dt
            self.frame = 0
            if self.x <= self.stop_x:
                self.x = self.stop_x
                self.state = "idle"
                self.attack_cd = 1.2
            return

        ratio = self.hp / max(1, self.max_hp)
        thresholds = (0.62, 0.32)
        for i, th in enumerate(thresholds):
            if ratio <= th and not self.summoned[i]:
                self.summoned[i] = True
                self._spawn_summons()
                game.show_banner("铁幕启动增援", "击落无人机！", 1.6, color=S.MAGENTA)
                game.audio.play("alarm", 0.6)
                break

        self.frame = 1 if self.state == "aim" else (2 if ratio < 0.4 else 0)

        if self.state == "idle":
            self.attack_cd -= dt
            if self.attack_cd <= 0:
                self.state = "aim"
                self.state_t = 0.95 if not self.enraged else 0.65
                game.audio.play("wave", 0.25)
        elif self.state == "aim":
            self.state_t -= dt
            if self.state_t <= 0:
                self.state = "burst"
                self.burst_left = 5 if self.enraged else 3
                self.burst_delay = 0.0
        elif self.state == "burst":
            self.burst_delay -= dt
            if self.burst_delay <= 0 and self.burst_left > 0:
                total = 5 if self.enraged else 3
                index = total - self.burst_left
                self.burst_left -= 1
                self.burst_delay = 0.13
                p = game.aim_target(self.muzzle_origin)
                ang = math.atan2(p[1] - self.muzzle_origin[1], p[0] - self.muzzle_origin[0])
                offset = (index - (total - 1) / 2.0) * 0.12
                game.bullets.add(Bullet(self.muzzle_origin[0], self.muzzle_origin[1],
                                        math.cos(ang + offset) * self.game.enemy_bullet_speed * 1.15,
                                        math.sin(ang + offset) * self.game.enemy_bullet_speed * 1.15,
                                        "enemy", 1))
                game.particles.sparks(self.muzzle_origin[0], self.muzzle_origin[1], S.ORANGE, 5)
                game.shake(0.16)
            if self.burst_left <= 0 and self.burst_delay <= 0:
                self.state = "idle"
                self.attack_cd = 1.15 if self.enraged else 1.9

    def draw(self, screen):
        if not self.alive:
            return
        if self.state == "aim":
            _telegraph(screen, self.muzzle_origin, self.game.aim_target(self.muzzle_origin),
                       (255, 120, 60))
        super().draw(screen)

class BossArbiter(Enemy):
    """终局 BOSS：一阶段磁暴机兵，半血后转为悬浮裁决核心。"""
    kind = "boss"
    score_value = 7200
    flash_add = (55, 28, 34)

    def __init__(self, assets, x, y, game):
        super().__init__(assets, x, y, game)
        self.frames = assets.sheet("enemies/boss_arbiter_sheet.png", 4, "boss", 302)
        self.core_frames = assets.sheet("enemies/boss_core_sheet.png", 4, "boss", 302)
        self.sprite_h = 302
        self.hp = self.max_hp = S.ARBITER_HP
        self.rect_w, self.rect_h = 190, 238
        self.stop_x = game.width * 0.77
        self.state = "enter"
        self.state_t = 0.0
        self.attack_cd = 1.8
        self.phase = 1
        self.radial_next = False
        self.summoned = [False, False]
        self.frame = 0

    @property
    def display_name(self):
        return "裁决核心" if self.phase == 2 else "磁暴裁决者"

    @property
    def enraged(self):
        return self.hp <= self.max_hp * 0.3

    @property
    def muzzle_origin(self):
        if self.phase == 2:
            return self.x, self.y - 112
        w = self.frames[0].get_width() if self.frames else 300
        ratio = w / 302.0
        return self.x - 118 * ratio, self.y - 158 * ratio

    def _to_core(self, game):
        self.phase = 2
        self.frames = self.core_frames
        self.state = "shift"
        self.state_t = 1.4
        self.attack_cd = 1.1
        self.frame = 1
        game.show_banner("裁决核心解放", "磁暴模式 · 注意环形弹幕", 2.2, color=S.ORANGE)
        game.particles.explosion(self.x, self.y - 120, 1.2, big=True)
        game.particles.burst(self.x, self.y - 120, S.CYAN, 26, 380, 0.8, 3.4, 60,
                             spread=(0, math.tau))
        game.add_ring(self.x, self.y - 120, 180, S.CYAN, 0.6, 4)
        game.shake(0.65)
        game.audio.play("alarm", 0.7)

    def _spawn_summons(self, game):
        for i in range(2):
            d = Drone(self.assets, game.width + 60 + i * 90,
                      game.height * 0.40 + i * 60, game,
                      stop_x=game.width * 0.60 + i * 100)
            game.enemies.append(d)
            game.particles.sparks(d.x, d.y - 30, S.MAGENTA, 10)

    def _volley(self, game, count):
        target = game.aim_target(self.muzzle_origin)
        speed = self.game.enemy_bullet_speed * (1.18 if self.phase == 2 else 1.10)
        ox, oy = self.muzzle_origin
        base = math.atan2(target[1] - oy, target[0] - ox)
        for i in range(count):
            angle = base + (i - (count - 1) / 2.0) * 0.11
            game.bullets.add(Bullet(ox, oy, math.cos(angle) * speed,
                                    math.sin(angle) * speed, "enemy", 1))
        game.particles.sparks(ox, oy, S.ORANGE, 6)
        game.shake(0.12)

    def _radial(self, game, count=14):
        speed = self.game.enemy_bullet_speed * 0.82
        for i in range(count):
            angle = i * math.tau / count + random.uniform(-0.04, 0.04)
            game.bullets.add(Bullet(self.x, self.y - 112,
                                    math.cos(angle) * speed, math.sin(angle) * speed,
                                    "enemy", 1))
        game.particles.burst(self.x, self.y - 112, S.MAGENTA, 22, 300, 0.7, 3.0, 30,
                             spread=(0, math.tau))
        game.add_ring(self.x, self.y - 112, 120, S.MAGENTA, 0.45, 3)
        game.shake(0.28)
        game.audio.play("hit", 0.35)

    def update(self, dt, game):
        super().update(dt, game)
        if self.state == "enter":
            self.x -= 105 * dt
            self.frame = 0
            if self.x <= self.stop_x:
                self.x = self.stop_x
                self.state = "idle"
                self.attack_cd = 1.2
            return

        if self.phase == 1 and self.hp <= self.max_hp * 0.5:
            self._to_core(game)
            return

        if self.phase == 2:
            target_y = game.ground_y - 82
            self.y += (target_y - self.y) * min(1.0, dt * 3.2)

        ratio = self.hp / max(1, self.max_hp)
        for i, threshold in enumerate((0.68, 0.4)):
            if ratio <= threshold and not self.summoned[i]:
                self.summoned[i] = True
                self._spawn_summons(game)
                game.show_banner("裁决者召唤增援", "击落无人机！", 1.5, color=S.MAGENTA)
                game.audio.play("alarm", 0.55)
                break

        if self.flash > 0.02 and len(self.frames) > 2:
            self.frame = 2
        elif self.state in ("aim", "shift"):
            self.frame = 1
        elif self.phase == 2 and self.enraged:
            self.frame = 3
        else:
            self.frame = 0

        if self.state == "idle":
            self.attack_cd -= dt
            if self.attack_cd <= 0:
                if self.phase == 2 and self.radial_next:
                    self.state = "radial"
                    self.state_t = 0.7
                else:
                    self.state = "aim"
                    self.state_t = 0.72 if self.phase == 1 else 0.58
                game.audio.play("wave", 0.22)
        elif self.state == "aim":
            self.state_t -= dt
            if self.state_t <= 0:
                self._volley(game, 3 if self.phase == 1 else 5)
                self.state = "idle"
                self.attack_cd = 1.5 if self.phase == 2 else 2.0
                self.radial_next = True
        elif self.state == "radial":
            self.state_t -= dt
            if self.state_t <= 0:
                self._radial(game)
                self.state = "idle"
                self.attack_cd = 1.8
                self.radial_next = False
        elif self.state == "shift":
            self.state_t -= dt
            if self.state_t <= 0:
                self.state = "idle"
                self.attack_cd = 0.9

    def draw(self, screen):
        if not self.alive:
            return
        if self.state == "aim":
            _telegraph(screen, self.muzzle_origin,
                       self.game.aim_target(self.muzzle_origin), (255, 150, 60))
        elif self.state == "radial":
            r = int(58 + 12 * math.sin(self.game.play_time * 14))
            pygame.draw.circle(screen, S.MAGENTA,
                               (int(self.x), int(self.y - 112)), r, 2)
        super().draw(screen)
