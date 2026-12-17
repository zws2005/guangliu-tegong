# -*- coding: utf-8 -*-
"""全局配置。

分辨率为可选项：main.py 解析 --resolution 后调用 init()，
其余模块通过 ``settings.WIDTH`` 等模块属性读取，保证切换分辨率时布局同步刷新。
"""
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # PyInstaller 单文件运行时，资源被解压到 _MEIPASS；源码运行时位于项目根目录。
    BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    BASE_DIR = Path(__file__).resolve().parents[2]
ASSETS_DIR = BASE_DIR / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
AUDIO_DIR = ASSETS_DIR / "audio"
DOCS_DIR = BASE_DIR / "docs"
DEMO_DIR = BASE_DIR / "demo"

VERSION = "v2.5"

MUSIC_VOLUME_DEFAULT = 0.55

WIDTH = 1280
HEIGHT = 720
FPS = 60
GROUND_Y = 610

# 调色板：整份代码只使用这一套颜色，保证画面统一
NAVY = (16, 26, 43)
NAVY_LIGHT = (28, 44, 68)
CYAN = (53, 242, 230)
CYAN_DIM = (30, 130, 140)
MAGENTA = (255, 62, 157)
ORANGE = (255, 122, 61)
RED = (255, 78, 78)
GREEN = (96, 235, 154)
WHITE = (232, 244, 250)
GREY = (122, 144, 166)
DARK = (8, 12, 22)

# 玩法参数
PLAYER_SPEED = 360.0
PLAYER_ACCEL = 3000.0
PLAYER_FRICTION = 3400.0
PLAYER_AIR_FRICTION = 900.0       # 空中松开方向后保留横向惯性，方向跳才能拉开距离
PLAYER_JUMP_VY = -780.0
PLAYER_JUMP_HSPEED = 520.0        # 方向 + 跳跃时的前/后跳水平冲量
PLAYER_JUMP_BOOST_TIME = 0.20
PLAYER_COYOTE_TIME = 0.10
PLAYER_JUMP_BUFFER = 0.12
GRAVITY = 2300.0
PLAYER_HITBOX_W = 38
PLAYER_HITBOX_H = 82
PLAYER_SPRITE_H = 116
PLAYER_MAX_HP = 5
PLAYER_START_HP = 3
INVULN_TIME = 1.5
PLAYER_FIRE_CD = 0.125
PLAYER_BULLET_SPEED = 1450.0
PLAYER_START_AMMO = 120
PLAYER_MAX_AMMO = 240
AMMO_PICKUP = 30
AMMO_DROP_CHANCE = 0.30
ENEMY_BULLET_SPEED = 330.0

# NEON 技能系统（单人 / 双人共用）
ENERGY_MAX = 100.0
ENERGY_START = 60.0
ENERGY_REGEN = 2.6          # 每秒自动回复
ENERGY_PER_KILL = 8.0
DASH_COST = 10.0
DASH_CD = 1.6
DASH_TIME = 0.22
DASH_SPEED = 1150.0
DASH_INVULN = 0.50
DASH_DAMAGE = 2
DASH_ENERGY_PER_BULLET = 1.0
DASH_ENERGY_BULLET_CAP = 5.0
NOVA_COST = 45.0
NOVA_CD = 1.2
NOVA_RADIUS = 230.0
NOVA_DAMAGE = 30
SHIELD_COST = 30.0
SHIELD_CD = 8.0
SHIELD_TIME = 2.6
ENERGY_PER_PICKUP = 22.0

SOLDIER_HP = 3
DRONE_HP = 2
BOSS_HP = 90
BULWARK_HP = 12
BURROWER_HP = 4
BOMBER_HP = 3
SNIPER_HP = 3
GUARD_HP = 7
ARBITER_HP = 150

# 难度：只影响敌人强度、节奏与得分，不改变玩家操作和视觉判定。
DIFFICULTIES = (
    {"key": "easy", "name": "简单", "tag": "EASY",
     "enemy_hp": 0.8, "bullet_speed": 0.85, "fire_interval": 1.25,
     "spawn_interval": 1.18, "max_alive_delta": -1, "score": 0.8},
    {"key": "normal", "name": "普通", "tag": "NORMAL",
     "enemy_hp": 1.0, "bullet_speed": 1.0, "fire_interval": 1.0,
     "spawn_interval": 1.0, "max_alive_delta": 0, "score": 1.0},
    {"key": "hard", "name": "困难", "tag": "HARD",
     "enemy_hp": 1.35, "bullet_speed": 1.18, "fire_interval": 0.8,
     "spawn_interval": 0.82, "max_alive_delta": 1, "score": 1.3},
)
DIFFICULTY_DEFAULT = 1

# 视觉模块
CAMERA_INDEX = 0
VISION_W = 320
VISION_H = 240
VISION_MIN_AREA = 900          # 320x240 下约 1.2% 面积
VISION_DIFF_THRESHOLD = 25
VISION_ENERGY_SHOOT_ON = 0.055
VISION_ENERGY_SHOOT_OFF = 0.020
VISION_MOVE_LEFT = 0.40
VISION_MOVE_RIGHT = 0.60
VISION_MOVE_FLOW_DX = 1.5      # LK 中位水平速度（px/处理帧），用于快速起步/换向
VISION_MOVE_FLOW_FRAMES = 3    # 连续满足帧数，避免光流噪声抖动
VISION_JUMP_FLOW_DY = -1.0     # LK 平均 dy 小于该值（向上）作为跳跃的辅助判据
VISION_JUMP_CENTROID_DY = 0.8  # 质心每帧向上移动超过该像素数（320x240、30fps 输入）
VISION_JUMP_COOLDOWN = 0.85

# 特殊来敌预警：先出提示，再生成敌人，给玩家留出转向/跳跃时间
SPAWN_WARNING_REAR = 0.8
SPAWN_WARNING_BURROW = 1.0
SPAWN_WARNING_AIR = 0.95


def init(width: int = 1280, height: int = 720) -> None:
    """在创建游戏对象前调用，按需切换逻辑分辨率。"""
    global WIDTH, HEIGHT, GROUND_Y
    WIDTH = int(width)
    HEIGHT = int(height)
    GROUND_Y = int(HEIGHT - HEIGHT * 0.153)  # 720 -> 610


def scale(value: float) -> float:
    """以 720p 为设计基准的等比缩放。"""
    return value * HEIGHT / 720.0


def project_path(*parts) -> Path:
    return BASE_DIR.joinpath(*parts)


def resource_path(*parts) -> Path:
    return ASSETS_DIR.joinpath(*parts)