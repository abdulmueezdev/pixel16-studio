"""Export an M6 student with FP16 Conv weights and validate ONNX CPU parity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import onnx
import torch
from onnx import TensorProto, helper, numpy_helper

from engine.spatial import area
from ml.model import PRESETS, THEMES, NAFNetSmall, parameter_count
from ml.train_student import PairTarDataset


def _prepare_canvas(rgb_chw: torch.Tensor, height: int, width: int) -> np.ndarray:
    rgb = np.clip(rgb_chw.permute(1, 2, 0).detach().cpu().numpy().astype(np.float64), 0.0, 1.0)
    h, w = rgb.shape[:2]
    ratio = min(1.0, height / h, width / w)
    rh, rw = max(1, round(h * ratio)), max(1, round(w * ratio))
    canvas = np.pad(area(rgb, rh, rw), ((0, height - rh), (0, width - rw), (0, 0)), mode="edge")
    return canvas.transpose(2, 0, 1)[None].astype(np.float32)


def _fp16_convolution_weights(model: onnx.ModelProto, *, classification: bool = False) -> int:
    skip: tuple[str, ...] = ("rgb_head", "class_head", "palettes")
    if classification:
        # Rounding the unscaled skip path can flip close class decisions.
        skip += ("intro.", "down.", "up.")
    initializers = {item.name: item for item in model.graph.initializer}
    converted = 0
    converted_names = set()
    fp16_initializers = []
    casts = {}
    for index, node in enumerate(model.graph.node):
        if node.op_type != "Conv" or len(node.input) < 2:
            continue
        weight = initializers.get(node.input[1])
        if (weight is None or weight.data_type != TensorProto.FLOAT
                or any(key in weight.name.lower() for key in skip)):
            continue
        value = numpy_helper.to_array(weight).astype(np.float16)
        new_name = weight.name + "_fp16"
        fp16_initializers.append(numpy_helper.from_array(value, name=new_name))
        converted_names.add(weight.name)
        cast_name = new_name + "_to_fp32"
        casts[cast_name] = helper.make_node("Cast", [new_name], [cast_name], name=cast_name,
                                            to=TensorProto.FLOAT)
        node.input[1] = cast_name
        converted += 1
    if converted:
        retained = [item for item in model.graph.initializer if item.name not in converted_names]
        del model.graph.initializer[:]
        model.graph.initializer.extend(retained)
        model.graph.initializer.extend(fp16_initializers)
        # Cast nodes must appear before the Conv nodes that consume them.
        nodes = list(model.graph.node)
        del model.graph.node[:]
        for node in nodes:
            cast = casts.get(node.input[1]) if node.op_type == "Conv" and len(node.input) > 1 else None
            if cast is not None:
                model.graph.node.append(cast)
            model.graph.node.append(node)
    return converted


def export_model(
    model: NAFNetSmall,
    output_path: str | Path,
    *,
    height: int = 32,
    width: int = 32,
    opset: int = 18,
    verify_runtime: bool = True,
    validation_archive: str | Path | None = None,
    max_validation_samples: int = 12,
    themed: bool = False,
    themed_avatars: bool = False,
) -> dict:
    if themed_avatars or model.classification:
        themed = True
    if opset < 14:
        raise ValueError("M6 requires ONNX opset 14 or newer")
    if max_validation_samples < 1:
        raise ValueError("max_validation_samples must be at least 1")
    try:
        import onnxruntime as ort
    except ImportError as exc:
        raise RuntimeError("CPU parity verification requires onnxruntime") from exc
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    model = model.eval().cpu().float()
    sample = torch.rand(1, 3, height, width, dtype=torch.float32)
    preset_ids = torch.zeros(1, dtype=torch.long)
    theme_ids = torch.zeros(1, dtype=torch.long)
    onnx_program = torch.onnx.export(
        model, (sample, preset_ids, theme_ids) if themed else (sample, preset_ids), dynamo=True,
        input_names=["image", "preset_id"] + (["theme_id"] if themed else []),
        output_names=["simplified_rgb"],
        opset_version=opset,
    )
    if onnx_program is None:
        raise RuntimeError("ONNX export returned no program")
    onnx_program.save(str(output_path))
    graph = onnx.load(str(output_path))
    conv_count = _fp16_convolution_weights(graph, classification=model.classification)
    # Exporter node metadata includes per-node debug payloads that add hundreds
    # of KB but are not needed for inference or parity checking.
    for node in graph.graph.node:
        del node.metadata_props[:]
    onnx.helper.set_model_props(graph, {"pixel16.params": str(parameter_count(model)),
                                        "pixel16.conv_weights": "FP16",
                                        "pixel16.layer_norm_and_rgb_head": "FP32"})
    onnx.checker.check_model(graph)
    onnx.save(graph, str(output_path))
    parity: dict[str, object] = {"max_abs": 0.0, "mean_abs": 0.0, "allclose": True, "samples": 0}
    if verify_runtime:
        session = ort.InferenceSession(str(output_path), providers=["CPUExecutionProvider"])
        max_error, mean_error = 0.0, 0.0
        count = 0
        presets_checked: set[str] = set()
        if validation_archive is not None:
            probes: list[tuple[np.ndarray, int, int]] = []
            with PairTarDataset(validation_archive, "validation") as validation:
                groups = tuple(t for t in THEMES if t != "none") if themed_avatars else tuple(PRESETS)
                buckets: dict[str, list[int]] = {key: [] for key in groups}
                for idx, record in enumerate(validation.records):
                    key = record["theme_id"] if themed_avatars else record["preset"]
                    buckets[key].append(idx)
                missing = [key for key in groups if not buckets[key]]
                if missing:
                    raise ValueError(f"validation archive missing group(s): {', '.join(missing)}")
                cursor = 0
                while len(probes) < max_validation_samples:
                    added = False
                    for bucket in buckets.values():
                        if cursor < len(bucket) and len(probes) < max_validation_samples:
                            row = validation[bucket[cursor]]
                            preset = row["preset"]
                            probes.append(
                                (_prepare_canvas(row["input"][:3], height, width), PRESETS[preset],
                                 THEMES[row["theme_id"]] if themed else 0)
                            )
                            presets_checked.add(preset)
                            added = True
                    if not added:
                        break
                    cursor += 1
            source_kind = "validation"
        else:
            probes = [
                (
                    np.random.default_rng(500 + preset_id).random((1, 3, height, width), dtype=np.float32),
                    preset_id,
                    theme_id,
                )
                for preset_id in range(len(PRESETS))
                for theme_id in range(len(THEMES) if themed else 1)
            ]
            presets_checked.update(PRESETS)
            source_kind = "synthetic"
        for test, preset_id, theme_id in probes:
            with torch.inference_mode():
                expected = model(torch.from_numpy(test), preset_id, theme_id).numpy()
            actual = session.run(["simplified_rgb"], {"image": test,
                                                       "preset_id": np.array([preset_id], np.int64),
                                                       **({"theme_id": np.array([theme_id], np.int64)} if themed else {})})[0]
            delta = np.abs(expected - actual)
            max_error = max(max_error, float(delta.max()))
            mean_error += float(delta.mean())
            count += 1
            if model.classification and not np.array_equal(expected, actual):
                raise AssertionError(f"palette index parity failed for theme {theme_id}: {delta.max()}")
            if not np.allclose(expected, actual, atol=2e-2, rtol=2e-2):
                raise AssertionError(f"ONNX Runtime parity failed for preset {preset_id}: {delta.max()}")
        parity = {
            "max_abs": max_error,
            "mean_abs": mean_error / count,
            "allclose": True,
            "samples": count,
            "source": source_kind,
            "theme_ids_checked": sorted({t for _, _, t in probes}),
            "presets_checked": sorted(presets_checked),
        }
    return {"path": str(output_path), "bytes": output_path.stat().st_size,
            "params": parameter_count(model),
            "opset": next(item.version for item in graph.opset_import if item.domain == ""),
            "fp16_conv_tensors": conv_count, "parity": parity}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--opset", type=int, default=18)
    parser.add_argument("--height", type=int, default=256)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--validation-archive")
    parser.add_argument("--themed", action="store_true")
    parser.add_argument("--classification", action="store_true")
    args = parser.parse_args()
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    model = NAFNetSmall(classification=args.classification)
    model.load_state_dict(checkpoint.get("model", checkpoint))
    print(json.dumps(export_model(
        model,
        args.output,
        height=args.height,
        width=args.width,
        opset=args.opset,
        validation_archive=args.validation_archive, themed=args.themed,
    ), sort_keys=True))


if __name__ == "__main__":
    main()
