"""RAYN 'Tezliklə' sound design — fully synthesised, so it is license-free and sample-accurate.
Usage: python3 scripts/rayn_audio.py [contact_s] [beam_arrive_s] [duration_s]
Writes public/rayn/rayn_tezlikle_audio.wav (48 kHz stereo)."""
import sys, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
tc = float(sys.argv[1]) if len(sys.argv) > 1 else 1.7
ta = float(sys.argv[2]) if len(sys.argv) > 2 else 2.7
dur = float(sys.argv[3]) if len(sys.argv) > 3 else 6.8
N = int(SR * dur)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)

def bp(x, lo, hi, o=4): return sosfilt(butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=4): return sosfilt(butter(o, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, o=4): return sosfilt(butter(o, f, 'highpass', fs=SR, output='sos'), x)
def place(sig, t, gl=1.0, gr=1.0):
    i = int(round(t * SR)); n = min(len(sig), N - i)
    L[i:i + n] += sig[:n] * gl; R[i:i + n] += sig[:n] * gr

# ── 1. quiet room-tone bed: warm low drone + airy noise, fades in, swells after the clap ──
t = np.arange(N) / SR
drone = 0.5 * np.sin(2 * np.pi * 55 * t) + 0.3 * np.sin(2 * np.pi * 82.5 * t + 1) + 0.12 * np.sin(2 * np.pi * 110.3 * t)
drone *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.25 * t)
air = lp(hp(rng.standard_normal(N), 300), 2500)
env = np.clip(t / 0.8, 0, 1) * (0.55 + 0.45 * np.clip((t - tc) / 1.2, 0, 1)) * np.clip((dur - t) / 0.6, 0, 1)
bed = (0.05 * drone + 0.012 * air) * env
L += bed; R += bed * 0.98

# ── 2. anticipation: tiny wooden creak as the stick lifts ──
cn = int(0.25 * SR); ct = np.arange(cn) / SR
creak = bp(rng.standard_normal(cn), 900, 2600) * np.exp(-ct * 10) * (1 + 0.6 * np.sin(2 * np.pi * 38 * ct))
place(0.035 * creak, tc - 0.48, 0.9, 1.0)

# ── 3. the clap ("çak"): sharp transient + woody body + low thump, onset exactly at tc ──
n = int(0.45 * SR); k = np.arange(n) / SR
click = bp(rng.standard_normal(n), 1800, 7000) * np.exp(-k * 140)
body = (np.sin(2 * np.pi * 640 * k) * 0.8 + np.sin(2 * np.pi * 1130 * k + 0.4) * 0.5 + np.sin(2 * np.pi * 1870 * k) * 0.25) * np.exp(-k * 55)
thump = np.sin(2 * np.pi * (95 - 40 * k) * k) * np.exp(-k * 18)
room = lp(bp(rng.standard_normal(n), 400, 5000), 4000) * np.exp(-k * 9) * 0.12
clap = 1.0 * click + 0.55 * body + 0.6 * thump + room
clap[:24] *= np.linspace(0, 1, 24)  # 0.5 ms attack, no click artefact before contact
clap = np.tanh(clap * 1.4) / np.tanh(1.4)
place(0.85 * clap, tc)

# ── 4. light pass: filtered-noise whoosh sweeping with the beam, panned left→right ──
wn = int(0.95 * SR); w = np.arange(wn) / SR
noise = rng.standard_normal(wn)
lo = bp(noise, 250, 1400); mid = bp(noise, 1400, 5000); hi = bp(noise, 5000, 11000)
peak = 0.24
shape = np.where(w < peak, (w / peak) ** 1.6, np.exp(-(w - peak) * 5.5))
bright = np.clip(1 - np.abs(w - peak) / 0.35, 0, 1)
whoosh = (0.6 * lo + 0.9 * mid * (0.4 + 0.6 * bright) + 0.35 * hi * bright) * shape
tone = np.sin(2 * np.pi * (420 + 900 * np.clip(w / peak, 0, 1)) * w) * shape * 0.08
pan = np.clip(w / 0.6, 0, 1)
sig = 0.16 * whoosh + tone
i = int((tc + 0.01) * SR)
nn = min(wn, N - i)
L[i:i + nn] += sig[:nn] * (1.0 - 0.45 * pan[:nn]); R[i:i + nn] += sig[:nn] * (0.55 + 0.45 * pan[:nn])

# ── 5. beam slides in & lands on the R: soft rising shimmer + gentle glassy ping ──
sn = int(0.55 * SR); s = np.arange(sn) / SR
rise = hp(rng.standard_normal(sn), 3000) * (s / 0.55) ** 2.2 * 0.05
place(rise, ta - 0.55, 1.0, 0.8)
pn = int(1.6 * SR); q = np.arange(pn) / SR
ping = (np.sin(2 * np.pi * 1318.5 * q) + 0.5 * np.sin(2 * np.pi * 1975.5 * q) + 0.3 * np.sin(2 * np.pi * 659.3 * q)) * np.exp(-q * 3.2)
ping[:96] *= np.linspace(0, 1, 96)
place(0.07 * ping, ta)
sub = np.sin(2 * np.pi * 55 * q) * np.exp(-q * 2.5) * np.clip(q / 0.02, 0, 1)
place(0.16 * sub, ta)

# ── master: normalise to ≈ -14 LUFS-ish by RMS, peak-safe at -1.5 dBFS ──
mix = np.stack([L, R], 1)
mix *= 10 ** (-1.5 / 20) / np.max(np.abs(mix))
wavfile.write(sys.argv[4] if len(sys.argv) > 4 else 'public/rayn/rayn_tezlikle_audio.wav', SR, (mix * 32767).astype(np.int16))
print('ok, clap at sample', int(round(tc * SR)))

# ── loudness: limit the clap transient and lift the whole mix to ≈ -15 LUFS (true peak ≤ -1.5 dBTP) ──
import subprocess, os
out = sys.argv[4] if len(sys.argv) > 4 else 'public/rayn/rayn_tezlikle_audio.wav'
tmp = out + '.tmp.wav'
os.replace(out, tmp)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af',
                'volume=11dB,alimiter=limit=0.80:attack=1:release=60:level=false',
                '-ar', '48000', '-c:a', 'pcm_s16le', out], check=True)
os.remove(tmp)
print('limited ->', out)
