"""Attach one verified LoRA and one IP-Adapter per theme batch."""

from pathlib import Path

from ml.c1_scope import checkpoints
from ml.teachers import sha256_file, verify_artifact_manifest
from ml.themes.exemplars import training_rows
from ml.themes.hero import attach, render_stages
from ml.themes.train_lora import recipe


class PairTeacher:
    adapter_kind = "canny"

    def __init__(
        self, teacher, theme, lora: Path, paths, identity, mannequin, hardware, *, seeds_per_attempt
    ):
        cfg = recipe(theme)
        evidence = verify_artifact_manifest(lora, cfg["model_license"])
        if (
            teacher.adapter_kind != "canny"
            or lora.name != f"{theme}.safetensors"
            or evidence["theme_id"] != theme
            or evidence["step"] != checkpoints()[-1]
        ):
            raise ValueError("wrong theme adapter")
        bank = lora.parent / evidence["theme_exemplar_manifest"]
        if sha256_file(bank) != evidence["bank_sha256"] or any(
            r["theme_id"] != theme for r in training_rows(bank)
        ):
            raise ValueError("wrong exemplar lineage")
        self.provenance = {**teacher.provenance, "lora": evidence}
        self.seeds_per_attempt = seeds_per_attempt
        self.theme = theme
        self.plan = {"theme_id": theme, "lora_config": cfg}
        self.paths = paths
        self.identity = identity
        self.mannequin = mannequin
        self.pipe = teacher.pipeline
        attach(self.pipe, paths, lora, "cuda", hardware == "T4")

    def generate_audited(self, source, stage, seed, deadline, *, debug_dir=None, attempt=1):
        results = render_stages(
            self.pipe,
            self.plan,
            source,
            self.mannequin,
            self.identity,
            self.paths,
            "cuda",
            seed,
            stage,
            deadline,
            seeds_per_attempt=self.seeds_per_attempt,
            debug_dir=debug_dir,
            attempt=attempt,
        )
        sprite, report = results[stage]
        if stage == "body":
            report["portrait"] = results["portrait"][1]
        # Keep the full square teacher canvas until native projection.
        return sprite, {**report, "stage": stage}
