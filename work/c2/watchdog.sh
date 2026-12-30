# Sourced by run_c2.sh. Exiting here triggers its job and session cleanup trap.
exec_start=$SECONDS
last_progress=$SECONDS
last_size=0
tick=0
while kill -0 "$JOB" 2>/dev/null; do
  sleep 60
  kill -0 "$JOB" 2>/dev/null || break
  tick=$((tick+1))
  if grep -Eq 'RuntimeError: Connection was lost|colab_cli/runtime.py' "$log"; then
    echo "connection_lost_hang"
    if declare -F preamble_disconnect >/dev/null && preamble_disconnect "$log"; then break; fi
    exit 1
  fi
  if ((SECONDS-exec_start >= 180)); then
    grep -Fq '[c2-remote]' "$log" && grep -Fq '[c2-heartbeat]' "$log" || {
      echo "missing startup heartbeat"; exit 1
    }
  fi
  # A healthy timer thread alone cannot prove that training advanced.
  size=$(awk '/\[train\]|\[c2\]/ {s+=length} END {print s+0}' "$log")
  if ((size > last_size)); then last_size=$size; last_progress=$SECONDS; fi
  if ((SECONDS-last_progress >= 360)); then echo "stall_360s"; exit 1; fi
  if ((tick % 3 == 0)); then
    usage=$(bounded 30 usage)
    current=$(balance <<<"$usage")
    echo "[c2-watchdog] A21 balance=$current"
    [[ $current =~ ^[0-9]+([.][0-9]+)?$ ]]
    awk -v s="$START_CU" -v c="$current" -v cap="$allowance" 'BEGIN {exit(s-c>=cap-0.15)}' || {
      echo "cu_cap_reached"; exit 1
    }
  fi
done
