# Sourced by run_c2.sh. Retry once only when the CLI failed in its own preamble.
disconnected() {
  grep -Eq 'RuntimeError: Connection was lost\.|colab_cli/runtime\.py' "$1"
}

preamble_disconnect() {
  disconnected "$1" && grep -Fq "os.makedirs('/content'" "$1" &&
    ! grep -Eq '\[stage\]|\[c2-remote\]|\[c2-heartbeat\]|\[c2\]|\[train\]|reassembled [0-9]+ parts|M6 archives staged' "$1"
}

exec_stage_safe() {
  local label=$1 rpc=$2 script=$3 marker=$4
  shift 4
  local attempt rc log limit
  for attempt in 1 2; do
    log="$OUT/$label-$attempt.log"
    limit=$((deadline - SECONDS - 300))
    ((limit > 0)) || { echo "No C2 budget left for $label"; return 1; }
    if ((rpc > 0 && limit > rpc + 30)); then limit=$((rpc+30)); fi
    echo "[c2] $label attempt $attempt/2 timeout=${limit}s"
    setsid timeout -k 5 "$limit" colab exec -s "$SESSION" --timeout "$rpc" "$@" -f "$script" >"$log" 2>&1 &
    JOB=$!
    if [[ $label == train ]]; then
      tail -n +1 -F "$log" &
      TAIL=$!
      source work/c2/watchdog.sh
      kill "$TAIL" 2>/dev/null || true
      wait "$TAIL" 2>/dev/null || true
      TAIL=""
    else
      while kill -0 "$JOB" 2>/dev/null; do
        sleep 5
        disconnected "$log" && break
      done
    fi
    if disconnected "$log"; then kill -KILL -- "-$JOB" 2>/dev/null || true; fi
    rc=0
    wait "$JOB" || rc=$?
    JOB=""
    if [[ $label != train ]]; then cat "$log"; fi
    if ((rc == 0)) && grep -Fq "$marker" "$log" && ! disconnected "$log"; then return 0; fi
    if ((attempt == 2)) || ! preamble_disconnect "$log"; then
      echo "C2 $label failed (rc=$rc), refusing retry"
      return 1
    fi
    echo "C2 $label disconnected in CLI preamble, retrying in 5s"
    sleep 5
  done
}
