#!/bin/bash
# Exports the game as a pack and runs only this pack, outside the project and with an empty user folder:
# proves that the generated textures also work in a shipped game. Needs a GPU and gamescope.
# usage: tools/check_export.sh [preset] [/abs/dir for picture and log]
# Uses the GodotN editor binary as player; it does not replace a test with the real export template.
here="$(cd "$(dirname "$0")/.." && pwd)"
GODOTN="${GODOTN:-$(ls /mnt/Development/GodotEditor/GodotN_*/GodotN_*linux.x86_64 2>/dev/null | tail -1)}"
out="${2:-$(mktemp -d)}"; mkdir -p "$out"
[ -n "${AEGIS_VK-0x2206}" ] && export VK_LOADER_DEVICE_ID_FILTER="${AEGIS_VK-0x2206}"
export DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}"
want=$(ls "$here"/game/assets/textures/recipes/*.tres | wc -l)
exec 9>"$here/game/.review.lock"; flock 9
timeout 600 "$GODOTN" --headless --path "$here/game" --export-pack "${1:-Linux}" "$out/check.pck" >"$out/export.log" 2>&1
grep "^NoaTextures:" "$out/export.log"
home="$(mktemp -d)"
cd "$out" && XDG_DATA_HOME="$home" timeout "${TMO:-240}" env -u DISPLAY -u WAYLAND_DISPLAY gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -- \
  "$GODOTN" --display-driver x11 --main-pack "$out/check.pck" res://scenes/test/ModelReview.tscn -- \
  out="$out" name=export views=q files=res://assets/models/items/chest.glb >"$out/run.log" 2>&1
made=$(find "$home" -path "*noa_texture_cache/*" -name "*.res" | wc -l)
rm -rf "$home" "$out/check.pck"
grep "^SurfaceLibrary:" "$out/run.log"
if ! grep -q "^SurfaceLibrary:" "$out/run.log" || grep -qE "shader error|gave no textures|recipe is empty" "$out/run.log"; then
  echo "FAIL  textures are missing in the exported game, see $out"; exit 1
fi
[ "$made" -ge "$want" ] || { echo "FAIL  $made of $want recipes rendered, see $out"; exit 1; }
echo "ok    $made of $want recipes rendered from the exported pack, picture in $out"
