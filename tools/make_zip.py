# -*- coding: utf-8 -*-
"""按课程要求打包：zip 根目录直接是 README/src/assets/docs/demo，不带外层文件夹。"""
import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_NAME = "计算机视觉期末大作业.zip"

EXCLUDE_DIRS = {
    ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".git", ".idea", ".vscode",
    "build", "release", "dist",
    "光流特工_霓虹突围_美术素材",
}
EXCLUDE_NAMES = {
    ".DS_Store", "Thumbs.db", "desktop.ini",
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp", ".wav"}
EXCLUDE_PREFIXES = ("_", "~$")
EXCLUDE_RELATIVE_FILES = {
    "tools/word_probe.ps1", "tools/word_probe_big.ps1",
    "tools/export_doc_pdf.ps1", "tools/list_windows.ps1",
    "tools/update_doc.ps1",
}


def wanted(path: Path):
    rel = path.relative_to(ROOT)
    parts = rel.parts
    if any(part in EXCLUDE_DIRS for part in parts[:-1]):
        return False
    if path.name in EXCLUDE_NAMES or path.suffix.lower() in EXCLUDE_SUFFIXES:
        return False
    if path.name.startswith(EXCLUDE_PREFIXES) and path.suffix.lower() != ".py":
        return False
    if rel.as_posix() in EXCLUDE_RELATIVE_FILES:
        return False
    # 只提交集成后的 assets/images，不重复打包原始素材包
    if parts[:2] == ("assets", "光流特工_霓虹突围_美术素材"):
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default=DEFAULT_NAME)
    ap.add_argument("--output", default="")
    args = ap.parse_args()
    name = args.name if args.name.lower().endswith(".zip") else args.name + ".zip"
    out = Path(args.output) if args.output else ROOT.parent / name
    required = [
        ROOT / "README.md", ROOT / "requirements.txt", ROOT / "src" / "main.py",
        ROOT / "docs" / "开发文档.docx", ROOT / "assets" / "素材授权说明.md",
        ROOT / "demo" / "screenshots" / "02_gameplay.png",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    if missing:
        print("[error] missing required:", ", ".join(missing))
        return 2
    final_video = ROOT / "demo" / "演示视频.mp4"
    if not final_video.exists():
        print("[warn] demo/演示视频.mp4 尚未生成；当前包只含合成源预览，提交前需补真实摄像头片段")
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and wanted(p))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in files:
            zf.write(path, path.relative_to(ROOT).as_posix())
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"[zip] {out}  files={len(files)}  size={size_mb:.2f} MB")
    print("[zip] root entries:", ", ".join(sorted({p.relative_to(ROOT).parts[0] for p in files})))
    return 0


if __name__ == "__main__":
    sys.exit(main())
