# -*- coding: utf-8 -*-
"""补给道具：由敌人概率掉落，落地后上下浮动。"""
import math

import pygame

from . import placeholder_art as ph
from . import settings as S


class Pickup:
    def __init__(self, x, y, assets, kind="repair"):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = -260.0
        self.assets = assets
        self.kind = kind
        self.alive = True
        self.age = 0.0
        self.life = 12.0
        self.on_ground = False
        self.ground_y = S.GROUND_Y
        self.img = (assets.single("ui/heart.png", 30, ph.heart_icon)
                    if kind == "repair" else None)

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 16), int(self.y - 16), 32, 32)

    def update(self, dt, game):
        self.age += dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return
        self.ground_y = game.ground_y
        if not self.on_ground:
            self.vy += 1100 * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y >= self.ground_y:
                self.y = self.ground_y
                self.vy = 0
                self.on_ground = True
                game.particles.sparks(self.x, self.y, S.CYAN, 4)

    def _draw_ammo(self, screen, y):
        if not self.on_ground:
            glow = pygame.Surface((44, 44), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*S.ORANGE, 32), (22, 22), 20)
            screen.blit(glow, (int(self.x - 22), int(y - 22)))
        crate = pygame.Surface((36, 26), pygame.SRCALPHA)
        pygame.draw.rect(crate, (8, 16, 26, 238), (0, 2, 36, 22), border_radius=4)
        pygame.draw.rect(crate, (*S.ORANGE, 230), (0, 2, 36, 22), 2, border_radius=4)
        for i in range(3):
            bx = 6 + i * 9
            pygame.draw.rect(crate, (255, 214, 90), (bx, 7, 4, 9))
            pygame.draw.polygon(crate, (255, 242, 190),
                                [(bx, 7), (bx + 4, 7), (bx + 2, 3)])
        pygame.draw.line(crate, (255, 170, 60), (4, 19), (32, 19), 1)
        screen.blit(crate, (int(self.x - 18), int(y - 12)))

    def draw(self, screen):
        if not self.alive:
            return
        if self.life < 3.0 and int(self.life * 8) % 2 == 0:
            return
        bob = math.sin(self.age * 4.0) * 4 if self.on_ground else 0
        y = self.y - 18 + bob
        if self.kind == "ammo":
            self._draw_ammo(screen, y)
            return
        if not self.on_ground:
            glow = pygame.Surface((44, 44), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*S.CYAN, 30), (22, 22), 20)
            screen.blit(glow, (int(self.x - 22), int(y - 22)))
        if self.img:
            screen.blit(self.img, self.img.get_rect(center=(int(self.x), int(y))))
        else:
            pygame.draw.circle(screen, S.CYAN, (int(self.x), int(y)), 14, 3)
        pygame.draw.circle(screen, S.CYAN, (int(self.x), int(y)), 18, 1)
