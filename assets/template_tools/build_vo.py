"""gtav2 voiceover: join paragraph mp3s with short gaps (no silent beat before numbers), loudness-match each paragraph,
speed up by TEMPO, compress hard. Writes vo/voiceover.wav, vo/words.json (global times, p = paragraph) and vo/sections.json."""
import json, subprocess

ROOT = 'D:/GTA6/GTA6 Map Timed'; VO = ROOT + '/vo'
ORDER = ['p01', 'p01b'] + [f'p{i:02d}' for i in range(2, 13)]
GAP, LEAD, TAIL, TEMPO = 0.18, 0.25, 0.10, 1.0      # Dan at his natural ~176 wpm keeps it inside 12-15 min
NUM = {f'p{i:02d}': 12 - i for i in range(2, 12)}          # p02 -> #10 ... p11 -> #1


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout)


inputs, filters, words, sections, t = [], [], [], [], 0.0
for i, name in enumerate(ORDER):
    mp3 = f'{VO}/{name}.mp3'
    w = json.load(open(f'{VO}/{name}.words.json', encoding='utf8'))
    pre = LEAD if i == 0 else GAP
    end = min(w[-1]['e'] + TAIL, dur(mp3))
    inputs += ['-i', mp3]
    filters.append(f'[{i}:a]atrim=0:{end:.3f},asetpts=PTS-STARTPTS,aresample=48000,loudnorm=I=-18:TP=-2:LRA=7,aresample=48000,'
                   f'adelay={int(pre * 1000)}|{int(pre * 1000)}[a{i}]')
    sections.append({'name': name, 'num': NUM.get(name), 'start': round((t + pre) / TEMPO, 3)})
    for x in w:
        words.append({'w': x['w'], 's': round((t + pre + x['s']) / TEMPO, 3), 'e': round((t + pre + x['e']) / TEMPO, 3), 'p': name})
    t += pre + end
    sections[-1]['end'] = round(t / TEMPO, 3)
    sections[-1]['card'] = sections[-1]['start'] if name in NUM else None
fc = (';'.join(filters) + ';' + ''.join(f'[a{i}]' for i in range(len(ORDER))) + f'concat=n={len(ORDER)}:v=0:a=1,'
      f'atempo={TEMPO},acompressor=threshold=-24dB:ratio=4:attack=5:release=120:makeup=6,alimiter=limit=0.89,'
      'loudnorm=I=-16:TP=-1.5:LRA=5[out]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fc, '-map', '[out]', '-ar', '48000', '-ac', '2',
                VO + '/voiceover.wav'], check=True)
json.dump(words, open(VO + '/words.json', 'w', encoding='utf8'), ensure_ascii=False)
json.dump(sections, open(VO + '/sections.json', 'w'), indent=1)
T = t / TEMPO
print(f'{T:.2f}s = {int(T // 60)}:{T % 60:05.2f}', len(words), 'words', f'{len(words) / (T / 60):.0f} wpm')
for s in sections: print(s)
