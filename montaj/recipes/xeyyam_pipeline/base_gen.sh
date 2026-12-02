# usage: base_gen.sh L i  (L piece letter, i video number) ; reads M_all.json
L=$1; i=$2
export MONTAJ_DATA_DIR=$HOME/montaj-data MONTAJ_OUT_DIR=$HOME/montaj-data/out
cd /tmp/claude-0/new_xeyyam
M=$(python3 - <<P
import json
M=json.load(open('M_all.json'))['$L']
M=[[m[0],m[1]] for m in M]
M[-1][1]=round(M[-1][1]-0.2,2)
print(json.dumps(M))
P
)
python3 build_gen.py $L "$M" t/${L}2.mp4
python3 mask.py t/${L}2.mp4 mask$L.mp4 2>&1 | grep frames
ffmpeg -y -v error -i t/${L}2.mp4 -i mask$L.mp4 -loop 1 -i light_cyan.png -filter_complex "[1:v]scale=1080:1920:flags=bilinear,gblur=sigma=2,negate,format=gbrp[bm];[2:v]format=gbrp[l];[l][bm]blend=all_mode=multiply[lm];[0:v]format=gbrp[b];[b][lm]blend=all_mode=screen:all_opacity=0.18,format=yuv420p[v]" -map "[v]" -map 0:a -shortest -c:v libx264 -crf 14 -preset fast -c:a copy -r 30 t/${L}2_cyan.mp4
cd /home/user/openmontage
rm -rf /root/montaj-data/projects/xeyyam-t$i
python -m montaj.session new --title "Xəyyam t$i" --file /tmp/claude-0/new_xeyyam/t/${L}2_cyan.mp4 --client "Xəyyam Həsənov" --type 1 --cut keep > /tmp/claude-0/new_xeyyam/new_$i.log 2>&1
python -m montaj.session storyboard --quick xeyyam-t$i > /tmp/claude-0/new_xeyyam/sb_$i.log 2>&1
python3 - <<P
import json
d=json.load(open('/root/montaj-data/projects/xeyyam-t$i/storyboard_draft.json'))
W=[w for c in d['cards'] for w in c['words']]
json.dump(W,open('/tmp/claude-0/new_xeyyam/tw$i.json','w'),ensure_ascii=False)
P
echo FIN > /tmp/claude-0/new_xeyyam/fin_base$i.txt
