#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/../.."
PYTHON="$PWD/.venv/bin/python"
STAGE=$(mktemp -d)
SESSION="pixel16-c1-bulk-$(date +%Y%m%d-%H%M%S)"
CREATED=0
START_TS=$(date +%s)
GPU_START_TS=""
WATCHDOG_PID=""
JOB_PID=""
TAIL_PID=""
EXEC_LOG=""

BULK_MAX_PAIRS="${BULK_MAX_PAIRS:-250}"
BULK_MAX_ATTEMPTS="${BULK_MAX_ATTEMPTS:-600}"
BULK_MAX_SECONDS_PER_THEME="${BULK_MAX_SECONDS_PER_THEME:-3600}"
STAGE1_PAIRS_PER_THEME="${STAGE1_PAIRS_PER_THEME:-10}"
SDEDIT_STRENGTH="${SDEDIT_STRENGTH:-0.40}"
ADAPTER_CONDITIONING_SCALE="${ADAPTER_CONDITIONING_SCALE:-0.80}"
LORA_ADAPTER_WEIGHTS="${LORA_ADAPTER_WEIGHTS:-0.45}"
SDEDIT_IDENTITY_FLOOR="${SDEDIT_IDENTITY_FLOOR:-0.72}"
SKIP_L4="${SKIP_L4:-1}"
C1_STAGES="pairs"
C1_LORA_STEPS="600"
C1_RESUME_DIR="${C1_RESUME_DIR:-work/c1/artifacts/pixel16-c1-p3b-20261230-130206}"
RUN_CU_CAP="${C1_BULK_CU_CAP:-5.80}"
C1_CAP=30.00
C1_CAP_DECISION="A21"
BASELINE_CU="${C1_BASELINE_CU:-187.08}"
EXPECTED_CU="${C1_BULK_EXPECTED_CU:-162.99}"
RESERVE_S=540

MEDIEVAL_LORA_SHA="946570339cb41e1594a4b302067bb60b1ff13f07d782aced9acadde3ee4339ad"
DARKFANTASY_LORA_SHA="04f825de65f087dc7b822f79d7623ba3bef84f71abbe8fae6f3e9d13b917b235"
MEDIEVAL_BANK_SHA="e6c2a449e9a3f6238d23edc2e57a8d1d9858fe8de353fb9f2507f8bc7ff10cc4"
DARKFANTASY_BANK_SHA="ee9e9a6e0b577f6a53fe54327e19b859a1e4c3f6df6c8a3a189476d121b360b7"
MEDIEVAL_TRAINING_SHA="bdffb857af4bf6946e76af1801a85f4cc0e53d20eb4398f35f3fbae84f7a5682"
DARKFANTASY_TRAINING_SHA="e6bb02ee9befa653ac144c4b5f42300a13cfd3c7386d21672f4942407a3e05d5"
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
echo "[bulk] pre-run sessions:"
echo "$SESSIONS_BEFORE"
if ! grep -Fq "No active sessions found on server." <<<"$SESSIONS_BEFORE"; then
  echo "[bulk] ERROR: active Colab session detected before start; aborting" >&2
  exit 1
fi

USAGE_BEFORE=$(colab usage)
START_CU=$(parse_balance <<<"$USAGE_BEFORE")
ASSIGN_BEFORE=$(parse_assignments <<<"$USAGE_BEFORE")
echo "[bulk] session=$SESSION"
echo "[bulk] pre-run usage:"
echo "$USAGE_BEFORE"
if [[ -z "$START_CU" ]]; then
  echo "[bulk] ERROR: could not parse starting CU balance" >&2
  exit 1
fi
if [[ "${ASSIGN_BEFORE:-}" != "0" ]]; then
  echo "[bulk] ERROR: Active assignments=${ASSIGN_BEFORE:-unknown} (expected 0); aborting" >&2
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
    f"[bulk] enforcing {decision} (+A22+A23) | "
    f"start_cu={start:.2f} drift={drift:+.2f} "
    f"cum_c1_spent={cum_spent:.2f}/{c1_cap:.2f} headroom={headroom:.2f} run_cap={run_cap:.2f}"
)
if abs(drift) > 0.25:
    raise SystemExit(f"unexpected CU drift {drift:+.2f} (> 0.25 CU) from expected {expected:.2f}")
if headroom < run_cap:
    raise SystemExit(f"{decision} headroom {headroom:.2f} < run cap {run_cap:.2f}")
PY

echo "[bulk] verifying step-600 LoRAs, license manifests, and bank.tar digests..."
"$PYTHON" - "$C1_RESUME_DIR" "$MEDIEVAL_LORA_SHA" "$DARKFANTASY_LORA_SHA" \
  "$MEDIEVAL_BANK_SHA" "$DARKFANTASY_BANK_SHA" "$MEDIEVAL_TRAINING_SHA" "$DARKFANTASY_TRAINING_SHA" <<'PY'
import hashlib, json, sys
from pathlib import Path

root = Path(sys.argv[1])
lora_shas = {"medieval": sys.argv[2], "darkfantasy": sys.argv[3]}
bank_shas = {"medieval": sys.argv[4], "darkfantasy": sys.argv[5]}
train_shas = {"medieval": sys.argv[6], "darkfantasy": sys.argv[7]}

for theme in ("medieval", "darkfantasy"):
    lora = root / theme / "lora" / f"{theme}.safetensors"
    manifest_p = Path(str(lora) + ".license.json")
    bank = root / theme / "bank.tar"
    for f in (lora, manifest_p, bank):
        if not f.is_file():
            raise SystemExit(f"missing resume artifact: {f}")
    lsha = hashlib.sha256(lora.read_bytes()).hexdigest()
    bsha = hashlib.sha256(bank.read_bytes()).hexdigest()
    if lsha != lora_shas[theme]:
        raise SystemExit(f"{theme} LoRA SHA mismatch: {lsha}")
    if bsha != bank_shas[theme]:
        raise SystemExit(f"{theme} bank.tar SHA mismatch: {bsha}")
    m = json.loads(manifest_p.read_text())
    assert m["sha256"] == lsha, f"{theme} manifest sha mismatch"
    assert m["step"] == 600, f"{theme} manifest step != 600"
    assert m["license"] == "CreativeML Open RAIL++-M", f"{theme} bad license"
    assert m["use_restrictions_included"] is True, f"{theme} missing use_restrictions"
    assert m["bank_sha256"] == train_shas[theme], f"{theme} bank_sha256 mismatch"
    print(f"[bulk] verified {theme}: lora={lsha[:12]}... bank={bsha[:12]}... step=600 OK")
PY

echo "[bulk] running local CPU identity canary (MUST PASS before allocation)..."
CUDA_VISIBLE_DEVICES="" LIBGL_ALWAYS_SOFTWARE=1 "$PYTHON" -m ml.pair_canary --c1 --manifest work/prod/sources.jsonl

echo "[bulk] packing committed HEAD into pixel16-source.tar..."
git archive --format=tar HEAD -- ml engine assets/palettes work/c1/c1_config.json > "$STAGE/pixel16-source.tar"
tar -rf "$STAGE/pixel16-source.tar" work/c1/c1_bulk_pairs_remote.py
mkdir -p "$STAGE/project"
tar -xf "$STAGE/pixel16-source.tar" -C "$STAGE/project"

echo "[bulk] running CPU-only C1 preflight on archived HEAD..."
PREFLIGHT_OUT=$(CUDA_VISIBLE_DEVICES="" PYTHONPATH="$STAGE/project" C1_INPUT_ROOT="$PWD/work/prod" \
  "$PYTHON" -m ml.preflight --config "$STAGE/project/work/c1/c1_config.json")
echo "$PREFLIGHT_OUT" | tail -c 600
echo ""
"$PYTHON" - "$PREFLIGHT_OUT" <<'PY'
import json, sys
data = json.loads(sys.argv[1].splitlines()[-1])
assert data.get("status") == "PREFLIGHT_PASS", f"bad status: {data.get('status')}"
assert data.get("source_rows") == 1198, f"expected 1198 eligible rows, got {data.get('source_rows')}"
assert set(data.get("source_blacklist", [])) >= {2037, 2038}, f"missing blacklist: {data.get('source_blacklist')}"
print(f"[bulk] CPU preflight PASS rows={data['source_rows']} blacklist={data['source_blacklist']}")
PY

echo "[bulk] appending 6 resume artifacts to inputs.tar and chunking (25 MB)..."
cp work/prod/sources.tar "$STAGE/inputs.tar"
PYTHONPATH="$STAGE/project" C1_STAGES="$C1_STAGES" \
  "$PYTHON" -m ml.c1_artifacts "$STAGE/inputs.tar" "$C1_RESUME_DIR"
TAR_LIST=$(tar -tf "$STAGE/inputs.tar")
for rel in \
  resume/medieval/bank.tar \
  resume/medieval/lora/medieval.safetensors \
  resume/medieval/lora/medieval.safetensors.license.json \
  resume/darkfantasy/bank.tar \
  resume/darkfantasy/lora/darkfantasy.safetensors \
  resume/darkfantasy/lora/darkfantasy.safetensors.license.json; do
  grep -Fxq "$rel" <<<"$TAR_LIST"
done
split -b 25m -d -a 3 "$STAGE/inputs.tar" "$STAGE/m6-part-"
rm -f "$STAGE/inputs.tar"
echo "[bulk] packed source & input chunks (HEAD=$(git rev-parse --short HEAD))"

# --- Allocate GPU (SKIP_L4=1 by default -> T4 --high-mem) ---
CREATED=1
GPU_USED=""
if [[ "$SKIP_L4" != "1" ]]; then
  for attempt in 1 2; do
    echo "[bulk] $(date -u +%Y-%m-%dT%H:%M:%SZ) attempting L4 allocation ($attempt/2)..."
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
      echo "[bulk] ERROR: L4 allocation failed with non-503 error" >&2
      exit 1
    fi
  done
fi

if [[ -z "$GPU_USED" ]]; then
  echo "[bulk] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocating T4 --high-mem as $SESSION..."
  colab new --gpu T4 --high-mem -s "$SESSION"
  GPU_USED="T4"
  GPU_START_TS=$(date +%s)
fi
echo "$SESSION" > work/c1/latest_c1_bulk_session.txt
echo "[bulk] $(date -u +%Y-%m-%dT%H:%M:%SZ) allocated GPU=$GPU_USED session=$SESSION"

USAGE_ALLOC=$(colab usage)
echo "[bulk] post-alloc usage:"
echo "$USAGE_ALLOC"
RATE=$(parse_rate <<<"$USAGE_ALLOC")

"$PYTHON" - "$RATE" "$RUN_CU_CAP" <<'PY'
import sys
rate = float(sys.argv[1]) if sys.argv[1] else 0.0
run_cap = float(sys.argv[2])
if rate <= 0:
    raise SystemExit("missing or non-positive usage rate")
# Realistic T4 estimate: staging 360s + weights/load 150s + 500 pairs ~3400s + download 300s
projected_s = 360 + 150 + 3400 + 300
projected_cu = (projected_s / 3600.0) * rate
print(
    f"[bulk] post-alloc projection: rate={rate:.2f}/hr "
    f"proj_s={projected_s:.0f}s proj_cu={projected_cu:.2f}/{run_cap:.2f}"
)
if projected_cu > run_cap:
    raise SystemExit(
        f"ABORT: projected spend {projected_cu:.2f} CU exceeds hard cap {run_cap:.2f} CU"
    )
PY

echo "[bulk] uploading source archive..."
colab upload -s "$SESSION" "$STAGE/pixel16-source.tar" /content/pixel16-source.tar

echo "[bulk] uploading chunked input archive (25 MB parts)..."
for part in "$STAGE"/m6-part-*; do
  name=$(basename "$part")
  echo "[bulk] uploading $name ($(stat -c%s "$part") B)..."
  ok=0
  for attempt in 1 2 3; do
    if colab upload -s "$SESSION" "$part" "/content/$name"; then
      ok=1
      break
    fi
    echo "[bulk] retry $attempt failed for $name"
    sleep 2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "[bulk] ERROR: failed to upload $name" >&2
    exit 1
  fi
done

exec_stage_safe() {
  local label="$1"
  local hard_s="$2"
  local rpc_s="$3"
  local script_path="$4"
  local max_attempts="${5:-2}"
  local attempt log rc pid killed
  for (( attempt = 1; attempt <= max_attempts; attempt++ )); do
    log="$STAGE/${label}-attempt-${attempt}.log"
    : >"$log"
    killed=0
    timeout -k 10 "$hard_s" colab exec -s "$SESSION" --timeout "$rpc_s" -f "$script_path" >"$log" 2>&1 &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
      sleep 5
      kill -0 "$pid" 2>/dev/null || break
      if grep -Eq "RuntimeError: Connection was lost\.|colab_cli/runtime\.py" "$log" 2>/dev/null; then
        sleep 2
        if kill -0 "$pid" 2>/dev/null; then
          echo "[bulk] $label attempt $attempt/$max_attempts hung after Connection was lost.; killing immediately" >&2
          pkill -9 -P "$pid" 2>/dev/null || true
          kill -9 "$pid" 2>/dev/null || true
          killed=1
          break
        fi
      fi
    done
    rc=0
    wait "$pid" || rc=$?
    cat "$log"
    if [[ "$killed" -eq 0 && "$rc" -eq 0 ]]; then
      return 0
    fi
    if ! grep -Eq "RuntimeError: Connection was lost\.|colab_cli/runtime\.py" "$log" 2>/dev/null; then
      echo "[bulk] ERROR: $label failed with non-disconnect error (rc=$rc)" >&2
      return 1
    fi
    if [[ "$label" == "reassemble" ]] && ! grep -Fq "os.makedirs('/content'" "$log" 2>/dev/null; then
      echo "[bulk] ERROR: reassemble disconnected past preamble; refusing unsafe retry" >&2
      return 1
    fi
    if (( attempt < max_attempts )); then
      echo "[bulk] $label attempt $attempt/$max_attempts hit transient disconnect; retrying in 5s..." >&2
      sleep 5
    fi
  done
  echo "[bulk] ERROR: $label failed after $max_attempts attempts" >&2
  return 1
}

echo "[bulk] reassembling & staging archives on /content SSD..."
exec_stage_safe reassemble 210 180 work/c1/reassemble.py 2
exec_stage_safe stage_colab 210 180 ml/stage_colab.py 2

echo "[bulk] installing pinned Colab packages..."
install_ok=0
for attempt in 1 2; do
  if timeout -k 10 360 colab install -s "$SESSION" -r ml/requirements-colab.txt; then
    install_ok=1
    break
  fi
  echo "[bulk] colab install attempt $attempt/2 failed; retrying in 10s..." >&2
  sleep 10
done
if [[ "$install_ok" -ne 1 ]]; then
  echo "[bulk] ERROR: colab install failed after 2 attempts" >&2
  exit 1
fi

echo "[bulk] checking GPU, RAM (>=16 GiB), mediapipe, disk, and libcairo2..."
exec_stage_safe check_env 330 300 work/c1/check_env.py 2

download_safe() {
  local remote="$1"
  local local_path="$2"
  mkdir -p "$(dirname "$local_path")"
  if timeout -k 5 180 colab download -s "$SESSION" "$remote" "$local_path"; then
    echo "[bulk-dl] downloaded $remote -> $local_path ($(stat -c%s "$local_path") B)"
    return 0
  fi
  echo "[bulk-dl] WARN: direct download failed for $remote; falling back to chunked"
  download_chunked_safe "$remote" "$local_path"
}

download_chunked_safe() {
  local remote="$1"
  local local_path="$2"
  mkdir -p "$(dirname "$local_path")"
  local tmp_py out parts_line
  tmp_py=$(mktemp)
  cat >"$tmp_py" <<PY
import glob, os, shutil, subprocess
remote = ${remote@Q}
if not os.path.isfile(remote):
    print("MISSING")
    raise SystemExit(0)
chunk_dir = "/content/bulk_dl_chunks"
shutil.rmtree(chunk_dir, ignore_errors=True)
os.makedirs(chunk_dir, exist_ok=True)
subprocess.run(["split", "-b", "50m", "-d", "-a", "3", remote, f"{chunk_dir}/part-"], check=True)
parts = sorted(glob.glob(f"{chunk_dir}/part-*"))
print("PARTS:" + ",".join(parts))
PY
  out=""
  local split_ok=0
  for attempt in 1 2; do
    local slog="$STAGE/dl-split-${attempt}.log"
    : >"$slog"
    timeout -k 10 310 colab exec -s "$SESSION" --timeout 300 -f "$tmp_py" >"$slog" 2>&1 &
    local spid=$!
    while kill -0 "$spid" 2>/dev/null; do
      sleep 5
      kill -0 "$spid" 2>/dev/null || break
      if grep -Eq "RuntimeError: Connection was lost\.|colab_cli/runtime\.py" "$slog" 2>/dev/null; then
        sleep 2
        if kill -0 "$spid" 2>/dev/null; then
          pkill -9 -P "$spid" 2>/dev/null || true
          kill -9 "$spid" 2>/dev/null || true
          break
        fi
      fi
    done
    local src=0
    wait "$spid" || src=$?
    out=$(cat "$slog")
    if [[ "$src" -eq 0 ]] && grep -Eq "MISSING|PARTS:" <<<"$out"; then
      split_ok=1
      break
    fi
    echo "[bulk-dl] split attempt $attempt/2 failed for $remote; retrying in 5s..." >&2
    sleep 5
  done
  rm -f "$tmp_py"
  if [[ "$split_ok" -ne 1 ]]; then
    echo "[bulk-dl] ERROR: failed to chunk $remote: $out" >&2
    return 1
  fi
  if grep -Fq "MISSING" <<<"$out"; then
    echo "[bulk-dl] remote file absent: $remote"
    return 1
  fi
  parts_line=$(awk -F'PARTS:' '/PARTS:/ {print $2; exit}' <<<"$out" | tr -d '\r')
  if [[ -z "$parts_line" ]]; then
    echo "[bulk-dl] ERROR: empty PARTS for $remote" >&2
    return 1
  fi
  local stage_dir ok=1
  stage_dir=$(mktemp -d)
  IFS=',' read -ra parts <<<"$parts_line"
  for rp in "${parts[@]}"; do
    local bn part_ok=0
    bn=$(basename "$rp")
    for attempt in 1 2 3; do
      if timeout -k 5 180 colab download -s "$SESSION" "$rp" "$stage_dir/$bn"; then
        part_ok=1
        break
      fi
      echo "[bulk-dl] chunk retry $attempt/3 for $bn" >&2
      sleep 3
    done
    if [[ "$part_ok" -ne 1 ]]; then
      echo "[bulk-dl] ERROR: chunk failed: $rp" >&2
      ok=0
      break
    fi
  done
  if [[ "$ok" -eq 1 ]]; then
    cat "$stage_dir"/part-* >"$local_path"
    echo "[bulk-dl] reassembled $remote -> $local_path ($(stat -c%s "$local_path") B)"
  fi
  rm -rf "$stage_dir"
  local clean_py
  clean_py=$(mktemp)
  echo 'import shutil; shutil.rmtree("/content/bulk_dl_chunks", ignore_errors=True)' >"$clean_py"
  timeout -k 10 75 colab exec -s "$SESSION" --timeout 60 -f "$clean_py" >/dev/null 2>&1 || true
  rm -f "$clean_py"
  [[ "$ok" -eq 1 ]]
}

JOB_RC=0
EXEC_LOG="$STAGE/exec.log"
KILL_REASON_FILE="$STAGE/kill_reason"

for (( exec_attempt = 1; exec_attempt <= 2; exec_attempt++ )); do
  NOW_TS=$(date +%s)
  GPU_ELAPSED_S=$((NOW_TS - GPU_START_TS))
  BUDGET_S=$("$PYTHON" - "$RATE" "$RUN_CU_CAP" "$RESERVE_S" "$GPU_ELAPSED_S" <<'PY'
import sys
rate, run_cap = float(sys.argv[1]), float(sys.argv[2])
reserve_s, elapsed_s = int(sys.argv[3]), int(sys.argv[4])
cu_sec = int((run_cap / rate) * 3600)
budget_s = cu_sec - elapsed_s - reserve_s
print(budget_s)
PY
)
  echo "[bulk] exec_attempt=$exec_attempt/2 gpu=$GPU_USED rate=${RATE}/hr gpu_elapsed=${GPU_ELAPSED_S}s RUN_CU_CAP=${RUN_CU_CAP} RESERVE_S=${RESERVE_S} BUDGET_S=${BUDGET_S}s"
  if (( BUDGET_S < 600 )); then
    echo "[bulk] ABORT: remaining budget (${BUDGET_S}s) below 600s minimum" >&2
    JOB_RC=1
    break
  fi
  REMOTE_BUDGET_S=$((BUDGET_S - 60))

  JOB_RC=0
  rm -f "$KILL_REASON_FILE"
  : >"$EXEC_LOG"
  tail -F "$EXEC_LOG" &
  TAIL_PID=$!

  EXEC_START_TS=$(date +%s)
  echo "[bulk] $(date -u +%Y-%m-%dT%H:%M:%SZ) running work/c1/c1_bulk_pairs_remote.py attempt=$exec_attempt/2 (BUDGET_S=${BUDGET_S}s REMOTE_BUDGET_S=${REMOTE_BUDGET_S}s)..."
  timeout "$BUDGET_S" colab exec -s "$SESSION" --timeout 0 \
    --env "C1_HARDWARE=$GPU_USED" \
    --env "BULK_MAX_PAIRS=$BULK_MAX_PAIRS" \
    --env "BULK_MAX_ATTEMPTS=$BULK_MAX_ATTEMPTS" \
    --env "BULK_MAX_SECONDS_PER_THEME=$BULK_MAX_SECONDS_PER_THEME" \
    --env "STAGE1_PAIRS_PER_THEME=$STAGE1_PAIRS_PER_THEME" \
    --env "BULK_BUDGET_S=$REMOTE_BUDGET_S" \
    --env "SDEDIT_STRENGTH=$SDEDIT_STRENGTH" \
    --env "ADAPTER_CONDITIONING_SCALE=$ADAPTER_CONDITIONING_SCALE" \
    --env "LORA_ADAPTER_WEIGHTS=$LORA_ADAPTER_WEIGHTS" \
    --env "SDEDIT_IDENTITY_FLOOR=$SDEDIT_IDENTITY_FLOOR" \
    -f work/c1/c1_bulk_pairs_remote.py >"$EXEC_LOG" 2>&1 &
  JOB_PID=$!

  (
    last_non_hb=0
    last_change_ts=$EXEC_START_TS
    last_cu_ts=$EXEC_START_TS
    seen_startup=0
    while kill -0 "$JOB_PID" 2>/dev/null; do
      if (( seen_startup == 0 )); then
        sleep 10
      else
        sleep 60
      fi
      kill -0 "$JOB_PID" 2>/dev/null || break

      now_ts=$(date +%s)

      if grep -Eq "RuntimeError: Connection was lost\.|colab_cli/runtime\.py" "$EXEC_LOG" 2>/dev/null; then
        cur_size=$(stat -c%s "$EXEC_LOG" 2>/dev/null || echo 0)
        sleep 2
        kill -0 "$JOB_PID" 2>/dev/null || break
        after_size=$(stat -c%s "$EXEC_LOG" 2>/dev/null || echo 0)
        if (( after_size == cur_size )) || ! grep -Fq "[c1-remote]" "$EXEC_LOG" 2>/dev/null; then
          echo "connection_lost_hang" >"$KILL_REASON_FILE"
          echo "[bulk-watchdog] colab-cli hung after Connection was lost.; terminating immediately"
          pkill -9 -P "$JOB_PID" 2>/dev/null || true
          kill -9 "$JOB_PID" 2>/dev/null || true
          break
        fi
        now_ts=$(date +%s)
      fi

      if (( seen_startup == 0 )); then
        if grep -Fq "[c1-remote]" "$EXEC_LOG" 2>/dev/null && grep -Fq "[c1-heartbeat]" "$EXEC_LOG" 2>/dev/null; then
          seen_startup=1
          echo "[bulk-watchdog] startup [c1-remote] + [c1-heartbeat] confirmed at $((now_ts - EXEC_START_TS))s"
        elif (( now_ts - EXEC_START_TS >= 180 )); then
          echo "missing_startup_heartbeat_180s" >"$KILL_REASON_FILE"
          echo "[bulk-watchdog] ERROR: missing [c1-remote] + [c1-heartbeat] within 180s of exec start; terminating"
          pkill -9 -P "$JOB_PID" 2>/dev/null || true
          kill -9 "$JOB_PID" 2>/dev/null || true
          break
        fi
      fi

      non_hb_lines=$(grep -cv '^\[c1-heartbeat\]' "$EXEC_LOG" 2>/dev/null || true)
      non_hb_lines="${non_hb_lines:-0}"
      if (( non_hb_lines > last_non_hb )); then
        last_non_hb=$non_hb_lines
        last_change_ts=$now_ts
      elif (( now_ts - last_change_ts >= 360 )); then
        echo "stall_360s_no_progress" >"$KILL_REASON_FILE"
        echo "[bulk-watchdog] remote exec stalled (>=360s without non-heartbeat progress); terminating"
        pkill -9 -P "$JOB_PID" 2>/dev/null || true
        kill -9 "$JOB_PID" 2>/dev/null || true
        break
      fi

      if (( now_ts - last_cu_ts >= 180 )); then
        last_cu_ts=$now_ts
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
stop = 1 if (run_s >= run_cap - 0.30 or cum_s >= c1_cap - 0.30) else 0
print(
    f"enforcing {decision} | RUN_SPENT={run_s:.2f}/{run_cap:.2f} "
    f"CUM_SPENT={cum_s:.2f}/{c1_cap:.2f} HEADROOM={headroom:.2f} CUR={cur:.2f} STOP={stop}"
)
PY
)
          echo "[bulk-watchdog] $hit"
          if grep -q "STOP=1" <<<"$hit"; then
            echo "cu_cap_reached" >"$KILL_REASON_FILE"
            echo "[bulk-watchdog] CU threshold reached; terminating remote exec for download & cleanup"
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
    kill_reason=$(cat "$KILL_REASON_FILE")
    echo "[bulk] watchdog_kill_reason=$kill_reason"
    JOB_RC=1
    if [[ "$kill_reason" == "connection_lost_hang" && "$exec_attempt" -lt 2 ]] \
      && grep -Fq "os.makedirs('/content'" "$EXEC_LOG" 2>/dev/null \
      && ! grep -Fq "[c1-remote]" "$EXEC_LOG" 2>/dev/null; then
      echo "[bulk] main exec hit preamble Connection was lost. before [c1-remote]; retrying on staged VM in 5s (attempt 2/2)..."
      sleep 5
      continue
    fi
  fi
  break
done
echo "[bulk] $(date -u +%Y-%m-%dT%H:%M:%SZ) remote job exited with code=$JOB_RC"

echo "[bulk] downloading report.json before cleanup..."
mkdir -p "$ARTIFACTS"
if ! download_safe /content/m6/c1/report.json "$ARTIFACTS/report.json"; then
  JOB_RC=1
fi

REPORT_STATUS=""
if [[ -f "$ARTIFACTS/report.json" ]]; then
  REPORT_STATUS=$("$PYTHON" - "$ARTIFACTS/report.json" <<'PY'
import json, sys
from pathlib import Path
print(json.loads(Path(sys.argv[1]).read_text()).get("status", ""))
PY
)
  echo "[bulk] report_status=$REPORT_STATUS"
fi

if [[ "$REPORT_STATUS" == "INFRA_ERROR" ]]; then
  "$PYTHON" - "$ARTIFACTS/report.json" <<'PY' || true
import json, sys
from pathlib import Path
report = json.loads(Path(sys.argv[1]).read_text())
print("[bulk] INFRA_ERROR DETECTED — ABORTING:", file=sys.stderr)
for stage in report.get("stages", []):
    if stage.get("status") == "INFRA_ERROR":
        print(f"stage={stage.get('name')} error={stage.get('error')}", file=sys.stderr)
        if stage.get("traceback"):
            print(stage["traceback"], file=sys.stderr)
PY
  JOB_RC=2
elif [[ "$REPORT_STATUS" == "STAGE1_GATE_FAILED" ]]; then
  echo "[bulk] Stage-1 auto-gate FAILED; downloading stage1 tars for inspection..."
  for tar_name in medieval_stage1.tar darkfantasy_stage1.tar; do
    download_chunked_safe "/content/m6/c1/$tar_name" "$ARTIFACTS/$tar_name" || echo "[bulk-dl] WARN: absent $tar_name"
  done
  "$PYTHON" - "$ARTIFACTS/report.json" <<'PY' || true
import json, sys
from pathlib import Path
report = json.loads(Path(sys.argv[1]).read_text())
print(json.dumps(report.get("stage1_gate", {}), indent=2))
PY
  JOB_RC=3
else
  for tar_name in medieval.tar darkfantasy.tar; do
    if download_chunked_safe "/content/m6/c1/$tar_name" "$ARTIFACTS/$tar_name"; then
      if [[ -f "$ARTIFACTS/report.json" ]]; then
        "$PYTHON" - "$ARTIFACTS/report.json" "$ARTIFACTS/$tar_name" "$tar_name" <<'PY' || JOB_RC=1
import hashlib, json, sys
from pathlib import Path
report = json.loads(Path(sys.argv[1]).read_text())
local_p = Path(sys.argv[2])
name = sys.argv[3]
expected = report.get("tar_sha256", {}).get(name)
if expected:
    actual = hashlib.sha256(local_p.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"[bulk-dl] SHA-256 MISMATCH for {name}: expected {expected}, got {actual}")
    print(f"[bulk-dl] SHA-256 VERIFIED {name}: {actual} ({local_p.stat().st_size} B)")
else:
    print(f"[bulk-dl] WARN: no remote SHA-256 recorded for {name} (partial run?)")
PY
      fi
    else
      echo "[bulk-dl] WARN: absent or failed download for $tar_name"
      JOB_RC=1
    fi
  done
fi

echo "[bulk] GPU_USED=$GPU_USED SESSION=$SESSION ARTIFACTS=$ARTIFACTS REPORT_STATUS=$REPORT_STATUS JOB_RC=$JOB_RC"
exit "$JOB_RC"
