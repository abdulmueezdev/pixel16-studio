"""Procedural full-body control silhouettes. Generated artwork is CC0-1.0."""

from PIL import Image


def full_body(theme: str) -> Image.Image:
    """Original CC0-1.0 front pose on a 1024² transparent control canvas."""
    from PIL import ImageDraw

    ratio = {"medieval": 3, "darkfantasy": 6}[theme]
    head = 792 // ratio
    sprite = Image.new("RGBA", (head, 792))
    draw = ImageDraw.Draw(sprite)
    ink = "#19191e"

    def polygon(*points):
        draw.polygon(
            [(round(x * (head - 1)), round(y * 791)) for x, y in points], fill=ink
        )

    shoulder = 1 / ratio + 0.02
    if ratio == 3:
        draw.ellipse((0, 0, head - 1, head - 1), fill=ink)
        polygon((0.23, 0.52), (0.77, 0.52), (0.92, 0.71), (0.08, 0.71))
    else:
        polygon(
            (0.5, 0), (0.9, 0.07), (0.78, 0.15), (0.5, 1 / 6), (0.22, 0.15), (0.1, 0.07)
        )
        polygon((0.3, 0.44), (0.7, 0.44), (0.79, 0.87), (0.5, 0.72), (0.21, 0.87))
    polygon((0.4, 0.14), (0.6, 0.14), (0.6, shoulder), (0.4, shoulder))
    polygon(
        (0.14, shoulder),
        (0.86, shoulder),
        (0.7, 0.48),
        (0.78, 0.64),
        (0.22, 0.64),
        (0.3, 0.48),
    )
    for side in (0, 1):

        def limb(*points, side=side):
            polygon(*[(abs(side - x), y) for x, y in points])

        limb((0.14, shoulder), (0.32, shoulder), (0.13, 0.62), (0, 0.6))
        limb((0.26, 0.6), (0.48, 0.6), (0.4, 1), (0.08, 1), (0.2, 0.95))

    canvas = Image.new("RGBA", (1024, 1024))
    canvas.paste(sprite, ((1024 - head) // 2, 116))
    return canvas
