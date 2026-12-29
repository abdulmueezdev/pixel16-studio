"""Build provenance-checked, human-curated theme exemplar banks."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from PIL import Image

from ml.teachers import sha256_file
from ml.themes.clearance import screen

THEMES = {"medieval", "darkfantasy"}
CURATION_CHECKS = {
    "original_subject",
    "license_evidence_checked",
    "game_asset_free",
    "pixel_craft_reviewed",
    "theme_fit_reviewed",
}
PROHIBITED = (
    "eastward", "blasphemous", "danbooru", "insightface", "instantid",
    "rmbg", "animegan", "wuzongwei6", "ffhq", "celeba", "imagenet",
    "nerijs/pixel-art-xl", "game asset", "game screenshot",
)


def _asset(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("exemplar file path is required")
    path = (root / value).resolve()
    if root.resolve() not in path.parents or not path.is_file():
        raise ValueError("exemplar files must be inside the bank root")
    return path


def validate_sprite_record(record: dict, root: str | Path) -> dict:
    """Validate one sprite's source license, model evidence, review, and digest."""
    screen(record)
    required = {
        "id", "file", "theme_id", "source_id", "source_url", "license_url",
        "attribution", "license", "sha256", "model", "model_source_url",
        "model_revision", "model_license", "use_restrictions_included", "curation",
    }
    if not required.issubset(record):
        raise ValueError(f"exemplar provenance missing: {sorted(required - record.keys())}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(record["id"])):
        raise ValueError("exemplar id must be a lowercase slug")
    if record["theme_id"] not in THEMES:
        raise ValueError("exemplar theme must be medieval or darkfantasy")
    if record["license"] != "CC0-1.0":
        raise ValueError("exemplar base must have CC0-1.0 evidence")
    if record["model"] != "SDXL-Lightning" or record["model_license"] != "CreativeML Open RAIL++-M" or record["use_restrictions_included"] is not True:
        raise ValueError("SDXL-Lightning Open RAIL++-M restrictions are required")
    for field in ("source_id", "source_url", "license_url", "attribution", "model", "model_source_url", "model_revision"):
        if not isinstance(record[field], str) or not record[field].strip():
            raise ValueError(f"exemplar provenance field {field} is required")
    if not all(record[key].startswith("https://") for key in ("source_url", "license_url", "model_source_url")):
        raise ValueError("exemplar provenance requires HTTPS evidence")
    if not re.fullmatch("[0-9a-f]{40}", record["model_revision"]):
        raise ValueError("expected pinned SDXL-Lightning revision")
    provenance = " ".join(str(record[field]) for field in required - {"curation"})
    if any(term in provenance.casefold() for term in PROHIBITED):
        raise ValueError("prohibited game or training source in exemplar provenance")
    checks = record["curation"]
    if not isinstance(checks, dict) or not CURATION_CHECKS.issubset(checks) or any(
        checks[key] is not True for key in CURATION_CHECKS
    ):
        raise ValueError("all human-curation checks must be approved")
    path = _asset(Path(root), record["file"])
    if path.suffix.lower() != ".png" or sha256_file(path) != record["sha256"]:
        raise ValueError("exemplar PNG digest does not match its provenance")
    with Image.open(path) as image:
        if image.format != "PNG":
            raise ValueError("expected a PNG sprite")
        image.verify()
    return record


def validate_bank_manifest(path: str | Path) -> list[dict]:
    manifest_path = Path(path).resolve()
    manifest = json.loads(manifest_path.read_text())
    records = manifest.get("sprites")
    if manifest.get("version") != 1 or not isinstance(records, list) or not records:
        raise ValueError("invalid or empty exemplar bank manifest")
    ids: set[str] = set()
    for record in records:
        validate_sprite_record(record, manifest_path.parent)
        if record["id"] in ids:
            raise ValueError("exemplar ids must be unique")
        ids.add(record["id"])
    return records


def build_exemplar_bank(source_manifest: str | Path, output_dir: str | Path) -> Path:
    """Copy reviewed source PNGs and write an index plus one provenance file per sprite."""
    source_path = Path(source_manifest).resolve()
    output = Path(output_dir).resolve()
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("exemplar bank output directory must be empty")
    records = [json.loads(line) for line in source_path.read_text().splitlines() if line.strip()]
    if not records:
        raise ValueError("source exemplar manifest is empty")
    output.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    staged: list[dict] = []
    for row in records:
        validate_sprite_record(row, source_path.parent)
        if row["id"] in seen:
            raise ValueError("exemplar ids must be unique")
        seen.add(row["id"])
        destination = output / "sprites" / row["theme_id"] / f"{row['id']}.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(_asset(source_path.parent, row["file"]), destination)
        item = {**row, "file": destination.relative_to(output).as_posix()}
        (output / f"{row['id']}.json").write_text(
            json.dumps(item, indent=2, sort_keys=True) + "\n"
        )
        staged.append(item)
    index = output / "bank.json"
    index.write_text(json.dumps({"version": 1, "sprites": staged}, indent=2, sort_keys=True) + "\n")
    validate_bank_manifest(index)
    return index
