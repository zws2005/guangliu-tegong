# -*- coding: utf-8 -*-
"""无摄像头时的合成测试视频源（用于自动截图、回归测试与演示回放）。

它只负责产生 BGR 帧，所有检测、阈值和事件仍由 MotionAnalyzer 真实计算，
因此可以端到端验证视觉链路；预览画面会明确标注 SYNTHETIC。
"""
import math

import cv2
import numpy as np


def _smoothstep(a, b, x):
    if b == a:
        return 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class SyntheticCamera:
    def __init__(self, width=640, height=480, fps=30.0):
        self.w, self.h = width, height
        self.fps = fps
        self.t = 0.0
        self.rng = np.random.default_rng(2026)
        self._bg = self._make_background()

    def _make_background(self):
        frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        frame[:] = (22, 18, 28)
        # 静态“房间”：窗户、桌子、植物
        cv2.rectangle(frame, (36, 54), (228, 232), (55, 38, 40), -1)
        cv2.rectangle(frame, (44, 62), (220, 224), (40, 58, 78), -1)
        cv2.line(frame, (132, 62), (132, 224), (22, 30, 44), 4)
        cv2.line(frame, (44, 142), (220, 142), (22, 30, 44), 4)
        cv2.rectangle(frame, (0, 388), (640, 480), (30, 27, 34), -1)
        cv2.rectangle(frame, (480, 300), (570, 392), (30, 40, 48), -1)
        cv2.ellipse(frame, (525, 290), (46, 28), 0, 0, 360, (46, 76, 56), -1)
        cv2.rectangle(frame, (500, 330), (552, 392), (36, 44, 50), -1)
        for x in range(20, 620, 74):
            cv2.line(frame, (x, 460), (x + 32, 460), (44, 40, 48), 2)
        return frame

    def _person(self, t):
        cycle = t % 12.0
        # 横向位移：左右移动 + 回到中间
        if cycle < 1.5:
            cx = 320
        elif cycle < 2.6:
            cx = 320 - 135 * _smoothstep(1.5, 2.6, cycle)
        elif cycle < 3.4:
            cx = 185
        elif cycle < 4.6:
            cx = 185 + 275 * _smoothstep(3.4, 4.6, cycle)
        elif cycle < 5.5:
            cx = 460
        elif cycle < 6.4:
            cx = 460 - 140 * _smoothstep(5.5, 6.4, cycle)
        else:
            cx = 320
        base_y = 438
        dy = 0.0
        # 8.9 ~ 9.6s 做一次快速向上跳
        if 8.9 <= cycle < 9.6:
            k = (cycle - 8.9) / 0.7
            dy = -72 * math.sin(math.pi * k)
        # 挥手动作
        wave = 0.0
        if 6.3 <= cycle < 8.6:
            wave = math.sin((cycle - 6.3) * 16.0) * 0.9
        head = (int(cx), int(base_y - 188 + dy))
        shoulder = (int(cx), int(base_y - 140 + dy))
        hip = (int(cx), int(base_y - 82 + dy))
        return cx, dy, wave, head, shoulder, hip

    def read(self):
        frame = self._bg.copy()
        cx, dy, wave, head, shoulder, hip = self._person(self.t)
        body = (168, 158, 148)
        body_hi = (205, 198, 188)
        pants = (96, 88, 100)
        # 腿
        cv2.line(frame, hip, (int(cx - 22), 438), pants, 20)
        cv2.line(frame, hip, (int(cx + 22), 438), pants, 20)
        # 躯干
        cv2.ellipse(frame, (int(cx), int(shoulder[1] + 34)), (42, 62), 0, 0, 360, body, -1)
        cv2.ellipse(frame, (int(cx + 8), int(shoulder[1] + 30)), (20, 50), 0, 0, 360, body_hi, -1)
        # 左臂
        cv2.line(frame, shoulder, (int(cx - 46), int(shoulder[1] + 62 + math.sin(self.t * 2) * 4)),
                 body, 17)
        # 右臂：挥手
        ang = -1.05 + wave
        hand = (int(cx + 56 + math.cos(ang) * 34), int(shoulder[1] + 26 + math.sin(ang) * 46))
        cv2.line(frame, shoulder, (int(cx + 42), int(shoulder[1] + 32)), body, 17)
        cv2.line(frame, (int(cx + 42), int(shoulder[1] + 32)), hand, body, 15)
        cv2.circle(frame, hand, 10, body_hi, -1)
        # 头
        cv2.circle(frame, head, 34, (196, 190, 182), -1)
        cv2.circle(frame, (head[0] - 6, head[1] - 4), 15, (214, 208, 200), -1)
        # 摄像头噪声
        noise = self.rng.normal(0, 2.0, frame.shape).astype(np.int16)
        frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        self.t += 1.0 / self.fps
        return True, frame

    def release(self):
        pass