"""Bədən nöqtələri (MediaPipe Pose) + divar xətlərindən əyilmə bucağı."""
import subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
_D = {}
def det():
    if 'd' not in _D:
        _D['d'] = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path='/root/pose_landmarker_full.task'), output_segmentation_masks=True))
    return _D['d']
def frame(src, t, flip=True):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    w, h = 1080, 1920
    fr = np.frombuffer(raw, np.uint8)[:w * h * 3].reshape(h, w, 3)
    return np.ascontiguousarray(fr[:, ::-1]) if flip else fr
def landmarks(fr):
    r = det().detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=fr))
    if not r.pose_landmarks: return None
    h, w = fr.shape[:2]; L = r.pose_landmarks[0]
    P = lambda i: np.array([L[i].x * w, L[i].y * h])
    out = {'nose': P(0), 'leye': P(2), 'reye': P(5), 'lear': P(7), 'rear': P(8), 'lmouth': P(9), 'rmouth': P(10),
           'lsh': P(11), 'rsh': P(12), 'vis_sh': min(L[11].visibility, L[12].visibility)}
    out['mask'] = r.segmentation_masks[0].numpy_view()[:, :, 0] if r.segmentation_masks else None
    return out
def tilt(fr, mask=None, strict=False):
    """fon xətlərinin (divar, rəf, karniz) mediana bucağı; şaquli xətlər də nəzərə alınır. Müsbət = saat əqrəbi əksinə çevir."""
    g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
    e = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 40, 120)
    if mask is not None: e[cv2.dilate((mask > 0.3).astype(np.uint8), np.ones((41, 41)), 1) > 0] = 0
    ls = cv2.HoughLinesP(e, 1, np.pi / 720, 120, minLineLength=220, maxLineGap=12)
    if ls is None: return 0.0, 0
    H, V = [], []
    for x1, y1, x2, y2 in ls.reshape(-1, 4):
        a = np.degrees(np.arctan2(y2 - y1, x2 - x1)); L = np.hypot(x2 - x1, y2 - y1)
        a = (a + 90) % 180 - 90
        if abs(a) < 8: H.append((a, L))                                  # üfüqi (perspektivdən təsirlənir)
        elif abs(abs(a) - 90) < 8: V.append((a - 90 if a > 0 else a + 90, L))   # şaquli (etibarlı)
    def wmed(z):
        z = sorted(z); c = np.cumsum([q[1] for q in z]); return float(z[int(np.searchsorted(c, c[-1] / 2))][0])
    if sum(q[1] for q in V) >= 600: return wmed(V), len(V)               # şaquli xətlər kifayətdirsə, yalnız onlar
    if strict: return 0.0, 0                                              # yoxlamada: etibarlı şaquli yoxdursa ölçmə
    if V or H: return wmed(V + H), len(V) + len(H)
    return 0.0, 0
def vbottom(fr, L):
    """dekoltenin (V yaxadakı açıq dəri) ən aşağı nöqtəsi, piksel y. Dəri rəngi üzdən götürülür."""
    ycc = cv2.cvtColor(fr, cv2.COLOR_RGB2YCrCb).astype(np.float32)
    ex = (L['leye'] + L['reye']) / 2; mo = (L['lmouth'] + L['rmouth']) / 2; sw = abs(L['lsh'][0] - L['rsh'][0])
    cy0, cy1 = int(ex[1] + 0.25 * (mo[1] - ex[1])), int(mo[1] - 0.1 * (mo[1] - ex[1]))
    cx0, cx1 = int(ex[0] - 0.12 * sw), int(ex[0] + 0.12 * sw)
    ref = ycc[cy0:cy1, cx0:cx1].reshape(-1, 3); mu = np.median(ref, 0); sd = np.maximum(ref.std(0), [12, 5, 5])
    dist = np.abs((ycc - mu) / sd)
    skin = (dist[:, :, 1] < 2.2) & (dist[:, :, 2] < 2.2) & (dist[:, :, 0] < 3.5)
    shm = (L['lsh'] + L['rsh']) / 2
    x0, x1 = int(shm[0] - 0.07 * sw), int(shm[0] + 0.07 * sw)
    y0, y1 = int(min(L['lsh'][1], L['rsh'][1]) - 0.05 * sw), min(fr.shape[0] - 1, int(shm[1] + 1.0 * sw))
    col = skin[y0:y1, max(0, x0):x1].mean(1)
    rows = np.where(col > 0.35)[0]
    if not len(rows): return None
    # davamlı dəri zolağının sonu (boşluq > 0.04 sw olarsa dayan)
    last = rows[0]
    for r in rows[1:]:
        if r - last > 0.04 * sw: break
        last = r
    return float(y0 + last)
