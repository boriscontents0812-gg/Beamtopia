"""TEMPORARY scratch voice for paragraphs Isaac hasn't recorded yet (ElevenLabs quota). Windows SAPI -> vo/pNN.mp3,
then faster-whisper word times mapped onto the script words -> vo/pNN.words.json. Lists scratch paragraphs in vo/SCRATCH.txt.
Run with the premiere-short venv python. Usage: scratch_vo.py pNN ..."""
import difflib, json, os, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

ROOT = 'D:/GTA6/GTA6 Map Timed'; VO = f'{ROOT}/vo'
SAY = {'GTA 6': 'GTA Six', 'GTA 5': 'GTA Five', 'Xbox 360': 'Xbox three sixty', 'the 360': 'the three sixty',
       'HowLongToBeat': 'How Long To Beat', 'Lifeinvader': 'Life Invader', 'GamesBeat': 'Games Beat'}
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())
model = WhisperModel('small.en', device='cpu', compute_type='int8')
done = set(open(f'{VO}/SCRATCH.txt').read().split()) if os.path.exists(f'{VO}/SCRATCH.txt') else set()
for name in sys.argv[1:]:
    script = open(f'{VO}/{name}.txt', encoding='utf8').read()
    say = script
    for a, b in SAY.items(): say = say.replace(a, b)
    wav = f'{VO}/_{name}.wav'
    ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate = 2; "
          f"$s.SetOutputToWaveFile('{wav}'); $s.Speak([IO.File]::ReadAllText('{VO}/_{name}.say.txt')); $s.Dispose()")
    open(f'{VO}/_{name}.say.txt', 'w', encoding='utf8').write(say)
    subprocess.run(['powershell', '-NoProfile', '-Command', ps], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ar', '44100', '-b:a', '128k', f'{VO}/{name}.mp3'], check=True)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    segs, _ = model.transcribe(a, language='en', word_timestamps=True, vad_filter=False)
    got = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
    mine = say.split()
    sm = difflib.SequenceMatcher(None, [norm(w) for w in mine], [norm(g[0]) for g in got], autojunk=False)
    t = [None] * len(mine)
    for i, j, n in sm.get_matching_blocks():
        for k in range(n): t[i + k] = (got[j + k][1], got[j + k][2])
    known = [i for i, v in enumerate(t) if v]                       # interpolate words whisper missed
    for i in range(len(mine)):
        if t[i]: continue
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        s0 = t[lo][1] if lo is not None else 0.0; s1 = t[hi][0] if hi is not None else len(a) / 16000
        n0 = (lo if lo is not None else -1); n1 = (hi if hi is not None else len(mine))
        f0 = (i - n0) / (n1 - n0); f1 = (i - n0 + 0.8) / (n1 - n0)
        t[i] = (s0 + (s1 - s0) * f0, s0 + (s1 - s0) * f1)
    words = [{'w': w, 's': round(s, 3), 'e': round(e, 3)} for w, (s, e) in zip(mine, t)]
    json.dump(words, open(f'{VO}/{name}.words.json', 'w', encoding='utf8'), ensure_ascii=False)
    for p in (wav, f'{VO}/_{name}.say.txt'): os.remove(p)
    done.add(name)
    print(name, len(mine), 'words', f'{words[-1]["e"]:.1f}s', f'{len(mine) / words[-1]["e"] * 60:.0f} wpm', f'matched {len(known)}/{len(mine)}')
open(f'{VO}/SCRATCH.txt', 'w').write(' '.join(sorted(done)))
