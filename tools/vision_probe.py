# -*- coding: utf-8 -*-
"""视觉链路探针：打印合成序列中的关键统计，帮助调阈值。"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import cv2

from vision.synthetic import SyntheticCamera
from vision.motion import MotionAnalyzer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from", dest="start", type=int, default=0)
    parser.add_argument("--to", dest="end", type=int, default=390)
    parser.add_argument("--every", type=int, default=15)
    args = parser.parse_args()
    cam = SyntheticCamera()
    an = MotionAnalyzer(source_label="PROBE", warmup_frames=20)
    prev_cy = None
    for i in range(args.end):
        ok, frame = cam.read()
        r = an.process(frame)
        sec = i / 30.0
        up_speed = (prev_cy - r.centroid[1]) * 240.0 if prev_cy is not None else 0.0
        prev_cy = r.centroid[1]
        in_range = args.start <= i < args.end
        should_print = (i % args.every == 0 or r.jump or r.move != 0 or r.energy > 0.30
                        or (in_range and args.start != 0))
        if should_print:
            print(f"{i:3d} t={sec:4.1f}s active={int(r.active)} e={r.energy*100:5.1f}% "
                  f"cx={r.centroid[0]:.3f} cy={r.centroid[1]:.3f} up={up_speed:+.2f} mo={r.move:+d} "
                  f"jump={int(r.jump)} shoot={int(r.shoot)} pts={r.points} "
                  f"dx={r.flow_dx:+.1f} dy={r.flow_dy:+.1f}")
        if r.active and i % 30 == 0:
            cv2.imwrite(str(ROOT / "docs" / f"probe_{i:03d}.png"), r.preview)


if __name__ == "__main__":
    main()