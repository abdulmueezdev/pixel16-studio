# Conversion inputs

`POST /api/v1/convert` accepts multipart form data. The limits below apply to an otherwise valid request. The file limit excludes multipart headers. The entire body has an additional 65,536 bytes of headroom.

| Input | Expected result |
| --- | --- |
| Still PNG or JPEG with matching media type | Decode to 8-bit sRGB RGBA |
| Grayscale, indexed, 16-bit or interlaced PNG, CMYK or progressive JPEG | Accept |
| EXIF 1–8 | Orient before framing and face detection |
| File up to 10,485,760 bytes and image up to 16,777,216 pixels | Accept both limits inclusively |
| Either limit exceeded, even by one | 413 |
| GIF, WebP, framed APNG or MIME/signature mismatch | 415 |
| Truncated still image, spoofed signature with invalid body or orphan PNG animation control | 400 |
| No alpha value reaches 128, or every RGBA pixel is identical in a multi-pixel image | 422 |
| Icon with background removal off | Require both alpha below 128 and alpha at least 128, otherwise 422 |
| Duplicate or unknown form field | 422 |
| Decimal grid W×H written with lowercase `x` | Each axis 8 through 512 inclusive, area at most 262,144. Accept 512x512. Reject 7, 513 and 519 on either axis with 422 |

## Framing

All aspect ratios are eligible. Scene framing defaults to `contain`. It preserves the whole source and centers it on parchment. Only explicit `cover` center-crops a scene. The edge-marker tests compare the entire retained region at 1:8, 1:4, 1:1, 4:1 and 8:1.

Avatar conversion uses a square portrait crop and optionally locates the face in the oriented image. Icons keep transparent margins. A visible 1×1 pixel is a valid sample. When both source axes are smaller than the grid, deterministic conversion enlarges the framed pixels and any coverage mask by nearest neighbor.

Run `python -m pytest -W error -q tests/test_edge_cases.py` with the release decoder installed.
