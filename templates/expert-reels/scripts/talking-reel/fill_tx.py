import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
src, a, b, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
raw = subprocess.run(["ffmpeg","-v","error","-ss",str(a),"-t",str(b-a),"-i",src,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
x = np.frombuffer(raw, np.float32)
m = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
segs, _ = m.transcribe(x, language="az", word_timestamps=True, beam_size=5, vad_filter=False,
    initial_prompt="Ə... ı... yəni, ı, ə, hmm, ıı. Mmm, ə, şey, ı.", condition_on_previous_text=False)
ws = [{"w": w.word.strip(), "s": round(a+w.start,3), "e": round(a+w.end,3), "p": round(w.probability,2)} for s in segs for w in s.words]
json.dump(ws, open(out,"w"), ensure_ascii=False)
print(" ".join(f"{w['w']}[{w['s']:.2f}-{w['e']:.2f}]" for w in ws))
