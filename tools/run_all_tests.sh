#!/usr/bin/env bash
# Runs every headless test script with GodotN and prints one line per script.
# Usage: tools/run_all_tests.sh [path-to-godotn]   (default: newest GodotN in /mnt/Development/GodotEditor)
set -u
cd "$(dirname "$0")/../game"
G="${1:-$(ls -d /mnt/Development/GodotEditor/GodotN_*/GodotN_*linux.x86_64 | sort | tail -1)}"
"$G" --headless --path . --import >/dev/null 2>&1
fail=0
for t in tests/run_*.gd tests/mission01_tests.gd; do
	[ -f "$t" ] || continue
	out=$(timeout 240 "$G" --headless --path . -s "$t" 2>&1)
	if echo "$out" | grep -qE '^FAIL  |SCRIPT ERROR|[1-9][0-9]* failure|FAILURES: [1-9]'; then
		echo "FAIL  $t"; echo "$out" | grep -E '^FAIL  |SCRIPT ERROR' | head -5; fail=1
	else
		echo "ok    $t"
	fi
done
exit $fail
