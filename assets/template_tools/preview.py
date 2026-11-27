"""720p review preview of the whole edit (NOT the export): V1 rendered per slot with ffmpeg, every overlay composited
in numpy, voice + music + SFX mixed in numpy, watermarked. Usage: preview.py out.mp4"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as E  # noqa: E402
import tshots  # noqa: E402
import build as BLD  # noqa: E402
from cues import END  # noqa: E402

FINAL = os.environ.get('FINAL') == '1'               # FINAL=1 -> 1080p export: no watermark, zoom punches, high quality
PW, PH, F = (1920, 1080, 30) if FINAL else (1280, 720, 30)
ROOT = E.ROOT; AN = f'{ROOT}/anim'; TMP = f'{ROOT}/work/' + ('final' if FINAL else 'preview'); os.makedirs(TMP, exist_ok=True)
Q = ['-preset', 'medium', '-crf', '16'] if FINAL else ['-preset', 'veryfast', '-crf', '20']
fr = lambda t: round(t * F)


def seg(k_item):
    k, (s, e, kind, src, inn), sf, ef = k_item
    n = ef - sf; out = f'{TMP}/v1_{k:03d}.mp4'
    if kind == 'vid':
        bar = BLD.BARS.get(src, 1.0); a, z = (1.0, 1.045) if k % 2 == 0 else (1.045, 1.0)
        mul = '1'
        if FINAL:                                         # zoom punches, same keyframes as build.py
            for tp in BLD.PUNCH_T:
                fp = fr(tp) - sf
                if 2 <= fp <= n - 16:
                    mul = (f"if(lt(n,{fp}),{mul},if(lt(n,{fp + 4}),1+0.10*(n-{fp})/4,if(lt(n,{fp + 14}),1.10-0.08*(n-{fp + 4})/10,"
                           f"1.02-0.02*(n-{fp + 14})/{max(1, n - fp - 14)})))")
        vf = (f"scale=w='trunc({PW}*{bar}*({a}+({z - a})*n/{max(1, n)})*({mul})/2)*2':h=-2:eval=frame,crop={PW}:{PH},setsar=1")
        cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', f'{inn:.3f}', '-i', tshots.path(src)]
    else:
        vf = f'scale={PW}:{PH},setsar=1'; cmd = ['ffmpeg', '-v', 'error', '-y', '-i', f'{AN}/{src}.mp4']
    cmd += ['-an', '-vf', vf + ',fps=30', '-frames:v', str(n), '-c:v', 'libx264', *Q, '-pix_fmt', 'yuv420p', out]
    subprocess.run(cmd, check=True)
    got = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                              '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip() or 0)
    if got < n:       # pad short segments by holding the last frame
        pad = f'{TMP}/v1_{k:03d}_p.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', f'tpad=stop_mode=clone:stop={n - got}', '-frames:v', str(n),
                        '-c:v', 'libx264', *Q, '-pix_fmt', 'yuv420p', pad], check=True)
        os.replace(pad, out)
    return out


def build_v1():
    items, prev = [], 0
    for k, sh in enumerate(E.SHOTS):
        sf = max(fr(sh[0]), prev); ef = max(fr(sh[1]), sf + 1); prev = ef; items.append((k, sh, sf, ef))
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(seg, items))
    lst = f'{TMP}/list.txt'; open(lst, 'w').write(''.join(f"file '{o}'\n" for o in outs))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', f'{TMP}/v1.mp4'], check=True)
    return f'{TMP}/v1.mp4'


def load_png(p):
    im = Image.open(p).convert('RGBA').resize((PW, PH), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255.0
    ys, xs = np.nonzero(a[..., 3] > 0.004)
    if len(ys) == 0: return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return (y0, y1, x0, x1, a[y0:y1, x0:x1, :3], a[y0:y1, x0:x1, 3:4])


class Mov:
    def __init__(self, p):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'scale={PW}:{PH}', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'],
                                  stdout=subprocess.PIPE)

    def next(self):
        raw = self.p.stdout.read(PW * PH * 4)
        if len(raw) < PW * PH * 4: return None
        a = np.frombuffer(raw, np.uint8).reshape(PH, PW, 4).astype(np.float32) / 255.0
        return a[..., :3], a[..., 3:4]

    def close(self): self.p.stdout.close(); self.p.kill()


def mix_audio(path):
    SR = 48000; N = int(END * SR) + SR
    def load(p, ss=0.0, dur=None):
        cmd = ['ffmpeg', '-v', 'error', '-ss', f'{ss:.3f}', '-i', p] + (['-t', f'{dur:.3f}'] if dur else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
        return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2)
    mix = np.zeros((N, 2), np.float32)
    for p in (BLD.VO, BLD.MUSIC):
        x = load(p)[:N]; mix[:len(x)] += x
    BLD.SFX.clear(); BLD.sound_design()
    import more as M; M.extra_sfx(BLD.S, list(BLD.SFX))
    cache = {}
    for t, name, db, cat, align, dur in BLD.SFX:
        info = BLD.KIT[name]; start = t - info['peak_at'] if align == 'peak' else t
        skip = max(0.0, -start); start = max(0.0, start); length = min(info['len'] - skip, dur or info['len'])
        if name not in cache: cache[name] = load(f'{BLD.KITD}/{name}.wav')
        x = cache[name][int(skip * SR):int((skip + length) * SR)] * 10 ** ((db + BLD.SFX_GAIN + BLD.HEAVY.get(name, 0)) / 20)
        i0 = int(start * SR); i1 = min(N, i0 + len(x)); mix[i0:i1] += x[:i1 - i0]
    peak = np.abs(mix).max()
    if peak > 0.98: mix *= 0.98 / peak
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', path],
                   input=mix.tobytes(), check=True)


def main(out):
    v1 = build_v1(); print('V1 done', flush=True)
    wav = f'{TMP}/mix.wav'; mix_audio(wav); print('audio done', flush=True)
    ov = json.load(open(f'{ROOT}/work/overlays.json'))
    import render as R
    import more as M
    L = dict(M.layers())
    kind = lambda p: 'mov' if p.endswith(('.mov', '.mp4')) else 'png'
    layers = []      # (start, end, kind, path, fade)  in draw order (same as build.py)
    layers += [(s, e, 'mov', p, False) for s, e, p, *_ in L['glitch']]
    layers += [(s, e, 'png', p, False) for s, e, p in ov['tags']]
    layers += [(s, e, 'png', p, True) for s, e, p, *_ in L['hud']]
    layers += [(s, e, 'mov', p, False) for s, e, p, *_ in L['mg']]
    layers += [(*E.card_spans()[n], 'mov', f'{AN}/c_{n}.mov', False) for n in range(1, E.NITEMS + 1)]
    layers += [(*R.build(f'm_{n}')[:2], 'mov', f'{AN}/m_{n}.mov', False) for n in range(1, E.NITEMS + 1)]
    layers += [(s, e, 'png', p, True) for s, e, p, *_ in L['headlines']]
    layers += [(s, e, 'png', p, True) for s, e, p in ov['quotes'] + ov['pills']]
    layers += [(s, e, 'mov', p, False) for s, e, p, *_ in L['punch']]
    layers += [(*R.build(f's_{i}')[:2], 'mov', f'{AN}/s_{i}.mov', False) for i in range(len(E.STAMPS))]
    layers += [(*R.build(f'l_{i}')[:2], 'mov', f'{AN}/l_{i}.mov', False) for i in range(len(E.LIKES))]
    layers += [(s, e, 'png', p, False) for s, e, p, *_ in L['captions']]
    wm = Image.new('RGBA', (PW, PH), (0, 0, 0, 0)); d = ImageDraw.Draw(wm)
    d.text((PW - 20, 18), 'PREVIEW', font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 18), fill=(255, 255, 255, 150), anchor='ra')
    wmp = f'{TMP}/wm.png'; wm.save(wmp); WM = None if FINAL else load_png(wmp)
    pngc, movs = {}, {}
    total = fr(END)
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v1, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{PW}x{PH}', '-r', str(F), '-i', '-',
                            '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16' if FINAL else '21',
                            '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                            '-c:a', 'aac', '-b:a', '320k' if FINAL else '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    last = None
    for i in range(total):
        raw = dec.stdout.read(PW * PH * 3)
        if len(raw) == PW * PH * 3: last = raw
        img = np.frombuffer(last, np.uint8).reshape(PH, PW, 3).astype(np.float32) / 255.0
        t = i / F
        for li, (s, e, kind, p, fade) in enumerate(layers):
            sf, ef = fr(s), fr(e)
            if not (sf <= i < ef):
                if kind == 'mov' and li in movs and i >= ef: movs.pop(li).close()
                if kind == 'png' and i == ef and p in pngc: del pngc[p]      # free finished overlays (1080p RAM)
                continue
            if kind == 'png':
                if p not in pngc: pngc[p] = load_png(p)
                L = pngc[p]
                if L is None: continue
                y0, y1, x0, x1, rgb, a = L
                if fade:
                    k = min(1.0, (i - sf) / 5, (ef - i) / 5); a = a * max(0.0, k)
                img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + rgb * a
            else:
                if li not in movs: movs[li] = Mov(p)
                fr_ = movs[li].next()
                if fr_ is None: continue
                rgb, a = fr_; img = img * (1 - a) + rgb * a
        if WM is not None: y0, y1, x0, x1, rgb, a = WM; img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + rgb * a
        enc.stdin.write((np.clip(img, 0, 1) * 255).astype(np.uint8).tobytes())
        if i % 1800 == 0: print(f'{i / F:.0f}s', flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print('->', out)


if __name__ == '__main__':
    main(sys.argv[1])
