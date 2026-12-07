"""Render a logical matrix, then map the visible pixels into controller wire order."""

import re
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class Matrix:
    width: int
    height: int
    layout: str
    start_corner: str
    color_order: str
    pixels_per_universe: int

    @classmethod
    def from_options(cls, options):
        matrix = cls(**{key: options[key] for key in cls.__dataclass_fields__})
        if not (2 <= matrix.width <= 256 and 2 <= matrix.height <= 256):
            raise ValueError("Set width and height between 2 and 256.")
        if not 1 <= matrix.pixels_per_universe <= 170:
            raise ValueError("Set pixels_per_universe between 1 and 170.")
        if matrix.layout not in ("serpentine", "progressive", "msb_split_80x34"):
            raise ValueError("Unknown matrix layout.")
        if matrix.start_corner not in ("top_left", "top_right", "bottom_left", "bottom_right"):
            raise ValueError("Unknown start corner.")
        if sorted(matrix.color_order) != ["B", "G", "R"]:
            raise ValueError("color_order must contain R, G and B exactly once.")
        if matrix.layout == "msb_split_80x34" and (matrix.width, matrix.height) != (80, 34):
            raise ValueError("The MSB split layout requires width 80 and height 34.")
        return matrix

    @property
    def universes(self):
        count = self.width * self.height
        return (count + self.pixels_per_universe - 1) // self.pixels_per_universe

    def wire_index(self, x, y):
        if self.layout == "msb_split_80x34":
            # Two banks of 17 rows. The bottom bank is wired first and both
            # banks start at their bottom-right pixel when viewed from the front.
            bank = 1 if y < 17 else 0
            row = 16 - y % 17
            column = 79 - x if row % 2 == 0 else x
            return bank * 1360 + row * 80 + column

        row = self.height - 1 - y if self.start_corner.startswith("bottom") else y
        reverse = self.start_corner.endswith("right")
        if self.layout == "serpentine" and row % 2:
            reverse = not reverse
        column = self.width - 1 - x if reverse else x
        return row * self.width + column

    def frames(self, image):
        wire = bytearray(self.width * self.height * 3)
        channels = tuple("RGB".index(channel) for channel in self.color_order)
        pixels = image.load()
        for y in range(self.height):
            for x in range(self.width):
                offset = self.wire_index(x, y) * 3
                pixel = pixels[x, y]
                wire[offset:offset + 3] = bytes(pixel[i] for i in channels)
        step = self.pixels_per_universe * 3
        return [tuple(wire[start:start + step]) for start in range(0, len(wire), step)]


@lru_cache(maxsize=64)
def font(size):
    return ImageFont.truetype("LiberationSans-Bold.ttf", size)


def color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("Use a #RRGGBB color.")
    return value


def render(matrix, command):
    size = (matrix.width, matrix.height)
    if command["command"] == "test":
        image = Image.new("RGB", size)
        draw = ImageDraw.Draw(image)
        # Different corners expose rotation, mirroring and channel swaps at once.
        block = max(1, min(size) // 4)
        for x, y, fill in ((0, 0, "red"), (matrix.width - block, 0, "lime"),
                           (0, matrix.height - block, "blue"),
                           (matrix.width - block, matrix.height - block, "white")):
            draw.rectangle((x, y, x + block - 1, y + block - 1), fill=fill)
        return image

    lines = command.get("lines")
    if (not isinstance(lines, list) or not 1 <= len(lines) <= 2 or
            not all(isinstance(line, str) and 1 <= len(line.strip()) and len(line) <= 80
                    and line.isprintable() for line in lines)):
        raise ValueError("Supply one or two printable lines of 1 to 80 characters each.")
    image = Image.new("RGB", size, color(command.get("background", "#000000")))
    draw = ImageDraw.Draw(image)
    fill = color(command.get("color", "#FFFFFF"))
    for index, line in enumerate(lines):
        top = index * matrix.height // len(lines)
        band = (index + 1) * matrix.height // len(lines) - top
        for point_size in range(min(256, 2 * band), 2, -1):
            face = font(point_size)
            left, upper, right, lower = draw.textbbox((0, 0), line, font=face)
            width, height = right - left, lower - upper
            if width <= matrix.width and height <= band:
                position = ((matrix.width - width) // 2 - left, top + (band - height) // 2 - upper)
                draw.text(position, line, font=face, fill=fill)
                break
        else:
            raise ValueError("Text does not fit. Shorten the line or use a larger matrix.")
    return image
