"""Full-resolution frame grabs and crops for reading small text.
Usage: zoom.py out.jpg KEY:t[:x0,y0,x1,y1] ...   (crop in 1920x1080 source pixels; each tile is 960 wide)"""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

BROLL = 'D:/GTA6/Day One/broll'
TFILE = {'T1': 'rs_QdBZY2fkU-0', 'T2': 'rs_VQRLujxTm3c', 'LT': 'rs_rz1B4B2yBZY', 'PL': 'rs__yl5ELcmugI', 'PS': 'rs_8L0CzL2V72c',
         'CA': 'rs_EiQEBYDox_k', 'EL': 'rs_qq76pQsI1iw'}
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 20)


def frame(key, t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', f'{BROLL}/{TFILE[key]}.mp4', '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (1920, 1080), raw)


def parse_t(s):
    p = s.split(':'); return float(p[0]) * 60 + float(p[1]) if len(p) == 2 else float(s)


tiles = []
for spec in sys.argv[2:]:
    key, rest = spec.split(':', 1)
    if '@' in rest: t, box = rest.split('@'); box = tuple(int(v) for v in box.split(','))
    else: t, box = rest, (0, 0, 1920, 1080)
    im = frame(key, parse_t(t)).crop(box)
    s = 960 / im.width; im = im.resize((960, max(1, round(im.height * s))), Image.LANCZOS)
    d = ImageDraw.Draw(im); lab = f'{key} {t}'
    d.rectangle([0, 0, d.textlength(lab, font=f) + 10, 26], fill=(0, 0, 0)); d.text((5, 3), lab, font=f, fill=(255, 255, 0))
    tiles.append(im)
cols = 2 if len(tiles) > 1 else 1
rows = []
for i in range(0, len(tiles), cols):
    r = tiles[i:i + cols]; rows.append((r, max(x.height for x in r)))
S = Image.new('RGB', (960 * cols, sum(h for _, h in rows)))
y = 0
for r, h in rows:
    for j, im in enumerate(r): S.paste(im, (j * 960, y))
    y += h
S.save(sys.argv[1], quality=88)
print(sys.argv[1], S.size)
