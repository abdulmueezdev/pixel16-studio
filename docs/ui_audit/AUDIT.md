# Pixel16 Studio — Read-Only UI & Full-Stack Audit

- **Date:** 2026-12-28
- **Branch / HEAD:** `master` @ `3d8d34d4e3037dccfb5d751ab06686e27113dea5` (`git pull --rebase` → `Already up to date.`)
- **Scope:** Read-only audit. Zero edits to source, contracts, docs, tests, or `AI_MEMORY.md`. Zero commits.
- **Health (direct `:8000` & proxied `:5173`):** `{"yunet":true,"cutout":true,"nafnet_student_v2":false}`
- **Skills applied:** `chisle`, `reticle`, `antislop-ui`, `fixing-accessibility`, `antislop-layoutmobile`

---

## Photo attribution

The screenshots and exported previews use these Open Images V7 photographs. The audit shows resized, cropped and palette-reduced versions. The portrait also supplies the square scene example. Manifest paths are relative to the local work directory.

| Audit alias | Photographer | image_id | source_url | license_url | Manifest |
| --- | --- | --- | --- | --- | --- |
| avatar-001 | LabHacker CD | `fe600639ac5f36c1` | [Photo](https://farm2.staticflickr.com/5612/15340259497_dd0f22ebf2_o.jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | `medium/sources.jsonl` |
| scene-11 | Hiroshi Ishii | `f337b78b051260cb` | [Photo](https://c4.staticflickr.com/3/2916/14442079722_f5526550f1_o.jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | `smoke/sources.jsonl` |

## 1. Automated Gate Results

All 9 automated gates **PASS** (exit code `0`):

| Gate | Command | Exit | Result |
| --- | --- | --- | --- |
| Python tests | `.venv/bin/python -m pytest -W error -q` | 0 | `125 passed in 28.48s` (0 warnings) |
| Ruff | `.venv/bin/ruff check api engine ml scripts tests` | 0 | `All checks passed!` |
| Mypy core | `.venv/bin/mypy --check-untyped-defs --ignore-missing-imports api engine scripts tests` | 0 | `Success: no issues found in 18 source files` |
| Mypy ML | `.venv/bin/mypy --check-untyped-defs --ignore-missing-imports -p ml` | 0 | `Success: no issues found in 13 source files` |
| OpenAPI | `.venv/bin/openapi-spec-validator contracts/api_contract.json` | 0 | `contracts/api_contract.json: OK` |
| TypeScript | `cd web && npx tsc --noEmit` | 0 | Clean (0 errors) |
| ESLint | `cd web && npx eslint .` | 0 | Clean (0 errors/warnings) |
| Vite build | `cd web && npm run build` (`tsc -b && vite build`) | 0 | `built in 1.32s` (`dist/assets/index-BQ2ZXVRP.js 379.78 kB`) |
| Vitest | `cd web && npx vitest run` | 0 | `4 passed (4)`, `18 passed (18)`, `2.14s` |
| Playwright | `cd web && npx playwright test` | 0 | `4 passed (4.3s)` |

---

## 2. Reticle Live Audit Results

Connected session: `sd7f10985-83d0-45a8-bdc9-90f9953ebc98` (`http://127.0.0.1:5173/`, unthrottled, `sdkVersion: 4.3.0`).  
Reticle `audit: true` reported `[]` (no automated overlap/truncation/contrast issues); console errors: `0` across every flow.

| Flow | Action | Key Assertions | HTTP / Latency | Verdict |
| --- | --- | --- | --- | --- |
| **(a) Gallery select** | Click `Dhaba Lantern` radio → `Use as Registration Avatar` | `Registration avatar confirmed`, `Avatar ID: lantern`, `POST /api/v1/convert` count `= 0`, console clean | 0 POSTs | `yes` (`net` grade) |
| **(b) Avatar 48×48** | Upload `avatar-001.jpg` (768×768 real portrait) → convert at default `48x48` | `POST /api/v1/convert` 200, `Zero-Mixel PASS`, `Binary Alpha PASS`, `48x48 @ 4x = 192x192px`, console clean | HTTP 200, `1761 ms`, `6684 B` (telemetry `1698.1 ms`, SSIM `0.98`, `14/24` due to carryover bug) | `yes` (`net` grade) |
| **(b) Avatar 64×64** | Select `64×64 (Detailed Portrait)` → convert | `POST /api/v1/convert` 200, `Zero-Mixel PASS`, `Binary Alpha PASS`, `64x64 @ 4x = 256x256px`, console clean | HTTP 200, `1901 ms`, `10972 B` (SSIM `0.98`) | `yes` (`net` grade) |
| **(c) Icon 16×16** | Select `UI Icon` → upload `icon-01-bear.png` (768×768 RGBA) → convert | `POST /api/v1/convert` 200, `Zero-Mixel PASS`, `Binary Alpha PASS`, `16x16 @ 4x = 64x64px`, console clean | HTTP 200, `1958 ms`, `1265 B` | `yes` (`net` grade) |
| **(d) Scene 256×144 (16:9)** | Select `Scene Banner` → upload `scene-11.jpg` (1024×576 real photo) → convert | `POST /api/v1/convert` 200, `Zero-Mixel PASS`, `Binary Alpha PASS`, `256x144 @ 2x = 512x288px`, console clean | HTTP 200, `763 ms`, `229524 B` | `yes` (`net` grade) |
| **(d) Scene 256×144 (1:1)** | Upload `avatar-001.jpg` (768×768 1:1 real photo) → convert | `POST /api/v1/convert` 200, `Zero-Mixel PASS`, `Binary Alpha PASS`, `256x144 @ 2x = 512x288px`, console clean | HTTP 200, `578 ms`, `170923 B` | `yes` (`net` grade) |

**Notes on 2 superseded initial Reticle calls:**
1. Opening the gallery tab asserted exact radio name `"Lantern"`, which returned `verified: "no"` because the radio's computed accessible name duplicates the sprite name (`"Dhaba Lantern Dhaba Lantern 32x32 | DuoKhata-32"`, logged as defect D8b below).
2. Clicking the `Convert a photo` tab asserted `Source image` present, which returned `verified: "unknown"` (`already_true`) because Base UI keeps inactive `tabpanel` DOM mounted with `hidden`.

---

## 3. Step 5 Verification — Scene Default `max_colors` (Spec `32` vs UI `24`)

- **Spec (`docs/SYSTEM_SPEC.md:14`):** `scene` default `K = 32` (`K 24–32 (32), adaptive up to 64`), default palette `DuoKhata-32`.
- **`web/src/lib/presets.ts:98`:** `PRESET_SPECS.scene.defaultMaxColors` IS **`32`** (matches spec!).
- **Actual bug (`web/src/lib/presets.ts:124-155`, called by `web/src/App.tsx:225-229`):**
  - `normalizeParamsForPreset()` **never resets** `max_colors` to `spec.defaultMaxColors`; line `132-133` runs `clamp(prev.max_colors, range.min, range.max)`.
  - App initializes on `avatar` (`max_colors: 16`, `web/src/App.tsx:66`), and `icon` defaults to `12` (`web/src/lib/presets.ts:77`). Switching to `scene` clamps `16` or `12` to `range.min = 24`.
  - **Bidirectional carryover confirmed live & in Playwright:**
    - Fresh `avatar` → `scene`: `palette_id` stays **`Adaptive Oklab K-Means`** (`presets.ts:129-131` preserves it because `scene.palettes` includes it) and `max_colors` displays **`24 (24-64)`**.
    - `icon` → `scene`: `palette_id` becomes `DuoKhata-32` and `max_colors` displays **`24 (24-32)`**.
    - `scene` (`24`, `DuoKhata-32`, `8x`) → `avatar`: `avatar` inherits **`Colors 14/24`** (instead of `16`), **`DuoKhata-32`** (instead of `Adaptive Oklab K-Means`), and **`8x` export scale** (instead of `4x`).

---

## 4. Step 4(d) — Scene 256×144 Real Photo: Crop vs Whole Image Verdict

Two separate behaviors occur on real photos converted with `scene` `256x144`:

1. **Backend (`engine/framing.py:209-211`) — Center-cover 16:9 crop (by spec, silent in UI):**
   - **16:9 input (`scene-11.png` `1024x576`):** Raw API output [`docs/ui_audit/scene-16x9-output-1x.png`](./scene-16x9-output-1x.png) (`256x144`, `22/32` colors, SSIM `0.8717`) preserves the **whole image** (full fish nose-to-tail).
   - **1:1 input (`avatar-001.png` `768x768`):** Raw API output [`docs/ui_audit/scene-1x1-output-1x.png`](./scene-1x1-output-1x.png) (`256x144`, `24/32` colors, SSIM `0.8829`) **center-crops** to `768x432` — **discarding 43.75% of image height** (168 px top + 168 px bottom: slices off top of head/hair and bottom of shirt/mic). The UI displays the full uncropped square under `Original` with **no crop overlay or warning**.
2. **Frontend (`web/src/components/PixelStage.tsx:235, 261`) — BUG: unreachable left-edge horizontal clipping:**
   - The output box uses `flex items-center justify-center overflow-auto` (`PixelStage.tsx:261`) inside a 2-column split (`grid-cols-1 md:grid-cols-2`, `PixelStage.tsx:235`).
   - At `256x144 @ 2x` (`512x288 px` output):
     - **Desktop (1280px):** `boxClientW = 328px`, `boxScrollW = 432px`, `minScrollLeft = 0`, `imgLeftClippedPx = 90`, `imgRightClippedPx = 90`. Visually confirmed in `desktop-scene-16x9.png` (nose & tail cut off) and `desktop-scene-1x1-crop.png` (left hair & right side cut off).
     - **Mobile (320px):** `boxClientW = 248px`, `boxScrollW = 392px`, `minScrollLeft = 0`, `imgLeftClippedPx = 130`, `imgRightClippedPx = 130`. Visually confirmed in `mobile-320-scene.png` (roughly half the fish missing).
   - Because CSS `justify-content: center` on an overflowing flex container pushes overflow left past scroll origin `0`, the left `90px` (desktop) / `130px` (320px) is **permanently unreachable by scrollbar**.

---

## 5. Prioritized Defect List

### High Severity

- **D1 — Preset-switch carryover bug (`max_colors`, `palette_id`, `scale_factor`)**  
  `web/src/lib/presets.ts:124-155` (called by `web/src/App.tsx:225-229`)  
  `normalizeParamsForPreset` clamps `prev.max_colors` instead of resetting to `spec.defaultMaxColors` (`32` on `scene` at line `98`), retains `prev.palette_id` when allowed (`presets.ts:129-131`), and retains `prev.scale_factor` (`presets.ts:153`). Switching `avatar → scene` yields `24 (24-64)` + `Adaptive Oklab K-Means` instead of `32` + `DuoKhata-32`. Switching `icon → scene` yields `24 (24-32)`. Switching `scene → avatar` yields `24` + `DuoKhata-32` + `8x`.

- **D2 — Unreachable left-edge clipping on wide/zoomed outputs + silent scene crop**  
  `web/src/components/PixelStage.tsx:235, 261`, `engine/framing.py:209-211`  
  `flex items-center justify-center overflow-auto` clips `512x288` scene output `90px` left/right at `1280px` (`130px` at `320px`) with `minScrollLeft: 0` (unreachable). Backend `engine/framing.py:209-211` crops 1:1 sources by 43.75% vertically with no UI crop guide or indicator.

- **D3 — `RegistrationReceipt` circle clips converted avatars**  
  `web/src/components/RegistrationReceipt.tsx:35-46`  
  Container is `size-20` (`80×80 px`) with `overflow-hidden`, while inner `<img>` renders at `size.width * 2` (`96×96 px` for `48x48`, `128×128 px` for `64x64`). Verified live in Playwright: `circleW: 80, circleH: 80, imgW: 96, imgH: 96` (visually clipped in `desktop-scene-16x9.png` header receipt).

### Medium Severity

- **D4 — Dead / locked controls rendered per preset** (`antislop-ui` R-26)  
  `web/src/components/ConvertControls.tsx:167-213, 248-280, 282-320`
  - **Avatar:** `Bayer 4x4 dither` slider locked at `0%` (`ConvertControls.tsx:282-320`); 3 disabled `<option>` rows (`Endesga 32`, `DawnBringer 32`, `Sweetie 16`) in `<select>` (`ConvertControls.tsx:167-207`).
  - **UI Icon:** 4 dead controls — single-choice disabled-others `<select>` (`DuoKhata-32` only, 4 disabled options), disabled `Smart face crop` switch (`252-259`), disabled `1px sel-out outline` switch (`268-280`), locked `Bayer 4x4 dither` slider (`282-320`).
  - **Scene Banner:** 3 dead switches (`Smart face crop`, `Background cutout`, `1px sel-out outline` all disabled, `252-280`) + 3 disabled rights-pending palette `<option>` rows (`186-205`).

- **D5 — Duplicate palette control on Avatar** (`antislop-ui` R-20 / C-3)  
  `web/src/components/ConvertControls.tsx:139-166` + `167-207`  
  Renders both a 2-button quick-select (`Adaptive Oklab` / `DuoKhata-32`) AND a full `<select>` dropdown directly beneath it showing the exact same 2 selectable values (plus 3 disabled options). Verified in `desktop-avatar-48.png` and `mobile-320-convert.png`.

- **D6 — Preview layout waste & two-state responsive gap** (`antislop-layoutmobile` R-03, R-35)  
  `web/src/App.tsx:381`, `web/src/components/PixelStage.tsx:235`, `web/src/components/StudioHeader.tsx:36-214`
  - Desktop `1280px` left control rail (`360px`) towers over right preview stage:
    - Avatar empty: `ctrlH 1266px` vs `stageH 374px` (**892 px** vertical void)
    - Avatar 48×48 converted: `ctrlH 1302px` vs `stageH 988px` (**315 px** waste)
    - Icon 16×16 converted: `ctrlH 1147px` vs `stageH 719px` (**428 px** waste)
    - Scene 256×144 converted: `ctrlH 1183px` vs `stageH 848px` (**335 px** waste)
    - Scene empty after fresh Avatar: `ctrlH 1094px` vs `stageH 374px` (**720 px** waste)
  - Tablet `768px` two-state gap (`lg:grid-cols-[360px_minmax(0,1fr)]` jumps straight from 1-col to 2-col at `1024px`): `verticalWastePx: 860px`, full-width `676×44 px` grid buttons.
  - Mobile `320px`: header height `273px` (~34% of `800px` viewport height); `Convert to 16-Bit` button pushed >1200 px below top; `Preset` `"Scene Banner"` wraps onto 2 lines inside `79×44 px`.
  - Minor visual note: `PixelStage.tsx:261` leaves `checker-cream` padding visible around opaque `Scene Banner` outputs (`desktop-scene-16x9.png`, `desktop-scene-1x1-crop.png`).

- **D7 — Grid button size & layout inconsistency**  
  `web/src/components/ConvertControls.tsx:100-130`
  - Avatar: stacked `grid-cols-1` verbose rows — **`316×44 px`** on desktop, **`676×44 px`** on 768px tablet, **`252×44 px`** on 320px mobile (`"32×32 (Mini)"`, `"48×48 (Avatar — Default)"`, `"64×64 (Detailed Portrait)"`).
  - UI Icon: `flex-wrap min-w-20` compact chips — **`80×44 px`**.
  - Scene Banner: `flex-wrap min-w-20` uneven chips — **`80×44 px` / `84×44 px` / `84×44 px`**; at `320px`, `320x180` orphans onto row 2 (`mobile-320-scene.png`).

- **D8 — Accessibility & interaction defects** (`fixing-accessibility`)
  - **D8a — Double Tab stop in `PhotoDropzone`** (`web/src/components/PhotoDropzone.tsx:62-84`): hidden `sr-only` `<input id="photo-upload" type="file">` has `tabIndex: 0` right before `<button>Choose PNG or JPEG</button>` (`tabIndex: 0`), forcing keyboard users to Tab twice for the same action.
  - **D8b — Duplicate accessible name & hidden duplicate radio DOM nodes in `AvatarGallery`** (`web/src/components/AvatarGallery.tsx:111-158`): Base UI `Radio.Root` wraps `<img alt={avatar.name} />` and `<span>{avatar.name}</span>`, producing duplicate radio names (`"Dhaba Lantern Dhaba Lantern 32x32 | DuoKhata-32"`). Also mounts 12 `role="radio"` elements for 6 sprites (6 visible + 6 hidden backing inputs).
  - **D8c — Hover-only swatch tooltips** (`web/src/components/ConvertControls.tsx:215-227`): `<span title={hex} />` has no keyboard/touch equivalent.
  - **D8d — Flush `0px`-gap segmented button groups** (`StudioHeader.tsx:61, 89`, `PixelStage.tsx:128, 154, 326`, `AvatarGallery.tsx:201`): adjacent `44px` buttons touch with 0px gap (`antislop-layoutmobile`).
  - **D8e — Hardcoded English `aria-label`s in Urdu RTL**: `StudioHeader.tsx:60` (`"Language"`), `StudioHeader.tsx:89` (`"API mode"`), `ConvertControls.tsx:142` (`quick select`), `ConvertControls.tsx:217` (`swatches`), `PixelStage.tsx:118` (`"Conversion preview stage"`), `App.tsx:383` (`"Conversion controls"`).
  - **D8f — Heading level skip / missing landmark**: `StudioHeader.tsx:48` uses `h1`, `PixelStage.tsx:237, 263` uses `h2`, `PixelStage.tsx:365, 405, 428` uses `h3`; gallery preview circle `aside` has no accessible label.
  - **Note (PASS):** All measured text contrast pairs pass **WCAG AAA** (≥ `7.37:1`): midnight/cream `13.62:1`, muted/cream `8.34:1`, muted/linen `7.63:1`, midnight/gold `8.97:1`, pass/cream `10.43:1`, pass/linen `9.55:1`, error/linen `7.37:1`, error/cream `8.06:1`, cream/pass `10.43:1`. Zero horizontal page overflow at `1280px`, `768px`, and `320px`. Gallery cards at `320px` fit `96px` sprite inside `106px` frame (`frameScrollW: 106`).

### Low / Copy Severity

- **D9 — Dev-facing / misleading / untranslated copy strings** (complete `file:line` inventory)
  - `web/src/components/StudioHeader.tsx:140` — Hardcoded `"Checking /api/v1/health..."` (never in `i18n.ts`).
  - `web/src/lib/i18n.ts:207, 320, 433` — Exposes raw endpoint `"/api/v1/convert"` in EN / Roman / Urdu user copy.
  - `web/src/components/PixelStage.tsx:194-198` — Exposes raw `"code: ... | field: ... | HTTP ..."` in error panel.
  - `web/src/components/PixelStage.tsx:277` + `web/src/lib/i18n.ts:165, 278, 391` — `stageReadyBody` displays `"Settings changed. Click Convert to 16-Bit to render the updated sprite."` even on **initial photo upload** before any conversion.
  - `web/src/lib/api.ts:116, 219` — Exposes `"Cannot reach Pixel16 API at http://127.0.0.1:8000."` raw loopback URL.
  - `web/src/lib/i18n.ts:124` (`FastAPI is offline`), `141-159` (`Adaptive Oklab K-Means`, `rights pending`, `Max colors (K)`, `1px sel-out outline`, `Bayer 4x4 dither`), `171-172` (`frozen contract fixtures`, `sample manifest`), `179-192` (`Invariant checks`, `Zero-Mixel PASS`, `Binary Alpha PASS`, `v1 deterministic`, `v2 neural`, `v1 fallback`, `SSIM`, `Latency`), `202-206` (`.hex Palette`, `Manifest JSON`).
  - **Untranslated Urdu strings (`web/src/lib/i18n.ts:347-453`):** `MOCK MODE` (`349`), `FastAPI` (`350`), `Mock Mode` (`352`), `Adaptive Oklab K-Means` (`367-368`), `DuoKhata-32` (`370, 374`), `Bayer 4x4` (`384`), `Zero-Mixel PASS` / `Binary Alpha PASS` (`408-409`), `v1 deterministic` / `v2 neural` / `v1 fallback` (`412-414`), `SSIM` (`416`), `1x Native PNG` / `Crisp PNG` / `.hex Palette` / `Manifest JSON` (`420-423`), `/api/v1/convert` (`433`), `YuNet face-crop`, `Cutout`, `NAFNet v2`, `Active`, `Inactive` (`449-453`).
  - `web/src/components/ConvertControls.tsx:62, 66` — Raw model/capability names (`YuNet face-crop: Active`, `Cutout: Active`) shown as user switch hints.
  - `web/src/components/AvatarGallery.tsx:154` — Dangling `|` separator at line wrap on 320px cards (`32x32 |` / `DuoKhata-32`).
  - `web/src/components/RegistrationReceipt.tsx:58` — Raw lowercase `badge` enum (`Badge layer: parchment` instead of localized label).
  - `web/src/lib/i18n.ts:144` — Unused copy key `paletteDisabledScene` (`"Sweetie 16 is disabled for Scene Banner."`) still present in EN/Roman/Urdu (`144, 257, 370`).

---

## 6. Published Artifacts (`docs/ui_audit/`, mirrored locally in gitignored `work/ui_audit/`)

- [`desktop-avatar-empty.png`](./desktop-avatar-empty.png) (1280×900)
- [`desktop-avatar-48.png`](./desktop-avatar-48.png) (1280×900)
- [`desktop-icon-16.png`](./desktop-icon-16.png) (1280×900)
- [`desktop-scene-16x9.png`](./desktop-scene-16x9.png) (1280×900)
- [`desktop-scene-1x1-crop.png`](./desktop-scene-1x1-crop.png) (1280×900)
- [`desktop-gallery.png`](./desktop-gallery.png) (1280×900)
- [`mobile-320-convert.png`](./mobile-320-convert.png) (320×800)
- [`mobile-320-scene.png`](./mobile-320-scene.png) (320×800)
- [`mobile-320-gallery.png`](./mobile-320-gallery.png) (320×800)
- [`scene-16x9-output-1x.png`](./scene-16x9-output-1x.png) (raw API `256x144` from `scene-11.png` `1024x576`)
- [`scene-1x1-output-1x.png`](./scene-1x1-output-1x.png) (raw API `256x144` from `avatar-001.png` `768x768`)
- [`AUDIT.md`](./AUDIT.md) (this report)

### Key Visual Evidence

#### Desktop Avatar 48×48 (duplicate palette control, tight circle preview, vertical waste)
![Desktop Avatar 48x48](./desktop-avatar-48.png)

#### Desktop Scene 16:9 (whole fish in raw API vs clipped in UI preview box + receipt clipping)
![Raw Scene 16:9 1x output](./scene-16x9-output-1x.png)
![Desktop Scene 16:9](./desktop-scene-16x9.png)

#### Desktop Scene 1:1 (silent 43.75% vertical crop + UI left/right clipping)
![Raw Scene 1:1 1x output](./scene-1x1-output-1x.png)
![Desktop Scene 1:1 crop](./desktop-scene-1x1-crop.png)

#### Mobile 320px (header height, wrapped tabs, scene clipping, gallery)
![Mobile 320px Convert](./mobile-320-convert.png)
![Mobile 320px Scene](./mobile-320-scene.png)
![Mobile 320px Gallery](./mobile-320-gallery.png)
