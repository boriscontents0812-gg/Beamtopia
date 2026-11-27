"""Voiceover word times. cue('phrase', after=t) -> start of the first match at or after t (end=True -> its last word's end).
SEC['p05'] -> {'start', 'end', 'card', 'num'}. Phrases match spoken words (e.g. 'Nine One Nine', 'GTA Six')."""
import json, re

ROOT = 'D:/GTA6/GTA6 Map Timed'
WORDS = json.load(open(f'{ROOT}/vo/words.json', encoding='utf8'))
SECTIONS = json.load(open(f'{ROOT}/vo/sections.json'))
SEC = {s['name']: s for s in SECTIONS}
END = round(SECTIONS[-1]['end'] + 2.4, 3)


def norm(w): return re.sub(r"[^a-z0-9']", '', w.lower())


def cue(phrase, after=0.0, end=False, sec=None):
    if sec: after = max(after, SEC[sec]['start'] - 0.3)
    toks = [norm(x) for x in phrase.split()]
    for i, w in enumerate(WORDS):
        if w['s'] < after - 1e-6: continue
        if all(i + k < len(WORDS) and norm(WORDS[i + k]['w']).startswith(t) for k, t in enumerate(toks)):
            return WORDS[i + len(toks) - 1]['e'] if end else w['s']
    raise KeyError(f'{phrase!r} after {after}')


def sentence_starts(a, b):
    out = []
    for i in range(1, len(WORDS)):
        if a <= WORDS[i]['s'] < b and WORDS[i - 1]['w'].rstrip('"\u201d').endswith(('.', '?', '!', ':')):
            out.append(WORDS[i]['s'])
    return out
