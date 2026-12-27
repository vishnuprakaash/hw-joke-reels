#!/usr/bin/env python3
"""Fit the picture to real dialogue.

usage: retime.py RAW_DIALOGUE_AUDIO
Finds the six spoken lines by their pauses, lays them on the film timeline with
comedy-timed gaps (and a held silent beat before the last line; a line's own "gap_before" in
timeline.json wins, e.g. room for a "3 nights later" card), writes
audio/dialogue_timeline.wav and updates timeline.json line/card times.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
SR = 48000
LEAD = .35
BEAT_BEFORE_LAST = 2.3
TAIL = 3.0
TARGET, HARD_CAP = 40, 60   # seconds (Vishnu, 2026-12-27)


def load(path):
    raw = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', str(path), '-ac', '1',
                          '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype='<f4').astype(np.float64)


def phrases(x, hop=.01, min_gap=.22):
    h = round(hop*SR)
    frames = len(x)//h
    rms = np.sqrt((x[:frames*h].reshape(frames, h)**2).mean(1)+1e-12)
    db = 20*np.log10(rms/rms.max())
    on = db > -38
    segs = []; i = 0
    while i < frames:
        if on[i]:
            j = i
            while j < frames and on[j]: j += 1
            segs.append([i*hop, j*hop]); i = j
        else:
            i += 1
    merged = []
    for s in segs:
        if merged and s[0]-merged[-1][1] < min_gap: merged[-1][1] = s[1]
        else: merged.append(s)
    return [s for s in merged if s[1]-s[0] > .08]


def group(segs, k):
    """Split a list of phrases into k groups at the k-1 largest gaps."""
    if len(segs) < k:
        raise SystemExit(f'found only {len(segs)} phrases, expected at least {k}')
    gaps = sorted(range(len(segs)-1), key=lambda i: segs[i+1][0]-segs[i][1], reverse=True)[:k-1]
    cuts = sorted(gaps); out = []; a = 0
    for c in cuts:
        out.append(segs[a:c+1]); a = c+1
    out.append(segs[a:])
    return out


def main():
    plan = json.loads((ROOT/'timeline.json').read_text())
    x = load(sys.argv[1])
    lines = plan['lines']
    spans_file = Path(sys.argv[1]).with_suffix('.lines.json')
    if spans_file.exists():  # exact line positions written by make_voices.py
        spans = json.loads(spans_file.read_text())
        ending_span = spans.pop() if len(spans) == len(lines)+1 else None  # voiced end card
        if len(spans) != len(lines):
            raise SystemExit(f'{spans_file.name} has {len(spans)} lines, timeline.json has {len(lines)}')
        segs = phrases(x)
        # each span is already trimmed to the speech, so it is the whole line; inner phrases only time the caption cards
        groups = []
        for a, b in spans:
            g = [[max(p[0], a), min(p[1], b)] for p in segs if p[1] > a and p[0] < b] or [[a, b]]
            g[0][0], g[-1][1] = a, b
            groups.append(g)
    else:  # an uploaded WAV: find the lines by their pauses (end card stays silent)
        ending_span = None
        groups = group(phrases(x), len(lines))
    film = np.zeros(round(90*SR)); t = LEAD
    for i, (line, g) in enumerate(zip(lines, groups)):
        a, b = max(0., g[0][0]-.04), g[-1][1]+.06  # clamp: a negative start made an empty first clip
        clip = x[round(a*SR):round(b*SR)]
        if len(clip) < SR*.2:
            raise SystemExit(f"line {line['id']} came out empty or too short; check dialogue_raw.wav")
        start = t; s0 = round(start*SR)
        film[s0:s0+len(clip)] += clip
        cards = line['cards']
        if len(cards) > 1:
            if len(g) >= len(cards):
                sub = group(g, len(cards))
                ats = [start+(s[0][0]-a) for s in sub]
            else:  # proportional to text length
                w = [sum(len(''.join(l)) for l in c['lines']) for c in cards]
                ats = [start+(b-a)*sum(w[:j])/sum(w) for j in range(len(cards))]
        else:
            ats = [start]
        for c, at in zip(cards, ats):
            c['at'] = round(at, 3)
        line['start'] = round(start, 3); line['end'] = round(start+(b-a), 3)
        if i+1 < len(lines):
            natural = groups[i+1][0][0]-g[-1][1]
            gap = BEAT_BEFORE_LAST if i+1 == len(lines)-1 else min(.85, max(.45, natural))
            gap = lines[i+1].get('gap_before', gap)
            t = start+(b-a)+gap
    plan['ending']['at'] = round(lines[-1]['end']+.45, 3)
    plan['duration_seconds'] = round(plan['ending']['at']+TAIL, 2)
    if ending_span:  # voice the end card just after it appears
        a, b = max(0., ending_span[0]-.04), ending_span[1]+.06
        clip = x[round(a*SR):round(b*SR)]
        s0 = round((plan['ending']['at']+.1)*SR); film[s0:s0+len(clip)] += clip
        plan['ending']['voiced'] = True
        plan['duration_seconds'] = round(max(plan['duration_seconds'], plan['ending']['at']+.1+(b-a)+1.5), 2)
    plan['timing_source'] = f'retimed from {Path(sys.argv[1]).name}'
    (ROOT/'timeline.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False)+'\n')
    n = round(plan['duration_seconds']*SR)
    out = np.stack([film[:n], film[:n]], 1)
    (ROOT/'audio').mkdir(exist_ok=True)
    wavfile.write(ROOT/'audio'/'dialogue_timeline.wav', SR, out.astype(np.float32))
    for l in lines:
        print(l['id'], l['start'], l['end'], [c['at'] for c in l['cards']])
    print('ending', plan['ending']['at'], 'duration', plan['duration_seconds'])
    if plan['duration_seconds'] > HARD_CAP:
        raise SystemExit(f"FAIL: {plan['duration_seconds']} s is over the {HARD_CAP} s cap; cut the script")
    if plan['duration_seconds'] > TARGET:
        print(f'note: over the {TARGET} s target (the cap is {HARD_CAP} s)')


if __name__ == '__main__':
    main()
