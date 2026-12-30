"""Native-grid C1 training art and neutral training composites."""

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

from engine.color import ADAPTIVE, nearest, oklab, project
from engine.export import verify
from engine.spatial import collapse

GRIDS = {"bust": (64, 64), "body": (128, 256)}


ROLES = (
    "scout", "smith", "ranger", "scholar", "adventurer",
    "herbalist", "merchant", "knight", "explorer", "archer",
)


def prompt_for(theme, role, kind, *, index=None):
    """Use the raw generation index, independent of seed offset and rejects."""
    pose = "front-facing head and shoulders" if kind == "bust" else "full-body figure"
    name = "dark fantasy" if theme == "darkfantasy" else "medieval"
    palette = "deep crimson, obsidian, bone, tarnished silver, old gold accents"
    if theme == "medieval":
        palette = "warm earthy ochre, terracotta, leather, brass trim, dark plum outlines"
        if index is not None and index % 5 == 0:
            garment = "cloak" if kind == "bust" else "tunic"
            palette = f"olive green {garment}, {palette}"
    return (
        f"{palette}, single centered {pose}, {name} {role} character, "
        "2D pixel art, cel shading, plain solid contrasting backdrop"
    )


def snap(sprite, kind):
    """Collapse a centered subject without stretching its proportions."""
    w, h = GRIDS[kind]
    if sprite.size == (w, h) and sprite.getcolors(33) is not None:
        return sprite.copy()
    if kind == "body":
        # A vertical half-canvas retains the square teacher's pixel aspect.
        left, _, right, _ = sprite.getbbox()
        width = sprite.height // 2
        if right - left > width:
            sprite = ImageOps.contain(
                sprite.crop(sprite.getbbox()),
                (width, sprite.height),
                Image.Resampling.NEAREST,
            )
            padded = Image.new("RGBA", (width, width * 2))
            padded.paste(
                sprite, ((width - sprite.width) // 2, (2 * width - sprite.height) // 2)
            )
            sprite = padded
            left, right = 0, width
        x = (left + right - width) // 2
        sprite = sprite.crop((x, 0, x + width, sprite.height))
    _, rgb, visible = collapse(np.asarray(sprite), h, w)
    native = np.zeros((h, w, 4), np.uint8)
    # Preserve small source palettes including exact flat fills.
    colors = sprite.getcolors(33)
    if colors and len(colors) <= 32:
        table = np.array([c[:3] for _, c in colors if c[3]], np.uint8)
        native[visible, :3] = table[nearest(oklab(rgb[visible]), oklab(table / 255))]
    else:
        ids, table = project(rgb, visible, 32, ADAPTIVE, 0, False)
        native[visible, :3] = table[ids[visible]]
    native[visible, 3] = 255
    return Image.fromarray(native)


def check_integrity(alpha):
    """Reject broken silhouettes and substantial detached wisps at native scale."""
    labels, count = ndimage.label(alpha, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel())[1:]
    total = sizes.sum()
    if not count or sizes.max() < 0.90 * total:
        raise ValueError("fragmented")
    primary = sizes.argmax()
    for index, (y, x) in enumerate(ndimage.find_objects(labels)):
        if index == primary or sizes[index] < 0.01 * total:
            continue
        h, w = y.stop - y.start, x.stop - x.start
        if max(h, w) >= 6 * min(h, w):
            raise ValueError("fragmented")


def training_canvas(native, theme):
    check_integrity(np.asarray(native.getchannel("A")))
    w, h = native.size
    scaled = native.resize((4 * w, 4 * h), Image.Resampling.NEAREST)
    table = [color[:3] for _, color in native.getcolors(33) or [] if color[3]]
    verify(np.asarray(native), np.asarray(scaled), table, 32, h, w, 4)
    if (w, h) == GRIDS["bust"]:
        # The export verifier supports 4x and 3x integer passes.
        bust = scaled.resize((12 * w, 12 * h), Image.Resampling.NEAREST)
        verify(np.asarray(scaled), np.asarray(bust), table, 32, 4 * h, 4 * w, 3)
        scaled = bust
    canvas = Image.new("RGB", (1024, 1024), "#E0E0E0")
    canvas.paste(
        scaled, ((1024 - scaled.width) // 2, (1024 - scaled.height) // 2), scaled
    )
    return canvas
