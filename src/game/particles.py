# -*- coding: utf-8 -*-
"""粒子、飘字与战斗特效。"""
import math
import random

import pygame

from . import settings as S


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color", "gravity", "drag")

    def __init__(self, x, y, vx, vy, life, size, color, gravity=500.0, drag=0.0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = life
        self.size = size
        self.color = color
        self.gravity = gravity
        self.drag = drag


class FloatingText:
    __slots__ = ("x", "y", "text", "color", "life", "max_life", "vy", "scale")

    def __init__(self, x, y, text, color, life=0.9, scale=1.0):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.life = self.max_life = life
        self.vy = -55.0
        self.scale = scale


class ParticleSystem:
    def __init__(self, width, height, max_particles=420):
        self.width, self.height = width, height
        self.particles = []
        self.texts = []
        self.max_particles = max_particles

    def clear(self):
        self.particles.clear()
        self.texts.clear()

    def burst(self, x, y, color, count=14, speed=280.0, life=0.6, size=3.5,
              gravity=520.0, spread=None, drag=1.5):
        if len(self.particles) > self.max_particles:
            return
        for _ in range(count):
            a = random.uniform(0, math.tau) if spread is None else random.uniform(*spread)
            v = random.uniform(speed * 0.25, speed)
            self.particles.append(Particle(
                x, y, math.cos(a) * v, math.sin(a) * v,
                random.uniform(life * 0.55, life), random.uniform(size * 0.5, size),
                color, gravity, drag,
            ))

    def explosion(self, x, y, scale=1.0, big=False):
        self.burst(x, y, S.WHITE, int(8 * scale) + 2, 420 * scale, 0.28, 4.5 * scale, 120, drag=2)
        self.burst(x, y, S.ORANGE, int(14 * scale) + 3, 330 * scale, 0.65, 5 * scale, 400, drag=1.2)
        self.burst(x, y, S.RED, int(10 * scale), 250 * scale, 0.8, 5.5 * scale, 300, drag=1)
        if big:
            self.burst(x, y, (70, 70, 78), 20, 180 * scale, 1.4, 9 * scale, -40, drag=0.8)
            for i in range(4):
                ox = random.uniform(-50, 50) * scale
                oy = random.uniform(-30, 20) * scale
                self.texts.append(FloatingText(x + ox, y + oy, "BOOM", S.ORANGE, 0.8, 1.3))

    def sparks(self, x, y, color=S.CYAN, count=6):
        self.burst(x, y, color, count, 230, 0.3, 2.4, 600, drag=3)

    def trail(self, x, y, color, size=2.0):
        self.particles.append(Particle(x, y, random.uniform(-20, 20), random.uniform(-30, 30),
                                       0.25, size, color, 0, 2))

    def text(self, x, y, text, color=S.WHITE, life=0.9, scale=1.0):
        self.texts.append(FloatingText(x, y, str(text), color, life, scale))

    def update(self, dt):
        alive = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vy += p.gravity * dt
            if p.drag:
                damp = max(0.0, 1.0 - p.drag * dt)
                p.vx *= damp
                if p.gravity == 0:
                    p.vy *= damp
            p.x += p.vx * dt
            p.y += p.vy * dt
            alive.append(p)
        self.particles = alive[-self.max_particles:]

        alive_texts = []
        for t in self.texts:
            t.life -= dt
            if t.life <= 0:
                continue
            t.y += t.vy * dt
            t.vy *= max(0.0, 1.0 - 2.5 * dt)
            alive_texts.append(t)
        self.texts = alive_texts

    def draw(self, surface, font):
        for p in self.particles:
            k = max(0.0, p.life / p.max_life)
            radius = max(1, int(p.size * (0.35 + 0.65 * k)))
            color = p.color
            if k < 0.5:
                color = tuple(int(c * (0.4 + k * 1.2)) for c in color)
            pygame.draw.circle(surface, color, (int(p.x), int(p.y)), radius)
        for t in self.texts:
            k = max(0.0, t.life / t.max_life)
            alpha = int(255 * min(1.0, k * 2.2))
            size = max(10, int(20 * t.scale * (0.85 + 0.15 * k)))
            f = font(size, bold=True)
            img = f.render(t.text, True, t.color)
            img.set_alpha(alpha)
            shadow = f.render(t.text, True, S.DARK)
            shadow.set_alpha(alpha)
            surface.blit(shadow, (int(t.x) - img.get_width() // 2 + 2, int(t.y) - img.get_height() // 2 + 2))
            surface.blit(img, (int(t.x) - img.get_width() // 2, int(t.y) - img.get_height() // 2))