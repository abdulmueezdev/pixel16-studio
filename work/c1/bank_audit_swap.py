"""CPU audit of an 80-tile C1 bank before LoRA training.

Run from the project root with python -m work.c1.bank_audit_swap BANK_DIR
r1c2 medieval-010. Use 1-based contact coordinates or manifest IDs.
Recheck the new contact sheet before resuming from the updated bank.tar.
"""

import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image

from ml.c1_artifacts import pack_bank
from ml.stage_colab import extract_data
from ml.themes.exemplars import bank_census, paste_tile, training_rows


def _slots(rows, flagged):
    ids = {row["id"]: i for i, row in enumerate(rows)}
    slots: set[int] = set()
    for flag in flagged:
        match = re.fullmatch(r"r([1-8])c(10|[1-9])", flag)
        if match:
            slot = (int(match[1]) - 1) * 10 + int(match[2]) - 1
        elif flag in ids:
            slot = ids[flag]
        else:
            raise ValueError(f"unknown tile: {flag}")
        if slot in slots:
            raise ValueError(f"duplicate tile: {flag}")
        slots.add(slot)
    if not slots:
        raise ValueError("no flagged tiles")
    return sorted(slots)


def swap(directory: Path, flagged: list[str]) -> dict[str, str]:
    """Replace flagged tiles in place and return old-to-new IDs after validation."""
    source = directory / "training.json"
    archive = directory / "bank.tar"
    data = json.loads(source.read_text())
    rows = data["sprites"]
    slots = _slots(rows, flagged)
    reserves = data.get("reserves", [])
    if len(reserves) < len(slots):
        raise ValueError(f"need {len(slots)} screened reserves, found {len(reserves)}")
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        stage = Path(temp)
        bank = stage / source.name
        if archive.exists():
            extract_data(str(archive), temp)
            if json.loads(bank.read_text()) != data:
                raise ValueError("bank.tar and training.json disagree")
        else:
            training_rows(source)
            shutil.copyfile(source, bank)
            for row in rows + reserves:
                shutil.copyfile(directory / row["file"], stage / row["file"])
        training_rows(bank)
        rejected = data["rejected"]
        seeds = {str(row["seed"]) for row in rows + reserves}
        if seeds.intersection(rejected) or len(seeds) + len(rejected) != data["raw"]:
            raise ValueError("inconsistent raw census")
        changes = {}
        # batch() accepts in generation order, including its screened overflow.
        for slot in slots:
            old = rows[slot]
            replacement = reserves.pop(0)
            rejected[str(old["seed"])] = "halo_frame"
            rows[slot] = replacement
            changes[old["id"]] = replacement["id"]
        data["census"] = bank_census(data["raw"], rows, rejected, reserves)
        bank.write_text(json.dumps(data, indent=2))
        training_rows(bank)
        census = stage / "rejects.json"
        census.write_text(json.dumps(data["census"], indent=2))
        sheet = Image.new("RGB", (1600, 1280), "#ded8cc")
        for index, row in enumerate(rows):
            with Image.open(stage / row["file"]) as canvas:
                paste_tile(sheet, canvas, index)
        contact = stage / f"exemplar_contact_{data['theme']}.png"
        sheet.save(contact)
        # Publish the resume archive last, only after all checks and rendering.
        packed = stage / archive.name
        if packed.exists():
            raise ValueError("unexpected nested bank.tar")
        pack_bank(bank, rows)
        for path in (contact, census, bank, packed):
            path.replace(directory / path.name)
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank_dir", type=Path)
    parser.add_argument("flagged", nargs="+")
    args = parser.parse_args()
    print(json.dumps(swap(args.bank_dir, args.flagged), indent=2))
