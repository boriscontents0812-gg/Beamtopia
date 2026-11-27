"""Premiere xmeml for 'GTA 5 vs GTA 6: How Much Has Actually Changed?'. Usage: build.py out.xml
V1 trailer footage / b-roll images / X posts / freeze-frame finds / graphics, V2 source tags, V3 number cards, V4 quotes + pills, V5 stamps + like/sub,
V6 captions, A1 voice, A2 music bed, A3+ SFX."""
import json, os, subprocess, sys, urllib.parse
from fractions import Fraction
from xml.sax.saxutils import escape
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as E  # noqa: E402
import tshots  # noqa: E402
from cues import cue, SEC, END  # noqa: E402
from finds import STEPS  # noqa: E402
import render as RR  # noqa: E402
import more as M  # noqa: E402
PUNCH_T = M.punch_zoom_times()

F, FW, FH = 30, 1920, 1080
ROOT = E.ROOT; AN = f'{ROOT}/anim'
KITD = 'D:/GTA6/Day One/sfx'; KIT = json.load(open(f'{KITD}/kit.json'))
from src import BARS  # noqa: E402
SFX_GAIN = -9; HEAVY = {'sub_boom': -4, 'bass_hit': -3, 'boom': -3}
MUSIC = f'{ROOT}/vo/music_bed_v1.wav'; VO = f'{ROOT}/vo/voiceover.wav'


def fr(t): return round(t * F)
def rate(b, n='FALSE'): return f'<rate><timebase>{b}</timebase><ntsc>{n}</ntsc></rate>'
def url(p): return 'file://localhost/' + urllib.parse.quote(p, safe="/()-_.!',~").replace(':', '%3a')


_pr = {}


def probe(p):
    if p not in _pr:
        o = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', p]))
        v = [s for s in o['streams'] if s['codec_type'] == 'video']
        _pr[p] = (int(v[0]['width']) if v else 0, int(v[0]['height']) if v else 0, float(Fraction(v[0]['r_frame_rate'])) if v else float(F),
                  float(o['format']['duration']), any(s['codec_type'] == 'audio' for s in o['streams']))
    return _pr[p]


def level(v):
    return ('<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels</effectcategory>'
            '<effecttype>audiolevels</effecttype><mediatype>audio</mediatype><parameter><parameterid>level</parameterid><name>Level</name>'
            f'<valuemin>0</valuemin><valuemax>3.98109</valuemax><value>{v}</value></parameter></effect></filter>')


def motion(scale, kf=None, opacity=None):
    sc = (f'<parameter><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>{scale:.4f}</value>'
          + (''.join(f'<keyframe><when>{w}</when><value>{v:.4f}</value></keyframe>' for w, v in kf) if kf else '') + '</parameter>')
    out = ('<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype>'
           f'<mediatype>video</mediatype>{sc}<parameter><parameterid>center</parameterid><name>Center</name><value><horiz>0</horiz><vert>0</vert>'
           '</value></parameter></effect></filter>')
    if opacity:
        out += ('<filter><effect><name>Opacity</name><effectid>opacity</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype>'
                '<mediatype>video</mediatype><parameter><parameterid>opacity</parameterid><name>opacity</name><valuemin>0</valuemin><valuemax>100</valuemax>'
                '<value>100</value>' + ''.join(f'<keyframe><when>{w}</when><value>{v}</value></keyframe>' for w, v in opacity) + '</parameter></effect></filter>')
    return out


class B:
    def __init__(self): self.files, self.n = {}, 0

    def file(self, p, kind):
        if p in self.files: return f'<file id="{self.files[p]}"/>'
        i = self.files[p] = f'f{len(self.files) + 1}'; name = escape(os.path.basename(p))
        if kind == 'img':
            w, h = Image.open(p).size
            return (f'<file id="{i}"><name>{name}</name><pathurl>{url(p)}</pathurl>{rate(F)}<duration>108000</duration><media><video>'
                    f'<duration>108000</duration><stillframe>TRUE</stillframe><samplecharacteristics>{rate(F)}<width>{w}</width><height>{h}</height>'
                    '<pixelaspectratio>square</pixelaspectratio></samplecharacteristics></video></media></file>')
        w, h, r, d, has_a = probe(p)
        if kind == 'audio':
            return (f'<file id="{i}"><name>{name}</name><pathurl>{url(p)}</pathurl>{rate(F)}<duration>{fr(d)}</duration><media><audio>'
                    '<samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount>'
                    '</audio></media></file>')
        tb = round(r); ntsc = 'TRUE' if abs(r - tb) > 0.001 else 'FALSE'
        aud = ('<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount>'
               '</audio>') if has_a else ''
        return (f'<file id="{i}"><name>{name}</name><pathurl>{url(p)}</pathurl>{rate(tb, ntsc)}<duration>{round(d * r)}</duration><media><video>'
                f'<samplecharacteristics>{rate(tb, ntsc)}<width>{w}</width><height>{h}</height><pixelaspectratio>square</pixelaspectratio>'
                f'</samplecharacteristics></video>{aud}</media></file>')

    def clip(self, sf, ef, inn_f, p, kind, filt=''):
        self.n += 1; i = 0 if kind == 'img' else inn_f
        return (f'<clipitem id="c{self.n}"><name>{escape(os.path.basename(p))}</name><enabled>TRUE</enabled><duration>108000</duration>{rate(F)}'
                f'<start>{sf}</start><end>{ef}</end><in>{i}</in><out>{i + ef - sf}</out>{self.file(p, kind)}{filt}</clipitem>')


def track(b, items, kind_of, filt_of=None, min_frames=6):
    """items: [(s, e, path, inn)] -> one frame-contiguous, non-overlapping track."""
    x = ''; prev = 0
    for s, e, p, inn in sorted(items):
        sf = max(fr(s), prev); ef = fr(e)
        if ef - sf < min_frames: continue
        n = ef - sf
        x += b.clip(sf, ef, round(inn * F), p, kind_of(p), filt_of(p, n) if filt_of else motion(100.0)); prev = ef
    return x


def split_tracks(items, n):
    tracks = [[] for _ in range(n)]
    for it in sorted(items):
        tr = next((t for t in tracks if not t or fr(t[-1][1]) <= fr(it[0])), None)
        if tr is None: print('WARNING no free track', os.path.basename(it[2]), round(it[0], 2)); continue
        tr.append(it)
    return tracks


def v1(b):
    x = ''; prev = 0
    for k, (s, e, kind, src, inn) in enumerate(E.SHOTS):
        sf = max(fr(s), prev); ef = max(fr(e), sf + 1); prev = ef; n = ef - sf
        if kind == 'vid':
            p = tshots.path(src); w, h = probe(p)[:2]; i0 = round(inn * F)
            base = max(FW / w, FH / h) * 100 * BARS.get(src, 1.0)
            a, z = (1.0, 1.045) if k % 2 == 0 else (1.045, 1.0)
            lin = lambda f: base * (a + (z - a) * (f / max(1, n)))
            kf = [(i0, base * a)]
            for tp in PUNCH_T:                                   # quick zoom punch on punch words
                fp = fr(tp) - sf
                if 2 <= fp <= n - 16:
                    kf += [(i0 + fp, lin(fp)), (i0 + fp + 4, lin(fp + 4) * 1.10), (i0 + fp + 14, lin(fp + 14) * 1.02)]
            kf.append((i0 + n, base * z))
            x += b.clip(sf, ef, i0, p, 'vid', motion(base * a, kf=kf))
        else:
            p = f'{AN}/{src}.mp4'
            x += b.clip(sf, ef, 0, p, 'vid', motion(100.0))
    return x


# ---------------------------------------------------------------- sound design
SFX = []


def S(t, name, db, cat='T', align='start', dur=None): SFX.append((t, name, db, cat, align, dur))


def sound_design():
    import render as R
    spans = R.SPANS
    S(0.0, 'reveal_hit', -10, 'R'); S(0.0, 'sub_boom', -16, 'R', dur=2.2)
    for n, (a, b) in E.card_spans().items():
        S(a + 0.06, 'whoosh_card', -12, 'W', 'peak'); S(a + 0.12, 'low_hit', -15, 'R'); S(b - 0.2, 'whoosh_soft', -19, 'W', 'peak')
    for name, (a, b) in spans.items():
        if name.startswith('f_'):
            S(a, 'shutter', -13); S(a + 0.55, 'whoosh_zoom', -17, 'W', 'peak'); S(a + 0.85, 'pop', -17)
        if name.startswith('xp_'):                                  # X post: card pops, then the highlighter sweep
            S(a, 'whoosh_card', -14, 'W', 'peak'); S(a + 0.05, 'pop', -15); S(a + 0.75, 'marker', -15, dur=1.4)
        if name[0].isupper(): S(a, 'shutter', -18)                   # official stills
        if name.startswith('gr_'): S(a, 'whoosh_clean', -21, 'W', 'peak')  # frame-grab images
    # graphics (GTA 6 Map Timed)
    def c(ph, a): return cue(ph, after=a - 0.6)
    a, b = spans['g_three']
    for i in range(3): S(a + 0.1 + 0.22 * i, 'pop', -15)
    S(c('Those three numbers', a), 'whoosh_soft', -17, 'W', 'peak'); S(c("can't all be true", a), 'low_hit', -15, 'R')
    a, b = spans['g_grid']; S(a, 'riser2', -18, 'R', 'peak')
    for i in range(0, 10, 2): S(a + 0.05 + i * 0.09, 'pop', -17)
    S(c('ends on the stopwatch', a), 'clock', -18, dur=b - c('ends on the stopwatch', a))
    a, b = spans['g_twice']; S(a + 0.1, 'whoosh_soft', -16, 'W', 'peak'); S(a + 0.6, 'braam', -19, 'R')
    for ph in ('square miles', 'dimensions'): S(c(ph, a), 'pop', -15); S(c(ph, a) + 0.3, 'scratch', -20)
    S(c('a comparison', a), 'reveal_hit', -16)
    a, b = spans['g_combined']
    for ph in ('GTA 4', 'GTA Five and', 'Red Dead 2 put together'): S(c(ph, a), 'pop', -15)
    S(c('Which sounds enormous', a) - 0.2, 'whoosh_deep', -16, 'W', 'peak'); S(c('Which sounds enormous', a) + 0.5, 'bass_hit', -15, 'R')
    a, b = spans['g_baseline']; S(c('around four hours', a), 'pop', -15); t8 = c('under eight minutes', a)
    S(t8 - 1.0, 'rev', -19, dur=2.6); S(t8, 'pop', -15); S(t8 + 0.2, 'clock', -20, dur=1.6)
    a, b = spans['g_rumor']; t = c('three and a half times', a); S(t, 'riser', -19, 'R', dur=1.0); S(t + 1.0, 'hit', -15)
    t = c('about twelve times the area', a); S(t, 'pop', -14); S(t + 0.6, 'pop', -14)
    a, b = spans['g_pizza']; S(c('twice the area', a), 'whoosh_soft', -17, 'W', 'peak'); S(c('a large pizza', a), 'pop', -14)
    S(c('forty-one percent', a), 'whoosh_fast', -17, 'W', 'peak'); S(c('square root of two', a), 'ding', -15)
    a, b = spans['g_calc']
    for ph in ('Eight to ten minutes in GTA Five', 'And the walk lines up'): S(c(ph, a), 'pop', -15)
    for ph in ('gives you about eleven', 'is around sixty-eight'): S(c(ph, a), 'ding', -14)
    a, b = spans['g_shape']; S(c('A long, thin map', a), 'whoosh_soft', -17, 'W', 'peak'); S(c('Stretch a map out like Florida', a), 'whoosh_deep', -17, 'W', 'peak')
    a, b = spans['g_regions']
    for ph in ('Vice City, the', 'the Leonida Keys', 'Grassrivers, Port', 'Port Gellhorn', 'Ambrosia and Mount', 'Mount Kalaga National'): S(c(ph, a), 'pop', -15)
    S(c('Vice City is the big one', a), 'bass_hit', -16, 'R')
    a, b = spans['g_traffic']; S(c('a fifteen minute crossing', a), 'ding', -16); S(c('something like twenty', a), 'ding', -15)
    S(c('stopped at the lights', a), 'tap', -16); S(c('thirty-five minute rumor', a), 'downer', -15)
    a, b = spans['g_transit']; S(c('Trains on timetables', a), 'whoosh_jet', -19, 'W', 'peak'); S(c('buses on routes', a), 'pop', -15)
    S(c('and people to talk to', a), 'tap', -15)
    a, b = spans['g_explore']; S(a, 'clock', -20, dur=b - a)
    for ph in ('a hundred and seventy', 'gyms', 'kayaks', 'mini golf', 'races', 'a zoo', 'and a whole city'): S(c(ph, a), 'pop', -16)
    a, b = spans['g_verdict']
    for i in range(0, 10, 2): S(a + 0.05 + i * 0.08, 'tap', -22)
    S(c('Yes.', a), 'reveal_hit', -14)
    for ph in ('About twice the land', 'forty percent wider', 'somewhere between fifteen'): S(c(ph, a), 'pop', -14)
    S(c('Not thirty-five', a), 'slam', -15, 'R', 'peak')
    # stopwatch readouts, likes, pills
    for n in range(1, E.NITEMS + 1):
        a = R.build(f'm_{n}')[0]; S(a, 'whoosh_soft', -16, 'W', 'peak'); S(a + 0.1, 'clock', -20, dur=0.8); S(a + 0.9, 'ding', -14)
    for p, ph, dur in E.LIKES:
        a = cue(ph, sec=p) - 0.1; S(a + 0.9, 'pop', -14); S(a + 1.7, 'pop', -14)
    for p, ph, *_ in E.PILLS: S(cue(ph, sec=p), 'pop', -17)


def sfx_tracks(b):
    banks = {'W': 5, 'T': 6, 'R': 5}
    tracks = {c: [[] for _ in range(n)] for c, n in banks.items()}
    for t, name, db, cat, align, dur in sorted(SFX):
        info = KIT[name]; start = t - info['peak_at'] if align == 'peak' else t
        skip = max(0.0, -start); start = max(0.0, start)
        length = min(info['len'] - skip, dur or info['len']); end = min(start + length, END)
        for tr in tracks[cat]:
            if all(fr(end) <= fr(a) or fr(start) >= fr(c) for a, c, *_ in tr): tr.append((start, end, skip, name, db)); break
        else: print('WARNING: no free SFX track for', name, round(t, 2))
    xml = []
    for cat in ('W', 'T', 'R'):
        for tr in tracks[cat]:
            x = ''
            for s, e, sk, n, db in sorted(tr):
                if fr(e) - fr(s) < 2: continue
                x += b.clip(fr(s), fr(e), round(sk * F), f'{KITD}/{n}.wav', 'audio', level(10 ** ((db + SFX_GAIN + HEAVY.get(n, 0)) / 20)))
            xml.append(x)
    return xml


def main(out):
    b = B(); ov = json.load(open(f'{ROOT}/work/overlays.json'))
    import render as R
    img = lambda p: 'img'; vid = lambda p: 'vid'
    fade = lambda p, n: motion(100.0, opacity=[(0, 0), (5, 100), (max(6, n - 5), 100), (n, 0)])
    L = dict(M.layers())
    mvt = lambda items: [(s, e, p, 0) for s, e, p, *_ in items]
    t1 = v1(b)
    tracks = [t1,
              track(b, mvt(L['glitch']), vid),
              track(b, [(s, e, p, 0) for s, e, p in ov['tags']], img),
              track(b, mvt(L['hud']), img, fade)]
    tracks += [track(b, tr, vid) for tr in split_tracks(mvt(L['mg']), 2)]
    cards = [(E.card_spans()[n][0], E.card_spans()[n][1], f'{AN}/c_{n}.mov', 0) for n in range(1, E.NITEMS + 1)]
    tracks.append(track(b, cards, vid))
    meters = [(R.build(f'm_{n}')[0], R.build(f'm_{n}')[1], f'{AN}/m_{n}.mov', 0) for n in range(1, E.NITEMS + 1)]
    tracks.append(track(b, meters, vid))
    tracks.append(track(b, mvt(L['headlines']), img, fade))
    tracks += [track(b, tr, img, fade) for tr in split_tracks([(s, e, p, 0) for s, e, p in ov['quotes'] + ov['pills']], 2)]
    tracks.append(track(b, mvt(L['punch']), vid))
    st = [(R.build(f's_{i}')[0], R.build(f's_{i}')[1], f'{AN}/s_{i}.mov', 0) for i in range(len(E.STAMPS))]
    st += [(R.build(f'l_{i}')[0], R.build(f'l_{i}')[1], f'{AN}/l_{i}.mov', 0) for i in range(len(E.LIKES))]
    tracks.append(track(b, st, vid))
    tracks.append(track(b, mvt(L['captions']), img, min_frames=2))
    a1 = b.clip(0, fr(probe(VO)[3]), 0, VO, 'audio'); a2 = b.clip(0, min(fr(probe(MUSIC)[3]), fr(END)), 0, MUSIC, 'audio')
    SFX.clear(); sound_design(); M.extra_sfx(S, list(SFX)); sfx = sfx_tracks(b)
    fmt = (f'<format><samplecharacteristics>{rate(F)}<width>{FW}</width><height>{FH}</height><pixelaspectratio>square</pixelaspectratio>'
           '<fielddominance>none</fielddominance></samplecharacteristics></format>')
    name = os.path.splitext(os.path.basename(out))[0]
    vt = ''.join(f'<track>{x}</track>' for x in tracks)
    at = ''.join(f'<track>{x}</track>' for x in [a1, a2] + sfx)
    xml = (f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4"><sequence id="seq1"><name>{escape(name)}</name>'
           f'<duration>{fr(END)}</duration>{rate(F)}<media><video>{fmt}{vt}</video><audio><numOutputChannels>2</numOutputChannels>{at}</audio>'
           '</media></sequence></xmeml>')
    open(out, 'w', encoding='utf8').write(xml)
    print('video tracks', len(tracks), 'clips per track', [x.count('<clipitem') for x in tracks], 'SFX', len(SFX), '->', out)


if __name__ == '__main__':
    main(sys.argv[1])
