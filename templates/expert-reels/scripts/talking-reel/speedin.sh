#!/bin/bash
# speedin.sh <in.mp4> <out.mp4> <T saniyə> <sürət>: ilk T saniyəni səs tonu dəyişmədən sürətləndirir, qalanı olduğu kimi
# Uzun giriş sualı üçün (müştəri: "giriş çox yavaş gedir") — 1.2x kifayət etdi. T = ilk sual hissələrinin cəmi.
set -e
IN=$1; OUT=$2; T=$3; K=$4
ffmpeg -hide_banner -loglevel error -y -i "$IN" -filter_complex \
"[0:v]trim=0:$T,setpts=(PTS-STARTPTS)/$K[v0];[0:a]atrim=0:$T,asetpts=PTS-STARTPTS,atempo=$K[a0];\
[0:v]trim=start=$T,setpts=PTS-STARTPTS[v1];[0:a]atrim=start=$T,asetpts=PTS-STARTPTS[a1];\
[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" \
-map "[v]" -map "[a]" -r 30 -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p \
-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
-c:a aac -b:a 192k -movflags +faststart "$OUT"
