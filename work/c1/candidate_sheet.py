"""CPU audit for PROBE_DEBUG=1. Pass NOT_FOR_TRAINING.zip or a debug directory."""

import argparse
import json
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROW = 202
COLUMN = 478
HEADER = 54
GOOD, BAD, MUTED = "#62dfaa", "#ff9086", "#adc0d0"


def panel(canvas, path, x, y):
    if path.is_file():
        with path.open("rb") as stream, Image.open(stream) as image:
            tile = ImageOps.pad(
                image.convert("RGBA"), (172, 172), Image.Resampling.NEAREST
            )
            canvas.paste("#b1bac3", (x, y, x + 172, y + 172))
            canvas.paste(tile, (x, y), tile)


def metrics(record):
    if "error" in record:
        return str(record["error"])
    if "cosine" not in record:
        return ""
    delta = record["median_dL"]
    return (
        f"cos   {record['cosine']:.4f}\n"
        f"skin_dL   {delta['skin']:.4f}\n"
        f"hair_dL   {delta['hair']:.4f}\n"
        f"border_dL   {record['border_dL']:.4f}\n"
        f"purge_fraction   {record['purge_fraction']:.4f}"
    )


def render(root, output):
    rows = []
    for theme in sorted(root.iterdir(), key=lambda p: p.name):
        if not theme.is_dir() or theme.name not in {"medieval", "darkfantasy", "none"}:
            continue
        for folder in sorted(theme.iterdir(), key=lambda p: p.name):
            if not folder.is_dir():
                continue
            decision = folder / "decision.json"
            result = json.loads(decision.read_text()) if decision.is_file() else {}
            records = [
                (p, json.loads(p.read_text()))
                for p in folder.iterdir()
                if p.name.endswith(".json") and p.name != "decision.json"
            ]
            records.sort(key=lambda item: (item[1]["stage"] == "body", item[1]["seed"]))
            rows.append((theme.name, folder, result, records))
    if not rows:
        raise ValueError("no candidate attempts")
    columns = max(1, max(len(row[3]) for row in rows))
    canvas = Image.new(
        "RGB", (388 + COLUMN * columns, HEADER + ROW * len(rows)), "#111a24"
    )
    draw = ImageDraw.Draw(canvas)
    draw.font = ImageFont.load_default(size=16)
    draw.text(
        (18, 16),
        "CANDIDATE    /    NOT_FOR_TRAINING       |       source head    /    render and audit",
        fill="white",
    )
    for i, (theme, folder, result, records) in enumerate(rows):
        top = HEADER + ROW * i
        accepted = result.get("accepted")
        status, color = ("ACCEPTED", GOOD) if accepted else ("REJECTED", BAD)
        if accepted is None:
            status, color = "NO PAIR DECISION", MUTED
        draw.rectangle((0, top, canvas.width, top + ROW - 3), fill="#202d3a")
        draw.rectangle((0, top, 5, top + ROW - 3), fill=color)
        draw.text(
            (18, top + 25), f"{theme}\nAttempt {folder.name}", fill="white", spacing=7
        )
        draw.text((18, top + 95), status, fill=color)
        draw.text((18, top + 123), result.get("reason") or "", fill=MUTED)
        panel(canvas, folder / "source.png", 195, top + 13)
        for j, (path, record) in enumerate(records):
            x = 388 + COLUMN * j
            stem = path.name[:-5]
            raw = folder / (stem + ".raw.png")
            panel(
                canvas, raw if raw.is_file() else folder / (stem + ".png"), x, top + 13
            )
            label = f"{record['stage']}   {record['seed']}"
            if raw.is_file():
                label += "   RAW"
            elif record.get("pass") is False:
                label += "   FAIL"
            elif (
                result.get("chosen") == record["seed"]
                and record["stage"] == records[-1][1]["stage"]
            ):
                label += "   SELECTED"
            draw.text(
                (x + 188, top + 21),
                label,
                fill=BAD if "error" in record or record.get("pass") is False else MUTED,
            )
            draw.text((x + 188, top + 56), metrics(record), fill="white", spacing=7)
    canvas.save(output)
    return len(rows)


def sheet(source, output):
    if source.is_dir():
        return render(source, output)
    with zipfile.ZipFile(source) as archive:
        return render(zipfile.Path(archive), output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    target = args.source.parent / "CANDIDATE_NOT_FOR_TRAINING.png"
    print(f"{sheet(args.source, target)} attempts saved to {target}")
