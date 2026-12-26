#!/bin/bash
# Plays the seven nights in parallel, each in its own process with its own test save slot.
# usage: tests/run_nights.sh [extra args]   (logs go to $OUT, default /tmp/vigil_tests)
G="${GODOT:-godot}"
OUT="${OUT:-/tmp/vigil_tests}"; mkdir -p "$OUT"
cd "$(dirname "$0")/.."
for n in ${NIGHTS:-1 2 3 4 5 6 7}; do
  timeout ${LIMIT:-58} "$G" --headless --path . ${SCENE:-res://tests/autoplay.tscn} -- --test --slot=n$n$TAG --night=$n "$@" > "$OUT/n$n$TAG.log" 2>&1 &
done
wait
for n in ${NIGHTS:-1 2 3 4 5 6 7}; do
  echo "=== night $n: $(grep -h '^RESULT' "$OUT/n$n$TAG.log" || echo 'RESULT NONE (killed or crashed)')"
  grep -hE "^NIGHT|^EVENTS|PROBLEM|^ENDING" "$OUT/n$n$TAG.log" | cut -c1-420
  grep -hE "SCRIPT ERROR|^ERROR|USER ERROR" "$OUT/n$n$TAG.log" | sort | uniq -c | sort -rn | head -${ERRS:-6} | cut -c1-260
done
