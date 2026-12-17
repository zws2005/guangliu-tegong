# -*- coding: utf-8 -*-
"""生成 ≥5 张 1280×720 关键截图（使用合成视觉源，确保可复现）。"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings as S

OUT = ROOT / "demo" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def wait_tracking(game, timeout=12.0, need_motion=True):
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = game.vision.poll()
        if st.preview is not None:
            if not need_motion or (st.valid and st.status == "TRACKING" and st.energy > 0.02):
                return st
        time.sleep(0.08)
    return game.vision.poll()


def refresh_preview(game):
    game.vision_state = game.vision.poll()
    game._update_preview(1.0)


def setup_coop(game):
    from game.enemy import Drone, Soldier
    from game.level import WAVES
    game.show_cv_debug = False
    game.start_game("coop")
    game.god_mode = True
    game.bot = None
    game.director.index = 2
    game.director.current = WAVES[2]
    game.director.state = "done"
    game.set_theme("highway")
    game.stats["wave"] = 3
    game.enemies.clear()
    soldier = Soldier(game.assets, game.width * 0.73, game.ground_y, game)
    soldier.stop_x = game.width * 0.73
    soldier.state = "stand"
    soldier.fire_cd = 0.9
    soldier.hp = soldier.max_hp = 999
    drone = Drone(game.assets, game.width * 0.60, game.height * 0.40, game)
    drone.stop_x = game.width * 0.60
    drone.fire_cd = 99
    drone.hp = drone.max_hp = 999
    game.enemies.extend([soldier, drone])
    p1, p2 = game.players
    p1.x, p2.x = game.width * 0.24, game.width * 0.36
    p1.hp, p2.hp = 4, 3
    p1.energy, p2.energy = 82, 64
    p1.facing = p2.facing = 1
    p1.muzzle = 0.07
    p1.aim_angle = -0.10
    p1.aim_pose = 1.0
    p1.aim_hold = 0.3
    p1.gun_angle = p1.aim_angle
    p1.muzzle_pos = p1.gun_tip()
    p2.frame = 3
    game.score = 3260
    game.combo = 4
    game.combo_timer = 2.0
    game.banner = {"text": "CO-OP  双人协同", "sub": "共享连击 · 各自 NEON", "timer": 1.7,
                   "total": 2.2, "color": (255, 62, 157)}
    game.particles.text(game.width * 0.46, game.height * 0.38, "1P + 2P", (255, 62, 157), 0.8, 0.9)
    game.trauma = 0.0
    refresh_preview(game)


def setup_skills(game):
    from game.enemy import Drone, Soldier
    from game.level import WAVES
    game.show_cv_debug = False
    game.start_game("coop")
    game.god_mode = True
    game.bot = None
    game.director.index = 2
    game.director.current = WAVES[2]
    game.director.state = "done"
    game.set_theme("highway")
    game.stats["wave"] = 3
    game.enemies.clear()
    soldier = Soldier(game.assets, game.width * 0.74, game.ground_y, game)
    soldier.stop_x = game.width * 0.74
    soldier.state = "stand"
    soldier.fire_cd = 99
    soldier.hp = soldier.max_hp = 999
    drone = Drone(game.assets, game.width * 0.63, game.height * 0.42, game)
    drone.stop_x = game.width * 0.63
    drone.fire_cd = 99
    drone.hp = drone.max_hp = 999
    game.enemies.extend([soldier, drone])
    p1, p2 = game.players
    p1.x, p2.x = game.width * 0.22, game.width * 0.36
    p1.hp, p2.hp = 4, 3
    p1.facing = p2.facing = 1
    p1.energy = 100
    assert p1.try_shield()
    p2.energy = 100
    assert p2.try_dash()
    p2.x += 86
    p2.afterimages.clear()
    for dx in (24, 54, 84):
        p2.afterimages.append({"x": p2.x - dx, "y": p2.y, "frame": 2, "life": 0.20,
                               "max_life": 0.22, "dir": 1})
    p2.energy = 100
    assert p2.try_nova()
    for nova in game.novas:
        nova["age"] = 0.14
    for ring in game.rings:
        ring["age"] = min(ring["life"] * 0.45, 0.16)
    p1.muzzle = 0.07
    p1.aim_angle = -0.12
    p1.aim_pose = 1.0
    p1.aim_hold = 0.3
    p1.gun_angle = p1.aim_angle
    p1.muzzle_pos = p1.gun_tip()
    game.score = 5820
    game.combo = 6
    game.combo_timer = 1.7
    game.banner = {"text": "NEON 技能连携", "sub": "冲刺 · 脉冲新星 · 护盾", "timer": 1.7,
                   "total": 2.2, "color": (53, 242, 230)}
    game.trauma = 0.1
    game.screen_flash = 0.03
    refresh_preview(game)


def save(game, name):
    refresh_preview(game)
    game.tutorial_timer = 0.0
    game.draw()
    path = OUT / name
    pygame.image.save(game.screen, str(path))
    print(f"[shot] {path.relative_to(ROOT)}  ({game.screen.get_width()}x{game.screen.get_height()})")


def setup_wave2(game):
    from game.enemy import Drone, Soldier
    from game.level import WAVES
    game.start_game("solo")
    game.god_mode = True
    game.bot = None
    game.director.index = 1
    game.director.current = WAVES[1]
    game.director.state = "done"
    game.stats["wave"] = 2
    game.enemies.clear()
    soldier = Soldier(game.assets, game.width * 0.68, game.ground_y, game)
    soldier.stop_x = game.width * 0.68
    soldier.state = "stand"
    soldier.fire_cd = 0.8
    soldier.hp = soldier.max_hp = 999
    drone = Drone(game.assets, game.width * 0.54, game.height * 0.43, game)
    drone.stop_x = game.width * 0.54
    drone.fire_cd = 99
    drone.hp = drone.max_hp = 999
    game.enemies.extend([soldier, drone])
    game.player.x = game.width * 0.3
    game.player.hp = 4
    game.score = 1840
    game.combo = 3
    game.combo_timer = 2.0
    game.banner = {"text": "WAVE 02  空中警戒", "sub": "警惕浮游无人机", "timer": 1.7,
                   "total": 2.2, "color": (53, 242, 230)}
    for _ in range(22):
        game.update(1 / 60.0)
    game.score = 1840
    game.player.x = game.width * 0.3
    game.player.muzzle = 0.07
    game.player.aim_angle = -0.12
    game.player.aim_pose = 1.0
    game.player.aim_hold = 0.3
    game.player.gun_angle = game.player.aim_angle
    game.player.muzzle_pos = game.player.gun_tip()
    game.particles.texts.clear()
    game.particles.burst(game.width * 0.76, game.height * 0.44, (53, 242, 230), 14, 220, 0.5, 3.2, 260)
    game.particles.text(game.width * 0.72, game.height * 0.38, "+450", (255, 122, 61))
    game.trauma = 0.0
    refresh_preview(game)


def setup_highway(game):
    from game.enemy import Bulwark, Guard, Sniper
    from game.bullet import Bullet
    game.show_cv_debug = False
    game.start_game("solo", campaign=True)
    game.god_mode = True
    game.bot = None
    game.director.force_wave(2)
    game.director.state = "done"
    game.enemies.clear()
    game.bullets.clear()
    game.spawn_alerts.clear()
    bulwark = Bulwark(game.assets, game.width * 0.80, game.ground_y, game,
                      facing=-1, stop_x=game.width * 0.80, move_dir=0, state="stand")
    bulwark.hp = 9
    bulwark.shield_hp = 4
    sniper = Sniper(game.assets, game.width * 0.64, game.ground_y, game,
                    facing=-1, stop_x=game.width * 0.64, move_dir=0, state="stand")
    sniper.aim_timer = 0.7
    sniper.fire_cd = 99
    guard = Guard(game.assets, game.width * 0.92, game.ground_y, game,
                  facing=-1, move_dir=0)
    guard.state = "stalk"
    game.enemies.extend([bulwark, sniper, guard])
    game.player.x = game.width * 0.22
    game.player.hp = 4
    game.player.energy = 74
    game.player.facing = 1
    game.player.muzzle = 0.07
    game.player.aim_angle = -0.12
    game.player.aim_pose = 1.0
    game.player.aim_hold = 0.3
    game.player.gun_angle = game.player.aim_angle
    game.player.muzzle_pos = game.player.gun_tip()
    for i, (x, y) in enumerate(((410, 470), (520, 438), (700, 482))):
        game.bullets.add(Bullet(x, y, 900, -30 + i * 12, "player", 1, S.CYAN, 0))
    game.score = 6840
    game.combo = 5
    game.combo_timer = 1.8
    game.banner = {"text": "STAGE 02  雨夜高架", "sub": "壁垒 · 长针 · 执剑者",
                   "timer": 1.5, "total": 2.2, "color": S.CYAN}
    game.trauma = 0.0
    refresh_preview(game)


def setup_core(game):
    from game.enemy import Bomber
    from game.bullet import Bullet
    import math
    game.show_cv_debug = False
    game.start_game("solo", campaign=True)
    game.god_mode = True
    game.bot = None
    game.director.force_wave(5)
    game.director.state = "done"
    game.enemies.clear()
    game.bullets.clear()
    game.spawn_alerts.clear()
    boss = game.spawn_enemy("arbiter")
    boss.x = boss.stop_x
    boss.y = game.ground_y
    boss.hp = int(boss.max_hp * 0.42)
    boss._to_core(game)
    boss.state = "idle"
    boss.attack_cd = 99
    boss.x = boss.stop_x
    boss.y = game.ground_y
    boss.frame = 1
    for i in range(14):
        angle = i * math.tau / 14
        bx = boss.x + math.cos(angle) * 150
        by = boss.y - 112 + math.sin(angle) * 110
        game.bullets.add(Bullet(bx, by, math.cos(angle) * 160, math.sin(angle) * 160,
                                "enemy", 1))
    bomber = Bomber(game.assets, game.width * 0.60, game.height * 0.31, game)
    bomber.stop_x = game.width * 0.60
    bomber.fire_cd = 99
    bomber.hp = 2
    game.enemies.append(bomber)
    game.player.x = game.width * 0.24
    game.player.hp = 4
    game.player.energy = 92
    game.player.facing = 1
    game.player.muzzle = 0.07
    game.player.aim_angle = -0.18
    game.player.aim_pose = 1.0
    game.player.aim_hold = 0.3
    game.player.gun_angle = game.player.aim_angle
    game.player.muzzle_pos = game.player.gun_tip()
    game.score = 12640
    game.combo = 6
    game.combo_timer = 1.9
    game.banner = {"text": "STAGE 03  铁幕核心", "sub": "裁决核心 · 二阶段",
                   "timer": 1.5, "total": 2.2, "color": S.ORANGE}
    game.particles.explosion(game.width * 0.70, game.height * 0.43, 0.8)
    game.trauma = 0.0
    refresh_preview(game)


def setup_boss(game):
    from game.enemy import BossArbiter
    from game.level import CAMPAIGN_WAVES
    game.show_cv_debug = False
    game.start_game("solo", campaign=True)
    game.god_mode = True
    game.bot = None
    game.director.index = 5
    game.director.current = CAMPAIGN_WAVES[5]
    game.director.state = "done"
    game.set_theme("core")
    game.stats["wave"] = 6
    game.enemies.clear()
    boss = BossArbiter(game.assets, game.width * 0.77, game.ground_y, game)
    boss.state = "idle"
    boss.x = boss.stop_x
    boss.attack_cd = 99
    boss.hp = 92
    boss.max_hp = 150
    game.enemies.append(boss)
    game.player.x = game.width * 0.3
    game.player.hp = 4
    game.player.invuln = 0
    game.score = 16380
    game.combo = 5
    game.combo_timer = 1.9
    game.banner = {"text": "STAGE 03 · WAVE 2  磁暴裁决者",
                   "sub": "BOSS 战 · 半血后核心解放", "timer": 1.6,
                   "total": 2.2, "color": (255, 62, 157)}
    game.player.muzzle = 0.07
    game.player.aim_angle = -0.16
    game.player.aim_pose = 1.0
    game.player.aim_hold = 0.3
    game.player.gun_angle = game.player.aim_angle
    game.player.muzzle_pos = game.player.gun_tip()
    game.particles.burst(game.width * 0.69, game.height * 0.44, (255, 62, 157), 16, 250, 0.6, 3.6, 300)
    game.trauma = 0.0
    refresh_preview(game)


def setup_portal(game):
    game.start_game("solo", campaign=True)
    game.god_mode = True
    game.bot = None
    game.enemies.clear()
    game.bullets.clear()
    game.spawn_alerts.clear()
    game.director._enter_wave(1)
    game.director.state = "spawning"
    game.director.queue = []
    game.director.update(1 / 60.0)
    if game.portal:
        game.portal["age"] = 0.9
        game.portal["arm"] = 1.2
    game.player.x = game.width * 0.58
    game.player.y = game.ground_y
    game.player.ammo = 96
    game.show_banner("STAGE 01 CLEAR", "章节奖励 +800 · 右侧传送门已开启", 2.6,
                     color=S.MAGENTA)
    for _ in range(24):
        game.update(1 / 60.0)
    game.screen_flash = 0.0
    game.shake(0)
    if game.portal:
        game.portal["age"] = 0.9
        game.portal["arm"] = 1.2
    game.player.x = game.width * 0.58
    game.show_banner("STAGE 01 CLEAR", "章节奖励 +800 · 右侧传送门已开启", 2.4,
                     color=S.MAGENTA)


def setup_warning(game):
    game.start_game("solo")
    game.god_mode = True
    game.bot = None
    game.director.state = "done"
    game.enemies.clear()
    game.bullets.clear()
    game.spawn_alerts.clear()
    game.player.x = game.width * 0.5
    game.player.facing = -1
    game.player.hp = 4
    game.score = 2360
    game.spawn_enemy("rear:soldier")
    game.spawn_enemy("burrow:soldier")
    game.spawn_enemy("air:drone")
    for alert in game.spawn_alerts:
        alert["timer"] = alert["duration"]
    game.banner = None
    game.trauma = 0.0
    refresh_preview(game)


def main():
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init(44100, -16, 2, 512)
        except pygame.error:
            pass
    from game import settings as S
    S.init(1280, 720)
    screen = pygame.display.set_mode((1280, 720))
    from game.loading import LoadingScreen
    loading = LoadingScreen(screen)
    loading.draw(0.72, "正在接入视觉链路 / LINKING VISION PIPELINE", 0.8)
    pygame.image.save(screen, str(OUT / "11_loading.png"))
    print(f"[shot] {(OUT / '11_loading.png').relative_to(ROOT)}  (1280x720)")
    from game.game import Game
    game = Game(screen, vision_mode="synthetic", autoplay=False, mute=True, seed=2026)
    # 截图使用 dummy 音频，取消静音以展示默认音量状态。
    game.audio.set_muted(False)
    game.audio.set_music_volume(S.MUSIC_VOLUME_DEFAULT)

    print("[shot] 等待合成视觉源就绪...")
    st = wait_tracking(game, timeout=10)
    print(f"[shot] vision status={st.status} energy={st.energy * 100:.1f}%")
    game.vision_state = st
    game._update_preview(1.0)
    save(game, "01_title.png")

    game.state = "help"
    save(game, "12_help.png")
    game.state = "title"

    setup_wave2(game)
    save(game, "02_gameplay.png")

    setup_warning(game)
    save(game, "13_warning.png")

    setup_wave2(game)
    game.show_cv_debug = True
    game._update_preview(1.0)
    save(game, "03_vision_debug.png")

    setup_coop(game)
    save(game, "04_coop.png")

    setup_skills(game)
    save(game, "05_skills.png")

    setup_boss(game)
    save(game, "06_boss.png")

    setup_highway(game)
    save(game, "14_highway.png")

    setup_core(game)
    save(game, "16_core.png")

    setup_portal(game)
    save(game, "17_portal.png")

    game.show_cv_debug = False
    game.enemies.clear()
    game.bullets.clear()
    game.stats = {"score": 27840, "kills": 29, "max_combo": 7, "wave": 5,
                  "time": 187.4, "damage": 2, "new_record": True}
    game.score = 27840
    game.state = "victory"
    game.player.alive = True
    game.player.hp = max(1, game.player.hp)
    game.banner = None
    save(game, "07_victory.png")

    game.stats = {"score": 7450, "kills": 17, "max_combo": 4, "wave": 3,
                  "time": 96.8, "damage": 5, "new_record": False}
    game.score = 7450
    game.state = "gameover"
    game.player.alive = False
    save(game, "08_gameover.png")

    game.state = "paused"
    game.player.alive = True
    game.stats = {"score": 5120, "kills": 11, "max_combo": 3, "wave": 2,
                  "time": 71.2, "damage": 1, "new_record": False}
    save(game, "09_pause.png")

    game.shutdown()
    pygame.quit()
    print(f"[shot] 完成，截图目录: {OUT}")


if __name__ == "__main__":
    main()