# usage: fin_vid.sh i
i=$1
export MONTAJ_DATA_DIR=$HOME/montaj-data MONTAJ_OUT_DIR=$HOME/montaj-data/out
cd /home/user/openmontage
python -m montaj.session choose xeyyam-t$i /tmp/claude-0/new_xeyyam/plans/p$i.json 2>&1 | tee /tmp/claude-0/new_xeyyam/choose_$i.log | grep -E "plan tətb|Error"
(cd /tmp/claude-0/new_xeyyam && python3 post.py $i > post_$i.log 2>&1)
[ $i -ge 4 ] && python -m montaj.session voice-clean xeyyam-t$i --mode on 2>&1 | grep -E 'təmiz|süd|qur'
python -m montaj.session render xeyyam-t$i > /tmp/claude-0/new_xeyyam/render_$i.log 2>&1
grep -E "çıxış|/xeyyam-t${i}_r" /tmp/claude-0/new_xeyyam/render_$i.log
