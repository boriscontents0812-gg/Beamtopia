"""Composite every video layer at given timeline times (approximates Premiere) -> work/comp_check.jpg.
Usage: compcheck.py t1 t2 ...  (seconds)"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as E  # noqa: E402
import tshots  # noqa: E402
import gfx as G  # noqa: E402

W, H = 1920, 1080; AN = f'{E.ROOT}/anim'
ov = json.load(open(f'{E.ROOT}/work/overlays.json'))


def grab(p, t, alpha=False):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', p, '-frames:v', '1', '-f', 'rawvideo',
                          '-pix_fmt', 'rgba', '-'], capture_output=True).stdout
    return Image.frombytes('RGBA', (W, H), raw) if len(raw) == W * H * 4 else Image.new('RGBA', (W, H), (255, 0, 0, 255))


def at(t):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    for k, (s, e, kind, src, inn) in enumerate(E.SHOTS):
        if s <= t < e:
            if kind == 'vid':
                fr = G.tframe(src, round(inn + t - s, 3)).convert('RGBA'); u = (t - s) / (e - s)
                a, z = (1.0, 1.045) if k % 2 == 0 else (1.045, 1.0); im = G.zoom_img(fr, a + (z - a) * u)
            else: im = grab(f'{AN}/{src}.mp4', t - s)
            break
    for s, e, p in ov['tags']:
        if s <= t < e: im.alpha_composite(Image.open(p).convert('RGBA'))
    for n, (s, e) in E.card_spans().items():
        if s <= t < e: im.alpha_composite(grab(f'{AN}/c_{n}.mov', t - s))
    for s, e, p in ov['quotes'] + ov['pills']:
        if s <= t < e: im.alpha_composite(Image.open(p).convert('RGBA'))
    for s, e, p in ov['captions']:
        if s <= t < e: im.alpha_composite(Image.open(p).convert('RGBA'))
    return im


ts = [float(x) for x in sys.argv[1:]]
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 22)
tiles = []
for t in ts:
    im = at(t).convert('RGB').resize((640, 360)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 110, 28], fill=(0, 0, 0)); d.text((5, 3), f'{int(t // 60)}:{t % 60:04.1f}', font=f, fill=(255, 255, 0)); tiles.append(im)
cols = 4; S = Image.new('RGB', (640 * cols, 360 * ((len(tiles) + cols - 1) // cols)))
for i, im in enumerate(tiles): S.paste(im, ((i % cols) * 640, (i // cols) * 360))
S.save(f'{E.ROOT}/work/comp_check.jpg', quality=85); print('ok')
