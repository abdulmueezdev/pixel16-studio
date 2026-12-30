from pathlib import Path

print("[stage] started reassembly", flush=True)
parts = sorted(Path("/content").glob("m6-part-*"))
if not parts:
    raise SystemExit("no m6-part-* chunks found")
out = Path("/content/m6-inputs.tar")
with out.open("wb") as dst:
    for part in parts:
        dst.write(part.read_bytes())
        part.unlink()
print(
    f"reassembled {len(parts)} parts -> {out} ({out.stat().st_size} bytes)", flush=True
)
