"""Toon reel scene (@yes.dear.toons look, approved 2026-12-16).

Everything is driven by ../timeline.json, so a new joke needs NO code changes:
  room      one of the pre-rendered rooms in <repo>/rooms (kitchen, living, bedroom, ...)
  cast      where each person is: spot "left" / "right" (standing) or "seat_left" / "seat_right" (sitting,
            only in rooms whose json has seats). Husband faces right when on the left, and so on.
  opening   acting before the first line: {"husband": {...}, "wife": {...}}
  lines[i].acting   acting from (just before) that line starts, for either or both people
  lines[i].beats    extra changes inside a line: {"card": 1, "wife": {...}} (at that caption card) or
                    {"after": 0.6, ...} (seconds after the line starts) or {"at_end": 0.2, ...}
  ending.acting     acting when the end card appears
Acting keys: face (characters.FACES), pose (characters.POSES), prop (characters.PROPS or null),
look (down/up/away/camera), marks (list: sweat, vein, blush, tear, question, exclaim, sparkle, hearts, zzz).
Mouths move with the real voice (audio/dialogue_timeline.wav), and both people blink and breathe.
"""
from functools import lru_cache
from pathlib import Path
import json, math, random
import numpy as np
from PIL import Image
import characters as C
from drawing import ease, clamp, mix, font, text_sprite, WHITE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent.parent
PLAN = json.loads((ROOT/'timeline.json').read_text())
FPS = PLAN['fps']
DURATION = PLAN['duration_seconds']
LINES = PLAN['lines']
L = {l['id']: l for l in LINES}
ROOM = PLAN.get('room', 'living')
ROOM_DIR = REPO/'rooms'
ROOM_INFO = json.loads((ROOM_DIR/f'{ROOM}.json').read_text())
WHO = ('husband', 'wife')
COL = {'wife': '#ff9aa6', 'husband': '#f2c35e'}

# ---------------------------------------------------------------- placement
STAND = {'left': (300., 1775., 1.12), 'right': (775., 1750., 1.12)}
SEAT_K = .62


def placement(who):
    spot = PLAN.get('cast', {}).get(who, {}).get('spot', 'left' if who == 'husband' else 'right')
    if spot in STAND:
        x, foot, k = STAND[spot]; sit = False
    else:
        x, y = ROOM_INFO[spot]; k = SEAT_K; foot = y+150*k; sit = True
    return dict(x=x, foot=foot, scale=k, sit=sit, spot=spot)


PLACE = {w: placement(w) for w in WHO}
for w in WHO:
    other = PLACE['wife' if w == 'husband' else 'husband']
    PLACE[w]['f'] = 1 if PLACE[w]['x'] < other['x'] else -1


# ---------------------------------------------------------------- acting timeline
def card_time(line, i):
    cards = line['cards']
    return cards[min(i, len(cards)-1)]['at']


def build_events():
    ev = {w: [] for w in WHO}
    base = {'husband': dict(face='neutral', pose='idle'), 'wife': dict(face='neutral', pose='idle')}
    for w in WHO:
        ev[w].append((-1., {**base[w], **PLAN.get('opening', {}).get(w, {})}))
    for line in LINES:
        for w, a in line.get('acting', {}).items():
            ev[w].append((line['start']-.15, a))
        for b in line.get('beats', []):
            if 'card' in b: at = card_time(line, b['card'])
            elif 'at_end' in b: at = line['end']+b['at_end']
            else: at = line['start']+b.get('after', 0.)
            for w in WHO:
                if w in b: ev[w].append((at, b[w]))
    end = PLAN.get('ending', {})
    for w, a in end.get('acting', {}).items():
        ev[w].append((end['at']-.1, a))
    for w in WHO:
        ev[w].sort(key=lambda e: e[0])
    return ev


EVENTS = build_events()


def acting(who, t):
    """Current acting state plus the previous pose for blending."""
    state = {}; prev_pose = None; t_change = -9.
    for at, a in EVENTS[who]:
        if at > t: break
        if 'pose' in a and a['pose'] != state.get('pose'):
            prev_pose = state.get('pose'); t_change = at
        state.update(a)
    state = dict(state)
    q = ease((t-t_change)/.22)
    if prev_pose and q < 1:
        state['pose_prev'] = prev_pose; state['pose_q'] = q
    return state


# ---------------------------------------------------------------- mouths from the real voice
def load_envelope():
    p = ROOT/'audio'/'dialogue_timeline.wav'
    if not p.exists():
        return None
    from scipy.io import wavfile
    sr, x = wavfile.read(p)
    x = x.astype(np.float64)
    if x.dtype.kind == 'i': x /= 32768
    if x.ndim > 1: x = x.mean(1)
    hop = sr//FPS; n = len(x)//hop
    rms = np.sqrt((x[:n*hop].reshape(n, hop)**2).mean(1)+1e-12)
    return rms


ENV = load_envelope()


def talk_amount(who, t):
    for line in LINES:
        if line['speaker'] == who and line['start']-.02 <= t <= line['end']+.02:
            if ENV is None:  # no voices yet: fake syllables
                return max(0., math.sin(t*15))*.8*(.6+.4*math.sin(t*3.1)**2)
            i0, i1 = int(line['start']*FPS), int(line['end']*FPS)+1
            ref = np.percentile(ENV[i0:i1], 90)+1e-9
            i = int(t*FPS)
            if i >= len(ENV): return 0.
            v = ENV[i]/ref
            return float(clamp((v-.18)/.82, 0, 1.15))
    if PLAN.get('ending', {}).get('voiced') and PLAN['ending'].get('speaker', 'wife') == who and ENV is not None:
        e = PLAN['ending']['at']+.1; i = int(t*FPS)
        if t >= e and i < len(ENV):
            ref = np.percentile(ENV[int(e*FPS):], 90)+1e-9
            return float(clamp((ENV[i]/ref-.18)/.82, 0, 1.15))
    return 0.


def blinking(who, t):
    rnd = random.Random(7 if who == 'husband' else 11)
    at = rnd.uniform(.5, 2.)
    while at < t+1:
        if at <= t < at+.11: return True
        at += rnd.uniform(2.2, 4.4)
    return False


def person_state(who, t):
    s = dict(PLACE[who]); s.update(acting(who, t)); s['t'] = t
    talk = talk_amount(who, t)
    s['talk'] = talk; s['bob'] = 6*talk*s['scale']; s['blink'] = blinking(who, t)
    return s


# ---------------------------------------------------------------- camera
def speaker_at(t):
    for line in LINES:
        if line['start']-.2 <= t <= line['end']+.3: return line['speaker']
    return None


def camera_params(t):
    xs = [PLACE[w]['x'] for w in WHO]
    mid = sum(xs)/2
    seated = all(PLACE[w]['sit'] for w in WHO)
    base_z = 1.35 if seated else 1.0
    fy = (PLACE['husband']['foot']-330*PLACE['husband']['scale']) if seated else 1000.
    z, fx = base_z, mid
    last = LINES[-1]
    if len(LINES) > 1:   # silent beat before the punchline: slow push in
        prev_end = LINES[-2]['end']
        q = ease((t-prev_end)/max(.3, last['start']-prev_end))
        z = mix(z, base_z*1.08, q)
        who = last['speaker']
        fx = mix(fx, mix(mid, PLACE[who]['x'], .5), q)
    end_at = PLAN.get('ending', {}).get('at', DURATION)
    q = ease((t-end_at+.3)/.5)
    z = mix(z, base_z, q); fx = mix(fx, mid, q)
    z *= 1+.006*math.sin(t*.7)   # breathing camera
    return z, fx, fy


def camera(im, t):
    z, fx, fy = camera_params(t)
    W, H = im.size; s = W/1080
    w, h = W/z, H/z
    x0 = clamp(fx*s-w/2, 0, W-w); y0 = clamp(fy*s-h*.55, 0, H-h)
    if abs(z-1) < 1e-4 and x0 == 0 and y0 == 0:
        return im
    return im.transform(im.size, Image.Transform.AFFINE, (1/z, 0, x0, 0, 1/z, y0), Image.Resampling.BICUBIC)


# ---------------------------------------------------------------- captions (same style as reels 01-04)
def all_cards():
    out = []
    for l in LINES:
        for i, c in enumerate(l['cards']):
            end = l['cards'][i+1]['at'] if i+1 < len(l['cards']) else l['end']+.35
            out.append(dict(c, speaker=l['speaker'], start=c['at'], end=end))
    for i in range(len(out)-1):
        out[i]['end'] = min(out[i]['end'], out[i+1]['start'])
    if 'ending' in PLAN:
        out.append(dict(PLAN['ending'], speaker='end', start=PLAN['ending']['at'], end=DURATION+1))
    return out


CARDS = all_cards()


@lru_cache(maxsize=64)
def card_sprites(index, width):
    c = CARDS[index]; scale = width/540
    accent = COL.get(c['speaker'], '#ff9aa6')
    base = 30 if c.get('small') else 42
    if c['speaker'] == 'end': base = 54
    sprites = []
    for lead, emph, tail in c['lines']:
        spans = tuple((s, col) for s, col in [(lead, WHITE), (emph, accent), (tail, WHITE)] if s)
        size = round(base*scale)
        while sum(font(size).getlength(s) for s, _ in spans) > 470*scale:
            size -= 1
        sprites.append(text_sprite(spans, size, True))
    return sprites


@lru_cache(maxsize=4)
def speaker_tag(name, width):
    return text_sprite(((name, COL[name.lower()]),), round(18*width/540), False)


def captions(im, t):
    W = im.width; u = W/540
    for i, c in enumerate(CARDS):
        if not c['start'] <= t < c['end']:
            continue
        age = t-c['start']
        entrance = ease(age/.07)
        alpha = entrance*(1-ease((t-(c['end']-.08))/.08))
        z = mix(.94, 1.04, ease(age/.08)) if age < .08 else mix(1.04, 1, ease((age-.08)/.12))
        sprites = card_sprites(i, W)
        y0 = 150 if c['speaker'] != 'end' else 230
        gap = 50 if c['speaker'] != 'end' else 62
        for j, spr in enumerate(sprites):
            src = spr
            if abs(z-1) > .001:
                src = src.resize((round(src.width*z), round(src.height*z)), Image.Resampling.LANCZOS)
            src = src.copy(); src.putalpha(src.getchannel('A').point(lambda a: round(a*alpha)))
            yy = (y0+(j-(len(sprites)-1)/2)*gap+mix(4, 0, entrance))*u
            im.paste(src, (round(270*u-src.width/2), round(yy-src.height/2)), src)
        if c['speaker'] in COL:
            tag = speaker_tag(c['speaker'].upper(), W).copy()
            tag.putalpha(tag.getchannel('A').point(lambda a: round(a*alpha*.9)))
            y = (y0-(len(sprites)-1)/2*gap-40)*u
            im.paste(tag, (round(270*u-tag.width/2), round(y-tag.height/2)), tag)


@lru_cache(maxsize=2)
def top_shade(width):
    height = round(300*width/540)
    a = np.empty((height, width, 4), dtype=np.uint8); a[:, :, :3] = (20, 18, 26)
    a[:, :, 3] = (120*(1-np.linspace(0, 1, height, dtype=np.float32))**1.2)[:, None]
    return Image.fromarray(a)


@lru_cache(maxsize=2)
def background(width):
    im = Image.open(ROOM_DIR/f'{ROOM}.png').convert('RGBA')
    return im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS) if im.width != width else im


# ---------------------------------------------------------------- frame
def frame(t, width=1080, antialias=1):
    im = background(1080).copy()
    people = sorted(WHO, key=lambda w: PLACE[w]['foot'])  # further back first
    for w in people:
        spr, pos = C.draw(w, person_state(w, t))
        im.alpha_composite(spr, (max(pos[0], 0), max(pos[1], 0)), (max(-pos[0], 0), max(-pos[1], 0)))
    im = camera(im, t)
    sh = top_shade(1080); im.alpha_composite(sh, (0, 0))
    captions(im, t)
    if width != 1080:
        im = im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS)
    return im
