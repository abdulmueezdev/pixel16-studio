#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/../.."
PYTHON="$PWD/.venv/bin/python"
STAGE=$(mktemp -d)
SESSION="pixel16-pilot-$(date -u +%Y%m%d-%H%M%S)"
CREATED=0
START_TS=$(date +%s)
GPU_START_TS=""
WATCHDOG_PID=""
JOB_PID=""
RUN_CU_CAP="${PILOT_CU_CAP:-0.6}"
RESERVE_S=90
OUT_DIR="$PWD/work/c1/${PILOT_OUT:-retrain_pilot_r2}"
BUNDLE_LOCAL="$STAGE/pilot_bundle.tar"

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

USAGE_BEFORE=$(colab usage)
START_CU=$(parse_balance <<<"$USAGE_BEFORE")
echo "[pilot] session=$SESSION"
echo "[pilot] pre-run usage:"
echo "$USAGE_BEFORE"
if [[ -z "$START_CU" ]]; then
  echo "[pilot] ERROR: could not parse starting CU balance" >&2
  exit 1
fi

# Pack source & inputs before allocating GPU so staging failures cost 0 CU
git ls-files -z -- ml engine assets/palettes | tar -cf "$STAGE/pixel16-source.tar" --null -T -
tar -rf "$STAGE/pixel16-source.tar" work/c1/{c1_config.json,retrain_pilot_remote.py}
split -b 25m -d -a 3 work/prod/sources.tar "$STAGE/m6-part-"
echo "[pilot] packed source & input chunks"

CREATED=1
GPU_USED=""
if [[ "${SKIP_L4:-0}" != "1" ]]; then
  for attempt in 1 2; do
    echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) attempting L4 allocation ($attempt/2)..."
    if out=$(colab new --gpu L4 -s "$SESSION" 2>&1); then
      echo "$out"
      GPU_USED="L4"
      GPU_START_TS=$(date +%s)
      echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocated GPU=$GPU_USED session=$SESSION"
      break
    fi
    echo "$out"
    if grep -Eq '\b503\b' <<<"$out"; then
      echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) L4 HTTP 503 on attempt $attempt/2"
      if [[ "$attempt" -eq 1 ]]; then
        sleep 60
      else
        echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) 2x HTTP 503 -> SKIP_L4=1 fallback to T4 --high-mem"
      fi
    else
      echo "[pilot] ERROR: L4 allocation failed with non-503 error" >&2
      exit 1
    fi
  done
fi

if [[ "$GPU_USED" == "L4" ]]; then
  USAGE_ALLOC=$(colab usage)
  echo "[pilot] post-alloc usage (L4):"
  echo "$USAGE_ALLOC"
  RATE=$(parse_rate <<<"$USAGE_ALLOC")
  if ! "$PYTHON" - "$RUN_CU_CAP" "$RATE" <<'PY'
import sys
cap, rate = float(sys.argv[1]), float(sys.argv[2] or 0.0)
sys.exit(1 if rate <= 0 or (cap / rate) * 3600 < 900 else 0)
PY
  then
    echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) L4 rate ${RATE}/hr cannot fit ${RUN_CU_CAP} CU cap (<900s); stopping L4 and falling back to T4 --high-mem"
    colab stop -s "$SESSION" || true
    SESSION="${SESSION}-t4"
    GPU_USED=""
  fi
fi

if [[ -z "$GPU_USED" ]]; then
  echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocating T4 --high-mem as $SESSION..."
  colab new --gpu T4 --high-mem -s "$SESSION"
  GPU_USED="T4"
  if [[ -z "$GPU_START_TS" ]]; then
    GPU_START_TS=$(date +%s)
  fi
  echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocated GPU=$GPU_USED session=$SESSION"
  USAGE_ALLOC=$(colab usage)
  echo "[pilot] post-alloc usage:"
  echo "$USAGE_ALLOC"
  RATE=$(parse_rate <<<"$USAGE_ALLOC")
fi

echo "[pilot] uploading source archive..."
colab upload -s "$SESSION" "$STAGE/pixel16-source.tar" /content/pixel16-source.tar

echo "[pilot] uploading chunked input archive (25 MB parts)..."
for part in "$STAGE"/m6-part-*; do
  name=$(basename "$part")
  echo "[pilot] uploading $name ($(stat -c%s "$part") B)..."
  ok=0
  for attempt in 1 2 3; do
    if colab upload -s "$SESSION" "$part" "/content/$name"; then
      ok=1
      break
    fi
    echo "[pilot] retry $attempt failed for $name"
    sleep 2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "[pilot] ERROR: failed to upload $name" >&2
    exit 1
  fi
done

echo "[pilot] reassembling & staging archives on /content SSD..."
colab exec -s "$SESSION" --timeout 180 -f work/c1/reassemble.py
colab exec -s "$SESSION" --timeout 180 -f ml/stage_colab.py

echo "[pilot] installing pinned Colab packages..."
install_ok=0
for attempt in 1 2; do
  if colab install -s "$SESSION" -r ml/requirements-colab.txt; then
    install_ok=1
    break
  fi
  echo "[pilot] colab install attempt $attempt/2 failed; retrying in 10s..." >&2
  sleep 10
done
if [[ "$install_ok" -ne 1 ]]; then
  echo "[pilot] ERROR: colab install failed after 2 attempts" >&2
  exit 1
fi

echo "[pilot] checking GPU, RAM (>=16 GiB), mediapipe, disk, and libcairo2..."
colab exec -s "$SESSION" --timeout 300 -f work/c1/check_env.py

BUDGET_S=$("$PYTHON" - "$RATE" "$RUN_CU_CAP" "$RESERVE_S" "$GPU_START_TS" <<'PY'
import sys, time
rate = float(sys.argv[1]) if sys.argv[1] else 0.0
run_cap, reserve_s, gpu_start = float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
if rate <= 0:
    sys.exit("missing usage rate")
elapsed = int(time.time()) - gpu_start
cu_sec = int((run_cap / rate) * 3600)
print(cu_sec - elapsed - reserve_s)
PY
)
echo "[pilot] gpu=$GPU_USED rate=${RATE}/hr RUN_CU_CAP=${RUN_CU_CAP} RESERVE_S=${RESERVE_S} BUDGET_S=${BUDGET_S}s"
if (( BUDGET_S < 300 )); then
  echo "[pilot] ERROR: remaining budget (${BUDGET_S}s) below 300s minimum" >&2
  exit 1
fi

download_safe() {
  local remote="$1"
  local local_path="$2"
  mkdir -p "$(dirname "$local_path")"
  if timeout -k 5 180 colab download -s "$SESSION" "$remote" "$local_path"; then
    echo "[pilot-dl] downloaded $remote -> $local_path ($(stat -c%s "$local_path") B)"
    return 0
  fi
  echo "[pilot-dl] direct download failed for $remote; trying 50 MB chunked download..."
  local tmp_py
  tmp_py=$(mktemp)
  cat >"$tmp_py" <<PY
import glob, os, shutil, subprocess
remote = ${remote@Q}
if not os.path.isfile(remote):
    print("MISSING")
    raise SystemExit(0)
chunk_dir = "/content/pilot_dl_chunks"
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
    echo "[pilot-dl] remote file absent: $remote"
    return 1
  fi
  local parts_line
  parts_line=$(awk -F'PARTS:' '/PARTS:/ {print $2; exit}' <<<"$out" | tr -d '\r')
  if [[ -z "$parts_line" ]]; then
    echo "[pilot-dl] failed to chunk $remote: $out"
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
      echo "[pilot-dl] chunk failed: $rp"
      ok=0
      break
    fi
  done
  if [[ "$ok" -eq 1 ]]; then
    cat "$stage_dir"/part-* >"$local_path"
    echo "[pilot-dl] reassembled $remote -> $local_path ($(stat -c%s "$local_path") B)"
  fi
  rm -rf "$stage_dir"
  local clean_py
  clean_py=$(mktemp)
  echo 'import shutil; shutil.rmtree("/content/pilot_dl_chunks", ignore_errors=True)' >"$clean_py"
  colab exec -s "$SESSION" --timeout 60 -f "$clean_py" >/dev/null 2>&1 || true
  rm -f "$clean_py"
  [[ "$ok" -eq 1 ]]
}

JOB_RC=0
echo "$SESSION" > work/c1/latest_pilot_session.txt
echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) running work/c1/retrain_pilot_remote.py (budget=${BUDGET_S}s, timeout=$((BUDGET_S + 120))s)..."
timeout $((BUDGET_S + 120)) colab exec -s "$SESSION" --timeout 0 --env "C1_HARDWARE=$GPU_USED" --env "PILOT_BUDGET_S=$BUDGET_S" -f work/c1/retrain_pilot_remote.py &
JOB_PID=$!

(
  while kill -0 "$JOB_PID" 2>/dev/null; do
    sleep 300
    kill -0 "$JOB_PID" 2>/dev/null || break
    cur_out=$(colab usage 2>/dev/null || true)
    cur_cu=$(parse_balance <<<"$cur_out" || true)
    if [[ -n "$cur_cu" ]]; then
      hit=$("$PYTHON" - "$START_CU" "$cur_cu" "$RUN_CU_CAP" <<'PY'
import sys
s, c, rc = map(float, sys.argv[1:4])
run_s = s - c
stop = 1 if run_s >= rc else 0
print(f"RUN_SPENT={run_s:.2f} CUR={c:.2f} STOP={stop}")
PY
)
      echo "[pilot-watchdog] $hit"
      if grep -q "STOP=1" <<<"$hit"; then
        echo "[pilot-watchdog] CU cap reached; terminating remote exec"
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
echo "[pilot] $(date -u +%Y-%m-%dT%H:%M:%SZ) remote job exited with code=$JOB_RC"

if download_safe /content/m6/c1/pilot_bundle.tar "$BUNDLE_LOCAL"; then
  rm -rf "$OUT_DIR"
  mkdir -p "$OUT_DIR"
  tar -xf "$BUNDLE_LOCAL" -C "$OUT_DIR"
  echo "[pilot] extracted bundle -> $OUT_DIR"
else
  JOB_RC=1
fi

echo "[pilot] GPU_USED=$GPU_USED SESSION=$SESSION JOB_RC=$JOB_RC"
exit "$JOB_RC"
