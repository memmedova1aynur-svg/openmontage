export MONTAJ_DATA_DIR=$HOME/montaj-data MONTAJ_OUT_DIR=$HOME/montaj-data/out XF=0.1
cd /tmp/claude-0/new_xeyyam
# project from G2 again (rebuild_one used G3); recreate quickly
cd /home/user/openmontage
rm -rf /root/montaj-data/projects/xeyyam-t7
python -m montaj.session new --title "Xəyyam t7" --file /tmp/claude-0/new_xeyyam/t/G2_cyan.mp4 --client "Xəyyam Həsənov" --type 1 --cut keep > /dev/null 2>&1
python -m montaj.session storyboard --quick xeyyam-t7 > /dev/null 2>&1
rm -f /tmp/claude-0/new_xeyyam/pausemap7.json
cd /tmp/claude-0/new_xeyyam; python3 mkplans.py
cd /home/user/openmontage
python -m montaj.session choose xeyyam-t7 /tmp/claude-0/new_xeyyam/plans/p7.json > /dev/null 2>&1
python -m montaj.session voice-clean xeyyam-t7 --mode on --atten 100 > /dev/null 2>&1
cd /tmp/claude-0/new_xeyyam
ls /root/montaj-data/projects/xeyyam-t7/media/derived/ > dbg7.txt
TG_MIN=0.55 TG_PE=0.22 TG_PS=0.14 python3 tighten.py G 7 150 > tight7.log 2>&1
bash rebuild_one.sh G 7 > one7.log 2>&1
cw=$(ls /root/montaj-data/projects/xeyyam-t7/media/derived/*.clean.wav)
python3 declick3.py $cw /tmp/claude-0/new_xeyyam/clean7_dc3.wav 3.5 > dc7.log 2>&1 && cp /tmp/claude-0/new_xeyyam/clean7_dc3.wav $cw
cd /home/user/openmontage; python -m montaj.session render xeyyam-t7 > /tmp/claude-0/new_xeyyam/render_7.log 2>&1
echo FIN > /tmp/claude-0/new_xeyyam/fin7b.txt
