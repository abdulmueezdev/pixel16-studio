# Pixel16 Studio system spec · v1

[Data §§1, 3, 5](research/Data.md) defines native art and guardrails. [Content §6](research/Content.md) defines the 80/20 interface. The defaults and wire choices below resolve gaps for parallel development. SSIM floors are calibrated empirically in M1 and M2 using the protocol defined here. [OpenAPI](../contracts/api_contract.json) governs validation. [Mocks](../contracts/mock_responses.json) use operation IDs.

## Production presets

All multipart fields are explicit. Grid strings use ASCII `WxH`. K is a cap on distinct opaque colors, so a simple subject may legitimately use fewer. N is 2, 4 or 8 (default 4). The 1× file always accompanies N×.

| Preset | Grid and K | Controls and defaults | Background and framing |
| --- | --- | --- | --- |
| `avatar` · registration | 32x32, **48x48** or 64x64, K 12–24 (16) | Adaptive Oklab K-Means (default) or DuoKhata-32. Dither 0, outline none or 1 px `#0E1326` sel-out (sel-out default). | YuNet head-and-shoulders crop on by default. Optional centered crop override. IS-Net cutout on by default with strict `{0, 255}` binary alpha. Offer a flat parchment badge behind a cutout in registration preview. |
| `icon` · micro-icons | **16x16** or 24x24, K 6–12 (12) | DuoKhata-32 only, dither 0, 1 px sel-out required. | No face crop. Transparent margin ≥1 px after outlining. Default remove_bg true. With false require usable source alpha. Empty or fully opaque result fails. |
| `scene` · banners | 160x90, **256x144** or 320x180, K 24–32 (32), adaptive up to 64 | DuoKhata-32 by default, Endesga 32, DawnBringer 32 or adaptive. Dither off by default or Bayer 4×4 at 15–30%. No outline. | Center-cover, no face crop or cutout. Flatten incoming transparency on parchment before quantization. Opaque output. |

**Tile rule.** 90 and 180 are not divisible by eight. Use edge replication at bottom to 160×96 or 320×184 for internal 8×8 tile operations only. Discard padding before final projection, counting, SSIM and export. 256×144 is the whole-tile choice for 9-slice work. Never stretch the grid.

**Registration.** Start with “Convert a photo” and “Choose an avatar”. Gallery cards expose name, native size and selection state. Confirm the stable predefined ID without an upload or POST. For custom selection show a circular safe-area preview, keep the downloadable square unmasked and hand off native PNG plus the chosen badge treatment. A badge is a presentation layer. No hidden change to exported alpha. Replacing input or controls invalidates the previous result. Ignore stale requests.

## Five export invariants

1. **Zero-Mixel integer grid lock.** Native RGBA is W×H. For each native coordinate (x,y) all N² RGBA samples in its scaled block equal that exact native texel. Check dimensions too. CSS `image-rendering: pixelated`, nearest-neighbor canvas with smoothing off, integer zoom and scroll when necessary. Never resize to a fractional fit.
2. **Binary alpha.** Intersect mask and source coverage, threshold at ≥0.5 to 255, else 0. Set invisible RGB to zero. At least one visible texel. Ignore transparent RGB in K and palette generation. Check both PNGs over cream and midnight.
3. **Hue-shifted palette.** Use shared dark anchors, cool indigo shadows and warm highlights in 3–5 tone ramps. Locked tables are immutable and ordered. Pick a deterministic subset ≤K, reserving outline colors. Adaptive Oklab K-Means uses visible samples, fixed seed 0, deterministic ordering and gamut-clipped sRGB centers. Review adaptive ramps for flat shading and duplicate tones.
4. **Perceptual matching.** Decode sRGB to linear light before Oklab. Match by minimum `ΔE_ok = sqrt(ΔL² + Δa² + Δb²)` against the final swatches, breaking ties by table order. Round-trip error <1e-4 in normalized float sRGB before byte rounding. PixelOE LAB is for spatial contrast only.
5. **Pixel craft.** No Floyd-Steinberg worms, pillow shading, staircase banding, anti-aliased fringes or uniform black contours. Sel-out uses a darker adjacent in-palette tone on selected native silhouette pixels. Review eyes, margins, cluster readability and directional light at 1× and 4×. Record visual proof alongside automated gates.

For scenes only, index the Bayer matrix by `[y mod 4][x mod 4]` at the native origin. Offset Oklab L by `strength × (entry/16 − 0.5)` and clamp to [0,1] before matching. Strength is a fraction on the wire. Zero bypasses dithering.

```text
 0  8  2 10
12  4 14  6
 3 11  1  9
15  7 13  5
```

### Palette and file contract

The approved `DuoKhata-32` is the v1 default. Its complete, ordered hex table lives in [duokhata-32.json](../assets/palettes/duokhata-32.json). The JSON file is the runtime source of truth. Load and validate it as data so future brand color updates need no engine change. The OpenAPI/mock table is a parity fixture and must match the asset exactly. Do not hard-code DuoKhata hex values in engine code.

Reference values for [Endesga 32](https://lospec.com/palette-list/endesga-32), [DawnBringer 32](https://lospec.com/palette-list/dawnbringer-32) and [Sweetie 16](https://lospec.com/palette-list/sweetie-16) are for contract tests. The Sweetie 16 listing attributes the palette to GrafxKid but does not state a license. GrafxKid's separate CC0 asset pack does not establish rights for this palette. Treat `dhaba-teapot`'s Sweetie 16 assignment as contract-only and remap the sprite to DuoKhata-32 or obtain written clearance before commercial use under the [firewall](ARCHITECTURE.md#commercial-license-firewall). Adaptive Oklab K-Means has no GET table.

The manifest records preset, grid, scale, palette ID, K and **used** hex swatches in palette order. Download it as JSON. For .hex strip `#`, write one uppercase RRGGBB per LF-terminated line in the same order. Every response contains raw base64 PNGs. Add a data URI prefix only for rendering. Reject missing artifacts, mismatched counts or a failed gate before enabling download.

## Runtime gate

Compute luminance SSIM on [0,1] at native size against the identically framed, area-reduced pre-simplification source. Use the same binary mask and cream matte for comparison, equal channel handling on both sides, sRGB luma weights (0.2126, 0.7152, 0.0722), 7×7 uniform valid windows, population covariance, K1=0.01 and K2=0.03. Average window scores. Keep full precision for gating.

Data defines no numeric floor. TASK-01 establishes candidate bounds from deterministic synthetic portrait, icon and scene fixtures, including known acceptable output and injected structural failures. TASK-02 calibrates the final per-preset floor using framed, masked and opaque preprocessing fixtures. Record fixture inputs, expected pass/fail, measured SSIM, aggregation and selected threshold(s) in AI_MEMORY.md. Equality passes. M6 validates those floors on held-out data before v2 activation and records any evidence-based change. Missing, non-finite or below-floor student SSIM, failed uniformity, wrong dimensions, illegal colors, excess K or non-binary alpha triggers one deterministic retry. V1 SSIM is diagnostic because the fallback itself is the reference path. V1 must still pass all hard export checks and report finite telemetry. Invalid deterministic output returns a structured failure.

## Hybrid Pixel-Fintech UI · M4/M5

- Keep 80% of the UI quiet and legible. Reserve the 20% pixel treatment for artwork, frames, primary actions, icons and short Latin badges. Parchment #F7F3EA canvas, midnight #1C2447 text, lantern gold #F7BF45 emphasis. Midnight on cream ≈13.62∶1 and on gold ≈8.97∶1. Never use gold text on cream.
- Use 2px solid ink borders, square or stepped corners, `--pixel-shadow: 4px 4px 0 #1C2447` (−4px horizontal in RTL). Use `duration-0` presses or `steps(2, end)` for short state changes. Disable motion on reduced-motion preference. No flicker. Use `h-dvh` with scrollable content and safe-area spacing.
- System sans for all labels, controls and prose. Use a system Urdu-capable fallback with shaping and 1.8–2.1 line height. Test English, Roman Urdu and اردو with `lang`, root `dir=rtl`, logical spacing and mirrored controls. Pixel fonts only for Latin eyebrows/badges. Use `tabular-nums` for PKR, dimensions, K and telemetry. Do not bundle uncleared fonts.
- WCAG AA minimum 4.5∶1 for text and 3∶1 for UI boundaries and focus, target AAA 7∶1 for core text. Provide named file input and keyboard equivalent to drop, radio selection with arrow keys, persistent focus rings, text labels for swatches and errors, 44×44 CSS px targets and polite live progress. Test 320 px width, desktop, 200% zoom, RTL and reduced motion.
- Keep primary controls above preview on small screens. Provide original/result comparison, integer zoom, swatches, allowed preset controls, 1×/N× PNG, .hex and JSON downloads. Disable invalid combinations. On error preserve settings, announce cause, offer retry or gallery. Explicit **Mock / Live** switch with visible mock badge. Mock mode never posts a photo. Live failure must stay visible with optional explicit switch to mock. Test each mode independently.
