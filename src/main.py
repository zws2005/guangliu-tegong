# -*- coding: utf-8 -*-
"""《光流特工：霓虹突围》启动入口。

用法示例：
    python src/main.py                       # 键盘游玩
    python src/main.py --vision              # 摄像头手势 + 键盘
    python src/main.py --synthetic-vision    # 无摄像头时回放合成测试源
    python src/main.py --coop               # 本地双人合作
    python src/main.py --benchmark 30        # 无上限压力测试 30 秒
"""
import argparse
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parents[1]
    SRC = ROOT / "src"
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))


def parse_resolution(value):
    try:
        w, h = value.lower().split("x")
        w, h = int(w), int(h)
    except (ValueError, AttributeError):
        raise argparse.ArgumentTypeError("分辨率格式应为 宽x高，例如 1280x720")
    if not (640 <= w <= 3840 and 360 <= h <= 2160):
        raise argparse.ArgumentTypeError("分辨率超出合理范围（640x360 ~ 3840x2160）")
    return w, h


def build_parser():
    p = argparse.ArgumentParser(description="光流特工：霓虹突围 — 计算机视觉互动小游戏")
    p.add_argument("--resolution", type=parse_resolution, default=(1280, 720),
                   metavar="WxH", help="逻辑分辨率，默认 1280x720")
    p.add_argument("--vision", action="store_true", help="启动摄像头手势控制")
    p.add_argument("--camera", type=int, default=0, help="摄像头编号，默认 0")
    p.add_argument("--synthetic-vision", action="store_true",
                   help="使用合成测试源驱动真实视觉链路（无摄像头演示/测试）")
    p.add_argument("--autoplay", action="store_true", help="自动战斗演示（截图/录屏）")
    p.add_argument("--coop", action="store_true", help="本地双人合作模式（2P 键盘操作）")
    p.add_argument("--mute", action="store_true", help="静音启动")
    p.add_argument("--no-loading", action="store_true", help="跳过启动加载画面")
    p.add_argument("--windowed", action="store_true",
                   help="窗口模式启动（默认全屏；录屏/调试时使用）")
    p.add_argument("--headless", action="store_true", help="无窗口模式（自动化测试）")
    p.add_argument("--seed", type=int, default=2026, help="随机种子")
    p.add_argument("--benchmark", type=float, default=0.0, metavar="SECONDS",
                   help="运行性能压力测试并输出统计（0 表示正常游戏）")
    p.add_argument("--benchmark-json", type=Path, default=None,
                   help="把性能测试结果写入 JSON 文件")
    p.add_argument("--max-frames", type=int, default=0, help=argparse.SUPPRESS)
    p.add_argument("--campaign", action="store_true", help=argparse.SUPPRESS)
    return p


def _focus_game_window():
    """把刚创建的游戏窗口置于前台；Windows 下由 .bat 启动时控制台可能抢走焦点。"""
    if platform.system() != "Windows":
        return
    try:
        import ctypes
        import pygame
        hwnd = pygame.display.get_wm_info().get("window")
        if not hwnd:
            return
        user32 = ctypes.windll.user32
        user32.ShowWindow(hwnd, 9)          # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
    except Exception:
        pass


def _create_display(width, height, fullscreen):
    """创建显示表面；优先使用 SCALED 让 1280×720 逻辑画面适配任意显示器。"""
    import pygame
    scaled = getattr(pygame, "SCALED", 0)
    if fullscreen:
        attempts = [
            (scaled | pygame.FULLSCREEN, "fullscreen scaled"),
            (pygame.FULLSCREEN, "fullscreen"),
            (scaled, "windowed scaled"),
            (0, "windowed"),
        ]
    else:
        attempts = [(scaled, "windowed scaled"), (0, "windowed")]
    last_exc = None
    for flags, label in attempts:
        try:
            screen = pygame.display.set_mode((width, height), flags)
            return screen, label
        except pygame.error as exc:
            last_exc = exc
    raise last_exc


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    import pygame

    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    # 游戏只用按键，不接收文本。保持 SDL 文本输入关闭，避免中文输入法截获 A/D/1/2/Enter。
    pygame.key.stop_text_input()
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init(44100, -16, 2, 512)
        except pygame.error:
            pass

    width, height = args.resolution
    from game import settings as S
    S.init(width, height)

    fullscreen = not args.windowed and not args.headless
    try:
        screen, display_mode = _create_display(width, height, fullscreen)
    except pygame.error as exc:
        print(f"[启动失败] 无法创建窗口: {exc}", file=sys.stderr)
        pygame.quit()
        return 1
    print(f"[display] {width}x{height} ({display_mode})")
    icon_path = S.ASSETS_DIR / "loading" / "logo_mark.png"
    if icon_path.exists():
        try:
            pygame.display.set_icon(pygame.image.load(str(icon_path)))
        except pygame.error:
            pass
    pygame.display.set_caption("光流特工：霓虹突围 / Flow Agent: Neon Breakout")
    pygame.key.stop_text_input()
    _focus_game_window()

    show_loading = not (args.headless or args.no_loading or args.benchmark > 0)
    loading = None
    if show_loading:
        from game.loading import LoadingScreen
        loading = LoadingScreen(screen)
        loading.draw_initial()
        pygame.display.flip()

    from game.game import Game
    vision_mode = "off"
    if args.synthetic_vision:
        vision_mode = "synthetic"
    elif args.vision:
        vision_mode = "camera"
    game = Game(
        screen,
        vision_mode=vision_mode,
        camera_index=args.camera,
        autoplay=args.autoplay,
        mute=args.mute,
        seed=args.seed,
        mode="coop" if args.coop else "solo",
        persist=(args.benchmark <= 0 and not args.autoplay),
    )
    from game import settings as S
    print(f"[build] 光流特工 {S.VERSION} | 自动索敌 + 街机/闯关最终传送门")
    if loading is not None and not loading.run():
        game.shutdown()
        pygame.quit()
        return 0
    if args.campaign:
        game.start_game("coop" if args.coop else "solo", campaign=True)
        if args.autoplay:
            game.god_mode = True
    summary = game.assets.summary()
    print(f"[assets] 已加载 {summary['assets']} 个外部资源；缺失 {summary['missing']} 个（缺失项使用程序化占位资源）")
    if summary["missing_files"]:
        print("[assets] 缺失文件: " + ", ".join(summary["missing_files"]))
    if vision_mode != "off":
        print(f"[vision] 模式={game.vision_state.source} 状态={game.vision_state.status}")

    clock = pygame.time.Clock()
    exit_code = 0
    bench_records = []
    bench_warmup = 1.5
    bench_started = None
    frame_index = 0
    try:
        if args.benchmark > 0:
            game.start_benchmark()
            bench_started = time.perf_counter()
            print(f"[benchmark] {width}x{height} 自动战斗压力测试：预热 {bench_warmup:.1f}s + "
                  f"采样 {args.benchmark:.1f}s（不锁帧）")
        while game.running:
            for e in pygame.event.get():
                game.handle_event(e)
            if args.benchmark > 0:
                t0 = time.perf_counter()
                game.update(1.0 / 60.0)
                game.draw()
                pygame.display.flip()
                t1 = time.perf_counter()
                elapsed = t1 - bench_started
                if elapsed >= bench_warmup:
                    bench_records.append((t1 - t0) * 1000.0)
                if elapsed >= bench_warmup + args.benchmark:
                    game.running = False
            else:
                dt = clock.tick(S.FPS) / 1000.0
                game.update(dt)
                game.draw()
                pygame.display.flip()
            frame_index += 1
            if args.max_frames and frame_index >= args.max_frames:
                game.running = False
    except KeyboardInterrupt:
        pass
    except SystemExit:
        raise
    except Exception:
        import traceback
        traceback.print_exc()
        exit_code = 1
    finally:
        if args.benchmark > 0 and bench_records:
            result = benchmark_summary(bench_records, width, height, game, args)
            print("[benchmark] " + json.dumps(result, ensure_ascii=False))
            if args.benchmark_json:
                args.benchmark_json.parent.mkdir(parents=True, exist_ok=True)
                args.benchmark_json.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                               encoding="utf-8")
                print(f"[benchmark] 已写入 {args.benchmark_json}")
        game.shutdown()
        pygame.quit()
    return exit_code


def benchmark_summary(records, width, height, game, args):
    records = sorted(records)
    proc_avg = statistics.fmean(records)
    fps_avg = 1000.0 / proc_avg if proc_avg > 0 else 0.0
    worst = records[-1]
    p99 = records[max(0, int(len(records) * 0.99) - 1)]
    try:
        import cv2
        import numpy
        versions = {"pygame": pygame_version(), "opencv": cv2.__version__, "numpy": numpy.__version__}
    except Exception:
        versions = {"pygame": pygame_version()}
    return {
        "game": "Flow Agent: Neon Breakout",
        "resolution": f"{width}x{height}",
        "vision": game.vision_state.source if game.vision.enabled else "off",
        "synthetic_vision": bool(args.synthetic_vision),
        "frames_sampled": len(records),
        "duration_s": round(args.benchmark, 2),
        "avg_frame_ms": round(proc_avg, 3),
        "avg_fps": round(fps_avg, 1),
        "min_fps": round(1000.0 / worst, 1),
        "p99_frame_ms": round(p99, 3),
        "p99_fps": round(1000.0 / p99, 1),
        "max_frame_ms": round(worst, 3),
        "enemies_at_end": len(game.enemies),
        "particles_at_end": len(game.particles.particles),
        "bullets_at_end": len(game.bullets.items),
        "seed": args.seed,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "versions": versions,
    }


def pygame_version():
    import pygame
    return pygame.version.ver


if __name__ == "__main__":
    raise SystemExit(main())