"""Reel 02: "Push harder!"  Husband (sofa, left) + wife (table, right).
Dark room for the first four lines, then the tube light reveals a pickle jar.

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
T_LIGHT = H2['end']+.12             # tube light flickers on: the reveal
T_GIVE = W3['start']+.15            # she holds out her hand, he gives up
T_TOSS = W3['end']+.12              # he tosses the jar across
T_CATCH = T_TOSS+.5
T_TWIST = T_CATCH+.32
T_POP = T_TWIST+.34                 # one easy twist: POP
T_SWEAT = H3['start']-.35
T_END = PLAN['ending']['at']
T_CROSS = T_END-.45
JAR_DOWN = (352., 612.)             # where she puts the jar on the table at the end


def win(t, a, d):
    return fast((t-a)/d)


def hit(t, at, duration=.4):
    age = t-at
    if age < -.06 or age > duration:
        return 0.
    return ease((age+.06)/.06)*(1-ease(max(age, 0)/duration))


def pulse(t, at, d=.3):
    return math.sin(math.pi*clamp((t-at)/d)) if at <= t <= at+d else 0.


def lights(t):
    """0 = dark room, 1 = tube light on (with the classic two-blink flicker)."""
    if t < T_LIGHT:
        return 0.
    age = t-T_LIGHT
    if age < .06: return .75
    if age < .16: return .1
    if age < .21: return .9
    if age < .27: return .35
    return 1.


# ---------------------------------------------------------------- figure helper
def body(hip, f, lean, nod, torso, neck_len=44):
    r = math.radians(lean)
    shoulder = (hip[0]-f*torso*math.sin(r), hip[1]-torso*math.cos(r))
    q = math.radians(lean-nod)
    hd = (shoulder[0]-f*neck_len*math.sin(q), shoulder[1]-neck_len*math.cos(q))
    return shoulder, hd


def straining(t):
    """How hard he is fighting the jar (0..1)."""
    return 1-win(t, T_GIVE, .45)


def husband(t):
    f = 1; hip = (120., 694.)
    strain = straining(t)
    shake = strain*(1.3*math.sin(t*41)+.8*math.sin(t*67))
    toss = win(t, T_TOSS-.12, .22)*(1-win(t, T_CATCH+.5, .6))
    hunch = win(t, H3['start']-.2, .5)
    lean = 12-14*strain+6*hunch-6*toss
    lean += .6*math.sin(t*2.3)*(1-strain)
    nod = 10*strain+4*(1-strain)+10*hunch-8*toss
    # a little heave on every push
    for at in (W1['cards'][-1]['at'], H1['cards'][-1]['at'], W2['cards'][-1]['at'], H2['start']):
        lean += 4*pulse(t, at, .35)
    shoulder, hd = body(hip, f, lean, nod, 100)
    hd = (hd[0]+.6*shake, hd[1]+.4*shake)
    farshoulder = (shoulder[0]-3, shoulder[1]+2)
    jar = (shoulder[0]+44+.8*shake, shoulder[1]+46)
    twist = strain*6*math.sin(t*9)
    hand = (jar[0]-3, jar[1]+12)                       # grips the jar body
    farhand = (jar[0]+3+twist*.5, jar[1]-15)          # on the lid, twisting
    # gives up: jar rests on his knee
    rest = (1-strain)
    jar = point(jar, (shoulder[0]+56, shoulder[1]+58), rest)
    hand = point(hand, (jar[0]-4, jar[1]+10), rest)
    farhand = point(farhand, (jar[0]+6, jar[1]+2), rest)
    # toss: both hands swing up and out toward her, then hang there
    fling = (shoulder[0]+62, shoulder[1]-6)
    hand = point(hand, fling, toss); farhand = point(farhand, (fling[0]+4, fling[1]+6), toss)
    elbow = ik(shoulder, hand, UPPER, FORE, 1)
    farelbow = ik(farshoulder, farhand, UPPER, FORE, 1)
    return dict(f=f, hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=hd,
                neck=point(hd, shoulder, .73), hand=hand, elbow=elbow, farhand=farhand,
                farelbow=farelbow, knee=(178, 694), foot=(184, 778), farknee=(170, 690),
                farfoot=(174, 776), jar=jar, jar_angle=-4*strain*math.sin(t*9), strain=strain,
                tilt=mix(3, -2, strain), r=33.5)


def wife(t):
    f = -1; hip = (440., 707.)
    cheer = 1-win(t, W3['start']-.1, .35)
    give = win(t, T_GIVE, .3)*(1-win(t, T_CATCH, .25))
    hold = win(t, T_CATCH, .2)
    cross = win(t, T_CROSS, .5)
    lean = -12-8*cheer-6*give+3*cross
    nod = -2+6*hold*(1-cross)
    nod -= 3*pulse(t, T_END+.1, .35)
    shoulder, hd = body(hip, f, lean, nod, 94, 42)
    farshoulder = (shoulder[0]+3, shoulder[1]+2)
    # cheering: two fists pumping
    pump = cheer*abs(math.sin(t*5.5))
    hand = (shoulder[0]-30, shoulder[1]-6-14*pump)
    farhand = (shoulder[0]-20, shoulder[1]-2-12*abs(math.sin(t*5.5+1.2))*cheer)
    rest = (1-cheer)
    hand = point(hand, (362, 622), rest); farhand = point(farhand, (388, 626), rest)
    # "give it here": palm out toward him
    catch = (shoulder[0]-64, shoulder[1]+8)
    hand = point(hand, catch, give)
    # holds the jar above the table, far hand on the lid
    jar = (shoulder[0]-48, shoulder[1]+12)
    hand = point(hand, (jar[0]+2, jar[1]+12), hold)
    twist = win(t, T_TWIST, .3)
    lid_hand = (jar[0]-1+6*twist, jar[1]-16)
    pop = win(t, T_POP, .18)
    lid_hand = (lid_hand[0]+6*pop, lid_hand[1]-10*pop)
    farhand = point(farhand, lid_hand, hold)
    # end: jar goes on the table, arms cross
    jar = point(jar, JAR_DOWN, cross)
    hand = point(hand, (shoulder[0]-14, shoulder[1]+32), cross)
    farhand = point(farhand, (shoulder[0]-20, shoulder[1]+26), cross)
    elbow = ik(shoulder, hand, UPPER-4, FORE-4, -1)
    farelbow = ik(farshoulder, farhand, UPPER-4, FORE-4, -1)
    return dict(f=f, hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=hd,
                neck=point(hd, shoulder, .73), hand=hand, elbow=elbow, farhand=farhand,
                farelbow=farelbow, knee=(382, 707), foot=(378, 792), farknee=(392, 703),
                farfoot=(390, 790), jar=jar, lid_hand=lid_hand, hold=hold, pop=pop, cross=cross,
                twist=twist, tilt=mix(-3, 2, give), r=31.5)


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


PICKLE = '#d9822b'
PICKLE_DARK = '#a85a1c'
LID = '#c23b32'


def jar_shape(p, x, y, angle, lid=True, lid_at=None, lid_angle=0):
    q = math.radians(angle)
    k = 1.3
    def pt(a, b, ox=x, oy=y, qq=q):
        a, b = a*k, b*k
        return (ox+a*math.cos(qq)-b*math.sin(qq), oy+a*math.sin(qq)+b*math.cos(qq))
    body = [pt(-11, -9), pt(11, -9), pt(12, -6), pt(12, 12), pt(9, 15), pt(-9, 15), pt(-12, 12), pt(-12, -6)]
    p.poly(body, '#eef3ef', '#6f7b78', 1.0, a=.9)
    p.poly([pt(-10, -4), pt(10, -4), pt(10, 11), pt(8, 13), pt(-8, 13), pt(-10, 11)], PICKLE)
    for a_, b_ in [(-5, 2), (3, 7), (6, -1), (-3, 9)]:
        cx, cy = pt(a_, b_)
        p.ellipse((cx-2.8, cy-2, cx+2.8, cy+2), PICKLE_DARK)
    p.line([pt(-8, -6), pt(-8, 10)], '#ffffff', 1.6, a=.55)
    # label
    p.poly([pt(-10, 0), pt(10, 0), pt(10, 6), pt(-10, 6)], '#f4e3b0', a=.95)
    p.line([pt(-6, 3), pt(6, 3)], '#8e4a1c', 1.1, a=.9)
    if lid:
        p.poly([pt(-12, -15), pt(12, -15), pt(12, -9), pt(-12, -9)], LID, '#7d231d', .9)
        p.line([pt(-11, -13), pt(11, -13)], '#e0675d', 1, a=.8)
    elif lid_at:
        lx, ly = lid_at; lq = math.radians(lid_angle)
        lp = lambda a, b: (lx+k*a*math.cos(lq)-k*b*math.sin(lq), ly+k*a*math.sin(lq)+k*b*math.cos(lq))
        p.poly([lp(-12, -3), lp(12, -3), lp(12, 3), lp(-12, 3)], LID, '#7d231d', .9)
        p.line([lp(-11, -1), lp(11, -1)], '#e0675d', 1, a=.8)


def jar_state(t, h, w):
    """Where the jar is: his hands -> flight -> her hands -> table."""
    if t < T_TOSS:
        return h['jar'], h['jar_angle'], True, None, 0
    if t < T_CATCH:
        q = clamp((t-T_TOSS)/(T_CATCH-T_TOSS))
        a, b = h['jar'], w['jar']
        x = mix(a[0], b[0], q); y = mix(a[1], b[1], q)-90*math.sin(math.pi*q)
        return (x, y), 360*q, True, None, 0
    jx, jy = w['jar']
    if t < T_POP:
        return (jx, jy), -8*w['twist'], True, None, 0
    lx, ly = w['lid_hand']
    if w['cross'] > 0:
        lx, ly = point((lx, ly+4), (JAR_DOWN[0]+30, JAR_DOWN[1]+12), w['cross'])
    return (jx, jy), 0, False, (lx, ly+4), mix(-14, 0, w['cross'])


def marks(p, t, h, w):
    """Comic reaction marks: strain lines, flying sweat, POP!, guilty sweat."""
    hx, hy = h['head']
    on = lights(t)
    # strain: shaking lines around his head and the jar while the light is on
    a = on*h['strain']
    if a > .02:
        for k, (dx, dy, ex, ey) in enumerate([(-40, -18, -52, -22), (-38, 4, -51, 6), (36, -30, 46, -40)]):
            j = 2*math.sin(t*30+k)
            p.line([(hx+dx+j, hy+dy), (hx+ex+j, hy+ey)], '#5a4a36', 1.6, a=a, caps=True)
        jx, jy = h['jar']
        for s_ in (-1, 1):
            j = 1.5*math.sin(t*37+s_)
            p.line([(jx+s_*18+j, jy-12), (jx+s_*24+j, jy-16)], '#5a4a36', 1.3, a=a, caps=True)
            p.line([(jx+s_*19+j, jy+2), (jx+s_*26+j, jy+2)], '#5a4a36', 1.3, a=a, caps=True)
        # sweat drops flying off
        for k in range(2):
            ph = ((t*1.6+k*.5) % 1)
            x, y = hx-24-22*ph-k*10, hy-20-14*math.sin(math.pi*ph)+20*ph*ph
            p.path([('M', x, y-6), ('C', x+4, y-1, x+4, y+4, x, y+4), ('C', x-4, y+4, x-4, y-1, x, y-6)],
                   '#8cc7e8', '#4f7d99', .8, a=a*(1-ph))
    # POP! burst at the lid
    a = hit(t, T_POP, .7)
    if a:
        jx, jy = w['jar']
        for k in range(6):
            ang = math.radians(-160+k*28)
            r0, r1 = 16, 16+10*ease((t-T_POP)/.25)+6
            p.line([(jx+r0*math.cos(ang), jy-18+r0*math.sin(ang)), (jx+r1*math.cos(ang), jy-18+r1*math.sin(ang))],
                   '#f2c35e', 1.8, a=a, caps=True)
        size = round(40*p.scale*p.zoom)
        spr = text_sprite((('POP!', '#f2c35e'),), max(6, size), True)
        x, y = p.p((jx-6, jy-62+mix(8, 0, ease((t-T_POP)/.15))))
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*a)))
        p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)
    # his guilty sweat drop
    if t > T_SWEAT:
        a = ease((t-T_SWEAT)/.2)
        dy = 10*ease((t-T_SWEAT)/1.6)
        x, y = hx-30, hy-14+dy
        p.path([('M', x, y-7), ('C', x+5, y-1, x+5, y+5, x, y+5), ('C', x-5, y+5, x-5, y-1, x, y-7)],
               '#8cc7e8', '#4f7d99', .8, a=a)
    # his shock lines at the pop
    a = hit(t, T_POP+.08, .5)
    if a:
        for dx, dy, ex, ey in [(-6, -44, -12, -56), (8, -46, 14, -60), (22, -36, 34, -46)]:
            p.line([(hx+dx, hy+dy), (hx+ex, hy+ey)], '#5a4a36', 1.6, a=a, caps=True)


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
    k = blend(wide, on_him, win(t, T_LIGHT+.25, .5))      # reveal: push in on the jar
    k = blend(k, wide, win(t, W3['start']-.05, .45))
    k = blend(k, on_her, win(t, T_CATCH, .35))             # her one easy twist
    k = blend(k, on_him_tight, win(t, H3['start']-.35, .45))
    k = blend(k, end, win(t, T_END-.6, .5))
    return k


def camera(im, t):
    z, fx, fy = camera_params(t)
    W, H = im.size; s = W/540
    w, h = W/z, H/z
    x0 = clamp(fx*s-w/2, 0, W-w); y0 = clamp(fy*s-h*.55, 0, H-h)
    return im.transform(im.size, Image.Transform.AFFINE, (1/z, 0, x0, 0, 1/z, y0), Image.Resampling.BICUBIC)


@lru_cache(maxsize=2)
def darkness(size):
    W, H = size
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.hypot((xx-W/2)/W, (yy-H/2)/H)
    a = np.empty((H, W, 4), dtype=np.uint8); a[:, :, :3] = (10, 10, 18)
    a[:, :, 3] = np.clip(236+60*v, 0, 255).astype(np.uint8)
    return Image.fromarray(a)


def dim(im, t):
    on = lights(t)
    if on >= 1:
        return im
    d = darkness(im.size)
    if on > 0:
        d = d.copy(); d.putalpha(d.getchannel('A').point(lambda v: round(v*(1-on))))
    im.paste(d, (0, 0), d)
    return im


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
    room.table(p)
    _composite(im, actor_layer(im.size, w, saree=True))
    (jx, jy), ang, lid, lid_at, lid_ang = jar_state(t, h, w)
    jar_shape(p, jx, jy, ang, lid, lid_at, lid_ang)
    # her hand over the jar once she holds it, his hands over it before the toss
    s = h if t < T_TOSS else (w if t >= T_CATCH else None)
    if s is not None:
        for hand in (s['hand'], s['farhand']):
            p.ellipse((hand[0]-6.2, hand[1]-6.2, hand[0]+6.2, hand[1]+6.2), CORE)
    marks(p, t, h, w)
    im = camera(im, t)
    im = dim(im, t); p = StagePainter(im)
    sh = top_shade(im.width); im.paste(sh, (0, 0), sh)
    captions(p, t)
    if antialias > 1:
        im = im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS)
    return im
