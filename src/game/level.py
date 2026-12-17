# -*- coding: utf-8 -*-
"""波次导演：街机 5 波与闯关 3 关的敌人配置、出生节奏与清场检测。"""
from . import settings as S

WAVES = [
    {
        "name": "霓虹街区",
        "sub": "清除巡逻机兵 · 注意后方与地下",
        "spawns": ["soldier", "rear:soldier", "burrow:burrower", "soldier",
                   "air:drone", "soldier"],
        "interval": 1.30,
        "max_alive": 3,
        "theme": "city",
    },
    {
        "name": "空中警戒",
        "sub": "警惕浮游无人机、狙击手与空降",
        "spawns": ["soldier", "air:drone", "sniper", "rear:soldier", "air:bomber",
                   "burrow:burrower", "drone"],
        "interval": 1.18,
        "max_alive": 4,
        "theme": "city",
    },
    {
        "name": "锈色洪流",
        "sub": "盾兵开路，敌人正从四面八方增援",
        "spawns": ["bulwark", "burrow:burrower", "drone", "rear:soldier", "bomber",
                   "soldier", "guard", "air:drone"],
        "interval": 1.04,
        "max_alive": 5,
        "theme": "highway",
    },
    {
        "name": "紫蜂来袭",
        "sub": "全域压制 · 守住阵地",
        "spawns": ["air:bomber", "rear:drone", "burrow:burrower", "guard", "sniper",
                   "air:drone", "bulwark", "rear:soldier"],
        "interval": 0.95,
        "max_alive": 5,
        "theme": "highway",
    },
    {
        "name": "铁幕",
        "sub": "BOSS 战 · 击破反应炉",
        "spawns": ["boss"],
        "interval": 0.5,
        "max_alive": 1,
        "theme": "core",
    },
]

# 闯关模式：3 关、每关 2 个波次，最后一关以新 BOSS「磁暴裁决者」收尾。
CAMPAIGN_WAVES = [
    {**WAVES[0], "stage": 1, "stage_name": "霓虹街区",
     "stage_sub": "第一关 · 突破外围封锁", "stage_wave": 1, "stage_waves": 2},
    {**WAVES[1], "stage": 1, "stage_name": "霓虹街区",
     "stage_sub": "第一关 · 突破外围封锁", "stage_wave": 2, "stage_waves": 2},
    {
        "name": "高架封锁",
        "sub": "重装盾兵与狙击手占据车道",
        "spawns": ["bulwark", "sniper", "rear:soldier", "air:drone",
                   "burrow:burrower", "soldier"],
        "interval": 1.08,
        "max_alive": 4,
        "stage": 2,
        "stage_name": "雨夜高架",
        "stage_sub": "第二关 · 穿越空中警戒",
        "stage_wave": 1,
        "stage_waves": 2,
        "theme": "highway",
    },
    {
        "name": "黄蜂空袭",
        "sub": "轰炸无人机与核心卫队加入战场",
        "spawns": ["air:bomber", "guard", "burrow:burrower", "sniper", "rear:soldier",
                   "air:drone", "bulwark"],
        "interval": 0.94,
        "max_alive": 5,
        "stage": 2,
        "stage_name": "雨夜高架",
        "stage_sub": "第二关 · 穿越空中警戒",
        "stage_wave": 2,
        "stage_waves": 2,
        "theme": "highway",
    },
    {
        "name": "核心卫队",
        "sub": "铁幕核心的最后一层防线",
        "spawns": ["guard", "bulwark", "sniper", "burrow:burrower", "air:bomber",
                   "rear:guard", "air:drone", "soldier"],
        "interval": 0.88,
        "max_alive": 5,
        "stage": 3,
        "stage_name": "铁幕核心",
        "stage_sub": "第三关 · 击破反应炉",
        "stage_wave": 1,
        "stage_waves": 2,
        "theme": "core",
    },
    {
        "name": "磁暴裁决者",
        "sub": "最终 BOSS · 击破裁决核心",
        "spawns": ["arbiter"],
        "interval": 0.5,
        "max_alive": 1,
        "stage": 3,
        "stage_name": "铁幕核心",
        "stage_sub": "第三关 · 击破反应炉",
        "stage_wave": 2,
        "stage_waves": 2,
        "theme": "core",
    },
]


class WaveDirector:
    def __init__(self, game):
        self.game = game
        self.campaign = bool(getattr(game, "campaign", False))
        self.waves = CAMPAIGN_WAVES if self.campaign else WAVES
        self.reset()

    def reset(self):
        self.index = 0
        self.queue = []
        self.spawn_timer = 0.0
        self.state = "intro"
        self.state_timer = 2.2
        self.current = self.waves[0]
        self.spawned = 0
        self.total = 0

    @property
    def wave_number(self):
        return min(self.index + 1, len(self.waves))

    @property
    def stage_number(self):
        return int(self.current.get("stage", 1))

    @property
    def stage_total(self):
        return int(self.waves[-1].get("stage", 1))

    @property
    def stage_wave(self):
        return int(self.current.get("stage_wave", self.index + 1))

    @property
    def stage_waves(self):
        return int(self.current.get("stage_waves", len(self.waves)))

    @property
    def is_boss_wave(self):
        return any(kind.split(":")[-1] in ("boss", "arbiter")
                   for kind in self.current.get("spawns", []))

    @property
    def wave_label(self):
        if self.campaign:
            return (f"STAGE {self.stage_number:02d}/{self.stage_total:02d}"
                    f" · WAVE {self.stage_wave}/{self.stage_waves}")
        return f"WAVE {self.wave_number:02d} / {len(self.waves):02d}"

    @property
    def wave_name(self):
        if self.campaign:
            return (f"{self.current.get('stage_name', self.current['name'])}"
                    f" · {self.current.get('stage_sub', self.current['sub'])}")
        return f"{self.current['name']} · {self.current['sub']}"

    def start(self):
        self.reset()
        self._enter_wave(0)

    def _spawn_interval(self):
        spec = getattr(self.game, "difficulty_spec", {})
        return max(0.25, self.current["interval"] * spec.get("spawn_interval", 1.0))

    def _max_alive(self):
        spec = getattr(self.game, "difficulty_spec", {})
        return max(1, int(self.current["max_alive"]) + spec.get("max_alive_delta", 0))

    def _enter_wave(self, index):
        self.index = index
        self.current = self.waves[index]
        self.queue = list(self.current["spawns"])
        self.spawned = 0
        self.total = len(self.queue)
        self.state = "intro"
        self.state_timer = 2.4 if self.campaign and index == 0 else (2.0 if index > 0 else 2.3)
        self.spawn_timer = 0.5
        self.game.set_theme(self.current.get("theme", "city"))
        if self.is_boss_wave:
            for p in getattr(self.game, "players", []):
                p.add_ammo(S.PLAYER_MAX_AMMO)

        if self.campaign:
            if self.stage_wave <= 1:
                title = f"STAGE {self.stage_number:02d}  {self.current['stage_name']}"
                sub = self.current.get("stage_sub", self.current["sub"])
            else:
                title = f"STAGE {self.stage_number:02d} · WAVE {self.stage_wave}  {self.current['name']}"
                sub = self.current["sub"]
        else:
            title = f"WAVE {self.wave_number:02d}  {self.current['name']}"
            sub = self.current["sub"]

        if self.is_boss_wave:
            sub += " · 弹药补满"
        self.game.show_banner(title, sub, 1.8,
                              color=S.MAGENTA if self.is_boss_wave else S.CYAN)
        self.game.audio.play("alarm" if self.is_boss_wave else "wave", 0.7)
        self.game.stats["wave"] = self.wave_number
        self.game.stats["stage"] = self.stage_number
        self.game.stats["stage_total"] = self.stage_total

    def _alive_count(self):
        # 已排队但尚未落地的预警也算“场上压力”，避免清场判定提前触发。
        return (sum(1 for e in self.game.enemies if e.alive)
                + len(getattr(self.game, "spawn_alerts", [])))

    def _next_wave(self):
        if self.index + 1 < len(self.waves):
            return self.waves[self.index + 1]
        return None

    def update(self, dt):
        if self.game.state != "playing" or self.state == "done":
            return
        if self.state == "intro":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "spawning"
                self.spawn_timer = 0.0
            return
        if self.state == "spawning":
            self.state_timer -= dt
            if self.queue and self._alive_count() < self._max_alive():
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    kind = self.queue.pop(0)
                    self.game.spawn_enemy(kind)
                    self.spawned += 1
                    self.spawn_timer = self._spawn_interval()
            if not self.queue and self._alive_count() == 0:
                nxt = self._next_wave()
                if self.campaign and nxt is not None and nxt.get("stage", 1) != self.stage_number:
                    self.state = "portal"
                    bonus = 800 * self.stage_number
                    self.game.add_score(bonus)
                    self.game.show_banner(f"STAGE {self.stage_number:02d} CLEAR",
                                          f"章节奖励 +{bonus} · 右侧传送门已开启", 2.6,
                                          color=S.MAGENTA)
                    self.game.open_stage_portal(self.index + 1)
                    self.game.audio.play("wave", 0.85)
                else:
                    self.state = "clear"
                    self.state_timer = 2.3
                    bonus = 300 * self.wave_number
                    self.game.add_score(bonus)
                    self.game.show_banner("WAVE CLEAR", f"清场奖励 +{bonus}", 2.0, color=S.CYAN)
                    self.game.audio.play("wave", 0.8)
            return
        if self.state == "portal":
            return
        if self.state == "clear":
            self.state_timer -= dt
            if self.state_timer <= 0:
                if self.index + 1 < len(self.waves):
                    self._enter_wave(self.index + 1)
                else:
                    self.state = "done"
                    self.game.on_victory()

    def force_wave(self, index):
        index = max(0, min(len(self.waves) - 1, index))
        self.game.enemies.clear()
        self.game.bullets.clear()
        self.game.spawn_alerts.clear()
        self._enter_wave(index)
        self.game.stats["wave"] = self.wave_number