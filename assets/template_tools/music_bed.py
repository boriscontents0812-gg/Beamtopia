"""Per-chapter music bed for 'GTA 6 Map Timed'. Each item's track starts on its
strongest drop exactly at its number card. Loudness-matched, then ducked under the voice.
Royalty-free Pixabay tracks (none Content ID registered), reused from 10 Things. Writes vo/music_bed_v1.wav."""
import json, os, re, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cues import SEC, END as _END  # noqa: E402

SR = 48000
MU = 'D:/GTA6/10 Things/music'
END = _END
B = {SEC[p]['num']: SEC[p]['card'] - 0.08 for p in SEC if SEC[p].get('num')}
OUTRO = SEC['p12']['start'] - 0.1
SEGS = [
    (0.0, SEC['p01b']['start'] - 0.1, f'{MU}/dark_synthwave.mp3'),
    (SEC['p01b']['start'] - 0.1, B[10], f'{MU}/neon_drive_horizon.mp3'),
    (B[10], B[9], f'{MU}/deep_synthwave.mp3'),
    (B[9], B[8], f'{MU}/synthwave_pop.mp3'),
    (B[8], B[7], f'{MU}/tokyo_drive.mp3'),
    (B[7], B[6], f'{MU}/cyberpunk_music.mp3'),
    (B[6], B[5], f'{MU}/neon_reverie.mp3'),
    (B[5], B[4], f'{MU}/active_sport.mp3'),
    (B[4], B[3], f'{MU}/vice_city_theme.mp3'),
    (B[3], B[2], f'{MU}/neon_dreams_90s.mp3'),
    (B[2], B[1], f'{MU}/retro_music.mp3'),
    (B[1], OUTRO, f'{MU}/charming_phonk.mp3'),
    (OUTRO, END, f'{MU}/vice_city_theme.mp3'),
]
TARGET_RMS = -19.0      # each song normalised to this (dBFS) before the bed gain
BED_DB = -13.0          # bed level with no voice
DUCK_DB = -9.0          # extra dip while Dan speaks


def load(p, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def beats(path, x):
    j = os.path.splitext(path)[0] + '_beats.jsx'
    if os.path.exists(j):
        return [float(v) for v in re.findall(r'[\d.]+', open(j).read().split('[', 1)[1].split(']')[0])]
    # onset peaks from spectral-ish flux on 23 ms frames
    m = x.mean(1); hop = 1024
    e = np.array([np.sqrt(np.mean(m[i:i + hop] ** 2)) for i in range(0, len(m) - hop, hop)])
    flux = np.maximum(0, np.diff(e, prepend=e[0]))
    th = flux.mean() + 1.5 * flux.std()
    return [i * hop / SR for i in range(1, len(flux) - 1) if flux[i] > th and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]]


def drop_offset(path, x, dur):
    """Beat (after the intro, leaving room for the segment) where loudness jumps the most."""
    L = len(x) / SR; m = np.abs(x).mean(1)
    win = lambda a, b: float(np.sqrt(np.mean(m[int(a * SR):int(b * SR)] ** 2))) + 1e-6
    best, bt = -1e9, 0.0
    lo, hi = min(6.0, max(0.0, L - dur - 1)), max(0.0, L - dur - 0.5)
    for b in beats(path, x):
        if not (lo <= b <= hi): continue
        score = 20 * np.log10(win(b, b + 3) / win(b - 3, b)) + 2 * 20 * np.log10(win(b, b + 3))
        if score > best: best, bt = score, b
    return bt


vo = load('D:/GTA6/GTA6 Map Timed/vo/voiceover.wav')
N = int(END * SR) + SR
bed = np.zeros((N, 2), np.float32); plan = []
for s, e, path in SEGS:
    x = load(path); dur = e - s
    off = drop_offset(path, x, dur)
    seg = x[int(off * SR):int(off * SR) + int(dur * SR) + int(0.15 * SR)]
    if len(seg) < int(dur * SR):                                   # loop if the song runs out
        seg = np.concatenate([seg, x[:int(dur * SR) - len(seg) + int(0.15 * SR)]])
    rms = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
    seg = seg * 10 ** ((TARGET_RMS - rms) / 20)
    n = len(seg); env = np.ones(n, np.float32)
    fi = int(0.05 * SR); fo = int(0.15 * SR)
    env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
    if s == 0.0: env[:int(1.5 * SR)] = np.linspace(0, 1, int(1.5 * SR))
    i0 = int(s * SR); i1 = min(N, i0 + n)
    bed[i0:i1] += (seg * env[:, None])[:i1 - i0]
    plan.append({'start': round(s, 2), 'end': round(e, 2), 'track': os.path.basename(path), 'offset': round(off, 2)})
# ducking from the voice envelope (20 ms frames, fast attack, slow release)
v = np.abs(vo.mean(1)); hop = int(0.02 * SR)
fr = np.array([np.sqrt(np.mean(v[i:i + hop] ** 2)) for i in range(0, len(v), hop)])
act = (20 * np.log10(fr + 1e-9) > -42).astype(np.float32)
g = np.zeros_like(act); a_, r_ = 0.35, 0.04
for i in range(len(act)):
    prev = g[i - 1] if i else 0.0
    g[i] = prev + (a_ if act[i] > prev else r_) * (act[i] - prev)
gain_db = BED_DB + DUCK_DB * g
gain = np.repeat(10 ** (gain_db / 20), hop)
gain = np.concatenate([gain, np.full(max(0, N - len(gain)), 10 ** (BED_DB / 20))])[:N]
bed *= gain[:, None].astype(np.float32)
peak = np.abs(bed).max()
if peak > 0.9: bed *= 0.9 / peak
out = 'D:/GTA6/GTA6 Map Timed/vo/music_bed_v1.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', out],
               input=bed.tobytes(), check=True)
json.dump(plan, open('D:/GTA6/GTA6 Map Timed/work/music_plan.json', 'w'), indent=1)
rms = lambda z: 20 * np.log10(np.sqrt(np.mean(z ** 2)) + 1e-9)
print('voice', round(rms(vo), 1), 'music bed', round(rms(bed), 1))
for p in plan: print(p)
