"""Split script.md into vo/pNN.txt (with pronunciation fixes) and generate each paragraph with ElevenLabs Isaac
via creed-short's make_hook.py. Renames output to vo/pNN.mp3 + vo/pNN.words.json. Usage: gen_vo.py [pNN ...]
The API key must already be in ELEVENLABS_API_KEY; it is never written anywhere."""
import glob, os, re, shutil, subprocess, sys

ROOT = 'D:/GTA6/GTA6 Map Timed'; VO = f'{ROOT}/vo'
VOICE, NAME = 'XA3P1cj7XJexe6Zq0ATX', 'Dan'      # Dan for this channel; Isaac is the Titus voice
HOOK = os.path.expanduser('~/.claude/skills/creed-short/scripts/make_hook.py')
SAY = {'GTA 6': 'GTA Six', 'GTA 5': 'GTA Five', 'Xbox 360': 'Xbox three sixty', 'the 360': 'the three sixty',
       'HowLongToBeat': 'How Long To Beat', 'Lifeinvader': 'Life Invader', 'GamesBeat': 'Games Beat'}

text = open(f'{ROOT}/script.md', encoding='utf8').read().split('## Stopwatch readouts')[0]
paras = dict(re.findall(r'### (p\w+)[^\n]*\n(.+?)(?=\n### |\Z)', text, re.S))
want = sys.argv[1:] or list(paras)
os.makedirs(VO, exist_ok=True)
for name in want:
    t = ' '.join(paras[name].split())
    open(f'{VO}/{name}.txt', 'w', encoding='utf8').write(t)           # script words
    say = t
    for a, b in SAY.items(): say = say.replace(a, b)
    tmp = f'{VO}/_tmp_{name}'; os.makedirs(tmp, exist_ok=True)
    r = subprocess.run([sys.executable, HOOK, say, '--out', tmp, '--voice', VOICE, '--voice-name', NAME], capture_output=True, text=True)
    if r.returncode:
        print(name, 'FAILED', r.stderr[-400:] or r.stdout[-400:]); sys.exit(1)
    mp3 = glob.glob(f'{tmp}/*.mp3')[0]; wj = glob.glob(f'{tmp}/*.words.json')[0]
    shutil.move(mp3, f'{VO}/{name}.mp3'); shutil.move(wj, f'{VO}/{name}.words.json'); shutil.rmtree(tmp)
    print(name, len(t.split()), 'words ->', r.stdout.strip().splitlines()[-1])
