#!/usr/bin/env python3
"""Original local score, Foley and ambience, timed from the same cues as the picture.

If dialogue.wav exists (already placed on the film timeline by retime.py) it is
mixed in and the music ducks under every spoken line.
"""
from pathlib import Path
import json, subprocess, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'animation'))
import scene as S  # noqa: E402

SR = 48000
N = round(S.DURATION*SR)
RNG = np.random.default_rng(1312)


def fade(x, a=.005, r=.05):
    x = np.asarray(x, dtype=np.float64).copy()
    na = min(len(x), round(a*SR)); nr = min(len(x), round(r*SR))
    if na: x[:na] *= np.sin(np.linspace(0, np.pi/2, na))**2
    if nr: x[-nr:] *= np.cos(np.linspace(0, np.pi/2, nr))**2
    return x


def noise(d, lo=200, hi=4500):
    return signal.sosfilt(signal.butter(2, [lo, hi], btype='bandpass', fs=SR, output='sos'),
                          RNG.normal(0, 1, round(d*SR)))


def inst(midi, d=1., kind='key'):
    t = np.arange(round(d*SR))/SR; f = 440*2**((midi-69)/12)
    if kind == 'key':
        y = np.sin(2*np.pi*f*t+.42*np.exp(-12*t)*np.sin(2*np.pi*2*f*t))*np.exp(-3.2*t)
        y += .23*np.sin(2*np.pi*2*f*t)*np.exp(-7*t)+.1*np.sin(2*np.pi*3*f*t)*np.exp(-10*t)
        return fade(y, .003, .1)
    if kind == 'wood':
        y = np.sin(2*np.pi*f*t)*np.exp(-5.3*t)+.25*np.sin(2*np.pi*2.758*f*t)*np.exp(-17*t)
        return fade(y, .002, .08)
    if kind == 'bass':
        y = np.sin(2*np.pi*f*t)*np.exp(-3.7*t)+.3*np.sin(2*np.pi*2*f*t)*np.exp(-5*t)
        return fade(y, .012, .09)
    if kind == 'pad':
        return fade((np.sin(2*np.pi*f*t)+.2*np.sin(2*np.pi*2*f*t))*np.exp(-.75*t), .1, .55)
    if kind == 'tuba':  # comic low brass-ish "wah"
        vib = 1+.012*np.sin(2*np.pi*5.5*t)
        ph = 2*np.pi*np.cumsum(f*vib*(1-.06*t/d))/SR
        y = (np.sin(ph)+.5*np.sin(2*ph)+.25*np.sin(3*ph))*np.minimum(1, t/.04)*np.exp(-1.2*t)
        return fade(y, .01, .12)
    raise ValueError(kind)


def add(bus, x, at, gain=1, pan=0):
    start = round(at*SR)
    if start < 0: x = x[-start:]; start = 0
    x = x[:max(0, min(len(x), N-start))]*gain
    a = (np.clip(pan, -.65, .65)+1)*np.pi/4
    bus[start:start+len(x), 0] += x*np.cos(a)
    bus[start:start+len(x), 1] += x*np.sin(a)


def tick(d=.035, f=1800):
    t = np.arange(round(d*SR))/SR
    return fade((noise(d, 1200, 4400)*.5+np.sin(2*np.pi*f*t)*.25)*np.exp(-120*t), .001, .012)


def sfx_time(e):
    line = S.L[e['line']] if 'line' in e else None
    if line is None:
        at = S.PLAN['ending']['at'] if e.get('ending') else 0.
    elif 'card' in e:
        at = S.card_time(line, e['card'])
    elif e.get('at') == 'end':
        at = line['end']
    else:
        at = line['start']
    return at+e.get('offset', 0.)


def play_sfx(fx, kind, at, pan=0.):
    if kind == 'pluck':
        add(fx, inst(79, .25, 'wood'), at, .05, pan)
    elif kind == 'sting':      # quick descending blip (freeze / realisation)
        add(fx, inst(79, .18, 'wood'), at, .05, pan); add(fx, inst(72, .3, 'wood'), at+.09, .05, pan)
    elif kind == 'rise':       # rising plucks (panic, excitement)
        for i in range(3): add(fx, inst(72+4*i, .2, 'wood'), at+i*.07, .04, pan)
    elif kind == 'plink':      # sweat drop
        add(fx, inst(96, .15, 'wood'), at, .03, pan)
    elif kind == 'thud':
        d = .14; tt = np.arange(round(d*SR))/SR
        add(fx, fade((.4*noise(d, 120, 900)+.6*np.sin(2*np.pi*95*tt))*np.exp(-40*tt), .001, .05), at, .22, pan)
    elif kind == 'clink':
        d = .3; tt = np.arange(round(d*SR))/SR
        add(fx, fade((np.sin(2*np.pi*2400*tt)+.6*np.sin(2*np.pi*3700*tt))*np.exp(-14*tt), .001, .05), at, .05, pan)
    elif kind == 'whoosh':
        d = .35; tt = np.arange(round(d*SR))/SR
        add(fx, fade(noise(d, 600, 5000)*np.sin(np.pi*tt/d)**2, .02, .05), at, .05, pan)
    elif kind == 'pop':
        add(fx, inst(88, .1, 'wood'), at, .05, pan)
    elif kind == 'cloth':
        d = .45; tt = np.arange(round(d*SR))/SR
        add(fx, fade(noise(d, 250, 2600)*np.sin(np.pi*tt/d)**1.6, .03, .09), at, .03, pan)
    elif kind == 'ring':        # phone ringing, two short trills
        d = .32; tt = np.arange(round(d*SR))/SR
        y = (np.sin(2*np.pi*880*tt)+np.sin(2*np.pi*1108*tt))*(.55+.45*np.sign(np.sin(2*np.pi*22*tt)))
        for i in range(2): add(fx, fade(y, .01, .05), at+i*.42, .028, pan)
    elif kind == 'whistle':     # pressure-cooker whistle
        d = 1.1; tt = np.arange(round(d*SR))/SR
        f = 1900+120*np.sin(2*np.pi*6*tt)
        y = (np.sin(2*np.pi*np.cumsum(f)/SR)*.5+noise(d, 1500, 3500)*.6)*np.minimum(1, tt/.15)*np.minimum(1, (d-tt)/.2)
        add(fx, fade(y, .05, .2), at, .05, pan)
    else:
        print('unknown sfx', kind)


def compose():
    music, fx, amb = [np.zeros((N, 2)) for _ in range(3)]
    times = np.arange(N)/SR
    bpm = 96; beat = 60/bpm; bar = 4*beat
    chords = [[53, 57, 60, 64], [50, 57, 60, 65], [55, 59, 62, 65], [48, 55, 60, 64]]
    lines = S.LINES
    # music stops after the second-to-last line: the punchline comes out of silence
    music_stop = (lines[-2]['end'] if len(lines) > 1 else lines[-1]['start'])+.05
    t0 = .0; b = 0
    while t0 < music_stop:
        ch = chords[b % 4]
        for off, vel in [(0, .085), (1.5, .05), (3, .06)]:
            for j, n in enumerate(ch[1:]):
                add(music, inst(n+12, .9), t0+off*beat+j*.008, vel*(1-.12*j), (j-1)*.22)
        add(music, inst(ch[0]-12, .7, 'bass'), t0, .16)
        add(music, inst(ch[0]-5, .6, 'bass'), t0+2*beat, .09)
        for e in range(8):
            tt = np.arange(round(.06*SR))/SR
            add(music, fade(noise(.06, 4000, 8500)*np.exp(-52*tt), .003, .02), t0+e*beat/2,
                .010 if e % 2 else .017, .25)
        mel = [72, 74, 76, 72][b % 4]
        for off, m, g in [(.5, mel, .05), (1.5, mel+3, .035), (2.75, mel+5, .045)]:
            add(music, inst(m, .7, 'wood'), t0+off*beat, g, .12)
        t0 += bar; b += 1
    stop = np.interp(times, [0, music_stop-.25, music_stop+.15, S.DURATION], [1, 1, 0, 0])
    music *= stop[:, None]
    T_END = S.PLAN['ending']['at']
    for at, m in [(T_END-.05, 46), (T_END+.42, 45), (T_END+.84, 44)]:
        add(music, inst(m, .5 if m != 44 else 1.4, 'tuba'), at, .11)
    for j, m in enumerate([53, 60, 65, 69]):
        add(music, inst(m, 2.4, 'pad'), T_END+.9+j*.02, .03, (j-1.5)*.2)
    # the silent beat before the punchline: wall clock ticks
    if len(lines) > 1:
        at = lines[-2]['end']+.2
        while at < lines[-1]['start']-.05:
            add(fx, tick(), at, .05, -.35); at += .5
    for e in S.PLAN.get('sfx', []):
        play_sfx(fx, e['kind'], sfx_time(e), e.get('pan', 0.))
    for ch in range(2):
        amb[:, ch] = noise(S.DURATION, 100, 700)*.0022
    end = np.interp(times, [0, .02, S.DURATION-.5, S.DURATION], [0, 1, 1, 0])
    for bus in (music, fx, amb):
        bus *= end[:, None]
    return music, fx, amb


def load_dialogue():
    path = ROOT/'audio'/'dialogue_timeline.wav'
    if not path.exists():
        return None
    sr, d = wavfile.read(path)
    assert sr == SR, sr
    d = d.astype(np.float64)/(32768 if d.dtype == np.int16 else 1)
    if d.ndim == 1: d = np.stack([d, d], 1)
    out = np.zeros((N, 2)); out[:min(N, len(d))] = d[:N]
    return out


def pcm(path, data):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(SR),
                    '-ac', '2', '-i', 'pipe:0', '-c:a', 'pcm_s24le', str(path)],
                   input=data.astype('<f4').tobytes(), check=True)


def main():
    (ROOT/'audio').mkdir(exist_ok=True)
    music, fx, amb = compose()
    dlg = load_dialogue()
    if dlg is not None:
        env = np.abs(dlg).max(1)
        b, a = signal.butter(1, 4, fs=SR)
        env = signal.filtfilt(b, a, (env > .01).astype(float))
        music *= (1-.55*np.clip(env, 0, 1))[:, None]
        dlg = dlg*.9
    else:
        dlg = np.zeros_like(music)
    for name, data in dict(music=music, effects=fx, ambience=amb, dialogue=dlg).items():
        pcm(ROOT/'audio'/f'{name}.wav', data)
    pcm(ROOT/'audio'/'mix-unmastered.wav', music+fx+amb+dlg)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(ROOT/'audio'/'mix-unmastered.wav'),
                    '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', str(SR), '-c:a', 'pcm_s24le',
                    str(ROOT/'audio.wav')], check=True)
    print('audio.wav written; dialogue:', 'yes' if dlg.any() else 'no')


if __name__ == '__main__':
    main()
