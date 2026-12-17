# -*- coding: utf-8 -*-
"""子弹：玩家能量弹与敌方能量球共用同一套运动/碰撞逻辑。"""
import math

import pygame

from . import settings as S


class Bullet:
    def __init__(self, x, y, vx, vy, owner="player", damage=1, color=S.CYAN, shooter=0,
                 bomb=False):
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = float(vx), float(vy)
        self.owner = owner
        self.damage = damage
        self.color = color
        self.shooter = shooter
        self.bomb = bool(bomb)
        self.alive = True
        self.trail_timer = 0.0
        self.age = 0.0

    def rect(self):
        if self.owner == "player":
            return pygame.Rect(int(self.x) - 8, int(self.y) - 5, 16, 10)
        if self.bomb:
            return pygame.Rect(int(self.x) - 9, int(self.y) - 9, 18, 18)
        return pygame.Rect(int(self.x) - 6, int(self.y) - 6, 12, 12)

    def detonate(self, game, damage_players=True):
        if not self.alive:
            return
        self.alive = False
        game.particles.explosion(self.x, min(self.y, game.ground_y - 10), 0.75)
        game.add_ring(self.x, game.ground_y - 4, 104, S.ORANGE, 0.36, 2)
        game.particles.burst(self.x, game.ground_y - 6, S.ORANGE, 18, 260, 0.5, 3.0, 240,
                             spread=(math.pi, math.tau))
        game.shake(0.24)
        game.audio.play("explosion", 0.42)
        if not damage_players:
            return
        for p in game.living_players():
            if abs(p.x - self.x) < 95 and p.y > game.ground_y - 130:
                game._hurt_player(p)
                break

    def update(self, dt, game):
        self.age += dt
        if self.bomb:
            self.vy += 640 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.trail_timer -= dt
        if self.trail_timer <= 0:
            self.trail_timer = 0.03 if self.owner == "player" else 0.05
            if self.owner == "player":
                game.particles.trail(self.x - self.vx * 0.012, self.y - self.vy * 0.012, self.color, 1.6)
            else:
                game.particles.trail(self.x - self.vx * 0.02, self.y - self.vy * 0.02,
                                     S.ORANGE if self.bomb else S.MAGENTA, 2.2)
        if self.bomb and self.y >= game.ground_y - 6:
            self.detonate(game)
            return
        margin = 80
        if self.x < -margin or self.x > game.width + margin or self.y < -margin or self.y > game.height + margin:
            self.alive = False

    def draw(self, screen, assets):
        if not self.alive:
            return
        cx, cy = int(self.x), int(self.y)
        if self.bomb:
            pygame.draw.circle(screen, (40, 24, 12), (cx, cy), 10)
            pygame.draw.circle(screen, (255, 150, 50), (cx, cy), 8)
            pygame.draw.circle(screen, S.WHITE, (cx - 2, cy - 2), 3)
            pygame.draw.line(screen, S.ORANGE, (cx + 5, cy - 8), (cx + 10, cy - 14), 2)
            pygame.draw.circle(screen, (255, 220, 120), (cx + 11, cy - 15), 2)
            return
        if self.owner == "player":
            angle = -math.degrees(math.atan2(self.vy, self.vx))
            img = assets.bullet_player
            if img:
                rotated = pygame.transform.rotate(img, angle)
                if self.color != S.CYAN:
                    glow = pygame.Surface((34, 34), pygame.SRCALPHA)
                    for rad, a in ((15, 18), (10, 34), (6, 70)):
                        pygame.draw.circle(glow, (*self.color, a), (17, 17), rad)
                    screen.blit(glow, (cx - 17, cy - 17))
                screen.blit(rotated, rotated.get_rect(center=(cx, cy)))
            else:
                pygame.draw.rect(screen, self.color, (cx - 9, cy - 2, 18, 5), border_radius=2)
            pygame.draw.circle(screen, self.color, (cx, cy), 6, 1)
        else:
            img = assets.bullet_enemy
            pulse = 1.0 + 0.10 * math.sin(self.age * 18)
            if img:
                w, h = img.get_size()
                img2 = pygame.transform.smoothscale(img, (max(8, int(w * pulse)), max(8, int(h * pulse))))
                screen.blit(img2, img2.get_rect(center=(cx, cy)))
            else:
                pygame.draw.circle(screen, S.MAGENTA, (cx, cy), 7)


class BulletPool:
    def __init__(self):
        self.items = []

    def add(self, bullet):
        self.items.append(bullet)

    def update(self, dt, game):
        for b in self.items:
            b.update(dt, game)
        self.items = [b for b in self.items if b.alive]

    def draw(self, screen, assets):
        for b in self.items:
            b.draw(screen, assets)

    def clear(self):
        self.items.clear()

    def __iter__(self):
        return iter(self.items)

    def __len__(self):
        return len(self.items)