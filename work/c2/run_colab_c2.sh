#!/usr/bin/env bash
# Run inside a staged Colab checkout. This launcher never provisions a session.
set -euo pipefail
cd "$(dirname "$0")/../.."
python="${C2_PYTHON:-python3}"
if [[ -z "${C2_PYTHON:-}" && -x .venv/bin/python ]]; then python=.venv/bin/python; fi
mode="${1:---dry-run}"
case "$mode" in
  --execute) flags=(--execute) ;;
  --dry-run) flags=(); export CUDA_VISIBLE_DEVICES="" ;;
  *) echo "Usage: $0 [--dry-run|--execute] [pairs.tar | medieval.tar darkfantasy.tar]" >&2; exit 2 ;;
esac
if (( $# )); then shift; fi
if (( ! $# )); then
  if [[ -f work/c1/pairs.tar ]]; then
    set -- work/c1/pairs.tar
  else
    set -- work/c1/medieval.tar work/c1/darkfantasy.tar
  fi
fi
for archive in "$@"; do
  if [[ ! -s "$archive" ]]; then echo "[C2] WAITING_FOR_C1 $archive" >&2; exit 2; fi
done
output="${C2_OUTPUT:-work/c2/run-$(date -u +%Y%m%d-%H%M%S)}"
if [[ "$mode" == --dry-run && -z "${C2_OUTPUT:-}" ]]; then
  scratch=$(mktemp -d)
  trap 'rm -rf "$scratch"' EXIT
  output="$scratch/check"
fi
"$python" -u -m ml.c2_job --output "$output" "${flags[@]}" "$@"
