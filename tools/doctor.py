# -*- coding: utf-8 -*-
"""启动环境自检：Python、依赖、项目资源、BGM、音频设备与摄像头。"""
import os
import platform
import sys
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RESULTS = []


def record(status, name, detail=""):
    RESULTS.append(status)
    tag = {"OK": "OK", "WARN": "WARN", "FAIL": "FAIL", "INFO": "INFO"}[status]
    print(f"[{tag}] {name}" + (f" - {detail}" if detail else ""))


def check_python():
    bits = 64 if sys.maxsize > 2 ** 32 else 32
    ok = sys.version_info >= (3, 10) and bits == 64
    record("OK" if ok else "FAIL", "Python",
           f"{platform.python_version()} / {bits} 位 / {platform.system()}")
    return ok


def check_files():
    required = ["src/main.py", "requirements.txt", "assets/images", "assets/audio"]
    missing = [p for p in required if not (ROOT / p).exists()]
    record("OK" if not missing else "FAIL", "项目文件",
           "核心文件齐全" if not missing else "缺少: " + ", ".join(missing))
    images = ROOT / "assets" / "images"
    if images.is_dir():
        count = sum(1 for p in images.rglob("*")
                    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
        record("OK" if count else "WARN", "美术资源", f"{count} 张")
    else:
        record("WARN", "美术资源", "assets/images 不存在，将使用程序化占位美术")
    return not missing


def check_deps():
    versions = {}
    for module, label in (("pygame", "pygame"), ("cv2", "OpenCV"), ("numpy", "NumPy")):
        try:
            mod = __import__(module)
            versions[label] = getattr(mod, "__version__", "?")
        except Exception as exc:
            record("FAIL", f"依赖 {label}", f"导入失败: {exc}")
            return False
    record("OK", "依赖", " / ".join(f"{k} {v}" for k, v in versions.items()))
    return True


def check_profile():
    try:
        from game import profile
        prefs = profile.load()
        path = profile.default_path()
        record("OK", "用户设置",
               f"静音={prefs['muted']} / BGM 音量={int(round(prefs['music_volume'] * 100))}% "
               f"/ 难度={prefs['difficulty']} / 最高分={prefs['high_score']}")
        print(f"       设置文件: {path}")
    except Exception as exc:
        record("WARN", "用户设置", f"读取失败，将使用默认值: {exc}")


def check_audio():
    try:
        import pygame
    except Exception as exc:
        record("WARN", "音频设备", f"pygame 不可用: {exc}")
        return

    pygame.mixer.pre_init(44100, -16, 2, 512)
    try:
        pygame.mixer.init(44100, -16, 2, 512)
    except pygame.error as exc:
        record("WARN", "音频设备", f"mixer 初始化失败，游戏将静音运行: {exc}")
        return
    record("OK", "音频设备", f"mixer={pygame.mixer.get_init()}")

    try:
        from game.audio import MUSIC_TRACKS
        names = [name for name, _ in MUSIC_TRACKS.values()]
    except Exception:
        names = ["bgm_title.ogg", "bgm_battle.ogg", "bgm_boss.ogg",
                 "bgm_coop.ogg", "bgm_victory.ogg", "bgm_gameover.ogg"]

    audio_dir = ROOT / "assets" / "audio"
    missing = [name for name in names if not (audio_dir / name).exists()]
    record("OK" if not missing else "WARN", "BGM 文件",
           f"{len(names) - len(missing)}/{len(names)} 个" +
           ("" if not missing else "，缺少: " + ", ".join(missing)))

    failed = []
    for name in names:
        path = audio_dir / name
        if not path.exists():
            continue
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(0.0)
            pygame.mixer.music.play(0)
            time.sleep(0.05)
            if not pygame.mixer.music.get_busy():
                failed.append(name)
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
        except pygame.error as exc:
            failed.append(f"{name} ({exc})")
    record("OK" if not failed else "WARN", "BGM 解码",
           f"{len(names) - len(missing) - len(failed)}/{len(names)} 首可播放" +
           ("" if not failed else "，失败: " + ", ".join(failed)))
    print("[注意] 自检无法判断扬声器是否真的出声；若游戏无声，请检查系统音量、"
          "默认播放设备和音量合成器。")


def check_camera():
    try:
        import cv2
    except Exception as exc:
        record("WARN", "摄像头", f"OpenCV 不可用: {exc}")
        return

    print("[info] 正在检测摄像头，若弹出权限提示请允许...")
    backend = cv2.CAP_DSHOW if platform.system() == "Windows" else 0
    cap = cv2.VideoCapture(0, backend)
    if not cap.isOpened():
        record("WARN", "摄像头", "未检测到摄像头；仍可用键盘或 --synthetic-vision 游玩")
        return
    ok, frame = cap.read()
    if ok and frame is not None:
        h, w = frame.shape[:2]
        record("OK", "摄像头", f"{w}x{h}")
    else:
        record("WARN", "摄像头", "已打开但无法读取画面，可能被其他程序占用或权限未开")
    cap.release()


def main():
    print("=" * 58)
    print(" 光流特工：霓虹突围 - 启动环境自检")
    print("=" * 58)
    project_ok = check_files()
    python_ok = check_python()
    deps_ok = check_deps() if python_ok else False
    if project_ok and deps_ok:
        check_profile()
        check_audio()
        check_camera()
    print("-" * 58)
    ok = RESULTS.count("OK")
    warn = RESULTS.count("WARN")
    fail = RESULTS.count("FAIL")
    print(f"[doctor] 完成：{ok} 项通过，{warn} 项警告，{fail} 项失败")
    if fail:
        print("[doctor] 请先修复失败项，再双击 启动游戏.bat。")
        return 1
    if warn:
        print("[doctor] 警告项不阻止启动；摄像头或音频不可用时游戏会自动降级。")
    print("[doctor] 可以启动游戏：双击 启动游戏.bat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
