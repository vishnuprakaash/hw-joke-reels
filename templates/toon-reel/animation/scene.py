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
Acting keys: face (characters.FACES), pose (skeleton.POSES), prop (characters.PROPS or null),
look (down/up/away/camera), marks (list: sweat, vein, blush, tear, question, exclaim, sparkle, hearts, zzz),
move (one short move on top of the pose: nod, shake, jump, laugh, stomp),
walk ("home" = own spot, "in" = up to the partner, "out" = off the screen on the own side, or an x in pixels),
enter (true, in "opening" only: starts off the screen and walks in as the reel begins),
gesture (false = keep the hands still; otherwise an "idle" person talks with the hands while speaking).
  board     optional whiteboard on the wall for chart / "types of" jokes (see draw_board below):
            {"box": [x0, y0, x1, y1] in 1080x1920 pixels, "items": [...]}. Item kinds: "text" (text, x, y, size,
            color, maxw), "circle" (x, y, r, color), "line" (x0, y0, x1, y1, color), "arrow" (same). x, y, r, maxw are
            fractions of the board width (y of the board height). Each item has "show" and optional "hide":
            {"line": "w1", "card": 0} (0-based caption card), {"line": "w1", "at": "start"|"end", "offset": 0.2} or
            {"ending": true} (e.g. hide the board title so the end card can sit over it).
            Circles, lines and arrows draw on like a marker; text pops in.
  chat      optional close-up of a phone message, for WhatsApp-life jokes (see draw_chat below):
            {"box": [x0, y0, x1, y1], "name": "Husband", "picture": "sunflower", "text": "Good Morning", "time": "10:47 PM",
            "label": "Forwarded many times", "show": {...}, "label_show": {...}, "hide": {...}}. Times as for board items.
  luggage   optional bags on the floor, for travel jokes (see draw_luggage below): a list of
            {"kind": "suitcase" | "backpack", "x": centre, "y": bottom, "w": .., "h": .., "color": "#2f7f86",
            "label": "HIS", "label_show": {...}} in 1080x1920 pixels; label_show takes times as for board items.
            The label is a paper tag that pops onto the bag. Drawn in list order, in front of the people.
  split     optional phone call between two places, from one line to the end (see draw_split below):
            {"line": "w4", "lead": 2.4, "card": 1.7, "text": [[lead, highlight, tail], ...],
            "rooms": {"husband": "bedroom", "wife": "living"}, "opening": {"husband": {...}, "wife": {...}}}.
            `lead` seconds before that line a dark card shows `text` ("3 nights later") for `card` seconds, then the
            screen splits, one person and room per side. Give that line a "gap_before" of lead + about 0.7 seconds.
Extra acting key: exit (true): the person runs out of the picture, away from the partner (stays gone).
Mouths move with the real voice (audio/dialogue_timeline.wav), and both people blink and breathe.
"""
from functools import lru_cache
from pathlib import Path
import json, math, random
import numpy as np
from PIL import Image
import characters as C
import skeleton as K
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


SPLIT = PLAN.get('split')
SPLIT_T = L[SPLIT['line']]['start']-SPLIT.get('lead', 2.4) if SPLIT else None   # the dark card starts here
EVENTS = build_events()
if SPLIT:
    for w, a in SPLIT.get('opening', {}).items():
        EVENTS[w].append((SPLIT_T, a)); EVENTS[w].sort(key=lambda e: e[0])


def speaking_spans(who):
    return [(l['start'], l['end']) for l in LINES if l['speaker'] == who]


def with_talking_hands(who, keys):
    """Complete states over time; an idle pose becomes the talking-with-the-hands loop during the person's own lines."""
    full = []; state = {}
    for at, a in keys:
        state = {**state, **{k: v for k, v in a.items() if k not in ('move', 'walk', 'enter', 'exit')}}; full.append((at, dict(state)))
    out = list(full)
    for n, (start, end) in enumerate(speaking_spans(who)):
        def now(t): return [s for at, s in full if at <= t][-1]
        free = lambda s: s.get('pose', 'idle') == 'idle' and s.get('gesture', True) and not PLACE[who]['sit']
        out += [(t, {**now(t), 'pose': p}) for t, p in K.talk_steps(start, end, n) if free(now(t))]
        for i, (at, s) in enumerate(out):     # a face change mid-line must not drop the hands
            if start < at < end and s.get('pose', 'idle') == 'idle' and free(s):
                p = [p for t, p in K.talk_steps(start, end, n) if t <= at]
                if p: out[i] = (at, {**s, 'pose': p[-1]})
        if free(now(end)): out.append((end+.12, now(end+.12)))
    return sorted(out, key=lambda e: e[0])


STATES = {w: with_talking_hands(w, EVENTS[w]) for w in WHO}
TRACKS = {w: K.Track(STATES[w]) for w in WHO}
MOVES = {w: [(at, a['move']) for at, a in EVENTS[w] if a.get('move')] for w in WHO}
EDGE = 230.          # this far outside the picture nobody is visible
GAIT = {'husband': (150., 430.), 'wife': (112., 350.)}   # step length (character units), speed (px/s): a saree takes short steps

RUN = (230., 1400.)     # running off (exit); this speed is for a character at scale 1


def build_walks(who):
    p = PLACE[who]
    out_x = -EDGE if p['f'] > 0 else 1080+EDGE
    asks = [(at, 'run') if a.get('exit') else (at, a['walk']) for at, a in EVENTS[who]
            if a.get('exit') or (a.get('walk') is not None and not p['sit'])]     # a seated person can only run off
    x = p['x']
    if PLAN.get('opening', {}).get(who, {}).get('enter') and not p['sit']:
        x = out_x; asks = [(-.55, 'home')]+asks
    first = x; walks = []
    other = PLACE['wife' if who == 'husband' else 'husband']['x']
    for at, to in asks:
        goal = {'home': p['x'], 'out': out_x, 'run': out_x, 'in': other-p['f']*400}.get(to, to)
        if isinstance(goal, str): raise ValueError(f'unknown walk {to!r}; use home, in, out or an x in pixels')
        if (other-goal)*p['f'] < 330: goal = other-p['f']*330      # never through the partner
        if walks and at < walks[-1].end: at = walks[-1].end          # finish the first walk before the next
        if abs(goal-x) < 20: continue
        walks.append(K.Walk(at, x, goal, p['scale'], *((RUN[0], RUN[1]*p['scale']) if to == 'run' else GAIT[who]))); x = goal
    return walks, first


WALKS = {w: build_walks(w) for w in WHO}


def x_at(who, t):
    walks, x = WALKS[who]
    for w in walks:
        if t >= w.at: x = w.x(t)
    return x


def acting(who, t):
    """Current acting state, and how long the current pose has been held."""
    state, since = STATES[who][0][1], -9.
    for at, s in STATES[who]:
        if at > t: break
        if s.get('pose') != state.get('pose'): since = at
        state = s
    return dict(state), t-since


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


def voice_level(who, t):
    """Loudness smoothed over about a quarter of a second, for gestures (the raw level is only for the mouth)."""
    return sum(min(1., talk_amount(who, t+d*.04)) for d in range(-3, 4))/7


def blinking(who, t):
    rnd = random.Random(7 if who == 'husband' else 11)
    at = rnd.uniform(.5, 2.)
    while at < t+1:
        if at <= t < at+.11: return True
        at += rnd.uniform(2.2, 4.4)
    return False


def person_state(who, t, place=None):
    """place: draw the person there instead (the split screen, where only running off with exit counts)."""
    s = dict(place or PLACE[who]); a, held = acting(who, t); s.update(a); s['t'] = t
    s['talk'] = talk_amount(who, t); s['blink'] = blinking(who, t)
    walks = WALKS[who][0]
    if place:
        walks = [K.Walk(at, s['x'], s['x']-s['f']*900, s['scale'], RUN[0], RUN[1]*s['scale'])
                 for at, a in EVENTS[who] if a.get('exit') and at >= SPLIT_T][:1]
        if walks and t >= walks[0].at: s['x'] = walks[0].x(t)
    else: s['x'] = x_at(who, t)
    if s['sit'] and walks and t >= walks[0].at:    # up from the seat, feet to the floor, and off
        s['sit'] = False; s['foot'] += (150+40*ease((t-walks[0].at)/.25))*s['scale']
    r = TRACKS[who].rig(t)
    K.alive(r, t, .4 if who == 'husband' else 2.3)
    if s.get('gesture', True): K.beat_gesture(r, t, voice_level(who, t))
    K.pose_loop(r, s.get('pose', 'idle'), s.get('face'), held, t)
    for at, move in MOVES[who]: K.one_shot(r, move, t-at)
    for w in walks: w.apply(r, t, s['f'])
    s['rig'] = r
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
        fx = mix(fx, mix(mid, x_at(who, t), .5), q)
    end_at = PLAN.get('ending', {}).get('at', DURATION)
    q = ease((t-end_at+.3)/.5)
    z = mix(z, base_z, q); fx = mix(fx, mid, q)
    z *= 1+.006*(1+math.sin(t*.7))   # breathing camera, never below 1 (that shows a dark edge)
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


@lru_cache(maxsize=4)
def background(width, room=ROOM):
    im = Image.open(ROOM_DIR/f'{room}.png').convert('RGBA')
    return im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS) if im.width != width else im


# ---------------------------------------------------------------- whiteboard (chart / "types of" jokes)
BOARD = PLAN.get('board')
SS = 2  # supersampling for clean marker strokes


def board_time(ref):
    if ref is None: return None
    if ref.get('ending'): return PLAN['ending']['at']+ref.get('offset', 0.)
    line = L[ref['line']]
    if 'card' in ref:
        t = line['cards'][min(ref['card'], len(line['cards'])-1)]['at']
    else:
        t = line['end'] if ref.get('at') == 'end' else line['start']
    return t+ref.get('offset', 0.)


@lru_cache(maxsize=1)
def board_base():
    x0, y0, x1, y1 = BOARD['box']; w, h = (x1-x0)*SS, (y1-y0)*SS
    pad = 26*SS
    im = Image.new('RGBA', (w+2*pad, h+2*pad), (0, 0, 0, 0))
    from PIL import ImageDraw, ImageFilter
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle(
        (pad+8*SS, pad+14*SS, pad+w+8*SS, pad+h+14*SS), 14*SS, fill=(10, 8, 12, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12*SS)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad+w, pad+h), 14*SS, fill=(170, 172, 178, 255))          # aluminium frame
    d.rounded_rectangle((pad+3*SS, pad+3*SS, pad+w-3*SS, pad+h-3*SS), 12*SS, fill=(205, 207, 212, 255))
    f = 14*SS
    d.rectangle((pad+f, pad+f, pad+w-f, pad+h-f), fill=(244, 244, 238, 255))               # board
    # soft room light falling on the board
    a = np.zeros((h, w), np.float32); yy = np.linspace(0, 1, h)[:, None]; xx = np.linspace(0, 1, w)[None, :]
    a = (np.clip(1-((xx-.35)**2*2.2+(yy-.15)**2*1.6), 0, 1)*55).astype(np.uint8)
    glare = Image.new('RGBA', (w, h), (255, 248, 230, 0)); glare.putalpha(Image.fromarray(a))
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).rectangle((pad+f, pad+f, pad+w-f, pad+h-f), fill=255)
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); layer.paste(glare, (pad, pad))
    layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel('A')), np.array(mask))))
    im.alpha_composite(layer)
    # marker tray
    d.rounded_rectangle((pad+w*.18, pad+h-4*SS, pad+w*.82, pad+h+12*SS), 5*SS, fill=(150, 152, 158, 255))
    for i, c in enumerate([(220, 50, 70), (40, 90, 200), (30, 30, 36)]):
        cx = pad+w*(.6+.07*i)
        d.rounded_rectangle((cx, pad+h-11*SS, cx+52*SS, pad+h-1*SS), 4*SS, fill=c+(255,))
    return im, pad


def draw_board(im, t):
    if not BOARD: return
    from PIL import ImageDraw
    base, pad = board_base()
    x0, y0, x1, y1 = BOARD['box']; w, h = (x1-x0)*SS, (y1-y0)*SS
    layer = base.copy(); d = ImageDraw.Draw(layer)
    X = lambda fx: pad+fx*w
    Y = lambda fy: pad+fy*h
    for it in BOARD['items']:
        t0 = board_time(it['show']); t1 = board_time(it.get('hide'))
        if t < t0 or (t1 is not None and t >= t1): continue
        q = ease((t-t0)/it.get('draw', .45))
        col = it.get('color', '#26262e'); width = round(it.get('width', 7)*SS)
        if it['kind'] == 'circle':
            r = it['r']*w; cx, cy = X(it['x']), Y(it['y'])
            if q > 0: d.arc((cx-r, cy-r, cx+r, cy+r), -100, -100+360*q, fill=col, width=width)
        elif it['kind'] in ('line', 'arrow'):
            ax, ay, bx, by = X(it['x0']), Y(it['y0']), X(it['x1']), Y(it['y1'])
            ex, ey = mix(ax, bx, q), mix(ay, by, q)
            d.line((ax, ay, ex, ey), fill=col, width=width)
            if it['kind'] == 'arrow' and q > .95:
                ang = math.atan2(by-ay, bx-ax); L_ = 26*SS
                for da in (2.6, -2.6):
                    d.line((bx, by, bx+L_*math.cos(ang+da), by+L_*math.sin(ang+da)), fill=col, width=width)
        else:
            size = round(it.get('size', 40)*SS); k = mix(.6, 1, ease((t-t0)/.12))+.08*math.sin(min(1, (t-t0)/.25)*math.pi)
            rows = it['text'].split('\n')
            maxw = it.get('maxw', .9)*w
            while size > 8 and max(font(size).getlength(r) for r in rows) > maxw: size -= 1
            fnt = font(max(1, round(size*k)))
            lh = size*1.08*k; cy = Y(it['y'])-lh*(len(rows)-1)/2
            for j, row in enumerate(rows):
                d.text((X(it['x']), cy+j*lh), row, font=fnt, fill=col, anchor='mm')
    small = layer.resize((layer.width//SS, layer.height//SS), Image.Resampling.LANCZOS)
    im.alpha_composite(small, (x0-pad//SS, y0-pad//SS))


# ---------------------------------------------------------------- phone message close-up (WhatsApp-life jokes)
CHAT = PLAN.get('chat')


def sunflower(d, cx, cy, r):
    """A cheerful forwarded-greeting sunflower; r is the outer petal radius."""
    d.line((cx, cy, cx-r*.1, cy+r*2.2), fill='#3f8f3a', width=round(r*.13))
    for ring, (col, reach, off) in enumerate([('#e79a12', 1., 0.), ('#ffc928', .92, .5)]):
        for i in range(16):
            a = (i+off)*2*math.pi/16; ux, uy = math.cos(a), math.sin(a)
            tip, mid, wd = r*reach, r*.68, r*.15
            d.polygon([(cx+ux*r*.3, cy+uy*r*.3), (cx+ux*mid-uy*wd, cy+uy*mid+ux*wd), (cx+ux*tip, cy+uy*tip),
                       (cx+ux*mid+uy*wd, cy+uy*mid-ux*wd)], fill=col)
    d.ellipse((cx-r*.42, cy-r*.42, cx+r*.42, cy+r*.42), fill='#5b3417')
    for i in range(60):   # seed spiral
        a = i*2.39996; q = r*.37*math.sqrt(i/60)
        x, y = cx+q*math.cos(a), cy+q*math.sin(a); e = r*.024
        d.ellipse((x-e, y-e, x+e, y+e), fill='#8d5a2b')


@lru_cache(maxsize=2)
def chat_card(with_label):
    from PIL import ImageDraw, ImageFilter
    x0, y0, x1, y1 = CHAT['box']; w, h = (x1-x0)*SS, (y1-y0)*SS; pad = 30*SS
    im = Image.new('RGBA', (w+2*pad, h+2*pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad+12*SS, pad+w, pad+h+12*SS), 34*SS, fill=(5, 5, 10, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12*SS)))
    d = ImageDraw.Draw(im); X = lambda v: pad+v*SS
    d.rounded_rectangle((pad, pad, pad+w, pad+h), 34*SS, fill='#17171d')                      # phone edge
    d.rounded_rectangle((X(9), X(9), pad+w-9*SS, pad+h-9*SS), 27*SS, fill='#efe7dc')          # chat background
    d.rounded_rectangle((X(9), X(9), pad+w-9*SS, X(84)), 27*SS, fill='#2f6f8f')
    d.rectangle((X(9), X(50), pad+w-9*SS, X(84)), fill='#2f6f8f')
    d.ellipse((X(28), X(21), X(78), X(71)), fill='#f2c35e')
    d.text((X(53), X(46)), CHAT.get('name', 'Husband')[:1], font=font(28*SS), fill='#17171d', anchor='mm')
    d.text((X(96), X(46)), CHAT.get('name', 'Husband'), font=font(29*SS), fill='white', anchor='lm')
    bx0, by0, bx1, by1 = X(34), X(102), pad+w-34*SS, pad+h-24*SS                                # message bubble
    d.rounded_rectangle((bx0, by0, bx1, by1), 20*SS, fill='white')
    top = by0+60*SS                                                                        # room kept for the label
    if with_label:
        for k in (0, 13):   # double forward arrow
            ax, ay = bx0+(22+k)*SS, by0+31*SS
            d.line([(ax, ay-10*SS), (ax+11*SS, ay), (ax, ay+10*SS)], fill='#d62f4f', width=5*SS, joint='curve')
        d.text((bx0+56*SS, by0+32*SS), CHAT['label'], font=font(34*SS), fill='#d62f4f', anchor='lm')
    pw, ph = round(bx1-bx0-24*SS), round(by1-top-46*SS)                                      # picture
    g = np.linspace(0, 1, ph)[:, None, None]
    sky = (np.array([255, 176, 92])*(1-g)+np.array([255, 236, 170])*g).astype(np.uint8)
    pic = Image.fromarray(np.broadcast_to(sky, (ph, pw, 3)).copy())
    pd = ImageDraw.Draw(pic)
    if CHAT.get('picture') == 'sunflower': sunflower(pd, pw*.22, ph*.46, ph*.37)
    rows = CHAT['text'].split('\n'); size = 62*SS
    while max(font(size).getlength(r) for r in rows) > pw*.54: size -= 1
    for j, row in enumerate(rows):
        pd.text((pw*.70, ph*.5+(j-(len(rows)-1)/2)*size*1.1), row, font=font(size), fill='#b3261e', anchor='mm',
                stroke_width=4*SS, stroke_fill='white')
    m = Image.new('L', pic.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pw-1, ph-1), 14*SS, fill=255)
    im.paste(pic, (round(bx0+12*SS), round(top)), m)
    d.text((bx1-18*SS, by1-23*SS), CHAT.get('time', ''), font=font(23*SS), fill='#77777f', anchor='rm')
    return im.resize((im.width//SS, im.height//SS), Image.Resampling.LANCZOS)


def draw_chat(im, t):
    if not CHAT: return
    t0 = board_time(CHAT['show']); t1 = board_time(CHAT.get('hide'))
    if t < t0 or (t1 is not None and t >= t1): return
    tl = board_time(CHAT.get('label_show', CHAT['show'])); labelled = bool(CHAT.get('label')) and t >= tl
    spr = chat_card(labelled)
    k = mix(.7, 1, ease((t-t0)/.16))+.04*math.sin(min(1, (t-t0)/.3)*math.pi)
    if labelled: k += .05*math.sin(min(1, (t-tl)/.3)*math.pi)   # a bump as the label lands
    if abs(k-1) > .001: spr = spr.resize((round(spr.width*k), round(spr.height*k)), Image.Resampling.BICUBIC)
    x0, y0, x1, y1 = CHAT['box']
    im.alpha_composite(spr, (round((x0+x1-spr.width)/2), round((y0+y1-spr.height)/2)))


# ---------------------------------------------------------------- bags on the floor (travel jokes)
LUGGAGE = PLAN.get('luggage', [])
INK = '#17171d'


@lru_cache(maxsize=16)
def bag_sprite(index):
    from PIL import ImageDraw, ImageFilter
    b = LUGGAGE[index]; w, h = b['w']*SS, b['h']*SS; pad = 60*SS; o = 7*SS
    im = Image.new('RGBA', (w+2*pad, h+2*pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((pad-8*SS, pad+h-14*SS, pad+w+8*SS, pad+h+16*SS), fill=(5, 5, 10, 130))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7*SS)))
    d = ImageDraw.Draw(im); x0, y0, x1, y1 = pad, pad, pad+w, pad+h; cx = (x0+x1)/2
    rgb = tuple(int(b['color'][i:i+2], 16) for i in (1, 3, 5))
    dark = tuple(round(v*.72) for v in rgb); light = tuple(round(v+(255-v)*.28) for v in rgb)
    if b['kind'] == 'backpack':
        d.arc((cx-w*.16, y0-28*SS, cx+w*.16, y0+28*SS), 180, 360, fill=INK, width=o)             # top loop
        d.rounded_rectangle((x0, y0, x1, y1), round(w*.34), fill=rgb, outline=INK, width=o)
        d.arc((x0+w*.14, y0+h*.14, x1-w*.14, y0+h*.62), 195, 345, fill=dark, width=5*SS)         # zip
        d.rounded_rectangle((x0+w*.17, y0+h*.52, x1-w*.17, y1-h*.1), 16*SS, fill=dark, outline=INK, width=5*SS)
        d.line((x0+w*.27, y0+h*.64, x1-w*.27, y0+h*.64), fill=light, width=4*SS)
    else:   # a suitcase lying flat, handle to the viewer
        d.rounded_rectangle((x0, y0, x1, y1), 24*SS, fill=rgb, outline=INK, width=o)
        d.line((x0+24*SS, y0+16*SS, x1-24*SS, y0+16*SS), fill=light, width=5*SS)
        d.line((x0+o, y0+h*.5, x1-o, y0+h*.5), fill=dark, width=5*SS)
        for fx in (.14, .86):                                                                  # straps
            d.rectangle((x0+w*fx-11*SS, y0+o, x0+w*fx+11*SS, y1-o), fill=dark)
        d.rounded_rectangle((cx-w*.15, y0+h*.36, cx+w*.15, y0+h*.68), 14*SS, outline=INK, width=o)
    return im.resize((im.width//SS, im.height//SS), Image.Resampling.LANCZOS)


@lru_cache(maxsize=16)
def bag_tag(index):
    from PIL import ImageDraw
    text = LUGGAGE[index]['label']; f = font(50*SS); w = round(f.getlength(text))+56*SS; h = 78*SS
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w-1, h-1), 14*SS, fill='#fff4d6', outline=INK, width=6*SS)
    d.text((w/2, h/2), text, font=f, fill='#d62f4f', anchor='mm')
    im = im.rotate(5, Image.Resampling.BICUBIC, expand=True)
    return im.resize((im.width//SS, im.height//SS), Image.Resampling.LANCZOS)


def draw_luggage(im, t):
    for i, b in enumerate(LUGGAGE):
        spr = bag_sprite(i)
        im.alpha_composite(spr, (round(b['x']-spr.width/2), round(b['y']-b['h']-60)))
    for i, b in enumerate(LUGGAGE):   # tags last, so no bag covers them
        if not b.get('label'): continue
        t0 = board_time(b['label_show']) if b.get('label_show') else -1.
        if t < t0: continue
        tag = bag_tag(i); k = mix(.5, 1, ease((t-t0)/.14))+.18*math.sin(min(1, (t-t0)/.3)*math.pi)
        if abs(k-1) > .001: tag = tag.resize((round(tag.width*k), round(tag.height*k)), Image.Resampling.BICUBIC)
        im.alpha_composite(tag, (round(b['x']-tag.width/2), round(b['y']-b['h']/2-tag.height/2)))


# ---------------------------------------------------------------- phone call between two places
@lru_cache(maxsize=2)
def seat_in(room, spot):
    return json.loads((ROOM_DIR/f'{room}.json').read_text())[spot]


def split_half(who, t):
    """One 540-wide side: that person alone in their own room, drawn at full sharpness at the zoomed size."""
    room = SPLIT['rooms'][who]; left = PLACE[who]['f'] == 1
    sx, sy = seat_in(room, 'seat_left' if left else 'seat_right')
    z = 1.5
    if who == LINES[-1]['speaker'] and len(LINES) > 1:   # slow push in during the silent beat
        a = LINES[-2]['end']; z *= mix(1, 1.09, ease((t-a)/max(.3, LINES[-1]['start']-a)))
    z *= 1+.006*math.sin(t*.7)
    w, h = 540/z, 1920/z
    x0 = clamp(sx-w/2, 0, 1080-w); y0 = clamp(sy-h*.56, 0, 1920-h)
    im = background(1080, room).transform((540, 1920), Image.Transform.AFFINE, (1/z, 0, x0, 0, 1/z, y0),
                                          Image.Resampling.BICUBIC)
    k = SEAT_K*z
    place = dict(PLACE[who], x=(sx-x0)*z, foot=(sy-y0)*z+150*k, scale=k, sit=True)
    spr, pos = C.draw(who, person_state(who, t, place))
    if -spr.width < pos[0] < 540:
        im.alpha_composite(spr, (max(pos[0], 0), max(pos[1], 0)), (max(-pos[0], 0), max(-pos[1], 0)))
    return im


def draw_split(t):
    if t < SPLIT_T+SPLIT.get('card', 1.7):   # the dark "3 nights later" card
        im = Image.new('RGBA', (1080, 1920), (18, 16, 24, 255)); q = ease((t-SPLIT_T)/.2)
        for j, (lead, emph, tail) in enumerate(SPLIT['text']):
            spans = tuple((x, c) for x, c in [(lead, WHITE), (emph, '#f2c35e'), (tail, WHITE)] if x)
            size = 92 if j == 0 else 58
            while sum(font(size).getlength(x) for x, _ in spans) > 940: size -= 1
            spr = text_sprite(spans, size, True).copy(); spr.putalpha(spr.getchannel('A').point(lambda a: round(a*q)))
            im.alpha_composite(spr, (round(540-spr.width/2), round(860+j*120-spr.height/2)))
        return im
    im = Image.new('RGBA', (1080, 1920), (18, 16, 24, 255))
    for w in WHO:
        im.paste(split_half(w, t), (0 if PLACE[w]['f'] == 1 else 540, 0))
    im.paste((18, 16, 24, 255), (534, 0, 546, 1920))
    return im


# ---------------------------------------------------------------- frame
def frame(t, width=1080, antialias=1):
    if SPLIT and t >= SPLIT_T:
        im = draw_split(t); draw_chat(im, t)
        im.alpha_composite(top_shade(1080), (0, 0)); captions(im, t)
        return im if width == 1080 else im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS)
    im = background(1080).copy()
    draw_board(im, t)
    people = sorted(WHO, key=lambda w: PLACE[w]['foot'])  # further back first
    for w in people:
        spr, pos = C.draw(w, person_state(w, t))
        im.alpha_composite(spr, (max(pos[0], 0), max(pos[1], 0)), (max(-pos[0], 0), max(-pos[1], 0)))
    draw_luggage(im, t)
    im = camera(im, t)
    draw_chat(im, t)
    sh = top_shade(1080); im.alpha_composite(sh, (0, 0))
    captions(im, t)
    if width != 1080:
        im = im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS)
    return im
