#!/bin/bash
# Runs the test groups side by side.
cd "$(dirname "$0")" || exit 1
fail=0; pids=()
for c in Catalog Fitting Driver Scanning Web ThroughCups; do
  python3 -W error::ResourceWarning -m unittest test_app.$c > "/tmp/label-test-$c.log" 2>&1 & pids+=("$!:$c")
done
for p in "${pids[@]}"; do
  if wait "${p%%:*}"; then echo "ok    ${p##*:}: $(grep -E '^Ran|skipped' "/tmp/label-test-${p##*:}.log" | tr '\n' ' ')"; else echo "FAIL  ${p##*:}"; tail -25 "/tmp/label-test-${p##*:}.log"; fail=1; fi
done
exit $fail
