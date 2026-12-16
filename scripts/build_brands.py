"""Draw the Home Assistant brand images.

The artwork is drawn here, so there are no source files. Outputs go to
custom_components/incomfort_local/brand/, which Home Assistant reads directly:

  icon.png       256x256   transparent background
  icon@2x.png    512x512   same, hDPI
  logo.png       256x64    icon plus a typeset name
  logo@2x.png    512x128   same, hDPI

Run it with any Python that has Pillow:  python scripts/build_brands.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BRAND_DIR = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "incomfort_local"
    / "brand"
)

RING = (3, 169, 244)  # #03A9F4, readable on light and dark backgrounds
FLAME = (255, 109, 0)  # #FF6D00
FLAME_CORE = (255, 193, 7)  # #FFC107
TEXT = "InComfort"
FONT_CANDIDATES = ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf")
SCALE = 4  # draw large, then scale down for smooth edges


def _half_width(width: float, t: float) -> float:
    """Return half the width of the flame at t: 0 at the tip, 1 at the base."""
    return width / 2 * t**0.7 * (1 - t**6) ** 0.5


def _flame(
    cx: float, cy: float, height: float, width: float
) -> list[tuple[float, float]]:
    """Return the outline of a flame as a polygon, tip up."""
    points: list[tuple[float, float]] = []
    steps = 60
    for i in range(steps + 1):
        t = i / steps  # 0 at the tip, 1 at the base
        # Half width: zero at the tip, widest low down, rounded at the base.
        half = _half_width(width, t)
        points.append((cx + half, cy - height / 2 + t * height))
    for i in range(steps, -1, -1):
        t = i / steps
        half = _half_width(width, t)
        points.append((cx - half, cy - height / 2 + t * height))
    return points


def draw_icon(size: int) -> Image.Image:
    """Draw the icon: a thermostat ring with a flame in it."""
    big = size * SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    margin = big * 0.06
    ring = big * 0.075
    draw.ellipse(
        (margin, margin, big - margin, big - margin), outline=RING, width=int(ring)
    )
    cx, cy = big / 2, big * 0.53
    draw.polygon(_flame(cx, cy, big * 0.52, big * 0.38), fill=FLAME)
    draw.polygon(_flame(cx, cy + big * 0.09, big * 0.28, big * 0.2), fill=FLAME_CORE)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_logo(width: int, height: int) -> Image.Image:
    """Draw the logo: the icon with the name next to it."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    icon = draw_icon(height)
    image.paste(icon, (0, 0), icon)
    draw = ImageDraw.Draw(image)
    font = _font(int(height * 0.5))
    box = draw.textbbox((0, 0), TEXT, font=font)
    y = (height - (box[3] - box[1])) / 2 - box[1]
    draw.text((height + height * 0.15, y), TEXT, font=font, fill=RING)
    return image


def main() -> None:
    """Write the four images."""
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    draw_icon(256).save(BRAND_DIR / "icon.png")
    draw_icon(512).save(BRAND_DIR / "icon@2x.png")
    draw_logo(256, 64).save(BRAND_DIR / "logo.png")
    draw_logo(512, 128).save(BRAND_DIR / "logo@2x.png")
    print(f"Wrote the brand images to {BRAND_DIR}")


if __name__ == "__main__":
    main()
