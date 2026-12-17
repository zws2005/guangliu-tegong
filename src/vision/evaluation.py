# -*- coding: utf-8 -*-
"""合成源上的视觉链路定量评估。

合成摄像头的时间脚本是确定的，因此可以导出移动/跳跃/开火的真值，
与 MotionAnalyzer 的逐帧输出对齐，计算精确率、召回率、F1 与响应延迟。
评估只使用与游戏完全相同的检测代码，不做任何桩替换。
"""
from dataclasses import dataclass

import numpy as np

from game import settings as S

from .motion import MotionAnalyzer
from .synthetic import SyntheticCamera

FPS = 30.0
CYCLE = 12.0
# 与 synthetic.SyntheticCamera._person 的时间脚本保持一致；镜像后方向取反。
MOVE_EVENTS = (
    (1.5, 2.6, 1),
    (3.4, 4.6, -1),
    (5.5, 6.4, 1),
)
JUMP_EVENTS = ((8.9, 9.6),)
IDLE_WINDOWS = ((10.2, 11.8),)
RUN_MIN_DURATION = 0.12


@dataclass
class _Record:
    t: float
    move: int
    jump: bool
    shoot: bool
    energy: float
    active: bool
    warmup: bool
    frame_ms: float


@dataclass
class _Run:
    start: float
    end: float
    value: int

    @property
    def duration(self):
        return self.end - self.start


def _runs(records, value_of, min_duration=0.0):
    runs = []
    current = None
    start = 0.0
    for rec in records:
        value = value_of(rec)
        if current is None:
            if value:
                current = value
                start = rec.t
        elif value != current:
            end = rec.t
            if end - start >= min_duration:
                runs.append(_Run(start, end, current))
            current = value if value else None
            start = rec.t
    if current and records:
        end = records[-1].t + 1.0 / FPS
        if end - start >= min_duration:
            runs.append(_Run(start, end, current))
    return runs


def _offset(events, cycles):
    return [(t0 + i * CYCLE, t1 + i * CYCLE, *rest)
            for i in range(cycles) for (t0, t1, *rest) in events]


def evaluate(cycles=1, warmup_frames=20):
    cam = SyntheticCamera()
    analyzer = MotionAnalyzer(source_label="SYNTHETIC EVAL", warmup_frames=warmup_frames)
    frames = warmup_frames + int(round(cycles * CYCLE * FPS)) + 4
    records = []
    for _ in range(frames):
        ok, frame = cam.read()
        if not ok:
            break
        res = analyzer.process(frame)
        records.append(_Record(cam.t - 1.0 / FPS, res.move, res.jump, res.shoot,
                               res.energy, res.active, res.warmup, analyzer.frame_ms))
    if not records:
        raise RuntimeError("合成源没有产生任何帧")

    move_runs = _runs(records, lambda r: 0 if r.warmup else r.move, RUN_MIN_DURATION)
    truth_moves = _offset(MOVE_EVENTS, cycles)
    used = set()
    latencies = []
    for t0, t1, direction in truth_moves:
        candidates = [i for i, run in enumerate(move_runs)
                      if i not in used and run.value == direction
                      and run.end >= t0 - 0.5 and run.start <= t1 + 0.5]
        if not candidates:
            continue
        best = max(candidates, key=lambda i: min(move_runs[i].end, t1)
                   - max(move_runs[i].start, t0))
        used.add(best)
        latencies.append(max(0.0, move_runs[best].start - t0))
    move_tp = len(used)
    move_fp = len(move_runs) - move_tp
    move_fn = len(truth_moves) - move_tp
    move_precision = move_tp / max(1, move_tp + move_fp)
    move_recall = move_tp / max(1, move_tp + move_fn)
    move_f1 = 2 * move_precision * move_recall / max(1e-9, move_precision + move_recall)

    jump_runs = _runs(records, lambda r: 0 if r.warmup else int(r.jump))
    truth_jumps = _offset(JUMP_EVENTS, cycles)
    jump_used = set()
    jump_latencies = []
    for t0, t1 in truth_jumps:
        candidates = [i for i, run in enumerate(jump_runs)
                      if i not in jump_used and run.end >= t0 - 0.2 and run.start <= t1 + 0.3]
        if not candidates:
            continue
        best = min(candidates, key=lambda i: jump_runs[i].start)
        jump_used.add(best)
        jump_latencies.append(max(0.0, jump_runs[best].start - t0))
    jump_tp = len(jump_used)
    jump_fp = len(jump_runs) - jump_tp
    jump_fn = len(truth_jumps) - jump_tp
    jump_precision = jump_tp / max(1, jump_tp + jump_fp)
    jump_recall = jump_tp / max(1, jump_tp + jump_fn)
    jump_f1 = 2 * jump_precision * jump_recall / max(1e-9, jump_precision + jump_recall)

    body = [r for r in records if not r.warmup]
    energy_on = [r for r in body if r.energy > S.VISION_ENERGY_SHOOT_ON]
    shoot_recall = (sum(1 for r in energy_on if r.shoot) / len(energy_on)) if energy_on else 0.0

    idle = [r for r in body
            if any(t0 <= (r.t % CYCLE) <= t1 for t0, t1 in IDLE_WINDOWS)]
    idle_move_fp = (sum(1 for r in idle if r.move) / len(idle)) if idle else 0.0
    idle_jump_fp = (sum(1 for r in idle if r.jump) / len(idle)) if idle else 0.0
    idle_shoot_fp = (sum(1 for r in idle if r.shoot) / len(idle)) if idle else 0.0

    frame_ms = np.array([r.frame_ms for r in records], dtype=float)
    active_ratio = sum(1 for r in body if r.active) / max(1, len(body))
    return {
        "frames": len(records),
        "cycles": cycles,
        "warmup_frames": sum(1 for r in records if r.warmup),
        "move": {
            "truth_events": len(truth_moves),
            "detected_runs": len(move_runs),
            "precision": round(move_precision, 4),
            "recall": round(move_recall, 4),
            "f1": round(move_f1, 4),
            "latency_mean_s": round(float(np.mean(latencies)), 4) if latencies else 0.0,
            "latency_max_s": round(float(np.max(latencies)), 4) if latencies else 0.0,
        },
        "jump": {
            "truth_events": len(truth_jumps),
            "detected_runs": len(jump_runs),
            "precision": round(jump_precision, 4),
            "recall": round(jump_recall, 4),
            "f1": round(jump_f1, 4),
            "latency_mean_s": round(float(np.mean(jump_latencies)), 4) if jump_latencies else 0.0,
        },
        "shoot": {
            "energy_on_frames": len(energy_on),
            "recall": round(shoot_recall, 4),
            "idle_false_positive": round(idle_shoot_fp, 4),
        },
        "idle": {
            "frames": len(idle),
            "move_false_positive": round(idle_move_fp, 4),
            "jump_false_positive": round(idle_jump_fp, 4),
        },
        "performance": {
            "active_ratio": round(active_ratio, 4),
            "frame_ms_mean": round(float(np.mean(frame_ms)), 3),
            "frame_ms_p95": round(float(np.percentile(frame_ms, 95)), 3),
        },
    }


def summary(metrics):
    move = metrics["move"]
    jump = metrics["jump"]
    shoot = metrics["shoot"]
    perf = metrics["performance"]
    return (
        f"move P/R/F1={move['precision']:.2f}/{move['recall']:.2f}/{move['f1']:.2f} "
        f"lat={move['latency_mean_s']:.2f}s | "
        f"jump P/R={jump['precision']:.2f}/{jump['recall']:.2f} lat={jump['latency_mean_s']:.2f}s | "
        f"shoot recall={shoot['recall']:.2f} idle_fp={shoot['idle_false_positive']:.3f} | "
        f"frame={perf['frame_ms_mean']:.1f}ms"
    )
