#!/bin/bash
# usage: build.sh spec.json outDir   -> outDir/<slug>.pdf  (needs NODE_PATH with pptxgenjs, FLUENT_DIR)
set -e
# self-bootstrap: pptxgenjs + playwright-free; cache under ~/.cache/muellim
CACHE=${MUELLIM_CACHE:-$HOME/.cache/muellim}; mkdir -p "$CACHE"
if [ ! -d "$CACHE/node_modules/pptxgenjs" ]; then (cd "$CACHE" && npm i -s pptxgenjs@3.12.0 >/dev/null 2>&1); fi
export NODE_PATH="$CACHE/node_modules${NODE_PATH:+:$NODE_PATH}"
export FLUENT_DIR=${FLUENT_DIR:-$CACHE/fluent}
SPEC=$(realpath "$1"); OUT=$(realpath "$2"); HERE=$(dirname "$(realpath "$0")")
FL=${FLUENT_DIR:-$HERE/fl}; mkdir -p "$FL" "$OUT"
node "$HERE/icons.js" "$SPEC" | while IFS= read -r name; do
  sn=$(echo "$name" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]+/_/g; s/^_|_$//g'); [ -s "$FL/$sn.png" ] && continue
  enc=$(echo "$name" | sed 's/ /%20/g'); fn=$(echo "$name" | tr 'A-Z' 'a-z' | sed 's/ /_/g')
  base="https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/$enc"
  curl -sf --max-time 20 --retry 3 --retry-all-errors -o "$FL/$sn.png" "$base/3D/${fn}_3d.png" || curl -sf --max-time 20 --retry 3 --retry-all-errors -o "$FL/$sn.png" "$base/Default/3D/${fn}_3d_default.png" || { rm -f "$FL/$sn.png"; echo "icon not found: $name" >&2; }
done
FLUENT_DIR="$FL" node "$HERE/gen.js" "$SPEC" "$OUT"
SLUG=$(node -e "console.log(require('$SPEC').slug)")
cd "$OUT" && zip -dq "$SLUG.pptx" '*/' 2>/dev/null || true
timeout 180 soffice --headless --convert-to pdf "$SLUG.pptx" >/dev/null 2>&1
echo "$OUT/$SLUG.pdf"
