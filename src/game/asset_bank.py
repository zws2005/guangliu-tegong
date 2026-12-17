# -*- coding: utf-8 -*-
"""图像资源加载：抠图、切帧、统一缩放与缺失兜底。"""
from pathlib import Path

import numpy as np
import pygame

from . import placeholder_art as ph
from . import settings as S


class AssetBank:
    def __init__(self):
        self._frame_cache = {}
        self._single_cache = {}
        self._font_cache = {}
        self._full_cache = {}
        self.status = {}
        self._font_path = self._find_font()

    # ---------- 字体 ----------
    @staticmethod
    def _find_font():
        names = (
            "microsoftyahei,microsoftyaheiui,msyh,simhei,simsun,"
            "notosanscjksc,notosanssc,pingfangsc,wenquanyimicrohei,arialunicodems,segoeui"
        )
        path = None
        try:
            path = pygame.font.match_font(names)
        except Exception:
            # pygame 2.6.x 在部分 Python 3.13 + Windows 字体注册表环境下会抛 TypeError
            path = None
        if path:
            return path
        for candidate in (
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\simsun.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        ):
            if Path(candidate).exists():
                return candidate
        return None

    def font(self, size, bold=False):
        key = (int(size), bool(bold))
        if key in self._font_cache:
            return self._font_cache[key]
        if self._font_path:
            f = pygame.font.Font(self._font_path, int(size))
        else:
            f = pygame.font.Font(None, int(size))
        f.set_bold(bold)
        self._font_cache[key] = f
        return f

    # ---------- 抠图 ----------
    @staticmethod
    def _to_surface(arr):
        arr = np.ascontiguousarray(arr)
        surf = pygame.image.frombuffer(arr.tobytes(), (arr.shape[1], arr.shape[0]), "RGBA")
        return surf.convert_alpha()

    @staticmethod
    def _key_background(surf):
        """抠掉纯品红/纯绿背景；已有透明通道的图原样保留。"""
        arr = pygame.surfarray.array3d(surf).transpose(1, 0, 2).astype(np.int16)
        alpha_orig = pygame.surfarray.array_alpha(surf).transpose(1, 0).astype(np.int16)
        h, w = alpha_orig.shape
        if (alpha_orig < 20).mean() > 0.01:
            return surf

        # 只看四角会被“上半张是品红天空、下半张是楼体”的中景图骗过：
        # 四角里两个背景色、两个楼体色，中位数不再是背景色。
        # 改为统计整圈边缘中最常见的纯品红/纯绿色占比。
        border = np.concatenate((arr[0], arr[-1], arr[:, 0], arr[:, -1]), axis=0)
        key = None
        for candidate in (np.array([255, 0, 255]), np.array([0, 255, 0])):
            near = np.linalg.norm(border - candidate, axis=1) < 80
            if near.mean() >= 0.12:
                key = np.median(border[near], axis=0)
                break
        if key is not None:
            dist = np.linalg.norm(arr - key, axis=2)
            alpha = np.interp(dist, [65, 115], [0, 255]).astype(np.uint8)
            alpha_orig = np.minimum(alpha_orig, alpha)
            arr = np.dstack([arr.astype(np.uint8), alpha_orig.astype(np.uint8)])
            out = AssetBank._to_surface(arr)
            return out
        return surf

    def _load_surface(self, path: Path):
        try:
            raw = pygame.image.load(str(path))
            if pygame.display.get_surface() is None:
                return raw.convert_alpha()
            return raw.convert_alpha()
        except (pygame.error, OSError, ValueError):
            return None

    # ---------- 单帧 ----------
    @staticmethod
    def _trim(surf, margin=2):
        rect = surf.get_bounding_rect(min_alpha=8)
        if rect.width <= 0 or rect.height <= 0:
            return surf
        rect = rect.inflate(margin * 2, margin * 2).clip(surf.get_rect())
        return surf.subsurface(rect).copy()

    @staticmethod
    def _scale_to_height(surf, target_h, smooth=True):
        if target_h <= 0:
            return surf
        scale = target_h / surf.get_height()
        target_w = max(1, int(round(surf.get_width() * scale)))
        fn = pygame.transform.smoothscale if smooth else pygame.transform.scale
        return fn(surf, (target_w, target_h))

    def single(self, rel_path, target_h=None, fallback=None, key=True):
        cache_key = (rel_path, target_h, bool(key))
        if cache_key in self._single_cache:
            return self._single_cache[cache_key]
        surf = None
        path = S.IMAGES_DIR / rel_path
        if path.exists():
            surf = self._load_surface(path)
            if surf is not None and key:
                surf = self._key_background(surf)
        if surf is None:
            surf = fallback() if fallback else None
            source = "placeholder" if surf is not None else "missing"
        else:
            source = "asset"
        if surf is not None:
            surf = self._trim(surf)
            if target_h:
                surf = self._scale_to_height(surf, target_h)
        self._single_cache[cache_key] = surf
        self.status[rel_path] = source
        return surf

    # ---------- 精灵表 ----------
    def sheet(self, rel_path, count, fallback_key, target_h):
        """返回 count 个已对齐的 Surface。

        不逐帧裁边，而是用所有帧的“并集包围盒”统一裁切，因此跳跃等
        抬高脚部的帧不会在底部对齐时丢失高度信息。
        """
        cache_key = (rel_path, count, fallback_key, target_h)
        if cache_key in self._frame_cache:
            return self._frame_cache[cache_key]

        src = None
        source = "missing"
        path = S.IMAGES_DIR / rel_path
        if path.exists():
            src = self._load_surface(path)
            if src is not None:
                src = self._key_background(src)
                source = "asset"
        if src is None and fallback_key in ph.PLACEHOLDERS:
            src = ph.PLACEHOLDERS[fallback_key]()
            source = "placeholder"
        if src is None:
            return []
        self.status[rel_path] = source

        w, h = src.get_size()
        cells = []
        for i in range(count):
            x0 = int(round(i * w / count))
            x1 = int(round((i + 1) * w / count))
            cell = src.subsurface(pygame.Rect(x0, 0, max(1, x1 - x0), h)).copy()
            cells.append(cell)

        union = None
        for cell in cells:
            r = cell.get_bounding_rect(min_alpha=8)
            if r.width <= 1 or r.height <= 1:
                continue
            union = r if union is None else union.union(r)
        if union is None:
            union = pygame.Rect(0, 0, w // count, h)
        union = union.inflate(4, 4).clip(pygame.Rect(0, 0, w // count + 4, h))

        frames = []
        for cell in cells:
            crop = cell.subsurface(union.clip(cell.get_rect())).copy()
            frames.append(self._scale_to_height(crop, target_h))
        self._frame_cache[cache_key] = frames
        return frames

    # ---------- 背景整图 ----------
    def background(self, rel_path, key=False):
        cache_key = (rel_path, bool(key))
        if cache_key in self._full_cache:
            return self._full_cache[cache_key]
        path = S.IMAGES_DIR / rel_path
        surf = None
        if path.exists():
            surf = self._load_surface(path)
            if surf is not None and key:
                surf = self._key_background(surf)
            self.status[rel_path] = "asset" if surf is not None else "missing"
        else:
            self.status[rel_path] = "missing"
        self._full_cache[cache_key] = surf
        return surf

    def summary(self):
        missing = [k for k, v in self.status.items() if v == "missing"]
        assets = [k for k, v in self.status.items() if v == "asset"]
        return {"assets": len(assets), "missing": len(missing), "missing_files": missing}