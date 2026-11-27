"""Frame sheets from a preview, for the post-render check: python -I sheet.py <video> <outdir>
Edit SHOTS to the risky moments of the new video (cold open, posts, images, every card, every readout, verdict, outro)."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

vid, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
SHOTS = [  # (label, seconds) - these are the "GTA6 Map Timed" times
    ('cold open', 1.0), ('cold open', 5.0), ('cold open', 14.0), ('promise', 40.0),
    ('card 10', 60.6), ('xp_gi', 72.0), ('caption', 95.0), ('readout 10', 120.2),
    ('card 9', 126.6), ('image Grassrivers', 178.6), ('image Jason', 190.3), ('grab VO', 204.4),
    ('readout 9', 196.2), ('card 8', 200.8), ('readout 8', 256.3), ('card 7', 265.6),
    ('xp_35b', 272.0), ('readout 7', 322.1), ('card 6', 327.0), ('readout 6', 380.9),
    ('card 5', 389.3), ('image Keys', 395.6), ('xp_noroam', 399.7), ('readout 5', 454.2),
    ('card 4', 459.5), ('readout 4', 521.7), ('card 3', 529.0), ('readout 3', 587.4),
    ('card 2', 590.9), ('xp_train', 598.4), ('xp_bus', 604.3), ('g_transit', 625.0),
    ('readout 2', 640.2), ('card 1', 645.7), ('g_explore', 677.0), ('readout 1', 715.9),
    ('g_verdict', 726.0), ('outro', 745.0), ('subscribe', 755.0),
]
TW, TH, COLS, PER = 480, 270, 4, 12
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 18)
tiles = []
for label, t in SHOTS:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', vid, '-frames:v', '1', '-vf', f'scale={TW}:{TH}',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    im = Image.frombytes('RGB', (TW, TH), raw) if len(raw) == TW * TH * 3 else Image.new('RGB', (TW, TH))
    d = ImageDraw.Draw(im); s = f'{label} @{int(t // 60)}:{t % 60:04.1f}'
    d.rectangle([0, 0, d.textlength(s, font=f) + 10, 24], fill=(0, 0, 0)); d.text((5, 2), s, font=f, fill=(255, 255, 0))
    tiles.append(im)
for k in range(0, len(tiles), PER):
    grp = tiles[k:k + PER]; rows = (len(grp) + COLS - 1) // COLS
    sheet = Image.new('RGB', (COLS * TW, rows * TH))
    for i, im in enumerate(grp): sheet.paste(im, ((i % COLS) * TW, (i // COLS) * TH))
    sheet.save(f'{out}/sheet_{k // PER + 1}.jpg', quality=85)
print('sheets', (len(tiles) + PER - 1) // PER)
