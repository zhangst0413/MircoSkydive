"""截屏：抓取屏幕并压缩成发给模型的 JPEG data URI。"""

from __future__ import annotations

import base64
import io

from PIL import ImageGrab

MAX_SIDE = 1280


def capture_screen(max_side: int = MAX_SIDE) -> tuple[str, int, int, int, int]:
    """返回 (JPEG data URI, 图片宽, 图片高, 屏幕宽, 屏幕高)。"""
    shot = ImageGrab.grab()
    screen_w, screen_h = shot.size
    image = shot.convert("RGB")
    image.thumbnail((max_side, max_side))
    image_w, image_h = image.size
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=80)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}", image_w, image_h, screen_w, screen_h
