#!/usr/bin/env python3
"""picture.mp4 + audio.wav -> final mp4 with the page watermark (optionally a time range)."""
import argparse, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent
FONT = ROOT/'animation'/'assets'/'fonts'/'Poppins-Bold.ttf'
HANDLE = '@yes.dear.toons'
ap = argparse.ArgumentParser()
ap.add_argument('--picture', default=str(ROOT/'picture.mp4'))
ap.add_argument('--start', type=float, default=0)
ap.add_argument('--output', default=str(ROOT/'output.mp4'))
ap.add_argument('--no-watermark', action='store_true')
a = ap.parse_args()
# small, semi-transparent, top-left (clear of the Shorts/Reels buttons on the right and captions at the bottom)
mark = (f"drawtext=fontfile='{FONT}':text='{HANDLE}':fontsize=h*0.017:fontcolor=white@0.6:"
        "shadowcolor=black@0.45:shadowx=2:shadowy=2:x=w*0.05:y=h*0.045")
video = ['-c:v', 'copy'] if a.no_watermark else ['-vf', mark, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                                                 '-pix_fmt', 'yuv420p']
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', a.picture,
                '-ss', str(a.start), '-i', str(ROOT/'audio.wav'), '-map', '0:v', '-map', '1:a',
                *video, '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', a.output], check=True)
print(a.output)
