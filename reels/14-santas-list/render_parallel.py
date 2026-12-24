#!/usr/bin/env python3
"""Render [start,end) in 4 parallel chunks and join them."""
import subprocess, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
plan = json.loads((ROOT/'timeline.json').read_text())
fps = plan['fps']
start = float(sys.argv[1]) if len(sys.argv) > 1 else 0
end = float(sys.argv[2]) if len(sys.argv) > 2 else plan['duration_seconds']
out = sys.argv[3] if len(sys.argv) > 3 else str(ROOT/'picture.mp4')
n0, n1 = round(start*fps), round(end*fps); k = 4
cuts = [n0+(n1-n0)*i//k for i in range(k+1)]
procs, parts = [], []
for i in range(k):
    part = ROOT/f'.chunk{i}.mp4'; parts.append(part)
    procs.append(subprocess.Popen([sys.executable, str(ROOT/'animation'/'render.py'), '--start', str(cuts[i]/fps),
                                   '--end', str(cuts[i+1]/fps), '--output', str(part)], stdout=subprocess.DEVNULL))
for p in procs:
    assert p.wait() == 0
lst = ROOT/'.chunks.txt'; lst.write_text(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
                '-c', 'copy', out], check=True)
print(out)
