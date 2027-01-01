#!/bin/bash
# Pictures of models in GodotN without a window on the desktop (gamescope, RTX 3080).
# usage: tools/review.sh out=/abs/dir mech=klinge views=q,back rarity=1 | files=res://...
#   GODOTN=/path/to/GodotN  AEGIS_VK=0x2206 (Vulkan device id, empty = default card)
here="$(cd "$(dirname "$0")/.." && pwd)"
GODOTN="${GODOTN:-$(ls /mnt/Development/GodotEditor/GodotN_*/GodotN_*linux.x86_64 2>/dev/null | tail -1)}"
[ -n "${AEGIS_VK-0x2206}" ] && export VK_LOADER_DEVICE_ID_FILTER="${AEGIS_VK-0x2206}"
# one engine run at a time: parallel imports would damage the shared cache in game/.godot
exec 9>"$here/game/.review.lock"; flock 9
export DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}"
[ -n "$IMPORT" ] && timeout 300 "$GODOTN" --headless --path "$here/game" --import 2>&1 | grep -E "ERROR|SCRIPT" | grep -v "leaked at exit"
timeout "${TMO:-240}" env -u DISPLAY -u WAYLAND_DISPLAY gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -- \
  "$GODOTN" --display-driver x11 --path "$here/game" res://scenes/test/ModelReview.tscn -- "$@" 2>&1 \
  | grep -E "^SHOT|ERROR|SCRIPT|rror:|   at:" | grep -vE "_free_rids|cleanup|xkbcomp"
