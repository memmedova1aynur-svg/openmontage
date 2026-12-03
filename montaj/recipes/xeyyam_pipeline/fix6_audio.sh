export MONTAJ_DATA_DIR=$HOME/montaj-data MONTAJ_OUT_DIR=$HOME/montaj-data/out
cd /tmp/claude-0/new_xeyyam
step() { # $1 = zooms flag (0/1) $2 = outfile tag
  if [ "$1" = "0" ]; then ZOOMS=0 python3 mkplans.py; else python3 mkplans.py; fi
  cd /home/user/openmontage
  python -m montaj.session choose xeyyam-t6 /tmp/claude-0/new_xeyyam/plans/p6.json > /dev/null 2>&1
  python -m montaj.session voice-clean xeyyam-t6 --mode on --atten 100 > /dev/null 2>&1
  cp /tmp/claude-0/new_xeyyam/clean6_good.wav $(ls /root/montaj-data/projects/xeyyam-t6/media/derived/*.clean.wav)
  (cd /tmp/claude-0/new_xeyyam && python3 post.py 6 > post6_$2.log 2>&1)
  python -m montaj.session render xeyyam-t6 > /tmp/claude-0/new_xeyyam/render6_$2.log 2>&1
  R=$(grep -oE "/root/montaj-data/out/xeyyam-t6/xeyyam-t6_r[0-9]+\.mp4" /tmp/claude-0/new_xeyyam/render6_$2.log | head -n 1)
  cp $R /tmp/claude-0/new_xeyyam/v6_$2.mp4
  cd /tmp/claude-0/new_xeyyam
}
step 0 nozoom
step 1 zoom
ffmpeg -y -v error -i v6_zoom.mp4 -i v6_nozoom.mp4 -map 0:v -map 1:a -c copy v6_mux.mp4
python3 overlay_stickers.py v6_mux.mp4 video6_final10.mp4
echo FIN > fin_fix6.txt
