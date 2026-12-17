# -*- coding: utf-8 -*-
"""运动视觉分析器。

视觉链路（全部 CPU 实时计算）：
    缩放/镜像 → 灰度 → KNN 背景差分 + 相邻帧差 → 形态学 →
    最大运动连通域（质心、面积） → 稀疏 LK 光流（运动区域内角点） →
    阈值/滞回 → move / jump / shoot 事件
"""
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from game import settings as S


@dataclass
class AnalyzeResult:
    active: bool = False
    move: int = 0
    jump: bool = False
    shoot: bool = False
    energy: float = 0.0
    centroid: tuple = (0.5, 0.5)
    bbox: tuple = None
    flow_dx: float = 0.0
    flow_dy: float = 0.0
    points: int = 0
    warmup: bool = True
    preview: np.ndarray = None
    move_label: str = "CENTER"


class MotionAnalyzer:
    def __init__(self, width=None, height=None, mirror=True, source_label="CAM 0",
                 warmup_frames=20):
        self.width = width or S.VISION_W
        self.height = height or S.VISION_H
        self.mirror = mirror
        self.source_label = source_label
        self.warmup_frames = warmup_frames

        self.bg = cv2.createBackgroundSubtractorKNN(history=60, dist2Threshold=400,
                                                    detectShadows=False)
        self.k3 = np.ones((3, 3), np.uint8)
        self.k5 = np.ones((5, 5), np.uint8)
        self.k7 = np.ones((7, 7), np.uint8)
        self.k9 = np.ones((9, 9), np.uint8)

        self.prev_gray = None
        self.prev_mask = None
        self.ema_x = 0.5
        self.ema_y = 0.5
        self.was_active = False
        self.move_state = 0
        self.flow_dir = 0
        self.flow_dir_frames = 0
        self.pos_dir = 0
        self.pos_frames = 0
        self.shoot_on = False
        self.jump_cd = 0.0
        self.frame_count = 0
        self.last_time = None
        self.frame_ms = 0.0
        self.flow_dx = 0.0
        self.flow_dy = 0.0
        self.points = 0
        self.up_ratio = 0.0
        self._arrows = []

    def reset(self):
        self.bg = cv2.createBackgroundSubtractorKNN(history=60, dist2Threshold=400,
                                                    detectShadows=False)
        self.prev_gray = None
        self.prev_mask = None
        self.ema_x = self.ema_y = 0.5
        self.was_active = False
        self.move_state = 0
        self.flow_dir = 0
        self.flow_dir_frames = 0
        self.pos_dir = 0
        self.pos_frames = 0
        self.shoot_on = False
        self.jump_cd = 0.0
        self.frame_count = 0
        self.last_time = None

    def _flow(self, prev_gray, gray, mask):
        self.flow_dx = self.flow_dy = 0.0
        self.points = 0
        self.up_ratio = 0.0
        self._arrows = []
        if prev_gray is None or gray is None:
            return
        feat_mask = cv2.dilate(mask, self.k9, iterations=1) if mask is not None else None
        p0 = None
        if feat_mask is not None and cv2.countNonZero(feat_mask) > 80:
            p0 = cv2.goodFeaturesToTrack(prev_gray, maxCorners=70, qualityLevel=0.01,
                                         minDistance=7, mask=feat_mask, blockSize=7)
        if p0 is None:
            p0 = cv2.goodFeaturesToTrack(prev_gray, maxCorners=50, qualityLevel=0.02,
                                         minDistance=9, blockSize=7)
        if p0 is None or len(p0) < 3:
            return
        lk_params = dict(winSize=(15, 15), maxLevel=2,
                         criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03))
        p1, st, err = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None, **lk_params)
        if p1 is None or st is None:
            return
        p0r = p0.reshape(-1, 2)
        p1r = p1.reshape(-1, 2)
        ok = (st.reshape(-1) == 1)
        if err is not None:
            ok &= (err.reshape(-1) < 30)
        delta = p1r - p0r
        ok &= (np.linalg.norm(delta, axis=1) < 36)
        if not np.any(ok):
            return
        d = delta[ok]
        self.points = int(len(d))
        self.flow_dx = float(np.median(d[:, 0]))
        self.flow_dy = float(np.median(d[:, 1]))
        self.up_ratio = float(np.mean(d[:, 1] < -1.0))
        picked = np.where(ok)[0]
        self._arrows = [(int(p1r[i, 0]), int(p1r[i, 1]), float(delta[i, 0]), float(delta[i, 1]))
                        for i in picked[:22]]

    def process(self, frame_bgr):
        t0 = time.perf_counter()
        now = t0
        dt = 0.033 if self.last_time is None else min(0.2, max(0.005, now - self.last_time))
        self.last_time = now
        self.frame_count += 1
        warmup = self.frame_count <= self.warmup_frames

        frame = cv2.resize(frame_bgr, (self.width, self.height), interpolation=cv2.INTER_AREA)
        if self.mirror:
            frame = cv2.flip(frame, 1)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)

        fg = self.bg.apply(gray, learningRate=0.025)
        if self.prev_gray is not None:
            diff = cv2.absdiff(self.prev_gray, gray)
            _, diff = cv2.threshold(diff, S.VISION_DIFF_THRESHOLD, 255, cv2.THRESH_BINARY)
            mask = cv2.bitwise_or(fg, diff)
        else:
            mask = fg
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.k3)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.k7)
        mask = cv2.dilate(mask, self.k5, iterations=2)
        mask = cv2.medianBlur(mask, 5)

        energy = cv2.countNonZero(mask) / float(self.width * self.height)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        largest = max(contours, key=cv2.contourArea, default=None)
        active = largest is not None and cv2.contourArea(largest) >= S.VISION_MIN_AREA
        bbox = None
        centroid = (self.ema_x, self.ema_y)
        if active:
            x, y, w, h = cv2.boundingRect(largest)
            bbox = (x, y, w, h)
            m = cv2.moments(largest)
            if m["m00"] > 1:
                cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
            else:
                cx, cy = x + w / 2, y + h / 2
            centroid = (cx / self.width, cy / self.height)

        prev_y = self.ema_y
        if active:
            alpha = 0.38
            if not self.was_active:
                self.ema_x, self.ema_y = centroid
                prev_y = self.ema_y
            else:
                self.ema_x += alpha * (centroid[0] - self.ema_x)
                self.ema_y += alpha * (centroid[1] - self.ema_y)
        self.was_active = active
        self._flow(self.prev_gray, gray, mask if active else None)

        move_flow = 0
        if active and not warmup and self.points >= 5:
            if self.flow_dx >= S.VISION_MOVE_FLOW_DX:
                move_flow = 1
            elif self.flow_dx <= -S.VISION_MOVE_FLOW_DX:
                move_flow = -1
        if move_flow and move_flow == self.flow_dir:
            self.flow_dir_frames += 1
        else:
            self.flow_dir = move_flow
            self.flow_dir_frames = 1 if move_flow else 0

        jump = False
        if not warmup and active:
            raw_x = self.ema_x
            if self.flow_dir_frames >= S.VISION_MOVE_FLOW_FRAMES:
                self.move_state = self.flow_dir
            elif self.move_state == 0:
                desired = 0
                if raw_x < S.VISION_MOVE_LEFT:
                    desired = -1
                elif raw_x > S.VISION_MOVE_RIGHT:
                    desired = 1
                if desired and desired == self.pos_dir:
                    self.pos_frames += 1
                else:
                    self.pos_dir = desired
                    self.pos_frames = 1 if desired else 0
                if (desired and self.pos_frames >= 2
                        and not (move_flow and move_flow != desired)):
                    self.move_state = desired
            elif self.move_state < 0 and raw_x > S.VISION_MOVE_LEFT + 0.07:
                self.move_state = 0
            elif self.move_state > 0 and raw_x < S.VISION_MOVE_RIGHT - 0.07:
                self.move_state = 0

            self.jump_cd = max(0.0, self.jump_cd - dt)
            up_speed = (prev_y - self.ema_y) * self.height  # 向上为正，单位：像素/处理帧
            flow_ok = (self.points < 5) or (self.flow_dy < S.VISION_JUMP_FLOW_DY)
            if (self.jump_cd <= 0 and up_speed > S.VISION_JUMP_CENTROID_DY
                    and flow_ok and energy > 0.015):
                jump = True
                self.jump_cd = S.VISION_JUMP_COOLDOWN
                self.shoot_on = True

            if energy > S.VISION_ENERGY_SHOOT_ON:
                self.shoot_on = True
            elif energy < S.VISION_ENERGY_SHOOT_OFF:
                self.shoot_on = False
        else:
            self.jump_cd = max(0.0, self.jump_cd - dt)
            self.move_state = 0
            self.flow_dir = 0
            self.flow_dir_frames = 0
            self.pos_dir = 0
            self.pos_frames = 0
            self.shoot_on = False

        result = AnalyzeResult(
            active=active,
            move=self.move_state if active and not warmup else 0,
            jump=jump,
            shoot=self.shoot_on and active and not warmup,
            energy=energy,
            centroid=(self.ema_x, self.ema_y),
            bbox=bbox,
            flow_dx=self.flow_dx,
            flow_dy=self.flow_dy,
            points=self.points,
            warmup=warmup,
            move_label={-1: "LEFT", 0: "CENTER", 1: "RIGHT"}[self.move_state],
        )
        result.preview = self._preview(frame, mask, result)
        self.prev_gray = gray
        self.prev_mask = mask
        self.frame_ms = (time.perf_counter() - t0) * 1000.0
        return result

    def _preview(self, frame, mask, r: AnalyzeResult):
        preview = frame.copy()
        tint = preview.copy()
        tint[mask > 0] = (0, 255, 120)
        cv2.addWeighted(tint, 0.32, preview, 0.68, 0, preview)
        for x, y, dx, dy in self._arrows:
            cv2.arrowedLine(preview, (x, y), (int(x + dx * 2.2), int(y + dy * 2.2)),
                            (255, 80, 220), 1, cv2.LINE_AA, tipLength=0.35)
        if r.bbox:
            x, y, w, h = r.bbox
            cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 255, 140), 1, cv2.LINE_AA)
        cx, cy = int(r.centroid[0] * self.width), int(r.centroid[1] * self.height)
        cv2.drawMarker(preview, (cx, cy), (255, 255, 0), cv2.MARKER_CROSS, 14, 1)
        cv2.circle(preview, (cx, cy), 4, (255, 255, 0), -1, cv2.LINE_AA)

        top = preview.copy()
        cv2.rectangle(top, (0, 0), (self.width, 38), (6, 10, 18), -1)
        cv2.addWeighted(top, 0.72, preview, 0.28, 0, preview)
        cv2.putText(preview,
                    f"MOTION {r.energy * 100:4.1f}%  MOVE {r.move_label}  "
                    f"FIRE {'ON' if r.shoot else '--'}",
                    (6, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (90, 245, 235), 1, cv2.LINE_AA)
        cv2.putText(preview,
                    f"LK dx={r.flow_dx:+.1f} dy={r.flow_dy:+.1f} pts={r.points}"
                    f"  {'WARMUP' if r.warmup else 'TRACKING'}",
                    (6, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (160, 175, 200), 1, cv2.LINE_AA)
        cv2.putText(preview, self.source_label, (6, self.height - 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.34,
                    (60, 160, 255) if "SYNTH" in self.source_label.upper() else (120, 200, 120),
                    1, cv2.LINE_AA)
        bar_x, bar_y, bar_w = 6, self.height - 8, self.width - 12
        cv2.rectangle(preview, (bar_x, bar_y), (bar_x + bar_w, bar_y + 3), (45, 50, 60), -1)
        fill = int(bar_w * min(1.0, r.energy / 0.15))
        cv2.rectangle(preview, (bar_x, bar_y), (bar_x + fill, bar_y + 3), (90, 235, 220), -1)
        return preview