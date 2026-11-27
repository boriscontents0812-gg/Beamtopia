"""Facebook Reels (1080x1920, 30 fps) cut from 'GTA 5 vs GTA 6', each built around a hard 3-second hook.
Usage:  shorts.py [name ...]            render reels (no args = all)
        shorts.py plan                  print every reel's pieces and picture fragments
        shorts.py still name t1,t2 out  frames at output times, for checking
v2 (2026-11-15), after "no dead spaces" and "a frame glitch when a clip transitions":
- Full-bleed 9:16 picture, no blurred bands. Every fragment is rebuilt from its source, not cropped out of the 16:9 render: trailer
  and GTA V footage straight from the raw files, Rockstar stills from the 4K originals, X posts rendered natively at 1080x1920 on
  the banner, and the 16:9 explainer graphics swapped for footage from the same chapter.
- No flash frames: consecutive bits of the same long-form shot are merged (one continuous clip, no replayed post intros), any
  fragment under 0.4 s is absorbed by its neighbour, and every footage in-point goes through tshots.safe_in.
- No dead air: pauses over 0.2 s inside a piece are cut to 0.07 s. Voice comes from the clean voice track over one continuous
  music bed, so the trims don't stutter the music.
Overlay: hook headline on screen from frame 0 (pops from 110%), shrinks into a title when the first sentence ends, word-by-word
captions, comment question in the last 2.6 s, soft top/bottom shading for legibility. Theft Beam banner colours, no punch words."""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx as G  # noqa: E402
import edit as E  # noqa: E402
import tshots  # noqa: E402
from cues import WORDS, SEC  # noqa: E402
from src import FILES, BARS  # noqa: E402

ROOT = 'D:/GTA6/GTA6 Map Timed'; OUTD = f'{ROOT}/shorts'; TMP = f'{ROOT}/work/shorts'
os.makedirs(OUTD, exist_ok=True); os.makedirs(TMP, exist_ok=True)
VO, MUSIC = f'{ROOT}/vo/voiceover.wav', f'{ROOT}/vo/music_bed_v1.wav'
KITD = 'D:/GTA6/Day One/sfx'; KIT = json.load(open(f'{KITD}/kit.json'))
W, H, FPS, SR = 1080, 1920, 30, 48000
ORANGE, GOLD, DARK = G.PINK, G.VIOLET, (22, 3, 3)
TITLE_Y, CAP_Y = 352, 1400              # hook/title centre, caption centre (clear of FB's top bar, right buttons and bottom text)
POST_BOX, POST_CY = (1000, 740), 862    # X post card: max size and centre on the vertical canvas (ends above the captions)
PAUSE_MAX, PAUSE_KEEP, MIN_FRAG = 0.20, 0.07, 0.40
EDGE = 0.40                             # no source cut closer than this to either end of a footage clip (else a 1-12 frame sliver)
POST_IN = 0.17                          # posts start 5 frames into their entrance, so frame 1 already shows the card
SCAN = f'{ROOT}/work/shorts_scan'; os.makedirs(SCAN, exist_ok=True)
# moments that are Rockstar's own edit but read as a glitch at Reels speed: a 2-frame light flare into a cut, a silhouette wipe
EXTRA_BAD = {'LT': [(47.40, 48.30), (50.40, 50.75), (76.0, 90.2)],   # + a pedestrian crossing the lens at LT 47.6
             # title cards the long-form used on purpose: a 9:16 crop chops their text
             'EL': [(13.5, 22.5)], 'VT': [(27.0, 30.5)]}


def src_scan(key):
    """Every hard cut, dissolve step and near-black frame in a source video, found the same way as shorts_flashcheck (colour
    histogram of the middle band). tshots' cut list misses some edits in the trailers (whips, dissolves, fades to black)."""
    cj = f'{SCAN}/{key}.json'
    if os.path.exists(cj): return json.load(open(cj))
    w, h = 160, 90
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', FILES[key], '-vf', f'fps={FPS},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)[:, int(h * 0.2):int(h * 0.8)]
    luma = fr.mean(axis=(1, 2, 3))
    q = (fr // 32).astype(np.int32); idx = (q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]).reshape(len(fr), -1)
    hist = np.stack([np.bincount(r, minlength=512) for r in idx]).astype(np.float32); hist /= hist.sum(1, keepdims=True)
    d = 0.5 * np.abs(np.diff(hist, axis=0)).sum(1)
    out = dict(cuts=[round((i + 1) / FPS, 3) for i, v in enumerate(d) if v > 0.40], dark=[round(i / FPS, 3) for i, v in enumerate(luma) if v < 16])
    json.dump(out, open(cj, 'w')); return out

# pieces: (paragraph, first words, last words[, (source key, time)]) - words inclusive, matched on the spoken words. The optional
# (key, t) puts raw trailer footage under that piece: used to open a reel on motion, never on a still card. t must start a shot.
REELS = {
    '01_cops': dict(
        hook=[[("GTA 6 COPS", 0)], [("DON'T KNOW", 1)], [("WHERE YOU ARE", 0)]],
        end='COULD YOU ESCAPE THEM?',
        pieces=[('p01', 'In GTA Six, the cops', 'know where you are.'),
                ('p01', 'Somebody has to actually', 'lose you completely.'),
                ('p13', 'In GTA Five, the cops basically', 'hiding for a bit.'),
                ('p13', "But the stars aren't", 'a camera catches it.'),
                ('p13', "There's a new hollow star", 'anything about you.'),
                ('p13', 'Changing your whole outfit', 'stays off the cameras.'),
                ('p13', 'Jason and Lucia can split up', 'other one gets away.'),
                ('p13', 'In GTA Five, losing the cops', "it's a plan.")]),
    '02_cars': dict(
        hook=[[("SCAN", 1), ("A CAR", 0)], [("BEFORE YOU", 0)], [("STEAL IT", 0)]],
        end="FIRST CAR YOU'RE STEALING?",
        pieces=[('p10', 'In GTA Six, you can scan', 'alarmed or tracked.'),
                ('p10', 'In GTA Five, you walked up', 'That was it.'),
                ('p10', 'Cars have security tiers', 'or ditch the car.'),
                ('p10', "And you can't sell anything", 'harder than it sounds.'),
                ('p10', 'Some fences will even point', 'the police impound.')]),
    '03_npcs': dict(
        hook=[[("GTA 6 NPCs HAVE", 0)], [("600,000", 1)], [("ANIMATIONS", 0)]],
        end='GREET THEM OR TAUNT THEM?',
        swap=[('T2', 86.95), ('T1', 28.98)],            # under "every NPC is individually art directed": a street of people, a club crowd
        pieces=[('p01', 'the people walking past', 'thousand animations.', ('T1', 55.03)),
                ('p01', 'GTA Five had fifty-five', 'fifty-five thousand.'),
                ('p07', "GTA Five's pedestrians were", 'run away screaming.'),
                ('p07', 'Every NPC is individually', 'fit their size.'),
                ('p07', 'And you can actually talk', 'before it starts.'),
                ('p07', 'They also notice you', 'trouble on their own.'),
                ('p07', "GTA Five's city felt like", 'opinions about you.')]),
    '04_money': dict(
        hook=[[("GTA 6 MISSIONS", 0)], [("COST MONEY", 1)]],
        end='HOW FAST WILL YOU GO BROKE?',
        swap=[('PS', 43.2), ('T1', 50.3), ('LT', 71.0), ('PS', 9.2), ('T1', 77.0)],   # blow the safe, crack it, cops first, surround, back exit
        pieces=[('p11', 'Dexerto reported that some', 'between them.', ('LT', 32.99)),
                ('p11', 'In GTA Five, the money was', 'the next mission.'),
                ('p11', 'In GTA Six, money is part', 'to keep progressing,'),
                ('p11', 'You make it by stealing', 'through a fence.'),
                ('p11', 'So GTA Six is turning', 'first ten hours.')]),
    '05_launch': dict(
        hook=[[("GTA 6 IS", 0)], [("212 GB", 1)]],
        end='ARE YOU PLAYING DAY ONE?',
        pieces=[('p02', 'IGN reports the pre-load', 'a base PS5.', ('T1', 35.70)),
                ('p02', 'GTA Six lands on November', 'X and S only.'),
                ('p02', 'The standard edition is', 'three months of 2027.'),
                ('p02', "The thing I'm watching", 'about a week.')]),
}


def norm(w): return re.sub(r"[^a-z0-9'\-]", '', w.lower().replace('\u2019', "'"))


def find(p, phrase, after=-1.0):
    ws = [w for w in WORDS if w['p'] == p and w['s'] >= after - 1e-6]; ph = [norm(x) for x in phrase.split()]
    for i in range(len(ws) - len(ph) + 1):
        if all(norm(ws[i + k]['w']) == ph[k] for k in range(len(ph))): return ws[i], ws[i + len(ph) - 1]
    raise KeyError(f'{p}: "{phrase}" not found')


# ---------------------------------------------------------------- timeline: pieces -> sub-pieces with the dead air cut out
def timeline(name):
    pieces, t = [], 0.0
    for pc in REELS[name]['pieces']:
        p, a, b = pc[:3]
        w0, _ = find(p, a); _, w1 = find(p, b, after=w0['s'])
        i0, i1 = WORDS.index(w0), WORDS.index(w1); ws = WORDS[i0:i1 + 1]
        runs, cur = [], [ws[0]]
        for w in ws[1:]:
            if w['s'] - cur[-1]['e'] > PAUSE_MAX: runs.append(cur); cur = []
            cur.append(w)
        runs.append(cur)
        prev_e = WORDS[i0 - 1]['e'] if i0 > 0 else 0.0
        next_s = WORDS[i1 + 1]['s'] if i1 + 1 < len(WORDS) else w1['e'] + 1
        subs, at0 = [], t
        for k, r in enumerate(runs):
            s = max(r[0]['s'] - (0.03 if k == 0 else PAUSE_KEEP / 2), prev_e + 0.01 if k == 0 else -1)
            e = r[-1]['e'] + (0.10 if k == len(runs) - 1 else PAUSE_KEEP / 2)
            if k == len(runs) - 1: e = min(e, next_s - 0.02)
            subs.append(dict(src=round(s, 3), dur=round(e - s, 3), at=round(t, 3),
                             words=[dict(w=x['w'], s=t + x['s'] - s, e=t + x['e'] - s) for x in r]))
            t += e - s
        pieces.append(dict(at=at0, dur=t - at0, vid=pc[3] if len(pc) > 3 else None, subs=subs, para=p))
    return pieces, t


# ---------------------------------------------------------------- picture: long-form shots -> vertical fragments
def para_at(t):
    return next((p for p in E.para_order()[::-1] if t >= (0.0 if p == 'p01' else SEC[p]['start'] - 0.06)), 'p01')


def visual_plan(pieces, swap=()):
    """swap: footage, in order, for the stretches where the long-form showed a 16:9 graphic."""
    swap = list(swap)
    frags, pool_i = [], {}
    for pi, pc in enumerate(pieces):
        punch = 0.12 if pi == 0 else 0.05
        if pc['vid']:
            frags.append(dict(t0=pc['at'], dur=pc['dur'], kind='raw', key=pc['vid'][0], t=pc['vid'][1], punch=punch)); continue
        entries = []
        for sub in pc['subs']:
            s, e = sub['src'], sub['src'] + sub['dur']
            for k, (a, b, kind, src, inn) in enumerate(E.SHOTS):
                if a < e and b > s:
                    lo, hi = max(a, s), min(b, e); entries.append(dict(t0=sub['at'] + lo - s, dur=hi - lo, shot=k, off=lo - a))
        merged = []                                     # same long-form shot again (only a pause cut between): one continuous clip
        for en in entries:
            if merged and merged[-1]['shot'] == en['shot']: merged[-1]['dur'] = en['t0'] + en['dur'] - merged[-1]['t0']
            else: merged.append(dict(en))
        changed = True                                  # absorb slivers: a fragment under MIN_FRAG is a flash
        while changed and len(merged) > 1:
            changed = False
            for i, f in enumerate(merged):
                if f['dur'] < MIN_FRAG:
                    if i == 0: nx = merged[1]; nx['t0'] = f['t0']; nx['dur'] += f['dur']; nx['off'] -= f['dur']
                    else: merged[i - 1]['dur'] += f['dur']
                    merged.pop(i); changed = True; break
        for j, f in enumerate(merged):
            a, b, kind, src, inn = E.SHOTS[f['shot']]
            fr = dict(t0=f['t0'], dur=f['dur'], punch=punch if j == 0 else 0.0)
            if kind == 'vid': fr.update(kind='raw', key=src, t=inn + f['off'])
            elif kind == 'still' and src.startswith('gr_'):
                _, key, ts = src.split('_', 2); fr.update(kind='raw', key=key, t=float(ts) - 0.3 * (b - a) + f['off'])
            elif kind == 'still': fr.update(kind='still', name=src, off=f['off'], shot_dur=b - a)
            elif kind == 'gfx' and src.startswith('xp_'): fr.update(kind='post', name=src, off=max(POST_IN, f['off']), shot_dur=b - a)
            else:                                       # 16:9 explainer graphic or find: ~3 s shots of footage from the chapter instead
                p = para_at(a); n = max(1, round(f['dur'] / 3.0)); d = f['dur'] / n
                for c in range(n):
                    frags.append(dict(t0=f['t0'] + c * d, dur=d, punch=fr['punch'] if c == 0 else 0.0, kind='raw', key=None, t=0.0, pool=p))
                continue
            frags.append(fr)
    def clean_in(key, t, d):
        """An in-point near t whose window has no source cut within EDGE of either end, no title card, and fits in the file."""
        sc = src_scan(key); cs = sorted(set(tshots.cuts(key)) | set(sc['cuts'])); dark = sc['dark']; dur_k = tshots.duration(key)
        for cand in [t] + [t + k * s for k in range(1, 40) for s in (0.1, -0.1)]:
            if cand < 0 or cand + d > dur_k - 0.05 or tshots.bad(key, cand, d): continue
            if any(cand < b and cand + d > a for a, b in EXTRA_BAD.get(key, ())): continue
            if any(cand - 0.05 <= x <= cand + d + 0.05 for x in dark): continue                  # fades to black, black cards
            if not any(cand - EDGE < c < cand + EDGE or cand + d - EDGE < c < cand + d + 0.02 for c in cs): return round(cand, 3)
        return None

    used = []                                           # (key, start, end) already on screen in this reel: never show a clip twice
    clash = lambda k, t, d: any(k == uk and t < ue and t + d > us for uk, us, ue in used)

    def pick_pool(p, d):
        for key, tt in E.POOL.get(p, []) + E.POOL5.get(p, []) + E.POOL['p01b'] + E.POOL['p14'] + [x for q in E.para_order() for x in E.POOL.get(q, [])]:
            if key in tshots.GTA5 and p not in ('p01', 'p01b'): continue          # graphics were about GTA 6: keep the footage GTA 6
            inn = clean_in(key, tt, d)
            if inn is not None and not clash(key, inn, d): return key, inn
        return None, None
    for fr in frags:                                    # every footage in-point flash-safe, clear of title cards, not a repeat
        if fr['kind'] != 'raw': continue
        if fr['key'] is None:
            while swap:
                key, tt = swap.pop(0); inn = clean_in(key, tt, fr['dur'])
                if inn is not None and not clash(key, inn, fr['dur']): fr['key'], fr['t'] = key, inn; break
            if fr['key'] is None: fr['key'], fr['t'] = pick_pool(fr['pool'], fr['dur'])
        else:
            t = max(0.0, fr['t']); inn = clean_in(fr['key'], t, fr['dur'])
            if inn is None or clash(fr['key'], inn, fr['dur']):
                k2, i2 = pick_pool(para_at(fr['t0']) if fr.get('pool') is None else fr['pool'], fr['dur'])
                if k2: fr['key'], inn = k2, i2
            fr['t'] = inn if inn is not None else t
        used.append((fr['key'], fr['t'], fr['t'] + fr['dur']))
    return frags


def enc(path):
    return ['-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', str(FPS), path]


def render_frag(i, fr, f0, f1):
    n = f1 - f0; out = f'{TMP}/frag_{i:03d}.mp4'
    if fr['kind'] == 'raw':
        bar = BARS.get(fr['key'], 1.0); pk = fr['punch']
        z = f"1+0.04*n/{max(1, n)}" + (f"+{pk}*max(0\\,1-n/10)" if pk else '')
        vf = (f"fps={FPS},scale={round(1920 * bar / 2) * 2}:-2,crop=1920:1080,crop=608:1080,"
              f"scale=w='trunc({W}*({z})/2)*2':h='trunc({H}*({z})/2)*2':eval=frame,crop={W}:{H},setsar=1")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{fr['t']:.3f}", '-i', FILES[fr['key']], '-vf', vf, '-frames:v', str(n)] + enc(out), check=True)
    else:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-'] + enc(out),
                             stdin=subprocess.PIPE)
        if fr['kind'] == 'still':
            img = Image.open(f'{E.STILLS}/{fr["name"]}.jpg').convert('RGB'); base = G.cover(img, round(W * 1.12), round(H * 1.12))
            k = sum(map(ord, fr['name'])); z0, z1 = (1.0, 1.07) if k % 2 == 0 else (1.07, 1.0)
            for j in range(n):
                u = min(1.0, max(0.0, (fr['off'] + j / FPS) / max(0.1, fr['shot_dur']))); z = max(1.0, z0 + (z1 - z0) * u + fr['punch'] * max(0.0, 1 - j / 10))
                cw, ch = base.width / z, base.height / z; x0, y0 = (base.width - cw) / 2, (base.height - ch) / 2
                p.stdin.write(base.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).tobytes())
        else:
            sys.path.insert(0, 'D:/GTA6/X Posts/tools'); import xpost as XP
            cfg = dict(next(c for c in XP.load_cfg() if c['id'] == E.XPOSTS[fr['name']])); cfg['dur'] = fr['shot_dur']
            frame, _, _ = XP.make_frame_fn(cfg, 'tb', False, size=(W, H), fit_box=POST_BOX, center_y=POST_CY)
            for j in range(n): p.stdin.write(frame(fr['off'] + j / FPS).convert('RGB').tobytes())
        p.stdin.close(); p.wait()
    got = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                              '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip() or 0)
    if got != n:                                        # exact frame count, or the concat drifts
        fix = out.replace('.mp4', '_x.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', f'tpad=stop_mode=clone:stop={max(0, n - got)}', '-frames:v', str(n)] + enc(fix), check=True)
        os.replace(fix, out)
    return out


# ---------------------------------------------------------------- text layers
def run_layer(text, size, hl, stroke):
    f = G.font('black', size); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), text, font=f, stroke_width=stroke)
    w, h = r - l + 24, b - t + 24
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text((12 - l, 12 - t), text, font=f, fill=255)
    st = Image.new('L', (w, h), 0); ImageDraw.Draw(st).text((12 - l, 12 - t), text, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    out = Image.new('RGBA', (w, h + 8), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h + 8), DARK + (0,)); s2 = Image.new('L', (w, h + 8), 0); s2.paste(st, (0, 8)); sh.putalpha(s2.point(lambda v: v * 0.8))
    out.alpha_composite(sh)
    ol = Image.new('RGBA', (w, h), DARK + (0,)); ol.putalpha(st); out.alpha_composite(ol, (0, 0))
    body = (G.hgrad(w, h, GOLD, ORANGE) if hl else Image.new('RGBA', (w, h), (255, 255, 255, 255))).copy(); body.putalpha(m); out.alpha_composite(body)
    return out


def lines_layer(lines, size, maxw, stroke_k=0.11, gap_k=0.04):
    """lines: [[(text, highlighted), ...], ...] -> one centred RGBA block, the size shrunk until every line fits maxw."""
    while True:
        st = max(4, round(size * stroke_k)); rows = []
        for ln in lines:
            runs = [run_layer(txt, size, hl, st) for txt, hl in ln]; sp = round(size * 0.22) - 24
            rows.append((runs, sum(r.width for r in runs) + sp * (len(runs) - 1), max(r.height for r in runs), sp))
        if max(r[1] for r in rows) <= maxw or size <= 30: break
        size -= 4
    gap = round(size * gap_k) - 10; total = sum(r[2] for r in rows) + gap * (len(rows) - 1)
    out = Image.new('RGBA', (max(r[1] for r in rows), total), (0, 0, 0, 0)); y = 0
    for runs, rw, rh, sp in rows:
        x = (out.width - rw) // 2
        for r in runs: out.alpha_composite(r, (x, y + rh - r.height)); x += r.width + sp
        y += rh + gap
    return out


def all_words(pieces): return [w for pc in pieces for sub in pc['subs'] for w in sub['words']]


def cap_groups(pieces, skip_until):
    """Word captions in groups of up to 3 words (break on pauses and sentence ends), skipping the hook line."""
    ws = [w for w in all_words(pieces) if w['s'] >= skip_until - 0.01]
    groups, cur = [], []
    for w in ws:
        if cur and (w['s'] - cur[-1]['e'] > 0.35 or len(cur) >= 3): groups.append(cur); cur = []
        cur.append(w)
        if w['w'].rstrip('"\u201d').endswith(('.', '?', '!', ',')): groups.append(cur); cur = []
    if cur: groups.append(cur)
    out = []
    for gi, g in enumerate(groups):
        end = groups[gi + 1][0]['s'] if gi + 1 < len(groups) else g[-1]['e'] + 0.3
        for k, w in enumerate(g):
            s = w['s']; e = g[k + 1]['s'] if k + 1 < len(g) else min(end, g[-1]['e'] + 0.45)
            out.append((s, e, [x['w'].upper().strip('"\u201c\u201d') for x in g], k))
    return out


def hook_end_time(pieces):
    """The hook headline holds until the first sentence or clause that ends after 2 s (so captions never wait 8 s)."""
    ws = [w for sub in pieces[0]['subs'] for w in sub['words']]
    for w in ws:
        if w['e'] >= 2.0 and w['w'].rstrip('"\u201d').endswith(('.', ',', '?', '!')): return min(w['e'] + 0.1, pieces[0]['dur'])
    return pieces[0]['dur']


def overlay_frames(name, pieces, dur):
    R = REELS[name]
    hook = lines_layer([[(t, hl) for t, hl in ln] for ln in R['hook']], 116, 930)     # x1.10 pop at frame 0 still fits 1080
    endq = lines_layer([[(R['end'], 0)]], 76, 960)
    hook_end = hook_end_time(pieces); caps = cap_groups(pieces, hook_end); cap_cache = {}
    shade = np.zeros((H, 1, 4), np.uint8); shade[..., :3] = DARK
    ys = np.arange(H)
    shade[:, 0, 3] = np.clip(np.maximum(150 * (1 - ys / 640), 165 * (ys - 1180) / 740), 0, 255).astype(np.uint8)   # top and bottom only
    static = Image.fromarray(np.repeat(shade, W, axis=1), 'RGBA')

    def ease(x): return 1 - (1 - min(1.0, max(0.0, x))) ** 3

    def frame(t):
        im = static.copy()
        u = ease((t - hook_end) / 0.3)                                  # hook -> title
        s = (1.0 + 0.10 * (1 - ease(t / 0.25))) * (1 - 0.34 * u)
        endk = ease((t - (dur - 2.6)) / 0.25); y = TITLE_Y - 70 * u
        if endk < 1: G.place(im, hook, W / 2, y, scale=s, alpha=1 - endk)
        if endk > 0: G.place(im, endq, W / 2, TITLE_Y - 70, scale=0.9 + 0.1 * endk, alpha=endk)
        cur = next((c for c in caps if c[0] <= t < c[1]), None)
        if cur:
            key = (tuple(cur[2]), cur[3])
            if key not in cap_cache:     # the word being spoken gets the gold-orange gradient, the rest stay white
                cap_cache[key] = lines_layer([[(wd, i == cur[3]) for i, wd in enumerate(cur[2])]], 92, 880, 0.12)
            G.place(im, cap_cache[key], W / 2, CAP_Y, scale=1 + 0.08 * (1 - ease((t - cur[0]) / 0.12)))
        return im
    return frame


# ---------------------------------------------------------------- audio: clean voice, pauses cut, one continuous bed, SFX
def load(p, ss=0.0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{ss:.3f}', '-i', p] + (['-t', f'{dur:.3f}'] if dur else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()


def audio(name, pieces, frags, dur, path):
    N = int(dur * SR) + SR // 10; mix = np.zeros((N, 2), np.float32); fade = int(0.008 * SR)
    for pc in pieces:
        for sub in pc['subs']:
            x = load(VO, sub['src'], sub['dur'])
            if len(x) > 2 * fade:
                ramp = np.linspace(0, 1, fade, dtype=np.float32)[:, None]; x[:fade] *= ramp; x[-fade:] *= ramp[::-1]
            i0 = int(sub['at'] * SR); mix[i0:i0 + len(x)] += x[:N - i0]
    bed = load(MUSIC, pieces[0]['subs'][0]['src'], dur + 0.2)[:N]; mix[:len(bed)] += bed

    def sfx(t, nm, db, peak=True):
        info = KIT[nm]; start = t - (info['peak_at'] if peak else 0); skip = max(0.0, -start); start = max(0.0, start)
        x = load(f'{KITD}/{nm}.wav')[int(skip * SR):] * 10 ** (db / 20); i0 = int(start * SR); i1 = min(N, i0 + len(x)); mix[i0:i1] += x[:i1 - i0]
    sfx(0.0, 'bass_hit', -13); sfx(0.02, 'whoosh_fast', -19)                       # the hook lands on frame 0
    sfx(hook_end_time(pieces), 'pop', -18)                                       # hook settles into the title
    for pc in pieces[1:]: sfx(pc['at'], 'whoosh_crop', -19)                      # every jump between pieces
    for fr in frags:
        if fr['kind'] == 'post' and fr['off'] < 0.6: sfx(fr['t0'] + 0.75 - fr['off'], 'marker', -17, peak=False)   # highlighter sweep
    sfx(dur - 2.6, 'pop', -16)                                                   # comment question
    mix *= 0.97 / max(0.97, float(np.abs(mix).max()))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', path], input=mix.tobytes(), check=True)


# ---------------------------------------------------------------- render
def render(name):
    pieces, dur = timeline(name); frags = visual_plan(pieces, REELS[name].get('swap', ())); out = f'{OUTD}/{name}.mp4'
    for f in os.listdir(TMP): os.remove(f'{TMP}/{f}')
    parts, total = [], round(dur * FPS)
    for i, fr in enumerate(frags):
        f0 = round(fr['t0'] * FPS); f1 = total if i == len(frags) - 1 else round((fr['t0'] + fr['dur']) * FPS)
        parts.append(render_frag(i, fr, f0, f1))
    lst = f'{TMP}/list.txt'; open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    base = f'{TMP}/base.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', base], check=True)
    wav = f'{TMP}/mix.wav'; audio(name, pieces, frags, dur, wav)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', base, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav,
           '-filter_complex', '[0:v][1:v]overlay=0:0[v];[2:a]loudnorm=I=-14:TP=-1.5:LRA=11[aud]', '-map', '[v]', '-map', '[aud]',
           '-frames:v', str(total), '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS),
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); frame = overlay_frames(name, pieces, dur)
    for i in range(total): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    kinds = {}
    for fr in frags: kinds[fr['kind']] = kinds.get(fr['kind'], 0) + 1
    return f'{name}: {dur:.1f}s, {len(frags)} shots {kinds} -> {out}'


def still(name, ts, out):
    tiles = []
    for t in ts:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', f'{OUTD}/{name}.mp4', '-frames:v', '1', '-vf', 'scale=360:640',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        tiles.append(Image.frombytes('RGB', (360, 640), raw))
    S = Image.new('RGB', (370 * len(tiles), 640), (10, 10, 10))
    for i, t in enumerate(tiles): S.paste(t, (i * 370, 0))
    S.save(out, quality=88)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'still': still(a[1], [float(x) for x in a[2].split(',')], a[3]); sys.exit()
    if a and a[0] == 'plan':
        for nm in (a[1:] or REELS):
            pieces, dur = timeline(nm); frags = visual_plan(pieces, REELS[nm].get('swap', ()))
            gaps = sum(sub['dur'] for pc in pieces for sub in pc['subs'])
            print(f'== {nm}: {dur:.1f}s, {sum(len(pc["subs"]) for pc in pieces)} voice cuts, {len(frags)} shots, '
                  f'shortest {min(f["dur"] for f in frags):.2f}s')
            for fr in frags:
                what = f"{fr['key']} {fr['t']:.2f}" if fr['kind'] == 'raw' else f"{fr['name']} +{fr['off']:.2f}"
                print(f"   {fr['t0']:6.2f} {fr['dur']:5.2f}s {fr['kind']:5s} {what}")
        sys.exit()
    for nm in (a or list(REELS)): print(render(nm), flush=True)
