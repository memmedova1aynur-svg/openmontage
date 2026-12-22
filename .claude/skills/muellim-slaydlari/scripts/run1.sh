#!/bin/bash
# İstifadə: run1.sh specs/2-3/h06.json  → build + kontakt vərəqi + out/NN-slug.pdf
set -e
S="$1"; D="$(cd "$(dirname "$0")/.." && pwd)"
SP=/tmp/claude-0/s/802780453727/scratchpad; O=$SP/build23; mkdir -p $O $SP/out
slug=$(node -e "console.log(require('$D/$S').slug)"); n=$(node -e "console.log(String(require('$D/$S').n).padStart(2,'0'))")
for i in 1 2; do out=$(bash "$D/scripts/build.sh" "$D/$S" $O 2>&1); echo "$out" | grep -q MISSING || break; done
echo "$out" | grep -E "MISSING|not found" || true
cd $O; rm -f q-*.png; pdftoppm -r 40 -png $slug.pdf q; montage q-*.png -tile 4x3 -geometry +4+4 sheet.png
p=$(basename $S .json); p=${p%%[0-9]*}; case $p in e) pre="Etraf-";; s) pre="Sensor-";; t) pre="Tesviri-";; *) pre="";; esac; f=$SP/out/$pre$n-${slug#*-}.pdf; cp $slug.pdf $f; echo "$f"
