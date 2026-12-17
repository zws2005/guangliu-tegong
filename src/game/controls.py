# -*- coding: utf-8 -*-
"""一帧输入的统一描述，键盘、视觉、自动演示都归一到 Intent。"""
from dataclasses import dataclass


@dataclass
class Intent:
    move: int = 0          # -1 / 0 / 1
    jump: bool = False     # 仅在按下的那一帧为 True
    shoot: bool = False    # 按住为 True

    def clear(self):
        self.move = 0
        self.jump = False
        self.shoot = False


# 技能为事件触发，不进入按住型 Intent；键位集中定义，HUD 与 README 均引用同一份说明。
P1_KEYS = {"move": "A / D（前 / 后）", "jump": "SPACE（+方向 前/后跳）",
           "shoot": "J", "dash": "K", "nova": "L", "shield": "I"}
P2_KEYS = {"move": "← / →（前 / 后）", "jump": "↑（+方向 前/后跳）",
           "shoot": "1", "dash": "2", "nova": "3", "shield": "4"}