# Pixel16 Studio system spec · v2.1.0

A15 limits the product to a personal converter and offline forge. Registration, predefined avatar selection, their endpoint and gallery assets are retired. The frozen [OpenAPI contract](../contracts/api_contract.json) governs validation. [Mocks](../contracts/mock_responses.json) use operation IDs.

## Production presets

Upload one still PNG or JPEG. Grid strings use ASCII decimal WxH with one to three digits per dimension. After parsing, each side must be 8–512 and the area at most 262144 pixels. The sizes below are shortcuts. K caps distinct opaque colors. Every native 1× PNG comes with an integer 2×, 3×, 4× or 8× export.

| Preset | Examples | K | Framing and controls |
| --- | --- | --- | --- |
| Avatar | 32², 48², 64² | 12–64 | Optional face crop and cutout. Recenter on the retained mask component when both are available. Optional sel-out, zero user dither. |
| Icon | 16², 24² | 6–64 | Require transparent input or successful cutout. Preserve a transparent margin after mandatory sel-out. No face crop or user dither. |
| Scene | 160×90, 256×144, 320×180 | 24–64 | Contain by default or center-cover. Flatten onto cream. No face crop, cutout or outline. Dither off or 0.15–0.30. |

Only scenes accept the framing field. Never count internal padding in SSIM, palette or exports. Changes to source or settings invalidate prior results. Ignore stale responses.

## Five export invariants

1. **Zero-Mixel integer grid lock.** Native RGBA is W×H. For each native coordinate (x,y) all N² RGBA samples in its scaled block equal that exact native texel. Check dimensions too. CSS `image-rendering: pixelated`, nearest-neighbor canvas with smoothing off, integer zoom and scroll when necessary. Never resize to a fractional fit.
2. **Binary alpha.** Intersect mask and source coverage, threshold at ≥0.5 to 255, else 0. Set invisible RGB to zero. At least one visible texel. Ignore transparent RGB in K and palette generation. Check both PNGs over cream and midnight.
3. **Hue-shifted palette.** Use shared dark anchors, cool indigo shadows and warm highlights in 3–5 tone ramps. Locked tables are immutable and ordered. Pick a deterministic subset ≤K, reserving outline colors. Adaptive Oklab K-Means uses visible samples, fixed seed 0, deterministic ordering and gamut-clipped sRGB centers. Review adaptive ramps for flat shading and duplicate tones.
4. **Perceptual matching.** Decode sRGB to linear light before Oklab. Match by minimum `ΔE_ok = sqrt(ΔL² + Δa² + Δb²)` against the final swatches, breaking ties by table order. Round-trip error <1e-4 in normalized float sRGB before byte rounding. PixelOE LAB is for spatial contrast only.
5. **Pixel craft.** No Floyd-Steinberg worms, pillow shading, staircase banding, anti-aliased fringes or uniform black contours. Sel-out uses a darker adjacent in-palette tone on selected native silhouette pixels. Review eyes, margins, cluster readability and directional light at 1× and 4×. Record visual proof alongside automated gates.

For user-controlled scene dither, index the Bayer matrix by `[y mod 4][x mod 4]` at the native origin. Offset Oklab L by `strength × (entry/16 − 0.5)` and clamp to [0,1] before matching. Strength is a fraction on the wire. Zero disables this control. Medieval grading has a separate smooth-region Bayer pass.

```text
 0  8  2 10
12  4 14  6
 3 11  1  9
15  7 13  5
```

### Palette and file contract

The [asset tables](../assets/palettes/) define Pixel16-32, Pixel16-Medieval-32 and Pixel16-DarkFantasy-32. Each has 32 ordered entries. Check exact equality against the mock and live palette response. Adaptive Oklab K-Means has no locked table. A16 changes only theme swatch values. Theme and palette are independent. The default theme `none` bypasses grading. Medieval lifts shadows and warms midtones. Dark fantasy compresses shadows and reserves high chroma for gold and crimson accents.

The manifest records preset, grid, scale, palette ID, K and **used** hex swatches in palette order. Download it as JSON. For .hex strip `#`, write one uppercase RRGGBB per LF-terminated line in the same order. Every response contains raw base64 PNGs. Add a data URI prefix only for rendering. Reject missing artifacts, mismatched counts or a failed gate before enabling download.

## Runtime gate

Compute luminance SSIM on [0,1] at native size against the identically framed, area-reduced pre-simplification source. Use the same binary mask and cream matte for comparison, equal channel handling on both sides, sRGB luma weights (0.2126, 0.7152, 0.0722), 7×7 uniform valid windows, population covariance, K1=0.01 and K2=0.03. Average window scores. Keep full precision for gating.

TASK-10 establishes the avatar floor at 0.8901706384198982 using post-framing failures on center, edge and masked fixtures. Icon and scene retain 0.8944220200894524 and 0.8044620169399483. Recalibrate only with strict separation and record the next float above the worst failure in AI_MEMORY. Equality passes. M6 validates those floors on held-out data before v2 activation and records any evidence-based change. Missing, non-finite or below-floor student SSIM, failed uniformity, wrong dimensions, illegal colors, excess K or non-binary alpha triggers one deterministic retry. V1 SSIM is diagnostic because the fallback itself is the reference path. V1 must still pass all hard export checks and report finite telemetry. Invalid deterministic output returns a structured failure.

## Converter interface

- Keep 80% of the UI quiet and legible. Reserve the 20% pixel treatment for artwork, frames, primary actions, icons and short Latin badges. Parchment #F7F3EA canvas, midnight #1C2447 text, lantern gold #F7BF45 emphasis. Midnight on cream ≈13.62∶1 and on gold ≈8.97∶1. Never use gold text on cream.
- Use 2px solid ink borders, square or stepped corners, `--pixel-shadow: 4px 4px 0 #1C2447` (−4px horizontal in RTL). Use `duration-0` presses or `steps(2, end)` for short state changes. Disable motion on reduced-motion preference. No flicker. Use `h-dvh` with scrollable content and safe-area spacing.
- System sans for all labels, controls and prose. Use a system Urdu-capable fallback with shaping and 1.8–2.1 line height. Test English, Roman Urdu and اردو with `lang`, root `dir=rtl`, logical spacing and mirrored controls. Pixel fonts only for Latin eyebrows/badges. Use `tabular-nums` for dimensions, K and telemetry. Do not bundle uncleared fonts.
- WCAG AA minimum 4.5∶1 for text and 3∶1 for UI boundaries and focus, target AAA 7∶1 for core text. Provide named file input and keyboard equivalent to drop, radio selection with arrow keys, persistent focus rings, text labels for swatches and errors, 44×44 CSS px targets and polite live progress. Test 320 px width, desktop, 200% zoom, RTL and reduced motion.
- Keep primary controls above preview on small screens. Provide original/result comparison, integer zoom, swatches, allowed preset controls, 1×/N× PNG, .hex and JSON downloads. Disable invalid combinations. On error preserve settings, announce cause, offer retry. Explicit **Mock / Live** switch with visible mock badge. Mock mode never posts a photo. Live failure must stay visible with optional explicit switch to mock. Test each mode independently.
