# M6 modular student

All training and export logic lives in Python modules. The model is a clean-room width-24 NAFNet-Small with encoder depths `[1, 1, 2, 8]`, a seven-block bottleneck, standard `nn.LayerNorm`, and preset FiLM for `avatar`, `icon`, and `scene`. The model predicts simplified RGB on the v1 native grid; existing framing, masks, Oklab projection, alpha, palette and export invariants remain deterministic. ONNX input uses the architecture's fixed 256×256 working canvas; framing pads and unpads around inference.

- `model.py` defines the student and trainable parameter count.
- `losses.py` implements the weighted Oklab-L1, LPIPS feature distance, PatchGAN, Sobel, and straight-through palette terms. LPIPS feature and learned channel weights must be supplied as a reviewed local bundle.
- `teachers.py` loads a locally staged SDXL-Lightning four-step UNet with a local Apache-2.0 T2I-Adapter. No model download occurs.
- `gen_pairs.py` applies DINOv2 and per-preset SSIM identity floors, the existing v1 cleaner, pixel-hash deduplication, identity-group splits, and a single uncompressed tar.
- `train_student.py` trains with AdamW/cosine, device-specific AMP, safe pixel-grid augmentations, five-epoch checkpoints, and held-out LPIPS/SSIM/palette metrics.
- `export_onnx.py` creates opset-18 ONNX with FP16 convolution weights, FP32 LayerNorm and RGB head, strips non-inference node metadata, then runs checker and CPU Runtime parity.
- `preflight.py` verifies every source, local model digest, rights manifest, and LPIPS lineage without allocating a GPU.
- `COLAB_RUNBOOK.md` holds the operator steps. `stage_colab.py` and `colab_job.py` are `.py` entrypoints, not notebook logic.

Install the local CPU gate with `uv pip install --torch-backend cpu -r requirements-test.txt` from this directory. From the repository root, run `python -m pytest -q`. Read `COLAB_RUNBOOK.md` before any host allocation.

Weights are not included. The code cannot pass production preflight until the operator stages the reviewed LPIPS bundle, DINOv2 bundle, teacher checkpoints, licensed source manifest, and their complete digest records.
