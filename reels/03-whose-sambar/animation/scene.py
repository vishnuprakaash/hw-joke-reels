"""Reel 03: "Whose sambar is better?"  Husband (sofa, left) eats sambar from a steel bowl;
wife (table, right) asks the question. Reveal: she lifts his mother's steel tiffin carrier.

All acting is derived from timeline.json so the picture can be retimed to the
real dialogue audio without touching the drawing code.
"""
from functools import lru_cache
from pathlib import Path
import json, math
import numpy as np
from PIL import Image
import room
from room import StagePainter
from drawing import ease, clamp, mix, font, text_sprite, WHITE
from poses import point, ik, fast, limb
from scene_assets import head as draw_head

ROOT = Path(__file__).resolve().parent.parent
PLAN = json.loads((ROOT/'timeline.json').read_text())
FPS = PLAN['fps']
DURATION = PLAN['duration_seconds']
L = {l['id']: l for l in PLAN['lines']}
CORE = '#f7f7f4'
SAREE = '#b8434f'
SAREE_DARK = '#8e2f3b'
BORDER = '#e9b949'
HAIR = '#3a2a22'
UPPER, FORE = 52., 58.

# ---------------------------------------------------------------- cue times
W1, H1, W2, H2, W3, H3 = (L[k] for k in ('w1', 'h1', 'w2', 'h2', 'w3', 'h3'))
T_FREEZE = W1['cards'][-1]['at']     # "...or your mother's?": his spoon stops in mid-air
T_LIFT = W3['start']-.35             # she lifts the tiffin carrier off the table
T_REVEAL = W3['start']+.1            # tiffin held up: music stops
T_DROP = W3['end']+.55               # his spoon drops into the bowl (clink)
T_SWEAT = H3['start']-.6
T_END = PLAN['ending']['at']
T_CROSS = T_END-.45
TIFFIN_HOME = (324., 597.)           # on the table
BOWL_REST = (158., 668.)             # in his lap


def win(t, a, d):
    return fast((t-a)/d)


def hit(t, at, duration=.4):
    age = t-at
    if age < -.06 or age > duration:
        return 0.
    return ease((age+.06)/.06)*(1-ease(max(age, 0)/duration))


def pulse(t, at, d=.3):
    return math.sin(math.pi*clamp((t-at)/d)) if at <= t <= at+d else 0.


# ---------------------------------------------------------------- figure helper
def body(hip, f, lean, nod, torso, neck_len=44):
    r = math.radians(lean)
    shoulder = (hip[0]-f*torso*math.sin(r), hip[1]-torso*math.cos(r))
    q = math.radians(lean-nod)
    hd = (shoulder[0]-f*neck_len*math.sin(q), shoulder[1]-neck_len*math.cos(q))
    return shoulder, hd


def husband(t):
    f = 1; hip = (120., 694.)
    eating = 1-win(t, T_FREEZE, .25)
    diplomat = win(t, H1['start']-.05, .3)*(1-win(t, H2['start']-.1, .25))
    panic = win(t, H2['start']-.1, .2)*(1-win(t, T_REVEAL, .4))
    shock = win(t, T_REVEAL, .25)
    hunch = win(t, H3['start']-.2, .5)
    lean = 10-4*panic-3*shock+5*hunch+.8*math.sin(t*2.1)
    nod = 4+6*eating*math.sin(t*3.9)**2-6*panic+12*hunch
    # side-to-side "both are equal" head wobble
    wobble = diplomat*6*math.sin(t*5)
    lean += 1.5*panic*math.sin(t*14)
    shoulder, hd = body(hip, f, lean, nod, 100)
    hd = (hd[0]+wobble*.4, hd[1])
    farshoulder = (shoulder[0]-3, shoulder[1]+2)
    bowl = BOWL_REST
    farhand = (bowl[0]-4, bowl[1]+8)                      # holds the bowl from below
    mouth = (hd[0]+24, hd[1]+16)
    cyc = .5-.5*math.cos(2*math.pi*t/1.7)                 # spoon: bowl -> mouth -> bowl
    hand = point((bowl[0]+6, bowl[1]-8), mouth, cyc*eating)
    if eating < 1:
        held = (shoulder[0]+46, shoulder[1]+18)           # frozen mid-air
        hand = point(hand, held, 1-eating)
    hand = (hand[0]+wobble*1.2, hand[1])
    raise_ = (shoulder[0]+40, shoulder[1]-30-8*abs(math.sin(t*9)))
    hand = point(hand, raise_, panic)
    hand = point(hand, (shoulder[0]+48, shoulder[1]+14), shock*(1-win(t, T_DROP-.15, .2)))
    drop = win(t, T_DROP-.15, .2)
    hand = point(hand, (bowl[0]+10, bowl[1]-2), drop)
    elbow = ik(shoulder, hand, UPPER, FORE, 1)
    farelbow = ik(farshoulder, farhand, UPPER, FORE, 1)
    return dict(f=f, hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=hd,
                neck=point(hd, shoulder, .73), hand=hand, elbow=elbow, farhand=farhand,
                farelbow=farelbow, knee=(178, 694), foot=(184, 778), farknee=(170, 690),
                farfoot=(174, 776), bowl=bowl, drop=drop, eating=eating, panic=panic,
                tilt=mix(3, -3, shock), r=33.5)


def wife(t):
    f = -1; hip = (440., 707.)
    chin = 1-win(t, W2['start']-.15, .3)
    point_ = win(t, W2['start']-.15, .3)*(1-win(t, H2['start']+.2, .4))
    lift = win(t, T_LIFT, .5)
    cross = win(t, T_CROSS, .5)
    lean = -14-2*point_-3*chin+4*lift+3*cross
    nod = -2+4*chin+6*point_
    nod += 5*pulse(t, W2['cards'][-1]['at'], .3)
    shoulder, hd = body(hip, f, lean, nod, 94, 42)
    farshoulder = (shoulder[0]+3, shoulder[1]+2)
    # chin resting on her hand, elbow on the table
    hand = (hd[0]-24, hd[1]+34)
    farhand = (384., 624.)
    # "Pick. One.": finger pointed at him, jabs on each word
    jab = pulse(t, W2['cards'][-1]['at'], .25)+pulse(t, W2['cards'][-1]['at']+.45, .25)
    hand = point(hand, (shoulder[0]-80-8*jab, shoulder[1]-6), point_)
    # tiffin: both hands go to it, then lift it up next to her face
    tif = point(TIFFIN_HOME, (shoulder[0]-62, shoulder[1]+2), win(t, T_LIFT+.15, .45))
    grab = win(t, T_LIFT, .2)
    hand = point(hand, (tif[0]+19, tif[1]+10), grab)
    farhand = point(farhand, (tif[0]-19, tif[1]+10), grab)
    # end: tiffin back on the table, arms cross
    tif = point(tif, TIFFIN_HOME, cross)
    hand = point(hand, (shoulder[0]-14, shoulder[1]+32), cross)
    farhand = point(farhand, (shoulder[0]-20, shoulder[1]+26), cross)
    elbow = ik(shoulder, hand, UPPER-4, FORE-4, -1)
    farelbow = ik(farshoulder, farhand, UPPER-4, FORE-4, -1)
    return dict(f=f, hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=hd,
                neck=point(hd, shoulder, .73), hand=hand, elbow=elbow, farhand=farhand,
                farelbow=farelbow, knee=(382, 707), foot=(378, 792), farknee=(392, 703),
                farfoot=(390, 790), tiffin=tif, grab=grab*(1-cross), point_=point_,
                tilt=mix(-3, 3, chin), r=31.5)


# ---------------------------------------------------------------- drawing
def feet(p, s, c):
    f = s['f']
    for x, y in (s['farfoot'], s['foot']):
        p.path([('M', x-7*f, y-3), ('Q', x+3*f, y-3, x+7*f, y),
                ('Q', x+17*f, y+1, x+18*f, y+7), ('Q', x+18*f, y+9, x+14*f, y+9),
                ('L', x-7*f, y+9), ('Q', x-11*f, y+5, x-7*f, y-3)], c)


def actor_layer(size, s, saree=False):
    im = Image.new('RGBA', size); p = StagePainter(im)
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [6.8, 6.8, 6.1], CORE)
    feet(p, s, CORE)
    limb(p, [s['hip'], s['farknee'], s['farfoot']], [10.1, 8.5, 7.4], CORE)
    limb(p, [s['hip'], s['knee'], s['foot']], [10.6, 9.0, 7.8], CORE)
    limb(p, [s['neck'], s['shoulder'], s['hip']], [8.6, 10.2, 10.6], CORE, rounding=.18)
    if saree:
        f = s['f']
        # skirt over both legs, ending above the ankle
        for kn, ft in ((s['farknee'], s['farfoot']), (s['knee'], s['foot'])):
            ankle = point(kn, ft, .82)
            limb(p, [s['hip'], kn, ankle], [13.5, 12.5, 12.5], SAREE)
            p.line([point(kn, ft, .80), (ankle[0]-12*f, ankle[1]+2), (ankle[0]+12*f, ankle[1]+2)],
                   BORDER, 1.6)
        # wrapped torso and pallu over the shoulder
        limb(p, [point(s['shoulder'], s['hip'], .28), s['hip']], [11.2, 12.0], SAREE)
        sh = s['shoulder']
        pallu_end = (sh[0]-f*22, sh[1]+62)
        p.poly([(sh[0]+f*6, sh[1]-6), (sh[0]-f*9, sh[1]-7), (pallu_end[0]-f*6, pallu_end[1]),
                (pallu_end[0]+f*8, pallu_end[1]+3)], SAREE_DARK)
        p.line([(pallu_end[0]-f*6, pallu_end[1]), (pallu_end[0]+f*8, pallu_end[1]+3)], BORDER, 2.2)
        p.line([point(s['shoulder'], s['hip'], .30), point(s['shoulder'], s['hip'], .32)], BORDER, 1)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [7.4, 7.1, 6.4], CORE)
    draw_head(p, *s['head'], s['r'], CORE, tilt=s['tilt'])
    if saree:
        hx, hy = s['head']; f = s['f']
        bx, by = hx-f*(s['r']+4), hy-6
        p.ellipse((bx-13, by-12, bx+13, by+12), HAIR)
        p.ellipse((bx-4, by-11, bx+5, by-6), '#5a4436')
        # hair line at the back of the head
        p.path([('M', hx-f*s['r']*.2, hy-s['r']*.98), ('C', hx-f*s['r']*.9, hy-s['r']*.95,
                hx-f*s['r']*1.08, hy-s['r']*.2, hx-f*s['r']*.92, hy+s['r']*.35),
                ('L', hx-f*s['r']*.7, hy-s['r']*.1), ('C', hx-f*s['r']*.6, hy-s['r']*.7,
                hx-f*s['r']*.3, hy-s['r']*.85, hx-f*s['r']*.2, hy-s['r']*.98)], HAIR)
    return im


composite_actor = None


def _composite(im, layer):
    from PIL import ImageFilter, ImageChops
    box = layer.getbbox()
    if box is None:
        return
    pad = round(im.width/540*20)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box); mask = crop.getchannel('A'); scale = im.width/540
    for radius, strength in [(9, .12), (3.5, .24)]:
        halo = mask.filter(ImageFilter.GaussianBlur(radius*scale)).point(lambda x: round(x*strength))
        im.paste((255, 248, 229), box[:2], halo)
    expanded = mask.filter(ImageFilter.MaxFilter(2*max(1, round(scale*.55))+1))
    outline = ImageChops.subtract(expanded, mask).point(lambda x: round(x*.30))
    im.paste((117, 110, 100), box[:2], outline)
    im.paste(crop, box[:2], mask)


STEEL = '#cfd6da'
STEEL_DARK = '#8c979d'
STEEL_HI = '#f4f7f8'
SAMBAR = '#c8742f'


def steel_bowl(p, x, y):
    """Steel katori bowl with sambar, (x, y) = rim centre."""
    p.ellipse((x-17, y-4, x+17, y+4), SAMBAR, '#7a5a3a', .8)
    p.ellipse((x-6, y-2, x-1, y+1), '#e0a160'); p.ellipse((x+4, y-1, x+8, y+2), '#9b4f1d')
    p.path([('M', x-18, y), ('C', x-16, y+14, x+16, y+14, x+18, y), ('C', x+12, y+4, x-12, y+4, x-18, y)],
           STEEL, STEEL_DARK, 1)
    p.line([(x-12, y+5), (x-6, y+9)], STEEL_HI, 1.4, a=.8)


def spoon(p, hand, angle):
    q = math.radians(angle)
    tip = (hand[0]+18*math.cos(q), hand[1]+18*math.sin(q))
    p.line([hand, tip], STEEL_DARK, 2.4, caps=True)
    p.ellipse((tip[0]-4, tip[1]-3, tip[0]+4, tip[1]+3), STEEL, STEEL_DARK, .8)


def tiffin(p, x, y):
    """Three-tier steel tiffin carrier, (x, y) = centre."""
    w, h = 18, 10
    for k in range(3):
        cy = y-9+k*16
        p.rect((x-w, cy-h+1, x+w, cy+h-1), STEEL, STEEL_DARK, .9, 3)
        p.line([(x-w+3, cy-2), (x-w+3, cy+3)], STEEL_HI, 1.2, a=.8)
        p.line([(x-w, cy+h-1), (x+w, cy+h-1)], STEEL_DARK, 1, a=.8)
    p.ellipse((x-w, y-21, x+w, y-13), STEEL_HI, STEEL_DARK, .8)
    # side clamps and handle
    for s_ in (-1, 1):
        p.line([(x+s_*(w+1), y-15), (x+s_*(w+1), y+30)], STEEL_DARK, 1.6)
    p.path([('M', x-w-1, y-15), ('C', x-w-1, y-40, x+w+1, y-40, x+w+1, y-15)], stroke=STEEL_DARK, width=2)


def marks(p, t, h, w):
    """Comic reaction marks: question marks, shock lines, guilty sweat, steam."""
    hx, hy = h['head']
    # steam rising from the bowl while he eats
    a = .6*(1-win(t, T_REVEAL, .5))
    if a > .02:
        bx, by = h['bowl']
        for k in range(2):
            ph = (t*.7+k*.5) % 1
            x = bx-5+k*10+3*math.sin(t*3+k); y = by-8-22*ph
            p.path([('M', x, y), ('C', x+4, y-5, x-4, y-9, x, y-14)], stroke='#ffffff', width=1.4, a=a*(1-ph))
    # "?" pops over his head while he chooses his words
    a = hit(t, H1['start']+.1, 1.6)
    if a:
        size = round(34*p.scale*p.zoom)
        spr = text_sprite((('?', '#f2c35e'),), max(6, size), True).copy()
        spr.putalpha(spr.getchannel('A').point(lambda v: round(v*a)))
        x, y = p.p((hx+30, hy-52))
        p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)
    # his shock lines at the reveal
    a = hit(t, T_REVEAL+.05, .6)
    if a:
        for dx, dy, ex, ey in [(-6, -44, -12, -56), (8, -46, 14, -60), (22, -36, 34, -46)]:
            p.line([(hx+dx, hy+dy), (hx+ex, hy+ey)], '#5a4a36', 1.6, a=a, caps=True)
    # sparkle on the tiffin when she holds it up
    a = hit(t, T_REVEAL, .7)
    if a:
        tx, ty = w['tiffin']
        for k in range(5):
            ang = math.radians(-150+k*30)
            r0, r1 = 40, 47+8*ease((t-T_REVEAL)/.25)
            p.line([(tx+r0*math.cos(ang), ty+r0*math.sin(ang)), (tx+r1*math.cos(ang), ty+r1*math.sin(ang))],
                   '#f2c35e', 1.8, a=a, caps=True)
    # his guilty sweat drop
    if t > T_SWEAT:
        a = ease((t-T_SWEAT)/.2)
        dy = 10*ease((t-T_SWEAT)/1.6)
        x, y = hx-30, hy-14+dy
        p.path([('M', x, y-7), ('C', x+5, y-1, x+5, y+5, x, y+5), ('C', x-5, y+5, x-5, y-1, x, y-7)],
               '#8cc7e8', '#4f7d99', .8, a=a)


# ---------------------------------------------------------------- camera
def camera_params(t):
    """Zoom and focus (logical coords)."""
    wide = (1.17, 264., 600.)
    on_him = (1.36, 170., 600.)
    on_her = (1.42, 360., 600.)
    on_him_tight = (1.62, 130., 590.)
    end = (1.2, 272., 615.)
    def blend(a, b, q):
        return tuple(mix(x, y, q) for x, y in zip(a, b))
    k = blend(wide, on_him, win(t, H1['start']-.2, .5))     # his careful answer
    k = blend(k, on_her, win(t, W2['start']-.1, .4))         # "Pick. One."
    k = blend(k, wide, win(t, H2['start']-.1, .35))
    k = blend(k, on_her, win(t, T_LIFT+.1, .45))             # the tiffin reveal
    k = blend(k, on_him_tight, win(t, T_DROP-.3, .45))
    k = blend(k, end, win(t, T_END-.6, .5))
    return k


def camera(im, t):
    z, fx, fy = camera_params(t)
    W, H = im.size; s = W/540
    w, h = W/z, H/z
    x0 = clamp(fx*s-w/2, 0, W-w); y0 = clamp(fy*s-h*.55, 0, H-h)
    return im.transform(im.size, Image.Transform.AFFINE, (1/z, 0, x0, 0, 1/z, y0), Image.Resampling.BICUBIC)


# ---------------------------------------------------------------- captions
COL = {'wife': '#ff9aa6', 'husband': '#f2c35e'}


def all_cards():
    out = []
    for l in PLAN['lines']:
        for i, c in enumerate(l['cards']):
            end = l['cards'][i+1]['at'] if i+1 < len(l['cards']) else l['end']+.35
            out.append(dict(c, speaker=l['speaker'], start=c['at'], end=end))
    for i in range(len(out)-1):
        out[i]['end'] = min(out[i]['end'], out[i+1]['start'])
    out.append(dict(PLAN['ending'], speaker='end', start=PLAN['ending']['at'], end=DURATION+1))
    return out


CARDS = all_cards()


@lru_cache(maxsize=64)
def card_sprites(index, width):
    c = CARDS[index]; scale = width/540
    accent = COL.get(c['speaker'], '#ff9aa6')
    base = 30 if c.get('small') else 42
    if c['speaker'] == 'end':
        base = 54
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


def captions(p, t):
    for i, c in enumerate(CARDS):
        if not c['start'] <= t < c['end']:
            continue
        age = t-c['start']
        entrance = ease(age/.07)
        alpha = entrance*(1-ease((t-(c['end']-.08))/.08))
        z = mix(.94, 1.04, ease(age/.08)) if age < .08 else mix(1.04, 1, ease((age-.08)/.12))
        sprites = card_sprites(i, p.im.width)
        y0 = 150 if c['speaker'] != 'end' else 230
        gap = 50 if c['speaker'] != 'end' else 62
        for j, spr in enumerate(sprites):
            src = spr
            if abs(z-1) > .001:
                src = src.resize((round(src.width*z), round(src.height*z)), Image.Resampling.LANCZOS)
            src = src.copy(); src.putalpha(src.getchannel('A').point(lambda a: round(a*alpha)))
            yy = y0+(j-(len(sprites)-1)/2)*gap+mix(4, 0, entrance)
            x, y = p.p((270, yy))
            p.im.paste(src, (round(x-src.width/2), round(y-src.height/2)), src)
        if c['speaker'] in COL:
            tag = speaker_tag(c['speaker'].upper(), p.im.width).copy()
            tag.putalpha(tag.getchannel('A').point(lambda a: round(a*alpha*.9)))
            x, y = p.p((270, y0-(len(sprites)-1)/2*gap-40))
            p.im.paste(tag, (round(x-tag.width/2), round(y-tag.height/2)), tag)


@lru_cache(maxsize=2)
def top_shade(width):
    height = round(300*width/540)
    a = np.empty((height, width, 4), dtype=np.uint8); a[:, :, :3] = (45, 39, 29)
    a[:, :, 3] = (95*(1-np.linspace(0, 1, height, dtype=np.float32))**1.2)[:, None]
    return Image.fromarray(a)


# ---------------------------------------------------------------- frame
def frame(t, width=1080, antialias=2):
    W = width*antialias
    im = room.background(W).copy(); p = StagePainter(im)
    h = husband(t); w = wife(t)
    _composite(im, actor_layer(im.size, h))
    room.sofa_arm(p)
    bx, by = h['bowl']
    steel_bowl(p, bx, by)
    p.ellipse((h['farhand'][0]-6.2, h['farhand'][1]-6.2, h['farhand'][0]+6.2, h['farhand'][1]+6.2), CORE)
    if h['drop'] > .5:
        spoon(p, (bx+6, by-12), 80)                       # dropped: standing in the bowl
        hd = h['hand']
    else:
        hd = h['hand']
        spoon(p, hd, mix(-20, 30, h['eating']) if h['panic'] < .5 else -70)
    p.ellipse((hd[0]-6.2, hd[1]-6.2, hd[0]+6.2, hd[1]+6.2), CORE)
    room.table(p)
    held = w['grab'] > .5
    if not held:                                          # on the table, behind her arms
        tiffin(p, *w['tiffin'])
    _composite(im, actor_layer(im.size, w, saree=True))
    if held:
        tiffin(p, *w['tiffin'])
    if w['grab'] > .5:
        for hand in (w['hand'], w['farhand']):
            p.ellipse((hand[0]-6.2, hand[1]-6.2, hand[0]+6.2, hand[1]+6.2), CORE)
    marks(p, t, h, w)
    im = camera(im, t); p = StagePainter(im)
    sh = top_shade(im.width); im.paste(sh, (0, 0), sh)
    captions(p, t)
    if antialias > 1:
        im = im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS)
    return im
