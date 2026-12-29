"""Native-grid C1 training art and opaque chroma composites."""

import numpy as np
from PIL import Image

from engine.color import ADAPTIVE, nearest, oklab, project
from engine.export import verify
from engine.spatial import collapse
from ml.themes.identity import KEYS

GRIDS = {"bust": (64, 64), "body": (128, 256)}


def prompt_for(theme, role, kind):
    field = {"medieval": "magenta", "darkfantasy": "green"}[theme]
    pose = "front-facing bust" if kind == "bust" else "full body, feet visible"
    name = "dark fantasy" if theme == "darkfantasy" else "medieval"
    return (
        f"flat 2D {name} pixel art game sprite, {role}, {pose}, single figure, "
        "hand-placed pixel clusters, hard-edged cel shading, crisp 1px outline, "
        "orthographic front view, no 3D render, no glossy plastic, no volumetric lighting, "
        f"subject colors fully opaque and distinct from the uniform flat solid {field} field"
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
            raise ValueError("body too wide")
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


def training_canvas(native, theme):
    w, h = native.size
    scaled = native.resize((4 * w, 4 * h), Image.Resampling.NEAREST)
    table = [color[:3] for _, color in native.getcolors(33) or [] if color[3]]
    verify(np.asarray(native), np.asarray(scaled), table, 32, h, w, 4)
    canvas = Image.new("RGB", (1024, 1024), KEYS[theme])
    canvas.paste(
        scaled, ((1024 - scaled.width) // 2, (1024 - scaled.height) // 2), scaled
    )
    return canvas
