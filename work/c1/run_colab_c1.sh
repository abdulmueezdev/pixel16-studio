#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/../.."
MODE="${1:---dry-run}"
if [[ $# -gt 1 || ( "$MODE" != --dry-run && "$MODE" != --execute ) ]]; then
  echo "Usage: $0 [--dry-run|--execute]" >&2
  exit 2
fi
PYTHON="$PWD/.venv/bin/python"
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
git ls-files -z -- ml engine assets/palettes | tar -cf "$STAGE/pixel16-source.tar" --null -T -
tar -rf "$STAGE/pixel16-source.tar" work/c1/{c1_config.json,run_c1_remote.py}
"$PYTHON" -c 'import json; from ml.c1_scope import scope; print(json.dumps(scope()))' >"$STAGE/scope.json"
tar -rf "$STAGE/pixel16-source.tar" -C "$STAGE" scope.json
INPUT=work/prod/sources.tar
if [[ "$MODE" == --dry-run ]]; then
  export CUDA_VISIBLE_DEVICES="" C1_INPUT_ROOT="$STAGE/m6" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  "$PYTHON" - "$STAGE" "$INPUT" <<'PY'
import sys
from pathlib import Path
from ml.stage_colab import extract_data
stage = Path(sys.argv[1])
extract_data(stage / "pixel16-source.tar", stage / "project")
extract_data(sys.argv[2], stage / "m6")
if not (stage / "m6/config.json").is_file():
    raise SystemExit("missing staged config.json")
PY
  mkdir "$STAGE/project/tests"
  cp tests/{test_c1,test_ml_pipeline,test_theme_forge}.py "$STAGE/project/tests/"
  cd "$STAGE/project"
  "$PYTHON" - "$STAGE/m6" <<'PY'
import sys
from pathlib import Path
from work.c1.run_c1_remote import worker
worker(Path.cwd(), Path(sys.argv[1]), "T4", execute=False)
PY
  unset C1_RAW_PER_THEME C1_PAIRS_PER_THEME C1_LORA_STEPS
  "$PYTHON" -m pytest -W error -q tests -k 'c1 or hero or batch or hardware or lora'
  echo "[c1] CPU rehearsal passed with synthetic model outputs"
  exit 0
fi
split -b 25m -d -a 3 "$INPUT" "$STAGE/m6-part-"
SESSION="pixel16-c1-$(date -u +%Y%m%d-%H%M%S)"
CREATED=0
START_TS=$(date +%s)
WATCHDOG_PID=""
JOB_PID=""
BASELINE_CU="${C1_BASELINE_CU:?Set the original C1 balance for cumulative budget control}"
DRIVE_MOUNT_TIMEOUT="${DRIVE_MOUNT_TIMEOUT:-120}"
DRIVE_AUTH_WAIT="${DRIVE_AUTH_WAIT:-90}"

parse_balance() {
  awk '/Current balance:/ {print $3; exit}'
}

parse_rate() {
  awk '/Usage rate:/ {sub(/\/hr/, "", $3); print $3; exit}'
}

USAGE_BEFORE=$(colab usage)
START_CU=$(parse_balance <<<"$USAGE_BEFORE")
echo "[c1] session=$SESSION"
echo "[c1] pre-run usage:"
echo "$USAGE_BEFORE"

if [[ -z "$START_CU" ]]; then
  echo "[c1] ERROR: could not parse starting CU balance" >&2
  exit 1
fi

"$PYTHON" -c 'import sys; sys.exit("CU budget exhausted" if float(sys.argv[1]) - float(sys.argv[2]) >= 12.8 else 0)' "$BASELINE_CU" "$START_CU"

stop_watchdog() {
  if [[ -n "$WATCHDOG_PID" ]]; then
    kill "$WATCHDOG_PID" 2>/dev/null || true
    wait "$WATCHDOG_PID" 2>/dev/null || true
    WATCHDOG_PID=""
  fi
}

cleanup() {
  local result=$?
  trap - EXIT
  rm -rf "$STAGE"
  stop_watchdog
  if [[ -n "$JOB_PID" ]]; then
    kill "$JOB_PID" 2>/dev/null || true
  fi
  if [[ "$CREATED" -eq 1 ]]; then
    echo "[cleanup] stopping $SESSION"
    colab stop -s "$SESSION" || result=1
  fi
  echo "[cleanup] checking colab sessions"
  if ! sessions=$(colab sessions 2>&1); then
    echo "[cleanup] ERROR: colab sessions failed: $sessions" >&2
    result=1
  else
    echo "$sessions"
    if grep -Fq "$SESSION" <<<"$sessions"; then
      echo "[cleanup] ERROR: session $SESSION still active after stop" >&2
      result=1
    elif ! grep -Fq "No active sessions found on server." <<<"$sessions"; then
      echo "[cleanup] WARN: unexpected sessions output" >&2
    fi
  fi
  local end_ts elapsed
  end_ts=$(date +%s)
  elapsed=$((end_ts - START_TS))
  echo "[cleanup] wall_clock_seconds=$elapsed"
  echo "[cleanup] post-run usage:"
  colab usage || true
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

CREATED=1
GPU_USED=$(.venv/bin/python -m ml.forge --allocate-session "$SESSION" --hardware L4)
echo "[c1] allocated GPU=$GPU_USED session=$SESSION"

USAGE_ALLOC=$(colab usage)
echo "[c1] post-alloc usage:"
echo "$USAGE_ALLOC"
RATE=$(parse_rate <<<"$USAGE_ALLOC")
JOB_TIMEOUT=$(.venv/bin/python - "$GPU_USED" "$RATE" "$BASELINE_CU" "$START_CU" <<'PY'
import sys
gpu = sys.argv[1].strip()
raw_rate = sys.argv[2].strip()
baseline_cu = float(sys.argv[3])
start_cu = float(sys.argv[4])
try:
    rate = float(raw_rate)
except ValueError:
    rate = 0.0
base_timeout = 13200 if gpu == "L4" else 28800
remaining_cu = min(12.8, 12.8 - (baseline_cu - start_cu))
if rate <= 0:
    sys.exit("missing usage rate")
print(min(base_timeout, int((remaining_cu / rate) * 3600)))
PY
)
echo "[c1] gpu=$GPU_USED baseline_cu=$BASELINE_CU start_cu=$START_CU rate=${RATE:-unknown}/hr JOB_TIMEOUT=${JOB_TIMEOUT}s"

echo "[c1] uploading source archive..."
colab upload -s "$SESSION" "$STAGE/pixel16-source.tar" /content/pixel16-source.tar

echo "[c1] uploading chunked input archive (25 MB parts)..."
for part in "$STAGE"/m6-part-*; do
  name=$(basename "$part")
  echo "[c1] uploading $name ($(stat -c%s "$part") B)..."
  ok=0
  for attempt in 1 2 3; do
    if colab upload -s "$SESSION" "$part" "/content/$name"; then
      ok=1
      break
    fi
    echo "[c1] retry $attempt failed for $name"
    sleep 2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "[c1] ERROR: failed to upload $name" >&2
    exit 1
  fi
done

echo "[c1] reassembling & staging archives on /content SSD..."
colab exec -s "$SESSION" --timeout 180 -f work/c1/reassemble.py
colab exec -s "$SESSION" --timeout 180 -f ml/stage_colab.py

echo "[c1] installing pinned Colab packages..."
colab install -s "$SESSION" -r ml/requirements-colab.txt

echo "[c1] checking GPU, disk, and libcairo2..."
colab exec -s "$SESSION" --timeout 300 -f work/c1/check_env.py

if [[ "${C1_MOUNT_DRIVE:-0}" == 1 ]]; then
  (sleep "$DRIVE_AUTH_WAIT"; printf '\n') | timeout -k 5 "$DRIVE_MOUNT_TIMEOUT" setsid --wait colab drivemount -s "$SESSION" || echo "[c1] Drive unavailable"
  colab exec -s "$SESSION" --timeout 15 -f work/c1/ping_kernel.py
fi

download_safe() {
  local remote="$1"
  local local_path="$2"
  mkdir -p "$(dirname "$local_path")"
  if colab download -s "$SESSION" "$remote" "$local_path"; then
    echo "[c1-dl] downloaded $remote -> $local_path ($(stat -c%s "$local_path") B)"
    return 0
  fi
  echo "[c1-dl] direct download failed for $remote; trying 50 MB chunked download..."
  local tmp_py
  tmp_py=$(mktemp)
  cat >"$tmp_py" <<PY
import glob, os, shutil, subprocess
remote = ${remote@Q}
if not os.path.isfile(remote):
    print("MISSING")
    raise SystemExit(0)
chunk_dir = "/content/c1_dl_chunks"
shutil.rmtree(chunk_dir, ignore_errors=True)
os.makedirs(chunk_dir, exist_ok=True)
subprocess.run(["split", "-b", "50m", "-d", "-a", "3", remote, f"{chunk_dir}/part-"], check=True)
parts = sorted(glob.glob(f"{chunk_dir}/part-*"))
print("PARTS:" + ",".join(parts))
PY
  local out
  out=$(colab exec -s "$SESSION" --timeout 300 -f "$tmp_py" 2>&1 || true)
  rm -f "$tmp_py"
  if grep -Fq "MISSING" <<<"$out"; then
    echo "[c1-dl] remote file absent: $remote"
    return 1
  fi
  local parts_line
  parts_line=$(awk -F'PARTS:' '/PARTS:/ {print $2; exit}' <<<"$out" | tr -d '\r')
  if [[ -z "$parts_line" ]]; then
    echo "[c1-dl] failed to chunk $remote: $out"
    return 1
  fi
  local stage_dir
  stage_dir=$(mktemp -d)
  IFS=',' read -ra parts <<<"$parts_line"
  local ok=1
  for rp in "${parts[@]}"; do
    local bn
    bn=$(basename "$rp")
    local part_ok=0
    for attempt in 1 2 3; do
      if colab download -s "$SESSION" "$rp" "$stage_dir/$bn"; then
        part_ok=1
        break
      fi
      sleep 2
    done
    if [[ "$part_ok" -ne 1 ]]; then
      echo "[c1-dl] chunk failed: $rp"
      ok=0
      break
    fi
  done
  if [[ "$ok" -eq 1 ]]; then
    cat "$stage_dir"/part-* >"$local_path"
    echo "[c1-dl] reassembled $remote -> $local_path ($(stat -c%s "$local_path") B)"
  fi
  rm -rf "$stage_dir"
  local clean_py
  clean_py=$(mktemp)
  echo 'import shutil; shutil.rmtree("/content/c1_dl_chunks", ignore_errors=True)' >"$clean_py"
  colab exec -s "$SESSION" --timeout 60 -f "$clean_py" >/dev/null 2>&1 || true
  rm -f "$clean_py"
  [[ "$ok" -eq 1 ]]
}

JOB_TIMEOUT=$((JOB_TIMEOUT - $(date +%s) + START_TS))
if (( JOB_TIMEOUT <= 0 )); then
  echo "[c1] budget exhausted during staging" >&2
  exit 1
fi
JOB_RC=0
echo "[c1] running work/c1/run_c1_remote.py (timeout=${JOB_TIMEOUT}s, exec idle timeout=0)..."
timeout "$JOB_TIMEOUT" colab exec -s "$SESSION" --timeout 0 --env "C1_HARDWARE=$GPU_USED" -f work/c1/run_c1_remote.py &
JOB_PID=$!

(
  while kill -0 "$JOB_PID" 2>/dev/null; do
    sleep 300
    kill -0 "$JOB_PID" 2>/dev/null || break
    cur_out=$(colab usage 2>/dev/null || true)
    cur_cu=$(parse_balance <<<"$cur_out" || true)
    if [[ -n "$cur_cu" ]]; then
      hit=$(.venv/bin/python - "$BASELINE_CU" "$START_CU" "$cur_cu" <<'PY'
import sys
baseline, start, cur = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
cum_spent = baseline - cur
run_spent = start - cur
print(f"RUN_SPENT={run_spent:.2f} CUM_SPENT={cum_spent:.2f} CUR={cur:.2f} STOP={1 if cum_spent >= 12.8 else 0}")
PY
)
      echo "[c1-watchdog] $hit"
      if grep -q "STOP=1" <<<"$hit"; then
        echo "[c1-watchdog] CU cap reached (>=12.80); terminating remote exec for download & cleanup"
        kill "$JOB_PID" 2>/dev/null || true
        break
      fi
    fi
  done
) &
WATCHDOG_PID=$!

wait "$JOB_PID" || JOB_RC=$?
JOB_PID=""
stop_watchdog
echo "[c1] remote job exited with code=$JOB_RC"

echo "[c1] downloading artifacts before cleanup..."
download_safe /content/m6/c1/report.json work/c1/report.json || JOB_RC=1
SEED=$("$PYTHON" -c 'import json; print(json.load(open("work/c1/c1_config.json"))["seed"])')
STEPS=$("$PYTHON" -c 'from ml.c1_scope import checkpoints; print(*checkpoints())')
for theme in medieval darkfantasy; do
  for file in rejects.json raw/"$SEED".png raw/"$((SEED+1))".png raw/"$((SEED+2))".png; do
    download_safe "/content/m6/c1/$theme/$file" "work/c1/artifacts/$SESSION/$theme/$file" || JOB_RC=1
  done
done
download_safe /content/m6/c1/medieval/exemplar_contact_medieval.png work/c1/exemplar_contact_medieval.png || JOB_RC=1
download_safe /content/m6/c1/darkfantasy/exemplar_contact_darkfantasy.png work/c1/exemplar_contact_darkfantasy.png || JOB_RC=1
download_safe /content/m6/c1/medieval/training.json work/c1/medieval_training.json || JOB_RC=1
download_safe /content/m6/c1/darkfantasy/training.json work/c1/darkfantasy_training.json || JOB_RC=1
for theme in medieval darkfantasy; do
  download_safe "/content/m6/c1/${theme}/lora/${theme}.safetensors" "work/c1/loras/${theme}.safetensors" || JOB_RC=1
  download_safe "/content/m6/c1/${theme}/lora/${theme}.safetensors.license.json" "work/c1/loras/${theme}.safetensors.license.json" || JOB_RC=1
  for step in $STEPS; do
    download_safe "/content/m6/c1/${theme}/lora/${theme}-${step}.safetensors" "work/c1/loras/${theme}-${step}.safetensors" || JOB_RC=1
    download_safe "/content/m6/c1/${theme}/lora/${theme}-${step}.safetensors.license.json" "work/c1/loras/${theme}-${step}.safetensors.license.json" || JOB_RC=1
  done
done
download_safe /content/m6/c1/medieval.tar work/c1/medieval.tar || JOB_RC=1
download_safe /content/m6/c1/darkfantasy.tar work/c1/darkfantasy.tar || JOB_RC=1

echo "[c1] GPU_USED=$GPU_USED JOB_RC=$JOB_RC"
exit "$JOB_RC"
