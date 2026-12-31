#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/../.."
PYTHON="$PWD/.venv/bin/python"
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export C2_VARIANT="${C2_VARIANT:-regression}"
[[ $C2_VARIANT == regression || $C2_VARIANT == classification ]] || { echo "invalid C2 variant"; exit 2; }
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT

pack_inputs() {
  digest=$(sha256sum "$STAGE/pairs.tar" | cut -d' ' -f1)
  printf '{"phase":"C2","pairs_sha256":"%s","variant":"%s"}\n' "$digest" "$C2_VARIANT" >"$STAGE/config.json"
  tar -C "$STAGE" -cf "$STAGE/inputs.tar" config.json pairs.tar
}

if [[ $# -eq 0 || ( $# -eq 1 && "$1" == --dry-run ) ]]; then
  "$PYTHON" -m work.c2.run_c2_remote --dry-run "$STAGE"
  "$PYTHON" -m ml.recalibrate_palette "$STAGE/report.json"
  mv "$STAGE/synthetic.tar" "$STAGE/pairs.tar"
  pack_inputs
  "$PYTHON" - "$STAGE" "$digest" <<'PYTHON'
import sys
from pathlib import Path
from ml.stage_colab import extract_data
from work.c2.run_c2_remote import verify_inputs
root = Path(sys.argv[1])
extract_data(str(root / "inputs.tar"), str(root / "m6"))
verify_inputs(root / "m6/pairs.tar", sys.argv[2])
PYTHON
  echo "[c2] CPU rehearsal passed. Synthetic artifacts discarded on exit."
  exit 0
fi
if [[ $# -ne 3 || "$1" != --execute ]]; then
  echo "usage: $0 --dry-run | --execute medieval.tar darkfantasy.tar" >&2
  exit 2
fi
: "${EXPECTED_CU:?Set EXPECTED_CU to the verified balance at launch}"
SKIP_L4="${SKIP_L4:-1}"
[[ $SKIP_L4 == 0 || $SKIP_L4 == 1 ]] || { echo "invalid SKIP_L4"; exit 2; }
RUN_CU_CAP="${RUN_CU_CAP:-3.00}"
C2_CAP=5.00 # A21, verified by B43
baseline_file=work/c2/artifacts/first-balance.txt
C2_BASELINE_CU=$EXPECTED_CU
if [[ -f $baseline_file ]]; then C2_BASELINE_CU=$(cat "$baseline_file"); fi
SESSION="pixel16-c2-$(date -u +%Y%m%d-%H%M%S)"
OUT="$PWD/work/c2/artifacts/$SESSION"
mkdir -p "$OUT"
exec > >(tee "$OUT/session.log") 2>&1
COMMIT=$(git rev-parse HEAD)
git archive "$COMMIT" ml engine assets/palettes work/c1/reassemble.py work/c1/c1_config.json work/c2/run_c2_remote.py work/c2/inventory.py work/c2/exec_stage.sh work/c2/watchdog.sh >"$STAGE/pixel16-source.tar"
mkdir "$STAGE/project"
tar -xf "$STAGE/pixel16-source.tar" -C "$STAGE/project"
first=$(realpath "$2")
second=$(realpath "$3")
export C1_INPUT_ROOT="$PWD/work/prod"
CUDA_VISIBLE_DEVICES="" LIBGL_ALWAYS_SOFTWARE=1 "$PYTHON" -m ml.pair_canary --manifest work/prod/sources.jsonl
(
  cd "$STAGE/project"
  "$PYTHON" -m ml.preflight --config work/c1/c1_config.json
  "$PYTHON" -m ml.c2_pairs "$first" "$second" --output "$STAGE/pairs.tar"
  if [[ $C2_VARIANT == classification ]]; then
    OMP_NUM_THREADS=3 "$PYTHON" -m ml.c2_canary "$STAGE/pairs.tar"
  fi
)
tar -xOf "$STAGE/pairs.tar" pairs.jsonl >"$OUT/lineage.jsonl"
pack_inputs
split -b 25m -d -a 4 "$STAGE/inputs.tar" "$STAGE/m6-part-"

balance() { awk '/Current balance:/ {print $3; exit}'; }
idle() { grep -Fq "No active sessions found on server."; }
sessions=$(timeout 45 colab sessions)
echo "$sessions"
idle <<<"$sessions" || { echo "Existing session or unknown state. Stop and ask."; exit 1; }
usage=$(timeout 45 colab usage)
echo "$usage"
START_CU=$(balance <<<"$usage")
[[ $(awk '/Active assignments:/ {print $3; exit}' <<<"$usage") == 0 ]]
allowance=$("$PYTHON" - "$START_CU" "$EXPECTED_CU" "$C2_BASELINE_CU" "$C2_CAP" "$RUN_CU_CAP" <<'PY'
import math, sys
start, expected, baseline, cap, run_cap = map(float, sys.argv[1:])
if not all(math.isfinite(x) for x in [start, expected, baseline, run_cap]) or abs(start-expected) > 0.25:
    raise SystemExit("unexpected balance drift or invalid CU input")
remaining = min(run_cap, cap - max(0, baseline-start), 40 - max(0, 187.08-start), start)
if expected > baseline + 0.25 or remaining <= 0.15:
    raise SystemExit("invalid C2 baseline or exhausted A21 budget")
print(remaining)
PY
)
echo "[c2] A21 cap=$C2_CAP run_cap=$RUN_CU_CAP baseline=$C2_BASELINE_CU remaining=$allowance session=$SESSION commit=$COMMIT"
JOB=""
TAIL=""
cleanup() {
  local rc=$?
  trap - EXIT INT TERM
  set +e
  if [[ -n "$JOB" ]]; then
    kill -KILL -- "-$JOB" 2>/dev/null
    wait "$JOB" 2>/dev/null
  fi
  if [[ -n "$TAIL" ]]; then kill "$TAIL" 2>/dev/null; fi
  timeout -k 5 60 colab stop -s "$SESSION" || rc=1
  sessions=$(timeout 45 colab sessions) || rc=1
  echo "$sessions"
  idle <<<"$sessions" || rc=1
  usage=$(timeout 45 colab usage) || rc=1
  echo "$usage"
  [[ $(awk '/Active assignments:/ {print $3; exit}' <<<"$usage") == 0 ]] || rc=1
  end=$(balance <<<"$usage")
  if [[ -n "$end" ]]; then
    awk -v s="$START_CU" -v e="$end" -v cap="$allowance" 'BEGIN {printf "[c2] delta=%.2f CU\n", s-e; exit(s-e>cap)}' || rc=1
  else
    rc=1
  fi
  rm -rf -- "$STAGE"
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if [[ ! -f $baseline_file ]]; then (set -C; echo "$START_CU" > "$baseline_file"); fi
start=$SECONDS
gpu=T4
if [[ $SKIP_L4 == 0 ]]; then
  if result=$(timeout -k 5 240 colab new --gpu L4 -s "$SESSION" 2>&1); then
    gpu=L4
  else
    echo "$result"
    grep -wq 503 <<<"$result" || exit 1
  fi
fi
if [[ $gpu == T4 ]]; then
  timeout -k 5 240 colab new --gpu T4 --high-mem -s "$SESSION"
fi
usage=$(timeout 30 colab usage)
echo "$usage"
rate=$(awk '/Usage rate:/ {sub(/\/hr/, "", $3); print $3; exit}' <<<"$usage")
# Include allocation, staging and downloads. Leave 120 seconds to stop the VM.
[[ $rate =~ ^[0-9]+([.][0-9]+)?$ ]]
seconds=$(awk -v r="$rate" -v c="$allowance" 'BEGIN {if (r<=0) exit 1; print int(3600*c/r)-120}')
deadline=$((start + seconds))
bounded() {
  local limit=$1 remaining=$((deadline-SECONDS))
  shift
  ((remaining > 0)) || { echo "A21 deadline exhausted"; return 1; }
  if ((limit > remaining)); then limit=$remaining; fi
  timeout -k 5 "$limit" colab "$@"
}
cd "$STAGE/project"
bounded 180 upload -s "$SESSION" "$STAGE/pixel16-source.tar" /content/pixel16-source.tar
for part in "$STAGE"/m6-part-*; do
  bounded 180 upload -s "$SESSION" "$part" "/content/${part##*/}"
done
source work/c2/exec_stage.sh
exec_stage_safe reassemble 180 work/c1/reassemble.py 'reassembled '
exec_stage_safe stage_colab 180 ml/stage_colab.py 'M6 archives staged'
bounded 360 install -s "$SESSION" -r ml/requirements-colab.txt
exec_stage_safe train 0 work/c2/run_c2_remote.py '[c2] finished' \
  --env "C2_SESSION=$SESSION" --env "C2_HARDWARE=$gpu" --env "C2_COMMIT=$COMMIT" \
  --env "C2_PAIRS_SHA=$digest"

result="$OUT/result"
mkdir -p "$result"
bounded 90 download -s "$SESSION" /content/c2/report.json "$result/report.json"
"$PYTHON" -m work.c2.inventory "$result" "$COMMIT" "$digest" >"$STAGE/downloads"
while IFS= read -r name; do
  mkdir -p "$(dirname "$result/$name")"
  bounded 180 download -s "$SESSION" "/content/c2/$name" "$result/$name"
done <"$STAGE/downloads"
"$PYTHON" -m work.c2.inventory "$result" "$COMMIT" "$digest" --verify
"$PYTHON" -m ml.recalibrate_palette "$result/report.json"
