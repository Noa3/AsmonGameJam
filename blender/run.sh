#!/bin/sh
# Run a builder script headless with the system Blender, isolated from foreign Python paths.
# usage: blender/run.sh blender/mechs/build_klinge.py [-- args]
here="$(cd "$(dirname "$0")" && pwd)"
script="$1"; shift
[ "$1" = "--" ] && shift
exec env -u VIRTUAL_ENV -u PYTHONPATH -u PYTHONHOME AEGIS_LIB="$here/lib" \
  PATH=/usr/local/bin:/usr/bin:/bin \
  blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python-expr "import sys; sys.path.insert(0, '$here/lib')" -P "$script" -- "$@"
