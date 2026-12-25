# Pixel16 Studio product requirements

## Outcome

Pixel16 Studio is the standalone 16-bit Pixel Art Converter and Avatar Registration subpart for DuoKhata. It is not the ledger app.

A DuoKhata registrant can choose a recognizable 16-bit portrait without sharing a photo, or convert one locally and inspect the result before confirming. Designers reuse the same studio for transparent ledger icons and opaque banner scenes. Ship v1 independently of training. Use v2 only if it measurably improves held-out portraits and survives deterministic gates.

## App map and flows

Entry → Registration (custom or gallery) → Confirm selection → DuoKhata handoff. Studio shares the editor and export surface. Return to selection preserves settings, replacing a source invalidates stale output. The app owns neither identity nor ledger data.

### FLOW-1 · Convert a photo

1. A registrant chooses custom, opens the labeled picker or drops one PNG/JPEG and reviews avatar defaults. A bad file receives a field-linked message and retry.
2. Choose crop, cutout or badge presentation and submit. Announce loading, avoid double submit, show an integer-scaled square plus circular preview. If cutout fails offer a transparent source, retry without cutout or gallery.
3. Show used swatches and outcome. Confirm only a verified native PNG and badge choice. On live failure preserve source and controls, suppress stale downloads and never quietly substitute mock success.

### FLOW-2 · Choose predefined

1. A registrant opens the gallery without selecting a file. List named local cards by stable ID from the frozen metadata.
2. Arrow keys move choice, visible selection and preview agree. Confirm returns the ID with no convert request. Back returns to custom. Empty catalog, broken asset or network error offers retry and a custom path.

### FLOW-3 · Produce design assets

1. A designer opens Studio, selects icon or scene and supplies artwork. Apply legal options from [SYSTEM_SPEC](../../docs/SYSTEM_SPEC.md). Switching presets resets conflicting parameters.
2. Compare original and verified output at integer zoom. Inspect K, SSIM, engine mode and latency. A failed export cannot be downloaded.
3. Download native and scaled PNGs, .hex and manifest. Confirm transparent icon margins or opaque banner bounds, swatch parity and exact replication. Reject invalid combinations with field feedback.

## Interface and quality

The [OpenAPI contract](../../contracts/api_contract.json) and [mock fixtures](../../contracts/mock_responses.json) freeze four operations, errors and field types. M4 uses `formFields` plus a user file for multipart in live mode. Mock mode uses `convert`, `convertIcon` and `convertScene` at the supplied settings and `galleryMockPng[id]` for test thumbnails. Clearly label fixed sample geometry and disable or explain unsupported previews. Test empty and error fixtures. No mock asset goes into the production catalog.

Follow [architecture](../../docs/ARCHITECTURE.md) for preprocessing, license checks, on-device student and fallback. All presets must pass every hard gate. Respect [prerequisites](PREREQUISITES.md). No persistence or production upload service. No user photos in logs, commits, training or screenshots. Use synthetic fixtures for proofs. Verify keyboard, RTL, live announcements, contrast and reduced motion before sign-off.

## Milestones and exits

| ID | Task | Demonstrable exit |
| --- | --- | --- |
| M0 | TASK-00 | Reproducible baseline and readiness report |
| M1 | TASK-01 | Core fixture converts and passes pytest including corruption controls |
| M2 | TASK-02 | All preset routes honor crop, masks and missing-weight behavior |
| M3 | TASK-03 | Four live API operations conform, errors tested and p95 recorded |
| M4 | TASK-04 | Both registration paths and Studio usable in a tested mock build |
| M5 | TASK-05 | Mock-free assembly and live end-to-end proof for all three flows |
| M6 | TASK-06 | Cleared, evaluated student artifact and zero leftover job sessions |
| M7 | TASK-07 | Student acceptance and forced recovery proven in pytest and live walkthrough |

## Backlog / deferred

Account storage, sharing, hosted inference, freeform generation, extra presets and packaged desktop/browser delivery are outside this build. M7 checks runtime parity without requiring a new distribution channel.
