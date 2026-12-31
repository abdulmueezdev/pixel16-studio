# Pixel16 Studio v1.0.0

Pixel16 Studio ships the deterministic v1 converter. The product tag is `v1.0.0`. The [OpenAPI contract](../contracts/api_contract.json) stays at **v2.1.0** and the local API uses `/api/v1`.

**M7 live acceptance PASSED.** Export invariants passed on 10/10 live conversions. Reticle verified 9/9 preset and theme combinations, and its gate passed. See [B66](../AI_MEMORY.md).

## Convert an image

Choose one still PNG or JPEG up to 10 MiB and 16,777,216 decoded pixels. Enter a grid such as `48x48` or `160x90`. Each axis accepts **8–512 pixels**. The result includes a native PNG, a scaled PNG, the used palette and a JSON manifest.

| Preset | Color budget | Controls |
| --- | ---: | --- |
| Avatar | 12–64 | Optional YuNet face crop, IS-Net background removal and selective outline. No user dithering. |
| Icon | 6–64 | Supply transparency or use cutout. Selective outlines preserve a transparent margin. No face crop or dithering. |
| Scene | 24–64 | Contain the whole image on cream by default or choose center cover. Optional ordered dithering at 0.15–0.30. |

Theme and palette are independent. Choose `none` for ungraded color, `medieval` for warmer midtones and lifted shadows, or `darkfantasy` for deeper shadows with gold and crimson accents. The three locked Pixel16 palettes each cap output at 32 colors. Adaptive Oklab K-Means supports the full preset budget.

## Five export invariants

1. **Integer scaling.** Each native pixel becomes an identical square of RGBA pixels at 2×, 3×, 4× or 8×.
2. **Binary alpha.** Every pixel is opaque or fully transparent. Transparent RGB is zero and at least one pixel must be visible.
3. **Palette discipline.** Visible colors stay within the selected budget. Locked palettes use ordered, hue-shifted ramps. Adaptive palettes use a fixed seed.
4. **Perceptual matching.** Convert sRGB through linear light to Oklab, then choose the nearest swatch by ΔE_ok. Palette order breaks ties.
5. **Pixel craft.** Review clusters, lighting and silhouettes at 1× and 4×. Selective outlines use nearby darker palette tones. Reject fringes, banding, pillow shading, uniform black contours and Floyd–Steinberg artifacts.

See the [system specification](SYSTEM_SPEC.md#five-export-invariants) for the full checks.

## Run locally

Use Python 3.14, Rust with Cargo, and Node.js with npm. From the repository root on Linux or macOS, install the runtime, build the decoder, fetch the two pinned models and start the API.

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cargo build --locked --release --manifest-path api/decoder/Cargo.toml
python scripts/fetch_weights.py --with-cutout
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal at the repository root, check the API and start the web app.

```sh
curl -fsS http://127.0.0.1:8000/api/v1/health
cd web
npm ci
npm run dev
```

Expect `{"yunet":true,"cutout":true,"nafnet_student_v2":false}`. Open [Pixel16 Studio](http://127.0.0.1:5173).

## Why v2 stays disabled

Across 30 evaluations, the regression student peaked at 0.7933 SSIM and 0.4911 palette accuracy, below the respective gates of 0.8182 and 0.6189. The final palette classifier reached 82.14% training accuracy after 300 CPU steps against a 95% requirement. R4 was never allocated. M6 closed at v1.5 with the student unpinned. C1 and C2 artifacts remain audit evidence without publication approval. See [B59–B64 and decisions A28–A29](../AI_MEMORY.md).

## Latency caveat

In the [B21 comparison](../AI_MEMORY.md), both revisions reached 100°C and throttled on AC power. Avatar and scene p95 latency exceeded their targets on both builds. The comparison points to thermal limits and found no evidence that framing or grading changes caused the slowdown. Repeat measurements under stable cooling before using these timings for capacity planning.

After cooldown, the [B66 re-measurement](../AI_MEMORY.md) repeated the B21 protocol with two warmups and 20 serial measurements per preset. All three p95 latency results cleared the original gates without any threshold changes.

| Preset | Cooled p95 | Gate |
| --- | ---: | ---: |
| Avatar | 2030.13 ms | ≤2500 ms |
| Icon | 6.89 ms | ≤60 ms |
| Scene | 361.50 ms | ≤600 ms |
