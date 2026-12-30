#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/../.."
PYTHON="$PWD/.venv/bin/python"
STAGE=$(mktemp -d)
SESSION="pixel16-c1-p3a-$(date -u +%Y%m%d-%H%M%S)"
CREATED=0
START_TS=$(date +%s)
GPU_START_TS=""
WATCHDOG_PID=""
JOB_PID=""

SKIP_L4="${SKIP_L4:-1}"
RUN_CU_CAP="${PHASE3A_CU_CAP:-2.4}"
A19_C1_CAP=22.0
BASELINE_CU="${C1_BASELINE_CU:-187.08}"
EXPECTED_CU=174.58
RESERVE_S=180
C1_RAW_MEDIEVAL="${C1_RAW_MEDIEVAL:-160}"
C1_RAW_DARKFANTASY="${C1_RAW_DARKFANTASY:-130}"
ARTIFACTS="work/c1/artifacts/$SESSION"

parse_balance() {
  awk '/Current balance:/ {print $3; exit}'
}

parse_rate() {
  awk '/Usage rate:/ {sub(/\/hr/, "", $3); print $3; exit}'
}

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
  rm -rf "$STAGE"
  local end_ts elapsed gpu_elapsed
  end_ts=$(date +%s)
  elapsed=$((end_ts - START_TS))
  gpu_elapsed=0
  if [[ -n "$GPU_START_TS" ]]; then
    gpu_elapsed=$((end_ts - GPU_START_TS))
  fi
  echo "[cleanup] wall_clock_seconds=$elapsed gpu_wall_clock_seconds=$gpu_elapsed"
  echo "[cleanup] post-run usage:"
  colab usage || true
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# --- Zero-CU pre-allocation checks ---
SESSIONS_BEFORE=$(colab sessions 2>&1)
echo "[phase3a] pre-run sessions:"
echo "$SESSIONS_BEFORE"
if ! grep -Fq "No active sessions found on server." <<<"$SESSIONS_BEFORE"; then
  echo "[phase3a] ERROR: active Colab session detected before start; aborting" >&2
  exit 1
fi

USAGE_BEFORE=$(colab usage)
START_CU=$(parse_balance <<<"$USAGE_BEFORE")
echo "[phase3a] session=$SESSION"
echo "[phase3a] pre-run usage:"
echo "$USAGE_BEFORE"
if [[ -z "$START_CU" ]]; then
  echo "[phase3a] ERROR: could not parse starting CU balance" >&2
  exit 1
fi

"$PYTHON" - "$START_CU" "$EXPECTED_CU" "$BASELINE_CU" "$A19_C1_CAP" "$RUN_CU_CAP" <<'PY'
import sys
start, expected, baseline, a19_cap, run_cap = map(float, sys.argv[1:6])
drift = start - expected
cum_spent = baseline - start
headroom = a19_cap - cum_spent
print(
    f"[phase3a] start_cu={start:.2f} drift={drift:+.2f} "
    f"cum_c1_spent={cum_spent:.2f}/{a19_cap:.2f} a19_headroom={headroom:.2f} run_cap={run_cap:.2f}"
)
if headroom < run_cap:
    raise SystemExit(f"A19 headroom {headroom:.2f} < run cap {run_cap:.2f}")
PY

echo "[phase3a] running CPU-only C1 preflight..."
"$PYTHON" -m ml.preflight --config work/c1/c1_config.json >/dev/null
echo "[phase3a] CPU preflight PASS"

# Pack source & inputs before allocating GPU so staging failures cost 0 CU
git ls-files -z -- ml engine assets/palettes | tar -cf "$STAGE/pixel16-source.tar" --null -T -
tar -rf "$STAGE/pixel16-source.tar" work/c1/{c1_config.json,phase3a_banks_remote.py}
split -b 25m -d -a 3 work/prod/sources.tar "$STAGE/m6-part-"
echo "[phase3a] packed source & input chunks (medieval_raw=$C1_RAW_MEDIEVAL darkfantasy_raw=$C1_RAW_DARKFANTASY)"

# --- Allocate GPU (SKIP_L4=1 by default -> T4 --high-mem) ---
CREATED=1
GPU_USED=""
if [[ "$SKIP_L4" != "1" ]]; then
  for attempt in 1 2; do
    echo "[phase3a] $(date -u +%Y-%m-%dT%H:%M:%SZ) attempting L4 allocation ($attempt/2)..."
    if out=$(colab new --gpu L4 -s "$SESSION" 2>&1); then
      echo "$out"
      GPU_USED="L4"
      GPU_START_TS=$(date +%s)
      break
    fi
    echo "$out"
    if grep -Eq '\b503\b' <<<"$out"; then
      [[ "$attempt" -eq 1 ]] && sleep 60
    else
      echo "[phase3a] ERROR: L4 allocation failed with non-503 error" >&2
      exit 1
    fi
  done
fi

if [[ -z "$GPU_USED" ]]; then
  echo "[phase3a] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocating T4 --high-mem as $SESSION..."
  colab new --gpu T4 --high-mem -s "$SESSION"
  GPU_USED="T4"
  GPU_START_TS=$(date +%s)
fi
echo "$SESSION" > work/c1/latest_phase3a_session.txt
echo "[phase3a] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocated GPU=$GPU_USED session=$SESSION"

USAGE_ALLOC=$(colab usage)
echo "[phase3a] post-alloc usage:"
echo "$USAGE_ALLOC"
RATE=$(parse_rate <<<"$USAGE_ALLOC")

# Post-alloc spend projection gate BEFORE uploading
"$PYTHON" - "$RATE" "$RUN_CU_CAP" "$C1_RAW_MEDIEVAL" "$C1_RAW_DARKFANTASY" <<'PY'
import sys
rate = float(sys.argv[1]) if sys.argv[1] else 0.0
run_cap = float(sys.argv[2])
raw_m, raw_d = int(sys.argv[3]), int(sys.argv[4])
if rate <= 0:
    raise SystemExit("missing or non-positive usage rate")
projected_s = 160 + 230 + (raw_m + raw_d) * 10.65 + 90
projected_cu = (projected_s / 3600.0) * rate
print(
    f"[phase3a] post-alloc projection: rate={rate:.2f}/hr total_raw={raw_m + raw_d} "
    f"proj_s={projected_s:.0f}s proj_cu={projected_cu:.2f}/{run_cap:.2f}"
)
if projected_cu > run_cap:
    raise SystemExit(
        f"ABORT: projected spend {projected_cu:.2f} CU exceeds hard cap {run_cap:.2f} CU"
    )
PY

echo "[phase3a] uploading source archive..."
colab upload -s "$SESSION" "$STAGE/pixel16-source.tar" /content/pixel16-source.tar

echo "[phase3a] uploading chunked input archive (25 MB parts)..."
for part in "$STAGE"/m6-part-*; do
  name=$(basename "$part")
  echo "[phase3a] uploading $name ($(stat -c%s "$part") B)..."
  ok=0
  for attempt in 1 2 3; do
    if colab upload -s "$SESSION" "$part" "/content/$name"; then
      ok=1
      break
    fi
    echo "[phase3a] retry $attempt failed for $name"
    sleep 2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "[phase3a] ERROR: failed to upload $name" >&2
    exit 1
  fi
done

echo "[phase3a] reassembling & staging archives on /content SSD..."
colab exec -s "$SESSION" --timeout 180 -f work/c1/reassemble.py
colab exec -s "$SESSION" --timeout 180 -f ml/stage_colab.py

echo "[phase3a] installing pinned Colab packages..."
install_ok=0
for attempt in 1 2; do
  if colab install -s "$SESSION" -r ml/requirements-colab.txt; then
    install_ok=1
    break
  fi
  echo "[phase3a] colab install attempt $attempt/2 failed; retrying in 10s..." >&2
  sleep 10
done
if [[ "$install_ok" -ne 1 ]]; then
  echo "[phase3a] ERROR: colab install failed after 2 attempts" >&2
  exit 1
fi

echo "[phase3a] checking GPU, RAM (>=16 GiB), mediapipe, disk, and libcairo2..."
colab exec -s "$SESSION" --timeout 300 -f work/c1/check_env.py

NOW_TS=$(date +%s)
GPU_ELAPSED_S=$((NOW_TS - GPU_START_TS))
BUDGET_S=$("$PYTHON" - "$RATE" "$RUN_CU_CAP" "$RESERVE_S" "$GPU_ELAPSED_S" <<'PY'
import sys
rate, run_cap = float(sys.argv[1]), float(sys.argv[2])
reserve_s, elapsed_s = int(sys.argv[3]), int(sys.argv[4])
cu_sec = int((run_cap / rate) * 3600)
print(cu_sec - elapsed_s - reserve_s)
PY
)
echo "[phase3a] gpu=$GPU_USED rate=${RATE}/hr gpu_elapsed=${GPU_ELAPSED_S}s RUN_CU_CAP=${RUN_CU_CAP} RESERVE_S=${RESERVE_S} BUDGET_S=${BUDGET_S}s"
if (( BUDGET_S < 3200 )); then
  echo "[phase3a] ABORT: remaining budget (${BUDGET_S}s) below 3200s minimum for full banks" >&2
  exit 1
fi

download_safe() {
  local remote="$1"
  local local_path="$2"
  mkdir -p "$(dirname "$local_path")"
  if timeout -k 5 180 colab download -s "$SESSION" "$remote" "$local_path"; then
    echo "[phase3a-dl] downloaded $remote -> $local_path ($(stat -c%s "$local_path") B)"
    return 0
  fi
  echo "[phase3a-dl] direct download failed for $remote; trying 50 MB chunked download..."
  local tmp_py
  tmp_py=$(mktemp)
  cat >"$tmp_py" <<PY
import glob, os, shutil, subprocess
remote = ${remote@Q}
if not os.path.isfile(remote):
    print("MISSING")
    raise SystemExit(0)
chunk_dir = "/content/phase3a_dl_chunks"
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
    echo "[phase3a-dl] remote file absent: $remote"
    return 1
  fi
  local parts_line
  parts_line=$(awk -F'PARTS:' '/PARTS:/ {print $2; exit}' <<<"$out" | tr -d '\r')
  if [[ -z "$parts_line" ]]; then
    echo "[phase3a-dl] failed to chunk $remote: $out"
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
      if timeout -k 5 180 colab download -s "$SESSION" "$rp" "$stage_dir/$bn"; then
        part_ok=1
        break
      fi
      sleep 2
    done
    if [[ "$part_ok" -ne 1 ]]; then
      echo "[phase3a-dl] chunk failed: $rp"
      ok=0
      break
    fi
  done
  if [[ "$ok" -eq 1 ]]; then
    cat "$stage_dir"/part-* >"$local_path"
    echo "[phase3a-dl] reassembled $remote -> $local_path ($(stat -c%s "$local_path") B)"
  fi
  rm -rf "$stage_dir"
  local clean_py
  clean_py=$(mktemp)
  echo 'import shutil; shutil.rmtree("/content/phase3a_dl_chunks", ignore_errors=True)' >"$clean_py"
  colab exec -s "$SESSION" --timeout 60 -f "$clean_py" >/dev/null 2>&1 || true
  rm -f "$clean_py"
  [[ "$ok" -eq 1 ]]
}

JOB_RC=0
echo "[phase3a] $(date -u +%Y-%m-%dT%H:%M:%SZ) running work/c1/phase3a_banks_remote.py (budget=${BUDGET_S}s, timeout=$((BUDGET_S + 60))s)..."
timeout $((BUDGET_S + 60)) colab exec -s "$SESSION" --timeout 0 \
  --env "C1_HARDWARE=$GPU_USED" \
  --env "C1_STAGES=exemplars" \
  --env "C1_RAW_MEDIEVAL=$C1_RAW_MEDIEVAL" \
  --env "C1_RAW_DARKFANTASY=$C1_RAW_DARKFANTASY" \
  --env "PHASE3A_BUDGET_S=$BUDGET_S" \
  --env "PHASE3A_RATE=$RATE" \
  --env "PHASE3A_CU_CAP=$RUN_CU_CAP" \
  --env "PHASE3A_GPU_ELAPSED_S=$GPU_ELAPSED_S" \
  --env "PHASE3A_RESERVE_S=$RESERVE_S" \
  -f work/c1/phase3a_banks_remote.py &
JOB_PID=$!

(
  while kill -0 "$JOB_PID" 2>/dev/null; do
    sleep 180
    kill -0 "$JOB_PID" 2>/dev/null || break
    cur_out=$(colab usage 2>/dev/null || true)
    cur_cu=$(parse_balance <<<"$cur_out" || true)
    if [[ -n "$cur_cu" ]]; then
      hit=$("$PYTHON" - "$BASELINE_CU" "$START_CU" "$cur_cu" "$RUN_CU_CAP" "$A19_C1_CAP" <<'PY'
import sys
baseline, start, cur, run_cap, a19_cap = map(float, sys.argv[1:6])
run_s = start - cur
cum_s = baseline - cur
stop = 1 if (run_s >= run_cap - 0.12 or cum_s >= a19_cap - 0.20) else 0
print(f"RUN_SPENT={run_s:.2f}/{run_cap:.2f} CUM_SPENT={cum_s:.2f}/{a19_cap:.2f} CUR={cur:.2f} STOP={stop}")
PY
)
      echo "[phase3a-watchdog] $hit"
      if grep -q "STOP=1" <<<"$hit"; then
        echo "[phase3a-watchdog] CU threshold reached; terminating remote exec for download & cleanup"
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
echo "[phase3a] $(date -u +%Y-%m-%dT%H:%M:%SZ) remote job exited with code=$JOB_RC"

echo "[phase3a] downloading artifacts before cleanup..."
mkdir -p "$ARTIFACTS"
if download_safe /content/m6/c1/report.json "$ARTIFACTS/report.json"; then
  "$PYTHON" -m ml.c1_artifacts "$ARTIFACTS/report.json" > "$STAGE/downloads"
  while IFS= read -r file; do
    if ! download_safe "/content/m6/c1/$file" "$ARTIFACTS/$file"; then
      JOB_RC=1
    fi
  done < "$STAGE/downloads"
else
  JOB_RC=1
fi

echo "[phase3a] GPU_USED=$GPU_USED SESSION=$SESSION ARTIFACTS=$ARTIFACTS JOB_RC=$JOB_RC"
exit "$JOB_RC"
