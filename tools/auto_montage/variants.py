"""Kadraj variantları (şəkil): perspektiv düzəlişi + rəf dirəyindən uzaq kəsim"""
import sys, os, glob, json, subprocess, numpy as np, cv2
sys.path.insert(0, '/root/adwork/auto'); import pose as P
F = 1450.0  # telefon kamerası fokus (px, 1920 hündürlük üçün təxmini)
def warp(fr, deg):
    K = np.array([[F, 0, 540], [0, F, 960], [0, 0, 1.]]); t = np.radians(deg)
    R = np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]])
    Hm = K @ R @ np.linalg.inv(K)
    # mərkəz yerində qalsın
    c = Hm @ [540, 960, 1]; c = c[:2] / c[2]; T = np.array([[1, 0, 540 - c[0]], [0, 1, 960 - c[1]], [0, 0, 1]])
    Hm = T @ Hm
    return cv2.warpPerspective(fr, Hm, (1080, 1920), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT), Hm
def post_x(fr):
    g = fr[500:1500].astype(float).mean(2).mean(0)
    best = None
    for x in range(620, 1000):
        d = g[x] - (g[x - 10] + g[x + 10]) / 2
        if d > 12 and (best is None or d > best[1]): best = (x, d)
    return best[0] if best else 1080
def valid_box(Hm):
    m = np.full((1920, 1080), 255, np.uint8); return cv2.warpPerspective(m, Hm, (1080, 1920)) > 250
def render(fr, ang, deg, H, eye_y, out, grade):
    R = cv2.getRotationMatrix2D((540, 960), ang, 1.0)
    fr = cv2.warpAffine(fr, R, (1080, 1920), flags=cv2.INTER_LANCZOS4)
    fw, Hm = warp(fr, deg) if deg else (fr, np.eye(3))
    m = cv2.warpAffine(np.full((1920, 1080), 255, np.uint8), R, (1080, 1920))
    ok = cv2.warpPerspective(m, Hm, (1080, 1920)) > 250        # fırlatma + perspektivdən sonra dolu sahə
    L = P.landmarks(fw); eye = (L['leye'] + L['reye']) / 2; cx = (eye[0] + (L['lsh'][0] + L['rsh'][0]) / 2) / 2
    p0 = post_x(fr)                       # dirəyi düzəlişdən əvvəl tap, sonra perspektivlə köçür
    px = 1080 if os.environ.get('NOPOST') else min(((Hm @ [p0, y, 1])[0] / (Hm @ [p0, y, 1])[2]) for y in range(300, 1900, 100)) if p0 < 1080 else 1080
    W = H * 9 / 16
    x0 = min(cx - W / 2, px - 14 - W); x0 = max(x0, 0)
    y0 = float(np.clip(eye[1] - eye_y * H, 0, 1920 - H))
    # boş künc olmasın
    while not ok[int(y0):int(y0 + H), int(x0):int(x0 + W)].all():
        H *= 0.98; W = H * 9 / 16; x0 = max(0, min(cx - W / 2, px - 14 - W)); y0 = float(np.clip(eye[1] - eye_y * H, 0, 1920 - H))
    crop = fw[int(y0):int(y0 + H), int(x0):int(x0 + W)]
    img = cv2.resize(crop, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite('/tmp/_v.png', cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/_v.png', '-vf', grade, out])
    return {'H': round(H), 'x0': round(x0), 'y0': round(y0), 'post': px, 'cx_out': round((cx - x0) / W, 2)}
if __name__ == '__main__':
    src = glob.glob(os.environ.get('SRC', '/root/adwork/newvid/D9A3DE0B/*.mp4'))[0]
    t, ang, tag = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    grade = 'colortemperature=temperature=7400:mix=0.75,eq=gamma=1.10:saturation=0.95'
    fr = P.frame(src, t, flip=True)
    V = json.loads(sys.argv[4])
    for k, (deg, H, ey) in V.items():
        print(tag, k, render(fr, ang, deg, H, ey, f'/root/adwork/preview/{tag}_{k}.png', grade))
