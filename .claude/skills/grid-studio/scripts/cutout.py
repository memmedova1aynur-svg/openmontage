#!/usr/bin/env python3
"""İnsanı fondan təmiz kəsir (saç daxil). Lokal işləyir: foto heç yerə göndərilmir. Model: BiRefNet lite (MIT).
  python3 cutout.py foto1.jpg foto2.png --out DIR      → DIR/<ad>_c.webp (şəffaf fon)
"""
import argparse, os, urllib.request
import cv2
import numpy as np
import onnxruntime as ort
CACHE = os.environ.get("GRID_STUDIO_CACHE", os.path.expanduser("~/.cache/grid-studio"))
URL = "https://huggingface.co/onnx-community/BiRefNet_lite-ONNX/resolve/main/onnx/model.onnx"
def model():
    p = f"{CACHE}/birefnet_lite.onnx"
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True); urllib.request.urlretrieve(URL, p+".part"); os.replace(p+".part", p)
    o = ort.SessionOptions(); o.log_severity_level = 3; o.enable_cpu_mem_arena = False; o.intra_op_num_threads = os.cpu_count()
    return ort.InferenceSession(p, o, providers=["CPUExecutionProvider"])
def matte(s, im):
    i = s.get_inputs()[0]; x = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA)[:, :, ::-1]/255.
    x = ((x-[.485, .456, .406])/[.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float16 if "16" in i.type else np.float32)
    y = s.run(None, {i.name: x})[-1][0, 0].astype(np.float32); y = 1/(1+np.exp(-y)) if y.min() < 0 or y.max() > 1 else y
    return cv2.resize(y, im.shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1)
def clean(im, a):
    """Kənarda qalan fon rəngini silir: kənar piksel rəngi içəridəki ən yaxın insan pikselindən götürülür."""
    core = (a > .96).astype(np.uint8); f = im.astype(np.float32); w = core.astype(np.float32); acc, ww = f*w[..., None], w
    for k in (5, 11, 25, 51):
        n = cv2.GaussianBlur(w, (0, 0), k/2); c = cv2.GaussianBlur(f*w[..., None], (0, 0), k/2)/np.maximum(n, 1e-4)[..., None]
        m = (ww < .5) & (n > .02); acc[m] = c[m]; ww = np.where(m, 1, ww)
    t = np.clip((a-.5)/.46, 0, 1)[..., None]; return (f*t+acc*(1-t)).clip(0, 255).astype(np.uint8)
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--out", required=True); a = ap.parse_args(); s = model(); os.makedirs(a.out, exist_ok=True)
    for f in a.files:
        im = cv2.imread(f); m = matte(s, im); o = np.dstack([clean(im, m), (m*255).astype(np.uint8)]); p = os.path.join(a.out, os.path.splitext(os.path.basename(f))[0]+"_c.webp"); cv2.imwrite(p, o, [cv2.IMWRITE_WEBP_QUALITY, 96]); print(p, flush=True)
