"""Contact sheets for frame-by-frame scanning. Usage: sheets.py KEY step [w h cols per_sheet]
Writes sheets/<KEY>_NN.jpg, each frame labelled with the trailer key and source time."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

import sys as _s; _s.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from src import FILES  # noqa: E402
OUT = 'D:/GTA6/GTA6 Map Timed/sheets'
key, step = sys.argv[1], float(sys.argv[2])
w, h, cols, per = (int(x) for x in (sys.argv[3:7] if len(sys.argv) > 6 else (384, 216, 5, 30)))
src = FILES[key]
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 17)


def grab(t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={w}:{h}',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (w, h), raw) if len(raw) == w * h * 3 else Image.new('RGB', (w, h))


ts = [round(step / 2 + i * step, 2) for i in range(int(dur / step))]
with ThreadPoolExecutor(8) as ex: ims = list(ex.map(grab, ts))
for n in range(0, len(ts), per):
    chunk = list(zip(ims[n:n + per], ts[n:n + per]))
    rows = (len(chunk) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, rows * h)); d = ImageDraw.Draw(S)
    for i, (im, t) in enumerate(chunk):
        x, y = (i % cols) * w, (i // cols) * h; S.paste(im, (x, y))
        lab = f'{key} {int(t // 60)}:{t % 60:05.2f}'
        d.rectangle([x, y, x + d.textlength(lab, font=f) + 8, y + 21], fill=(0, 0, 0)); d.text((x + 4, y + 2), lab, font=f, fill=(255, 255, 0))
    S.save(f'{OUT}/{key}_{n // per:02d}.jpg', quality=82)
print(key, len(ts), 'frames', (len(ts) + per - 1) // per, 'sheets')
