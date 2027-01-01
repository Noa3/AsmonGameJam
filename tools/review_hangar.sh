#!/bin/bash
# Pictures from inside the hangar (scenes/test/HangarReview.tscn) without a window; same lock as review.sh.
# usage: [IMPORT=1] tools/review_hangar.sh out=/abs/dir shots=wide,gate,stands
here="$(cd "$(dirname "$0")/.." && pwd)"
GODOTN="${GODOTN:-$(ls /mnt/Development/GodotEditor/GodotN_*/GodotN_*linux.x86_64 2>/dev/null | tail -1)}"
[ -n "${AEGIS_VK-0x2206}" ] && export VK_LOADER_DEVICE_ID_FILTER="${AEGIS_VK-0x2206}"
exec 9>"$here/game/.review.lock"; flock 9
export DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}"
[ -n "$IMPORT" ] && timeout 300 "$GODOTN" --headless --path "$here/game" --import 2>&1 | grep -E "ERROR|SCRIPT" | grep -v "leaked at exit"
timeout "${TMO:-240}" env -u DISPLAY -u WAYLAND_DISPLAY gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -- \
  "$GODOTN" --display-driver x11 --path "$here/game" res://scenes/test/HangarReview.tscn -- "$@" 2>&1 \
  | grep -E "^SHOT|ERROR|SCRIPT|rror:|   at:" | grep -vE "_free_rids|cleanup|xkbcomp"
