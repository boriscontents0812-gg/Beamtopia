"""Dense 'MORE' layer for GTA 6 Map Timed: full word-by-word captions, top headlines, chapter HUD, extra motion graphics,
glitch chapter transitions, zoom punches and ~3x the SFX. v3: no punch words on screen (zoom punches stay), Theft Beam banner palette,
side graphics fade out while an X post fills the frame. Used by build.py and preview.py.
Usage: more.py pngs | more.py render [job ...] | more.py preview job out.jpg 0.2,0.5,0.9"""
import json, math, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx as G  # noqa: E402
from gfx import W, H, FPS, PINK, VIOLET, PANEL, RED, GREEN, WHITE, prog, out_cubic, out_back, in_out, blank, place, put  # noqa: E402
import edit as E  # noqa: E402
from cues import cue, SEC, WORDS, END  # noqa: E402

ROOT = E.ROOT; OUT = f'{ROOT}/anim'; os.makedirs(OUT, exist_ok=True)
PLUM = (30, 6, 62)
SPANS = {src: (s, e) for s, e, k, src, i in E.SHOTS if k in ('find', 'gfx')}
CARD = E.card_spans()
BLOCK = sorted(SPANS.values())                       # full-frame finds / graphics: no extra overlays on top
NUMNAME = {n: f'{a} {b}' for n, (a, b, _) in E.CARDS.items()}


def blocked(s, e, spans=BLOCK, frac=0.3):
    return any(min(e, b) - max(s, a) > frac * (e - s) for a, b in spans)


def C(phrase, para, d=0.0):
    return cue(phrase, sec=para) + d


# ================================================================ chunky text (outlined, for punch words / big labels)
@lru_cache(512)
def chunky_word(w, size, grad):
    f = G.font('black', size); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    ow = max(6, round(size * 0.09)); asc, desc = f.getmetrics()
    l, t, r, b = d0.textbbox((0, 0), w, font=f, anchor='ls', stroke_width=ow)
    ww, hh = r - l + 30, asc + desc + 2 * ow + 30; off = round(size * 0.07)
    m = Image.new('L', (ww, hh + off)); ImageDraw.Draw(m).text((15 - l, 15 + asc + ow), w, font=f, fill=255, anchor='ls')
    st = Image.new('L', (ww, hh + off)); ImageDraw.Draw(st).text((15 - l, 15 + asc + ow), w, font=f, fill=255, anchor='ls', stroke_width=ow, stroke_fill=255)
    out = Image.new('RGBA', st.size, (0, 0, 0, 0))
    sh = Image.new('RGBA', st.size, PLUM + (0,)); s2 = Image.new('L', st.size); s2.paste(st, (0, off)); sh.putalpha(s2); out.alpha_composite(sh)
    ol = Image.new('RGBA', st.size, PLUM + (0,)); ol.putalpha(st); out.alpha_composite(ol)
    body = (G.hgrad(st.width, st.height) if grad else Image.new('RGBA', st.size, WHITE + (255,))).copy(); body.putalpha(m); out.alpha_composite(body)
    return out


def chunky(words, size, hl=()):
    lays = [chunky_word(w, size, i in hl) for i, w in enumerate(words)]
    sp = round(size * 0.18) - 30
    wd = sum(l.width for l in lays) + sp * (len(lays) - 1); ht = max(l.height for l in lays)
    out = Image.new('RGBA', (wd, ht), (0, 0, 0, 0)); x = 0
    for l in lays: out.alpha_composite(l, (x, ht - l.height)); x += l.width + sp
    return out


# ================================================================ 1. full captions (word by word, every spoken line)
HL = {'gta', 'six', 'five', 'rockstar', 'leonida', 'vice', 'city', 'keys', 'map', 'minutes', 'minute', 'thirty-five', 'ten', 'twice',
      'two', 'area', 'stopwatch', 'test', 'drive', 'driving', 'walk', 'traffic', 'bus', 'buses', 'train', 'trains', 'skip', 'hours', 'percent',
      'square', 'root', 'kalaga', 'grassrivers', 'ambrosia', 'gellhorn', 'los', 'santos', 'paleto', 'bay', 'eight', 'eleven', 'fourteen',
      'thirteen', 'sixteen', 'fifteen', 'twenty', 'forty-one', 'sixty', 'seventy', 'forty-eight', 'twelve', 'combined', 'red', 'dead',
      'nelson', 'garbut', 'edge', 'previews', 'rumor', 'math', 'shape', 'regions', 'shortcuts', 'clock', 'november', 'subscribe',
      'comments', 'bigger', 'zero', 'three', 'four', 'size', 'lights', 'swamp', 'island', 'islands', 'bridges'}
NUMW = re.compile(r'\d')


def norm(w): return re.sub(r"[^a-z0-9'\-]", '', w.lower())


def groups():
    out, cur = [], []
    for w in WORDS:
        if cur and (w['p'] != cur[-1]['p'] or w['s'] - cur[-1]['e'] > 0.45): out.append(cur); cur = []
        cur.append(w)
        txt = ' '.join(x['w'] for x in cur)
        if w['w'].rstrip('"”').endswith(('.', '?', '!', ':')) or (w['w'].endswith((',', ';')) and len(cur) >= 3) or len(cur) >= 5 or len(txt) >= 30:
            out.append(cur); cur = []
    if cur: out.append(cur)
    merged = []
    for g in out:
        if merged and len(g) <= 1 and g[0]['p'] == merged[-1][-1]['p'] and len(merged[-1]) <= 5 and g[0]['s'] - merged[-1][-1]['e'] < 0.4:
            merged[-1] = merged[-1] + g
        else: merged.append(g)
    return merged


def caption_pngs():
    gs = groups(); meta = []
    for gi, g in enumerate(gs):
        s0 = g[0]['s'] - 0.04; e0 = min(g[-1]['e'] + 0.25, gs[gi + 1][0]['s'] - 0.04) if gi + 1 < len(gs) else g[-1]['e'] + 0.4
        if blocked(s0, e0): continue
        words = [x['w'].lower().strip('"“”') for x in g]
        hl = {i for i, w in enumerate(words) if norm(w).strip('-') in HL or NUMW.search(w)}
        full = G.rich(words, 56, 'xbold', hl=hl, shadow=0.75)
        x0 = round(W / 2 - full.width / 2)
        states = []
        for k, x in enumerate(g):
            t = max(s0, x['s'] - 0.03)
            if states and t - states[-1][0] < 0.09: states[-1] = (states[-1][0], k + 1)
            else: states.append((t, k + 1))
        ends = [states[j + 1][0] if j + 1 < len(states) else e0 for j in range(len(states))]
        fixed = []                                      # merge any word-step shorter than 0.12 s into the step before it
        for (t, k), t1 in zip(states, ends):
            if fixed and t1 - t < 0.12: fixed[-1] = (fixed[-1][0], k, t1)
            else: fixed.append((t, k, t1))
        if len(fixed) > 1 and fixed[0][2] - fixed[0][0] < 0.12: fixed = [(fixed[0][0], fixed[1][1], fixed[1][2])] + fixed[2:]
        for j, (t, k, t1) in enumerate(fixed):
            if t1 - t < 0.1: continue
            im = blank()
            band = Image.new('RGBA', (full.width + 70, full.height + 26), (24, 4, 4, 0))
            lay = G.rich(words[:k], 56, 'xbold', hl={i for i in hl if i < k}, shadow=0.75)
            put(im, lay, x0, 912)
            p = f'{OUT}/w_{gi:04d}_{j:02d}.png'; im.save(p); meta.append((round(t, 3), round(t1, 3), p))
    return meta


# ================================================================ 2. headlines (the hand-written CAPS lines) at the top
def headline_pngs(mg_top):
    meta = []
    for i, (s, e, txt, hl) in enumerate(E.captions()):
        if blocked(s, e) or blocked(s, e, mg_top, 0.2) or any(a - 0.1 < s < b for a, b in CARD.values()): continue
        lay = G.rich(txt.split(), 50, 'xbold', hl=set(hl), shadow=0.7)
        bar_w = lay.width + 60
        im = blank(); x0 = round(W / 2 - lay.width / 2)
        d = ImageDraw.Draw(im); d.rounded_rectangle([W / 2 - bar_w / 2, 82, W / 2 + bar_w / 2, 166], radius=18, fill=(30, 5, 6, 150))
        put(im, lay, x0, 88)
        g = G.hgrad(round(bar_w * 0.5), 6).copy(); put(im, g, round(W / 2 - bar_w * 0.25), 160)
        p = f'{OUT}/hl_{i:03d}.png'; im.save(p); meta.append((s, e, p))
    return meta


# ================================================================ 3. punch words (big centre pops)
PUNCH = [  # (para, cue phrase, words, gradient word indexes, dur) - v3+: drives quick zoom punches only, no text on screen
    ('p01', 'thirty-five minutes', [''], [], 1.0), ('p01', 'twice as big', [''], [], 1.0), ('p01b', 'So I timed it', [''], [], 1.0),
    ('p01b', "why the thirty-five minute", [''], [], 1.0), ('p02', 'the same number both times', [''], [], 1.0),
    ('p03', 'Rockstar loves the word combined', [''], [], 1.0), ('p03', 'They all point at the same thing', [''], [], 1.0),
    ('p04', 'under eight minutes', [''], [], 1.0), ('p04', 'he stopped for nothing', [''], [], 1.0),
    ('p05', 'Rockstar said two', [''], [], 1.0), ("p05", "I'm guessing red lights", [''], [], 1.0),
    ('p06', 'they land within a couple', [''], [], 1.0), ("p06", "It isn't", [''], [], 1.0),
    ('p07', 'Leonida is a whole state', [''], [], 1.0), ('p07', 'the far ends get further apart', [''], [], 1.0),
    ('p08', 'Vice City is the big one', [''], [], 1.0), ('p08', 'you might want a boat', [''], [], 1.0),
    ('p09', 'is not an empty road', [''], [], 1.0), ('p09', 'a lot of people to hit', [''], [], 1.0),
    ('p10', 'You might not drive at all', [''], [], 1.0), ('p10', 'might be zero minutes', [''], [], 1.0),
    ('p11', 'nobody plays GTA like that', [''], [], 1.0), ('p11', 'Two hours', [''], [], 1.0),
    ('p12', 'Not thirty-five', [''], [], 1.0), ('p12', 'nobody\'s doing that', [''], [], 1.0),
]


def punch_times():
    out = []
    for i, (p, ph, words, hl, dur) in enumerate(PUNCH):
        try: a = C(ph, p, -0.04)
        except KeyError: print('no punch cue', ph); continue
        if blocked(a, a + dur, BLOCK, 0.15) or any(x0 - 0.1 < a < x1 for x0, x1 in CARD.values()): continue
        out.append((f'pw_{i:02d}', a, dur, words, hl))
    return out


def punch_job(a, dur, words, hl):
    lay = chunky(words, 150, set(hl))
    if lay.width > 1500: lay = lay.resize((1500, round(lay.height * 1500 / lay.width)), Image.LANCZOS)
    m = lay.getchannel('A'); gl = Image.new('RGBA', (lay.width + 120, lay.height + 120), (0, 0, 0, 0))
    gl.alpha_composite(G.glow(m, 30, PINK, 0.55), (60, 60))

    def fn(t):
        im = blank(); f = (t - a) * FPS
        s = 0.45 + 0.75 * out_cubic(min(1, f / 5)) if f < 5 else 1.2 - 0.2 * out_cubic(min(1, (f - 5) / 7))
        al = min(1.0, f / 3) * (1 - prog(t, a + dur - 0.18, a + dur))
        jit = (2 - min(2, f / 4)) * (1 if int(f) % 2 else -1) * 6
        place(im, gl, W / 2 + jit, 520, scale=s, alpha=al * 0.9); place(im, lay, W / 2 + jit, 520, scale=s, alpha=al)
        return im
    return a, a + dur, fn, True


# ================================================================ 4. chapter HUD (top right)
def hud_png(n):
    im = blank(); t1, t2, _ = E.CARDS[n]
    num = G.pill(f'#{n}', 26, fill=PINK, kind='black'); ttl = G.rich((t1 + ' ' + t2).split(), 30, 'xbold', hl={len((t1 + ' ' + t2).split()) - 1}, shadow=0.7)
    pw = num.width + ttl.width + 60; x1 = W - 44; x0 = x1 - pw
    pn, pad = G.panel(pw, 62, r=31, fill_a=190, stroke=2, glow_r=8); put(im, pn, x0 - pad, 36 - pad)
    put(im, num, x0 + 10, 36 + (62 - num.height) // 2); put(im, ttl, x0 + num.width + 26, 36 + (62 - ttl.height) // 2)
    d = ImageDraw.Draw(im); x = x1 - E.NITEMS * 22
    for k in range(E.NITEMS, 0, -1):
        col = PINK + (255,) if k >= n else (255, 255, 255, 90)
        d.rounded_rectangle([x, 112, x + 16, 120], radius=4, fill=col); x += 22
    p = f'{OUT}/hud_{n}.png'; im.save(p); return p


def hud_items():
    items = []
    top = []
    for p in [f'p{i:02d}' for i in range(2, 12)]:
        n = SEC[p]['num']; a = CARD[n][1]; b = SEC[p]['end']
        cuts = sorted(BLOCK + top); t = a
        for x0, x1 in cuts:
            if x1 <= t or x0 >= b: continue
            if x0 > t + 0.4: items.append((t, x0, hud_png(n)))
            t = max(t, x1)
        if b > t + 0.4: items.append((t, b, hud_png(n)))
    return items


# ================================================================ 5. motion graphics (mock game UI, all labelled ILLUSTRATION)
def fade(t, a, b, fi=0.25, fo=0.25): return max(0.0, min(prog(t, a, a + fi), 1 - prog(t, b - fo, b)))


def ill(lay, x, y):
    put(lay, G.pill('ILLUSTRATION', 14, fill=PANEL, outline=PINK), x, y)


def star(size, filled=True, col=WHITE, width=5):
    k = 4; S = size * k; lay = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pts = [(S / 2 + math.cos(math.pi / 2 + i * math.pi / 5) * (S * (0.48 if i % 2 == 0 else 0.2)),
            S / 2 - math.sin(math.pi / 2 + i * math.pi / 5) * (S * (0.48 if i % 2 == 0 else 0.2))) for i in range(10)]
    if filled: d.polygon(pts, fill=col + (255,))
    else: d.line(pts + [pts[0]], fill=col + (255,), width=width * k, joint='curve')
    return lay.resize((size, size), Image.LANCZOS)


def icon(kind, s=64, col=WHITE):
    k = 4; S = s * k; lay = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = col + (255,); lw = round(S * 0.07)
    if kind == 'person':
        d.ellipse([S * .35, S * .1, S * .65, S * .4], fill=c); d.pieslice([S * .18, S * .45, S * .82, S * 1.05], 180, 360, fill=c)
    elif kind == 'pair':
        for dx in (-0.17, 0.17):
            d.ellipse([S * (.35 + dx), S * .14, S * (.6 + dx), S * .39], fill=c); d.pieslice([S * (.2 + dx), S * .46, S * (.75 + dx), S * 1.0], 180, 360, fill=c)
    elif kind == 'hanger':
        d.arc([S * .4, S * .1, S * .6, S * .3], 180, 450, fill=c, width=lw); d.line([(S * .5, S * .3), (S * .5, S * .38)], fill=c, width=lw)
        d.line([(S * .5, S * .38), (S * .1, S * .72), (S * .9, S * .72), (S * .5, S * .38)], fill=c, width=lw, joint='curve')
    elif kind == 'camera':
        d.rounded_rectangle([S * .1, S * .3, S * .9, S * .82], radius=S * .1, fill=c); d.rectangle([S * .35, S * .2, S * .6, S * .32], fill=c)
        d.ellipse([S * .34, S * .4, S * .66, S * .72], fill=(44, 8, 8, 255)); d.ellipse([S * .42, S * .48, S * .58, S * .64], fill=c)
    elif kind == 'car':
        d.rounded_rectangle([S * .08, S * .45, S * .92, S * .75], radius=S * .1, fill=c); d.polygon([(S * .25, S * .45), (S * .35, S * .25), (S * .68, S * .25), (S * .78, S * .45)], fill=c)
        for x in (.27, .73): d.ellipse([S * (x - .1), S * .65, S * (x + .1), S * .85], fill=(44, 8, 8, 255))
    elif kind == 'eye':
        d.ellipse([S * .08, S * .3, S * .92, S * .7], outline=c, width=lw); d.ellipse([S * .38, S * .36, S * .62, S * .64], fill=c)
    elif kind == 'lock':
        d.arc([S * .28, S * .1, S * .72, S * .55], 180, 360, fill=c, width=lw); d.line([(S * .28, S * .33), (S * .28, S * .45)], fill=c, width=lw)
        d.line([(S * .72, S * .33), (S * .72, S * .45)], fill=c, width=lw); d.rounded_rectangle([S * .18, S * .45, S * .82, S * .9], radius=S * .08, fill=c)
    elif kind == 'gun':
        d.rectangle([S * .1, S * .35, S * .85, S * .5], fill=c); d.polygon([(S * .2, S * .5), (S * .38, S * .5), (S * .3, S * .85), (S * .12, S * .85)], fill=c)
    elif kind == 'zz':
        d.text((S * .5, S * .55), 'z z', font=G.font('black', S * .45), fill=c, anchor='mm')
    return lay.resize((s, s), Image.LANCZOS)


def tick_icon(ok=True, s=48):
    lay = Image.new('RGBA', (90, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([5, 5, 85, 85], fill=(GREEN if ok else RED) + (255,), outline=WHITE + (255,), width=4)
    if ok: d.line([(26, 47), (40, 61), (64, 31)], fill=WHITE + (255,), width=9, joint='curve')
    else: d.line([(30, 30), (60, 60)], fill=WHITE + (255,), width=9); d.line([(60, 30), (30, 60)], fill=WHITE + (255,), width=9)
    return lay.resize((s, s), Image.LANCZOS)


def bar(d, x, y, w, h, v, col=None):
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=(30, 5, 6, 230), outline=(255, 255, 255, 60), width=2)
    fw = round(w * max(0, min(1, v)))
    if fw > h: d.rounded_rectangle([x, y, x + fw, y + h], radius=h // 2, fill=(col or PINK) + (255,))


def slide_in(im, lay, x, y, t, a, b, side=1):
    u = out_cubic(prog(t, a, a + 0.35)); al = fade(t, a, b, 0.2, 0.25)
    put(im, G.alpha_mul(lay, al), round(x + side * (1 - u) * 420), round(y))


def mg_chips(items, y0=260, hold=3.0, x_right=60):
    a = items[0][1]; b = items[-1][1] + hold

    def fn(t):
        im = blank(); k = 1 - prog(t, b - 0.25, b)
        for i, (txt, tp, col) in enumerate(items):
            if t < tp: continue
            u = out_back(prog(t, tp, tp + 0.3)); c = G.pill(txt, 30, fill=col, kind='black', outline=WHITE)
            place(im, c, W - x_right - c.width / 2, y0 + i * 92, scale=max(0.01, u), alpha=min(1, u) * k)
        return im
    return a, b, fn, True


def phone_frame(pw=380, ph=720):
    lay = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=56, fill=(12, 10, 20, 255), outline=(90, 86, 110, 255), width=5)
    d.rounded_rectangle([16, 16, pw - 17, ph - 17], radius=44, fill=PANEL + (255,))
    d.rounded_rectangle([pw / 2 - 60, 26, pw / 2 + 60, 46], radius=10, fill=(8, 6, 14, 255))
    return lay


def _mmss(sec):
    sec = max(0, sec); return f'{int(sec // 60):02d}:{int(sec % 60):02d}.{int(sec * 100) % 100:02d}'


def mg_scan():
    """Cold open: a running stopwatch HUD, top right."""
    a = 0.35; b = SEC['p01']['end']

    def fn(t):
        im = blank(); r = t - a; al = min(prog(r, 0, 0.3), 1 - prog(t, b - 0.3, b))
        pn, pad = G.panel(440, 118, r=22, fill_a=205, stroke=2, glow_r=8); lay = pn.copy(); d = ImageDraw.Draw(lay)
        if int(r * 3) % 2 == 0: d.ellipse([pad + 22, pad + 26, pad + 40, pad + 44], fill=RED + (255,))
        d.text((pad + 52, pad + 35), 'TIMING THE MAP', font=G.font('xbold', 22), fill=WHITE, anchor='lm')
        d.text((pad + 22, pad + 84), _mmss(r * 7.0), font=G.font('black', 40), fill=PINK, anchor='lm')
        d.text((pad + 418, pad + 84), 'GTA VI', font=G.font('bold', 22), fill=VIOLET, anchor='rm')
        put(im, G.alpha_mul(lay, al), W - 44 - 440 - pad, 36 - pad)
        return im
    return a, b, fn, True


def mg_sources():
    return mg_chips([('ROCKSTAR', C('every number Rockstar has given', 'p01b', 0.3), PINK), ('GTA V RUNS', C('the GTA Five runs', 'p01b'), VIOLET),
                     ('PREVIEWS', C('the previews from people', 'p01b'), PINK), ('TRAILERS', C('and the trailers', 'p01b'), VIOLET)], 230, 2.2)


def mg_terrain():
    return mg_chips([('PLAYABLE AREA?', C('the playable area', 'p03'), VIOLET), ('EVERY BIT OF TERRAIN?', C('every bit of terrain', 'p03'), PINK),
                     ('NELSON: 3× THE PLAYABLE AREA', C('Three times the playable area', 'p03'), PINK)], 240, 2.4)


def _minimap(shape_pts, MS=400):
    lay = Image.new('RGBA', (MS, MS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, MS - 1, MS - 1], radius=200, fill=(34, 80, 170, 235))
    pts = [(MS * 0.12 + x * MS * 0.76, MS * 0.1 + y * MS * 0.8) for x, y in shape_pts]; d.polygon(pts, fill=(222, 206, 170, 255))
    m = Image.new('L', (MS, MS)); ImageDraw.Draw(m).ellipse([0, 0, MS - 1, MS - 1], fill=255)
    out = Image.new('RGBA', (MS, MS), (0, 0, 0, 0)); out.paste(lay, (0, 0), m)
    ImageDraw.Draw(out).ellipse([2, 2, MS - 3, MS - 3], outline=PINK + (255,), width=6)
    return out


def mg_route5():
    """GTA 5 minimap: a car crosses it, then a walker."""
    import render as R
    a = C('Tip to tip in a fast', 'p04', -0.1); t_walk = C('On foot, one player timed', 'p04'); b = C('So when people say', 'p04') - 0.1
    MS = 400; base = _minimap(R.SA_SHAPE, MS)
    route = [(MS * 0.44, MS * 0.86), (MS * 0.5, MS * 0.62), (MS * 0.58, MS * 0.42), (MS * 0.52, MS * 0.24), (MS * 0.42, MS * 0.12)]

    def at(u):
        L = sum(math.dist(p, q) for p, q in zip(route, route[1:])); pos = u * L; acc = 0
        for p, q in zip(route, route[1:]):
            l = math.dist(p, q)
            if acc + l >= pos: f = (pos - acc) / l; return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
            acc += l
        return route[-1]

    def fn(t):
        im = blank(); mp = base.copy(); d = ImageDraw.Draw(mp)
        walking = t >= t_walk
        u = (prog(t, t_walk, b) if walking else prog(t, a, t_walk))
        d.line(route, fill=(255, 255, 255, 120), width=6, joint='curve')
        x, y = at(u); col = VIOLET if walking else PINK
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=col + (255,), outline=WHITE + (255,), width=4)
        lab = G.pill('ON FOOT ~48 MIN' if walking else 'FAST CAR 8–10 MIN', 20, fill=col, kind='black')
        lay = Image.new('RGBA', (MS + 20, MS + 70), (0, 0, 0, 0)); lay.alpha_composite(mp, (10, 0))
        lay.alpha_composite(lab, ((lay.width - lab.width) // 2, MS + 12))
        put(im, G.alpha_mul(lay, fade(t, a, b)), 50, 280)
        return im
    return a, b, fn, True


def mg_ns():
    """North-south strip for the length of Leonida: Kalaga -> Vice City -> Keys."""
    a = C('from Mount Kalaga National Park', 'p07', -0.1); b = C('Fans have been rebuilding', 'p07') - 0.1
    stops = [('MOUNT KALAGA', C('from Mount Kalaga National Park', 'p07')), ('VICE CITY', C('down past Vice City', 'p07')),
             ('THE KEYS', C('and into the Leonida Keys', 'p07'))]

    def fn(t):
        im = blank(); lay = blank(); d = ImageDraw.Draw(lay); x = W - 160; y0, y1 = 240, 860
        d.rounded_rectangle([x - 8, y0, x + 8, y1], radius=8, fill=(255, 255, 255, 70))
        last = max([i for i, (_, tt) in enumerate(stops) if t >= tt] or [0])
        yy = y0 + (y1 - y0) * (last / 2) * out_cubic(prog(t, stops[last][1], stops[last][1] + 0.6)) if last else y0
        if last: yy = y0 + (y1 - y0) * ((last - 1) / 2 + out_cubic(prog(t, stops[last][1], stops[last][1] + 0.6)) / 2)
        d.rounded_rectangle([x - 8, y0, x + 8, yy], radius=8, fill=PINK + (255,))
        for i, (nm, tt) in enumerate(stops):
            y = y0 + (y1 - y0) * i / 2; on = t >= tt
            d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(PINK if on else PANEL) + (255,), outline=WHITE + (255,), width=4)
            if on: c = G.pill(nm, 22, fill=PANEL, outline=PINK, kind='black'); put(lay, c, x - 34 - c.width, round(y - c.height / 2))
        d.text((x, y0 - 40), 'N', font=G.font('black', 30), fill=WHITE, anchor='mm'); d.text((x, y1 + 40), 'S', font=G.font('black', 30), fill=WHITE, anchor='mm')
        im.alpha_composite(G.alpha_mul(lay, fade(t, a, b))); return im
    return a, b, fn, True


def mg_estimate():
    a = C('My estimate, running the numbers', 'p07', -0.1); t_6 = C('about sixty percent', 'p07'); t_res = C('around thirteen to sixteen', 'p07')
    b = C('Stopwatch, test five', 'p07') - 0.15

    def fn(t):
        im = blank(); pn, pad = G.panel(760, 230, r=26, fill_a=228); lay = pn.copy()
        lay.alpha_composite(G.pill('MY ESTIMATE', 22, fill=VIOLET, kind='black'), (pad + 30, pad + 24))
        r1 = G.text_layer('longest drive: ×1.41', 40, 'black', fill=(200, 190, 230), shadow=0.3); lay.alpha_composite(r1, (pad + 30, pad + 80))
        if t >= t_6:
            v = prog(t, t_6, t_6 + 0.3); r2 = G.text_layer('→  ×1.6', 40, 'black', grad=True, shadow=0.3); lay.alpha_composite(G.alpha_mul(r2, v), (pad + 60 + r1.width, pad + 80))
            dd = ImageDraw.Draw(lay); dd.line([(pad + 30, pad + 104), (pad + 30 + r1.width * v, pad + 104)], fill=RED + (255,), width=5)
        if t >= t_res:
            r3 = G.text_layer('8–10 min × 1.6 ≈ 13–16 min', 44, 'black', grad=True, shadow=0.3); lay.alpha_composite(G.alpha_mul(r3, prog(t, t_res, t_res + 0.3)), (pad + 30, pad + 150))
        put(im, G.alpha_mul(lay, fade(t, a, b)), 60 - pad, 250)
        return im
    return a, b, fn, True


def mg_vc2():
    a = C('so just the city part', 'p08', -0.1); b = C('The Keys are islands', 'p08') - 0.1

    def fn(t):
        im = blank(); pn, pad = G.panel(620, 300, r=26, fill_a=228); lay = pn.copy(); d = ImageDraw.Draw(lay)
        u = out_cubic(prog(t, a + 0.1, a + 0.7))
        d.rounded_rectangle([pad + 40, pad + 70, pad + 200, pad + 230], radius=14, fill=(140, 120, 190, 200), outline=WHITE + (255,), width=4)
        w2 = 160 * 2 ** 0.5
        d.rounded_rectangle([pad + 260, pad + 50, pad + 260 + w2 * u, pad + 50 + w2 * u], radius=14, fill=PINK + (170,), outline=WHITE + (255,), width=4)
        lay.alpha_composite(G.pill('LOS SANTOS', 18, fill=PANEL, outline=PINK), (pad + 52, pad + 244))
        lay.alpha_composite(G.alpha_mul(G.pill('VICE CITY ≈ 2×', 18, fill=PINK, kind='black'), u), (pad + 300, pad + 262))
        put(im, G.alpha_mul(lay, fade(t, a, b)), W - 60 - 620 - pad, 250)
        return im
    return a, b, fn, True


def mg_routes():
    return mg_chips([('THROUGH THE CITY: SLOW', C('Through the city', 'p08'), RED), ('DOWN THE KEYS: QUICK', C('Down the Keys', 'p08'), PINK),
                     ('THROUGH THE SWAMP: BOAT', C('Through the swamp', 'p08'), VIOLET)], 260, 1.4)


def _gauge(frac, label, w=420):
    S = w; lay = Image.new('RGBA', (S, int(S * 0.62)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); cx, cy, R = S / 2, S * 0.56, S * 0.44
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=(255, 255, 255, 60), width=24)
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 180 + 180 * frac, fill=PINK + (255,), width=24)
    an = math.radians(180 + 180 * frac); d.line([(cx, cy), (cx + math.cos(an) * R * 0.85, cy + math.sin(an) * R * 0.85)], fill=WHITE + (255,), width=8)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=PINK + (255,))
    tl = G.text_layer(label, 28, 'black', shadow=0.3); lay.alpha_composite(tl, (round(cx - tl.width / 2), round(cy - 115)))
    return lay


def mg_speedo():
    a = C('Now think about how you actually drive', 'p09', -0.1); b = C('But if heavy traffic costs you', 'p09') - 0.1
    t_weave = C('You weave', 'p09')

    def fn(t):
        im = blank(); r = t - a; f = 0.55 + 0.4 * out_cubic(prog(t, t_weave, t_weave + 1.0)) + 0.03 * math.sin(r * 9)
        pn, pad = G.panel(480, 330, r=26, fill_a=225); lay = pn.copy(); lay.alpha_composite(_gauge(min(0.99, f), 'GTA DRIVING', 420), (pad + 30, pad + 40))
        lay.alpha_composite(G.pill('ILLUSTRATION', 14, fill=PANEL, outline=PINK), (pad + 330, pad + 296))
        put(im, G.alpha_mul(lay, fade(t, a, b)), 60 - pad, 560)
        return im
    return a, b, fn, True


def mg_skip():
    a = C('because the fastest way across', 'p10', -0.1); b = C('Stopwatch, test two', 'p10') - 0.15

    def fn(t):
        im = blank(); r = t - a; pressed = r > 2.0
        pn, pad = G.panel(520, 200, r=40, fill_a=230); lay = pn.copy(); d = ImageDraw.Draw(lay)
        bx = (pad + 40, pad + 40, pad + 300, pad + 160)
        d.rounded_rectangle(bx, radius=60, fill=(PINK if pressed else PANEL) + (255,), outline=PINK + (255,), width=5)
        d.text(((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2), 'SKIP ▶▶', font=G.font('black', 40), fill=WHITE, anchor='mm')
        tm = 20 * 60 * (1 - out_cubic(prog(r, 2.1, 2.7)))
        d.text((pad + 410, pad + 100), f'{int(tm // 60):02d}:{int(tm % 60):02d}', font=G.font('black', 46), fill=VIOLET if tm > 1 else PINK, anchor='mm')
        cur = Image.new('RGBA', (40, 52), (0, 0, 0, 0)); ImageDraw.Draw(cur).polygon([(4, 2), (4, 42), (14, 32), (22, 50), (30, 46), (22, 29), (36, 29)], fill=WHITE, outline=(0, 0, 0))
        cx = pad + 300 - 120 * out_cubic(prog(r, 1.2, 1.9)); cy = pad + 170 - 60 * out_cubic(prog(r, 1.2, 1.9)) + (4 if pressed and r < 2.15 else 0)
        lay.alpha_composite(cur, (round(cx), round(cy)))
        put(im, G.alpha_mul(lay, fade(t, a, b)), round(W / 2 - lay.width / 2), 700)
        return im
    return a, b, fn, True


def mg_coffee():
    a = C('before your coffee went cold', 'p11', -0.3); b = C('In GTA Six, the map is about', 'p11') - 0.1

    def fn(t):
        im = blank(); r = t - a; pn, pad = G.panel(420, 200, r=26, fill_a=225); lay = pn.copy(); d = ImageDraw.Draw(lay)
        cx, cy = pad + 90, pad + 110
        d.rounded_rectangle([cx - 45, cy - 40, cx + 45, cy + 50], radius=14, fill=WHITE + (255,)); d.arc([cx + 30, cy - 20, cx + 70, cy + 25], 270, 90, fill=WHITE + (255,), width=10)
        for k in range(3):
            ph = r * 3 + k * 2; x0 = cx - 25 + k * 25
            d.line([(x0 + 6 * math.sin(ph), cy - 55), (x0 + 6 * math.sin(ph + 1.5), cy - 85)], fill=(255, 255, 255, round(200 * max(0, 1 - prog(r, 0, 3)))), width=5)
        d.text((pad + 270, pad + 80), 'GTA V', font=G.font('black', 30), fill=VIOLET, anchor='mm')
        d.text((pad + 270, pad + 130), _mmss(min(r * 160, 8 * 60))[:5], font=G.font('black', 46), fill=PINK, anchor='mm')
        put(im, G.alpha_mul(lay, fade(t, a, b)), 60 - pad, 300)
        return im
    return a, b, fn, True


def mg_comments():
    a = C('So tell me in the comments', 'p12', -0.1); b = C('Subscribe so you see', 'p12') - 0.1
    line = '18 minutes. no red lights.'

    def fn(t):
        im = blank(); r = t - a; ph = phone_frame(); d = ImageDraw.Draw(ph)
        d.text((190, 86), 'COMMENTS', font=G.font('black', 32), fill=WHITE, anchor='mm')
        for i, (nm, txt) in enumerate((('@keys_cruiser', '15 tops in a supercar'), ('@vc_commuter', 'taking the train lol'))):
            y = 140 + i * 110; d.rounded_rectangle([30, y, 350, y + 92], radius=18, fill=(40, 14, 80, 230))
            d.text((48, y + 14), nm, font=G.font('black', 18), fill=PINK); d.text((48, y + 46), txt, font=G.font('bold', 20), fill=WHITE)
        n = int(len(line) * prog(r, 0.8, 2.6))
        d.rounded_rectangle([30, 520, 350, 600], radius=18, fill=(245, 245, 250, 255))
        d.text((48, 560), line[:n] + ('|' if int(r * 3) % 2 == 0 else ''), font=G.font('bold', 22), fill=(30, 20, 50), anchor='lm')
        ill(ph, 120, 672)
        place(im, ph, W - 70 - 190, 540 + (1 - out_cubic(prog(r, 0, 0.35))) * 700, alpha=fade(t, a, b, 0.05, 0.25))
        return im
    return a, b, fn, True


def mg_jobs():
    j = {'mg_scan': mg_scan(), 'mg_sources': mg_sources(), 'mg_terrain': mg_terrain(), 'mg_route5': mg_route5(), 'mg_ns': mg_ns(),
         'mg_estimate': mg_estimate(), 'mg_vc2': mg_vc2(), 'mg_routes': mg_routes(), 'mg_speedo': mg_speedo(), 'mg_skip': mg_skip(),
         'mg_coffee': mg_coffee(), 'mg_comments': mg_comments()}
    return {k: hide_on_posts(v) for k, v in j.items()}


POSTS = [(s, e) for s, e, k, src, i in E.SHOTS if src.startswith(('xp_', 'g_'))]     # overlays fade out over posts and full-frame graphics


def hide_on_posts(job):
    """Fade an overlay out (0.2 s) around every X post so nothing sits on top of the card."""
    a, b, fn, alpha = job
    hits = [(s, e) for s, e in POSTS if s < b + 0.2 and e > a - 0.2]
    if not hits: return job

    def f2(t):
        w = max(min(prog(t, s - 0.2, s), 1 - prog(t, e, e + 0.2)) for s, e in hits)
        if w >= 0.999: return blank()
        im = fn(t)
        return im if w <= 0.001 else G.alpha_mul(im, 1 - w)
    return a, b, f2, alpha



# ================================================================ 6. glitch transitions at every chapter change
GL_HALF = 0.28


def gl_times():
    t = [SEC[p]['card'] - 0.08 for p in SEC if SEC[p].get('num')]
    t += [SEC['p01b']['start'] - 0.05, SEC['p12']['start'] - 0.05]
    return sorted(t)


_still = {}


def v1_frame(t):
    for k, (s, e, kind, src, inn) in enumerate(E.SHOTS):
        if s <= t < e:
            if kind == 'vid':
                img = G.tframe(src, round(inn + t - s, 3)).convert('RGB'); u = (t - s) / max(1e-6, e - s)
                a_, z_ = (1.0, 1.045) if k % 2 == 0 else (1.045, 1.0); return G.zoom_img(img, a_ + (z_ - a_) * u)
            p = f'{OUT}/{src}.mp4'
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t - s):.3f}', '-i', p, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                 capture_output=True).stdout
            return Image.frombytes('RGB', (W, H), raw) if len(raw) == W * H * 3 else Image.new('RGB', (W, H))
    return Image.new('RGB', (W, H))


def glitch(img, strength, seed):
    import random
    rnd = random.Random(seed); a = np.asarray(img).copy()
    if strength <= 0.02: return Image.fromarray(a)
    for _ in range(int(6 + 26 * strength)):
        y = rnd.randrange(0, H - 8); hh = rnd.randrange(4, int(10 + 90 * strength)); dx = int(rnd.uniform(-1, 1) * 260 * strength)
        a[y:y + hh] = np.roll(a[y:y + hh], dx, axis=1)
    sh = int(26 * strength)
    if sh: a[..., 0] = np.roll(a[..., 0], sh, axis=1); a[..., 2] = np.roll(a[..., 2], -sh, axis=1)
    for _ in range(int(10 * strength)):
        x, y = rnd.randrange(0, W - 40), rnd.randrange(0, H - 20)
        a[y:y + rnd.randrange(6, 40), x:x + rnd.randrange(40, 300)] = rnd.choice([(232, 68, 166), (255, 136, 150), (255, 255, 255), (26, 6, 66)])
    if strength > 0.5: a[::3] = (a[::3] * 0.75).astype(np.uint8)
    return Image.fromarray(a)


def gl_job(c):
    a, b = c - GL_HALF, c + GL_HALF

    def fn(t):
        u = (t - c) / GL_HALF; strength = max(0.0, 1 - abs(u)) ** 0.6
        return glitch(v1_frame(t), strength, seed=int(t * 1000)).convert('RGBA')
    return a, b, fn, False


# ================================================================ 7. registry, runner, layers, SFX
def jobs():
    j = {}
    j.update(mg_jobs())
    for i, c in enumerate(gl_times()): j[f'gl_{i:02d}'] = gl_job(c)
    return j


JOBS = jobs()


def run(name):
    a, b, fn, alpha = JOBS[name]
    n = max(1, round((b - a) * FPS)); ext = 'mov' if alpha else 'mp4'
    enc = (['-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0'] if alpha else
           ['-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p'])
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba' if alpha else 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', *enc, '-r', str(FPS), f'{OUT}/{name}.{ext}'], stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(fn(a + i / FPS).convert('RGBA' if alpha else 'RGB').tobytes())
    p.stdin.close(); p.wait()
    return f'{name}: {a:.2f}-{b:.2f} ({n} frames)'


def mg_top_spans():
    return [JOBS[k][:2] for k in ('mg_estimate',) if k in JOBS]



def pngs():
    for f in os.listdir(OUT):
        if f.startswith(('w_', 'hl_', 'hud_')): os.remove(f'{OUT}/{f}')
    meta = {'captions': caption_pngs(), 'headlines': headline_pngs(mg_top_spans()), 'hud': hud_items()}
    json.dump(meta, open(f'{ROOT}/work/more_overlays.json', 'w'))
    print({k: len(v) for k, v in meta.items()})


def layers():
    """Overlay tracks above V1 in draw order: [(name, [(s, e, path, kind, fade)])]."""
    m = json.load(open(f'{ROOT}/work/more_overlays.json'))
    mov = lambda k: (JOBS[k][0], JOBS[k][1], f'{OUT}/{k}.{"mov" if JOBS[k][3] else "mp4"}', 'vid', False)
    return [('glitch', [mov(k) for k in JOBS if k.startswith('gl_')]),
            ('hud', [(s, e, p, 'img', True) for s, e, p in m['hud']]),
            ('mg', [mov(k) for k in JOBS if k.startswith('mg_')]),
            ('headlines', [(s, e, p, 'img', True) for s, e, p in m['headlines']]),
            ('punch', []),                                   # v3: no punch words on screen
            ('captions', [(s, e, p, 'img', False) for s, e, p in m['captions']])]


def punch_zoom_times():
    """Quick zoom punches on the words that used to get a punch word (only applied where V1 is a clip)."""
    return [a + 0.04 for name, a, dur, words, hl in punch_times()]


def extra_sfx(S, existing=()):
    """Adds the dense-layer SFX through build.S(t, name, db, cat, align, dur)."""
    for c in gl_times(): S(c, 'glitch', -11, 'T', 'peak'); S(c, 'riser_metal', -20, 'R', 'peak')
    for n, (a, b) in CARD.items(): S(a, 'riser2', -22, 'R', 'peak'); S(a + 0.1, 'bass_hit', -14, 'R')
    for k in JOBS:
        a, b = JOBS[k][:2]
        if k.startswith('mg_') and k != 'mg_scan' and not any(s - 0.2 < a < e for s, e in POSTS): S(a, 'whoosh_soft', -17, 'W', 'peak')
    for tz in punch_zoom_times():                                    # whoosh only where the zoom punch lands on a clip
        if any(s <= tz < e and k == 'vid' for s, e, k, src, i in E.SHOTS): S(tz + 0.01, 'whoosh_fast', -17, 'W', 'peak')
    J = JOBS
    S(J['mg_scan'][0], 'clock', -22, dur=SEC['p01']['end'] - J['mg_scan'][0])
    pops = [('every number Rockstar has given', 'p01b', 0.3), ('the GTA Five runs', 'p01b', 0), ('the previews from people', 'p01b', 0),
            ('and the trailers', 'p01b', 0), ('the playable area', 'p03', 0), ('every bit of terrain', 'p03', 0), ('Three times the playable area', 'p03', 0),
            ('from Mount Kalaga National Park', 'p07', 0), ('down past Vice City', 'p07', 0), ('and into the Leonida Keys', 'p07', 0),
            ('about sixty percent', 'p07', 0), ('around thirteen to sixteen', 'p07', 0), ('Through the city', 'p08', 0), ('Down the Keys', 'p08', 0),
            ('Through the swamp', 'p08', 0)]
    for ph, p, d in pops:
        t = C(ph, p, d)
        if not any(s - 0.1 < t < e for s, e in POSTS): S(t, 'pop', -15)      # no chip pops under an X post
    S(C('Tip to tip in a fast', 'p04'), 'rev', -18, dur=1.6); S(C('On foot, one player timed', 'p04'), 'tap', -18)
    S(C('Now think about how you actually drive', 'p09'), 'rev', -19, dur=1.6)
    a = J['mg_skip'][0]; S(a + 2.0, 'tap', -14); S(a + 2.1, 'rewind', -18, dur=0.7); S(a + 2.7, 'ding', -15)
    a = J['mg_coffee'][0]; S(a + 0.3, 'clock', -22, dur=2.0)
    a = J['mg_comments'][0]; S(a + 0.8, 'typewriter', -24, dur=1.8)
    # soft swish on cuts that change source (not on every cut), skipping busy moments
    taken = sorted(t for t, *_ in existing)
    prev = None
    for s, e, k, src, inn in E.SHOTS:
        if k == 'vid' and prev and prev != src and not any(abs(s - x) < 0.45 for x in taken): S(s, 'whoosh_crop', -20, 'W', 'peak')
        prev = src if k == 'vid' else k


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'pngs': pngs(); sys.exit()
    if a and a[0] == 'preview':
        aa, bb, fn, alpha = JOBS[a[1]]; tiles = []
        for u in [float(x) for x in a[3].split(',')]:
            im = fn(aa + (bb - aa) * u)
            if alpha: bg = G.tframe('T2', 37.5).convert('RGBA'); bg.alpha_composite(im); im = bg
            tiles.append(im.convert('RGB').resize((640, 360)))
        S = Image.new('RGB', (640 * len(tiles), 360)); [S.paste(t, (i * 640, 0)) for i, t in enumerate(tiles)]; S.save(a[2], quality=85); sys.exit()
    if a and a[0] == 'render':
        names = a[1:] or list(JOBS)
        with ProcessPoolExecutor(6) as ex:
            for r in ex.map(run, names): print(r, flush=True)
