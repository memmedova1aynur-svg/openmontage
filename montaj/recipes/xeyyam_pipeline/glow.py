"""Arxa pərdə rəngli işığı (təsdiqlənmiş: firuzə-mavi #1EBED7, güc 0.18). mask.py maskanı yaradır (mask.mp4), sonra bu ffmpeg əmri:
ffmpeg -i BASE.mp4 -i mask.mp4 -loop 1 -i light_cyan.png -filter_complex
 "[1:v]scale=1080:1920:flags=bilinear,gblur=sigma=2,negate,format=gbrp[bm];[2:v]format=gbrp[l];[l][bm]blend=all_mode=multiply[lm];
  [0:v]format=gbrp[b];[b][lm]blend=all_mode=screen:all_opacity=0.18,format=yuv420p[v]" -map "[v]" -map 0:a -shortest -c:v libx264 -crf 14 -c:a copy OUT.mp4
"""
import numpy as np
from PIL import Image
W, H = 1080, 1920
x = np.linspace(0, 1, W)[None, :]; y = np.linspace(0, 1, H)[:, None]
d = np.clip(np.abs(x - 0.5) * 2, 0, 1); s = (0.30 + 0.70 * (d * d * (3 - 2 * d))) * (1 - 0.35 * y)
c = (30, 190, 215)
Image.fromarray(np.stack([s * c[0], s * c[1], s * c[2]], -1).clip(0, 255).astype(np.uint8)).save("light_cyan.png")
