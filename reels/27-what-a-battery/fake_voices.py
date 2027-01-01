#!/usr/bin/env python3
"""Local check without spending the Gemini quota: write dialogue_raw.wav as hummed sine bursts,
one per line in voices.json (length from the word count), plus dialogue_raw.lines.json.
Then: python3 retime.py dialogue_raw.wav && python3 animation/render.py --contact ... --output /tmp/contact.jpg
Delete dialogue_raw.wav, dialogue_raw.lines.json and audio/ before committing."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
ROOT = Path(__file__).resolve().parent
SR = 48000
v = json.loads((ROOT/'voices.json').read_text())
spans = []; t = .3; x = np.zeros(SR*90)
for l in v['lines']:
    d = .26*len(l['text'].split())+.4
    n = int(d*SR); tt = np.arange(n)/SR
    s = int(t*SR); x[s:s+n] += .3*np.sin(2*np.pi*220*tt)*(.5+.5*np.abs(np.sin(2*np.pi*3.5*tt)))
    spans.append([round(t, 3), round(t+d, 3)]); t += d+1.
wavfile.write(ROOT/'dialogue_raw.wav', SR, x[:int((t+.5)*SR)].astype(np.float32))
(ROOT/'dialogue_raw.lines.json').write_text(json.dumps(spans))
print('fake voices written')
