#!/usr/bin/env bash
# Grid Studio quraşdırması: Blender (bpy), şriftlər. Təkrar işə salmaq təhlükəsizdir. Hamısı pulsuzdur.
set -euo pipefail
C="${GRID_STUDIO_CACHE:-$HOME/.cache/grid-studio}"; mkdir -p "$C/fonts"; cd "$C"
if ! venv/bin/python -c 'import bpy' 2>/dev/null; then
  python3.13 -m venv venv && venv/bin/pip install -q --disable-pip-version-check bpy==5.3.1 fonttools brotli
fi
for p in noto-serif-display playfair-display mulish dm-sans square-peg poppins; do
  if [ ! -d "fonts/$p" ]; then
    t=$(mktemp -d); (cd "$t" && npm pack "@fontsource/$p" --silent >/dev/null && tar xzf ./*.tgz)
    mv "$t/package" "fonts/$p"; rm -rf "$t"
  fi
done
venv/bin/python -c 'import fontTools, brotli' 2>/dev/null || venv/bin/pip install -q --disable-pip-version-check fonttools brotli
venv/bin/python - <<'P'
from fontTools.ttLib import TTFont
for a, b in (("playfair-display/files/playfair-display-latin-600-normal", "pf"), ("dm-sans/files/dm-sans-latin-500-normal", "dm"), ("square-peg/files/square-peg-latin-400-normal", "hand")):
    f = TTFont(f"fonts/{a}.woff2"); f.flavor = None; f.save(f"fonts/{b}.ttf")
P
echo "grid-studio hazırdır: $C"
