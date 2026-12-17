# -*- coding: utf-8 -*-
"""在合成源上运行视觉链路的定量评估，并输出 JSON 报告。"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vision.evaluation import evaluate, summary  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="视觉链路定量评估")
    parser.add_argument("--cycles", type=int, default=2, help="评估的 12 秒合成周期数")
    parser.add_argument("--json", type=Path, default=None, help="输出 JSON 报告路径")
    args = parser.parse_args()

    metrics = evaluate(cycles=max(1, args.cycles))
    print(f"[vision-eval] {metrics['frames']} frames x {metrics['cycles']} cycles")
    print("[vision-eval] " + summary(metrics))
    print(f"[vision-eval] move={metrics['move']}")
    print(f"[vision-eval] jump={metrics['jump']}")
    print(f"[vision-eval] shoot={metrics['shoot']} idle={metrics['idle']}")
    print(f"[vision-eval] performance={metrics['performance']}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[vision-eval] 写入 {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
