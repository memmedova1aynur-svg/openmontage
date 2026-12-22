#!/usr/bin/env python3
"""Fluent 3D ikonlarını (256px) pulsuz, lokal Real-ESRGAN x4 ilə 1024px-ə qədər itiləşdirir.
Heç bir ödənişli xidmət / kredit istifadə etmir; CPU-da işləyir. Nəticə keşlənir.
usage: upscale.py SRC_DIR DST_DIR [MODEL.pth]
"""
import sys, os, glob
import numpy as np, torch
from PIL import Image
import torch.nn as nn, torch.nn.functional as F


# Real-ESRGAN RRDBNet (x4plus) — əlavə kitabxanasız, yalnız torch
class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        s.conv1 = nn.Conv2d(nf, gc, 3, 1, 1); s.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1)
        s.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1); s.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1)
        s.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)
    def forward(s, x):
        x1 = s.l(s.conv1(x)); x2 = s.l(s.conv2(torch.cat((x, x1), 1)))
        x3 = s.l(s.conv3(torch.cat((x, x1, x2), 1))); x4 = s.l(s.conv4(torch.cat((x, x1, x2, x3), 1)))
        return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * 0.2 + x

class RRDB(nn.Module):
    def __init__(s, nf=64):
        super().__init__(); s.rdb1, s.rdb2, s.rdb3 = RDB(nf), RDB(nf), RDB(nf)
    def forward(s, x):
        return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x

class RRDBNet(nn.Module):
    def __init__(s, nf=64, nb=23):
        super().__init__()
        s.conv_first = nn.Conv2d(3, nf, 3, 1, 1); s.body = nn.Sequential(*[RRDB(nf) for _ in range(nb)])
        s.conv_body = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_last = nn.Conv2d(nf, 3, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)
    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = s.l(s.conv_up1(F.interpolate(f, scale_factor=2, mode="nearest")))
        f = s.l(s.conv_up2(F.interpolate(f, scale_factor=2, mode="nearest")))
        return s.conv_last(s.l(s.conv_hr(f)))

class SRVGG(nn.Module):  # realesr-general-x4v3 — ~10x sürətli
    def __init__(s, nf=64, nc=32, up=4):
        super().__init__(); s.up = up
        b = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]
        for _ in range(nc):
            b += [nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]
        b += [nn.Conv2d(nf, 3 * up * up, 3, 1, 1)]
        s.body = nn.ModuleList(b); s.ps = nn.PixelShuffle(up)
    def forward(s, x):
        o = x
        for m in s.body:
            o = m(o)
        return s.ps(o) + F.interpolate(x, scale_factor=s.up, mode="nearest")

src, dst = sys.argv[1], sys.argv[2]
mp = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~/.cache/muellim/models/realesr-general-x4v3.pth")
SIZE = int(os.environ.get("UPSCALE_SIZE", "512"))
os.makedirs(dst, exist_ok=True)
todo = [f for f in sorted(glob.glob(os.path.join(src, "*.png")))
        if not os.path.exists(os.path.join(dst, os.path.basename(f)))]
if not todo:
    sys.exit(0)
torch.set_num_threads(os.cpu_count() or 4)
sd = torch.load(mp, map_location="cpu", weights_only=True)
sd = sd.get("params_ema", sd.get("params", sd))
model = SRVGG() if "body.0.weight" in sd else RRDBNet()
model.load_state_dict(sd)
model.eval()

def run(rgb):  # HxWx3 uint8 -> 4H x 4W x3 uint8
    t = torch.from_numpy(rgb).permute(2, 0, 1)[None].float() / 255
    with torch.inference_mode():
        o = model(t)[0].clamp(0, 1).permute(1, 2, 0).numpy()
    return (o * 255 + 0.5).astype(np.uint8)

for f in todo:
    im = Image.open(f).convert("RGBA")
    a = np.array(im)
    alpha = a[..., 3:4].astype(np.float32) / 255
    # şəffaf hissələri ağ fona qoyuruq ki, kənarlarda qara halo olmasın
    rgb = (a[..., :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)
    up_rgb = run(rgb)
    up_a = run(np.repeat(a[..., 3:4], 3, axis=2))[..., :1]
    # rəngi alfadan "geri" ayırırıq (un-premultiply ağ fondan)
    af = up_a.astype(np.float32) / 255
    col = np.where(af > 0.02, (up_rgb.astype(np.float32) - 255 * (1 - af)) / np.maximum(af, 0.02), 255)
    out = np.concatenate([col.clip(0, 255).astype(np.uint8), up_a], axis=2)
    img = Image.fromarray(out, "RGBA")
    if SIZE and img.width > SIZE:  # telefon üçün PDF yüngül qalsın
        img = img.resize((SIZE, SIZE), Image.LANCZOS)
    img.save(os.path.join(dst, os.path.basename(f)), optimize=True)
    print("up", os.path.basename(f), flush=True)
