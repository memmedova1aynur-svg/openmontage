#!/usr/bin/env python3
"""Pulsuz, lokal (CPU) realist 3D obyekt şəkilləri: LCM Dreamshaper v7 (6 addım, 512px)
+ rembg (fonu şəffaf edir). Heç bir ödənişli xidmət / kredit / limit yoxdur.
usage: gen3d.py OUTDIR "ad=english subject" ["ad2=subject2" ...]   (SEED env, default 7)
"""
import sys, os, torch
from diffusers import DiffusionPipeline
from rembg import remove, new_session

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
items = [a.split("=", 1) for a in sys.argv[2:]]
seed = int(os.environ.get("SEED", "7"))
torch.set_num_threads(os.cpu_count() or 4)
pipe = DiffusionPipeline.from_pretrained("SimianLuo/LCM_Dreamshaper_v7", torch_dtype=torch.float32,
                                         safety_checker=None, requires_safety_checker=False)
sess = new_session("isnet-general-use")
STYLE = os.environ.get("STYLE", "realistic 3d render, soft warm studio light, rich natural colors and textures, "
                       "cute and friendly for small children, one object only, centered, whole object in frame, "
                       "plain light background")
for name, subj in items:
    img = pipe(f"one {subj}, {STYLE}", num_inference_steps=6, guidance_scale=8.0, width=512, height=512,
               generator=torch.Generator().manual_seed(seed)).images[0]
    img.save(os.path.join(outdir, f"{name}_raw.png"))
    remove(img, session=sess, post_process_mask=True).save(os.path.join(outdir, f"{name}.png"))
    print(name, flush=True)
