"""Audit the voices before rendering: print each voiced line's length and a loudness
envelope (dB every 0.1 s), and flag a quiet word. With --mix, also compare dialogue vs
music+effects inside each line's window in the final mix (audio/*.wav stems).

usage: python3 check_audio.py [--mix]
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent


def load(p):
    sr, x = wavfile.read(p)
    if x.dtype.kind == 'i':
        x = x.astype(np.float64)/float(np.iinfo(x.dtype).max)
    x = x.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return sr, x


def db(x):
    return 20*np.log10(np.sqrt(np.mean(x**2))+1e-9)


def env(sr, x, hop=.1):
    h = round(hop*sr)
    return [db(x[i:i+h]) for i in range(0, len(x)-h+1, h)]


cfg = json.loads((ROOT/'voices.json').read_text())
lines = cfg['lines']+([cfg['ending']] if cfg.get('ending') else [])
warn = 0
for i, line in enumerate(lines):
    f = ROOT/'audio'/'voice_lines'/f"{i+1}_{line['speaker']}.wav"
    if not f.exists():
        continue
    sr, x = load(f)
    e = env(sr, x)
    peak = max(e)
    # first word = first 0.5 s of the line (where a lone "Hmm."/"Ugh." sits)
    head = max(e[:5]) if e else -99
    # first sound burst: how long the opening word lasts before the first dip
    above = [v > peak-15 for v in e]
    first = next((k for k, v in enumerate(above) if not v and k > 0), len(above))*.1
    flag = '  <-- QUIET START' if head < peak-12 else ''
    if first < .3 and len(e) > 8 and line['text'].split()[0].strip('.,!?').lower() in ('hmm', 'hm', 'ugh', 'oh', 'ah', 'uh', 'mm'):
        flag += '  <-- FIRST WORD TOO SHORT (%.1fs)' % first
    warn += bool(flag)
    print(f"line {i+1} {line['speaker']:7s} {len(x)/sr:5.2f}s  peak {peak:6.1f} dB  first 0.5s {head:6.1f} dB{flag}  | {line['text']}")
    print('    env:', ' '.join(f'{v:.0f}' for v in e))

if '--mix' in sys.argv:
    plan = json.loads((ROOT/'timeline.json').read_text())
    stems = {n: load(ROOT/'audio'/f'{n}.wav') for n in ('dialogue', 'music', 'effects', 'ambience') if (ROOT/'audio'/f'{n}.wav').exists()}
    for l in plan['lines']:
        out = []
        for n, (sr, x) in stems.items():
            a, b = round(l['start']*sr), round(min(l['start']+.5, l['end'])*sr)
            out.append(f"{n} {db(x[a:b]):6.1f}")
        print(f"mix {l['id']} first 0.5s:", ' | '.join(out))
print('voice check:', 'WARN, a line starts quiet' if warn else 'ok')
