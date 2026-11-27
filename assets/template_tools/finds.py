"""Every freeze-frame find: name -> (trailer key, source time, box in raw 1920x1080 source pixels, label, sub).
python finds.py -> work/finds_check.jpg (boxes drawn on the filled frames, for checking)."""
FINDS = {
    'f_tvad':    ('T2', 133.6, (760, 240, 1440, 560), 'BIGGEST AD COLLECTION YET', "phil's ammu-nation tv ad"),
}
RAW = {'f_captured'}          # end card: show the uncropped frame (its letterbox is black anyway)
# sub-boxes (raw px) highlighted inside the inset, keyed by cue phrase
STEPS = {}

if __name__ == '__main__':
    import sys
    sys.path.insert(0, 'D:/GTA6/GTA6 Map Timed/tools')
    from PIL import Image, ImageDraw, ImageFont
    import gfx as G
    names = sys.argv[1:] or list(FINDS)
    f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 28)
    tiles = []
    for n in names:
        k, t, box, lab, sub = FINDS[n]
        im = G.tframe(k, t).copy(); d = ImageDraw.Draw(im); b = G.fbox(k, box)
        d.rectangle(b, outline=(255, 0, 255), width=6); d.rectangle([0, 0, 520, 40], fill=(0, 0, 0)); d.text((8, 4), f'{n} {k} {t}', font=f, fill=(255, 255, 0))
        tiles.append(im.resize((640, 360)))
    cols = 3; S = Image.new('RGB', (640 * cols, 360 * ((len(tiles) + cols - 1) // cols)))
    for i, t in enumerate(tiles): S.paste(t, ((i % cols) * 640, (i // cols) * 360))
    S.save('D:/GTA6/GTA6 Map Timed/work/finds_check.jpg', quality=85); print('ok', len(tiles))
