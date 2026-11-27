"""Transcribe the trailers' dialogue (faster-whisper) to check lines quoted in the script. Writes work/lines_<KEY>.txt"""
import subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

BROLL = 'D:/GTA6/Day One/broll'
TFILE = {'T1': 'rs_QdBZY2fkU-0', 'T2': 'rs_VQRLujxTm3c', 'LT': 'rs_rz1B4B2yBZY', 'PL': 'rs__yl5ELcmugI'}
m = WhisperModel('small.en', device='cpu', compute_type='int8')
for k in sys.argv[1:] or list(TFILE):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{BROLL}/{TFILE[k]}.mp4', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language='en', vad_filter=True)
    with open(f'D:/GTA6/GTA6 Map Timed/work/lines_{k}.txt', 'w', encoding='utf8') as f:
        for s in segs:
            line = f'[{int(s.start // 60)}:{s.start % 60:05.2f}] {s.text.strip()}'
            f.write(line + '\n'); print(k, line)
