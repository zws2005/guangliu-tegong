# -*- coding: utf-8 -*-
"""音频：音效由 numpy 合成；BGM 优先读取 assets/audio，缺失时回退程序化音乐。"""
import math
from pathlib import Path

import numpy as np
import pygame

from . import settings as S

SR = 44100
AUDIO_DIR = S.AUDIO_DIR
MUSIC_TRACKS = {
    "title": ("bgm_title.ogg", True),
    "battle": ("bgm_battle.ogg", True),
    "boss": ("bgm_boss.ogg", True),
    "coop": ("bgm_coop.ogg", True),
    "victory": ("bgm_victory.ogg", False),
    "gameover": ("bgm_gameover.ogg", False),
}


def _t(duration):
    return np.arange(int(SR * duration), dtype=np.float64) / SR


def _env(n, attack=0.006, decay=8.0):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0.0, 1.0)
    return a * np.exp(-t * decay)


def _sine(freq, duration, phase=0.0):
    t = _t(duration)
    return np.sin(2 * math.pi * freq * t + phase)


def _sweep(f0, f1, duration, decay=10.0, attack=0.005):
    t = _t(duration)
    k = (f1 - f0) / max(duration, 1e-4)
    phase = 2 * math.pi * (f0 * t + 0.5 * k * t * t)
    env = _env(len(t), attack, decay)
    return np.sin(phase) * env


def _noise(duration, decay=12.0, attack=0.002):
    rng = np.random.default_rng(2026)
    n = int(SR * duration)
    return rng.standard_normal(n) * _env(n, attack, decay)


def _smooth_noise(duration, decay=10.0):
    n = int(SR * duration)
    raw = np.random.default_rng(7).standard_normal(n)
    kernel = np.ones(12) / 12.0
    return np.convolve(raw, kernel, mode="same") * _env(n, 0.002, decay)


def _pad(x, n):
    if len(x) >= n:
        return x[:n]
    return np.pad(x, (0, n - len(x)))


def _mix(*waves):
    n = max(len(w) for w in waves)
    out = np.zeros(n, dtype=np.float64)
    for w in waves:
        out[: len(w)] += w
    return out


def _to_sound(mono, volume=0.5):
    mono = np.asarray(mono, dtype=np.float64)
    peak = np.max(np.abs(mono)) or 1.0
    mono = mono / peak * 0.9
    stereo = np.column_stack([mono, mono])
    pcm = np.clip(stereo * 32767 * volume, -32768, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.ascontiguousarray(pcm))


def _make_music():
    bpm = 100.0
    beat = 60.0 / bpm
    bars = 8
    bar = beat * 4
    total = int(SR * bar * bars)
    buf = np.zeros(total + SR, dtype=np.float64)

    def add(start, wave):
        i = int(start * SR)
        n = min(len(wave), len(buf) - i)
        if n > 0 and i >= 0:
            buf[i:i + n] += wave[:n]

    chords = [
        (110.00, [220.00, 261.63, 329.63]),   # Am
        (87.31, [174.61, 220.00, 261.63]),    # F
        (130.81, [261.63, 329.63, 392.00]),   # C
        (98.00, [196.00, 246.94, 293.66]),    # G
    ]
    rng = np.random.default_rng(12)

    for b in range(bars):
        start = b * bar
        root, chord = chords[b % 4]
        # 低频铺底
        for k in range(4):
            tone = _sine(root, beat * 0.95, 0.0)
            add(start + k * beat, tone * _env(len(tone), 0.02, 2.4) * 0.10)
        # 和声垫
        pad = np.zeros(int(SR * bar))
        for note in chord:
            pad += _sine(note / 2, bar) * 0.028
        add(start, _pad(pad * _env(len(pad), 0.25, 0.7), len(pad)))
        # 十六分音符琶音
        order = [0, 1, 2, 1, 0, 1, 2, 3, 2, 1, 0, 1, 2, 1, 2, 3]
        for k, idx in enumerate(order):
            note = chord[idx % len(chord)] * (2.0 if idx >= 3 else 1.0)
            dur = beat / 4 * 0.9
            tone = _sine(note, dur)
            add(start + k * beat / 4, tone * _env(len(tone), 0.004, 16.0) * 0.055)
        # 鼓
        for k in (0, 2):
            kick_t = _t(0.22)
            kick = np.sin(2 * math.pi * (120 * np.exp(-kick_t * 22) + 42) * kick_t)
            kick *= _env(len(kick_t), 0.002, 15.0)
            add(start + k * beat, kick * 0.28)
            if k == 2:
                add(start + k * beat + beat * 0.75, kick[: int(SR * 0.11)] * 0.18)
        for k in (1, 3):
            snare = _noise(0.16, 20.0, 0.001) * 0.16
            tone = _sine(185, 0.1)
            body = tone * _env(len(tone), 0.002, 24) * 0.06
            snare[: len(body)] += body
            add(start + k * beat, snare)
        for k in range(8):
            hat = rng.standard_normal(int(SR * 0.035)) * _env(int(SR * 0.035), 0.001, 55.0) * 0.02
            add(start + k * beat / 2, hat)

    # 简单的立体声延迟与限幅
    buf = buf[:total]
    left = buf.copy()
    right = np.roll(buf, int(SR * 0.003)) * 0.92
    stereo = np.column_stack([left, right])
    stereo = np.tanh(stereo * 2.2) * 0.42
    pcm = np.clip(stereo * 32767, -32768, 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.ascontiguousarray(pcm))


class AudioManager:
    def __init__(self, audio_dir=None):
        self.enabled = pygame.mixer.get_init() is not None
        self.muted = False
        self.sounds = {}
        self.audio_dir = Path(audio_dir) if audio_dir else AUDIO_DIR
        self.current_track = None
        self.track_is_external = False
        self.music_volume = S.MUSIC_VOLUME_DEFAULT
        self._fallback_music = None
        self._fallback_channel = None
        if self.enabled:
            try:
                pygame.mixer.set_num_channels(24)
                self._build_sfx()
            except Exception:
                self.enabled = False

    def _build_sfx(self):
        self.sounds["shoot"] = _to_sound(_sweep(1250, 290, 0.075, 22.0) + _noise(0.075, 35.0) * 0.15, 0.22)
        hit = _noise(0.055, 40.0) + _sine(160, 0.055) * _env(int(SR * 0.055), 0.001, 30) * 0.4
        self.sounds["hit"] = _to_sound(hit, 0.30)
        explosion = _smooth_noise(0.55, 7.0) * 1.4 + _sine(58, 0.55) * _env(int(SR * 0.55), 0.001, 6.0) * 0.8
        self.sounds["explosion"] = _to_sound(explosion, 0.55)
        self.sounds["jump"] = _to_sound(_sweep(240, 700, 0.16, 9.0), 0.22)
        self.sounds["dash"] = _to_sound(_mix(_sweep(1100, 280, 0.18, 12.0),
                                             _noise(0.16, 20.0) * 0.28), 0.30)
        self.sounds["shield"] = _to_sound(
            _mix(
                _sine(330, 0.45) * _env(int(SR * 0.45), 0.02, 4.0),
                _sine(495, 0.45) * _env(int(SR * 0.45), 0.02, 4.0),
                _sweep(220, 660, 0.40, 5.0),
            ),
            0.24,
        )
        self.sounds["nova"] = _to_sound(
            _mix(
                _sweep(160, 38, 0.55, 5.0) * 1.2,
                _smooth_noise(0.5, 8.0) * 0.75,
                _sine(880, 0.3) * _env(int(SR * 0.3), 0.003, 13),
            ),
            0.42,
        )
        self.sounds["hurt"] = _to_sound(_sweep(360, 75, 0.34, 5.5), 0.35)
        self.sounds["pickup"] = _to_sound(
            _mix(
                _sine(880, 0.10) * _env(int(SR * 0.10), 0.003, 20),
                np.pad(_sine(1320, 0.16) * _env(int(SR * 0.16), 0.003, 16), (int(SR * 0.08), 0)),
            ),
            0.28,
        )
        self.sounds["wave"] = _to_sound(
            _mix(
                _sweep(500, 900, 0.20, 8.0),
                np.pad(_sweep(700, 1200, 0.25, 7.0), (int(SR * 0.18), 0)),
            ),
            0.25,
        )
        self.sounds["alarm"] = _to_sound(
            np.concatenate([_sweep(180, 420, 0.5, 2.5), _sweep(420, 180, 0.5, 2.5)]),
            0.35,
        )
        self.sounds["ui"] = _to_sound(_sweep(660, 990, 0.06, 30.0), 0.20)
        self.sounds["gameover"] = _to_sound(
            np.concatenate([_sweep(300, 180, 0.45, 3.0), _sweep(180, 70, 0.85, 2.0)]),
            0.40,
        )
        self.sounds["victory"] = _to_sound(
            np.concatenate([
                _sine(523.25, 0.18) * _env(int(SR * 0.18), 0.002, 2) * 0.5,
                _sine(659.25, 0.18) * _env(int(SR * 0.18), 0.002, 2) * 0.5,
                _sine(783.99, 0.18) * _env(int(SR * 0.18), 0.002, 2) * 0.5,
                _sine(1046.5, 0.6) * _env(int(SR * 0.6), 0.002, 1.2) * 0.5,
            ]),
            0.38,
        )

    def play(self, name, volume=0.8):
        if not self.enabled or self.muted:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.set_volume(volume)
            snd.play()

    def has_external_track(self, track):
        entry = MUSIC_TRACKS.get(track)
        return bool(entry and (self.audio_dir / entry[0]).exists())

    def _stop_music(self):
        try:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
        except pygame.error:
            pass
        if self._fallback_channel is not None:
            self._fallback_channel.stop()
            self._fallback_channel = None

    def play_music(self, track, fade_ms=650):
        if not self.enabled or track not in MUSIC_TRACKS:
            return False
        if track == self.current_track:
            return True
        path = self.audio_dir / MUSIC_TRACKS[track][0]
        loop = MUSIC_TRACKS[track][1]
        level = 0.0 if self.muted else self.music_volume
        if path.exists():
            try:
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.set_volume(level)
                pygame.mixer.music.play(-1 if loop else 0, fade_ms=fade_ms)
                if self._fallback_channel is not None:
                    self._fallback_channel.stop()
                    self._fallback_channel = None
                self.current_track = track
                self.track_is_external = True
                return True
            except pygame.error:
                pass
        # 外部文件缺失或解码失败：使用程序化 BGM 兜底。
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        if self._fallback_channel is not None:
            self._fallback_channel.stop()
        if self._fallback_music is None:
            try:
                self._fallback_music = _make_music()
            except Exception:
                return False
        self._fallback_music.set_volume(level)
        self._fallback_channel = self._fallback_music.play(loops=-1 if loop else 0,
                                                           fade_ms=min(fade_ms, 300))
        self.current_track = track
        self.track_is_external = False
        return True

    def start_music(self):
        self.play_music("title")

    def set_muted(self, value):
        self.muted = bool(value)
        level = 0.0 if self.muted else self.music_volume
        if self.enabled:
            try:
                pygame.mixer.music.set_volume(level)
            except pygame.error:
                pass
            if self._fallback_channel is not None:
                self._fallback_channel.set_volume(level)
        if not self.muted and self.current_track is None:
            self.start_music()

    def set_music_volume(self, value):
        self.music_volume = round(max(0.0, min(1.0, value)), 3)
        level = 0.0 if self.muted else self.music_volume
        if self.enabled:
            try:
                pygame.mixer.music.set_volume(level)
            except pygame.error:
                pass
            if self._fallback_channel is not None:
                self._fallback_channel.set_volume(level)

    def toggle_mute(self):
        self.set_muted(not self.muted)
        return self.muted

    def shutdown(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except pygame.error:
                pass
            pygame.mixer.stop()