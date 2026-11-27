"""Trailer shot lists (scene cuts at a low threshold, cached in work/cuts_<KEY>.json) and flash-safe in-points.
safe_in(key, inn, dur) moves the in-point (up to MAX_SHIFT) so no piece of the slot is shorter than MIN_PIECE."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

WORK = 'D:/GTA6/GTA6 Map Timed/work'
from src import FILES as TFILE, NAME, path, bad, GTA5  # noqa: E402
TH, MIN_PIECE, MAX_SHIFT = 0.16, 0.6, 2.5
_c, _d = {}, {}


def duration(key):
    if key not in _d:
        _d[key] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path(key)],
                                       capture_output=True, text=True).stdout)
    return _d[key]


def cuts(key):
    if key in _c: return _c[key]
    cj = f'{WORK}/cuts_{key}.json'
    if not os.path.exists(cj):
        r = subprocess.run(['ffmpeg', '-v', 'info', '-i', path(key), '-an', '-vf', f"scale=320:-2,select='gt(scene,{TH})',showinfo",
                            '-f', 'null', '-'], capture_output=True, text=True)
        json.dump([float(x) for x in re.findall(r'pts_time:([0-9.]+)', r.stderr)], open(cj, 'w'))
    _c[key] = json.load(open(cj)); return _c[key]


def pieces(key, inn, dur):
    cs = [c - inn for c in cuts(key) if inn + 0.02 < c < inn + dur - 0.02]
    pts = [0.0] + cs + [dur]
    return [b - a for a, b in zip(pts, pts[1:])]


def ok(key, inn, dur):
    return 0 <= inn and inn + dur <= duration(key) - 0.05 and not bad(key, inn, dur) and min(pieces(key, inn, dur)) >= MIN_PIECE


def safe_in(key, inn, dur, prefer_forward=True):
    if ok(key, inn, dur): return round(inn, 3)
    steps = [k * 0.04 for k in range(1, int(MAX_SHIFT / 0.04) + 1)]
    for s in steps:
        for cand in ((inn + s, inn - s) if prefer_forward else (inn - s, inn + s)):
            if ok(key, cand, dur): return round(cand, 3)
    return None


def shot_at(key, t):
    """(a, b) of the trailer shot containing source time t."""
    pts = [0.0] + cuts(key) + [duration(key)]
    for a, b in zip(pts, pts[1:]):
        if a <= t < b: return a, b
    return pts[-2], pts[-1]


if __name__ == '__main__':
    for k in TFILE:
        c = cuts(k); print(k, len(c), 'cuts', 'shots', len(c) + 1, 'dur', round(duration(k), 1))
