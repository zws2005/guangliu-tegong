# -*- coding: utf-8 -*-
"""游戏主类：状态机、双人输入、技能、战斗结算、渲染与视觉模块接入。"""
import math
import random

import cv2
import pygame

from vision.cv_bridge import VisionBridge

from . import placeholder_art as ph
from . import profile
from . import settings as S
from .asset_bank import AssetBank
from .audio import AudioManager
from .autopilot import AutoPilot
from .bullet import Bullet, BulletPool
from .character import Player
from .controls import Intent
from .enemy import (Boss, BossArbiter, Bomber, Bulwark, Burrower, Drone, Guard,
                    Sniper, Soldier)
from .hud import HUD
from .level import WAVES, WaveDirector
from .particles import ParticleSystem
from .pickup import Pickup
from .scene import Scene


class Game:
    def __init__(self, screen, vision_mode="off", camera_index=0, autoplay=False,
                 mute=False, seed=2026, mode="solo", persist=False, profile_path=None):
        self.screen = screen
        self.width, self.height = screen.get_size()
        self.fullscreen = bool(screen.get_flags() & pygame.FULLSCREEN)
        self.ground_y = S.GROUND_Y
        self.persist = bool(persist)
        self.profile_path = (profile_path or profile.default_path()) if self.persist else None
        prefs = profile.load(self.profile_path) if self.persist else dict(profile.DEFAULTS)
        random.seed(seed)
        self.assets = AssetBank()
        self.audio = AudioManager()
        self.audio.set_music_volume(prefs["music_volume"])
        if mute or prefs.get("muted"):
            self.audio.set_muted(True)
        self.assets.bullet_player = self.assets.single("bullets/player_bullet.png", 14, ph.player_bullet)
        self.assets.bullet_enemy = self.assets.single("bullets/enemy_bullet.png", 24, ph.enemy_bullet)
        self.explosion_frames = self.assets.sheet("effects/explosion_sheet.png", 6, "explosion", 120)

        self.scene = Scene(self.assets, self.width, self.height, self.ground_y)
        self.hud = HUD(self.assets, self.width, self.height)
        self.particles = ParticleSystem(self.width, self.height)
        self.bullets = BulletPool()
        self.enemies = []
        self.spawn_alerts = []
        self.pickups = []
        self.explosions = []
        self.novas = []
        self.rings = []
        self.world = pygame.Surface((self.width, self.height)).convert()
        self._glow_cache = {}
        self.hurt_overlay = self._make_hurt_overlay()
        self.flash_surface = pygame.Surface((self.width, self.height))
        self.flash_surface.fill((235, 250, 255))

        self.title_art = None
        art = self.assets.background("ui/title_bg.png")
        if art is not None:
            self.title_art = self.scene._cover(art, self.width, self.height)

        self.vision = VisionBridge(
            enabled=vision_mode in ("camera", "synthetic"),
            camera_index=camera_index,
            synthetic=(vision_mode == "synthetic"),
        )
        self.vision_state = self.vision.poll()
        self._last_vision_jump = self.vision_state.jump_serial
        self.preview_surface = None
        self._preview_timer = 0.0
        self.show_cv_debug = False

        self.mode = mode if mode in ("solo", "coop") else "solo"
        self.difficulty_index = prefs["difficulty"]
        self.campaign = False
        self.players = [self._new_player(1)]
        self.player = self.players[0]
        self.director = WaveDirector(self)
        self.autoplay = autoplay
        self.bot = AutoPilot(self) if autoplay else None
        self.god_mode = False
        self.benchmark = False
        self._stress_timer = 0.0

        self.state = "title"
        self.title_hitboxes = []
        self.running = True
        self.score = 0
        self.combo = 1
        self.combo_timer = 0.0
        self.high_score = prefs["high_score"]
        self.frame_count = 0
        self.fps = 60.0
        self.play_time = 0.0
        self.tutorial_timer = 0.0
        self.trauma = 0.0
        self.hurt_flash = 0.0
        self.screen_flash = 0.0
        self.jump_requests = [False, False]
        self.victory_delay = 0.0
        self.portal = None
        self.transition = None
        self._ammo_relief = 0.0
        self.banner = None
        self.stats = self._fresh_stats()
        self.audio.start_music()
        if autoplay:
            self.start_game()

    # ---------- 生命周期 ----------
    @property
    def wave_label(self):
        return self.director.wave_label

    @property
    def wave_name(self):
        return self.director.wave_name

    @property
    def coop(self):
        return self.mode == "coop" and len(self.players) > 1

    @property
    def difficulty_spec(self):
        return S.DIFFICULTIES[self.difficulty_index]

    @property
    def difficulty_name(self):
        return self.difficulty_spec["name"]

    @property
    def enemy_bullet_speed(self):
        return S.ENEMY_BULLET_SPEED * self.difficulty_spec["bullet_speed"]

    def set_theme(self, theme):
        if getattr(self, "theme", None) == theme:
            return
        self.theme = theme
        self.scene.set_theme(theme)

    def _fresh_stats(self):
        return {"score": 0, "kills": 0, "max_combo": 1, "wave": 1,
                "stage": 1, "stage_total": 1, "time": 0.0, "damage": 0,
                "new_record": False, "mode": self.mode,
                "campaign": self.campaign, "difficulty": self.difficulty_name}

    def _new_player(self, index):
        if index == 2:
            x = self.width * 0.27
        else:
            x = self.width * (0.17 if self.mode == "coop" else 0.2)
        return Player(x, self.ground_y, self.assets, self, index=index)

    def start_game(self, mode=None, campaign=None):
        if mode in ("solo", "coop"):
            self.mode = mode
        if campaign is not None:
            self.campaign = bool(campaign)
        self.players = [self._new_player(1)]
        if self.mode == "coop":
            self.players.append(self._new_player(2))
        self.player = self.players[0]
        self.bullets.clear()
        self.enemies.clear()
        self.spawn_alerts.clear()
        self.pickups.clear()
        self.explosions.clear()
        self.novas.clear()
        self.rings.clear()
        self.particles.clear()
        self.score = 0
        self.combo = 1
        self.combo_timer = 0.0
        self.play_time = 0.0
        self.trauma = 0.0
        self.hurt_flash = 0.0
        self.screen_flash = 0.0
        self.victory_delay = 0.0
        self.portal = None
        self.transition = None
        self.god_mode = False
        self.benchmark = False
        self.set_theme("city")
        self.stats = self._fresh_stats()
        self.director = WaveDirector(self)
        self.state = "playing"
        self.jump_requests = [False, False]
        self.tutorial_timer = 14.0 if not self.autoplay else 0.0
        self._last_vision_jump = self.vision.poll().jump_serial
        self.bot = AutoPilot(self) if self.autoplay else None
        self._sync_music()
        self.director.start()

    def _sync_music(self):
        if self.state in ("title", "help"):
            track = "title"
        elif self.state == "playing":
            boss_active = any(getattr(e, "kind", "") == "boss" and e.alive for e in self.enemies)
            if boss_active or self.director.is_boss_wave:
                track = "boss"
            else:
                track = "coop" if self.mode == "coop" else "battle"
        elif self.state == "victory":
            track = "victory"
        elif self.state == "gameover":
            track = "gameover"
        else:
            return
        self.audio.play_music(track)

    def start_benchmark(self):
        self.start_game("solo", campaign=False)
        self.benchmark = True
        self.god_mode = True
        self.stats["wave"] = 5
        self.director.index = 4
        self.director.current = WAVES[4]
        self.director.state = "done"
        self.enemies.clear()
        self.bot = AutoPilot(self)
        self._stress_timer = 0.2
        boss = Boss(self.assets, self.width * 0.77, self.ground_y, self)
        boss.hp = boss.max_hp = 10 ** 9
        boss.state = "idle"
        self.enemies.append(boss)
        self.show_banner("PERFORMANCE TEST", "自动战斗 · 持续刷怪", 2.0, color=S.ORANGE)

    def _save_profile(self):
        if self.persist:
            profile.save(self.profile_path, self.high_score,
                         self.difficulty_index, self.audio.muted,
                         self.audio.music_volume)

    def shutdown(self):
        self._save_profile()
        try:
            self.vision.shutdown()
        finally:
            self.audio.shutdown()

    def toggle_fullscreen(self):
        """F11：全屏/窗口切换；逻辑分辨率始终为 1280×720，由 SCALED 适配显示器。"""
        want = not self.fullscreen
        scaled = getattr(pygame, "SCALED", 0)
        flags = scaled | (pygame.FULLSCREEN if want else 0)
        try:
            self.screen = pygame.display.set_mode((self.width, self.height), flags)
            self.fullscreen = want
        except pygame.error:
            try:
                self.screen = pygame.display.set_mode(
                    (self.width, self.height), pygame.FULLSCREEN if want else 0)
                self.fullscreen = want
            except pygame.error as exc:
                self.show_banner("显示模式切换失败", str(exc), 2.0, color=S.RED)
                return
        pygame.key.stop_text_input()
        self.show_banner("全屏模式" if self.fullscreen else "窗口模式", "F11 切换", 1.2,
                         color=S.CYAN)

    def return_to_title(self):
        self.state = "title"
        self.enemies.clear()
        self.spawn_alerts.clear()
        self.bullets.clear()
        self.pickups.clear()
        self.explosions.clear()
        self.novas.clear()
        self.rings.clear()
        self.particles.clear()
        self.portal = None
        self.transition = None
        self.victory_delay = 0.0
        self._sync_music()

    # ---------- 事件 ----------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
            return
        if e.type == pygame.WINDOWFOCUSGAINED:
            # 重新获得焦点时再次关闭文本输入，防止输入法恢复后吞掉按键。
            pygame.key.stop_text_input()
            return
        if e.type == pygame.KEYDOWN:
            key = e.key
            if key == pygame.K_F11:
                self.toggle_fullscreen()
                return
            if key == pygame.K_ESCAPE:
                if self.state == "title":
                    self.running = False
                elif self.state == "help":
                    self.state = "title"
                    self.audio.play("ui", 0.5)
                elif self.state == "playing":
                    self.state = "paused"
                    self._sync_vision_serial()
                    self.audio.play("ui", 0.6)
                elif self.state == "paused":
                    self.state = "playing"
                    self._sync_vision_serial()
                elif self.state == "stage_transition":
                    return
                else:
                    self.return_to_title()
                return
            if key in (pygame.K_h, pygame.K_F1) and self.state in ("title", "help"):
                self.state = "title" if self.state == "help" else "help"
                self.audio.play("ui", 0.6)
                return
            if key == pygame.K_m:
                muted = self.audio.toggle_mute()
                self._save_profile()
                self.show_banner("MUTED" if muted else "SOUND ON", "", 1.0, color=S.GREY)
                return
            if key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS,
                       pygame.K_MINUS, pygame.K_KP_MINUS):
                up = key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
                self.audio.set_music_volume(self.audio.music_volume + (0.05 if up else -0.05))
                self._save_profile()
                pct = int(round(self.audio.music_volume * 100))
                sub = "已静音，按 M 恢复" if self.audio.muted else "M 静音"
                self.show_banner(f"BGM {pct}%", sub, 1.0, color=S.GREY)
                return
            if key == pygame.K_v:
                self._toggle_vision()
                return
            if key == pygame.K_TAB:
                self.show_cv_debug = not self.show_cv_debug
                self.audio.play("ui", 0.5)
                return
            if key == pygame.K_r and self.state in ("playing", "paused", "gameover", "victory"):
                self.start_game()
                self.audio.play("ui", 0.6)
                return
            if key == pygame.K_d and self.state in ("title", "help"):
                self._cycle_difficulty()
                return
            if self.state == "title":
                if key in (pygame.K_1, pygame.K_KP1):
                    self.start_game("solo", campaign=False)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_2, pygame.K_KP2):
                    self.start_game("coop", campaign=False)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_3, pygame.K_KP3):
                    self.start_game("solo", campaign=True)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_4, pygame.K_KP4):
                    self.start_game("coop", campaign=True)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.start_game("solo", campaign=False)
                    self.audio.play("ui", 0.8)
                elif key == pygame.K_q:
                    self.running = False
            elif self.state == "help":
                if key in (pygame.K_1, pygame.K_KP1):
                    self.start_game("solo", campaign=False)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_2, pygame.K_KP2):
                    self.start_game("coop", campaign=False)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_3, pygame.K_KP3):
                    self.start_game("solo", campaign=True)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_4, pygame.K_KP4):
                    self.start_game("coop", campaign=True)
                    self.audio.play("ui", 0.8)
                elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.state = "title"
                    self.audio.play("ui", 0.5)
            elif self.state == "playing":
                if key in (pygame.K_SPACE, pygame.K_w):
                    self.jump_requests[0] = True
                elif key == pygame.K_UP and self.coop:
                    self.jump_requests[1] = True
                elif key == pygame.K_p:
                    self.state = "paused"
                    self._sync_vision_serial()
                    self.audio.play("ui", 0.6)
                elif key == pygame.K_k:
                    self.players[0].try_dash()
                elif key == pygame.K_l:
                    self.players[0].try_nova()
                elif key == pygame.K_i:
                    self.players[0].try_shield()
                elif self.coop and key in (pygame.K_2, pygame.K_KP2):
                    self.players[1].try_dash()
                elif self.coop and key in (pygame.K_3, pygame.K_KP3):
                    self.players[1].try_nova()
                elif self.coop and key in (pygame.K_4, pygame.K_KP4):
                    self.players[1].try_shield()
            elif self.state == "paused":
                if key in (pygame.K_p, pygame.K_RETURN, pygame.K_SPACE):
                    self.state = "playing"
                    self._sync_vision_serial()
                elif key == pygame.K_q:
                    self.return_to_title()
            elif self.state in ("gameover", "victory"):
                if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.start_game()
                    self.audio.play("ui", 0.8)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.state == "title":
                for rect, action in self.title_hitboxes:
                    if rect.collidepoint(e.pos):
                        self._activate_title_action(action)
                        return

    def _cycle_difficulty(self):
        self.difficulty_index = (self.difficulty_index + 1) % len(S.DIFFICULTIES)
        self._save_profile()
        self.audio.play("ui", 0.55)

    def _activate_title_action(self, action):
        if action == "help":
            self.state = "help"
            self.audio.play("ui", 0.7)
        elif action == "quit":
            self.running = False
        elif action == "difficulty":
            self._cycle_difficulty()
        elif action == "vision":
            self._toggle_vision()
        elif action in ("solo_arcade", "coop_arcade", "solo_campaign", "coop_campaign"):
            self.start_game("coop" if action.startswith("coop") else "solo",
                            campaign=action.endswith("campaign"))
            self.audio.play("ui", 0.8)

    def _sync_vision_serial(self):
        self._last_vision_jump = self.vision.poll().jump_serial

    def _toggle_vision(self):
        if self.vision.enabled:
            self.vision.stop()
            self.preview_surface = None
            self.vision_state = self.vision.poll()
            self.show_banner("VISION OFF", "已切换为键盘控制", 1.3, color=S.GREY)
            self.audio.play("ui", 0.6)
        else:
            self.show_banner("VISION ONLINE", "正在启动摄像头并校准...", 1.7, color=S.CYAN)
            self.vision.start()
            self.vision_state = self.vision.poll()
            self.preview_surface = None
            self._last_vision_jump = self.vision_state.jump_serial
            if self.vision.enabled:
                self.audio.play("wave", 0.5)
            else:
                self.audio.play("hurt", 0.4)
        self.update_vision_state()

    # ---------- 输入 ----------
    def _build_intent(self, dt, index=0):
        intent = Intent()
        keys = pygame.key.get_pressed()
        if index == 0:
            left, right = keys[pygame.K_a], keys[pygame.K_d]
            intent.move = -1 if left else (1 if right else 0)
            intent.shoot = bool(
                keys[pygame.K_j] or keys[pygame.K_z] or keys[pygame.K_LCTRL]
                or keys[pygame.K_RCTRL] or pygame.mouse.get_pressed()[0]
            )
        else:
            left, right = keys[pygame.K_LEFT], keys[pygame.K_RIGHT]
            intent.move = -1 if left else (1 if right else 0)
            intent.shoot = bool(keys[pygame.K_1] or keys[pygame.K_KP1])

        if index < len(self.jump_requests) and self.jump_requests[index]:
            intent.jump = True
            self.jump_requests[index] = False

        st = self.vision_state
        if index == 0 and self.vision.enabled and st.valid and st.status in (
                "TRACKING", "NO MOTION", "CALIBRATING"):
            if intent.move == 0 and not st.warmup:
                intent.move = st.move
            if st.jump_serial != self._last_vision_jump:
                intent.jump = True
                self._last_vision_jump = st.jump_serial
            if not st.warmup and intent.move == 0:
                target = self.camera_target()
                if target is not None:
                    self.player.facing = 1 if target.x >= self.player.x else -1
            if self.camera_fire_ready(st):
                intent.shoot = True

        if index == 0 and self.bot is not None:
            bi = self.bot.update(dt)
            if intent.move == 0:
                intent.move = bi.move
            intent.jump = intent.jump or bi.jump
            intent.shoot = intent.shoot or bi.shoot
        return intent

    def camera_target(self):
        """摄像头自动索敌：屏幕内最近的存活敌人。"""
        p = self.player
        if p is None or not p.alive:
            return None
        targets = [e for e in self.enemies if e.alive and 0 <= e.x <= self.width]
        if not targets:
            return None
        return min(targets, key=lambda e: abs(e.x - p.x))

    def camera_fire_ready(self, st=None):
        """摄像头自动开火：视觉稳定且前方屏幕有存活敌人时自动索敌射击。"""
        st = st or self.vision_state
        if not (self.vision.enabled and st.valid and not st.warmup
                and st.status in ("TRACKING", "NO MOTION", "CALIBRATING")):
            return False
        p = self.player
        if p is None or not p.alive:
            return False
        facing = p.facing or 1
        return any(e.alive and 0 <= e.x <= self.width and (e.x - p.x) * facing >= -24
                   for e in self.enemies)

    def update_vision_state(self):
        self.vision_state = self.vision.poll()

    # ---------- 索敌 / 射击 / 生成 ----------
    def living_players(self):
        return [p for p in self.players if p.alive]

    def nearest_player(self, origin):
        candidates = self.living_players() or self.players
        ox, oy = origin
        return min(candidates, key=lambda p: math.hypot(p.center[0] - ox, p.center[1] - oy))

    def aim_target(self, origin):
        return self.nearest_player(origin).center

    def player_fire(self, player=None):
        p = player or self.player
        facing = p.facing or 1
        ox, oy = p.gun_anchor()
        base_angle = 0.0 if facing > 0 else math.pi
        target = None
        best = 1e9
        for e in self.enemies:
            if not e.alive:
                continue
            # 只自动瞄准角色面朝的一侧；想打背后需要先用 A/D 转身。
            if (e.x - p.x) * facing < -24:
                continue
            ex, ey = e.center
            d = math.hypot(ex - ox, (ey - oy) * 1.15)
            if d < best:
                best = d
                target = (ex, ey)
        if target is None:
            angle = base_angle
        else:
            aim = math.atan2(target[1] - oy, target[0] - ox)
            delta = (aim - base_angle + math.pi) % math.tau - math.pi
            angle = base_angle + max(-1.15, min(1.15, delta))
        angle += random.uniform(-0.018, 0.018)
        p.aim_angle = angle
        p.aim_hold = 0.24
        tip = p.gun_tip(angle)
        p.muzzle_pos = (tip[0] + math.cos(angle) * 2, tip[1] + math.sin(angle) * 2)
        self.bullets.add(Bullet(tip[0] + math.cos(angle) * 6, tip[1] + math.sin(angle) * 6,
                                math.cos(angle) * S.PLAYER_BULLET_SPEED,
                                math.sin(angle) * S.PLAYER_BULLET_SPEED, "player", 1,
                                color=p.color, shooter=p.index))
        self.particles.sparks(p.muzzle_pos[0], p.muzzle_pos[1], p.color, 3)
        self.audio.play("shoot", 0.35)

    def _spawn_player(self):
        players = self.living_players()
        return random.choice(players) if players else self.player

    def spawn_enemy(self, kind):
        mode, base = "front", kind
        if isinstance(kind, str) and ":" in kind:
            head, rest = kind.split(":", 1)
            if head in ("front", "rear", "burrow", "air"):
                mode, base = head, rest
        ground = {"soldier", "bulwark", "burrower", "sniper", "guard"}
        airborne = {"drone", "bomber"}
        if mode == "rear" and base not in ground | airborne:
            mode, base = "front", base
        elif mode == "burrow" and base not in ("soldier", "burrower"):
            mode, base = "front", base
        elif mode == "air" and base not in airborne:
            mode, base = "front", base
        if mode in ("rear", "burrow", "air"):
            return self._queue_spawn(base, mode)
        return self._create_enemy(base, mode)

    def _queue_spawn(self, kind, mode):
        player = self._spawn_player()
        px = player.x
        if mode == "rear":
            y = (random.uniform(self.height * 0.30, self.height * 0.52)
                 if kind in ("drone", "bomber") else self.ground_y - 52)
            stop_x = max(80.0, min(self.width - 100.0,
                                   px - random.uniform(150, 260)))
            alert = {"kind": kind, "mode": mode, "x": -80.0, "y": y,
                     "stop_x": stop_x,
                     "timer": S.SPAWN_WARNING_REAR,
                     "duration": S.SPAWN_WARNING_REAR}
        elif mode == "burrow":
            x = px + random.choice((-1, 1)) * random.uniform(120, 260)
            x = max(80.0, min(self.width - 80.0, x))
            alert = {"kind": kind, "mode": mode, "x": x, "y": self.ground_y,
                     "timer": S.SPAWN_WARNING_BURROW,
                     "duration": S.SPAWN_WARNING_BURROW}
        else:
            x = px + random.choice((-1, 1)) * random.uniform(100, 220)
            x = max(90.0, min(self.width - 90.0, x))
            target_y = random.uniform(self.height * 0.30, self.height * 0.50)
            alert = {"kind": kind, "mode": mode, "x": x, "y": target_y,
                     "target_y": target_y,
                     "timer": S.SPAWN_WARNING_AIR,
                     "duration": S.SPAWN_WARNING_AIR}
        self.spawn_alerts.append(alert)
        self.audio.play("alarm", 0.16)
        return None

    def _create_enemy(self, kind, mode="front", alert=None):
        player = self._spawn_player()
        if kind == "soldier":
            if mode == "burrow":
                x = alert["x"]
                facing = 1 if player.x >= x else -1
                e = Soldier(self.assets, x, self.ground_y, self, facing=facing,
                            stop_x=x, move_dir=0, state="emerge")
                e.emerge_timer = e.emerge_duration
                e.y = self.ground_y + 82
                self.particles.burst(x, self.ground_y, S.ORANGE, 18, 230, 0.5, 3.2, 280,
                                     spread=(math.pi, math.tau))
                self.add_ring(x, self.ground_y, 70, S.ORANGE, 0.4, 2)
            elif mode == "rear":
                e = Soldier(self.assets, -80, self.ground_y, self, facing=1,
                            stop_x=alert["stop_x"], move_dir=1)
            else:
                e = Soldier(self.assets, self.width + 80, self.ground_y, self)
        elif kind == "drone":
            if mode == "air":
                facing = 1 if player.x >= alert["x"] else -1
                e = Drone(self.assets, alert["x"], 0, self, facing=facing,
                          from_air=True, target_y=alert["target_y"])
                self.particles.sparks(alert["x"], 30, S.MAGENTA, 10)
            elif mode == "rear":
                e = Drone(self.assets, -90, alert["y"], self, facing=1,
                          stop_x=alert["stop_x"])
            else:
                y = random.uniform(self.height * 0.3, self.height * 0.52)
                e = Drone(self.assets, self.width + 90, y, self)
        elif kind == "bomber":
            if mode == "air":
                facing = 1 if player.x >= alert["x"] else -1
                e = Bomber(self.assets, alert["x"], 0, self, facing=facing,
                           from_air=True, target_y=alert["target_y"])
                self.particles.sparks(alert["x"], 30, S.ORANGE, 10)
            elif mode == "rear":
                e = Bomber(self.assets, -90, alert["y"], self, facing=1,
                           stop_x=alert["stop_x"])
            else:
                y = random.uniform(self.height * 0.3, self.height * 0.50)
                e = Bomber(self.assets, self.width + 90, y, self)
        elif kind in ("bulwark", "burrower", "sniper"):
            cls = {"bulwark": Bulwark, "burrower": Burrower, "sniper": Sniper}[kind]
            if mode == "burrow":
                x = alert["x"]
                facing = 1 if player.x >= x else -1
                e = cls(self.assets, x, self.ground_y, self, facing=facing,
                        stop_x=x, move_dir=0, state="emerge")
                e.emerge_timer = e.emerge_duration
                e.y = self.ground_y + 82
                self.particles.burst(x, self.ground_y, S.ORANGE, 18, 230, 0.5, 3.2, 280,
                                     spread=(math.pi, math.tau))
                self.add_ring(x, self.ground_y, 70, S.ORANGE, 0.4, 2)
            elif mode == "rear":
                e = cls(self.assets, -80, self.ground_y, self, facing=1,
                        stop_x=alert["stop_x"], move_dir=1)
            else:
                e = cls(self.assets, self.width + 80, self.ground_y, self,
                        facing=-1, move_dir=-1)
        elif kind == "guard":
            if mode == "rear":
                e = Guard(self.assets, -80, self.ground_y, self, facing=1, move_dir=1)
            else:
                e = Guard(self.assets, self.width + 80, self.ground_y, self,
                          facing=-1, move_dir=-1)
        elif kind == "boss":
            e = Boss(self.assets, self.width + 200, self.ground_y, self)
        elif kind == "arbiter":
            e = BossArbiter(self.assets, self.width + 220, self.ground_y, self)
        else:
            return None
        spec = self.difficulty_spec
        if spec["enemy_hp"] != 1.0:
            e.max_hp = max(1, int(round(e.max_hp * spec["enemy_hp"])))
            e.hp = e.max_hp
        if spec["fire_interval"] != 1.0:
            for attr in ("fire_interval", "fire_cd", "attack_cd"):
                if hasattr(e, attr):
                    setattr(e, attr, getattr(e, attr) * spec["fire_interval"])
        self.enemies.append(e)
        if mode != "burrow":
            self.particles.sparks(e.x - 20, e.center[1],
                                  S.MAGENTA if kind == "drone" else S.ORANGE, 8)
        return e

    def _update_spawn_alerts(self, dt):
        if not self.spawn_alerts:
            return
        pending = []
        for alert in self.spawn_alerts:
            alert["timer"] -= dt
            if alert["timer"] > 0:
                pending.append(alert)
            else:
                self._create_enemy(alert["kind"], alert["mode"], alert)
        self.spawn_alerts = pending

    def add_score(self, points):
        self.score += int(points)
        self.stats["score"] = self.score
        return self.score

    def show_banner(self, text, sub="", duration=2.0, color=S.CYAN):
        self.banner = {"text": text, "sub": sub, "timer": duration, "total": duration, "color": color}

    # ---------- 传送门与关卡加载 ----------
    def open_stage_portal(self, next_index=None):
        final = next_index is None
        if final:
            stage = self.director.stage_total
            name = "全部关卡完成" if self.campaign else "街机通关"
            sub = ("进入光门完成最终结算" if self.campaign
                   else "进入光门查看街机结算")
        else:
            nxt = self.director.waves[next_index]
            stage = int(nxt.get("stage", 1))
            name = nxt.get("stage_name", nxt["name"])
            sub = nxt.get("stage_sub", "")
        self.portal = {
            "x": self.width * 0.86,
            "age": 0.0,
            "arm": 2.0,
            "dwell": 0.0,
            "next": next_index,
            "stage": stage,
            "name": name,
            "sub": sub,
            "final": final,
        }
        self.bullets.clear()
        s = self.height / 720.0
        self.add_ring(self.portal["x"], self.ground_y - 150 * s, 210 * s, S.CYAN, 0.7, 4)
        self.add_ring(self.portal["x"], self.ground_y - 150 * s, 120 * s, S.MAGENTA, 0.5, 3)
        self.particles.burst(self.portal["x"], self.ground_y - 140 * s, S.CYAN, 28, 420, 0.8, 4.0, -40,
                             spread=(0, math.tau), drag=1.6)
        self.shake(0.3)
        self.screen_flash = max(self.screen_flash, 0.14)
        print(f"[portal] opened: {'final' if final else 'stage'} {stage} '{name}' "
              f"at x={self.portal['x']:.0f}, arm={self.portal['arm']:.1f}s")

    def open_final_portal(self):
        self.open_stage_portal(None)

    def portal_rect(self):
        if not self.portal:
            return pygame.Rect(0, 0, 0, 0)
        s = self.height / 720.0
        left = int(self.portal["x"] - 75 * s)
        # 触发区延伸到屏幕右缘：玩家一路向右跑到墙边也能进入光门，
        # 不会从门框右侧擦过去后卡在门外。
        return pygame.Rect(left, int(self.ground_y - 250 * s),
                           max(0, self.width - left), int(250 * s))

    def begin_stage_transition(self):
        if not self.portal:
            return
        self.transition = {
            "timer": 0.0,
            "duration": 2.4,
            "next": self.portal["next"],
            "stage": self.portal["stage"],
            "name": self.portal["name"],
            "sub": self.portal["sub"],
            "final": self.portal.get("final", False),
        }
        self.portal = None
        self.spawn_alerts.clear()
        self.bullets.clear()
        for p in self.players:
            p.afterimages.clear()
        self.director.state = "transition"
        self.state = "stage_transition"
        if self.transition["final"]:
            print("[portal] player entered final portal: summarizing combat data")
        else:
            print(f"[portal] player entered: loading stage {self.transition['stage']} '{self.transition['name']}'")
        self.audio.play("wave", 0.9)

    def _reset_players_for_stage(self):
        for p in self.players:
            if p.index == 2:
                p.x = self.width * 0.27
            else:
                p.x = self.width * (0.17 if self.mode == "coop" else 0.2)
            p.y = self.ground_y
            p.vx = p.vy = 0.0
            p.on_ground = True
            p.facing = 1
            p.invuln = 1.0
            p.afterimages.clear()
            if p.alive:
                p.heal()
            else:
                p.revive(1)
            p.add_ammo(60)

    def _update_portal(self, dt):
        if not self.portal:
            return
        self.portal["age"] += dt
        self.portal["arm"] = max(0.0, self.portal["arm"] - dt)
        if self.portal["arm"] > 0:
            return
        box = self.portal_rect()
        inside = any(p.alive and p.rect.colliderect(box) for p in self.players)
        if not inside:
            self.portal["dwell"] = 0.0
            return
        self.portal["dwell"] += dt
        if self.portal["dwell"] >= 0.45:
            self.begin_stage_transition()

    def _update_stage_transition(self, dt):
        tr = self.transition
        tr["timer"] += dt
        self.scene.update(dt * 0.35)
        self.particles.update(dt)
        self._update_fx(dt)
        if tr["timer"] >= tr["duration"]:
            self.transition = None
            if tr.get("final"):
                self.director.state = "done"
                self._finish(victory=True)
                return
            self._reset_players_for_stage()
            self.director._enter_wave(tr["next"])
            self.state = "playing"

    def shake(self, amount):
        self.trauma = min(1.0, self.trauma + amount)

    def add_ring(self, x, y, radius, color, life=0.35, width=2, start=6):
        self.rings.append({"x": x, "y": y, "age": 0.0, "life": life,
                           "radius": radius, "start": start, "color": color, "width": width})
        if len(self.rings) > 30:
            self.rings = self.rings[-30:]

    def resolve_dash(self, player):
        box = pygame.Rect(0, 0, 150, 124)
        box.center = (int(player.x + player.dash_dir * 18), int(player.y - 58))
        for b in self.bullets.items:
            if not b.alive or b.owner != "enemy":
                continue
            if box.colliderect(b.rect()):
                b.alive = False
                self.particles.sparks(b.x, b.y, player.color, 4)
                if player._dash_bullet_gain < S.DASH_ENERGY_BULLET_CAP:
                    gained = player.add_energy(S.DASH_ENERGY_PER_BULLET)
                    player._dash_bullet_gain += gained
        for e in self.enemies:
            if not e.alive or id(e) in player._dash_hits:
                continue
            if box.colliderect(e.rect):
                player._dash_hits.add(id(e))
                ex, ey = e.center
                died = e.hit(S.DASH_DAMAGE)
                self.particles.burst(ex, ey, player.color, 10, 260, 0.4, 3.0, 120)
                self.add_ring(ex, ey, 44, player.color, 0.24, 2)
                if died:
                    self._kill_enemy(e)

    def activate_nova(self, player):
        cx, cy = player.center
        self.novas.append({"x": cx, "y": cy, "age": 0.0, "life": 0.55,
                           "radius": S.NOVA_RADIUS, "color": player.color})
        for e in list(self.enemies):
            if not e.alive:
                continue
            ex, ey = e.center
            if math.hypot(ex - cx, ey - cy) <= S.NOVA_RADIUS:
                died = e.hit(S.NOVA_DAMAGE)
                self.particles.burst(ex, ey, player.color, 10, 260, 0.45, 3.2, 160, drag=2)
                if died:
                    self._kill_enemy(e)
        for b in self.bullets.items:
            if b.alive and b.owner == "enemy" and math.hypot(b.x - cx, b.y - cy) <= S.NOVA_RADIUS:
                b.alive = False
                self.particles.sparks(b.x, b.y, player.color, 4)
        self.add_ring(cx, cy, S.NOVA_RADIUS * 2.0, player.color, 0.55, 4, 12)
        self.add_ring(cx, cy, S.NOVA_RADIUS * 1.15, S.WHITE, 0.35, 2, 8)
        self.particles.burst(cx, cy, player.color, 30, 430, 0.6, 4.4, 30, drag=2.1)
        self.particles.burst(cx, cy, S.WHITE, 12, 180, 0.35, 3.4, 0, drag=2)
        self.particles.text(cx, cy - 105, "PULSE NOVA", player.color, 0.85, 1.05)
        self.screen_flash = max(self.screen_flash, 0.16)
        self.shake(0.55)
        self.audio.play("nova", 0.85)

    # ---------- 主更新 ----------
    def update(self, dt):
        dt = max(0.0, min(0.05, dt))
        self.frame_count += 1
        if dt > 0:
            inst = 1.0 / dt
            self.fps = inst if self.fps <= 0 else self.fps * 0.92 + inst * 0.08
        self.update_vision_state()
        self._update_preview(dt)
        self.trauma = max(0.0, self.trauma - dt * 2.4)
        self.hurt_flash = max(0.0, self.hurt_flash - dt * 2.8)
        self.screen_flash = max(0.0, self.screen_flash - dt * 4.0)
        if self.banner:
            self.banner["timer"] -= dt
            if self.banner["timer"] <= 0:
                self.banner = None
        self._sync_music()

        if self.state == "title":
            self.scene.update(dt)
            self.particles.update(dt)
            return
        if self.state == "help":
            self.scene.update(dt * 0.35)
            self.particles.update(dt * 0.35)
            return
        if self.state == "paused":
            return
        if self.state == "stage_transition":
            self._update_stage_transition(dt)
            return

        self._update_fx(dt)
        if self.state in ("gameover", "victory"):
            self.scene.update(dt * 0.5)
            self.particles.update(dt)
            self._update_explosions(dt)
            return
        if self.state != "playing":
            return

        self.play_time += dt
        self.stats["time"] = round(self.play_time, 1)
        self.tutorial_timer = max(0.0, self.tutorial_timer - dt)
        if self.combo_timer > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.combo = 1

        for i, p in enumerate(self.players):
            if p.alive:
                p.update(dt, self._build_intent(dt, i), self)
        if not any(p.alive for p in self.players):
            self._trigger_game_over()
            return

        if self.benchmark:
            self._update_stress(dt)
        for e in list(self.enemies):
            if e.alive:
                e.update(dt, self)
        self.bullets.update(dt, self)
        for p in self.pickups:
            p.update(dt, self)
        self.scene.update(dt)

        self._handle_collisions()
        self.enemies = [e for e in self.enemies if e.alive]
        self.pickups = [p for p in self.pickups if p.alive]
        self.bullets.items = [b for b in self.bullets.items if b.alive]
        self.particles.update(dt)
        self._update_explosions(dt)

        if not self.benchmark:
            self._update_spawn_alerts(dt)
            self.director.update(dt)
            self._update_portal(dt)
            self._update_ammo_relief(dt)
        self.stats["wave"] = self.director.wave_number if hasattr(self, "director") else 1
        if self.victory_delay > 0:
            self.victory_delay -= dt
            if self.victory_delay <= 0:
                if self.director.index + 1 >= len(self.director.waves):
                    self.open_final_portal()
                    if self.campaign:
                        self.show_banner("ALL STAGES CLEAR",
                                         "最终传送门已开启 · 前往右侧光门完成结算", 3.2,
                                         color=S.CYAN)
                    else:
                        self.show_banner("ARCADE CLEAR",
                                         "最终传送门已开启 · 前往右侧光门查看结算", 3.2,
                                         color=S.CYAN)
                else:
                    self._finish(victory=True)

    def _update_fx(self, dt):
        for ring in self.rings:
            ring["age"] += dt
        self.rings = [r for r in self.rings if r["age"] < r["life"]]
        for nova in self.novas:
            nova["age"] += dt
        self.novas = [n for n in self.novas if n["age"] < n["life"]]

    def _update_stress(self, dt):
        self._stress_timer -= dt
        if self._stress_timer <= 0 and len(self.enemies) < 11:
            kind = random.choice(["soldier", "drone", "soldier", "drone", "soldier"])
            self.spawn_enemy(kind)
            self._stress_timer = 0.42
        for p in self.players:
            if p.hp < p.max_hp:
                p.hp = p.max_hp
            p.energy = S.ENERGY_MAX

    def _handle_collisions(self):
        # 玩家子弹 × 敌人
        for b in self.bullets.items:
            if not b.alive or b.owner != "player":
                continue
            for e in self.enemies:
                if not e.alive:
                    continue
                if b.rect().colliderect(e.rect):
                    b.alive = False
                    self.particles.sparks(b.x, b.y, b.color, 5)
                    self.add_ring(b.x, b.y, 24, b.color, 0.22, 1)
                    died = e.hit(b.damage, b)
                    self.audio.play("hit", 0.28)
                    if died:
                        self._kill_enemy(e)
                    break

        players = self.living_players()
        if not players:
            return
        # 敌方子弹 × 任一玩家
        for b in self.bullets.items:
            if not b.alive or b.owner != "enemy":
                continue
            for p in players:
                if b.rect().colliderect(p.rect):
                    if getattr(b, "bomb", False):
                        b.detonate(self, damage_players=False)
                    else:
                        b.alive = False
                        self.particles.sparks(b.x, b.y, S.MAGENTA, 5)
                    if self._hurt_player(p):
                        return
                    break
        # 敌人身体 × 玩家
        for e in self.enemies:
            if not e.alive:
                continue
            for p in self.living_players():
                if e.rect.colliderect(p.rect):
                    if self._hurt_player(p):
                        return
                    break
        # 补给 × 玩家（先到先得）
        for item in self.pickups:
            if not item.alive:
                continue
            for p in self.living_players():
                if item.rect.colliderect(p.rect):
                    if item.kind == "ammo":
                        gained = p.add_ammo(S.AMMO_PICKUP)
                        if gained <= 0:
                            continue
                        item.alive = False
                        self.particles.text(item.x, item.y - 30, f"+{gained} AMMO", S.ORANGE)
                        self.audio.play("ui", 0.45)
                        break
                    item.alive = False
                    healed = p.heal()
                    gained = p.add_energy(S.ENERGY_PER_PICKUP)
                    if healed:
                        self.show_banner(f"{self._tag(p)} REPAIR +1", "", 0.8, color=S.GREEN)
                        self.particles.text(item.x, item.y - 30, "+1 HP", S.GREEN)
                    elif gained > 0:
                        self.particles.text(item.x, item.y - 30, "+NEON", p.color)
                    else:
                        self.add_score(150)
                        self.particles.text(item.x, item.y - 30, "+150", S.CYAN)
                    self.audio.play("pickup", 0.7)
                    self.particles.burst(item.x, item.y - 15, S.CYAN, 12, 180, 0.5, 2.6, 120)
                    self.add_ring(item.x, item.y - 16, 44, S.CYAN, 0.35, 2)
                    break

    @staticmethod
    def _tag(player):
        return "P1" if player.index == 1 else "P2"

    def _hurt_player(self, player):
        if self.god_mode:
            return False
        if not player.take_hit(1):
            return False
        self.stats["damage"] += 1
        self.shake(0.5)
        self.hurt_flash = 1.0
        self.audio.play("hurt", 0.75)
        self.particles.burst(player.x, player.y - 50, S.RED, 12, 240, 0.5, 3.4, 260)
        self.add_ring(player.x, player.y - 52, 72, S.RED, 0.3, 2)
        if not player.alive:
            self.particles.explosion(player.x, player.y - 50, 1.1)
            if any(p.alive for p in self.players):
                self.show_banner(f"{self._tag(player)} DOWN", "另一名特工仍在战斗", 1.6, color=S.RED)
                self.audio.play("alarm", 0.5)
            else:
                self._trigger_game_over()
                return True
        return False

    def _kill_enemy(self, e):
        self.stats["kills"] += 1
        if self.combo_timer > 0:
            self.combo = min(9, self.combo + 1)
        else:
            self.combo = 1
        self.combo_timer = 2.6
        self.stats["max_combo"] = max(self.stats["max_combo"], self.combo)
        base = e.score_value
        points = int(base * self.combo * self.difficulty_spec["score"])
        self.add_score(points)
        for p in self.living_players():
            p.add_energy(S.ENERGY_PER_KILL)
        cx, cy = e.center
        self.particles.text(cx, cy, f"+{points}", S.ORANGE if self.combo > 1 else S.WHITE)
        big = e.kind == "boss"
        self.explosions.append({"x": cx, "y": cy, "age": 0.0, "delay": 0.0,
                                "scale": 2.2 if big else (0.9 if e.kind == "drone" else 1.0)})
        self.particles.explosion(cx, cy, 1.4 if big else 0.7, big=big)
        self.add_ring(cx, cy, 130 if big else 60, S.MAGENTA if big else S.ORANGE,
                      0.5 if big else 0.3, 3 if big else 2)
        self.audio.play("explosion", 0.9 if big else 0.5)
        self.shake(0.7 if big else 0.22)
        if e.kind == "boss":
            for p in self.players:
                p.invuln = max(p.invuln, 4.0)
            for other in self.enemies:
                if other is not e and other.alive:
                    other.alive = False
                    self.particles.explosion(other.center[0], other.center[1], 0.6)
            for i in range(7):
                self.explosions.append({
                    "x": cx + random.uniform(-120, 120),
                    "y": cy + random.uniform(-140, 80),
                    "age": 0.0, "delay": 0.10 * i, "scale": random.uniform(1.4, 2.4),
                })
            self.bullets.items = [b for b in self.bullets.items if b.owner == "player"]
            self.director.state = "done"
            self.victory_delay = 2.6
            self.screen_flash = max(self.screen_flash, 0.3)
            self.show_banner("BOSS DOWN",
                             f"{getattr(e, 'display_name', '铁幕')} 已失去动力",
                             2.4, color=S.MAGENTA)
            self.audio.play("alarm", 0.45)
            return
        if random.random() < S.AMMO_DROP_CHANCE:
            crate = Pickup(e.x, cy, self.assets, kind="ammo")
            crate.ground_y = self.ground_y
            self.pickups.append(crate)
        drop = 0.06 if e.kind == "soldier" else 0.12
        if random.random() < drop:
            p = Pickup(e.x, cy, self.assets)
            p.ground_y = self.ground_y
            self.pickups.append(p)

    def _update_ammo_relief(self, dt):
        if not self.players or any(p.ammo > 0 for p in self.players):
            self._ammo_relief = 0.0
            return
        if any(item.alive and item.kind == "ammo" for item in self.pickups):
            self._ammo_relief = 0.0
            return
        self._ammo_relief += dt
        if self._ammo_relief < 5.0:
            return
        self._ammo_relief = 0.0
        x = min(self.width - 90, max(90, self.players[0].x + 260))
        crate = Pickup(x, self.ground_y - 220, self.assets, kind="ammo")
        crate.ground_y = self.ground_y
        self.pickups.append(crate)
        self.show_banner("AMMO DROP", "弹药耗尽 · 补给已投放", 1.8, color=S.ORANGE)
        self.audio.play("ui", 0.5)

    def _update_explosions(self, dt):
        alive = []
        for ex in self.explosions:
            if ex["delay"] > 0:
                ex["delay"] -= dt
            else:
                ex["age"] += dt
            if ex["age"] < 0.55 or ex["delay"] > 0:
                alive.append(ex)
        self.explosions = alive

    def _trigger_game_over(self):
        if self.state in ("gameover", "victory"):
            return
        self.state = "gameover"
        for p in self.players:
            p.alive = False
        self.stats["wave"] = self.director.wave_number
        self.stats["stage"] = self.director.stage_number
        self.stats["stage_total"] = self.director.stage_total
        self.stats["campaign"] = self.campaign
        self.stats["difficulty"] = self.difficulty_name
        self.stats["score"] = self.score
        self.stats["time"] = round(self.play_time, 1)
        self.stats["new_record"] = self.score > self.high_score
        self.high_score = max(self.high_score, self.score)
        self._save_profile()
        for p in self.players:
            self.particles.explosion(p.x, p.y - 50, 1.3, big=True)
        self.shake(0.9)
        self._sync_music()

    def _finish(self, victory=False):
        if self.state in ("gameover", "victory"):
            return
        self.state = "victory" if victory else "gameover"
        self.stats["wave"] = self.director.wave_number
        self.stats["stage"] = self.director.stage_number
        self.stats["stage_total"] = self.director.stage_total
        self.stats["campaign"] = self.campaign
        self.stats["difficulty"] = self.difficulty_name
        self.stats["score"] = self.score
        self.stats["time"] = round(self.play_time, 1)
        self.stats["new_record"] = self.score > self.high_score
        self.high_score = max(self.high_score, self.score)
        self._save_profile()
        if victory:
            self.show_banner("MISSION CLEAR", "", 2.0, color=S.CYAN)
            for p in self.players:
                p.invuln = 99
            for _ in range(6):
                self.particles.burst(random.uniform(100, self.width - 100),
                                     random.uniform(120, self.height * 0.6),
                                     random.choice([S.CYAN, S.MAGENTA, S.ORANGE]),
                                     18, 260, 1.4, 3.4, 160)
        self._sync_music()

    def on_victory(self):
        self._finish(victory=True)

    # ---------- 视觉预览 ----------
    def _update_preview(self, dt):
        self._preview_timer -= dt
        st = self.vision_state
        if st.preview is None:
            return
        if self._preview_timer > 0:
            return
        self._preview_timer = 1.0 / 15.0
        try:
            rgb = cv2.cvtColor(st.preview, cv2.COLOR_BGR2RGB)
            surf = pygame.image.frombuffer(rgb.tobytes(), (rgb.shape[1], rgb.shape[0]), "RGB")
            self.preview_surface = surf.convert()
        except (cv2.error, pygame.error, ValueError):
            self.preview_surface = None

    # ---------- 特效 ----------
    def _make_hurt_overlay(self):
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        band = max(40, int(self.height * 0.16))
        for i in range(band):
            a = int(125 * (1 - i / band) ** 2)
            pygame.draw.line(surf, (190, 26, 42, a), (0, i), (self.width, i))
            pygame.draw.line(surf, (190, 26, 42, a), (0, self.height - 1 - i),
                             (self.width, self.height - 1 - i))
        return surf

    def _glow(self, surface, x, y, radius, color, alpha=100):
        radius = max(4, int(radius))
        key = (radius, color, int(alpha))
        sprite = self._glow_cache.get(key)
        if sprite is None:
            size = radius * 2
            sprite = pygame.Surface((size, size), pygame.SRCALPHA)
            layers = 6
            # BLEND_RGB_ADD 会忽略 alpha，因此这里把亮度预乘进 RGB，
            # 否则整块圆盘会被全亮度相加，角色会糊成光团。
            for i in range(layers, 0, -1):
                r = max(1, int(radius * i / layers))
                k = max(0.0, 1.0 - (i - 1) / layers) ** 2
                val = alpha / 255.0 * k
                c = tuple(max(0, min(255, int(ch * val))) for ch in color)
                pygame.draw.circle(sprite, c, (radius, radius), r)
            self._glow_cache[key] = sprite
        surface.blit(sprite, (int(x - radius), int(y - radius)), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_glows(self, surface):
        for p in self.living_players():
            self._glow(surface, p.x, p.y - 58, 28, p.color, 32)
            if p.muzzle > 0:
                self._glow(surface, p.muzzle_pos[0], p.muzzle_pos[1], 24, p.color, 110)
            if p.shield_timer > 0:
                self._glow(surface, p.x, p.y - 52, 66, p.color, 26)
        for b in self.bullets.items:
            if b.alive:
                self._glow(surface, b.x, b.y, 13 if b.owner == "enemy" else 10,
                           S.MAGENTA if b.owner == "enemy" else b.color, 70)
        for item in self.pickups:
            if item.alive:
                self._glow(surface, item.x, item.y - 18, 26, S.CYAN, 50)
        for ex in self.explosions:
            if ex["delay"] <= 0:
                self._glow(surface, ex["x"], ex["y"], 54 * min(1.4, ex["scale"]), S.ORANGE, 55)
        for nova in self.novas:
            k = nova["age"] / nova["life"]
            self._glow(surface, nova["x"], nova["y"], nova["radius"] * 0.55,
                       nova["color"], int(60 * (1 - k)))
        for e in self.enemies:
            if e.alive and getattr(e, "kind", "") == "boss":
                self._glow(surface, e.center[0], e.center[1], 92, S.CYAN, 22)

    def _draw_screen_fx(self, screen):
        if self.hurt_flash > 0:
            self.hurt_overlay.set_alpha(int(255 * min(1.0, self.hurt_flash)))
            screen.blit(self.hurt_overlay, (0, 0))
            if self.hurt_flash > 0.45:
                for i in range(5):
                    y = random.randint(0, self.height - 4)
                    bar = pygame.Surface((self.width, random.choice([2, 3, 6])), pygame.SRCALPHA)
                    bar.fill((*random.choice([S.MAGENTA, S.CYAN, S.RED]), random.randint(20, 55)))
                    screen.blit(bar, (random.randint(-30, 30), y))
        if self.screen_flash > 0:
            self.flash_surface.set_alpha(int(150 * min(1.0, self.screen_flash / 0.16)))
            screen.blit(self.flash_surface, (0, 0))

    # ---------- 渲染 ----------
    def draw(self):
        if self.state in ("title", "help"):
            if self.title_art is not None:
                self.screen.blit(self.title_art, (0, 0))
            else:
                self.scene.draw_back(self.screen)
                self.scene.draw_ground(self.screen)
            self.scene.draw_vignette(self.screen)
            self.hud.draw(self.screen, self)
            return

        if self.trauma > 0.02:
            self._draw_world(self.world)
            self.screen.fill(S.DARK)
            mag = int((self.trauma ** 2) * 14)
            ox = random.randint(-mag, mag)
            oy = random.randint(-mag, mag)
            self.screen.blit(self.world, (ox, oy))
            self.scene.draw_vignette(self.screen)
        else:
            self._draw_world(self.screen)
            self.scene.draw_vignette(self.screen)
        self.hud.draw(self.screen, self)
        if self.state == "playing":
            self._draw_portal_hud(self.screen)
            self._draw_screen_fx(self.screen)
        if self.state == "stage_transition":
            self._draw_stage_transition(self.screen)

    def _draw_portal(self, surface):
        if not self.portal:
            return
        t = self.portal["age"]
        cx = int(self.portal["x"])
        base = int(self.ground_y)
        pulse = 0.5 + 0.5 * math.sin(t * 4.6)
        s = self.height / 720.0

        def mix(a, b, k):
            return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

        # 大范围辉光让光门在霓虹背景上也能被立刻看见
        self._glow(surface, cx, base - 190 * s, int((168 + 12 * pulse) * s), S.CYAN, 78)
        self._glow(surface, cx, base - 190 * s, int((118 + 10 * pulse) * s), S.MAGENTA, 62)

        aw = max(8, int(30 * s))
        for i in range(3):
            ax = cx - int(214 * s) + i * int(44 * s)
            alpha = 70 + int(150 * (0.5 + 0.5 * math.sin(t * 6.0 - i * 1.1)))
            arrow = pygame.Surface((aw, aw), pygame.SRCALPHA)
            pygame.draw.polygon(arrow, (*S.CYAN, alpha),
                                [(aw // 10, aw // 6), (aw * 4 // 5, aw // 2),
                                 (aw // 10, aw * 5 // 6)])
            surface.blit(arrow, (ax, base - int(40 * s)))

        layer = pygame.Surface((360, 450), pygame.SRCALPHA)
        # 外层扩散光圈
        for i in range(7):
            k = i / 6
            w = int(262 + 70 * k)
            h = int(386 + 54 * k)
            pygame.draw.ellipse(layer, (*S.CYAN, int(12 + 8 * pulse)),
                                (180 - w // 2, 250 - h // 2, w, h), 0)
        # 深色门框，保证亮色背景上仍有对比
        pygame.draw.ellipse(layer, (3, 7, 18, 240), (55, 60, 250, 380))
        # 由外到内逐层提亮的能量面：暗蓝 → 青 → 白，避免中间调发灰
        for i in range(14, 0, -1):
            k = i / 14.0
            w = int(232 * k)
            h = int(362 * k)
            t = 1.0 - k
            col = mix((5, 24, 44), (78, 238, 255), min(1.0, t * 1.7))
            if t > 0.72:
                col = mix(col, (240, 255, 255), (t - 0.72) / 0.28)
            pygame.draw.ellipse(layer, col, (180 - w // 2, 250 - h // 2, w, h))
        # 内部反向旋转的涡流弧线
        for i in range(3):
            rect = (180 - 44 - i * 16, 250 - 84 - i * 24, 88 + i * 32, 168 + i * 48)
            start = -t * (2.0 + i * 0.6) + i * 1.9
            pygame.draw.arc(layer, (*S.CYAN, 130 - i * 25), rect, start, start + 1.35, 3)
        pygame.draw.ellipse(layer, (245, 255, 255), (180 - 24, 250 - 46, 48, 92))
        # 门框三层描边
        pygame.draw.ellipse(layer, (*S.MAGENTA, 220), (48, 52, 264, 396), 3)
        pygame.draw.ellipse(layer, (*S.CYAN, 245), (55, 60, 250, 380), 7)
        pygame.draw.ellipse(layer, (*S.WHITE, 210), (66, 72, 228, 356), 2)
        # 旋转能量弧
        for i in range(4):
            rect = (58 - i * 8, 64 - i * 10, 244 + i * 16, 372 + i * 20)
            start = t * (1.7 + i * 0.35) + i * 1.4
            col = S.WHITE if i % 2 == 0 else S.MAGENTA
            pygame.draw.arc(layer, (*col, 235 - i * 30), rect, start, start + 1.15, 5)
        # 沿门框旋转的粒子
        for i in range(16):
            a = t * 1.8 + i * math.tau / 16
            rx = 116 + 9 * math.sin(t * 2.1 + i * 0.7)
            ry = 178 + 12 * math.cos(t * 1.6 + i * 0.5)
            px = 180 + math.cos(a) * rx
            py = 250 + math.sin(a) * ry
            col = S.WHITE if i % 2 == 0 else S.CYAN
            pygame.draw.circle(layer, (*col, 210), (int(px), int(py)),
                               3 if i % 3 == 0 else 2)
        if abs(s - 1.0) > 0.01:
            layer = pygame.transform.smoothscale(
                layer, (max(1, int(360 * s)), max(1, int(450 * s))))
        surface.blit(layer, (cx - int(180 * s), base - int(440 * s)))

        if self.portal.get("final"):
            title = "EXIT PORTAL"
            detail = ("MISSION COMPLETE · 全部关卡完成" if self.campaign
                      else "ARCADE COMPLETE · 街机通关")
        else:
            title = "NEXT STAGE"
            detail = f"STAGE {self.portal['stage']:02d}  {self.portal['name']}"
        self.hud.text(surface, title, 13, S.CYAN, (cx, base - int(404 * s)),
                      anchor="midbottom", bold=True, glow=80)
        self.hud.text(surface, detail,
                      19, S.WHITE, (cx, base - int(380 * s)), anchor="midbottom", bold=True, glow=45)

        prompt = "走入光门并停留片刻" if self.portal["arm"] <= 0 else "传送门稳定中..."
        f = self.hud._font(14, True)
        tw = f.size(prompt)[0]
        pw, ph = tw + int(34 * s), max(20, int(28 * s))
        px, py = cx - pw // 2, base + int(12 * s)
        pill = pygame.Surface((pw, ph), pygame.SRCALPHA)
        pygame.draw.rect(pill, (4, 10, 20, 225), pill.get_rect(),
                         border_radius=max(4, int(8 * s)))
        pygame.draw.rect(pill, (*S.CYAN, 210), pill.get_rect(),
                         max(1, int(2 * s)), border_radius=max(4, int(8 * s)))
        surface.blit(pill, (px, py))
        self.hud.text(surface, prompt, 14, S.CYAN, (cx, py + ph // 2),
                      anchor="center", bold=True, glow=35)

    def _draw_portal_hud(self, screen):
        if not self.portal or self.state != "playing":
            return
        pulse = 0.5 + 0.5 * math.sin(self.portal["age"] * 5.0)
        if self.portal.get("final"):
            txt = "→ 最终传送门已开启 · 走入光门完成结算"
        else:
            txt = (f"→ 右侧传送门已开启 · 走入光门前往 "
                   f"STAGE {self.portal['stage']:02d} {self.portal['name']}")
        s = self.height / 720.0
        f = self.hud._font(14, True)
        tw = f.size(txt)[0]
        w, h = tw + int(46 * s), int(36 * s)
        x, y = self.width / 2 - w / 2, int(82 * s)
        self.hud.panel(screen, x, y, w, h)
        border = (int(60 + 110 * pulse), int(210 + 40 * pulse), 255)
        pygame.draw.rect(screen, border, (int(x), int(y), int(w), int(h)),
                         max(1, int(2 * s)), border_radius=max(6, int(10 * s)))
        self.hud.text(screen, txt, 14, S.WHITE, (self.width / 2, y + h / 2),
                      anchor="center", bold=True, glow=45)

    def _draw_stage_transition(self, surface):
        tr = self.transition
        if not tr:
            return
        k = max(0.0, min(1.0, tr["timer"] / tr["duration"]))
        fade = max(0.0, min(1.0, tr["timer"] / 0.25))
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((3, 7, 14, int(236 * fade)))
        surface.blit(overlay, (0, 0))
        cx, cy = self.width // 2, int(self.height * 0.42)
        t = tr["timer"]
        self._glow(surface, cx, cy, int(150 + 14 * math.sin(t * 5.0)), S.CYAN, 38)
        layer = pygame.Surface((360, 360), pygame.SRCALPHA)
        for i in range(3):
            span = 280 - i * 50
            rect = (180 - span // 2, 180 - span // 2, span, span)
            pygame.draw.arc(layer, (*S.CYAN, 200 - i * 50), rect,
                            t * 1.9 + i * 2.0, t * 1.9 + i * 2.0 + 1.9, 3)
            pygame.draw.arc(layer, (*S.MAGENTA, 140), rect,
                            -t * 1.3 + i * 1.7, -t * 1.3 + i * 1.7 + 1.2, 2)
        d = int(22 + 5 * (0.5 + 0.5 * math.sin(t * 7.0)))
        pygame.draw.polygon(layer, (*S.WHITE, 220),
                            [(180, 180 - d), (180 + d, 180), (180, 180 + d), (180 - d, 180)])
        pygame.draw.polygon(layer, (*S.CYAN, 190),
                            [(180, 180 - d // 2), (180 + d // 2, 180),
                             (180, 180 + d // 2), (180 - d // 2, 180)], 2)
        surface.blit(layer, (cx - 180, cy - 180))
        final = tr.get("final", False)
        if final:
            heading = "ALL STAGES CLEAR" if self.campaign else "ARCADE CLEAR"
            detail = ("MISSION COMPLETE · 全部关卡完成" if self.campaign
                      else "ARCADE COMPLETE · 街机通关")
            sub = ("3 个关卡全部肃清 · 正在生成最终结算" if self.campaign
                   else "5 波敌人全部肃清 · 正在生成街机结算")
        else:
            heading = "STAGE CLEAR"
            detail = f"STAGE {tr['stage']:02d}  {tr['name']}"
            sub = tr.get("sub", "")
        self.hud.text(surface, heading, 16, S.CYAN,
                      (cx, cy - 165), anchor="midbottom", bold=True, glow=100)
        self.hud.text(surface, detail, 30, S.WHITE,
                      (cx, cy + 150), anchor="midtop", bold=True, glow=80)
        self.hud.text(surface, sub, 13, S.CYAN, (cx, cy + 192),
                      anchor="midtop")
        if final:
            if k < 0.35:
                status = "正在校验战斗记录 / VERIFYING COMBAT LOG"
            elif k < 0.75:
                status = "正在汇总战斗数据 / SUMMARIZING RESULTS"
            else:
                status = "结算数据就绪 / READY"
        elif k < 0.35:
            status = "正在锁定传送坐标 / LOCKING COORDINATES"
        elif k < 0.75:
            status = "正在载入下一关场景 / LOADING NEXT STAGE"
        else:
            status = "同步完成 / SYNC COMPLETE"
        self.hud.text(surface, status, 13, S.WHITE, (cx, cy + 224),
                      anchor="midtop", alpha=220)
        bar_w, bar_h = 460, 8
        bx, by = cx - bar_w // 2, cy + 258
        pygame.draw.rect(surface, (24, 42, 54), (bx, by, bar_w, bar_h), border_radius=4)
        fill = int(bar_w * k)
        if fill:
            pygame.draw.rect(surface, S.CYAN, (bx, by, fill, bar_h), border_radius=4)
        for i in range(11):
            x = bx + bar_w * i // 10
            pygame.draw.line(surface, (80, 140, 150), (x, by - 5), (x, by - 1), 1)
        self.hud.text(surface, f"{int(k * 100):02d}%", 13, S.CYAN,
                      (cx, by + 16), anchor="midtop", bold=True)

    def _draw_spawn_alerts(self, surface):
        if not self.spawn_alerts:
            return
        s = self.height / 720.0
        colors = {"rear": S.RED, "burrow": S.ORANGE, "air": S.MAGENTA}
        ticks = pygame.time.get_ticks() / 1000.0
        for alert in self.spawn_alerts:
            mode = alert["mode"]
            color = colors.get(mode, S.ORANGE)
            pulse = 0.5 + 0.5 * math.sin(ticks * 9.0)
            x, y = int(alert["x"]), int(alert["y"])
            if mode == "burrow":
                gy = int(self.ground_y)
                r = int((30 + 12 * pulse) * s)
                layer = pygame.Surface((r * 2 + 20, int(44 * s)), pygame.SRCALPHA)
                pygame.draw.ellipse(layer, (*color, 45), (10, int(10 * s), r * 2, int(19 * s)))
                pygame.draw.ellipse(layer, (*color, 220), (10, int(10 * s), r * 2, int(19 * s)), 2)
                surface.blit(layer, (x - r - 10, gy - int(20 * s)))
                for i in range(5):
                    a = math.pi + i * math.pi / 4
                    inner = (x + math.cos(a) * 10 * s, gy + math.sin(a) * 5 * s)
                    outer = (x + math.cos(a) * (24 + 9 * pulse) * s,
                             gy + math.sin(a) * (10 + 4 * pulse) * s)
                    pygame.draw.line(surface, color, inner, outer, 2)
                for i in range(3):
                    yy = gy - int((26 + i * 10) * s)
                    pygame.draw.lines(surface, color, False, [
                        (x - int(8 * s), yy + int(7 * s)),
                        (x, yy),
                        (x + int(8 * s), yy + int(7 * s))], 2)
            elif mode == "air":
                gy = int(self.ground_y)
                step = max(8, int(18 * s))
                for yy in range(0, max(0, y), step):
                    if (yy // step) % 2 == 0:
                        pygame.draw.line(surface, (120, 32, 88), (x, yy),
                                         (x, min(y, yy + step // 2)), 2)
                r = int((20 + 8 * pulse) * s)
                pygame.draw.circle(surface, color, (x, y), r, 2)
                pygame.draw.circle(surface, S.WHITE, (x, y), max(2, int(4 * s)))
                pygame.draw.line(surface, color, (x - r, y), (x + r, y), 1)
                pygame.draw.line(surface, color, (x, y - r), (x, y + r), 1)
                for i in range(3):
                    yy = y - int((32 + i * 10) * s)
                    pygame.draw.lines(surface, color, False, [
                        (x - int(7 * s), yy + int(6 * s)),
                        (x, yy),
                        (x + int(7 * s), yy + int(6 * s))], 2)
                pygame.draw.ellipse(surface, color, (x - int(30 * s), gy - int(7 * s),
                                                     int(60 * s), int(14 * s)), 1)
            else:
                x = int(26 * s)
                pygame.draw.line(surface, color, (x, y - int(34 * s)),
                                 (x, y + int(34 * s)), 2)
                for i in range(3):
                    yy = y - int(12 * s) + i * int(12 * s)
                    pygame.draw.polygon(surface, color, [
                        (x + int(5 * s), yy - int(5 * s)),
                        (x + int(17 * s), yy),
                        (x + int(5 * s), yy + int(5 * s))])

    def _draw_world(self, surface):
        self.scene.draw_back(surface)
        self.scene.draw_ground(surface)
        self._draw_portal(surface)
        self._draw_spawn_alerts(surface)
        for p in self.pickups:
            p.draw(surface)
        for e in self.enemies:
            e.draw(surface)
        for p in sorted(self.players, key=lambda pl: pl.index, reverse=True):
            p.draw(surface)
        self.bullets.draw(surface, self.assets)
        for ex in self.explosions:
            if ex["delay"] > 0 or not self.explosion_frames:
                continue
            idx = min(len(self.explosion_frames) - 1, int(ex["age"] / 0.08))
            img = self.explosion_frames[idx]
            if ex["scale"] != 1.0:
                w = max(8, int(img.get_width() * ex["scale"]))
                h = max(8, int(img.get_height() * ex["scale"]))
                img = pygame.transform.smoothscale(img, (w, h))
            surface.blit(img, img.get_rect(center=(int(ex["x"]), int(ex["y"]))))
        self.particles.draw(surface, self.assets.font)
        self._draw_rings(surface)
        self._draw_glows(surface)

    def _draw_rings(self, surface):
        for nova in self.novas:
            k = max(0.0, min(1.0, nova["age"] / nova["life"]))
            radius = int(30 + (nova["radius"] - 30) * (1 - (1 - k) ** 2))
            alpha = int(190 * (1 - k))
            layer = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
            c = radius + 4
            pygame.draw.circle(layer, (*nova["color"], max(0, alpha // 4)), (c, c), radius)
            pygame.draw.circle(layer, (*nova["color"], alpha), (c, c), radius, 3)
            if radius > 24:
                pygame.draw.circle(layer, (*S.WHITE, alpha // 2), (c, c), max(8, radius - 12), 1)
            surface.blit(layer, (int(nova["x"] - c), int(nova["y"] - c)))
        for ring in self.rings:
            k = max(0.0, min(1.0, ring["age"] / ring["life"]))
            radius = int(ring["start"] + (ring["radius"] - ring["start"]) * (1 - (1 - k) ** 2))
            alpha = int(200 * (1 - k))
            if radius < 2:
                continue
            layer = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            c = radius + 2
            color = ring["color"]
            pygame.draw.circle(layer, (*color, alpha), (c, c), radius, max(1, ring["width"]))
            surface.blit(layer, (int(ring["x"] - c), int(ring["y"] - c)))