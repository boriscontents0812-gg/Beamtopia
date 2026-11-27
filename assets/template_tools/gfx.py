"""gtav2 look for 'I Analyzed Every GTA 6 Trailer Frame by Frame'. Brand helpers + every renderer.
Purple-pink palette from the user's gradient (2026-11-15): deep indigo glass panels, magenta->coral gradient, Montserrat lowercase titles, Lora italic taglines/quotes."""
import math, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

W, H, FPS = 1920, 1080, 30
PINK, VIOLET, PANEL = (232, 68, 166), (255, 136, 150), (26, 6, 66)       # magenta, coral, deep indigo
TINT0, TINT1 = (118, 25, 147), (26, 6, 66)                                  # purple -> indigo card tint
RED, GREEN, WHITE = (236, 44, 92), (255, 168, 128), (255, 255, 255)          # bad = hot pink-red, good = peach
FD = 'C:/Windows/Fonts/'
FONTS = {'black': 'Montserrat-Black.ttf', 'xbold': 'Montserrat-ExtraBold.ttf', 'bold': 'Montserrat-Bold.ttf',
         'semi': 'Montserrat-SemiBold.ttf', 'med': 'Montserrat-Medium.ttf', 'serif_i': 'Lora-Italic.ttf', 'serif_bi': 'Lora-BoldItalic.ttf'}


@lru_cache(None)
def font(kind, size): return ImageFont.truetype(FD + FONTS[kind], max(6, round(size)))


def prog(t, a, b): return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)
def out_cubic(x): return 1 - (1 - x) ** 3
def out_back(x, s=1.6): x -= 1; return 1 + x * x * ((s + 1) * x + s)
def in_out(x): return 3 * x * x - 2 * x * x * x
def blank(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def lerp(c0, c1, k): return tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))


@lru_cache(64)
def hgrad(w, h, c0=PINK, c1=VIOLET):
    g = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(g)
    for x in range(w): d.line([(x, 0), (x, h)], fill=lerp(c0, c1, x / max(1, w - 1)) + (255,))
    return g


def alpha_mul(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: round(v * max(0.0, a)))); return im


def place(dst, lay, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 1e-3:
        lay = lay.resize((max(1, round(lay.width * scale)), max(1, round(lay.height * scale))), Image.BICUBIC)
    lay = alpha_mul(lay, alpha)
    put(dst, lay, round(cx - lay.width / 2), round(cy - lay.height / 2))


def put(dst, lay, x, y):
    """alpha_composite at (x, y), clipping anything outside the canvas."""
    sx, sy = max(0, -x), max(0, -y); x, y = max(0, x), max(0, y)
    w = min(lay.width - sx, dst.width - x); h = min(lay.height - sy, dst.height - y)
    if w > 0 and h > 0: dst.alpha_composite(lay, (x, y), (sx, sy, sx + w, sy + h))


def glow(mask, radius=18, color=PINK, strength=0.85):
    g = Image.new('RGBA', mask.size, color + (0,)); g.putalpha(mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: round(v * strength)))
    return g


# ---------------------------------------------------------------- text
def text_layer(s, size, kind='bold', fill=WHITE, shadow=0.45, grad=False):
    f = font(kind, size); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    asc, desc = f.getmetrics()                         # fixed ascent/descent -> every word shares one baseline
    l, t, r, b = d0.textbbox((0, 0), s, font=f, anchor='ls'); w, h = r - l + 16, asc + desc + 16; off = max(2, round(size * 0.05))
    m = Image.new('L', (w, h + off), 0); ImageDraw.Draw(m).text((8 - l, 8 + asc), s, font=f, fill=255, anchor='ls')
    out = Image.new('RGBA', m.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', m.size, (24, 3, 3, 0)); sm = Image.new('L', m.size, 0); sm.paste(m.crop((0, 0, w, h)), (0, off))
        sh.putalpha(sm.filter(ImageFilter.GaussianBlur(3)).point(lambda v: round(v * shadow))); out.alpha_composite(sh)
    body = hgrad(m.width, m.height) if grad else Image.new('RGBA', m.size, fill + (255,))
    body = body.copy(); body.putalpha(m); out.alpha_composite(body)
    return out


def rich(words, size, kind='bold', hl=(), shadow=0.45, space=None):
    """Row of words; words whose index is in hl get the gradient."""
    lays = [text_layer(w, size, kind, grad=i in hl, shadow=shadow) for i, w in enumerate(words)]
    sp = space if space is not None else round(size * 0.27)
    w = sum(l.width for l in lays) + (sp - 16) * (len(lays) - 1); h = max(l.height for l in lays)
    out = Image.new('RGBA', (max(1, w), h), (0, 0, 0, 0)); x = 0
    for l in lays: out.alpha_composite(l, (x, h - l.height)); x += l.width + sp - 16
    return out


def pill(s, size=22, fill=PINK, fg=WHITE, kind='xbold', pad=None, outline=None, dot=False):
    s = ('\u2022 ' if dot else '') + s
    if fg == WHITE and len(fill) >= 3 and 0.2126 * fill[0] + 0.7152 * fill[1] + 0.0722 * fill[2] > 160:
        fg = (30, 6, 60)                                # light fill (coral / white): dark indigo text so it stays readable
    f = font(kind, size); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), s, font=f); px = pad or round(size * 0.75); h = round(size * 1.7)
    w = r - l + 2 * px
    im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w + 1, h + 1], radius=h // 2, fill=fill + (255,) if len(fill) == 3 else fill,
                        outline=outline, width=2 if outline else 0)
    d.text((2 + px - l, 2 + (h - (b - t)) / 2 - t), s, font=f, fill=fg)
    return im


def panel(w, h, r=24, fill_a=225, stroke=3, glow_r=16):
    pad = glow_r * 2
    im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad, pad, pad + w, pad + h], radius=r, outline=255, width=stroke + 4)
    im.alpha_composite(glow(m, glow_r, PINK, 0.8))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + w, pad + h], radius=r, fill=PANEL + (fill_a,), outline=PINK + (255,), width=stroke)
    return im, pad


def framed(img, w, h, r=18, stroke=4, glow_r=14):
    """A picture in a pink neon frame."""
    img = cover(img, w, h); pad = glow_r * 2
    im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad, pad, pad + w, pad + h], radius=r, outline=255, width=stroke + 6)
    im.alpha_composite(glow(m, glow_r, PINK, 0.9))
    pm = Image.new('L', (w, h), 0); ImageDraw.Draw(pm).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    pic = img.convert('RGBA'); pic.putalpha(pm); im.alpha_composite(pic, (pad, pad))
    ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + w, pad + h], radius=r, outline=PINK + (255,), width=stroke)
    return im


def cover(img, w, h, cx=0.5, cy=0.5):
    r = max(w / img.width, h / img.height); im = img.resize((max(w, round(img.width * r)), max(h, round(img.height * r))), Image.LANCZOS)
    x = round((im.width - w) * cx); y = round((im.height - h) * cy); return im.crop((x, y, x + w, y + h))


# ---------------------------------------------------------------- frames from the trailers
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src import FILES, NAME, BARS, GTA5  # noqa: E402


@lru_cache(256)
def tframe(key, t, fill=True):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', FILES[key], '-frames:v', '1',
                          '-vf', 'scale=1920:1080:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    im = Image.frombytes('RGB', (1920, 1080), raw) if len(raw) == 1920 * 1080 * 3 else Image.new('RGB', (1920, 1080))
    if fill and BARS.get(key, 1) > 1:                   # crop the letterbox so frames fill like V1 does
        s = BARS[key]; w2, h2 = round(W / s), round(H / s); x0, y0 = (W - w2) // 2, (H - h2) // 2
        im = im.crop((x0, y0, x0 + w2, y0 + h2)).resize((W, H), Image.LANCZOS)
    return im


def fbox(key, box):
    """Map a crop box given in raw 1920x1080 source pixels into the filled frame."""
    s = BARS.get(key, 1.0); x0, y0 = (W - W / s) / 2, (H - H / s) / 2
    return tuple(round((v - o) * s) for v, o in zip(box, (x0, y0, x0, y0)))


@lru_cache(64)
def blurred(key, t, r=22, dark=0.5):
    im = tframe(key, t).filter(ImageFilter.GaussianBlur(r)); im = ImageEnhance.Brightness(im).enhance(dark)
    return im.convert('RGBA')


def zoom_img(im, s, cx=0.5, cy=0.5):
    if s <= 1.0001: return im.copy()
    w2, h2 = round(W * s), round(H * s); big = im.resize((w2, h2), Image.BICUBIC)
    x0 = round((w2 - W) * cx); y0 = round((h2 - H) * cy); return big.crop((x0, y0, x0 + W, y0 + H))


def tc(key, t): return f'{NAME[key]} \u00b7 {int(t // 60)}:{t % 60:04.1f}'
