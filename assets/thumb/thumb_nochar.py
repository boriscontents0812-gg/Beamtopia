"""Characterless thumbnail: official Trailer 1 aerial of the beach + Vice City skyline (T1 @ 14.2 s),
upscaled to 4K (Lanczos + OpenCV detail enhance), colour boost + sharpen (make_thumb), a code-drawn stopwatch
whose pink sector shows 35 of 60 minutes, "35 MIN? / I TIMED IT" and the official GTA VI logo.
Usage: python thumb_nochar.py   -> nochar-4k.png / -youtube.jpg / -preview.jpg / -small.jpg"""
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path.home() / '.claude/skills/gtathumb/scripts'))
sys.path.insert(0, 'D:/GTA6/GTA6 Map Timed/tools')
import make_thumb as M  # noqa: E402
from src import FILES  # noqa: E402

BASE = Path(__file__).resolve().parent
S = M.S
KEY, T = 'T1', 14.2
TITLE = {'x0': 40, 'x1': 1010, 'y0': 30, 'gap': 26, 'widths': [1.0, 0.5],
         'lines': [[['35 MIN', 'yellow'], ['?', 'white']], [['I TIMED IT', 'white']]]}
LOGO = {'center': [250, 850], 'width': 340}
WATCH = {'center': (1500, 640), 'r': 300, 'minutes': 35, 'tilt': -9}
PINK, INK = (236, 52, 160), (16, 14, 26)


def P(v): return int(round(v * S))


VARIANT = sys.argv[1] if len(sys.argv) > 1 else 'beach'      # 'beach' (T1 aerial) or 'marina' (4K still Vice_City_15)


def punch(im):
    """Stronger 'upscaled' look for the clean variant: detail enhance + CLAHE local contrast on lightness."""
    im = cv2.detailEnhance(im, sigma_s=14, sigma_r=0.11)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB); l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=1.3, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)


NATURAL = {'natural': 'Vice_City_15', 'sunset': 'Vice_City_17', 'night': 'Vice_City_27'}   # clean 4K stills, no HDR processing


def grab_frame(dst):
    if VARIANT in NATURAL:                     # untouched official still; only a gentle grade + light sharpening later
        cv2.imwrite(str(dst), cv2.imread(f'D:/GTA6/10 Things/stills/{NATURAL[VARIANT]}.jpg')); return
    if VARIANT in ('marina', 'clean'):         # native 3840x2160 official still: no upscaling needed
        im = cv2.imread('D:/GTA6/10 Things/stills/Vice_City_15.jpg')
        cv2.imwrite(str(dst), punch(im) if VARIANT == 'clean' else cv2.detailEnhance(im, sigma_s=10, sigma_r=0.08)); return
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{T}', '-i', FILES[KEY], '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
    im = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
    im = cv2.resize(im, (3840, 2160), interpolation=cv2.INTER_LANCZOS4)
    im = cv2.detailEnhance(im, sigma_s=12, sigma_r=0.10)
    cv2.imwrite(str(dst), im)


def stopwatch(r, minutes):
    """Original vector stopwatch, drawn at 4K scale. Returns an RGBA layer (square)."""
    R = P(r); pad = P(70); size = 2 * (R + pad)
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = size // 2
    # crown + side button
    d.rounded_rectangle([c - P(46), c - R - P(70), c + P(46), c - R + P(10)], P(14), fill=(190, 196, 206), outline=INK, width=P(6))
    d.rounded_rectangle([c - P(70), c - R - P(100), c + P(70), c - R - P(56)], P(16), fill=(214, 219, 228), outline=INK, width=P(6))
    a = math.radians(-45 - 90); bx, by = c + (R + P(22)) * math.cos(a), c + (R + P(22)) * math.sin(a)
    d.ellipse([bx - P(34), by - P(34), bx + P(34), by + P(34)], fill=(190, 196, 206), outline=INK, width=P(6))
    # metal case: concentric rings light -> dark gives a cheap bevel
    for i, col in enumerate([(70, 74, 86), (150, 156, 170), (214, 219, 228), (245, 247, 250), (176, 182, 196)]):
        k = R - i * P(9)
        d.ellipse([c - k, c - k, c + k, c + k], fill=col)
    d.ellipse([c - R, c - R, c + R, c + R], outline=INK, width=P(7))
    # dial
    Rd = R - P(48)
    d.ellipse([c - Rd, c - Rd, c + Rd, c + Rd], fill=(252, 252, 255), outline=(60, 60, 75), width=P(4))
    # elapsed sector: 0 -> minutes on a 60-minute dial
    sec = Image.new('L', im.size, 0)
    ImageDraw.Draw(sec).pieslice([c - Rd + P(10), c - Rd + P(10), c + Rd - P(10), c + Rd - P(10)], -90, -90 + 360 * minutes / 60, fill=150)
    im.paste(PINK, (0, 0), sec); d = ImageDraw.Draw(im)
    for m in range(60):                       # ticks
        a = math.radians(m * 6 - 90); L = P(44) if m % 5 == 0 else P(20); w = P(8) if m % 5 == 0 else P(4)
        x0, y0 = c + (Rd - P(8)) * math.cos(a), c + (Rd - P(8)) * math.sin(a)
        x1, y1 = c + (Rd - P(8) - L) * math.cos(a), c + (Rd - P(8) - L) * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=INK, width=w)
    a = math.radians(minutes * 6 - 90)        # hand on 35
    d.line([(c - P(40) * math.cos(a), c - P(40) * math.sin(a)), (c + (Rd - P(40)) * math.cos(a), c + (Rd - P(40)) * math.sin(a))], fill=INK, width=P(12))
    d.line([(c, c), (c + (Rd - P(40)) * math.cos(a), c + (Rd - P(40)) * math.sin(a))], fill=(214, 20, 120), width=P(6))
    d.ellipse([c - P(22), c - P(22), c + P(22), c + P(22)], fill=INK)
    d.ellipse([c - P(10), c - P(10), c + P(10), c + P(10)], fill=PINK)
    # glass highlight
    hl = Image.new('L', im.size, 0)
    ImageDraw.Draw(hl).chord([c - Rd, c - Rd, c + Rd, c + Rd], 200, 290, fill=70)
    im.paste((255, 255, 255), (0, 0), hl.filter(ImageFilter.GaussianBlur(P(6))))
    return im


def place_watch(canvas):
    w = stopwatch(WATCH['r'], WATCH['minutes']).rotate(WATCH['tilt'], resample=Image.BICUBIC, expand=False)
    cx, cy = P(WATCH['center'][0]), P(WATCH['center'][1])
    x, y = cx - w.width // 2, cy - w.height // 2
    a = w.split()[-1]
    sh = Image.new('L', canvas.size, 0); sh.paste(a, (x + P(14), y + P(26)))
    canvas.paste((8, 10, 30), (0, 0), sh.filter(ImageFilter.GaussianBlur(P(18))).point(lambda v: v * 170 // 255))
    rim = Image.new('L', canvas.size, 0); rim.paste(a, (x, y))
    rim = rim.filter(ImageFilter.MaxFilter(2 * P(5) + 1))
    canvas.paste((255, 255, 255), (0, 0), rim)       # thin white sticker edge so it pops off the busy city
    canvas.paste(w, (x, y), w)


def build():
    src = BASE / f'scene_{VARIANT}.png'
    grab_frame(src)
    clean = VARIANT == 'clean'                 # 'clean': no stopwatch, harder colour + sharpening (user: "looks horrible")
    natural = VARIANT in NATURAL               # no stopwatch, natural photo, gentle grade
    grade = ({'saturation': 1.55, 'contrast': 1.15} if clean else {'saturation': 1.24, 'contrast': 1.05} if natural
             else {'saturation': 1.32, 'contrast': 1.1})
    canvas = M.load_scene({'scene': src.name, 'colour': grade}, BASE)
    if clean:
        canvas = canvas.filter(ImageFilter.UnsharpMask(radius=P(1.6), percent=55, threshold=2))
    elif not natural:
        place_watch(canvas)
    M.draw_logo(canvas, LOGO, BASE)
    M.draw_title(canvas, TITLE)
    stem = BASE / ('nochar' if VARIANT == 'beach' else f'nochar_{VARIANT}')
    canvas.save(f'{stem}-4k.png')
    web = canvas.resize((1920, 1080), Image.LANCZOS); yt = Path(f'{stem}-youtube.jpg')
    for q in (93, 90, 86, 82, 76):
        web.save(yt, quality=q, subsampling=0)
        if yt.stat().st_size < 1_900_000: break
    web.resize((1280, 720), Image.LANCZOS).save(f'{stem}-preview.jpg', quality=90)
    web.resize((380, 214), Image.LANCZOS).save(f'{stem}-small.jpg', quality=90)
    print('youtube', yt, f'{yt.stat().st_size / 1e6:.2f} MB')


if __name__ == '__main__':
    build()
