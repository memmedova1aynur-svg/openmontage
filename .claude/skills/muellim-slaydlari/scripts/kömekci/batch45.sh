#!/bin/bash
K=/home/user/openmontage/.claude/skills/muellim-slaydlari; SP=/tmp/claude-0/s/802780453727/scratchpad
export HOME=$SP/home-$SEC; mkdir -p $HOME; export FLUENT_DIR=$SP/fl45; O=$SP/b45-$SEC; mkdir -p $O $SP/out45-$SEC $SP/sheets45-$SEC; cd $K
for c in "$@"; do
  t=$(date +%s); S=specs/4-5/$c.json
  slug=$(node -e "console.log(require('$K/$S').slug)"); n=$(node -e "console.log(String(require('$K/$S').n).padStart(2,'0'))")
  out=$(timeout 300 bash scripts/build.sh $K/$S $O 2>&1)
  if [ -s $O/$slug.pdf ] && [ $O/$slug.pdf -nt $SP/fl45 ]; then
    cp $O/$slug.pdf $SP/out45-$SEC/$n-${slug#*-}.pdf
    (cd $O; rm -f q-*.png; pdftoppm -r 40 -png $slug.pdf q; montage q-*.png -tile 4x3 -geometry +4+4 $SP/sheets45-$SEC/$c.png)
    echo "OK $c $(( $(date +%s)-t ))s $(du -h $SP/out45-$SEC/$n-${slug#*-}.pdf|cut -f1) $(echo "$out"|grep -c MISSING)"
  else echo "FAIL $c: $(echo "$out"|tail -2)"; fi
done
echo DONE
