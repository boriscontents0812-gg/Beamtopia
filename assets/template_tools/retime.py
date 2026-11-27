"""Re-time one paragraph with faster-whisper on 20-second chunks (no initial prompt), then map
the script's words onto Whisper's timings in order. Usage: retime.py p09"""
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

name = sys.argv[1]; base = f'D:/GTA6/10 Things/vo/{name}'
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', base + '.mp3', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
model = WhisperModel('small.en', device='cpu', compute_type='int8')
got, step = [], 20 * 16000
for c in range(0, len(audio), step):
    segs, _ = model.transcribe(audio[c:c + step + 8000], language='en', word_timestamps=True, vad_filter=False)
    off = c / 16000
    for s in segs:
        for w in s.words:
            t = w.start + off
            if got and t < got[-1][1] - 0.05: continue     # skip words from the 0.5 s overlap
            got.append((w.word.strip(), t, w.end + off))
mine = open(base + '.txt', encoding='utf8').read().split()
print('whisper', len(got), 'script', len(mine))
if abs(len(got) - len(mine)) <= 3:
    n = min(len(got), len(mine))
    words = [{'w': mine[i], 's': round(got[i][1], 3), 'e': round(got[i][2], 3)} for i in range(n)]
    words += [{'w': w, 's': round(got[-1][2], 3), 'e': round(got[-1][2], 3)} for w in mine[n:]]
else:
    words = [{'w': g[0], 's': round(g[1], 3), 'e': round(g[2], 3)} for g in got]
json.dump(words, open(base + '.words.json', 'w', encoding='utf8'), ensure_ascii=False)
print('last', words[-1])
