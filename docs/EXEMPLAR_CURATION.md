# Theme exemplar curation

Review each sprite and record the result in its provenance manifest before adding it to a bank.

- Confirm the base sprite is CC0-1.0 and record its source URL, license URL, attribution, and digest.
- Confirm the SDXL-Lightning revision and CreativeML Open RAIL++-M restrictions are recorded with the sprite.
- Confirm the subject is original and does not reproduce a game character or game asset.
- Reject Eastward, Blasphemous, screenshots, and any source with unknown provenance.
- Review silhouette, anatomy, pixel clusters, palette size, alpha, and the selected theme.
- Mark each required review field `true` only after a human completes that check.

Run `python -m ml.forge --theme medieval` or use `darkfantasy` to rasterize the bundled template and compute its Canny control on CPU. For local generation add `--teacher teacher.json --lora style.safetensors --write work/candidate`. The verified LoRA sidecar needs a matching theme_id and a theme_exemplar_manifest path relative to the weights. Generation requires the optional Diffusers stack and local verified weights.

For initial banks, use the licensed four-step teacher on CC0 bases before LoRA training. Supply reviewed JSONL rows to `ml.themes.bank.build_exemplar_bank(source_manifest, output_dir)`. Each row records id, file, sha256, theme_id, source_id, source_url, attribution, license, license_url, model, model_source_url, model_revision (40 lowercase hex digits), model_license, use_restrictions_included and curation. Use the keys in CURATION_CHECKS. The digest binds the reviewed PNG. Record base evidence separately from model terms. Set theme_exemplar_manifest to the resulting bank.json in the job config.

Use `python -m ml.forge --theme medieval --candidate sprite.png --provenance scout.json --write work/forge/scout` with a reviewed sidecar and matching sprite. Review the exported native PNG before gallery import. Themed ONNX export adds a theme_id input. Use the default two-input export for the current runtime until Phase C integrates and verifies a promoted model.
