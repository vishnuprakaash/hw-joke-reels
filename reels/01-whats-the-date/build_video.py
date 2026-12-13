#!/usr/bin/env python3
"""picture.mp4 + audio.wav -> final mp4 (optionally a time range)."""
import argparse, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--picture', default=str(ROOT/'picture.mp4'))
ap.add_argument('--start', type=float, default=0)
ap.add_argument('--output', default=str(ROOT/'output.mp4'))
a = ap.parse_args()
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', a.picture,
                '-ss', str(a.start), '-i', str(ROOT/'audio.wav'), '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', a.output], check=True)
print(a.output)
