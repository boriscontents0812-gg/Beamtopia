"""Animated X post cards with a highlighter sweep (the Hazard-style news insert) for Theft Beam.

Pull posts first:   node fetch_posts.mjs            (reads ../posts.json, fills ../posts/<id>/)
Then render:        python xpost.py [id ...] [--theme vi|tb|blue|neon]  (default vi: GTA VI sunset; tb: Theft Beam banner) [--alpha] [--still SECONDS] [--sheet]

../posts.json is a list of {"id": "...", "highlight": ["exact phrase", ...], "dur": optional seconds,
"text": optional full-text override (long posts are cut by X's embed feed, so they end in "Show more")}.
Output: ../out/NN_<handle>_<id>.mp4 (1920x1080, 30fps, H.264). --alpha gives a ProRes 4444 .mov with only the
card + shadow on transparency. --still renders one PNG per post at that time into ../out/stills/.
--sheet builds ../out/contact_sheet.jpg from the end frame of every post.
"""
import html
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS, OUT = os.path.join(ROOT, 'posts'), os.path.join(ROOT, 'out')
W, H, FPS = 1920, 1080, 30
SS = 2                                   # card is drawn at 2x and scaled down per frame (crisp text)
FONTS = 'C:/Windows/Fonts/'

# X "Lights out" palette
CARD, BORDER = (0, 0, 0, 255), (47, 51, 54, 255)
TEXT, DIM, LINK = (231, 233, 234, 255), (113, 118, 123, 255), (29, 155, 240, 255)
BLUE_CHECK, GOLD_CHECK = (29, 155, 240, 255), (230, 184, 32, 255)

# layout, in 1x design pixels
CW, PAD, AV = 1100, 46, 94
BODY, LH = 37, 52
HL_START, HL_SPEED, HL_GAP = 0.75, 850.0, 0.45    # highlight: start time, px/s sweep speed, pause between phrases


def u(x): return int(round(x * SS))


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(FONTS + name, u(size))


def F_REG(s): return font('segoeui.ttf', s)
def F_BOLD(s): return font('segoeuib.ttf', s)
def F_EMO(s): return font('seguiemj.ttf', s * 0.9)
def F_ICON(s): return font('segmdl2.ttf', s)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def out_cubic(x): return 1 - (1 - x) ** 3
def in_out(x): return x * x * (3 - 2 * x)
def out_back(x, s=1.7): x -= 1; return 1 + x * x * ((s + 1) * x + s)


def is_emoji(c):
    o = ord(c)
    return (o >= 0x1F000 or 0x2300 <= o <= 0x23FF or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF
            or o in (0xFE0F, 0x200D, 0x20E3))


# ------------------------------------------------------------------ text
def clean_text(j, override=None):
    """Plain text + per-char style ('t' text / 'l' link). Media links dropped, t.co swapped for display urls."""
    if override:
        raw, truncated = override, False
    else:
        raw, truncated = j['text'], bool(j.get('note_tweet'))
        ents = j.get('entities', {})
        for m in ents.get('media', []): raw = raw.replace(m['url'], '')
        for e in ents.get('urls', []): raw = raw.replace(e['url'], '\x01' + e['display_url'] + '\x02')
        raw = re.sub(r'https://t\.co/\w+', '', raw)
    raw = html.unescape(raw)
    lines = [ln.strip() for ln in raw.split('\n')]
    out = []
    for ln in lines:                     # collapse runs of blank lines into one
        if ln or (out and out[-1]): out.append(ln)
    raw = '\n'.join(out).strip()
    if truncated: raw += '\n\x01Show more\x02'
    chars, style, link = [], [], False
    for c in raw:
        if c == '\x01': link = True; continue
        if c == '\x02': link = False; continue
        chars.append(c); style.append('l' if link else 't')
    plain = ''.join(chars)
    for m in re.finditer(r'(?<![\w/])[@#$][A-Za-z_]\w*', plain):
        for k in range(m.start(), m.end()): style[k] = 'l'
    return plain, style


def runs_of(s):
    """Split a string into (is_emoji, substring) runs."""
    out = []
    for c in s:
        e = is_emoji(c)
        if out and out[-1][0] == e: out[-1][1] += c
        else: out.append([e, c])
    return out


def text_len(s, size):
    return sum((F_EMO(size) if e else F_REG(size)).getlength(r) for e, r in runs_of(s))


def layout(plain, style, maxw, size=BODY, lh=LH):
    """Word-wrap into lines. Returns lines [{y, chars:[(idx, x0, x1)]}] and total height (all in SS px)."""
    maxw, lh = u(maxw), u(lh)
    lines, y, idx = [], 0, 0
    for para in plain.split('\n'):
        if not para:
            y += int(lh * 0.62); idx += 1; continue
        cur, x = [], 0.0
        for word in re.findall(r'\S+\s*', para) or [para]:
            body = word.rstrip()
            wlen = text_len(body, size)
            if cur and x + wlen > maxw:
                lines.append({'y': y, 'chars': cur}); y += lh; cur, x = [], 0.0
            for c in word:
                cw = text_len(c, size)
                if x + cw > maxw and c != ' ' and cur:           # a single word longer than a line
                    lines.append({'y': y, 'chars': cur}); y += lh; cur, x = [], 0.0
                cur.append((idx, x, x + cw)); x += cw; idx += 1
        lines.append({'y': y, 'chars': cur}); y += lh
        idx += 1                                                   # the '\n'
    return lines, y


def draw_text(d, plain, style, lines, ox, oy, size=BODY, color=None, only=None):
    """Draw laid-out text. color overrides every non-emoji char; only = set of char idx to draw."""
    asc = F_REG(size).getmetrics()[0]
    for ln in lines:
        base = oy + ln['y'] + asc
        # group consecutive chars with the same font + colour into one draw call (keeps kerning)
        grp = []
        for i, x0, x1 in ln['chars']:
            if only is not None and i not in only: grp.append(None); continue
            c = plain[i]; e = is_emoji(c)
            col = None if e else (color or (LINK if style[i] == 'l' else TEXT))
            if grp and grp[-1] and grp[-1][0] == e and grp[-1][1] == col: grp[-1][3] += c
            else: grp.append([e, col, x0, c])
        for g in grp:
            if not g: continue
            e, col, x0, s = g
            if e: d.text((ox + x0, base), s, font=F_EMO(size), anchor='ls', embedded_color=True)
            else: d.text((ox + x0, base), s, font=F_REG(size), anchor='ls', fill=col)


def norm(s):
    return s.translate({0x2019: "'", 0x2018: "'", 0x201C: '"', 0x201D: '"', 0xA0: ' '}).lower()


def phrase_spans(plain, lines, phrase):
    """Per-line (line_no, x0, x1) spans covering phrase, in SS px relative to the text block."""
    k = norm(plain).find(norm(phrase))
    if k < 0:
        raise ValueError(f'highlight phrase not found: {phrase!r}\n--- post text ---\n{plain}')
    rng = range(k, k + len(phrase))
    spans = []
    for n, ln in enumerate(lines):
        hit = [(x0, x1) for i, x0, x1 in ln['chars'] if i in rng and not plain[i].isspace()]
        if hit: spans.append((n, hit[0][0], hit[-1][1]))
    return spans


# ------------------------------------------------------------------ bits of chrome
def rounded_mask(size, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def badge(size, color):
    """X verified rosette with a check, antialiased."""
    import math
    k = 4; S = size * k
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = []
    for i in range(360):
        a = math.radians(i); r = S / 2 * (0.87 + 0.13 * math.cos(8 * a))
        pts.append((S / 2 + r * math.cos(a), S / 2 + r * math.sin(a)))
    d.polygon(pts, fill=color)
    d.line([(S * .29, S * .51), (S * .44, S * .66), (S * .72, S * .36)], fill=(255, 255, 255, 255), width=int(S * .1), joint='curve')
    return im.resize((size, size), Image.LANCZOS)


def cover(im, w, h, fy=0.5):
    """Scale + crop to fill w x h."""
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = (im.width - w) // 2; y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def fmt_count(n):
    if n >= 1_000_000: v, s = n / 1_000_000, 'M'
    elif n >= 1_000: v, s = n / 1_000, 'K'
    else: return str(n)
    v = int(v * 10) / 10                 # X truncates, never rounds up
    return (f'{v:.1f}'.rstrip('0').rstrip('.') if v < 100 else str(int(v))) + s


def us_eastern(dt):
    """UTC -> US Eastern with DST (no tzdata needed on Windows)."""
    y = dt.year
    def nth_sunday(month, n):
        d = datetime(y, month, 1, tzinfo=timezone.utc); d += timedelta(days=(6 - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    start = nth_sunday(3, 2) + timedelta(hours=7)      # 2am EST
    end = nth_sunday(11, 1) + timedelta(hours=6)       # 2am EDT
    return dt + timedelta(hours=-4 if start <= dt < end else -5)


def stamp(created):
    dt = us_eastern(datetime.strptime(created, '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc))
    h = dt.hour % 12 or 12
    return f"{h}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'} \u00b7 {dt.strftime('%b')} {dt.day}, {dt.year}"


def media_block(j, folder, w):
    """Media grid as one RGBA image (SS px) with rounded corners, or None."""
    md = j.get('mediaDetails') or []
    if not md: return None
    ims = [Image.open(os.path.join(folder, f'media_{i}.jpg')).convert('RGB') for i in range(min(4, len(md)))]
    W_, gap = u(w), u(4)
    n = len(ims)
    if n == 1:
        ar = md[0]['original_info']['height'] / md[0]['original_info']['width']
        H_ = int(W_ * clamp(ar, 0.42, 0.62))
        tiles = [(0, 0, W_, H_)]
    else:
        H_ = int(W_ * 0.5625); hw = (W_ - gap) // 2; hh = (H_ - gap) // 2
        tiles = {2: [(0, 0, hw, H_), (hw + gap, 0, W_ - hw - gap, H_)],
                 3: [(0, 0, hw, H_), (hw + gap, 0, W_ - hw - gap, hh), (hw + gap, hh + gap, W_ - hw - gap, H_ - hh - gap)],
                 4: [(0, 0, hw, hh), (hw + gap, 0, W_ - hw - gap, hh), (0, hh + gap, hw, H_ - hh - gap),
                     (hw + gap, hh + gap, W_ - hw - gap, H_ - hh - gap)]}[n]
    blk = Image.new('RGBA', (W_, H_), BORDER)
    for im, (x, y, tw, th) in zip(ims, tiles):
        blk.paste(cover(im, tw, th, 0.4), (x, y))
    d = ImageDraw.Draw(blk)
    kind = md[0]['type']
    if kind == 'video':                  # play button + duration, like the X player before it starts
        r = u(46); cx, cy = W_ // 2, H_ // 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(29, 155, 240, 235))
        d.polygon([(cx - r * .32, cy - r * .48), (cx - r * .32, cy + r * .48), (cx + r * .52, cy)], fill=(255, 255, 255, 255))
        ms = (j.get('video') or {}).get('durationMs') or 0
        if ms:
            lab = f'{ms // 60000}:{ms // 1000 % 60:02d}'
            f = F_BOLD(24); tw = f.getlength(lab)
            d.rounded_rectangle((u(14), H_ - u(52), u(14) + tw + u(20), H_ - u(16)), u(6), fill=(0, 0, 0, 190))
            d.text((u(24), H_ - u(34)), lab, font=f, fill=(255, 255, 255, 255), anchor='lm')
    elif kind == 'animated_gif':
        f = F_BOLD(24)
        d.rounded_rectangle((u(14), H_ - u(52), u(14) + f.getlength('GIF') + u(20), H_ - u(16)), u(6), fill=(0, 0, 0, 200))
        d.text((u(24), H_ - u(34)), 'GIF', font=f, fill=(255, 255, 255, 255), anchor='lm')
    out = Image.new('RGBA', (W_, H_), (0, 0, 0, 0))
    out.paste(blk, (0, 0), rounded_mask((W_, H_), u(22)))
    ImageDraw.Draw(out).rounded_rectangle((0, 0, W_ - 1, H_ - 1), u(22), outline=BORDER, width=max(1, u(1)))
    return out


# ------------------------------------------------------------------ the card
def build_card(cfg):
    pid = cfg['id']; folder = os.path.join(POSTS, pid)
    j = json.load(open(os.path.join(folder, 'post.json'), encoding='utf8'))
    usr = j['user']
    inner = CW - 2 * PAD
    plain, style = clean_text(j, cfg.get('text'))
    lines, text_h = layout(plain, style, inner)
    media = media_block(j, folder, inner)

    y_text = u(PAD + AV + 30)
    y_media = y_text + text_h + u(14)
    y_time = (y_media + media.height + u(30)) if media else y_text + text_h + u(10)
    y_div = y_time + u(66)
    y_stats = y_div + u(30)
    ch = y_stats + u(36) + u(PAD - 6)
    cw = u(CW)

    card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), u(30), fill=CARD, outline=BORDER, width=u(1.5))

    # header: avatar, name + badge, handle, Follow, ...
    av = Image.open(os.path.join(folder, 'avatar.jpg')).convert('RGB').resize((u(AV), u(AV)), Image.LANCZOS)
    sq = usr.get('profile_image_shape') == 'Square'
    m = rounded_mask(av.size, u(14)) if sq else Image.new('L', av.size, 0)
    if not sq: ImageDraw.Draw(m).ellipse((0, 0, av.width - 1, av.height - 1), fill=255)
    card.paste(av, (u(PAD), u(PAD)), m)
    nx = u(PAD + AV + 22)
    name = usr['name']
    fx = nx
    for e, r in runs_of(name):
        f = F_EMO(35) if e else F_BOLD(35)
        d.text((fx, u(PAD + 40)), r, font=f, fill=TEXT, anchor='ls', embedded_color=e); fx += f.getlength(r)
    vt = usr.get('verified_type')
    if usr.get('is_blue_verified') or vt:
        b = badge(u(34), GOLD_CHECK if vt == 'Business' else (130, 154, 171, 255) if vt == 'Government' else BLUE_CHECK)
        card.alpha_composite(b, (int(fx + u(8)), u(PAD + 12)))
    d.text((nx, u(PAD + 84)), '@' + usr['screen_name'], font=F_REG(31), fill=DIM, anchor='ls')
    fw, fh = u(146), u(58); fxr = cw - u(PAD + 62)
    d.rounded_rectangle((fxr - fw, u(PAD + 18), fxr, u(PAD + 18) + fh), fh // 2, fill=(239, 243, 244, 255))
    d.text((fxr - fw / 2, u(PAD + 18) + fh / 2), 'Follow', font=F_BOLD(30), fill=(15, 20, 25, 255), anchor='mm')
    for k in range(3):
        cx, cy, r = cw - u(PAD + 24) + u(12) * k - u(8), u(PAD + 18) + fh / 2, u(3.2)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=DIM)

    draw_text(d, plain, style, lines, u(PAD), y_text)
    if media: card.alpha_composite(media, (u(PAD), y_media))

    d.text((u(PAD), y_time + u(30)), stamp(j['created_at']), font=F_REG(30), fill=DIM, anchor='ls')
    d.line((u(PAD), y_div, cw - u(PAD), y_div), fill=BORDER, width=u(1.5))
    sx = u(PAD + 4)
    for glyph, val in (('\uE90A', j.get('conversation_count')), ('\uE006', j.get('favorite_count')), ('\uE898', None)):
        d.text((sx, y_stats + u(18)), glyph, font=F_ICON(30), fill=DIM, anchor='lm')
        sx += u(44)
        if val:
            lab = fmt_count(val); d.text((sx, y_stats + u(18)), lab, font=F_BOLD(29), fill=DIM, anchor='lm')
            sx += F_BOLD(29).getlength(lab)
        sx += u(70)

    # highlight: full white-box + black-text layer, swept in per frame
    asc, desc = F_REG(BODY).getmetrics()
    segs, t = [], HL_START
    for ph in cfg.get('highlight', []):
        for n, x0, x1 in phrase_spans(plain, lines, ph):
            top = y_text + lines[n]['y'] + asc - u(BODY * 0.98)
            box = (u(PAD) + x0 - u(7), top, u(PAD) + x1 + u(7), top + u(BODY * 1.32))
            dur = (box[2] - box[0]) / u(HL_SPEED)
            segs.append((t, t + dur, box)); t += dur
        t += HL_GAP
    hl_end = (t - HL_GAP) if segs else HL_START
    hl = None
    if segs:
        mask = Image.new('L', card.size, 0); md_ = ImageDraw.Draw(mask)
        for _, _, b in segs: md_.rounded_rectangle(b, u(5), fill=255)
        hl = Image.new('RGBA', card.size, (0, 0, 0, 0))
        white = Image.new('RGBA', card.size, (255, 255, 255, 255))
        hl = Image.composite(white, hl, mask)
        draw_text(ImageDraw.Draw(hl), plain, style, lines, u(PAD), y_text, color=(0, 0, 0, 255))
        hl.putalpha(ImageChops.multiply(hl.getchannel('A'), mask))
    focus = ((segs[0][2][1] + segs[-1][2][3]) / 2) if segs else ch / 2
    return dict(card=card, hl=hl, segs=segs, hl_end=hl_end, focus=focus, handle=usr['screen_name'], plain=plain)


# ------------------------------------------------------------------ background + shadow
def background_vi(size=None):
    """GTA VI brand sunset: lilac -> pink -> peach, top to bottom (sampled from Rockstar's PS5 features trailer cards)."""
    import numpy as np
    stops = [(0.0, (150, 112, 168)), (0.52, (222, 132, 160)), (1.0, (255, 192, 136))]
    W, H = size or (globals()['W'], globals()['H'])
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    yy = np.clip(y + 0.06 * x, 0, 1)                                     # slight diagonal, like the trailer cards
    out = np.zeros((H, W, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        k = np.clip((yy - p0) / (p1 - p0), 0, 1)[..., None]
        m = ((yy >= p0) & (yy <= p1))[..., None]
        out = np.where(m, np.array(c0) * (1 - k) + np.array(c1) * k, out)
    r = np.sqrt((x * 0.9) ** 2 + ((y - 0.55) * 1.6) ** 2)[..., None]        # soft glow behind the card, darker corners
    out = out * (1.06 - 0.16 * np.clip(r, 0, 1.3))
    out += np.random.default_rng(7).normal(0, 1.4, out.shape)               # tiny grain, no banding
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


BANNER = 'D:/Titus/theft-beam-banner-40k.png' if os.path.exists('D:/Titus/theft-beam-banner-40k.png') else 'D:/Titus/others/theft-beam-banner-40k.png'


def background_tb(size=None):
    """Theft Beam banner (D:/Titus/theft-beam-banner-40k.png): the red-orange sunset city, softly blurred so the card stays
    the focus, a touch darker at the edges, with fine grain against banding."""
    import numpy as np
    W, H = size or (globals()['W'], globals()['H'])
    im = Image.open(BANNER).convert('RGB')
    r = max(W / im.width, H / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x, y, x + W, y + H))
    im = im.filter(ImageFilter.GaussianBlur(14))
    a = np.asarray(im).astype(np.float32)
    yy = np.linspace(-1, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
    v = np.sqrt((xx * 0.85) ** 2 + (yy * 1.05) ** 2)[..., None]
    a = a * (1.0 - 0.28 * np.clip(v - 0.35, 0, 1))                          # soft vignette
    a += np.random.default_rng(7).normal(0, 1.6, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


PP_BG = 'D:/GTA6/X Posts/assets/bg_purple_pink.png'


def background_pp(size=None):
    """The user's purple-pink gradient (indigo top -> purple -> magenta -> coral bottom right, 2026-11-15), stretched to the
    frame (it is a smooth gradient, so stretching keeps its look), smoothed, with fine grain against banding."""
    import numpy as np
    W, H = size or (globals()['W'], globals()['H'])
    im = Image.open(PP_BG).convert('RGB').resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    a = np.asarray(im).astype(np.float32)
    a += np.random.default_rng(7).normal(0, 1.4, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def background(theme, size=None):
    if theme == 'vi': return background_vi(size)
    if theme == 'tb': return background_tb(size)
    if theme == 'pp': return background_pp(size)
    small = (W // 4, H // 4)
    if theme == 'neon':
        inner, outer = (150, 40, 210), (22, 4, 48)
    else:
        inner, outer = (48, 118, 255), (8, 34, 150)
    g = Image.radial_gradient('L').resize(small, Image.BILINEAR)           # 0 centre -> 255 edge
    g = g.point(lambda v: int(clamp(v / 255 * 1.25) ** 1.4 * 255))
    bg = Image.composite(Image.new('RGB', small, outer), Image.new('RGB', small, inner), g).resize((W, H), Image.BICUBIC)
    lines_ = Image.new('L', (W + H, H), 0); d = ImageDraw.Draw(lines_)
    for x in range(-H, W + H, 22): d.line((x, 0, x + H, H), fill=12, width=2)          # faint 45deg stripes
    bg = Image.composite(Image.new('RGB', (W, H), (255, 255, 255)), bg, lines_.crop((0, 0, W, H)))
    noise = Image.effect_noise((W, H), 9).point(lambda v: int(clamp((v - 128) / 128 * 0.5 + 0.5) * 255))
    bg = ImageChops.overlay(bg, Image.merge('RGB', (noise,) * 3).point(lambda v: 128 + (v - 128) // 6))
    return bg.convert('RGBA')


def shadow_for(card, scale=0.25):
    a = card.getchannel('A').resize((max(1, int(card.width * scale)), max(1, int(card.height * scale))), Image.BILINEAR)
    pad = int(60 * scale * SS)
    big = Image.new('L', (a.width + 2 * pad, a.height + 2 * pad), 0); big.paste(a, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(18 * scale * SS)).point(lambda v: int(v * 0.75))
    sh = Image.new('RGBA', big.size, (0, 0, 10, 255)); sh.putalpha(big)
    return sh, pad / scale


# ------------------------------------------------------------------ animation
def paste_clipped(dst, src, x, y):
    """alpha_composite that tolerates negative offsets (card pushed past the frame edge)."""
    sx, sy = max(0, -x), max(0, -y)
    dst.alpha_composite(src.crop((sx, sy, src.width, src.height)), (x + sx, y + sy))


def make_frame_fn(cfg, theme, alpha, size=None, fit_box=(1180, 900), center_y=None):
    """size=(w, h) renders on another canvas (e.g. 1080x1920 for Reels); fit_box is the card's max size on it."""
    FW, FH = size or (W, H)
    c = build_card(cfg)
    dur = cfg.get("dur") or max(6.0, c["hl_end"] + 3.0)
    fit = min(1.0, fit_box[0] / (c['card'].width / SS), fit_box[1] / (c['card'].height / SS)) / SS   # SS px -> screen px
    sh, _ = shadow_for(c['card'])
    M = 12                               # transparent margin so sub-pixel resize boxes stay inside the image

    def padded(im):
        p = Image.new('RGBA', (im.width + 2 * M, im.height + 2 * M), (0, 0, 0, 0)); p.paste(im, (M, M)); return p
    card = padded(c['card']); hl = padded(c['hl']) if c['hl'] else None
    segs = [(t0, t1, tuple(v + M for v in b)) for t0, t1, b in c['segs']]
    cw, ch = card.size
    bg = None if alpha else background(theme, (FW, FH))
    hb = None
    if segs:
        hb = (min(b[0] for _, _, b in segs), min(b[1] for _, _, b in segs),
              max(b[2] for _, _, b in segs) + 1, max(b[3] for _, _, b in segs) + 1)
        hb = tuple(int(v) for v in hb)
        hl_crop = hl.crop(hb)
    full_card = None

    def card_at(t):
        nonlocal full_card
        if not segs or t < segs[0][0]: return card
        if t >= segs[-1][1]:
            if full_card is None:
                full_card = card.copy(); full_card.alpha_composite(hl_crop, hb[:2])
            return full_card
        m = Image.new('L', (hb[2] - hb[0], hb[3] - hb[1]), 0); d = ImageDraw.Draw(m)
        for t0, t1, b in segs:
            if t < t0: break
            p = in_out(prog(t, t0, t1)) if len(segs) == 1 else prog(t, t0, t1)
            x1 = b[0] + (b[2] - b[0]) * p
            if x1 > b[0] + 1: d.rounded_rectangle((b[0] - hb[0], b[1] - hb[1], x1 - hb[0], b[3] - hb[1]), u(5), fill=255)
        out = card.copy()
        layer = Image.new('RGBA', m.size, (0, 0, 0, 0)); layer.paste(hl_crop, (0, 0), m)
        out.alpha_composite(layer, hb[:2])
        return out

    shrink = 1 - fit * SS                # 0 for short posts, ~0.4 for tall ones that had to shrink to fit
    zoomx, bias_max = 0.55 * shrink, min(1.0, 0.38 + 0.5 * shrink)

    def frame(t):
        pop = prog(t, 0, 0.42)
        foc = in_out(prog(t, HL_START, c['hl_end'] + 0.8))      # camera leans into the highlight while it sweeps
        s = fit * (0.86 + 0.14 * out_back(pop)) * (1 + 0.07 * (t / dur) + zoomx * foc)
        bias = bias_max * foc
        cx = FW / 2
        cy = (center_y or FH / 2) - (c['focus'] - ch / 2) * s * bias
        im = bg.copy() if bg is not None else Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
        a = prog(t, 0, 0.16)
        ssz = (int(sh.width / 0.25 * s), int(sh.height / 0.25 * s))
        shd = sh.resize(ssz, Image.BILINEAR)
        if a < 1: shd.putalpha(shd.getchannel('A').point(lambda v: int(v * a)))
        paste_clipped(im, shd, int(cx - ssz[0] / 2), int(cy - ssz[1] / 2 + 26 * s * SS))
        # sub-pixel placement: snap the destination to whole pixels and shift the source box instead,
        # so the slow push glides instead of stepping 1px at a time
        x0, y0 = cx - cw * s / 2, cy - ch * s / 2
        X0, Y0 = math.ceil(x0), math.ceil(y0)
        X1, Y1 = math.floor(x0 + cw * s), math.floor(y0 + ch * s)
        box = ((X0 - x0) / s, (Y0 - y0) / s, (X1 - x0) / s, (Y1 - y0) / s)
        cimg = card_at(t).resize((X1 - X0, Y1 - Y0), Image.BICUBIC, box=box)
        if a < 1: cimg.putalpha(cimg.getchannel('A').point(lambda v: int(v * a)))
        paste_clipped(im, cimg, X0, Y0)
        return im

    return frame, dur, c


def load_cfg():
    return json.load(open(os.path.join(ROOT, 'posts.json'), encoding='utf8'))


def out_name(n, cfg, handle):
    return f"{n:02d}_{handle}_{cfg['id']}"


def render(job):
    n, cfg, theme, alpha = job
    frame, dur, c = make_frame_fn(cfg, theme, alpha)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, out_name(n, cfg, c['handle']) + ('.mov' if alpha else '.mp4'))
    enc = (['-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0'] if alpha else
           ['-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart'])
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba' if alpha else 'rgb24',
                          '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *enc, out], stdin=subprocess.PIPE)
    nf = round(dur * FPS)
    for i in range(nf):
        p.stdin.write(frame(i / FPS).convert('RGBA' if alpha else 'RGB').tobytes())
    p.stdin.close(); p.wait()
    return f'{os.path.basename(out)}  {dur:.1f}s  highlight done at {c["hl_end"]:.1f}s'


def still(job):
    n, cfg, theme, t = job
    frame, dur, c = make_frame_fn(cfg, theme, False)
    os.makedirs(os.path.join(OUT, 'stills'), exist_ok=True)
    t = dur - 0.01 if t is None else t
    path = os.path.join(OUT, 'stills', out_name(n, cfg, c['handle']) + '.jpg')
    frame(t).convert('RGB').save(path, quality=92)
    return path


if __name__ == '__main__':
    args = sys.argv[1:]
    theme = args[args.index('--theme') + 1] if '--theme' in args else 'vi'
    alpha = '--alpha' in args
    st = float(args[args.index('--still') + 1]) if '--still' in args else None
    ids = [a for a in args if a.isdigit() and len(a) > 10]
    cfgs = [(i + 1, c) for i, c in enumerate(load_cfg()) if not ids or c['id'] in ids]
    with ProcessPoolExecutor(min(5, len(cfgs))) as ex:
        if '--sheet' in args or '--still' in args:
            paths = list(ex.map(still, [(n, c, theme, st) for n, c in cfgs]))
            print('\n'.join(paths))
            if '--sheet' in args:
                tw, th, g = 640, 360, 10; cols = 3; rows = (len(paths) + cols - 1) // cols
                sheet = Image.new('RGB', (cols * (tw + g) + g, rows * (th + g) + g), (12, 12, 12))
                for k, pth in enumerate(paths):
                    sheet.paste(Image.open(pth).resize((tw, th), Image.LANCZOS),
                                (g + (k % cols) * (tw + g), g + (k // cols) * (th + g)))
                sheet.save(os.path.join(OUT, 'contact_sheet.jpg'), quality=90); print('sheet ->', os.path.join(OUT, 'contact_sheet.jpg'))
        else:
            for r in ex.map(render, [(n, c, theme, alpha) for n, c in cfgs]): print(r)
