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
REPO="$CACHE/repo"
[ -d "$REPO/.git" ] || timeout 120 git clone -q --filter=blob:none --no-checkout https://github.com/microsoft/fluentui-emoji.git "$REPO" 2>/dev/null || true
node "$HERE/icons.js" "$SPEC" | while IFS= read -r name; do
  sn=$(echo "$name" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]+/_/g; s/^_|_$//g'); [ -s "$FL/$sn.png" ] && continue
  # 1) git (sürətli, limitsiz) 2) jsdelivr ehtiyat
  p=$(cd "$REPO" 2>/dev/null && git ls-tree -r --name-only HEAD "assets/$name" | grep -m1 -E "/3D/[^/]*_3d(_default)?\.png$")
  [ -n "$p" ] && (cd "$REPO" && timeout 40 git show "HEAD:$p" > "$FL/$sn.png") 2>/dev/null
  [ -s "$FL/$sn.png" ] && continue
  enc=$(echo "$name" | sed 's/ /%20/g'); fn=$(echo "$name" | tr 'A-Z' 'a-z' | sed 's/ /_/g')
  base="https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/$enc"
  curl -sf --max-time 12 -o "$FL/$sn.png" "$base/3D/${fn}_3d.png" || curl -sf --max-time 12 -o "$FL/$sn.png" "$base/Default/3D/${fn}_3d_default.png" || { rm -f "$FL/$sn.png"; echo "icon not found: $name" >&2; }
done
# HD=1 → ikonlar pulsuz lokal Real-ESRGAN ilə itiləşdirilir (scripts/upscale.py, keşlənir)
if [ "${HD:-0}" = 1 ]; then
  M="$CACHE/models/realesr-general-x4v3.pth"
  [ -s "$M" ] || { mkdir -p "$CACHE/models"; curl -sfL --max-time 180 -o "$M" https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth || rm -f "$M"; }
  HDD="$FL-hd"; mkdir -p "$HDD/src"
  node "$HERE/icons.js" "$SPEC" | while IFS= read -r name; do
    sn=$(echo "$name" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]+/_/g; s/^_|_$//g')
    [ -s "$HDD/$sn.png" ] || { [ -s "$FL/$sn.png" ] && ln -sf "$FL/$sn.png" "$HDD/src/$sn.png"; }
  done
  [ -s "$M" ] && python3 "$HERE/upscale.py" "$HDD/src" "$HDD" "$M" >/dev/null && rm -f "$HDD/src/"*.png && FL="$HDD"
fi
FLUENT_DIR="$FL" node "$HERE/gen.js" "$SPEC" "$OUT"
SLUG=$(node -e "console.log(require('$SPEC').slug)")
cd "$OUT" && zip -dq "$SLUG.pptx" '*/' 2>/dev/null || true
timeout 180 soffice --headless --convert-to pdf "$SLUG.pptx" >/dev/null 2>&1
echo "$OUT/$SLUG.pdf"
