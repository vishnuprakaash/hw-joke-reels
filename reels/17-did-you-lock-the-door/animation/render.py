#!/usr/bin/env python3
"""Render the picture track (no audio) or a contact sheet."""
import argparse, shutil, subprocess, time
from pathlib import Path
from PIL import Image, ImageDraw
from scene import frame, FPS, DURATION

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, default=ROOT.parent/'picture.mp4')
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--antialias', type=int, default=2)
    ap.add_argument('--start', type=float, default=0)
    ap.add_argument('--end', type=float, default=None)
    ap.add_argument('--contact', type=str)
    a = ap.parse_args()
    if a.contact:
        ts = [float(x) for x in a.contact.split(',')]
        cols = 4; rows = (len(ts)+cols-1)//cols
        sheet = Image.new('RGB', (cols*270, rows*502), '#3d342a'); d = ImageDraw.Draw(sheet)
        for i, t in enumerate(ts):
            x = i % cols*270; y = i//cols*502
            sheet.paste(frame(t, 540, 1).resize((270, 480), Image.Resampling.LANCZOS), (x, y+22))
            d.text((x+8, y+5), f'{t:.2f}s', fill='white')
        sheet.save(a.output, quality=92); print(a.output); return
    end = a.end if a.end is not None else DURATION
    cmd = [shutil.which('ffmpeg'), '-hide_banner', '-loglevel', 'warning', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{a.width}x{round(a.width*16/9)}',
           '-r', str(FPS), '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-preset', 'medium',
           '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(a.output)]
    t0 = time.time(); n0 = round(a.start*FPS); n1 = round(end*FPS)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(n0, n1):
            proc.stdin.write(frame(i/FPS, a.width, a.antialias).convert('RGB').tobytes())
            if i % 60 == 0:
                print(f'frame {i}/{n1} {time.time()-t0:.0f}s', flush=True)
        proc.stdin.close(); proc.wait()
    print('done', a.output, f'{time.time()-t0:.0f}s')


if __name__ == '__main__':
    main()
