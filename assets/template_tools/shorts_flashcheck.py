"""Flash-frame check for the Reels: decode each one at 108x192 grey, find hard cuts from frame-to-frame differences, and flag any
shot shorter than MIN_FRAMES. Usage: shorts_flashcheck.py [name ...]   (no args = every mp4 in shorts/)"""
import os, subprocess, sys
import numpy as np

OUTD = 'D:/GTA6/GTA6 Map Timed/shorts'; w, h = 108, 192; MIN_FRAMES = 8; CUT = 0.45


def cuts(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    # the middle band only (captions and title change all the time), as a colour histogram: motion barely moves it, a cut does
    band = fr[:, int(h * 0.30):int(h * 0.66), :, :] // 32
    idx = (band[..., 0].astype(np.int32) * 64 + band[..., 1] * 8 + band[..., 2]).reshape(len(fr), -1)
    hist = np.stack([np.bincount(r, minlength=512) for r in idx]).astype(np.float32); hist /= hist.sum(1, keepdims=True)
    d = 0.5 * np.abs(np.diff(hist, axis=0)).sum(1)            # 0 = same colours, 1 = nothing in common
    return [i + 1 for i, v in enumerate(d) if v > CUT], len(fr)


if __name__ == '__main__':
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(OUTD) if f.endswith('.mp4'))
    bad_total = 0
    for n in names:
        cs, total = cuts(f'{OUTD}/{n}.mp4')
        edges = [0] + cs + [total]
        short = [(a, b - a) for a, b in zip(edges, edges[1:]) if b - a < MIN_FRAMES and a > 0]
        bad_total += len(short)
        print(f'{n}: {total} frames, {len(cs)} cuts, shots under {MIN_FRAMES} frames: ' +
              (', '.join(f'{a / 30:.2f}s ({k}f)' for a, k in short) if short else 'none'))
    print('problems:', bad_total)
