from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont


def build_case1(path: pathlib.Path) -> None:
    image = Image.new("RGB", (960, 480), "#2A5B84")
    draw = ImageDraw.Draw(image)
    draw.rectangle([40, 80, 440, 420], fill="#FFFFFF")
    draw.rectangle([520, 60, 900, 260], fill="#EAF2FB")
    draw.rectangle([520, 300, 900, 420], fill="#F4F8FC")
    message = "Collaboration"
    draw.text((560, 110), message, fill="#1B365D")
    image.save(path)


def build_case2(path: pathlib.Path) -> None:
    image = Image.new("RGB", (800, 200), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 150, 800, 200], fill="#F0F0F0")
    draw.text((40, 60), "Save 10% today", fill="#D6D6D6")
    image.save(path)


def build_case_overlay(path: pathlib.Path) -> None:
    image = Image.new("RGBA", (400, 400), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, 400, 400], fill=(30, 144, 255, 255))
    draw.rectangle([220, 260, 380, 340], fill=(0, 0, 0, 200))
    draw.text((230, 270), "Chat", fill=(255, 255, 255, 255))
    image.save(path)


def main() -> None:
    data_dir = pathlib.Path(__file__).resolve().parent
    data_dir.mkdir(parents=True, exist_ok=True)

    build_case1(data_dir / "case1_placeholder.png")
    build_case2(data_dir / "case2_low_contrast.png")
    build_case_overlay(data_dir / "case_overlay.png")


if __name__ == "__main__":
    main()
