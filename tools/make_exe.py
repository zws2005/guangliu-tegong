# -*- coding: utf-8 -*-
"""把游戏打包为 Windows 单文件 EXE（PyInstaller）。

用法：
    python tools/make_exe.py              # 无控制台窗口的正式版
    python tools/make_exe.py --console    # 带控制台的排查版
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
DIST = ROOT / "release"
ICON = BUILD / "icon.ico"


def make_icon():
    from PIL import Image

    BUILD.mkdir(parents=True, exist_ok=True)
    src = Image.open(ROOT / "assets" / "loading" / "logo_mark.png").convert("RGBA")
    src.save(ICON, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                          (64, 64), (128, 128), (256, 256)])
    print(f"[icon] {ICON.relative_to(ROOT)}")


def build(console: bool):
    name = "FlowAgent"
    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--onefile",
        "--name", name,
        "--distpath", str(DIST),
        "--workpath", str(BUILD / "pyinstaller"),
        "--specpath", str(BUILD),
        "--icon", str(ICON),
        "--add-data", f"{ROOT / 'assets'};assets",
        "--paths", str(ROOT / "src"),
    ]
    if console:
        args.append("--console")
        out_name = "光流特工_控制台.exe"
    else:
        args.append("--windowed")
        out_name = "光流特工.exe"
    args.append(str(ROOT / "src" / "main.py"))
    print("[build] " + " ".join(args))
    subprocess.run(args, cwd=ROOT, check=True)

    raw = DIST / f"{name}.exe"
    if not raw.exists():
        raise SystemExit(f"missing build output: {raw}")
    final = DIST / out_name
    if final.exists():
        final.unlink()
    raw.replace(final)
    size_mb = final.stat().st_size / (1024 * 1024)
    digest = hashlib.sha256(final.read_bytes()).hexdigest()
    print(f"[exe] {final}")
    print(f"[exe] {size_mb:.1f} MB  SHA-256 {digest}")
    return final


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--console", action="store_true", help="保留控制台窗口，便于排查启动错误")
    args = ap.parse_args()
    make_icon()
    build(args.console)
    return 0


if __name__ == "__main__":
    sys.exit(main())
