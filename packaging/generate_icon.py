from PIL import Image, ImageDraw
from pathlib import Path
import subprocess
import tempfile
import shutil
import sys


ASSETS_DIR = Path(__file__).resolve().parent / "assets"
GLASS_COLOR = (244, 244, 245, 255)
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
ICONSET_SIZES = (16, 32, 128, 256, 512)


def _circle_bbox(center: tuple[int, int], radius: int) -> list[int]:

    '''
    It returns the bounding box of a circle, in the format expected by ImageDraw.
    '''

    cx, cy = center

    return [cx - radius, cy - radius, cx + radius, cy + radius]


def _draw_background(draw: ImageDraw.ImageDraw, size: int) -> None:

    '''
    It draws the matte charcoal rounded background.
    '''

    pad = int(size * 0.06)

    draw.rounded_rectangle(
                                xy = [pad, pad, size - pad, size - pad],
                                radius = int(size * 0.22),
                                fill = (17, 17, 19, 255),
                                outline = (38, 38, 42, 255),
                                width = max(2, int(size * 0.012)),
                            )


def _draw_magnifying_glass(draw: ImageDraw.ImageDraw, size: int, center: tuple[int, int]) -> None:

    '''
    It draws the lens ring and the handle of the magnifying glass.
    '''

    cx, cy = center
    r = int(size * 0.21)

    # Minimalist ring
    draw.ellipse(
                    xy = _circle_bbox(center, r),
                    fill = (255, 255, 255, 10),
                    outline = GLASS_COLOR,
                    width = max(4, int(size * 0.056)),
                )

    # Handle with a rounded end cap
    start = (cx + int(r * 0.70), cy + int(r * 0.70))
    end = (int(size * 0.76), int(size * 0.76))
    handle_w = max(4, int(size * 0.064))

    draw.line([start, end], fill = GLASS_COLOR, width = handle_w)
    draw.ellipse(xy = _circle_bbox(end, handle_w // 2), fill = GLASS_COLOR)


def _draw_focal_dot(draw: ImageDraw.ImageDraw, size: int, center: tuple[int, int]) -> None:

    '''
    It draws the deep dark-red dot inside the lens.
    '''

    draw.ellipse(
                    xy = _circle_bbox(center, int(size * 0.068)),
                    fill = (165, 34, 42, 255),
                )


def render_icon_image(size: int = 1024) -> Image.Image:

    '''
    It draws the Who is the Mole? magnifying-glass app icon at the requested resolution.
    '''

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    lens_center = (int(size * 0.455), int(size * 0.455))

    _draw_background(draw, size)
    _draw_magnifying_glass(draw, size, lens_center)
    _draw_focal_dot(draw, size, lens_center)

    return img


def _save_ico(img: Image.Image, ico_path: Path) -> None:

    '''
    It saves the multi-resolution Windows icon.
    '''

    img.save(
                fp = ico_path,
                format = "ICO",
                sizes = [(px, px) for px in ICO_SIZES],
            )


def _save_iconset(img: Image.Image, iconset: Path) -> None:

    '''
    It writes the standard and Retina PNG files that iconutil expects.
    '''

    iconset.mkdir()

    for points in ICONSET_SIZES:

        for scale, suffix in ((1, ""), (2, "@2x")):
        
            px = points * scale
            resized = img.resize((px, px), Image.Resampling.LANCZOS)
            resized.save(iconset / f"icon_{points}x{points}{suffix}.png", format = "PNG")


def _save_icns_with_iconutil(img: Image.Image, icns_path: Path) -> bool:

    '''
    It builds the .icns with macOS iconutil and returns False if that is not possible.
    '''

    if sys.platform != "darwin" or not shutil.which("iconutil"):
        return False

    try:

        with tempfile.TemporaryDirectory() as tmpdir:
        
            iconset = Path(tmpdir) / "icon.iconset"
            _save_iconset(img, iconset)

            subprocess.run(
                                args = ["iconutil", "-c", "icns", str(iconset), "-o", str(icns_path)],
                                check = True,
                                stdout = subprocess.DEVNULL,
                                stderr = subprocess.DEVNULL
                            )

    except Exception:
        return False

    return True


def _save_icns(img: Image.Image, icns_path: Path) -> None:

    '''
    It saves the macOS icon, preferring iconutil (full Retina iconset) over Pillow.
    '''

    if not _save_icns_with_iconutil(img, icns_path):
        img.save(icns_path, format = "ICNS")


def generate_icons(output_dir: Path = ASSETS_DIR) -> dict[str, Path]:

    '''
    It generates PNG, Windows ICO, and macOS ICNS application icons.
    '''

    output_dir.mkdir(parents = True, exist_ok = True)

    base_img = render_icon_image(1024)
    png_path = output_dir / "icon.png"
    ico_path = output_dir / "icon.ico"
    icns_path = output_dir / "icon.icns"

    base_img.save(png_path, format = "PNG")
    _save_ico(base_img, ico_path)
    _save_icns(base_img, icns_path)

    return {"png": png_path, "ico": ico_path, "icns": icns_path}


if __name__ == "__main__":

    paths = generate_icons()
    
    for kind, path in paths.items():
        print(f"Generated {kind}: {path}")