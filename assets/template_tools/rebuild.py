"""One command once ElevenLabs credits are back: re-record every scratch paragraph with Dan, then rebuild everything
that depends on word timings and write edit vN + a fresh preview + chapter times in upload.txt.
Usage (key already in ELEVENLABS_API_KEY):  python -I tools/rebuild.py v2"""
import os, re, subprocess, sys

ROOT = 'D:/GTA6/GTA6 Map Timed'; T = f'{ROOT}/tools'; PY = sys.executable
ver = sys.argv[1] if len(sys.argv) > 1 else 'v2'


def run(*cmd):
    print('>>', ' '.join(os.path.basename(c) if c.endswith('.py') else c for c in cmd), flush=True)
    subprocess.run(list(cmd), check=True, cwd=ROOT)


scratch = open(f'{ROOT}/vo/SCRATCH.txt').read().split() if os.path.exists(f'{ROOT}/vo/SCRATCH.txt') else []
if scratch:
    run(PY, '-I', f'{T}/gen_vo.py', *scratch)
    os.remove(f'{ROOT}/vo/SCRATCH.txt')
run(PY, '-I', f'{T}/build_vo.py')
run(PY, '-I', f'{T}/music_bed.py')
run(PY, '-I', f'{T}/edit.py')
for f in os.listdir(f'{ROOT}/anim'):
    if f.startswith(('cap_', 'tag_', 'quote_', 'pill_')): os.remove(f'{ROOT}/anim/{f}')
run(PY, '-I', f'{T}/render.py', 'pngs')
run(PY, '-I', f'{T}/render.py')
run(PY, '-I', f'{T}/more.py', 'pngs')
run(PY, '-I', f'{T}/more.py', 'render')
run(PY, '-I', f'{T}/flashcheck.py')
xml = f'{ROOT}/GTA6 Map Timed - edit {ver}.xml'
run(PY, '-I', f'{T}/build.py', xml)
run(PY, '-I', 'D:/GTA6/Day One/tools/xmlcheck.py', xml)
# chapter times
sys.path.insert(0, T)
import json
S = {s['name']: s for s in json.load(open(f'{ROOT}/vo/sections.json'))}
names = {10: 'What Rockstar Said', 9: "Rockstar's Favorite Word", 8: 'The GTA 5 Baseline', 7: 'The 35-Minute Rumor', 6: 'The Math',
         5: 'The Shape', 4: 'The Regions', 3: 'The Traffic', 2: 'The Shortcuts', 1: 'The Clock That Matters'}
f = lambda t: f'{int(t // 60)}:{int(t % 60):02d}'
ch = ["0:00 Three numbers that can't all be true"] + [f"{f(S[p]['card'])} Test {S[p]['num']}: {names[S[p]['num']]}" for p in [f'p{i:02d}' for i in range(2, 12)]]
ch.append(f"{f(S['p12']['start'])} The verdict")
up = open(f'{ROOT}/upload.txt', encoding='utf8').read()
up = re.sub(r"0:00 Three numbers[\s\S]*?\d+:\d\d The verdict", lambda m: '\n'.join(ch), up)
open(f'{ROOT}/upload.txt', 'w', encoding='utf8').write(up)
print('\n'.join(ch))
run(PY, '-I', f'{T}/preview.py', f'{ROOT}/GTA6 Map Timed - PREVIEW {ver}.mp4')
print('done ->', xml)
