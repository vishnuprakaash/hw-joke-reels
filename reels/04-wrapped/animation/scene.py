"""Reel 04: "2026 Wrapped".  Husband (sofa, left, phone) + wife (table, right, writing his Wrapped).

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
H1_CARDS = [c['at'] for c in H1['cards']]
T_FREEZE = W1['end']-.25            # he stops scrolling on "date"
T_SITUP = T_FREEZE+.12
T_PHEW = H2['start']
T_13TH = H2['cards'][-1]['at']
T_PENSTOP = W3['start']+.15
T_LOOKUP = W3['start']-.25           # she looks up as she snaps
T_STIFF = W3['end']-.35
T_SLIP = 1e9                         # (reel 04: he keeps the phone)
T_SWEAT = W3['end']+1.0
T_END = PLAN['ending']['at']
T_CROSS = T_END-.45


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
    stiff = win(t, T_SITUP, .22)*(1-win(t, T_PHEW, .55))
    slump = win(t, T_PHEW, .55)*(1-win(t, T_STIFF, .25))
    stiff2 = win(t, T_STIFF, .25)
    hunch = win(t, H3['start']-.2, .5)
    lean = 14-18*stiff+12*slump-16*stiff2+6*hunch
    lean += .6*math.sin(t*2.3)*(1-stiff)*(1-stiff2)
    nod = 12*(1-stiff)*(1-stiff2)          # relaxed: looking down at phone
    nod -= 6*stiff                          # alert: head up toward wife
    nod += 10*hunch
    # head jerks on each panicked question
    for at in H1_CARDS[1:]:
        nod += 7*pulse(t, at-.05, .28)
    nod -= 8*pulse(t, T_FREEZE, .25)
    shoulder, hd = body(hip, f, lean, nod, 100)
    farshoulder = (shoulder[0]-3, shoulder[1]+2)
    # phone held in front of the chest
    scroll = (1-stiff)*(1-stiff2)
    phone = (shoulder[0]+40, shoulder[1]+40-4*stiff)
    panic = win(t, H1_CARDS[1]-.15, .3)*(1-win(t, H1['end']+.2, .45))
    phone = point(phone, (shoulder[0]+48, shoulder[1]-8), panic)
    hand = (phone[0]-2, phone[1]+12)
    farhand = (phone[0]+4+3*math.sin(t*9)*scroll*(t < T_FREEZE or t > T_13TH), phone[1]+2)
    clutch = (hd[0]-20, hd[1]-24)
    farhand = point(farhand, clutch, panic)
    phone_angle = mix(-8, 4, panic)
    # phone slips: falls to the cushion, hand stays frozen open
    slip = clamp((t-T_SLIP)/.42)
    phone_rot = phone_angle
    if t > T_SLIP:
        g = slip*slip
        land = (170., 682.)
        phone = (mix(phone[0], land[0], slip), mix(phone[1], land[1], g))
        phone_rot = mix(phone_angle, 82, slip)
        farhand = point(farhand, (farhand[0]-4, farhand[1]+6), slip)
    elbow = ik(shoulder, hand, UPPER, FORE, 1)
    farelbow = ik(farshoulder, farhand, UPPER, FORE, 1 if panic < .5 else -1)
    return dict(f=f, hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=hd,
                neck=point(hd, shoulder, .73), hand=hand, elbow=elbow, farhand=farhand,
                farelbow=farelbow, knee=(178, 694), foot=(184, 778), farknee=(170, 690),
                farfoot=(174, 776), phone=phone, phone_angle=phone_rot, slip=slip,
                tilt=mix(3, -2, stiff), r=33.5)


def wife(t):
    f = -1; hip = (440., 707.)
    look = win(t, T_LOOKUP, .7)
    # glance at him briefly when telling him to relax
    glance = win(t, W2['start']+.1, .35)*(1-win(t, W2['end']-.1, .4))
    cross = win(t, T_CROSS, .5)
    lean = -12+8*look+5*glance+4*cross
    nod = 22-22*glance
    nod = mix(nod, -4, look)
    nod -= 3*pulse(t, T_END+.1, .35)
    shoulder, hd = body(hip, f, lean, nod, 94, 42)
    farshoulder = (shoulder[0]+3, shoulder[1]+2)
    writing = (1-win(t, T_PENSTOP, .2))*(t < W2['start'] or t > W2['end']-.1) \
        + (W2['start'] <= t <= W2['end']-.1)*0
    wig = writing*(2.4*math.sin(t*15)+1.2*math.sin(t*7.3))
    pen_hand = (362+wig, 622+.8*math.sin(t*15)*writing)
    # taps the form twice on "filling a form"
    tap_at = W2['cards'][0]['at']+.9
    pen_hand = (pen_hand[0], pen_hand[1]-6*pulse(t, tap_at, .18)-6*pulse(t, tap_at+.26, .18))
    # pen goes down on the table, hand rests
    down = win(t, T_LOOKUP+.35, .3)
    pen_hand = point(pen_hand, (356, 626), down)
    farhand = (388, 626)
    # arms cross at the end
    hand = point(pen_hand, (shoulder[0]-14, shoulder[1]+32), cross)
    farhand = point(farhand, (shoulder[0]-20, shoulder[1]+26), cross)
    elbow = ik(shoulder, hand, UPPER-4, FORE-4, -1)
    farelbow = ik(farshoulder, farhand, UPPER-4, FORE-4, -1)
    pen_on_table = down > .98 and cross > .02 or down >= 1 and t > T_LOOKUP+.65
    return dict(f=f, hip=hip, shoulder=shoulder, farshoulder=farshoulder, head=hd,
                neck=point(hd, shoulder, .73), hand=hand, elbow=elbow, farhand=farhand,
                farelbow=farelbow, knee=(382, 707), foot=(378, 792), farknee=(392, 703),
                farfoot=(390, 790), pen_hand=pen_hand, pen_down=down, cross=cross,
                pen_on_table=pen_on_table, tilt=mix(-3, 2, look), r=31.5)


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


def phone(p, s):
    x, y = s['phone']; q = math.radians(s['phone_angle'])
    def pt(a, b):
        return (x+a*math.cos(q)-b*math.sin(q), y+a*math.sin(q)+b*math.cos(q))
    p.poly([pt(-5, -14), pt(5, -14), pt(5, 14), pt(-5, 14)], '#202c32', '#141a1d', 1)
    p.poly([pt(-5.5, -12), pt(-4.5, -12), pt(-4.5, 12), pt(-5.5, 12)], '#9fc3cf', a=.7)
    if s['slip'] < .05:
        p.glow(x-6, y-4, 16, '#bfe0ff', .25)


def paper_and_pen(p, w):
    p.poly([(324, 627), (378, 624), (384, 636), (322, 640)], '#f7f1df', '#8a7a62', .8)
    for i in range(3):
        y = 629+i*3
        p.line([(330, y), (370-i*6, y-1)], '#a9a08c', .6, a=.8)
    hx, hy = w['pen_hand']
    if w['pen_on_table']:
        p.line([(336, 633), (352, 631)], '#2f4f7a', 1.8, caps=True)
    else:
        if w['cross'] > .05:
            return
        p.line([(hx, hy+2), (hx-7, hy+8)], '#2f4f7a', 1.8, caps=True)
        p.line([(hx, hy+2), (hx+9, hy-8)], '#2f4f7a', 1.8, caps=True)


def wall_clock(p, t):
    for angle, length, width in [((19+t/3)*30, 10, 1.7), (t*6*8, 14, 1.0)]:
        r = math.radians(angle)
        p.line([(131, 343), (131+length*math.sin(r), 343-length*math.cos(r))], '#3b372e', width, caps=True)


def marks(p, t, h, w):
    """Comic reaction marks: '?' pops, sweat, exhale puff, freeze lines."""
    hx, hy = h['head']
    # freeze: two short shock lines
    a = hit(t, T_FREEZE, .45)
    if a:
        for dx, dy, ex, ey in [(-6, -44, -12, -56), (8, -46, 14, -60), (22, -36, 34, -46)]:
            p.line([(hx+dx, hy+dy), (hx+ex, hy+ey)], '#5a4a36', 1.6, a=a, caps=True)
    # questions
    for i, at in enumerate(H1_CARDS[1:]):
        a = hit(t, at, (H1['end']+.3)-at if i == 2 else .9)
        if a:
            ch = '?!' if i == 2 else '?'
            size = round((58+8*i)*p.scale*p.zoom)
            spr = text_sprite(((ch, '#f2c35e'),), max(6, size), True)
            x, y = p.p((hx+40+16*i, hy-52-6*i+mix(6, 0, ease((t-at)/.15))))
            spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*a)))
            p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)
    # exhale puff on "Phew"
    a = hit(t, T_PHEW+.1, .8)
    if a:
        drift = 10*ease((t-T_PHEW)/.8)
        for k in range(3):
            p.path([('M', hx+26+drift+k*6, hy+6+k*4), ('Q', hx+34+drift+k*7, hy-2+k*4, hx+42+drift+k*8, hy+4+k*4)],
                   stroke='#f3eee0', width=1.5, a=.8*a)
    # sweat drop after the birthday question
    if t > T_SWEAT:
        a = ease((t-T_SWEAT)/.2)
        dy = 10*ease((t-T_SWEAT)/1.6)
        x, y = hx-30, hy-14+dy
        p.path([('M', x, y-7), ('C', x+5, y-1, x+5, y+5, x, y+5), ('C', x-5, y+5, x-5, y-1, x, y-7)],
               '#8cc7e8', '#4f7d99', .8, a=a)
    # tiny tension lines while he is stuck
    a = hit(t, T_SLIP, .4)
    if a:
        x, y = h['phone']
        for s_ in (-1, 1):
            p.line([(x+s_*10, y-8), (x+s_*15, y-13)], '#5a4a36', 1.3, a=a, caps=True)
    # wife: small "!" free look-up beat line
    a = hit(t, T_LOOKUP+.05, .5)
    if a:
        wx, wy = w['head']
        for dx, dy, ex, ey in [(-30, -30, -40, -40), (-36, -14, -50, -16)]:
            p.line([(wx+dx, wy+dy), (wx+ex, wy+ey)], '#5a4a36', 1.5, a=a, caps=True)


# ---------------------------------------------------------------- camera
def camera_params(t):
    """Zoom and focus (logical coords)."""
    keys = []
    wide = (1.17, 264., 600.)
    on_him = (1.42, 140., 600.)
    on_him_tight = (1.62, 130., 590.)
    end = (1.2, 272., 615.)
    k = wide
    # punch in on the panic, back out for her answer
    def blend(a, b, q):
        return tuple(mix(x, y, q) for x, y in zip(a, b))
    k = blend(k, on_him, win(t, H1_CARDS[1]-.1, .35))
    k = blend(k, wide, win(t, W2['start']-.15, .45))
    # slow push on him during the silent beat
    k = blend(k, on_him_tight, ease((t-(W3['end']+.1))/(H3['end']-W3['end'])))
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
    wall_clock(p, t)
    _composite(im, actor_layer(im.size, h))
    room.sofa_arm(p)
    phone(p, h)
    room.table(p)
    _composite(im, actor_layer(im.size, w, saree=True))
    paper_and_pen(p, w)
    marks(p, t, h, w)
    im = camera(im, t); p = StagePainter(im)
    sh = top_shade(im.width); im.paste(sh, (0, 0), sh)
    captions(p, t)
    if antialias > 1:
        im = im.resize((width, round(width*16/9)), Image.Resampling.LANCZOS)
    return im
