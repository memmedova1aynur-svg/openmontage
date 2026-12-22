#!/usr/bin/env python3
"""Pulsuz, lokal (CPU) SDXL + LCM-LoRA (4-6 addım) — uşaq kitabı üslubunda cizgi şəkillər + rembg fon silmə.
Lisenziya: SDXL base 1.0 = CreativeML OpenRAIL++-M (kommersiya istifadəsinə icazə var). Ödəniş/limit yoxdur.
usage: gen_xl.py OUTDIR "ad=subject" ...   env: SEED (default 7), SIZE (default 768), STEPS (default 6)
"""
import sys, os, torch
from diffusers import StableDiffusionXLPipeline, LCMScheduler, EulerDiscreteScheduler
from rembg import remove, new_session
outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
items = [a.split("=", 1) for a in sys.argv[2:]]
seed = int(os.environ.get("SEED", "7")); size = int(os.environ.get("SIZE", "768")); steps = int(os.environ.get("STEPS", "6"))
torch.set_num_threads(os.cpu_count() or 4)
pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.bfloat16, low_cpu_mem_usage=True,
                                                 variant="fp16", use_safetensors=True)
FAST = os.environ.get("FAST", "1") == "1"  # SDXL-Lightning 4 addım (sürətli) / LCM 6 addım
if FAST:
    pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
    pipe.load_lora_weights("ByteDance/SDXL-Lightning", weight_name="sdxl_lightning_4step_lora.safetensors")
    steps, cfg = 4, 0.0
else:
    pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
    pipe.load_lora_weights("latent-consistency/lcm-lora-sdxl"); cfg = 1.5
pipe.fuse_lora(); pipe.unload_lora_weights()
pipe.enable_vae_tiling()
sess = new_session("isnet-general-use")
STYLE = os.environ.get("STYLE", "cute cartoon children's book illustration, clean dark brown outlines, flat warm colors with soft "
                       "gentle shading, simple friendly shapes, vector clipart, single subject, centered, whole subject in frame, "
                       "isolated on plain white background")
for name, subj in items:
    img = pipe(f"one single {subj}, {STYLE}", num_inference_steps=steps, guidance_scale=cfg, width=size, height=size,
               generator=torch.Generator().manual_seed(seed)).images[0]
    img.save(os.path.join(outdir, f"{name}_raw.png"))
    remove(img, session=sess, post_process_mask=True).save(os.path.join(outdir, f"{name}.png"))
    print(name, flush=True)
