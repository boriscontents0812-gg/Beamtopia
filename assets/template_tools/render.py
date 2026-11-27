"""Render every graphic for 'GTA 6 Map Timed'. Usage: render.py [job ...]   (no args = all)
V1 jobs (H.264 .mp4): finds f_*, graphics g_*, X posts xp_*, stills.   Overlay jobs (ProRes 4444 .mov): cards c_N, meters m_N, stamps s_*, likes l_*.
PNG overlays (captions, quotes, pills, source tags) are written by pngs()."""
import json, math, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx as G  # noqa: E402
from gfx import W, H, FPS, PINK, VIOLET, PANEL, RED, GREEN, WHITE, prog, out_cubic, out_back, in_out, blank, place, put  # noqa: E402
import edit as E  # noqa: E402
from cues import cue, SEC  # noqa: E402
from finds import FINDS, RAW, STEPS  # noqa: E402

OUT = f'{E.ROOT}/anim'; os.makedirs(OUT, exist_ok=True)
SPANS = {(src): (s, e) for s, e, k, src, i in E.SHOTS if k in ('find', 'gfx', 'still')}


# ================================================================ number cards (overlay)
def card(n):
    a, b = E.card_spans()[n]; D = b - a
    t1, t2, tag = E.CARDS[n]
    words = t1.split() + [t2]
    tline = G.text_layer(tag, 40, 'serif_i', shadow=0.5)
    pill_n = G.pill(f'NUMBER {n:02d}', 22)
    top3 = G.pill('TOP 3', 22, fill=VIOLET) if n == 3 else None
    big = {d: _bignum(d) for d in (str(n), str(n + 1))}
    first = n == E.NITEMS

    def fn(t):
        r = t - a; im = blank()
        k_in, k_out = prog(r, 0, 0.14), 1 - prog(r, D - 0.28, D - 0.04)
        k = min(k_in, k_out)
        if k <= 0: return im
        im.alpha_composite(_tint(round(150 * k)))
        # pink slash in / out
        for s0 in (0.0, D - 0.3):
            u = prog(r, s0, s0 + 0.24)
            if 0 < u < 1: _slash(im, u)
        tk = k_out
        place(im, pill_n, 150 + pill_n.width / 2, 425, alpha=tk * prog(r, 0.05, 0.15))
        if top3: place(im, top3, 150 + pill_n.width + 16 + top3.width / 2, 425, alpha=tk * prog(r, 0.05, 0.15))
        nw = sum(1 for i in range(len(words)) if r >= 0.12 + i * 0.13)
        if nw:
            lay = G.rich(words[:nw], 92, 'xbold', hl={len(words) - 1} if nw == len(words) else set())
            put(im, G.alpha_mul(lay, tk), 140, 470)
        place(im, tline, 150 + tline.width / 2 - 8, 615, alpha=tk * prog(r, 0.45, 0.7))
        _dots(im, 150, 675, E.NITEMS - n, tk * prog(r, 0.5, 0.75))
        # odometer roll n+1 -> n
        u = out_cubic(prog(r, 0.08, 0.45)); cx, cy = 1530, 540
        if u < 1 and not first: place(im, big[str(n + 1)], cx, cy - 300 * u, alpha=tk * (1 - u))
        place(im, big[str(n)], cx, cy + 300 * (1 - u), alpha=tk * u)
        if n == 1:
            ring = prog(r, 0.35, 0.85)
            if ring > 0:
                lay = blank(); dd = ImageDraw.Draw(lay); R = 250
                dd.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * out_cubic(ring), fill=PINK + (255,), width=10)
                m = lay.getchannel('A'); im.alpha_composite(G.glow(m, 14)); im.alpha_composite(G.alpha_mul(lay, tk))
        return im
    return a, b, fn, True


def _bignum(s):
    lay = G.text_layer(s, 430, 'black', grad=True, shadow=0)
    m = lay.getchannel('A'); out = Image.new('RGBA', (lay.width + 80, lay.height + 80), (0, 0, 0, 0))
    g = G.glow(m.crop((0, 0) + m.size), 22); out.alpha_composite(g, (40, 40)); out.alpha_composite(lay, (40, 40)); return out


_TINT = {}


def _tint(alpha):
    key = alpha // 6
    if key not in _TINT:
        import numpy as np
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        k = ((xx / W) * 0.65 + (yy / H) * 0.35)[..., None]
        c = np.array(G.TINT0, np.float32) * (1 - k) + np.array(G.TINT1, np.float32) * k
        a = np.full((H, W, 1), key * 6, np.float32)
        _TINT[key] = Image.fromarray(np.concatenate([c, a], 2).astype(np.uint8), 'RGBA')
    return _TINT[key]


def _slash(im, u):
    x = -400 + (W + 800) * in_out(u)
    lay = blank(); d = ImageDraw.Draw(lay)
    d.polygon([(x, -20), (x + 26, -20), (x - 330, H + 20), (x - 356, H + 20)], fill=PINK + (230,))
    im.alpha_composite(G.glow(lay.getchannel('A'), 18)); im.alpha_composite(lay)


def _dots(im, x, y, cur, a):
    if a <= 0: return
    lay = blank(); d = ImageDraw.Draw(lay)
    for i in range(E.NITEMS):
        if i == cur: d.rounded_rectangle([x, y - 4, x + 34, y + 4], radius=4, fill=PINK + (255,)); x += 46
        else: d.ellipse([x, y - 4, x + 8, y + 4], fill=(255, 255, 255, 150)); x += 20
    im.alpha_composite(G.alpha_mul(lay, a))


# ================================================================ freeze-frame finds (V1)
def find(name):
    a, b = SPANS[name]; D = b - a
    key, st, box, label, sub = FINDS[name]
    raw = G.tframe(key, st, fill=False)
    base = (raw if name in RAW else G.tframe(key, st)).convert('RGBA')
    fb = box if name in RAW else G.fbox(key, box)
    fb = (max(0, fb[0]), max(0, fb[1]), min(W, fb[2]), min(H, fb[3]))
    crop = raw.crop(box)
    ar = crop.width / crop.height
    if ar > 3.2:                                                      # wide strip: inset across the frame
        iw = min(1560, crop.width * 4); ih = round(iw / ar)
        icx = W / 2; icy = H * 0.36 if (fb[1] + fb[3]) / 2 > H / 2 else H * 0.62
    else:
        ih = min(600, max(260, round(crop.height * 3))); iw = round(ih * ar)
        if iw > 900: iw = 900; ih = round(iw / ar)
        icx = W * 0.70 if (fb[0] + fb[2]) / 2 < W / 2 else W * 0.30; icy = H * 0.44
    zoomed = crop.resize((iw, ih), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
    inset = G.framed(zoomed, iw, ih, r=16, stroke=5)
    lab = G.pill(label, 34, fill=PANEL, kind='xbold', outline=PINK)
    subp = G.pill(f'{sub} · {G.tc(key, st)}'.upper(), 18, fill=PINK, dot=True)
    hud = G.pill(f'❚❚  PAUSED · {G.tc(key, st)} · FRAME {round(st * 30):,}', 19, fill=PANEL, outline=PINK)
    steps = [(cue(ph, after=a - 0.5), sb, sl) for ph, sb, sl in STEPS.get(name, [])]
    labs = {sl: G.pill(sl, 30, fill=PANEL, kind='xbold', outline=PINK) for _, _, sl in steps}
    zx = ((fb[0] + fb[2]) / 2) / W; zy = ((fb[1] + fb[3]) / 2) / H

    def fn(t):
        r = t - a
        z = 1 + 0.045 * in_out(prog(r, 0, D))
        bg = base.copy()
        dim = 0.55 * prog(r, 0.12, 0.45)
        if dim > 0:
            sh = Image.new('RGBA', (W, H), (20, 3, 3, round(255 * dim)))
            ImageDraw.Draw(sh).rectangle(fb, fill=(0, 0, 0, 0)); bg.alpha_composite(sh)
        # box draws on
        u = out_cubic(prog(r, 0.08, 0.42))
        if u > 0:
            lay = blank(); d = ImageDraw.Draw(lay); x0, y0, x1, y1 = fb
            per = 2 * ((x1 - x0) + (y1 - y0)); L = per * u
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
            for p, q in zip(pts, pts[1:]):
                seg = math.dist(p, q)
                if L <= 0: break
                f = min(1, L / seg); d.line([p, (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)], fill=PINK + (255,), width=6); L -= seg
            bg.alpha_composite(G.glow(lay.getchannel('A'), 12)); bg.alpha_composite(lay)
        frame = G.zoom_img(bg, z, zx, zy)
        # inset grows out of the box
        g = out_back(prog(r, 0.42, 0.8), 1.2)
        if g > 0:
            bx = ((fb[0] + fb[2]) / 2 - W / 2) * z + W / 2; by = ((fb[1] + fb[3]) / 2 - H / 2) * z + H / 2
            cx = bx + (icx - bx) * min(1, g); cy = by + (icy - by) * min(1, g)
            sc = ((fb[2] - fb[0]) * z / iw) + (1 - (fb[2] - fb[0]) * z / iw) * g
            # connector lines from the box to the inset
            lay = blank(); d = ImageDraw.Draw(lay)
            hw, hh = iw * sc / 2, ih * sc / 2
            bx0, by0 = (fb[0] - W / 2) * z + W / 2, (fb[1] - H / 2) * z + H / 2
            bx1, by1 = (fb[2] - W / 2) * z + W / 2, (fb[3] - H / 2) * z + H / 2
            d.polygon([(bx0, by0), (bx1, by0), (cx + hw, cy - hh), (cx - hw, cy - hh)], fill=PINK + (28,))
            d.polygon([(bx0, by1), (bx1, by1), (cx + hw, cy + hh), (cx - hw, cy + hh)], fill=PINK + (28,))
            for p, q in (((bx0, by0), (cx - hw, cy - hh)), ((bx1, by0), (cx + hw, cy - hh)), ((bx0, by1), (cx - hw, cy + hh)), ((bx1, by1), (cx + hw, cy + hh))):
                d.line([p, q], fill=PINK + (150,), width=2)
            frame.alpha_composite(G.alpha_mul(lay, min(1, g)))
            ins = inset
            cur = [s for s in steps if r + a >= s[0] - 0.05]
            if cur:
                _, sb, sl = cur[-1]
                ins = inset.copy(); dd = ImageDraw.Draw(ins); pad = (ins.width - iw) // 2
                sx = lambda v: pad + (v - box[0]) / crop.width * iw; sy = lambda v: pad + (v - box[1]) / crop.height * ih
                dd.rounded_rectangle([sx(sb[0]), sy(sb[1]), sx(sb[2]), sy(sb[3])], radius=10, outline=(255, 255, 255, 255), width=6)
            place(frame, ins, cx, cy, scale=sc)
            la = prog(r, 0.75, 0.95)
            cur_lab = labs[cur[-1][2]] if cur else lab
            place(frame, cur_lab, icx, icy + ih / 2 + 70, scale=0.9 + 0.1 * out_back(la), alpha=la)
            place(frame, subp, icx, icy - ih / 2 - 52, alpha=la)
        place(frame, hud, 48 + hud.width / 2, 58, alpha=prog(r, 0, 0.12))
        return frame
    return a, b, fn, False


# ================================================================ full-frame graphics (V1)
def _bg(key, t, r, D, z0=1.0, z1=1.05):
    return G.zoom_img(G.blurred(key, t), z0 + (z1 - z0) * prog(r, 0, D))


def _head(im, words, hl, y, a, size=64):
    if a > 0: place(im, G.rich(words, size, 'xbold', hl=set(hl)), W / 2, y, alpha=a)


def _c(ph, a, b=None, d=0.0):
    """cue inside a graphic's span (first match at/after its start)."""
    return cue(ph, after=a - 0.6) + d


def _illus(im, a=1.0):
    place(im, G.pill('ILLUSTRATION', 16, fill=PANEL, outline=PINK), W - 44 - 80, H - 46, alpha=a)


def _game_pill(g, size=24):
    return G.pill('GTA V', size, fill=(120, 94, 86), kind='black') if g == 5 else G.pill('GTA VI', size, fill=PINK, kind='black')


def meter_layer(val, w=760, h=34, label=True):
    """Change-meter bar: dark track, gradient fill to val %, ticks, glowing knob, number."""
    pad = 40; lay = Image.new('RGBA', (w + 2 * pad, h + 2 * pad + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0 = pad, pad
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=h // 2, fill=(30, 5, 6, 230), outline=(255, 255, 255, 60), width=2)
    fw = round(w * max(0.0, min(100.0, val)) / 100)
    if fw > h:
        g = G.hgrad(fw, h).copy(); m = Image.new('L', (fw, h)); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, h - 1], radius=h // 2, fill=255)
        g.putalpha(m); lay.alpha_composite(g, (x0, y0))
    for k in range(5):
        x = x0 + round(w * k / 4); d.line([(x, y0 + h + 8), (x, y0 + h + 18)], fill=(255, 255, 255, 120), width=3)
        if label: d.text((x, y0 + h + 22), str(k * 25), font=G.font('bold', 18), fill=(245, 228, 210), anchor='ma')
    kx = x0 + fw; ky = y0 + h // 2
    knob = blank().crop((0, 0, 1, 1))
    gl = Image.new('L', lay.size); ImageDraw.Draw(gl).ellipse([kx - 22, ky - 22, kx + 22, ky + 22], fill=255)
    lay.alpha_composite(G.glow(gl, 12)); d.ellipse([kx - 15, ky - 15, kx + 15, ky + 15], fill=WHITE + (255,), outline=PINK + (255,), width=5)
    return lay


def _verdict_word(v):
    return 'SMALL UPGRADE' if v < 40 else 'BIG UPGRADE' if v < 60 else 'MAJOR CHANGE' if v < 80 else 'REBUILT'


def _poly_area(p):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]))) / 2


SA_SHAPE = [(0.30, 0.00), (0.62, 0.05), (0.80, 0.22), (0.92, 0.30), (0.88, 0.50), (0.70, 0.62), (0.64, 0.80), (0.48, 1.00),
            (0.22, 0.92), (0.10, 0.70), (0.18, 0.48), (0.05, 0.30), (0.12, 0.10)]
LE_SHAPE = [(0.00, 0.02), (0.55, 0.00), (0.62, 0.08), (0.70, 0.06), (0.74, 0.20), (0.80, 0.38), (0.86, 0.58), (0.88, 0.74),
            (0.82, 0.90), (0.72, 0.99), (0.64, 0.93), (0.58, 0.79), (0.52, 0.63), (0.45, 0.49), (0.43, 0.31), (0.35, 0.19),
            (0.20, 0.15), (0.02, 0.14)]


def _shape(pts, size, cx, cy):
    return [(cx + (x - 0.5) * size, cy + (y - 0.5) * size) for x, y in pts]


def _person(h, w, col):
    """Simple standing figure: head, torso with shoulders, two legs. h = height, w = torso width."""
    lay = Image.new('RGBA', (w + 40, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx = (w + 40) / 2; hd = round(h * 0.16); y = 10
    d.ellipse([cx - hd / 2, y, cx + hd / 2, y + hd], fill=col); y += hd + 6
    th = round(h * 0.40)
    d.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + th], radius=round(min(w, th) * 0.32), fill=col)
    lw = max(12, round(w * 0.36)); ly = y + th - 8; lh = 10 + h - ly
    d.rounded_rectangle([cx - w / 2 + 4, ly, cx - w / 2 + 4 + lw, 10 + h], radius=lw // 2, fill=col)
    d.rounded_rectangle([cx + w / 2 - 4 - lw, ly, cx + w / 2 - 4, 10 + h], radius=lw // 2, fill=col)
    return lay


def watch_face(size, frac, run=True, col=None):
    """A stopwatch: ring, 60 ticks, crown button, a hand at frac of a turn, glowing rim."""
    k = 2; S = size * k; lay = Image.new('RGBA', (S, S + S // 6), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, cy, R = S / 2, S / 2 + S / 6, S * 0.44
    d.rounded_rectangle([cx - S * 0.07, cy - R - S * 0.17, cx + S * 0.07, cy - R - S * 0.05], radius=S * 0.03, fill=(235, 225, 245, 255))
    d.rectangle([cx - S * 0.025, cy - R - S * 0.07, cx + S * 0.025, cy - R + S * 0.01], fill=(235, 225, 245, 255))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=PANEL + (240,), outline=(col or PINK) + (255,), width=round(S * 0.035))
    for i in range(60):
        a = math.radians(i * 6 - 90); r0 = R * (0.80 if i % 5 == 0 else 0.87)
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * R * 0.93, cy + math.sin(a) * R * 0.93)],
               fill=(255, 255, 255, 230 if i % 5 == 0 else 120), width=round(S * (0.014 if i % 5 == 0 else 0.007)))
    if frac > 0:
        d.pieslice([cx - R * 0.74, cy - R * 0.74, cx + R * 0.74, cy + R * 0.74], -90, -90 + 360 * min(frac, 0.9999), fill=(col or PINK) + (90,))
    a = math.radians(frac * 360 - 90)
    d.line([(cx, cy), (cx + math.cos(a) * R * 0.78, cy + math.sin(a) * R * 0.78)], fill=WHITE + (255,), width=round(S * 0.022))
    d.ellipse([cx - S * 0.035, cy - S * 0.035, cx + S * 0.035, cy + S * 0.035], fill=(col or PINK) + (255,))
    out = lay.resize((size, size + size // 6), Image.LANCZOS)
    g = G.glow(out.getchannel('A'), 12, col or PINK, 0.45); g.alpha_composite(out); return g


def _ttl(im, words, hl, a, y=105, size=58):
    _head(im, words, hl, y, a, size)


def _icon_car(w=120, col=WHITE):
    lay = Image.new('RGBA', (w, round(w * 0.55)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); h = lay.height
    d.rounded_rectangle([0, h * 0.35, w - 1, h * 0.8], radius=h * 0.15, fill=col + (255,))
    d.polygon([(w * 0.2, h * 0.36), (w * 0.33, h * 0.05), (w * 0.68, h * 0.05), (w * 0.8, h * 0.36)], fill=col + (255,))
    for x in (0.25, 0.75): d.ellipse([w * x - h * 0.17, h * 0.62, w * x + h * 0.17, h * 0.96], fill=PANEL + (255,), outline=col + (255,), width=3)
    return lay


def _icon_walk(h=110, col=WHITE):
    lay = Image.new('RGBA', (round(h * 0.6), h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = lay.width; c = col + (255,); lw = max(4, round(h * 0.09))
    d.ellipse([w * 0.38, 0, w * 0.68, h * 0.2], fill=c)
    d.line([(w * 0.52, h * 0.22), (w * 0.45, h * 0.58)], fill=c, width=lw)
    d.line([(w * 0.45, h * 0.58), (w * 0.2, h * 0.98)], fill=c, width=lw); d.line([(w * 0.45, h * 0.58), (w * 0.72, h * 0.98)], fill=c, width=lw)
    d.line([(w * 0.5, h * 0.3), (w * 0.15, h * 0.5)], fill=c, width=lw); d.line([(w * 0.5, h * 0.3), (w * 0.85, h * 0.45)], fill=c, width=lw)
    return lay


def _stat_card(label, value, col=None, w=470, h=260, sub=None):
    pn, pad = G.panel(w, h, r=26, fill_a=228); lay = pn.copy()
    lay.alpha_composite(G.pill(label, 22, fill=col or PINK, kind='black'), (pad + 30, pad + 26))
    sz = 92
    while sz > 40 and G.text_layer(value, sz, 'black', grad=True, shadow=0.4).width > w - 50: sz -= 6
    big = G.text_layer(value, sz, 'black', grad=True, shadow=0.4); lay.alpha_composite(big, (pad + (w - big.width) // 2, pad + 92 + (92 - sz) // 2))
    if sub: st = G.text_layer(sub, 26, 'serif_i', shadow=0.4); lay.alpha_composite(st, (pad + (w - st.width) // 2, pad + h - 58))
    return lay


def g_three():
    a, b = SPANS['g_three']; D = b - a
    t_all = _c('Those three numbers', a); t_cant = _c("can't all be true", a)
    cards = [_stat_card('THE INTERNET', '35 MIN', RED, sub='to drive across gta vi'), _stat_card('GTA V', '~10 MIN', (120, 104, 168), sub='to drive across'),
             _stat_card('ROCKSTAR', '2×', VIOLET, sub='the size of gta v')]

    def fn(t):
        r = t - a; im = _bg('T1', 37.0, r, D)
        _ttl(im, ['three', 'numbers'], [1], prog(r, 0, 0.2))
        for i, c in enumerate(cards):
            u = out_back(prog(r, 0.1 + 0.22 * i, 0.45 + 0.22 * i))
            if u > 0: place(im, c, 400 + i * 560, 520, scale=0.75 + 0.25 * min(1, u), alpha=min(1, u))
        if t >= t_all:
            u = out_cubic(prog(t, t_all, t_all + 0.5)); lay = blank(); d = ImageDraw.Draw(lay)
            d.line([(150, 760), (150 + (W - 300) * u, 760)], fill=PINK + (255,), width=8)
            im.alpha_composite(G.glow(lay.getchannel('A'), 10)); im.alpha_composite(lay)
        if t >= t_cant:
            u = out_back(prog(t, t_cant, t_cant + 0.3)); place(im, G.pill("THEY CAN'T ALL BE TRUE", 34, fill=PANEL, outline=PINK, kind='black'), W / 2, 850,
                                                                  scale=max(0.01, min(1, u)), alpha=min(1, u))
        return im
    return a, b, fn, False


TESTS = [(10, 'what rockstar said'), (9, '"combined"'), (8, 'gta v baseline'), (7, 'the rumor'), (6, 'the math'),
         (5, 'the shape'), (4, 'the regions'), (3, 'the traffic'), (2, 'the shortcuts'), (1, 'the clock that matters')]


def g_grid():
    a, b = SPANS['g_grid']; D = b - a
    t_watch = _c('ends on the stopwatch', a)
    tiles = []
    for n, lab in TESTS:
        pn, pad = G.panel(470, 92, r=20, fill_a=225, stroke=2, glow_r=8); lay = pn.copy()
        lay.alpha_composite(G.pill(f'TEST {n}', 18, fill=PINK if n > 1 else VIOLET, kind='black'), (pad + 16, pad + 28))
        tl = G.text_layer(lab, 24, 'xbold', shadow=0.3); lay.alpha_composite(tl, (pad + 136, pad + 30)); tiles.append(lay)

    def fn(t):
        r = t - a; im = _bg('T2', 35.4, r, D)
        _ttl(im, ['10', 'tests'], [0], prog(r, 0, 0.2))
        for i, tl in enumerate(tiles):
            u = out_back(prog(r, 0.05 + i * 0.09, 0.35 + i * 0.09))
            if u > 0: place(im, tl, 340 + (i // 5) * 1240, 260 + (i % 5) * 140, scale=0.8 + 0.2 * min(1, u), alpha=min(1, u))
        fr = ((t - t_watch) / 3.0) % 1 if t >= t_watch else 0.0
        place(im, watch_face(380, fr), W / 2, 560, alpha=prog(r, 0.2, 0.5))
        return im
    return a, b, fn, False


def _outline(d, shape, size, cx, cy, fill, outline, width=5):
    p = _shape(shape, size, cx, cy); d.polygon(p, fill=fill, outline=outline, width=width); return p


def g_twice():
    a, b = SPANS['g_twice']; D = b - a
    t_sq = _c('square miles', a); t_dim = _c('dimensions', a); t_cmp = _c('a comparison', a)
    s5 = 330; area5 = _poly_area(_shape(SA_SHAPE, s5, 0, 0)); s6 = (2 * area5 / _poly_area(_shape(LE_SHAPE, 1, 0, 0))) ** 0.5

    def fn(t):
        r = t - a; im = _bg('T1', 37.2, r, D)
        _ttl(im, ['rockstar', 'gives', 'ratios'], [2], prog(r, 0, 0.2))
        lay = blank(); d = ImageDraw.Draw(lay)
        u5 = out_cubic(prog(r, 0.1, 0.5)); u6 = out_back(prog(r, 0.6, 1.2), 1.1)
        if u5 > 0: _outline(d, SA_SHAPE, s5 * u5, 520, 560, (140, 120, 190, 200), (235, 230, 250, 255))
        if u6 > 0: _outline(d, LE_SHAPE, s6 * max(0.01, u6), 1250, 590, PINK + (150,), WHITE + (255,))
        im.alpha_composite(G.glow(lay.getchannel('A'), 14, PINK, 0.5)); im.alpha_composite(lay)
        place(im, _game_pill(5, 26), 520, 820, alpha=u5); place(im, _game_pill(6, 26), 1250, 960, alpha=min(1, u6))
        for i, (lab, tt) in enumerate((('SQUARE MILES?', t_sq), ('DIMENSIONS?', t_dim))):
            if t >= tt:
                u = out_back(prog(t, tt, tt + 0.25)); c = G.pill(lab, 26, fill=PANEL, outline=RED, kind='black')
                place(im, c, 1640, 300 + i * 90, scale=max(0.01, min(1, u)), alpha=min(1, u))
                if t >= tt + 0.3:
                    ld = ImageDraw.Draw(im); v = prog(t, tt + 0.3, tt + 0.5); x0 = 1640 - c.width / 2 + 12
                    ld.line([(x0, 300 + i * 90), (x0 + (c.width - 24) * v, 300 + i * 90)], fill=RED + (255,), width=6)
        if t >= t_cmp:
            u = out_back(prog(t, t_cmp, t_cmp + 0.35)); place(im, G.text_layer('≈ 2× THE AREA', 54, 'black', grad=True, shadow=0.4), 1620, 520,
                                                                scale=max(0.01, min(1, u)), alpha=min(1, u))
        place(im, G.pill('SHAPES ILLUSTRATIVE · RATIO PER ROCKSTAR', 15, fill=PANEL, outline=PINK), W / 2, H - 46, alpha=prog(r, 0.3, 0.6))
        return im
    return a, b, fn, False


def g_combined():
    a, b = SPANS['g_combined']; D = b - a
    ts = [_c('GTA 4', a), _c('GTA Five and', a), _c('Red Dead 2 put together', a)]
    t_big = _c('Which sounds enormous', a)
    blocks = [('GTA IV', 0.32, (150, 140, 200)), ('GTA V', 0.62, (118, 25, 147)), ('RDR2', 0.66, (190, 70, 150))]
    s6 = 0.92

    def fn(t):
        r = t - a; im = _bg('LT', 3.0, r, D)
        _ttl(im, ['nearly', 'all', 'three', 'combined'], [3], prog(r, 0, 0.2))
        lay = blank(); d = ImageDraw.Draw(lay)
        merge = out_cubic(prog(t, t_big - 0.2, t_big + 0.6))
        for i, ((lab, sc, col), tt) in enumerate(zip(blocks, ts)):
            if t < tt: continue
            u = out_back(prog(t, tt, tt + 0.3)); size = 520 * sc * min(1, u)
            x = 360 + i * 420 + (1300 - (360 + i * 420)) * merge; y = 600 + (590 - 600) * merge
            d.rounded_rectangle([x - size / 2, y - size / 2, x + size / 2, y + size / 2], radius=24, fill=col + (round(220 * (1 - 0.6 * merge)),),
                                outline=WHITE + (255,), width=4)
            if merge < 0.5: place(lay, G.pill(lab, 22, fill=PANEL, outline=PINK, kind='black'), x, y + size / 2 + 34, alpha=1 - 2 * merge)
        if merge > 0:
            p = _shape(LE_SHAPE, 560 * s6 * merge, 1300, 590); d.polygon(p, fill=PINK + (round(140 * merge),), outline=WHITE + (255,), width=5)
            place(lay, _game_pill(6, 28), 1300, 920, alpha=merge)
        im.alpha_composite(G.glow(lay.getchannel('A'), 14, PINK, 0.4)); im.alpha_composite(lay)
        place(im, G.pill('ROCKSTAR TO EDGE · "NEARLY" · SIZES ILLUSTRATIVE', 15, fill=PANEL, outline=PINK), W / 2, H - 46, alpha=prog(r, 0.3, 0.6))
        return im
    return a, b, fn, False


def g_baseline():
    a, b = SPANS['g_baseline']; D = b - a
    t4 = _c('around four hours', a); t8 = _c('under eight minutes', a)
    MS = 600; base = Image.new('RGBA', (MS, MS), (0, 0, 0, 0)); d0 = ImageDraw.Draw(base)
    d0.rounded_rectangle([0, 0, MS - 1, MS - 1], radius=30, fill=(34, 80, 170, 255))
    pts = _shape(SA_SHAPE, 520, MS / 2, MS / 2); d0.polygon(pts, fill=(222, 206, 170, 255), outline=WHITE + (255,), width=4)
    route = [(MS * 0.42, MS * 0.88), (MS * 0.48, MS * 0.62), (MS * 0.58, MS * 0.42), (MS * 0.52, MS * 0.22), (MS * 0.40, MS * 0.08)]

    def fn(t):
        r = t - a; im = _bg('VG', 154.5, r, D)
        _ttl(im, ['los', 'santos', '→', 'paleto', 'bay'], [3, 4], prog(r, 0, 0.2))
        mp = base.copy(); d = ImageDraw.Draw(mp)
        u = out_cubic(prog(t, t8 - 1.0, t8 + 1.6)); seg = route[:1]
        L = sum(math.dist(p, q) for p, q in zip(route, route[1:])); acc = 0
        for p, q in zip(route, route[1:]):
            l = math.dist(p, q)
            if acc + l <= u * L: seg.append(q)
            else: f = max(0, (u * L - acc) / l); seg.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)); break
            acc += l
        if len(seg) > 1: d.line(seg, fill=PINK + (255,), width=12, joint='curve')
        for (x, y), nm in ((route[0], 'LOS SANTOS'), (route[-1], 'PALETO BAY')):
            d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=WHITE + (255,)); put(mp, G.pill(nm, 16, fill=PANEL, outline=PINK), round(x + 18), round(y - 14))
        place(im, mp, 520, 590, alpha=prog(r, 0, 0.3))
        if t >= t4 - 0.3:
            v = prog(t, t4 - 0.3, t4 + 0.6)
            place(im, _stat_card('IN THE STORY', '~4 HOURS', (120, 104, 168), sub="the game's own clock"), 1330, 380, alpha=v)
        if t >= t8 - 0.3:
            v = prog(t, t8 - 0.3, t8 + 0.3); place(im, _stat_card('REAL TIME', '< 8 MIN', PINK, sub='per the gta wiki'), 1330, 720, alpha=v)
            place(im, watch_face(150, prog(t, t8, t8 + 1.6) * 0.8), 1610, 720, alpha=v)
        return im
    return a, b, fn, False


def g_rumor():
    a, b = SPANS['g_rumor']; D = b - a
    t35 = _c('three and a half times', a); t12 = _c('about twelve times the area', a)
    base = 120

    def sq(d, cx, cy, side, col, a_):
        d.rectangle([cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2], fill=col + (round(70 * a_),), outline=col + (round(255 * a_),), width=5)

    def fn(t):
        r = t - a; im = _bg('PS', 21.4, r, D)
        _ttl(im, ['what', '35', 'minutes', 'needs'], [1, 2], prog(r, 0, 0.2))
        lay = blank(); d = ImageDraw.Draw(lay)
        cx, cy = 560, 600
        sq(d, cx, cy, base, (200, 190, 230), prog(r, 0.1, 0.4))
        put(lay, G.alpha_mul(G.pill('GTA V · 1×', 20, fill=PANEL, outline=PINK, kind='black'), prog(r, 0.1, 0.4)), round(cx - 70), round(cy + base / 2 + 14))
        if t >= t35:
            u = out_cubic(prog(t, t35, t35 + 1.0)); side = base * (1 + 2.5 * u)
            sq(d, cx + (side - base) / 2, cy - (side - base) / 2, side, RED, 1)
            put(lay, G.pill(f'{1 + 2.5 * u:.1f}× ACROSS', 24, fill=RED, kind='black'), round(cx + side - base / 2 - 220), round(cy - side + base / 2 - 60))
        if t >= t12:
            u = prog(t, t12, t12 + 0.3)
            place(lay, _stat_card('NEEDED FOR 35 MIN', '~12×', RED, sub='the area of gta v'), 1500, 420, alpha=u)
            place(lay, _stat_card('ROCKSTAR SAID', '2×', VIOLET, sub='the area of gta v'), 1500, 760, alpha=prog(t, t12 + 0.6, t12 + 0.9))
        im.alpha_composite(lay)
        return im
    return a, b, fn, False


def _pizza(dia, a_=1.0):
    S = int(dia) + 20; lay = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = S / 2; R = dia / 2
    d.ellipse([c - R, c - R, c + R, c + R], fill=(236, 170, 80, 255), outline=(190, 110, 50, 255), width=max(4, round(dia * 0.05)))
    d.ellipse([c - R * 0.86, c - R * 0.86, c + R * 0.86, c + R * 0.86], fill=(230, 90, 70, 255))
    for k in range(8):
        an = math.radians(k * 45); d.line([(c, c), (c + math.cos(an) * R * 0.86, c + math.sin(an) * R * 0.86)], fill=(190, 110, 50, 255), width=3)
    import random
    rnd = random.Random(int(dia))
    for _ in range(int(dia / 22)):
        rr = R * 0.75 * math.sqrt(rnd.random()); an = rnd.random() * 6.28; x, y = c + math.cos(an) * rr, c + math.sin(an) * rr
        d.ellipse([x - dia * 0.035, y - dia * 0.035, x + dia * 0.035, y + dia * 0.035], fill=(170, 30, 40, 255))
    return G.alpha_mul(lay, a_)


def g_pizza():
    a, b = SPANS['g_pizza']; D = b - a
    t_area = _c('twice the area', a); t_pz = _c('a large pizza', a); t41 = _c('forty-one percent', a); tsq = _c('square root of two', a)
    d1 = 300; d2 = d1 * 2 ** 0.5

    def fn(t):
        r = t - a; im = _bg('T1', 3.2, r, D)
        _ttl(im, ['area', 'is', 'not', 'distance'], [0, 3], prog(r, 0, 0.2))
        lay = blank(); d = ImageDraw.Draw(lay)
        if t < t_pz:                               # squares first: area 1 vs 2
            u = out_cubic(prog(t, t_area, t_area + 0.8))
            for cx, side, col, lab in ((560, 260, (200, 190, 230), '1× AREA'), (1300, 260 * (1 + 0.4142 * u), PINK, '2× AREA')):
                d.rectangle([cx - side / 2, 560 - side / 2, cx + side / 2, 560 + side / 2], fill=col + (90,), outline=col + (255,), width=6)
                put(lay, G.pill(lab, 22, fill=PANEL, outline=PINK, kind='black'), round(cx - 70), round(560 + side / 2 + 20))
        else:
            u = out_back(prog(t, t_pz, t_pz + 0.4), 1.2)
            place(lay, _pizza(d1), 560, 560, scale=max(0.01, min(1, u)), alpha=min(1, u))
            place(lay, _pizza(d2), 1300, 560, scale=max(0.01, min(1, u)), alpha=min(1, u))
            put(lay, G.alpha_mul(G.pill('1× AREA', 22, fill=PANEL, outline=PINK, kind='black'), min(1, u)), 490, 560 + round(d1 / 2) + 30)
            put(lay, G.alpha_mul(G.pill('2× AREA', 22, fill=PINK, kind='black'), min(1, u)), 1230, 560 + round(d2 / 2) + 30)
            if t >= t41:
                v = out_cubic(prog(t, t41, t41 + 0.6))
                for cx, dia in ((560, d1), (1300, d2)):
                    x0, x1 = cx - dia / 2, cx - dia / 2 + dia * v; d.line([(x0, 560), (x1, 560)], fill=WHITE + (255,), width=8)
                    d.polygon([(x1, 548), (x1 + 20, 560), (x1, 572)], fill=WHITE + (255,))
                place(lay, G.text_layer('+41% ACROSS', 64, 'black', grad=True, shadow=0.4), 1300, 290, alpha=v)
            if t >= tsq:
                place(lay, G.text_layer('√2 ≈ 1.41', 80, 'black', grad=True, shadow=0.4), W / 2 - 20, 900, alpha=prog(t, tsq, tsq + 0.3))
        im.alpha_composite(lay)
        return im
    return a, b, fn, False


def g_calc():
    a, b = SPANS['g_calc']; D = b - a
    t_car = _c('Eight to ten minutes in GTA Five', a); t_res = _c('gives you about eleven', a); t_walk = _c('And the walk lines up', a)
    t_wres = _c('is around sixty-eight', a)
    car, walk = _icon_car(150), _icon_walk(130)

    def row(im, t, y, icon, left, right, t0, t1, col):
        if t < t0: return
        u = prog(t, t0, t0 + 0.3); pn, pad = G.panel(1500, 200, r=28, fill_a=225); lay = pn.copy()
        lay.alpha_composite(icon, (pad + 40, pad + (200 - icon.height) // 2))
        lt = G.text_layer(left, 64, 'black', shadow=0.4); lay.alpha_composite(lt, (pad + 230, pad + 58))
        ex = G.text_layer('× 1.41  =', 56, 'xbold', fill=(255, 210, 230), shadow=0.4); lay.alpha_composite(ex, (pad + 260 + lt.width, pad + 66))
        if t >= t1:
            rt = G.text_layer(right, 76, 'black', grad=True, shadow=0.4); lay.alpha_composite(G.alpha_mul(rt, prog(t, t1, t1 + 0.25)), (pad + 300 + lt.width + ex.width, pad + 50))
        place(im, lay, W / 2, y, scale=0.94 + 0.06 * out_back(u), alpha=u)

    def fn(t):
        r = t - a; im = _bg('T2', 7.2, r, D)
        _ttl(im, ['check', 'it', 'against', 'gta', 'v'], [3, 4], prog(r, 0, 0.2))
        row(im, t, 420, car, '8–10 MIN', '11–14 MIN', t_car, t_res, PINK)
        row(im, t, 700, walk, '48 MIN', '~68 MIN', t_walk, t_wres, VIOLET)
        if t >= t_wres + 0.8:
            place(im, G.pill('MATCHES THE POST: ~11 DRIVE · ~70 WALK', 26, fill=PANEL, outline=PINK, kind='black'), W / 2, 930, alpha=prog(t, t_wres + 0.8, t_wres + 1.1))
        return im
    return a, b, fn, False


def g_shape():
    a, b = SPANS['g_shape']; D = b - a
    t_long = _c('A long, thin map', a); t_flor = _c('Stretch a map out like Florida', a)
    area = 300 * 300; rw, rh = 190, area / 190

    def fn(t):
        r = t - a; im = _bg('T1', 37.6, r, D)
        _ttl(im, ['same', 'area,', 'longer', 'drive'], [2, 3], prog(r, 0, 0.2))
        lay = blank(); d = ImageDraw.Draw(lay)
        u = prog(r, 0.1, 0.4)
        d.rectangle([560 - 150, 560 - 150, 560 + 150, 560 + 150], fill=(200, 190, 230, round(80 * u)), outline=(220, 210, 245, round(255 * u)), width=6)
        if t >= t_long:
            v = out_cubic(prog(t, t_long, t_long + 0.6))
            d.rectangle([1250 - rw / 2, 560 - rh / 2, 1250 + rw / 2, 560 + rh / 2], fill=PINK + (round(80 * v),), outline=PINK + (round(255 * v),), width=6)
            for (x0, y0, x1, y1), col in (((410, 710, 410 + 300 * v, 710 - 300 * v), WHITE), ((1250 - rw / 2, 560 + rh / 2, 1250 - rw / 2 + rw * v, 560 + rh / 2 - rh * v), WHITE)):
                d.line([(x0, y0), (x1, y1)], fill=col + (255,), width=6)
            put(lay, G.alpha_mul(G.pill('SAME AREA', 22, fill=PANEL, outline=PINK, kind='black'), v), 840, 540)
            place(lay, G.pill('LONGEST DRIVE: 1.0×', 22, fill=(120, 104, 168), kind='black'), 560, 770, alpha=v)
            place(lay, G.pill('LONGEST DRIVE: LONGER', 22, fill=PINK, kind='black'), 1250, 560 + rh / 2 + 40, alpha=v)
        if t >= t_flor:
            w_ = out_cubic(prog(t, t_flor, t_flor + 0.6)); p = _shape(LE_SHAPE, 440, 1640, 560)
            d.polygon(p, fill=PINK + (round(110 * w_),), outline=WHITE + (round(255 * w_),), width=4)
            top, bot = (1640 - 30, 560 - 200), (1640 + 80, 560 + 210)
            d.line([top, (top[0] + (bot[0] - top[0]) * w_, top[1] + (bot[1] - top[1]) * w_)], fill=WHITE + (255,), width=6)
            place(lay, G.pill('KALAGA → KEYS', 18, fill=PANEL, outline=PINK, kind='black'), 1640, 820, alpha=w_)
        im.alpha_composite(G.glow(lay.getchannel('A'), 10, PINK, 0.35)); im.alpha_composite(lay)
        return im
    return a, b, fn, False


REGIONS = [('VICE CITY', 'Vice City, the', (0.80, 0.58)), ('LEONIDA KEYS', 'the Leonida Keys', (0.62, 0.95)), ('GRASSRIVERS', 'Grassrivers, Port', (0.62, 0.70)),
           ('PORT GELLHORN', 'Port Gellhorn', (0.30, 0.08)), ('AMBROSIA', 'Ambrosia and Mount', (0.60, 0.25)), ('MOUNT KALAGA', 'Mount Kalaga National', (0.68, 0.08))]


def g_regions():
    a, b = SPANS['g_regions']; D = b - a
    pins = [(n, _c(ph, a), xy) for n, ph, xy in REGIONS]
    t_vc = _c('Vice City is the big one', a)
    MW, MH = 700, 760

    def fn(t):
        r = t - a; im = _bg('T2', 155.0, r, D)
        _ttl(im, ['six', 'regions'], [1], prog(r, 0, 0.2))
        lay = Image.new('RGBA', (MW, MH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle([0, 0, MW - 1, MH - 1], radius=30, fill=(34, 80, 170, 255))
        shape = [(40 + x * (MW - 80), 50 + y * (MH - 100)) for x, y in LE_SHAPE]; d.polygon(shape, fill=(222, 206, 170, 255), outline=WHITE + (255,), width=4)
        for name, tp, (px, py) in pins:
            if t < tp: continue
            X, Y = 40 + px * (MW - 80), 50 + py * (MH - 100)
            v = out_back(prog(t, tp, tp + 0.3), 2.0); yy = Y - 30 * (1 - min(1, v)); big = name == 'VICE CITY' and t >= t_vc
            rr = 18 + (10 * math.sin(r * 6) + 10 if big else 0)
            if big: d.ellipse([X - 70, Y - 70, X + 70, Y + 70], outline=PINK + (200,), width=6)
            d.ellipse([X - rr * 0.8, yy - 50, X + rr * 0.8, yy - 50 + rr * 1.6], fill=PINK + (255,), outline=WHITE + (255,), width=4)
            d.polygon([(X - 10, yy - 22), (X + 10, yy - 22), (X, yy)], fill=PINK + (255,))
            lb = G.pill(name, 18, fill=PANEL, outline=PINK); put(lay, G.alpha_mul(lb, min(1, v)), round(min(MW - lb.width - 8, max(8, X - lb.width / 2))), round(yy + 4))
        d.rounded_rectangle([0, 0, MW - 1, MH - 1], radius=30, outline=PINK + (255,), width=5)
        place(im, lay, 640, 590, alpha=prog(r, 0, 0.3))
        for i, (name, tp, _) in enumerate(pins):
            if t >= tp:
                u = out_back(prog(t, tp, tp + 0.3)); c = G.pill(f'{i + 1}  {name}', 28, fill=PINK if name == 'VICE CITY' else PANEL, outline=PINK, kind='black')
                put(im, G.alpha_mul(c, min(1, u)), 1180, 250 + i * 100)
        place(im, G.pill('MAP ILLUSTRATIVE · REGION NAMES PER ROCKSTAR', 15, fill=PANEL, outline=PINK), W / 2, H - 40, alpha=prog(r, 0.3, 0.6))
        return im
    return a, b, fn, False


def gauge(frac, label, w=460):
    S = w; lay = Image.new('RGBA', (S, int(S * 0.62)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); cx, cy, R = S / 2, S * 0.56, S * 0.44
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=(255, 255, 255, 60), width=26)
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 180 + 180 * frac, fill=PINK + (255,), width=26)
    an = math.radians(180 + 180 * frac); d.line([(cx, cy), (cx + math.cos(an) * R * 0.85, cy + math.sin(an) * R * 0.85)], fill=WHITE + (255,), width=8)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=PINK + (255,))
    tl = G.text_layer(label, 30, 'black', shadow=0.3); lay.alpha_composite(tl, (round(cx - tl.width / 2), round(cy - 120)))
    return lay


def g_traffic():
    a, b = SPANS['g_traffic']; D = b - a
    t15 = _c('a fifteen minute crossing', a); t20 = _c('something like twenty', a); tred = _c('stopped at the lights', a); t35 = _c('thirty-five minute rumor', a)

    def fn(t):
        r = t - a; im = _bg('T1', 33.2, r, D)
        _ttl(im, ['traffic', 'costs', 'time'], [0], prog(r, 0, 0.2))
        sp = 1.0 - 0.33 * out_cubic(prog(t, t15, t20)) - 0.3 * out_cubic(prog(t, tred, t35))
        pn, pad = G.panel(560, 380, r=28, fill_a=225); lay = pn.copy(); lay.alpha_composite(gauge(sp, f'AVG SPEED {round(sp * 100)}%'), (pad + 50, pad + 60))
        place(im, lay, 480, 470, alpha=prog(r, 0, 0.3))
        # timeline 0-40 min with markers
        tl = blank(); d = ImageDraw.Draw(tl); x0, x1, y = 820, 1800, 470
        d.rounded_rectangle([x0, y - 10, x1, y + 10], radius=10, fill=(255, 255, 255, 60))
        X = lambda m: x0 + (x1 - x0) * m / 40
        for m in (0, 10, 20, 30, 40):
            d.line([(X(m), y + 14), (X(m), y + 30)], fill=(255, 255, 255, 140), width=3); d.text((X(m), y + 36), f'{m}', font=G.font('bold', 22), fill=(230, 220, 245), anchor='ma')
        im.alpha_composite(tl)
        for lab, m, tt, col in (('GTA DRIVING ~15', 15, t15, VIOLET), ('NORMAL DRIVING ~20', 20, t20, PINK), ('EVERY RED LIGHT ~35', 35, t35, RED)):
            if t < tt: continue
            u = out_back(prog(t, tt, tt + 0.3)); dd = ImageDraw.Draw(im)
            dd.ellipse([X(m) - 18, y - 18, X(m) + 18, y + 18], fill=col + (255,), outline=WHITE + (255,), width=4)
            c = G.pill(lab, 22, fill=col, kind='black'); place(im, c, X(m), y - 70 - 70 * [15, 20, 35].index(m), scale=max(0.01, min(1, u)), alpha=min(1, u))
        if t >= tred:                               # a traffic light
            on = int((t - tred) * 2) % 3; tlg = Image.new('RGBA', (120, 300), (0, 0, 0, 0)); dl = ImageDraw.Draw(tlg)
            dl.rounded_rectangle([10, 0, 110, 290], radius=26, fill=(20, 8, 40, 255), outline=WHITE + (200,), width=4)
            for k, c in enumerate(((236, 44, 92), (255, 190, 90), (120, 220, 160))):
                dl.ellipse([30, 20 + k * 90, 90, 80 + k * 90], fill=c + (255 if k == on else 60,))
            place(im, tlg, 1300, 820, alpha=prog(t, tred, tred + 0.3), scale=0.8)
        return im
    return a, b, fn, False


def g_transit():
    a, b = SPANS['g_transit']; D = b - a
    t_tr = _c('Trains on timetables', a); t_bus = _c('buses on routes', a); t_ppl = _c('and people to talk to', a)

    def fn(t):
        r = t - a; im = _bg('LT', 27.4, r, D)
        _ttl(im, ['getting', 'around'], [1], prog(r, 0, 0.2))
        lay = blank(); d = ImageDraw.Draw(lay)
        lines = [('TRAIN', t_tr, [(260, 380), (700, 380), (980, 520), (1660, 520)], PINK), ('BUS', t_bus, [(260, 700), (620, 620), (1100, 760), (1660, 690)], VIOLET)]
        for name, tt, pts, col in lines:
            if t < tt: continue
            u = out_cubic(prog(t, tt, tt + 0.8)); L = sum(math.dist(p, q) for p, q in zip(pts, pts[1:])); acc = 0; seg = pts[:1]
            for p, q in zip(pts, pts[1:]):
                l = math.dist(p, q)
                if acc + l <= u * L: seg.append(q)
                else: f = max(0, (u * L - acc) / l); seg.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)); break
                acc += l
            d.line(seg, fill=col + (255,), width=16, joint='curve')
            for p in pts:
                if math.dist(pts[0], p) <= u * L + 1: d.ellipse([p[0] - 18, p[1] - 18, p[0] + 18, p[1] + 18], fill=WHITE + (255,), outline=col + (255,), width=6)
            if u >= 1:                                # a vehicle running the route on a timetable
                k = ((t - tt) / 4.0) % 1; pos = k * L; acc = 0
                for p, q in zip(pts, pts[1:]):
                    l = math.dist(p, q)
                    if acc + l >= pos: f = (pos - acc) / l; x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f; break
                    acc += l
                d.rounded_rectangle([x - 34, y - 20, x + 34, y + 20], radius=10, fill=col + (255,), outline=WHITE + (255,), width=4)
            put(lay, G.pill(name, 22, fill=col, kind='black'), pts[0][0] - 20, pts[0][1] - 70)
        im.alpha_composite(G.glow(lay.getchannel('A'), 10, PINK, 0.35)); im.alpha_composite(lay)
        sw = ImageDraw.Draw(im); on = t >= t_ppl                       # RIDE / SKIP toggle
        pn, pad = G.panel(420, 120, r=60, fill_a=230); tg = pn.copy(); td = ImageDraw.Draw(tg)
        kx = pad + 70 + (280 * out_cubic(prog(t, t_ppl, t_ppl + 0.3)) if on else 0)
        td.text((pad + 70, pad + 60), 'RIDE', font=G.font('black', 30), fill=WHITE, anchor='mm'); td.text((pad + 350, pad + 60), 'SKIP', font=G.font('black', 30), fill=WHITE, anchor='mm')
        td.ellipse([kx - 52, pad + 8, kx + 52, pad + 112], outline=PINK + (255,), width=6)
        place(im, tg, W / 2, 930, alpha=prog(r, 0.3, 0.6))
        return im
    return a, b, fn, False


def g_explore():
    a, b = SPANS['g_explore']; D = b - a
    items = [('170+ SPECIES', 'a hundred and seventy'), ('GYMS', 'gyms'), ('KAYAKS', 'kayaks'), ('MINI GOLF', 'mini golf'), ('RACES', 'races'),
             ('A ZOO', 'a zoo'), ('A CITY 2× LOS SANTOS', 'and a whole city')]
    ts = [_c(ph, a) for _, ph in items]

    def fn(t):
        r = t - a; im = _bg('T2', 141.0, r, D)
        _ttl(im, ['things', 'that', 'stop', 'the', 'clock'], [2, 4], prog(r, 0, 0.2))
        fr = (r / 1.2) % 1
        place(im, watch_face(420, fr), 470, 600, alpha=prog(r, 0, 0.3))
        for i, ((lab, _), tt) in enumerate(zip(items, ts)):
            if t < tt: continue
            u = out_back(prog(t, tt, tt + 0.3)); c = G.pill(lab, 34, fill=PINK if i == len(items) - 1 else PANEL, outline=PINK, kind='black')
            place(im, c, 1240 + (i % 2) * 70, 250 + i * 100, scale=max(0.01, min(1, u)), alpha=min(1, u))
        return im
    return a, b, fn, False


def g_verdict():
    a, b = SPANS['g_verdict']; D = b - a
    t_yes = _c('Yes.', a); t_land = _c('About twice the land', a); t_wide = _c('forty percent wider', a)
    t_long = _c('somewhere between fifteen', a); t_not = _c('Not thirty-five', a)
    rows = [('LAND', '2× GTA V', t_land), ('ACROSS', '+40%', t_wide), ('LONGEST DRIVE', '15–20 MIN', t_long)]
    board = [G.text_layer(f'{n} · {lab.lower()}: {val.lower()}', 24, 'bold', shadow=0.4) for n, (lab, val) in sorted(E.READOUT.items(), reverse=True)]

    def fn(t):
        r = t - a; im = _bg('T1', 3.2, r, D)
        # the answer goes into the headline ("bigger? yes."), never as a big centre pop-up word
        if t < t_yes: _ttl(im, ['bigger?'], [0], prog(r, 0, 0.2), size=70)
        else: _ttl(im, ['bigger?', 'yes.'], [1], 1.0, size=70)
        dim = prog(t, t_land - 0.45, t_land)               # the test list is fully gone before the stat cards land
        for i, bl in enumerate(board):
            u = prog(r, 0.05 + i * 0.08, 0.25 + i * 0.08) * (1 - dim)
            put(im, G.alpha_mul(bl, u), 200 + (i // 5) * 800, 240 + (i % 5) * 70)
        for i, (lab, val, tt) in enumerate(rows):
            if t < tt: continue
            u = out_back(prog(t, tt, tt + 0.35)); c = _stat_card(lab, val, PINK if i < 2 else VIOLET, w=520, h=240)
            place(im, c, 360 + i * 600, 560, scale=0.8 + 0.2 * min(1, u), alpha=min(1, u))
        if t >= t_not:
            c = G.pill('NOT 35 MIN', 40, fill=PANEL, outline=RED, kind='black')
            place(im, c, W / 2, 820, alpha=prog(t, t_not, t_not + 0.35))
        return im
    return a, b, fn, False


def xpost(name):
    """X post insert through the X Posts tool on the user's purple-pink gradient (theme 'pp'), sized to its slot."""
    a, b = SPANS[name]
    sys.path.insert(0, 'D:/GTA6/X Posts/tools')
    import xpost as XP
    cfg = dict(next(c for c in XP.load_cfg() if c['id'] == E.XPOSTS[name])); cfg['dur'] = b - a
    frame, dur, _ = XP.make_frame_fn(cfg, 'pp', False)
    return a, b, (lambda t: frame(t - a)), False


# ================================================================ stopwatch readout at the end of every test
def meter(n):
    p = f'p{12 - n:02d}'; a = cue(E.WATCH_CUE, sec=p) - 0.1
    nxt = E.card_spans()[n - 1][0] if n > 1 else SEC['p12']['start'] - 0.06
    dur = min(3.4, nxt - 0.02 - a)                    # gone before the next number card comes in
    lab, val = E.READOUT[n]
    ttl = G.pill(f'STOPWATCH · TEST {n}', 22, fill=PINK, kind='black', dot=True)
    lt = G.pill(lab, 24, fill=VIOLET, kind='black')
    vs = 104; vt = G.text_layer(val, vs, 'black', grad=True, shadow=0.4)
    while vt.width > 800 and vs > 56:                  # long values ("2x LOS SANTOS") shrink to stay inside the panel
        vs -= 4; vt = G.text_layer(val, vs, 'black', grad=True, shadow=0.4)
    vy = 132 + (104 - vs) * 0.55                       # keep the smaller value sitting on the same baseline area

    def fn(t):
        im = blank(); r = t - a; al = min(prog(r, 0, 0.18), 1 - prog(r, dur - 0.22, dur))
        spin = min(1.0, r / 1.0); fr = (spin * 1.6) % 1 if r < 1.0 else 0.62
        pn, pad = G.panel(1120, 270, r=30, fill_a=252); lay = pn.copy()   # near-opaque: bright signs in the footage don't show through
        lay.alpha_composite(watch_face(210, fr), (pad + 30, pad + 10))
        lay.alpha_composite(ttl, (pad + 290, pad + 30)); lay.alpha_composite(lt, (pad + 290, pad + 92))
        if r > 0.85: lay.alpha_composite(G.alpha_mul(vt, prog(r, 0.85, 1.05)), (pad + 290, round(pad + vy)))
        place(im, lay, W / 2, 560, scale=0.9 + 0.1 * out_back(prog(r, 0, 0.3)), alpha=al)
        return im
    return a, a + dur, fn, True


def _tick(grey=False):
    lay = Image.new('RGBA', (90, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([5, 5, 85, 85], fill=((130, 100, 92) if grey else GREEN) + (255,), outline=WHITE + (255,), width=4)
    d.line([(26, 47), (40, 61), (64, 31)], fill=WHITE + (255,), width=9, joint='curve'); return lay


def _panel_pic(img, w, h, label, sub=None):
    fr = G.framed(img, w, h, r=14, stroke=5)
    lab = G.pill(label, 26, fill=PINK, dot=True)
    out = Image.new('RGBA', (max(fr.width, lab.width), fr.height + lab.height + 8), (0, 0, 0, 0))
    out.alpha_composite(lab, ((out.width - lab.width) // 2, 0)); out.alpha_composite(fr, ((out.width - fr.width) // 2, lab.height + 8))
    return out


def _stamp_layer(text, color='pink', size=64, rot=-7):
    col = PINK if color == 'pink' else RED
    f = G.font('black', size); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), text, font=f); w, h = r - l + 70, b - t + 44
    lay = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], radius=12, outline=col + (255,), width=8, fill=(20, 4, 30, 150))
    d.text((20 + 35 - l, 20 + 22 - t), text, font=f, fill=col + (255,))
    g = G.glow(lay.getchannel('A'), 14, col, 0.7); g.alpha_composite(lay)
    return g.rotate(rot, expand=True, resample=Image.BICUBIC)


def _quote_panel(text, attr, hl, w):
    words = text.split(); f = G.font('serif_i', 44); lines, cur = [], []
    d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    for i, wd in enumerate(words):
        if cur and d0.textlength(' '.join(x for _, x in cur + [(i, wd)]), font=f) > w - 120: lines.append(cur); cur = []
        cur.append((i, wd))
    lines.append(cur)
    lays = [G.rich([x for _, x in ln], 44, 'serif_i', hl={j for j, (i, _) in enumerate(ln) if i in hl}, shadow=0.3) for ln in lines]
    h = 110 + sum(l.height + 6 for l in lays) + 60
    pn, pad = G.panel(w, h, r=24, fill_a=215)
    qm = G.text_layer('“', 120, 'serif_bi', grad=True, shadow=0); pn.alpha_composite(qm, (pad + 30, pad - 10))
    y = pad + 95
    for l in lays: pn.alpha_composite(l, (pad + 50, y)); y += l.height + 6
    at = G.text_layer(attr, 22, 'xbold', fill=PINK, shadow=0); ImageDraw.Draw(pn).line([(pad + 52, y + 32), (pad + 92, y + 32)], fill=PINK + (255,), width=3)
    pn.alpha_composite(at, (pad + 104, y + 18))
    return pn


def still(name):
    """B-roll image: an official Rockstar still, or (gr_KEY_T) a frame grab of a trailer / GTA V video, with a slow push or pull
    whose direction and focus change from image to image."""
    a, b = SPANS[name]; D = b - a
    if name.startswith('gr_'):
        _, key, ts = name.split('_', 2); ts = float(ts)
        img = G.tframe(key, ts).convert('RGBA'); pill = G.pill(G.tc(key, ts), 18, fill=PANEL, outline=PINK, dot=True); px, py = 44, 40
    else:
        img = G.cover(Image.open(f'{E.STILLS}/{name}.jpg').convert('RGB'), W, H).convert('RGBA')
        pill = G.pill('OFFICIAL ROCKSTAR SCREENSHOT', 18, fill=PANEL, outline=PINK); px, py = 48, 58 - pill.height // 2
    k = sum(map(ord, name)); z0, z1 = (1.0, 1.07) if k % 2 == 0 else (1.07, 1.0)
    cx, cy = (0.38, 0.5, 0.62)[k % 3], (0.4, 0.5)[k % 2]

    def fn(t):
        u = in_out(prog(t - a, 0, D)); fr = G.zoom_img(img, z0 + (z1 - z0) * u, cx, cy); put(fr, pill, px, py); return fr
    return a, b, fn, False


# ================================================================ overlay clips
def stamp(i):
    p, ph, txt, col, dur, x, y, rot = E.STAMPS[i]; a = cue(ph, sec=p) - 0.05; lay = _stamp_layer(txt, col, 70, rot)

    def fn(t):
        im = blank(); u = prog(t, a, a + 0.14); k = 1 - prog(t, a + dur - 0.25, a + dur)
        place(im, lay, x, y, scale=1.7 - 0.7 * u, alpha=min(u, k)); return im
    return a, a + dur, fn, True


def likes(i):
    p, ph, dur = E.LIKES[i]; a = cue(ph, sec=p) - 0.1

    def mk(lbl, on):
        return G.pill(('♥ ' if lbl == 'LIKE' else '♪ ') + lbl, 26, fill=PINK if on else PANEL, outline=PINK)
    L0, L1, S0, S1 = mk('LIKE', 0), mk('LIKE', 1), mk('SUBSCRIBE', 0), mk('SUBSCRIBE', 1)
    cur = Image.new('RGBA', (40, 52), (0, 0, 0, 0)); ImageDraw.Draw(cur).polygon([(4, 2), (4, 42), (14, 32), (22, 50), (30, 46), (22, 29), (36, 29)], fill=WHITE, outline=(0, 0, 0))
    lx, sx, y = W / 2 - 150, W / 2 + 120, 930

    def fn(t):
        r = t - a; im = blank(); al = min(prog(r, 0, 0.2), 1 - prog(r, dur - 0.3, dur))
        place(im, L1 if r > 0.9 else L0, lx, y, scale=1 + 0.08 * (0.9 < r < 1.05), alpha=al)
        place(im, S1 if r > 1.7 else S0, sx, y, scale=1 + 0.08 * (1.7 < r < 1.85), alpha=al)
        cx = lx + 40 + (sx - lx) * in_out(prog(r, 1.1, 1.6)); cy = y + 20 + 60 * (1 - in_out(prog(r, 0.3, 0.85)))
        place(im, cur, cx, cy, alpha=al); return im
    return a, a + dur, fn, True


# ================================================================ PNG overlays
def pngs():
    blocked = E.blocked_spans()
    inside = lambda s, e: any(x0 - 0.05 < (s + e) / 2 < x1 + 0.05 or (s < x1 and e > x0 and min(e, x1) - max(s, x0) > 0.4 * (e - s)) for x0, x1 in blocked)
    meta = {'captions': [], 'quotes': [], 'pills': [], 'tags': []}
    # captions: one PNG per typing state
    for ci, (s, e, txt, hl) in enumerate(E.captions()):
        if inside(s, e): continue
        words = txt.split(); n = len(words); step = max(0.2, min(0.11 * 1, (e - s) * 0.35 / max(1, n)))
        states = []
        for k in range(1, n + 1):
            t0 = s + (k - 1) * step; states.append(t0)
        merged = []
        for k, t0 in enumerate(states):
            if merged and t0 - merged[-1][0] < 0.2: merged[-1] = (merged[-1][0], k + 1)
            else: merged.append((t0, k + 1))
        for j, (t0, k) in enumerate(merged):
            t1 = merged[j + 1][0] if j + 1 < len(merged) else e
            im = blank(); lay = G.rich(words[:k], 54, 'bold', hl=set(i for i in hl if i < k), shadow=0.55)
            put(im, lay, round(W / 2 - G.rich(words, 54, 'bold', hl=set(hl), shadow=0.55).width / 2), 905)
            pth = f'{OUT}/cap_{ci:03d}_{j}.png'; im.save(pth); meta['captions'].append((round(t0, 3), round(t1, 3), pth))
    for qi, (p, ph, q, attr, hl, dur) in enumerate(E.QUOTES):
        s = cue(ph, sec=p); pn = _quote_panel(q, attr, set(hl), 900)
        im = blank(); place(im, pn, W / 2, 330); pth = f'{OUT}/quote_{qi}.png'; im.save(pth); meta['quotes'].append((round(s, 3), round(s + dur, 3), pth))
    posts = [(s, e) for s, e, k, src, i in E.SHOTS if src.startswith('xp_')]
    for pi, (p, ph, txt, dur) in enumerate(E.PILLS):
        s = cue(ph, sec=p)
        if any(s < x1 and s + dur > x0 for x0, x1 in posts): continue        # the X post already shows the source
        im = blank(); pl = G.pill(txt, 30, fill=PANEL, outline=PINK, kind='xbold'); place(im, pl, W / 2, 175)
        pth = f'{OUT}/pill_{pi}.png'; im.save(pth); meta['pills'].append((round(s, 3), round(s + dur, 3), pth))
    # source tags on every live trailer clip
    for s, e, k, src, inn in E.SHOTS:
        if k != 'vid' or e - s < 1.2: continue
        cs = [(x0, x1) for x0, x1 in blocked if x0 < e and x1 > s]
        segs = [(s, e)]
        for x0, x1 in cs:
            segs = [(a, b) for a0, b0 in segs for a, b in ((a0, min(b0, x0)), (max(a0, x1), b0)) if b - a > 0.6]
        for a0, b0 in segs:
            lab = G.tc(src, inn + (a0 - s)); safe = lab.replace(' ', '_').replace('·', '').replace(':', '-').replace('.', '_')
            pth = f'{OUT}/tag_{safe}.png'
            if not os.path.exists(pth):
                im = blank(); pl = G.pill(lab, 18, fill=PANEL, outline=PINK, dot=True); put(im, pl, 44, 40); im.save(pth)
            meta['tags'].append((round(a0, 3), round(b0, 3), pth))
    json.dump(meta, open(f'{E.ROOT}/work/overlays.json', 'w'), indent=0)
    print({k: len(v) for k, v in meta.items()})


# ================================================================ registry + runner
def jobs():
    j = {}
    for n in range(1, E.NITEMS + 1): j[f'c_{n}'] = ('card', n); j[f'm_{n}'] = ('meter', n)
    for name in FINDS:
        if name in SPANS: j[name] = ('find', name)
    for g in ('g_three', 'g_grid', 'g_twice', 'g_combined', 'g_baseline', 'g_rumor', 'g_pizza', 'g_calc', 'g_shape', 'g_regions',
              'g_traffic', 'g_transit', 'g_explore', 'g_verdict'):
        if g in SPANS: j[g] = ('gfx', g)
    for g in E.XPOSTS:
        if g in SPANS: j[g] = ('xpost', g)
    for s in SPANS:
        if s[0].isupper() or s.startswith('gr_'): j[s] = ('still', s)
    for i in range(len(E.STAMPS)): j[f's_{i}'] = ('stamp', i)
    for i in range(len(E.LIKES)): j[f'l_{i}'] = ('likes', i)
    return j


JOBS = jobs()


def build(name):
    kind, arg = JOBS[name]
    if kind == 'card': return card(arg)
    if kind == 'find': return find(arg)
    if kind == 'gfx': return globals()[arg]()
    if kind == 'still': return still(arg)
    if kind == 'xpost': return xpost(arg)
    if kind == 'meter': return meter(arg)
    if kind == 'stamp': return stamp(arg)
    if kind == 'likes': return likes(arg)


def run(name):
    a, b, fn, alpha = build(name)
    n = max(1, round((b - a) * FPS)); ext = 'mov' if alpha else 'mp4'
    enc = (['-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0'] if alpha else
           ['-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p'])
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba' if alpha else 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', *enc, '-r', str(FPS), f'{OUT}/{name}.{ext}'], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(fn(a + i / FPS).convert('RGBA' if alpha else 'RGB').tobytes())
    p.stdin.close(); p.wait()
    return f'{name}: {a:.2f}-{b:.2f} ({n} frames)'


def preview(name, ts, out):
    a, b, fn, alpha = build(name)
    tiles = []
    for u in ts:
        t = a + (b - a) * u; im = fn(t)
        if alpha:
            bg = G.tframe('T1', 31.5).convert('RGBA'); bg.alpha_composite(im); im = bg
        tiles.append(im.convert('RGB').resize((640, 360)))
    S = Image.new('RGB', (640 * len(tiles), 360))
    for i, t in enumerate(tiles): S.paste(t, (i * 640, 0))
    S.save(out, quality=85)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == 'pngs': pngs(); sys.exit()
    if args and args[0] == 'preview':
        preview(args[1], [float(x) for x in args[3].split(',')], args[2]); sys.exit()
    names = args or list(JOBS)
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(run, names): print(r, flush=True)
