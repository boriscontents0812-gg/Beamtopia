"""Flash-frame check for this edit's shot format (start, end, kind, src, in): every live trailer slot must sit
inside the trailer's own shots with no piece shorter than MIN seconds; no V1 slot shorter than MIN_SLOT.
Re-scans each slot at full frame rate (independent of the cached cut list). Usage: flashcheck.py"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as E  # noqa: E402
import tshots  # noqa: E402

MIN, MIN_SLOT, TH = 0.5, 0.6, 0.18


def cuts(path, a, dur):
    r = subprocess.run(['ffmpeg', '-v', 'info', '-ss', f'{max(0, a - 0.05):.3f}', '-i', path, '-t', f'{dur + 0.1:.3f}', '-an',
                        '-vf', f"scale=320:-2,select='gt(scene,{TH})',showinfo", '-f', 'null', '-'], capture_output=True, text=True)
    off = 0.05 if a >= 0.05 else a
    return [float(x) - off for x in re.findall(r'pts_time:([0-9.]+)', r.stderr)]


bad = 0
for s, e, kind, src, inn in E.SHOTS:
    dur = e - s
    if dur < MIN_SLOT: print(f'{s:7.2f} {kind} {src} slot only {dur:.2f}s'); bad += 1
    if kind != 'vid': continue
    cs = [c for c in cuts(tshots.path(src), inn, dur) if 0.02 < c < dur - 0.02]
    if cs:
        pieces = [b - a for a, b in zip([0] + cs, cs + [dur])]
        if min(pieces) < MIN:
            bad += 1; print(f'{s:7.2f} {src}@{inn} FLASH pieces {", ".join(f"{x:.2f}" for x in pieces)}')
print('problems:', bad)
