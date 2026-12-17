# -*- coding: utf-8 -*-
"""自动演示/性能测试用的简单 AI 驾驶员。"""
import random

from . import settings as S
from .controls import Intent


class AutoPilot:
    def __init__(self, game):
        self.game = game
        self.jump_timer = 2.0
        self.skill_timer = 2.5
        self.last_hp = game.player.hp

    def update(self, dt):
        game = self.game
        p = game.player
        intent = Intent(move=0, jump=False, shoot=True)

        if game.portal:
            dx = game.portal["x"] - p.x
            intent.move = 1 if dx > 8 else (-1 if dx < -8 else 0)
            intent.shoot = False
            return intent

        pickup = self._nearest_needed_pickup(p)
        if pickup is not None:
            dx = pickup.x - p.x
            if dx > 8:
                intent.move = 1
            elif dx < -8:
                intent.move = -1
        else:
            # 优先面向最近的敌人，后方来敌时先转身再开火。
            target = None
            best = 1e9
            for e in game.enemies:
                if not e.alive:
                    continue
                d = abs(e.x - p.x)
                if d < best:
                    best = d
                    target = e
            if target is not None:
                dx = target.x - p.x
                if dx > 25:
                    intent.move = 1
                elif dx < -25:
                    intent.move = -1
            else:
                home = game.width * 0.28
                if p.x < home - 40:
                    intent.move = 1
                elif p.x > home + 40:
                    intent.move = -1

        self.jump_timer -= dt
        danger = False
        for b in game.bullets:
            if b.owner != "enemy":
                continue
            dx = p.x - b.x
            approaching = dx * b.vx > 0
            if 0 < abs(dx) < 250 and abs(b.y - p.center[1]) < 90 and approaching:
                danger = True
                break
        if danger and p.on_ground:
            intent.jump = True
            self.jump_timer = random.uniform(1.8, 3.2)
        elif self.jump_timer <= 0 and p.on_ground:
            # 定时跳起来用辅助瞄准清理空中的无人机
            intent.jump = True
            self.jump_timer = random.uniform(2.6, 4.2)
        if p.hp < self.last_hp:
            self.last_hp = p.hp

        self.skill_timer -= dt
        if self.skill_timer <= 0:
            near = any(e.alive and abs(e.x - p.x) < 260 for e in game.enemies)
            if near and p.try_nova():
                self.skill_timer = 3.6
            elif p.hp < p.max_hp and p.try_shield():
                self.skill_timer = 3.0
            elif danger and p.try_dash():
                self.skill_timer = 2.5
        return intent

    def _nearest_needed_pickup(self, p):
        kinds = set()
        if p.ammo <= 30:
            kinds.add("ammo")
        if p.hp < p.max_hp:
            kinds.add("repair")
        if not kinds:
            return None
        best = None
        best_dist = 420.0
        for item in self.game.pickups:
            if not item.alive or item.kind not in kinds:
                continue
            dist = abs(item.x - p.x)
            if dist < best_dist:
                best = item
                best_dist = dist
        return best