"""Phrase captions in the reference style: dark rounded pill with a thin green outline, a green marker
icon on the left, white text, key words in bright green. One PNG per caption; the builder fades each in.
Writes anim/cap_NNN.png and work/captions.json [(start, end, png)]."""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, 'D:/GTA6/Day One/tools')
import kutz as K  # noqa: E402
from cues import WORDS  # noqa: E402

OUT = 'D:/GTA6/10 Things/anim'; W, H = 1920, 1080
GREEN, PILL, OUTLINE, WHITE = (255, 94, 170), (26, 12, 24), (214, 64, 146), (255, 255, 255)  # GTA VI pink
SIZE = 50
HL = {'gta', 'leonida', 'vice', 'city', 'lucia', 'jason', 'rockstar', 'november', '19th', 'thirteen', 'twice', 'six', 'ten',
      'grassrivers', 'keys', 'kalaga', 'gellhorn', 'ambrosia', 'alligators', 'airboat', 'airboating', 'storms', 'hurricanes',
      'rainbow', 'legendary', 'rare', 'discoverable', 'species', 'birds', 'mammals', 'base', 'jumping', 'gyms', 'billiards',
      'golf', 'kayaking', 'scuba', 'jet', 'skis', 'zoo', 'racing', 'race', 'street', 'off-road', 'internet', 'online',
      'night', 'neon', 'dates', 'hikes', 'cal', "dre'quan", 'dimez', 'brian', 'morgan', 'arthur', 'preload', 'playstation',
      'xbox', 'pc', 'hundred', 'seventy', 'sixty', 'thirty', 'wind', 'storm', 'manatees', 'flamingos', 'pelicans', 'iguanas',
      'mountain', 'feed', 'video', 'viral', 'confirmed', 'everglades', 'florida', 'boss', 'swamp', 'ferris', 'sahara', 'arena'}


def norm(w): return re.sub(r"[^a-z0-9'\-]", '', w.lower())


def groups():
    out, cur = [], []
    for i, w in enumerate(WORDS):
        if cur and (w['p'] != cur[-1]['p'] or w['s'] - cur[-1]['e'] > 0.55):
            out.append(cur); cur = []
        cur.append(w)
        txt = ' '.join(x['w'] for x in cur)
        end_sent = w['w'].rstrip('"\u201d').endswith(('.', '?', '!'))
        soft = w['w'].endswith((',', ';', ':')) and len(cur) >= 3
        if end_sent or soft or len(cur) >= 7 or len(txt) >= 40:
            out.append(cur); cur = []
    if cur: out.append(cur)
    merged = []
    for g in out:
        if merged and len(g) <= 2 and g[0]['p'] == merged[-1][-1]['p'] and len(merged[-1]) + len(g) <= 9                 and g[0]['s'] - merged[-1][-1]['e'] < 0.5:
            merged[-1] = merged[-1] + g
        else: merged.append(g)
    return merged


def icon(h):
    im = Image.new('RGBA', (int(h * 0.55), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = im.width / 2
    d.line([(cx, h * 0.12), (cx, h * 0.88)], fill=GREEN + (255,), width=max(3, h // 18))
    r = h * 0.17; d.ellipse([cx - r, h / 2 - r, cx + r, h / 2 + r], fill=PILL + (255,), outline=GREEN + (255,), width=max(3, h // 16))
    r2 = r * 0.42; d.ellipse([cx - r2, h / 2 - r2, cx + r2, h / 2 + r2], fill=GREEN + (255,))
    return im


def render(words):
    f = K.font('semi', SIZE); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    toks = [w['w'] for w in words]
    space = d0.textlength(' ', font=f)
    widths = [d0.textlength(t, font=f) for t in toks]
    tw = sum(widths) + space * (len(toks) - 1)
    ph = round(SIZE * 1.75); ic = icon(round(ph * 0.72)); pad = round(SIZE * 0.5)
    pw = int(pad + ic.width + pad * 0.6 + tw + pad)
    im = Image.new('RGBA', (pw + 40, ph + 40), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([20, 26, 20 + pw, 26 + ph], radius=ph * 0.28, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + pw, 20 + ph], radius=ph * 0.28, fill=PILL + (225,), outline=OUTLINE + (255,), width=3)
    im.alpha_composite(ic, (20 + pad, 20 + (ph - ic.height) // 2))
    x = 20 + pad + ic.width + pad * 0.6; y = 20 + ph / 2
    for t, w in zip(toks, widths):
        col = GREEN if norm(t).strip('-') in HL or re.search(r'\d', t) else WHITE
        d.text((x, y), t, font=f, fill=col + (255,), anchor='lm'); x += w + space
    return im


def main(skip_spans):
    gs = groups(); caps = []
    for i, g in enumerate(gs):
        s, e = g[0]['s'] - 0.05, g[-1]['e'] + 0.15
        if i + 1 < len(gs): e = min(max(e, min(gs[i + 1][0]['s'] - 0.05, e + 0.5)), gs[i + 1][0]['s'] - 0.03)
        if any(a - 0.05 < (s + e) / 2 < b + 0.05 for a, b in skip_spans): continue
        for a, b in skip_spans:                      # trim against cards
            if s < a < e: e = a - 0.02
            if s < b < e: s = b + 0.02
        if e - s < 0.35: continue
        p = f'{OUT}/cap_{i:03d}.png'; render(g).save(p); caps.append((round(s, 3), round(e, 3), p))
    json.dump(caps, open('D:/GTA6/10 Things/work/captions.json', 'w'))
    print(len(caps), 'captions')


if __name__ == '__main__':
    sys.path.insert(0, 'D:/GTA6/10 Things')
    import edit10 as E
    main(sorted(E.card_spans().values()))
