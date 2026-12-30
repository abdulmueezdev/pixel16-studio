#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/../.."
PYTHON="$PWD/.venv/bin/python"
STAGE=$(mktemp -d)
SESSION="pixel16-c1-p3b-$(date -u +%Y%m%d-%H%M%S)"
CREATED=0
START_TS=$(date +%s)
GPU_START_TS=""
WATCHDOG_PID=""
JOB_PID=""
TAIL_PID=""
EXEC_LOG=""

SKIP_L4="${SKIP_L4:-1}"
C1_STAGES="lora"
C1_LORA_STEPS="600"
C1_RESUME_DIR="${C1_RESUME_DIR:-work/c1/artifacts/pixel16-c1-p3a-20261230-013545}"
RUN_CU_CAP="${PHASE3B_CU_CAP:-3.80}"
C1_CAP=30.00
C1_CAP_DECISION="A21"
BASELINE_CU="${C1_BASELINE_CU:-187.08}"
EXPECTED_CU=168.70
RESERVE_S=240
MEDIEVAL_BANK_SHA="e6c2a449e9a3f6238d23edc2e57a8d1d9858fe8de353fb9f2507f8bc7ff10cc4"
DARKFANTASY_BANK_SHA="ee9e9a6e0b577f6a53fe54327e19b859a1e4c3f6df6c8a3a189476d121b360b7"
ARTIFACTS="work/c1/artifacts/$SESSION"

export C1_STAGES C1_LORA_STEPS C1_MOUNT_DRIVE=0

parse_balance() {
  awk '/Current balance:/ {print $3; exit}'
}

parse_rate() {
  awk '/Usage rate:/ {sub(/\/hr/, "", $3); print $3; exit}'
}

parse_assignments() {
  awk '/Active assignments:/ {print $3; exit}'
}

stop_watchdog() {
  if [[ -n "$WATCHDOG_PID" ]]; then
    kill "$WATCHDOG_PID" 2>/dev/null || true
    wait "$WATCHDOG_PID" 2>/dev/null || true
    WATCHDOG_PID=""
  fi
}

stop_tail() {
  if [[ -n "$TAIL_PID" ]]; then
    kill "$TAIL_PID" 2>/dev/null || true
    wait "$TAIL_PID" 2>/dev/null || true
    TAIL_PID=""
  fi
}

kill_job_tree() {
  if [[ -n "$JOB_PID" ]]; then
    pkill -9 -P "$JOB_PID" 2>/dev/null || true
    kill -9 "$JOB_PID" 2>/dev/null || true
  fi
}

cleanup() {
  local result=$?
  trap - EXIT
  stop_watchdog
  kill_job_tree
  stop_tail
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
echo "[phase3b] pre-run sessions:"
echo "$SESSIONS_BEFORE"
if ! grep -Fq "No active sessions found on server." <<<"$SESSIONS_BEFORE"; then
  echo "[phase3b] ERROR: active Colab session detected before start; aborting" >&2
  exit 1
fi

USAGE_BEFORE=$(colab usage)
START_CU=$(parse_balance <<<"$USAGE_BEFORE")
ASSIGN_BEFORE=$(parse_assignments <<<"$USAGE_BEFORE")
echo "[phase3b] session=$SESSION"
echo "[phase3b] pre-run usage:"
echo "$USAGE_BEFORE"
if [[ -z "$START_CU" ]]; then
  echo "[phase3b] ERROR: could not parse starting CU balance" >&2
  exit 1
fi
if [[ "${ASSIGN_BEFORE:-}" != "0" ]]; then
  echo "[phase3b] ERROR: Active assignments=${ASSIGN_BEFORE:-unknown} (expected 0); aborting" >&2
  exit 1
fi

"$PYTHON" - "$START_CU" "$EXPECTED_CU" "$BASELINE_CU" "$C1_CAP" "$RUN_CU_CAP" "$C1_CAP_DECISION" <<'PY'
import sys
start, expected, baseline, c1_cap, run_cap = map(float, sys.argv[1:6])
decision = sys.argv[6]
drift = start - expected
cum_spent = baseline - start
headroom = c1_cap - cum_spent
print(
    f"[phase3b] enforcing {decision} (B43 verified; no A22 required) | "
    f"start_cu={start:.2f} drift={drift:+.2f} "
    f"cum_c1_spent={cum_spent:.2f}/{c1_cap:.2f} headroom={headroom:.2f} run_cap={run_cap:.2f}"
)
if abs(drift) > 0.25:
    raise SystemExit(f"unexpected CU drift {drift:+.2f} (> 0.25 CU) from expected {expected:.2f}")
if headroom < run_cap:
    raise SystemExit(f"{decision} headroom {headroom:.2f} < run cap {run_cap:.2f}")
PY

echo "[phase3b] verifying resume bank.tar SHA-256 digests..."
ACTUAL_MEDIEVAL_SHA=$(sha256sum "$C1_RESUME_DIR/medieval/bank.tar" | awk '{print $1}')
ACTUAL_DARK_SHA=$(sha256sum "$C1_RESUME_DIR/darkfantasy/bank.tar" | awk '{print $1}')
if [[ "$ACTUAL_MEDIEVAL_SHA" != "$MEDIEVAL_BANK_SHA" ]]; then
  echo "[phase3b] ERROR: medieval/bank.tar SHA mismatch: $ACTUAL_MEDIEVAL_SHA != $MEDIEVAL_BANK_SHA" >&2
  exit 1
fi
if [[ "$ACTUAL_DARK_SHA" != "$DARKFANTASY_BANK_SHA" ]]; then
  echo "[phase3b] ERROR: darkfantasy/bank.tar SHA mismatch: $ACTUAL_DARK_SHA != $DARKFANTASY_BANK_SHA" >&2
  exit 1
fi
echo "[phase3b] bank.tar SHA-256 verified (medieval=$ACTUAL_MEDIEVAL_SHA darkfantasy=$ACTUAL_DARK_SHA)"

# Pack clean committed HEAD (never dirty working-tree ml/ files)
echo "[phase3b] packing committed HEAD into pixel16-source.tar..."
git archive --format=tar HEAD -- ml engine assets/palettes work/c1/c1_config.json work/c1/run_c1_remote.py > "$STAGE/pixel16-source.tar"
mkdir -p "$STAGE/project"
tar -xf "$STAGE/pixel16-source.tar" -C "$STAGE/project"

PYTHONPATH="$STAGE/project" C1_STAGES="$C1_STAGES" C1_LORA_STEPS="$C1_LORA_STEPS" \
  "$PYTHON" - "$STAGE/scope.json" <<'PY'
import json, sys
from pathlib import Path
from ml.c1_scope import checkpoints, profile

prof = profile()
ckpts = checkpoints()
assert prof["C1_STAGES"] == "lora", f"unexpected stages: {prof['C1_STAGES']}"
assert prof["C1_LORA_STEPS"] == 600, f"unexpected steps: {prof['C1_LORA_STEPS']}"
assert ckpts == [360, 480, 600], f"unexpected checkpoints: {ckpts}"
Path(sys.argv[1]).write_text(json.dumps(prof))
print(f"[phase3b] scope.json={json.dumps(prof)} checkpoints={ckpts}")
PY
tar -rf "$STAGE/pixel16-source.tar" -C "$STAGE" scope.json

echo "[phase3b] running CPU-only C1 preflight on archived HEAD..."
CUDA_VISIBLE_DEVICES="" PYTHONPATH="$STAGE/project" C1_INPUT_ROOT="$PWD/work/prod" \
  "$PYTHON" -m ml.preflight --config "$STAGE/project/work/c1/c1_config.json" >/dev/null
echo "[phase3b] CPU preflight PASS"

echo "[phase3b] appending resume banks to inputs.tar and chunking (25 MB)..."
cp work/prod/sources.tar "$STAGE/inputs.tar"
PYTHONPATH="$STAGE/project" C1_STAGES="$C1_STAGES" \
  "$PYTHON" -m ml.c1_artifacts "$STAGE/inputs.tar" "$C1_RESUME_DIR"
TAR_LIST=$(tar -tf "$STAGE/inputs.tar")
grep -Fxq "resume/medieval/bank.tar" <<<"$TAR_LIST"
grep -Fxq "resume/darkfantasy/bank.tar" <<<"$TAR_LIST"
split -b 25m -d -a 3 "$STAGE/inputs.tar" "$STAGE/m6-part-"
rm -f "$STAGE/inputs.tar"
echo "[phase3b] packed source & input chunks (HEAD=$(git rev-parse --short HEAD))"

# --- Allocate GPU (SKIP_L4=1 by default -> T4 --high-mem) ---
CREATED=1
GPU_USED=""
if [[ "$SKIP_L4" != "1" ]]; then
  for attempt in 1 2; do
    echo "[phase3b] $(date -u +%Y-%m-%dT%H:%M:%SZ) attempting L4 allocation ($attempt/2)..."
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
      echo "[phase3b] ERROR: L4 allocation failed with non-503 error" >&2
      exit 1
    fi
  done
fi

if [[ -z "$GPU_USED" ]]; then
  echo "[phase3b] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocating T4 --high-mem as $SESSION..."
  colab new --gpu T4 --high-mem -s "$SESSION"
  GPU_USED="T4"
  GPU_START_TS=$(date +%s)
fi
echo "$SESSION" > work/c1/latest_phase3b_session.txt
echo "[phase3b] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocated GPU=$GPU_USED session=$SESSION"

USAGE_ALLOC=$(colab usage)
echo "[phase3b] post-alloc usage:"
echo "$USAGE_ALLOC"
RATE=$(parse_rate <<<"$USAGE_ALLOC")

# Post-alloc spend projection gate BEFORE uploading (Run 8 empirical: 170+155+2647+2644+150=5766s)
"$PYTHON" - "$RATE" "$RUN_CU_CAP" <<'PY'
import sys
rate = float(sys.argv[1]) if sys.argv[1] else 0.0
run_cap = float(sys.argv[2])
if rate <= 0:
    raise SystemExit("missing or non-positive usage rate")
projected_s = 170 + 155 + 2647 + 2644 + 150
projected_cu = (projected_s / 3600.0) * rate
print(
    f"[phase3b] post-alloc projection: rate={rate:.2f}/hr "
    f"proj_s={projected_s:.0f}s proj_cu={projected_cu:.2f}/{run_cap:.2f}"
)
if projected_cu > run_cap:
    raise SystemExit(
        f"ABORT: projected spend {projected_cu:.2f} CU exceeds hard cap {run_cap:.2f} CU"
    )
PY

echo "[phase3b] uploading source archive..."
colab upload -s "$SESSION" "$STAGE/pixel16-source.tar" /content/pixel16-source.tar

echo "[phase3b] uploading chunked input archive (25 MB parts)..."
for part in "$STAGE"/m6-part-*; do
  name=$(basename "$part")
  echo "[phase3b] uploading $name ($(stat -c%s "$part") B)..."
  ok=0
  for attempt in 1 2 3; do
    if colab upload -s "$SESSION" "$part" "/content/$name"; then
      ok=1
      break
    fi
    echo "[phase3b] retry $attempt failed for $name"
    sleep 2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "[phase3b] ERROR: failed to upload $name" >&2
    exit 1
  fi
done

echo "[phase3b] reassembling & staging archives on /content SSD..."
timeout -k 10 210 colab exec -s "$SESSION" --timeout 180 -f work/c1/reassemble.py
timeout -k 10 210 colab exec -s "$SESSION" --timeout 180 -f ml/stage_colab.py

echo "[phase3b] installing pinned Colab packages..."
install_ok=0
for attempt in 1 2; do
  if timeout -k 10 360 colab install -s "$SESSION" -r ml/requirements-colab.txt; then
    install_ok=1
    break
  fi
  echo "[phase3b] colab install attempt $attempt/2 failed; retrying in 10s..." >&2
  sleep 10
done
if [[ "$install_ok" -ne 1 ]]; then
  echo "[phase3b] ERROR: colab install failed after 2 attempts" >&2
  exit 1
fi

echo "[phase3b] checking GPU, RAM (>=16 GiB), mediapipe, disk, and libcairo2..."
timeout -k 10 330 colab exec -s "$SESSION" --timeout 300 -f work/c1/check_env.py

NOW_TS=$(date +%s)
GPU_ELAPSED_S=$((NOW_TS - GPU_START_TS))
BUDGET_S=$("$PYTHON" - "$RATE" "$RUN_CU_CAP" "$RESERVE_S" "$GPU_ELAPSED_S" <<'PY'
import sys
rate, run_cap = float(sys.argv[1]), float(sys.argv[2])
reserve_s, elapsed_s = int(sys.argv[3]), int(sys.argv[4])
cu_sec = int((run_cap / rate) * 3600)
budget_s = cu_sec - elapsed_s - reserve_s
proj_cu = ((elapsed_s + 155 + 2647 + 2644 + 150) / 3600.0) * rate
print(f"{budget_s} {proj_cu:.4f}")
PY
)
read -r BUDGET_S POST_STAGE_PROJ_CU <<<"$BUDGET_S"
echo "[phase3b] gpu=$GPU_USED rate=${RATE}/hr gpu_elapsed=${GPU_ELAPSED_S}s RUN_CU_CAP=${RUN_CU_CAP} RESERVE_S=${RESERVE_S} BUDGET_S=${BUDGET_S}s post_stage_proj_cu=${POST_STAGE_PROJ_CU}"
"$PYTHON" - "$POST_STAGE_PROJ_CU" "$RUN_CU_CAP" "$BUDGET_S" <<'PY'
import sys
proj_cu, run_cap, budget_s = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
if proj_cu > run_cap:
    raise SystemExit(f"ABORT: post-stage projected spend {proj_cu:.2f} CU > hard cap {run_cap:.2f} CU")
if budget_s < 5450:
    raise SystemExit(f"ABORT: remaining budget {budget_s}s < 5450s minimum for both LoRAs")
PY

download_safe() {
  local remote="$1"
  local local_path="$2"
  mkdir -p "$(dirname "$local_path")"
  if timeout -k 5 180 colab download -s "$SESSION" "$remote" "$local_path"; then
    echo "[phase3b-dl] downloaded $remote -> $local_path ($(stat -c%s "$local_path") B)"
    return 0
  fi
  echo "[phase3b-dl] direct download failed for $remote; trying 50 MB chunked download..."
  local tmp_py
  tmp_py=$(mktemp)
  cat >"$tmp_py" <<PY
import glob, os, shutil, subprocess
remote = ${remote@Q}
if not os.path.isfile(remote):
    print("MISSING")
    raise SystemExit(0)
chunk_dir = "/content/phase3b_dl_chunks"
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
    echo "[phase3b-dl] remote file absent: $remote"
    return 1
  fi
  local parts_line
  parts_line=$(awk -F'PARTS:' '/PARTS:/ {print $2; exit}' <<<"$out" | tr -d '\r')
  if [[ -z "$parts_line" ]]; then
    echo "[phase3b-dl] failed to chunk $remote: $out"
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
      echo "[phase3b-dl] chunk failed: $rp"
      ok=0
      break
    fi
  done
  if [[ "$ok" -eq 1 ]]; then
    cat "$stage_dir"/part-* >"$local_path"
    echo "[phase3b-dl] reassembled $remote -> $local_path ($(stat -c%s "$local_path") B)"
  fi
  rm -rf "$stage_dir"
  local clean_py
  clean_py=$(mktemp)
  echo 'import shutil; shutil.rmtree("/content/phase3b_dl_chunks", ignore_errors=True)' >"$clean_py"
  colab exec -s "$SESSION" --timeout 60 -f "$clean_py" >/dev/null 2>&1 || true
  rm -f "$clean_py"
  [[ "$ok" -eq 1 ]]
}

JOB_RC=0
EXEC_LOG="$STAGE/exec.log"
KILL_REASON_FILE="$STAGE/kill_reason"
rm -f "$KILL_REASON_FILE"
: >"$EXEC_LOG"
tail -F "$EXEC_LOG" &
TAIL_PID=$!

EXEC_START_TS=$(date +%s)
echo "[phase3b] $(date -u +%Y-%m-%dT%H:%M:%SZ) running work/c1/run_c1_remote.py (C1_STAGES=$C1_STAGES C1_LORA_STEPS=$C1_LORA_STEPS BUDGET_S=${BUDGET_S}s)..."
timeout "$BUDGET_S" colab exec -s "$SESSION" --timeout 0 \
  --env "C1_HARDWARE=$GPU_USED" \
  -f work/c1/run_c1_remote.py >"$EXEC_LOG" 2>&1 &
JOB_PID=$!

(
  tick=0
  last_size=0
  last_change_ts=$EXEC_START_TS
  seen_startup=0
  while kill -0 "$JOB_PID" 2>/dev/null; do
    sleep 60
    kill -0 "$JOB_PID" 2>/dev/null || break
    tick=$((tick + 1))

    cur_size=$(stat -c%s "$EXEC_LOG" 2>/dev/null || echo 0)
    now_ts=$(date +%s)

    if grep -Eq "RuntimeError: Connection was lost\.|colab_cli/runtime\.py" "$EXEC_LOG" 2>/dev/null; then
      sleep 5
      kill -0 "$JOB_PID" 2>/dev/null || break
      after_size=$(stat -c%s "$EXEC_LOG" 2>/dev/null || echo 0)
      if (( after_size == cur_size )) || ! grep -Fq "[c1-remote]" "$EXEC_LOG" 2>/dev/null; then
        echo "connection_lost_hang" >"$KILL_REASON_FILE"
        echo "[phase3b-watchdog] colab-cli hung after Connection was lost.; terminating immediately"
        pkill -9 -P "$JOB_PID" 2>/dev/null || true
        kill -9 "$JOB_PID" 2>/dev/null || true
        break
      fi
      cur_size=$after_size
      now_ts=$(date +%s)
    fi

    if (( seen_startup == 0 )); then
      if grep -Fq "[c1-remote]" "$EXEC_LOG" 2>/dev/null && grep -Fq "[c1-heartbeat]" "$EXEC_LOG" 2>/dev/null; then
        seen_startup=1
        echo "[phase3b-watchdog] startup [c1-remote] + [c1-heartbeat] confirmed at $((now_ts - EXEC_START_TS))s"
      elif (( now_ts - EXEC_START_TS >= 180 )); then
        echo "missing_startup_heartbeat_180s" >"$KILL_REASON_FILE"
        echo "[phase3b-watchdog] ERROR: missing [c1-remote] + [c1-heartbeat] within 180s of exec start; terminating"
        pkill -9 -P "$JOB_PID" 2>/dev/null || true
        kill -9 "$JOB_PID" 2>/dev/null || true
        break
      fi
    fi

    if (( cur_size > last_size )); then
      last_size=$cur_size
      last_change_ts=$now_ts
    elif (( now_ts - last_change_ts >= 360 )); then
      echo "stall_360s" >"$KILL_REASON_FILE"
      echo "[phase3b-watchdog] remote exec stalled (>=360s without output); terminating"
      pkill -9 -P "$JOB_PID" 2>/dev/null || true
      kill -9 "$JOB_PID" 2>/dev/null || true
      break
    fi

    if (( tick % 3 == 0 )); then
      cur_out=$(colab usage 2>/dev/null || true)
      cur_cu=$(parse_balance <<<"$cur_out" || true)
      if [[ -n "$cur_cu" ]]; then
        hit=$("$PYTHON" - "$BASELINE_CU" "$START_CU" "$cur_cu" "$RUN_CU_CAP" "$C1_CAP" "$C1_CAP_DECISION" <<'PY'
import sys
baseline, start, cur, run_cap, c1_cap = map(float, sys.argv[1:6])
decision = sys.argv[6]
run_s = start - cur
cum_s = baseline - cur
headroom = c1_cap - cum_s
stop = 1 if (run_s >= run_cap - 0.15 or cum_s >= c1_cap - 0.20) else 0
print(
    f"enforcing {decision} | RUN_SPENT={run_s:.2f}/{run_cap:.2f} "
    f"CUM_SPENT={cum_s:.2f}/{c1_cap:.2f} HEADROOM={headroom:.2f} CUR={cur:.2f} STOP={stop}"
)
PY
)
        echo "[phase3b-watchdog] $hit"
        if grep -q "STOP=1" <<<"$hit"; then
          echo "cu_cap_reached" >"$KILL_REASON_FILE"
          echo "[phase3b-watchdog] CU threshold reached; terminating remote exec for download & cleanup"
          pkill -9 -P "$JOB_PID" 2>/dev/null || true
          kill -9 "$JOB_PID" 2>/dev/null || true
          break
        fi
      fi
    fi
  done
) &
WATCHDOG_PID=$!

wait "$JOB_PID" || JOB_RC=$?
JOB_PID=""
stop_watchdog
sleep 1
stop_tail
if [[ -f "$KILL_REASON_FILE" ]]; then
  echo "[phase3b] watchdog_kill_reason=$(cat "$KILL_REASON_FILE")"
  JOB_RC=1
fi
echo "[phase3b] $(date -u +%Y-%m-%dT%H:%M:%SZ) remote job exited with code=$JOB_RC"

echo "[phase3b] downloading artifacts before cleanup..."
mkdir -p "$ARTIFACTS"
if download_safe /content/m6/c1/report.json "$ARTIFACTS/report.json"; then
  PYTHONPATH="$STAGE/project" "$PYTHON" -m ml.c1_artifacts "$ARTIFACTS/report.json" > "$STAGE/downloads" || true
  while IFS= read -r file; do
    [[ -z "$file" ]] && continue
    if ! download_safe "/content/m6/c1/$file" "$ARTIFACTS/$file"; then
      JOB_RC=1
    fi
  done < "$STAGE/downloads"
else
  JOB_RC=1
fi

# Resumability safety net: download any partial LoRA checkpoints if job exited non-zero
if [[ "$JOB_RC" -ne 0 ]]; then
  echo "[phase3b] scanning remote for any partial LoRA checkpoints..."
  list_py=$(mktemp)
  cat >"$list_py" <<'PY'
from pathlib import Path
root = Path("/content/m6/c1")
for theme in ("medieval", "darkfantasy"):
    d = root / theme / "lora"
    if not d.is_dir():
        continue
    for p in sorted(d.iterdir()):
        if p.is_file() and (p.name.endswith(".safetensors") or p.name.endswith(".license.json")):
            print("CKPT:" + str(p.relative_to(root)))
PY
  list_out=$(timeout -k 10 75 colab exec -s "$SESSION" --timeout 60 -f "$list_py" 2>&1 || true)
  rm -f "$list_py"
  while IFS= read -r line; do
    [[ "$line" == CKPT:* ]] || continue
    rel="${line#CKPT:}"
    rel="${rel%$'\r'}"
    if [[ ! -f "$ARTIFACTS/$rel" ]]; then
      download_safe "/content/m6/c1/$rel" "$ARTIFACTS/$rel" || true
    fi
  done <<<"$list_out"
fi

for theme in medieval darkfantasy; do
  if [[ ! -f "$ARTIFACTS/$theme/bank.tar" && -f "$C1_RESUME_DIR/$theme/bank.tar" ]]; then
    mkdir -p "$ARTIFACTS/$theme"
    cp "$C1_RESUME_DIR/$theme/bank.tar" "$ARTIFACTS/$theme/bank.tar"
  fi
done

echo "[phase3b] GPU_USED=$GPU_USED SESSION=$SESSION ARTIFACTS=$ARTIFACTS JOB_RC=$JOB_RC"
exit "$JOB_RC"
