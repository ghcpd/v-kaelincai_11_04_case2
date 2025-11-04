from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw


def build_case1(path: pathlib.Path) -> None:
    image = Image.new("RGB", (960, 480), "#2A5B84")
    draw = ImageDraw.Draw(image)
    draw.rectangle([40, 80, 440, 420], fill="#F5F5F5")
    draw.rectangle([520, 60, 900, 260], fill="#FFFFFF")
    draw.rectangle([520, 300, 900, 420], fill="#F4F8FC")
    draw.text((560, 110), "Collaborate", fill="#1B365D")
    image.save(path)


def build_contrast(path: pathlib.Path) -> None:
    image = Image.new("RGB", (800, 200), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 150, 800, 200], fill="#F8F8F8")
    draw.text((40, 72), "Save 10% today", fill="#CFCFCF")
    image.save(path)


def build_overlay(path: pathlib.Path) -> None:
    image = Image.new("RGBA", (400, 400), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, 400, 400], fill=(237, 245, 255, 255))
    draw.rectangle([200, 250, 360, 330], fill=(0, 0, 0, 220))
    draw.text((210, 260), "Chat", fill=(255, 255, 255, 255))
    draw.rectangle([40, 320, 360, 360], outline=(255, 0, 0, 255), width=3)
    image.save(path)


def main() -> None:
    data_dir = pathlib.Path(__file__).resolve().parent
    data_dir.mkdir(parents=True, exist_ok=True)

    build_case1(data_dir / "case1_placeholder.png")
    build_contrast(data_dir / "case2_low_contrast.png")
    build_overlay(data_dir / "case_overlay.png")


if __name__ == "__main__":
    main()
