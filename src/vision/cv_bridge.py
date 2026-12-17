# -*- coding: utf-8 -*-
"""视觉桥接层：采集线程 + 分析器 + 线程安全事件快照。

游戏主线程以 60 fps 运行，视觉处理固定约 30 fps，两者通过 latest-state
快照解耦；摄像头读取/形态学/LK 都不会阻塞渲染主循环。
"""
import os
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Optional

import cv2
import numpy as np

from .motion import MotionAnalyzer
from .synthetic import SyntheticCamera


@dataclass
class VisionState:
    valid: bool = False
    source: str = "off"          # off / camera / synthetic
    status: str = "OFF"          # OFF / STARTING / CALIBRATING / TRACKING / NO MOTION / ERROR
    message: str = ""
    move: int = 0
    jump_serial: int = 0
    shoot: bool = False
    energy: float = 0.0
    centroid: tuple = (0.5, 0.5)
    flow_dx: float = 0.0
    flow_dy: float = 0.0
    points: int = 0
    warmup: bool = False
    preview: Optional[Any] = None
    fps: float = 0.0
    latency_ms: float = 0.0


class VisionBridge:
    def __init__(self, enabled=False, camera_index=0, synthetic=False, mirror=True):
        self.camera_index = int(camera_index)
        self.mirror = mirror
        self._synthetic = bool(synthetic)
        self._enabled = False
        self._running = False
        self._thread = None
        self._lock = threading.Lock()
        self._state = VisionState()
        self._jump_serial = 0
        if enabled:
            self.start(synthetic=synthetic)

    @property
    def enabled(self):
        return self._enabled

    @property
    def source_name(self):
        return "synthetic" if self._synthetic else "camera"

    def _publish(self, state):
        with self._lock:
            self._state = state

    def poll(self):
        with self._lock:
            return self._state

    def _open_camera(self):
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY] if os.name == "nt" else [cv2.CAP_ANY]
        for backend in backends:
            try:
                cap = cv2.VideoCapture(self.camera_index, backend)
            except Exception:
                cap = None
            if cap is not None and cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_FPS, 30)
                try:
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                except Exception:
                    pass
                return cap
            if cap is not None:
                cap.release()
        return None

    def start(self, synthetic=None):
        if self._enabled:
            return True
        if synthetic is not None:
            self._synthetic = bool(synthetic)
        self._enabled = True
        self._jump_serial = 0
        self._publish(VisionState(valid=False, status="STARTING",
                                  source="synthetic" if self._synthetic else "camera"))
        if self._synthetic:
            source = SyntheticCamera()
            label = "SYNTHETIC INPUT"
        else:
            source = self._open_camera()
            label = f"CAM {self.camera_index}"
        if source is None:
            self._enabled = False
            self._publish(VisionState(valid=False, source="camera", status="NO CAM",
                                      message="未检测到摄像头，使用键盘/WASD 继续"))
            return False
        analyzer = MotionAnalyzer(source_label=label, warmup_frames=20)
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, args=(source, analyzer, label),
                                        name="vision-capture", daemon=True)
        self._thread.start()
        return True

    def _capture_loop(self, source, analyzer, label):
        fails = 0
        stamps = deque(maxlen=30)
        error = ""
        try:
            while self._running:
                t0 = time.perf_counter()
                try:
                    ok, frame = source.read()
                except Exception as exc:
                    error = f"读取画面失败: {exc}"
                    break
                if not ok or frame is None:
                    fails += 1
                    if fails > 40:
                        error = "摄像头无画面（可能被其他程序占用）"
                        break
                    time.sleep(0.03)
                    continue
                fails = 0
                try:
                    res = analyzer.process(frame)
                except Exception as exc:
                    error = f"视觉处理异常: {exc}"
                    break
                if res.jump:
                    self._jump_serial += 1
                stamps.append(time.perf_counter())
                fps = 0.0
                if len(stamps) >= 2:
                    span = stamps[-1] - stamps[0]
                    fps = (len(stamps) - 1) / span if span > 1e-6 else 0.0
                if res.warmup:
                    status = "CALIBRATING"
                elif res.active:
                    status = "TRACKING"
                else:
                    status = "NO MOTION"
                self._publish(VisionState(
                    valid=True,
                    source="synthetic" if self._synthetic else "camera",
                    status=status,
                    message="请站到画面中并挥动手臂" if not res.active and not res.warmup else "",
                    move=res.move,
                    jump_serial=self._jump_serial,
                    shoot=res.shoot,
                    energy=res.energy,
                    centroid=res.centroid,
                    flow_dx=res.flow_dx,
                    flow_dy=res.flow_dy,
                    points=res.points,
                    warmup=res.warmup,
                    preview=res.preview,
                    fps=fps,
                    latency_ms=analyzer.frame_ms,
                ))
                used = time.perf_counter() - t0
                time.sleep(max(0.0, 1.0 / 30.0 - used))
        finally:
            try:
                source.release()
            except Exception:
                pass
            self._running = False
            with self._lock:
                last = self._state
            if error:
                self._publish(VisionState(valid=False,
                                          source="synthetic" if self._synthetic else "camera",
                                          status="ERROR", message=error,
                                          preview=last.preview, fps=last.fps,
                                          latency_ms=last.latency_ms))
            else:
                self._publish(VisionState(valid=False, status="OFF",
                                          source="synthetic" if self._synthetic else "camera"))
            self._enabled = False

    def stop(self):
        self._running = False
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.0)
        self._thread = None
        self._enabled = False
        self._publish(VisionState(valid=False, status="OFF"))

    def toggle(self):
        if self._enabled:
            self.stop()
            return False
        return self.start()

    def shutdown(self):
        self.stop()