# -*- coding: utf-8 -*-
"""检查可选美术、加载画面与 BGM 素材及授权文件；缺失素材不视为运行失败。"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

REQUIRED = {
    "images/player/agent_sheet.png": (1024, 128, "主角 8 帧精灵表"),
    "images/enemies/soldier_sheet.png": (384, 96, "地面机兵 4 帧"),
    "images/enemies/drone_sheet.png": (384, 96, "无人机 4 帧"),
    "images/enemies/boss_sheet.png": (1280, 320, "BOSS 4 帧"),
    "images/bg/sky.png": (1920, 720, "天空背景"),
    "images/bg/midground.png": (1920, 720, "中景层"),
    "images/bg/ground.png": (1920, 160, "地面层"),
    "images/ui/title_bg.png": (1920, 1080, "标题插画"),
}
OPTIONAL = {
    "images/player/agent_echo_sheet.png": (1024, 128, "2P「回声」8 帧"),
    "images/enemies/bulwark_sheet.png": (384, 96, "重装盾兵 4 帧"),
    "images/enemies/burrower_sheet.png": (384, 96, "钻地机兵 4 帧"),
    "images/enemies/bomber_sheet.png": (384, 96, "轰炸无人机 4 帧"),
    "images/enemies/sniper_sheet.png": (384, 96, "狙击机兵 4 帧"),
    "images/enemies/guard_sheet.png": (512, 128, "核心卫队 4 帧"),
    "images/enemies/boss_arbiter_sheet.png": (1280, 320, "裁决者一阶段 4 帧"),
    "images/enemies/boss_core_sheet.png": (1280, 320, "裁决者二阶段 4 帧"),
    "images/bg/sky_highway.png": (1920, 720, "雨夜高架天空层"),
    "images/bg/mid_highway.png": (1920, 720, "雨夜高架中景层"),
    "images/bg/ground_highway.png": (1920, 160, "雨夜高架地面层"),
    "images/bg/sky_core.png": (1920, 720, "铁幕核心天空层"),
    "images/bg/mid_core.png": (1920, 720, "铁幕核心中景层"),
    "images/bg/ground_core.png": (1920, 160, "铁幕核心地面层"),
    "images/effects/explosion_sheet.png": (768, 128, "爆炸 6 帧"),
    "images/bullets/player_bullet.png": (48, 16, "玩家子弹"),
    "images/bullets/enemy_bullet.png": (32, 32, "敌方子弹"),
    "images/ui/heart.png": (64, 64, "生命图标"),
    "images/ui/portrait.png": (128, 128, "主角头像"),
}
LOADING = {
    "loading/loading_bg.png": (1920, 1080, "加载背景"),
    "loading/loading_ring_sheet.png": (1024, 128, "加载光环 8 帧"),
    "loading/logo_mark.png": (512, 512, "加载徽记"),
}
BGM = {
    "audio/bgm_title.ogg": "标题 BGM",
    "audio/bgm_battle.ogg": "普通波次 BGM",
    "audio/bgm_boss.ogg": "BOSS BGM",
    "audio/bgm_coop.ogg": "双人 BGM",
    "audio/bgm_victory.ogg": "胜利 BGM",
    "audio/bgm_gameover.ogg": "失败 BGM",
}


def inspect(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size, im.mode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="核心素材缺失时返回非零退出码")
    parser.add_argument("--json", type=Path, default=None, help="写出机器可读报告")
    args = parser.parse_args()

    report = {"core": [], "optional": [], "license": {}, "notes": []}
    missing_core = 0
    for rel, (w, h, label) in {**REQUIRED, **OPTIONAL}.items():
        path = ROOT / "assets" / rel
        entry = {"file": rel, "label": label, "expected": [w, h], "exists": path.exists()}
        if path.exists():
            try:
                size, mode = inspect(path)
                entry.update({"size": list(size), "mode": mode,
                              "size_ok": size == (w, h)})
            except Exception as exc:
                entry.update({"error": repr(exc)})
        else:
            entry["fallback"] = True
            if rel in REQUIRED:
                missing_core += 1
        report["core" if rel in REQUIRED else "optional"].append(entry)

    lic = ROOT / "assets" / "素材授权说明.md"
    report["license"] = {"file": "assets/素材授权说明.md", "exists": lic.exists()}
    report["notes"].append("缺失图片时游戏使用程序化占位素材，不影响运行。")
    report["loading"] = []
    for rel, (w, h, label) in LOADING.items():
        path = ROOT / "assets" / rel
        entry = {"file": rel, "label": label, "expected": [w, h], "exists": path.exists()}
        if path.exists():
            try:
                size, mode = inspect(path)
                entry.update({"size": list(size), "mode": mode, "size_ok": size == (w, h)})
            except Exception as exc:
                entry.update({"error": repr(exc)})
        report["loading"].append(entry)
    report["bgm"] = []
    for rel, label in BGM.items():
        path = ROOT / "assets" / rel
        entry = {"file": rel, "label": label, "exists": path.exists()}
        if path.exists():
            try:
                with open(path, "rb") as fh:
                    head = fh.read(4)
                entry.update({"bytes": path.stat().st_size, "ogg": head == b"OggS"})
            except OSError as exc:
                entry.update({"error": repr(exc)})
        report["bgm"].append(entry)
    report["summary"] = {
        "core_total": len(REQUIRED),
        "core_missing": missing_core,
        "optional_total": len(OPTIONAL),
        "loading_present": sum(1 for e in report["loading"]
                               if e["exists"] and e.get("size_ok")),
        "loading_total": len(LOADING),
        "bgm_present": sum(1 for e in report["bgm"]
                           if e["exists"] and e.get("ogg")),
        "bgm_total": len(BGM),
        "licenses_present": lic.exists(),
    }

    for section, title in (("core", "核心素材"), ("optional", "可选素材")):
        print(f"\n[{title}]")
        for e in report[section]:
            if not e["exists"]:
                print(f"  MISSING  {e['file']:<42} {e['label']} -> 使用占位图")
                continue
            size = e.get("size")
            ok = "OK" if e.get("size_ok") else "SIZE-WARN"
            print(f"  {ok:<9}{e['file']:<42} {e['label']}  {size}")
    print("\n[加载画面]")
    for e in report["loading"]:
        if not e["exists"]:
            print(f"  MISSING  {e['file']:<42} {e['label']} -> 使用程序化兜底")
        else:
            ok = "OK" if e.get("size_ok") else "SIZE-WARN"
            print(f"  {ok:<9}{e['file']:<42} {e['label']}  {e.get('size')}")
    print("\n[BGM]")
    for e in report["bgm"]:
        if not e["exists"]:
            print(f"  MISSING  {e['file']:<42} {e['label']} -> 使用程序化兜底")
        else:
            ok = "OK" if e.get("ogg") else "FORMAT-WARN"
            print(f"  {ok:<9}{e['file']:<42} {e['label']}  {e.get('bytes', 0) // 1024} KB")
    print(f"\n[授权] 素材授权说明.md: {'存在' if lic.exists() else '缺失'}")
    print(f"[结论] 核心素材 {len(REQUIRED) - missing_core}/{len(REQUIRED)} 到位；"
          f"加载画面 {report['summary']['loading_present']}/{len(LOADING)}；"
          f"BGM {report['summary']['bgm_present']}/{len(BGM)}；缺失时自动兜底。")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[report] {args.json}")
    return 1 if (args.strict and missing_core) or not lic.exists() else 0


if __name__ == "__main__":
    raise SystemExit(main())