export MONTAJ_DATA_DIR=$HOME/montaj-data MONTAJ_OUT_DIR=$HOME/montaj-data/out XF=0.1
cd /tmp/claude-0/new_xeyyam
cp pausemap7.json pausemap7.keep
bash base_gen.sh G 7 > base7.log 2>&1
cp pausemap7.keep pausemap7.json
python3 - <<'P'
import json,subprocess
cuts=json.load(open('pausemap7.json'))['cuts']
src='/tmp/claude-0/new_xeyyam/t/G2_cyan.mp4'
tend=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src]))
M=[];prev=0.0
for a,b in cuts: M.append([prev,a]); prev=b
M.append([prev,round(tend,3)])
subprocess.run(['python3','build_gen.py','G',json.dumps(M),'/tmp/claude-0/new_xeyyam/t/G3_cyan.mp4',src],check=True)
P
bash rebuild_one.sh G 7 > one7.log 2>&1
cw=$(ls /root/montaj-data/projects/xeyyam-t7/media/derived/*.clean.wav)
python3 declick3.py $cw /tmp/claude-0/new_xeyyam/clean7_dc3.wav 3.5 > dc7.log 2>&1 && cp /tmp/claude-0/new_xeyyam/clean7_dc3.wav $cw
python3 rustle_fix.py 7 0.25 >> dc7.log 2>&1
cd /home/user/openmontage; python -m montaj.session render xeyyam-t7 > /tmp/claude-0/new_xeyyam/render_7.log 2>&1
cd /tmp/claude-0/new_xeyyam
R=$(grep -oE "/root/montaj-data/out/xeyyam-t7/xeyyam-t7_r[0-9]+\.mp4" render_7.log | head -n 1)
ffmpeg -y -v error -i $R -c:v libx264 -profile:v high -level 4.1 -preset slow -crf 23 -maxrate 8M -bufsize 16M -pix_fmt yuv420p -r 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -ar 48000 -movflags +faststart video7_ig.mp4
echo FIN > fin7c.txt
