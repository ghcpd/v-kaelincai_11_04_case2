from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    Image = None
    ImageDraw = None


_GRADIENT_COLORS = [
    (66, 133, 244),
    (52, 168, 83),
    (251, 188, 5),
]


def ensure_sample_images(image_dir: str | os.PathLike) -> Iterable[str]:
    """Generate gradient placeholder PNGs for screenshot-based tests."""
    target_dir = Path(image_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    produced: list[str] = []
    filename = target_dir / "case1.png"
    if filename.exists():
        return [str(filename)]

    if Image is None:
        filename.write_bytes(b"")
        return [str(filename)]

    img = Image.new("RGB", (320, 180), _GRADIENT_COLORS[0])
    draw = ImageDraw.Draw(img)
    for idx, color in enumerate(_GRADIENT_COLORS):
        draw.rectangle([(idx * 100, 0), ((idx + 1) * 120, 180)], fill=color)
    draw.text((12, 70), "Checkout", fill=(255, 255, 255))
    img.save(filename)
    produced.append(str(filename))
    return produced
