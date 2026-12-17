# -*- coding: utf-8 -*-
"""端到端自检：资源、视觉链路、线程桥、游戏状态机与 BOSS 通关。"""
import argparse
import os
import sys
import tempfile
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition), detail))
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def init_pygame(width=1280, height=720):
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init(44100, -16, 2, 512)
        except pygame.error:
            pass
    screen = pygame.display.set_mode((width, height))
    from game import settings as S
    S.init(width, height)
    return screen


def test_assets():
    from game.asset_bank import AssetBank
    from game import settings as S
    from game import placeholder_art as ph
    bank = AssetBank()
    cases = [
        ("player/agent_sheet.png", 8, "agent", S.PLAYER_SPRITE_H),
        ("player/agent_echo_sheet.png", 8, "agent", S.PLAYER_SPRITE_H),
        ("enemies/soldier_sheet.png", 4, "soldier", 94),
        ("enemies/drone_sheet.png", 4, "drone", 88),
        ("enemies/boss_sheet.png", 4, "boss", 302),
        ("enemies/bulwark_sheet.png", 4, "soldier", 120),
        ("enemies/burrower_sheet.png", 4, "soldier", 96),
        ("enemies/bomber_sheet.png", 4, "drone", 82),
        ("enemies/sniper_sheet.png", 4, "soldier", 100),
        ("enemies/guard_sheet.png", 4, "soldier", 128),
        ("enemies/boss_arbiter_sheet.png", 4, "boss", 302),
        ("enemies/boss_core_sheet.png", 4, "boss", 302),
    ]
    for path, count, key, h in cases:
        frames = bank.sheet(path, count, key, h)
        check(f"assets.sheet {key}", len(frames) == count and all(f.get_height() == h for f in frames),
              f"{len(frames)} frames, h={h}")
    singles = [
        ("bullets/player_bullet.png", 14, "bullet", ph.player_bullet),
        ("bullets/enemy_bullet.png", 24, "orb", ph.enemy_bullet),
        ("ui/heart.png", 30, "heart", ph.heart_icon),
        ("ui/portrait.png", 74, "portrait", ph.portrait),
    ]
    for path, h, label, fallback in singles:
        img = bank.single(path, h, fallback)
        check(f"assets.single {label}", img is not None and img.get_height() == h,
              f"{img.get_size() if img else None}")
    frames = bank.sheet("effects/explosion_sheet.png", 6, "explosion", 120)
    check("assets.explosion", len(frames) == 6, f"{len(frames)} frames")
    return bank


def test_vision_offline():
    from vision.evaluation import evaluate

    m = evaluate(cycles=1)
    mv = m["move"]
    jp = m["jump"]
    sh = m["shoot"]
    idle = m["idle"]
    perf = m["performance"]
    check("vision warmup 约 20 帧", m["warmup_frames"] == 20, f"{m['warmup_frames']}")
    check("vision 检测到运动", perf["active_ratio"] > 0.25,
          f"active_ratio={perf['active_ratio']:.2f}")
    check("vision 移动事件定量评估",
          mv["precision"] >= 0.9 and mv["recall"] >= 0.9 and mv["f1"] >= 0.9
          and mv["latency_max_s"] <= 0.45,
          f"P/R/F1={mv['precision']:.2f}/{mv['recall']:.2f}/{mv['f1']:.2f} "
          f"lat={mv['latency_mean_s']:.2f}s")
    check("vision 跳跃事件定量评估",
          jp["precision"] == 1.0 and jp["recall"] == 1.0 and jp["latency_mean_s"] <= 0.3,
          f"P/R={jp['precision']:.2f}/{jp['recall']:.2f} lat={jp['latency_mean_s']:.2f}s")
    check("vision 开火通道与静止误报",
          sh["recall"] >= 0.9 and sh["idle_false_positive"] <= 0.02
          and idle["move_false_positive"] <= 0.05 and idle["jump_false_positive"] <= 0.02,
          f"shoot_recall={sh['recall']:.2f} idle_fp={sh['idle_false_positive']:.3f} "
          f"move_fp={idle['move_false_positive']:.3f}")
    check("vision 单帧处理耗时 < 30ms", perf["frame_ms_p95"] < 30.0,
          f"mean={perf['frame_ms_mean']:.2f}ms p95={perf['frame_ms_p95']:.2f}ms")
    return {"move_f1": mv["f1"], "move_latency_s": mv["latency_mean_s"],
            "jump_recall": jp["recall"], "shoot_recall": sh["recall"],
            "active_ratio": perf["active_ratio"]}


def test_vision_bridge():
    from vision.cv_bridge import VisionBridge
    bridge = VisionBridge(enabled=False)
    ok = bridge.start(synthetic=True)
    check("bridge 启动合成源", ok and bridge.enabled)
    deadline = time.time() + 6
    state = None
    while time.time() < deadline:
        state = bridge.poll()
        if state.valid and not state.warmup and state.status == "TRACKING":
            break
        time.sleep(0.05)
    check("bridge 进入 TRACKING", state is not None and state.status == "TRACKING",
          f"status={state.status if state else None}")
    check("bridge 有预览帧", state is not None and state.preview is not None and state.preview.shape == (240, 320, 3),
          f"shape={state.preview.shape if state is not None and state.preview is not None else None}")
    bridge.stop()
    time.sleep(0.1)
    check("bridge 停止后状态 OFF", bridge.poll().status == "OFF" and not bridge.enabled,
          f"status={bridge.poll().status}")
    bridge.shutdown()


def test_game_flow(screen):
    from game.game import Game
    game = Game(screen, vision_mode="off", autoplay=True, mute=True, seed=7)
    game.god_mode = True
    check("游戏自动开局", game.state == "playing")
    for _ in range(1100):
        game.update(1 / 60.0)
        game.draw()
    check("战斗产生得分与击破", game.score > 0 and game.stats["kills"] > 0,
          f"score={game.score} kills={game.stats['kills']} wave={game.wave_label}")
    from game import settings as S
    from game.pickup import Pickup
    player = game.player
    player.ammo = 5
    player.fire_cd = 0.0
    player.update(1 / 60.0, types.SimpleNamespace(shoot=True, jump=False, move=0), game)
    consumed = player.ammo == 4
    player.ammo = 0
    player.fire_cd = 0.0
    player.dry_cd = 0.0
    player.update(1 / 60.0, types.SimpleNamespace(shoot=True, jump=False, move=0), game)
    dry = player.ammo == 0 and player.dry_cd > 0
    crate = Pickup(player.x, player.y, game.assets, kind="ammo")
    crate.on_ground = True
    crate.y = game.ground_y
    game.pickups.append(crate)
    game._handle_collisions()
    picked = (not crate.alive) and player.ammo == S.AMMO_PICKUP
    check("玩家子弹系统工作（弹药消耗/空仓/拾取）",
          consumed and dry and picked and game.stats["kills"] > 0,
          f"ammo={player.ammo} dry={dry} picked={picked}")

    game.director.force_wave(4)
    for _ in range(150):
        game.update(1 / 60.0)
        game.draw()
    boss = next((e for e in game.enemies if e.kind == "boss"), None)
    check("BOSS 波次生成 BOSS", boss is not None and boss.alive, f"boss={boss is not None}")
    if boss is not None:
        boss.hp = 1
    for _ in range(420):
        game.update(1 / 60.0)
        game.draw()
        if game.portal is not None:
            break
    portal_ready = (game.state == "playing" and game.portal is not None
                    and game.portal.get("final") and game.director.index == 4)
    game.autoplay = False
    game.bot = None
    player = game.player
    if game.portal:
        game.portal["arm"] = 0
        player.x = game.portal["x"]
        player.y = game.ground_y
        player.vx = player.vy = 0.0
        player.on_ground = True
    for _ in range(40):
        game.update(1 / 60.0)
        game.draw()
    anim_ready = (game.state == "stage_transition" and game.transition is not None
                  and game.transition.get("final"))
    for _ in range(180):
        game.update(1 / 60.0)
        game.draw()
    check("街机 BOSS 后开启最终传送门并进入胜利",
          portal_ready and anim_ready and game.state == "victory",
          f"portal={portal_ready} anim={anim_ready} state={game.state} stats={game.stats}")
    check("胜利结算统计字段完整", all(k in game.stats for k in
                                   ("score", "kills", "max_combo", "wave", "time", "damage")),
          str(game.stats))

    game.start_game()
    game.stats["damage"] = 2
    game._trigger_game_over()
    check("死亡进入失败结算", game.state == "gameover", f"state={game.state}")
    game.start_game()
    check("R 重开重置状态", game.state == "playing" and game.score == 0 and game.stats["kills"] == 0)

    game.vision.start(synthetic=True)
    deadline = time.time() + 6
    while time.time() < deadline:
        game.vision_state = game.vision.poll()
        if game.vision_state.preview is not None:
            break
        time.sleep(0.05)
    game._update_preview(1.0)
    p = game.player
    p.x = game.width * 0.5
    p.facing = 1
    game.enemies = []
    auto_st = types.SimpleNamespace(valid=True, warmup=False, status="TRACKING",
                                    shoot=False, move=0, jump_serial=0)
    no_target = not game.camera_fire_ready(auto_st)
    game.enemies = [types.SimpleNamespace(alive=True, x=p.x + 140)]
    ahead_auto = game.camera_fire_ready(auto_st)
    game.enemies = [types.SimpleNamespace(alive=True, x=p.x - 180)]
    behind_gate = not game.camera_fire_ready(auto_st)
    game.vision_state = auto_st
    intent = game._build_intent(1 / 60.0, 0)
    auto_turn = p.facing == -1 and intent.shoot
    auto = no_target and ahead_auto and behind_gate and auto_turn
    check("游戏内视觉预览转 pygame 表面且摄像头自动索敌开火生效",
          game.preview_surface is not None and auto,
          f"size={game.preview_surface.get_size() if game.preview_surface else None} "
          f"auto={auto} target_turn={auto_turn}")
    game.vision.stop()
    game.shutdown()


def test_coop_and_skills(screen):
    from game.game import Game
    from game.enemy import Soldier
    from game import settings as S

    game = Game(screen, vision_mode="off", autoplay=False, mute=True, seed=11)
    game.start_game("coop")
    check("双人模式创建两名玩家", len(game.players) == 2 and game.coop,
          f"players={len(game.players)} coop={game.coop}")
    p1, p2 = game.players
    check("双人玩家使用不同配色与身份",
          p1.color != p2.color and p2.name == "AGENT ECHO"
          and p2.portrait_img is not None
          and pygame.image.tostring(p1.frames[0], "RGB") != pygame.image.tostring(p2.frames[0], "RGB"),
          f"P1={p1.name}/{p1.color} P2={p2.name}/{p2.color}")
    raw_echo = game.assets.sheet("player/agent_echo_sheet.png", 8, "agent", S.PLAYER_SPRITE_H)
    expected = pygame.transform.flip(raw_echo[0], True, False) if raw_echo else None
    normalized = bool(expected and p2.frames[0].get_size() == expected.get_size()
                       and pygame.image.tostring(p2.frames[0], "RGBA")
                       == pygame.image.tostring(expected, "RGBA"))
    check("P2 回声精灵已归一化为朝右", normalized,
          f"raw={raw_echo[0].get_size() if raw_echo else None}")
    tip_r = p2.gun_tip()
    p2.facing = -1
    tip_l = p2.gun_tip()
    p2.facing = 1
    check("P2 使用原画手枪且枪口对齐",
          p2.art_weapon and not p1.art_weapon
          and abs(tip_r[0] - (p2.x + 37)) < 0.01
          and abs(tip_r[1] - (p2.y - 60)) < 0.01
          and abs(tip_l[0] - (p2.x - 37)) < 0.01,
          f"tip_r={tip_r} tip_l={tip_l}")
    jump = p2.frames[6]
    hand_xs = []
    for yy in range(44, 66):
        for xx in range(jump.get_width()):
            rr, gg, bb, aa = jump.get_at((xx, yy))
            if aa > 200 and rr > 170 and 70 < gg < 170 and bb < 130 and rr - gg > 50:
                hand_xs.append(xx)
    hand_center = sum(hand_xs) / len(hand_xs) if hand_xs else -1
    check("P2 跳跃帧朝向与其它帧一致（朝右）",
          hand_center > jump.get_width() / 2,
          f"hand_mean_x={hand_center:.1f} width={jump.get_width()}")
    p2.aim_pose = 1.0
    p2.muzzle = 0.0
    p2.frame = 0
    raised_tip = p2.gun_tip()
    raised_img = p2._raised_frame(p2._raise_angle())
    p2.aim_pose = 0.0
    check("P2 开火抬手且枪口随枪身上移",
          raised_tip[1] < tip_r[1] - 5
          and abs(raised_tip[0] - (p2.x + 34.3)) < 0.5
          and raised_img is not None
          and pygame.image.tostring(raised_img, "RGBA")
          != pygame.image.tostring(p2.frames[0], "RGBA"),
          f"tip_raised={raised_tip}")
    try:
        game.draw()
        check("双人 HUD 与特效可渲染", True)
    except Exception as exc:  # pragma: no cover - 失败时给出具体异常
        check("双人 HUD 与特效可渲染", False, repr(exc))
    full = game.hud._vision_panel_rect()
    compact = game.hud._vision_panel_rect(compact=True)
    tag_x, _ = game.hud._mode_tag_anchor()
    check("模式/难度标签与视觉面板不重叠",
          tag_x <= full.left - int(10 * game.hud.s)
          and compact.right == full.right and compact.top == full.top,
          f"tag_x={tag_x} panel_left={full.left} compact={compact.size}")

    game.start_game("solo")
    p = game.player
    p.energy = 100.0
    from game.bullet import Bullet
    target = Soldier(game.assets, p.x + 90, game.ground_y, game)
    target.hp = target.max_hp = 10
    game.enemies.append(target)
    orb = Bullet(p.x + 70, p.y - 60, 0, 0, owner="enemy")
    game.bullets.items.append(orb)
    ok = p.try_dash()
    cast_energy = p.energy
    for _ in range(2):
        game.update(1 / 60.0)
    check("冲刺耗能降低，并可相位伤害/清弹",
          ok and abs(cast_energy - 90.0) < 0.01 and p.invuln > 0
          and target.hp == 8 and not orb.alive,
          f"energy={cast_energy} target_hp={target.hp} orb={orb.alive} invuln={p.invuln:.2f}")

    game.start_game("solo")
    p = game.player
    p.energy = 100.0
    assert p.try_shield()
    hp_before = p.hp
    game.god_mode = False
    blocked = not game._hurt_player(p)
    check("护盾期间免疫伤害", blocked and p.hp == hp_before and p.shield_timer > 0,
          f"hp={p.hp}/{hp_before} shield={p.shield_timer:.2f}")

    game.start_game("solo")
    p = game.player
    target = Soldier(game.assets, p.x + 120, game.ground_y, game)
    target.hp = target.max_hp = 100
    game.enemies.append(target)
    p.energy = 100.0
    ok = p.try_nova()
    check("脉冲新星消耗 45 NEON 并造成范围伤害",
          ok and abs(p.energy - 55.0) < 0.01 and target.hp == 70 and len(game.novas) == 1,
          f"energy={p.energy} target_hp={target.hp} novas={len(game.novas)}")

    game.start_game("coop")
    game.god_mode = False
    p1, p2 = game.players
    p1.hp = 1
    game._hurt_player(p1)
    check("双人中一人倒下不结束游戏",
          not p1.alive and p2.alive and game.state == "playing",
          f"state={game.state} p1={p1.alive} p2={p2.alive}")
    p2.hp = 1
    game._hurt_player(p2)
    check("双人全员倒下才进入失败结算",
          game.state == "gameover" and not p1.alive and not p2.alive,
          f"state={game.state}")
    game.start_game("coop", campaign=True)
    p2 = game.players[1]
    p2.hp = 0
    p2.alive = False
    game._reset_players_for_stage()
    check("关卡切换让倒下队友以 1 点生命复活",
          p2.alive and p2.hp == 1, f"alive={p2.alive} hp={p2.hp}")
    game.shutdown()


def test_directional_jump(screen):
    from game.game import Game
    from game.controls import Intent
    from game import settings as S

    game = Game(screen, vision_mode="off", autoplay=False, mute=True, seed=21)
    game.start_game("solo")
    p = game.player

    def reset(x):
        p.x = float(x)
        p.y = float(game.ground_y)
        p.vx = p.vy = 0.0
        p.on_ground = True
        p.jump_buffer = 0.0
        p.jump_boost = 0.0
        p.coyote = S.PLAYER_COYOTE_TIME

    reset(320)
    start = p.x
    for i in range(42):
        p.update(1 / 60.0, Intent(move=1, jump=(i == 0)), game)
    forward = p.x - start

    reset(640)
    start = p.x
    for i in range(42):
        p.update(1 / 60.0, Intent(move=-1, jump=(i == 0)), game)
    backward = p.x - start

    reset(640)
    start = p.x
    for i in range(42):
        p.update(1 / 60.0, Intent(move=0, jump=(i == 0)), game)
    vertical = p.x - start

    check("方向 + 跳跃 = 前/后跳",
          forward > 180 and backward < -180 and abs(vertical) < 30,
          f"forward={forward:.1f} backward={backward:.1f} vertical={vertical:.1f}")
    game.shutdown()


def test_campaign_and_difficulty(screen):
    from game.game import Game
    from game.level import CAMPAIGN_WAVES
    from game import settings as S

    game = Game(screen, vision_mode="off", autoplay=False, mute=True, seed=31)
    check("闯关配置为 3 关 6 波",
          len(CAMPAIGN_WAVES) == 6 and CAMPAIGN_WAVES[-1]["stage"] == 3,
          f"waves={len(CAMPAIGN_WAVES)}")

    game.start_game("solo", campaign=True)
    check("闯关 HUD 显示关卡与波次",
          game.campaign and game.director.stage_total == 3
          and game.director.wave_label == "STAGE 01/03 · WAVE 1/2",
          game.director.wave_label)
    game.director.force_wave(5)
    check("闯关最终波为 BOSS 战",
          game.director.is_boss_wave
          and game.director.wave_label == "STAGE 03/03 · WAVE 2/2",
          game.director.wave_label)

    game.director.force_wave(0)
    city_theme = game.scene.theme
    game.director.force_wave(2)
    highway_theme = game.scene.theme
    game.director.force_wave(4)
    core_theme = game.scene.theme
    check("章节切换 街区/高架/核心 场景主题",
          (city_theme, highway_theme, core_theme) == ("city", "highway", "core"),
          f"{city_theme}->{highway_theme}->{core_theme}")

    game.start_game("solo", campaign=True)
    game.autoplay = False
    game.bot = None
    p = game.player
    p.hp = 1
    p.alive = True
    game.enemies.clear()
    game.bullets.clear()
    game.spawn_alerts.clear()
    game.director._enter_wave(1)
    game.director.state = "spawning"
    game.director.queue = []
    game.director.update(1 / 60.0)
    portal_ok = game.portal is not None and game.director.state == "portal"
    edge_ok = game.portal_rect().right >= game.width
    p.x = game.width - 48
    p.y = game.ground_y
    edge_inside = p.rect.colliderect(game.portal_rect())
    game.portal["arm"] = 0
    p.x = game.portal["x"]
    p.y = game.ground_y
    p.vx = p.vy = 0.0
    game.update(1 / 60.0)
    no_instant = game.state == "playing" and game.transition is None
    for _ in range(30):
        game.update(1 / 60.0)
    anim_ok = (game.state == "stage_transition" and game.transition is not None
               and game.transition["timer"] > 0)
    game.draw()
    for _ in range(180):
        game.update(1 / 60.0)
    arrived = (game.state == "playing" and game.director.stage_number == 2
               and p.hp == 2 and p.x < game.width * 0.4)
    check("章节清场开启传送门，停留后加载并到达下一关",
          portal_ok and edge_ok and edge_inside and no_instant and anim_ok and arrived,
          f"portal={portal_ok} edge={edge_ok}/{edge_inside} no_instant={no_instant} "
          f"anim={anim_ok} hp={p.hp} stage={game.director.stage_number}")

    game.start_game("solo", campaign=True)
    game.autoplay = False
    game.bot = None
    game.director.force_wave(5)
    game.enemies.clear()
    game.bullets.clear()
    game.spawn_alerts.clear()
    game.director.state = "done"
    game.victory_delay = 0.01
    game.update(1 / 60.0)
    final_portal = (game.state == "playing" and game.portal is not None
                    and game.portal.get("final") and game.director.index == 5)
    p = game.player
    p.x = game.portal["x"] if game.portal else p.x
    p.y = game.ground_y
    p.vx = p.vy = 0.0
    p.on_ground = True
    if game.portal:
        game.portal["arm"] = 0
    for _ in range(32):
        game.update(1 / 60.0)
    final_anim = (game.state == "stage_transition" and game.transition is not None
                  and game.transition.get("final"))
    game.draw()
    for _ in range(180):
        game.update(1 / 60.0)
    final_settled = game.state == "victory" and game.stats.get("campaign")
    check("最终 BOSS 后开启最终传送门，进入后显示结算",
          final_portal and final_anim and final_settled,
          f"portal={final_portal} anim={final_anim} state={game.state} "
          f"stats={game.stats.get('campaign')}")

    game.start_game("solo", campaign=False)
    game.state = "title"
    game.difficulty_index = S.DIFFICULTY_DEFAULT
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d))
    check("标题按 D 循环切换难度",
          game.difficulty_index == (S.DIFFICULTY_DEFAULT + 1) % len(S.DIFFICULTIES),
          game.difficulty_name)

    game.return_to_title()
    game.draw()
    coop_rect = next((rect for rect, action in game.title_hitboxes
                      if action == "coop_arcade"), None)
    if coop_rect is not None:
        game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                             pos=coop_rect.center))
    check("标题鼠标点击双人街机进入正确模式",
          coop_rect is not None and game.state == "playing" and game.coop
          and not game.campaign,
          f"rect={coop_rect is not None} state={game.state} coop={game.coop} "
          f"campaign={game.campaign}")

    hps, speeds = [], []
    for idx in range(len(S.DIFFICULTIES)):
        game.difficulty_index = idx
        game.enemies.clear()
        game.spawn_enemy("soldier")
        soldier = game.enemies[-1]
        hps.append(soldier.max_hp)
        speeds.append(round(game.enemy_bullet_speed, 1))
    check("难度影响敌人生命与弹速",
          hps == [2, 3, 4] and speeds[0] < speeds[1] < speeds[2],
          f"hp={hps} speed={speeds}")

    game.state = "title"
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_4))
    check("标题 3/4 进入单人或双人闯关",
          game.campaign and game.coop and len(game.players) == 2
          and game.stats["campaign"] and game.stats["difficulty"] == game.difficulty_name,
          f"coop={game.coop} players={len(game.players)} stats={game.stats['difficulty']}")
    game.shutdown()


def test_new_content(screen):
    from game.game import Game
    from game.enemy import Bulwark
    from game.bullet import Bullet
    from game import settings as S

    game = Game(screen, vision_mode="off", autoplay=False, mute=True, seed=41)
    game.start_game("solo")
    game.god_mode = True
    game.director.state = "done"
    game.enemies.clear()
    game.bullets.clear()

    spawned = []
    ok = True
    for kind in ("bulwark", "burrower", "bomber", "sniper", "guard"):
        e = game.spawn_enemy(kind)
        ok = ok and e is not None and len(e.frames) > 0 and e.rect.width > 10
        if e is not None:
            spawned.append(f"{kind}:{len(e.frames)}")
        for _ in range(24):
            game.update(1 / 60.0)
        game.draw()
    check("新增五类敌人可生成、更新与绘制", ok, ",".join(spawned))

    game.enemies.clear()
    shield = Bulwark(game.assets, 800, game.ground_y, game, facing=-1)
    game.enemies.append(shield)
    hp0, shield0 = shield.hp, shield.shield_hp
    front = types.SimpleNamespace(x=shield.x + 90, y=shield.y - 60, vx=900)
    shield.hit(1, front)
    check("壁垒坦克正面护盾吸收伤害",
          shield.hp == hp0 and shield.shield_hp == shield0 - 1,
          f"hp={shield.hp} shield={shield.shield_hp}/{shield0}")
    back = types.SimpleNamespace(x=shield.x - 60, y=shield.y - 60, vx=-900)
    shield.hit(1, back)
    check("壁垒坦克背后受击正常掉血", shield.hp == hp0 - 1,
          f"hp={shield.hp}/{hp0}")

    game.enemies.clear()
    bomb = Bullet(640, game.ground_y - 4, 0, 120, owner="enemy", bomb=True)
    game.bullets.add(bomb)
    bomb.update(1 / 60.0, game)
    check("轰炸弹触地引爆并消失", not bomb.alive and len(game.rings) > 0,
          f"alive={bomb.alive} rings={len(game.rings)}")

    game.enemies.clear()
    boss = game.spawn_enemy("arbiter")
    boss.x = game.width * 0.76
    boss.hp = int(boss.max_hp * 0.45)
    for _ in range(10):
        boss.update(1 / 60.0, game)
    game.draw()
    check("裁决者半血切换核心形态",
          boss is not None and boss.phase == 2 and len(boss.frames) == 4
          and boss.display_name == "裁决核心",
          f"phase={getattr(boss, 'phase', None)} name={getattr(boss, 'display_name', None)}")
    from game import profile
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "settings.json"
        game.persist = True
        game.profile_path = path
        game.high_score = 4321
        game.difficulty_index = len(S.DIFFICULTIES) - 1
        game.audio.set_muted(True)
        game.audio.set_music_volume(0.35)
        game._save_profile()
        loaded = profile.load(path)
        check("最高分/难度/静音/音量持久化",
              loaded == {"high_score": 4321, "difficulty": len(S.DIFFICULTIES) - 1,
                         "muted": True, "music_volume": 0.35},
              f"{loaded}")
        game.persist = False
        game.profile_path = None
        game.audio.set_muted(False)
    game.shutdown()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-game", action="store_true")
    args = parser.parse_args()
    screen = init_pygame()
    print(f"[env] Python {sys.version.split()[0]}  pygame {pygame.version.ver}")
    test_assets()
    vision_stats = test_vision_offline()
    print("[vision]", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in vision_stats.items()})
    test_vision_bridge()
    if not args.skip_game:
        test_game_flow(screen)
        test_coop_and_skills(screen)
        test_directional_jump(screen)
        test_campaign_and_difficulty(screen)
        test_new_content(screen)
    pygame.quit()
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} 项通过")
    if failed:
        for name, _, detail in failed:
            print(f"  FAILED: {name} {detail}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())