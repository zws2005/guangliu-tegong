# -*- coding: utf-8 -*-
"""用户目录下的最高分与偏好持久化。"""
import json
import os
from pathlib import Path

from . import settings as S

DEFAULTS = {"high_score": 0, "difficulty": S.DIFFICULTY_DEFAULT, "muted": False,
            "music_volume": S.MUSIC_VOLUME_DEFAULT}


def default_path():
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / "FlowAgent" / "settings.json"
    base = os.environ.get("XDG_CONFIG_HOME")
    if base:
        return Path(base) / "flow_agent" / "settings.json"
    return Path.home() / ".config" / "flow_agent" / "settings.json"


def load(path=None):
    data = dict(DEFAULTS)
    try:
        raw = json.loads(Path(path or default_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return data
    if not isinstance(raw, dict):
        return data
    high_score = raw.get("high_score")
    if isinstance(high_score, int) and not isinstance(high_score, bool) and high_score >= 0:
        data["high_score"] = high_score
    difficulty = raw.get("difficulty")
    if (isinstance(difficulty, int) and not isinstance(difficulty, bool)
            and 0 <= difficulty < len(S.DIFFICULTIES)):
        data["difficulty"] = difficulty
    data["muted"] = bool(raw.get("muted", False))
    volume = raw.get("music_volume")
    if isinstance(volume, (int, float)) and not isinstance(volume, bool):
        data["music_volume"] = max(0.0, min(1.0, float(volume)))
    return data


def save(path, high_score, difficulty, muted, music_volume=S.MUSIC_VOLUME_DEFAULT):
    target = Path(path or default_path())
    payload = {
        "high_score": max(0, int(high_score)),
        "difficulty": max(0, min(len(S.DIFFICULTIES) - 1, int(difficulty))),
        "muted": bool(muted),
        "music_volume": round(max(0.0, min(1.0, float(music_volume))), 3),
    }
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(target)
    except OSError:
        return False
    return True