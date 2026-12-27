"""Toon couple for @yes.dear.toons (look approved by Vishnu 2026-12-16).

Big round white head with a thick black outline, expressive black eyes and brows,
simple stick arms and legs. Husband: blue shirt, dark trousers, short hair, moustache.
Wife: red saree with gold border, black hair with middle parting and a bun, bindi.

draw(who, state) returns (sprite RGBA, (x, y) paste position) for one frame.
`state` keys: x, foot (screen px), scale, f (+1 faces right, -1 faces left), face, pose,
prop, look, marks (list), talk (0..1 mouth opening), blink (bool), t, sit (bool),
pose_prev/pose_q (blend from previous pose), bob (head offset px).
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter

SS = 2                     # supersampling inside the sprite
INK = (20, 18, 22, 255)
SKIN = (250, 250, 247, 255)
SHIRT, SHIRT_D = (120, 165, 210, 255), (88, 132, 182, 255)
TROUSER = (38, 40, 52, 255)
RED, DRED, GOLD = (196, 32, 52, 255), (150, 20, 40, 255), (236, 182, 60, 255)
SINDOOR = (200, 20, 30, 255)

FACES = {
    #            brows(inner, outer) eyes      mouth         auto marks
    'neutral':  ((0, 0),    'normal', 'small_smile', []),
    'happy':    ((-10, -4), 'happy',  'smile',       []),
    'excited':  ((-18, -12), 'wide',  'open_smile',  ['sparkle']),
    'smug':     ('one_up',  'half',   'smirk',       []),
    'annoyed':  ((8, -4),   'half',   'flat',        []),
    'angry':    ((16, -10), 'normal', 'frown',       ['vein']),
    'nervous':  ((-14, 4),  'normal', 'wobble',      ['sweat']),
    'shocked':  ((-22, -18), 'small', 'o',           []),
    'sad':      ((-14, 6),  'down',   'frown',       []),
    'deadpan':  ((4, 4),    'half',   'flat',        []),
    'sweet':    ((-10, -6), 'happy',  'smile',       ['blush']),
    'thinking': ('one_up',  'up',     'side',        []),
    'guilty':   ((-14, 4),  'away',   'wobble',      ['sweat']),
    'love':     ((-10, -6), 'happy',  'smile',       ['blush', 'hearts']),
}
HAPPY_MOUTHS = {'smile', 'open_smile', 'small_smile', 'smirk'}

# hand targets: (dx, dy) from the shoulder, elbow bend control (dx, dy); x is multiplied by f
# ('head', fx, fy) = relative to the head centre in head radii.  'near' = arm on the partner's side.
POSES = {
    'idle':     dict(near=((62, 232), (86, 118)),  far=((-62, 232), (-86, 118))),
    'hips':     dict(near=((58, 205), (132, 112)), far=((-58, 205), (-132, 112))),
    'point':    dict(near=((205, 30), (112, 40)),  far=((-58, 205), (-132, 112))),
    'crossed':  dict(near=((-30, 118), (70, 150)), far=((30, 108), (-70, 150))),
    'shrug':    dict(near=((128, 70), (122, 160)), far=((-128, 70), (-122, 160))),
    'scratch':  dict(near=((62, 232), (86, 118)),  far=(('head', -1.05, -.42), (-160, -10))),
    'facepalm': dict(near=(('head', .15, .12), (130, 90)), far=((-62, 232), (-86, 118))),
    'phone':    dict(near=((40, 132), (96, 128)),  far=((8, 142), (-64, 116))),
    'hands_up': dict(near=((112, -150), (126, -20)), far=((-112, -150), (-126, -20))),
    'explain':  dict(near=((138, 84), (120, 150)), far=((-96, 112), (-110, 150))),
    'chin':     dict(near=(('head', .3, .95), (96, 130)), far=((4, 150), (-72, 130))),
    'raise':    dict(near=((160, -10), (136, 110)), far=((-58, 205), (-132, 112))),
    'plead':    dict(near=((6, 96), (110, 120)),   far=((-6, 96), (-110, 120))),
    'oops':     dict(near=(('head', .1, .62), (120, 100)), far=((-62, 232), (-86, 118))),
    'call':     dict(near=(('head', .98, .2), (150, 60)), far=((-62, 232), (-86, 118))),   # phone at the ear
    'offer':    dict(near=((150, 60), (110, 130)), far=((-62, 232), (-86, 118))),
}
PROPS = ('phone', 'ladle', 'cup', 'remote', 'paper', 'rose', 'spoon')


def ease(x):
    x = max(0., min(1., x)); return x*x*(3-2*x)


def lerp(a, b, q):
    return a+(b-a)*q


class Pen:
    """Draws in screen units around an anchor; handles scale, facing and supersampling."""
    def __init__(self, size, origin, k):
        self.im = Image.new('RGBA', (size[0]*SS, size[1]*SS)); self.d = ImageDraw.Draw(self.im)
        self.ox, self.oy = origin; self.k = k

    def p(self, x, y):
        return ((x-self.ox)*SS, (y-self.oy)*SS)

    def w(self, v):
        return max(1, int(round(v*self.k*SS)))

    def line(self, pts, fill=INK, width=8, round_caps=True):
        P = [self.p(*q) for q in pts]
        self.d.line(P, fill=fill, width=self.w(width), joint='curve')
        if round_caps:
            r = self.w(width)/2
            for x, y in (P[0], P[-1]):
                self.d.ellipse([x-r, y-r, x+r, y+r], fill=fill)

    def ell(self, cx, cy, rx, ry, fill=None, outline=None, width=0):
        x, y = self.p(cx, cy); rx *= SS; ry *= SS
        self.d.ellipse([x-rx, y-ry, x+rx, y+ry], fill=fill, outline=outline, width=self.w(width) if width else 0)

    def poly(self, pts, fill, outline=INK, width=6):
        self.d.polygon([self.p(*q) for q in pts], fill=fill, outline=outline, width=self.w(width) if outline else 0)

    def chord(self, cx, cy, rx, ry, a0, a1, fill):
        x, y = self.p(cx, cy); rx *= SS; ry *= SS
        self.d.chord([x-rx, y-ry, x+rx, y+ry], a0, a1, fill=fill)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=INK, width=3):
        a = self.p(x0, y0); b = self.p(x1, y1)
        self.d.rounded_rectangle([a[0], a[1], b[0], b[1]], radius=r*SS, fill=fill,
                                 outline=outline, width=self.w(width) if outline else 0)

    def text(self, x, y, s, size, fill):
        from PIL import ImageFont
        from pathlib import Path
        f = ImageFont.truetype(str(Path(__file__).parent/'assets'/'fonts'/'Poppins-Bold.ttf'), int(size*SS))
        self.d.text(self.p(x, y), s, font=f, fill=fill, anchor='mm', stroke_width=int(3*SS), stroke_fill=INK)


def bez(p0, p1, p2, n=20):
    return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0], (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1])
            for t in [i/n for i in range(n+1)]]


# ------------------------------------------------------------------ face
def draw_face(pen, who, cx, cy, r, s):
    k = s['scale']; f = s['f']
    brows, eyes, mouth, _ = FACES.get(s.get('face', 'neutral'), FACES['neutral'])
    look = s.get('look')
    lx, ly = 5*f, 0
    if eyes == 'down' or look == 'down': lx, ly = 2*f, 5
    if eyes == 'up' or look == 'up': lx, ly = 3*f, -6
    if eyes == 'away' or look == 'away': lx, ly = -6*f, 1
    if look == 'camera': lx, ly = 0, 0
    ex = .38*r; ey = cy+(.04 if who == 'husband' else .08)*r
    er = 15*k
    blink = s.get('blink') and eyes not in ('happy',)
    for sx in (-1, 1):
        x = cx+sx*ex
        if blink:
            pen.line(bez((x-er, ey), (x, ey+er*.6), (x+er, ey)), width=5)
        elif eyes == 'happy':
            pen.line(bez((x-er, ey+4*k), (x, ey-er*1.2), (x+er, ey+4*k)), width=6)
        elif eyes == 'half':
            pen.chord(x, ey, er*.85, er, 0, 180, INK)
            pen.line([(x-er*1.05, ey), (x+er*1.05, ey)], width=5)
            pen.ell(x+lx*.6-er*.25, ey+er*.35, er*.22, er*.22, fill=(255, 255, 255, 255))
        elif eyes == 'small':  # shocked: big whites, pin pupils
            pen.ell(x, ey, er*1.25, er*1.4, fill=(255, 255, 255, 255), outline=INK, width=4)
            pen.ell(x, ey, er*.35, er*.4, fill=INK)
        else:
            m = 1.25 if eyes == 'wide' else 1.0
            pen.ell(x+lx*.4, ey+ly*.4, er*.8*m, er*m, fill=INK)
            pen.ell(x+lx*.6-er*.25, ey+ly*.6-er*.4, er*.28*m, er*.28*m, fill=(255, 255, 255, 255))
        if who == 'wife' and not blink and eyes not in ('happy',):  # lashes
            pen.line([(x+sx*er*.7, ey-er*.6), (x+sx*er*1.35, ey-er*1.05)], width=4)
    # brows
    by = ey-34*k
    for sx in (-1, 1):
        x = cx+sx*ex
        if brows == 'one_up':
            up = -16*k if sx == f else 2*k
            a, b = (x-sx*16*k, by+up+4*k), (x+sx*24*k, by+up-2*k)
        else:
            inner, outer = brows
            a, b = (x-sx*18*k, by+inner*k), (x+sx*26*k, by+outer*k)
        pen.line([a, b], width=8)
    # mouth
    my = cy+(.6 if who == 'husband' else .52)*r
    talk = s.get('talk', 0.)
    if who == 'husband':  # moustache
        pen.chord(cx, cy+.28*r+12*k, 32*k, 12*k, 180, 360, INK)
        my = cy+.64*r
    mw = 24*k
    if talk > .08:
        h = (6+30*talk)*k
        if mouth in HAPPY_MOUTHS:
            pen.chord(cx, my-2*k, mw*1.05, h+4*k, 0, 180, (90, 20, 30, 255))
            pen.line([(cx-mw*1.05, my-2*k), (cx+mw*1.05, my-2*k)], width=5)
        else:
            pen.ell(cx, my, mw*.8, h*.6+3*k, fill=(90, 20, 30, 255), outline=INK, width=5)
        if h > 14*k:
            pen.chord(cx, my+h*.35, mw*.5, h*.25, 180, 360, (215, 90, 100, 255))
        return
    if mouth == 'smile' or mouth == 'small_smile':
        d = 12 if mouth == 'smile' else 6
        pen.line(bez((cx-mw, my-2*k), (cx, my+d*k), (cx+mw, my-2*k)), width=6)
    elif mouth == 'open_smile':
        pen.chord(cx, my-4*k, mw*1.1, 22*k, 0, 180, (90, 20, 30, 255))
        pen.line([(cx-mw*1.1, my-4*k), (cx+mw*1.1, my-4*k)], width=6)
    elif mouth == 'frown':
        pen.line(bez((cx-mw, my+6*k), (cx, my-8*k), (cx+mw, my+6*k)), width=6)
    elif mouth == 'flat':
        pen.line([(cx-mw*.8, my), (cx+mw*.8, my)], width=6)
    elif mouth == 'wobble':
        pen.line([(cx-mw+i*mw/4, my+(3 if i % 2 else -3)*k) for i in range(9)], width=5)
    elif mouth == 'o':
        pen.ell(cx, my+2*k, 11*k, 15*k, fill=(90, 20, 30, 255), outline=INK, width=5)
    elif mouth == 'smirk':
        pen.line(bez((cx-mw*.6, my+2*k), (cx+mw*.2, my+4*k), (cx+f*mw*.9, my-8*k)), width=6)
    elif mouth == 'side':
        pen.line([(cx+f*4*k, my), (cx+f*24*k, my-3*k)], width=6)


def draw_marks(pen, cx, cy, r, s):
    k = s['scale']; t = s.get('t', 0.); f = s['f']
    marks = set(s.get('marks') or [])
    marks |= set(FACES.get(s.get('face', 'neutral'), FACES['neutral'])[3])
    marks -= set(s.get('no_marks') or [])
    if 'sweat' in marks:
        sx, sy = cx-f*r*.98, cy-r*.35+(t*28 % 34)*k
        pen.poly([(sx, sy-22*k), (sx-11*k, sy+4*k), (sx+11*k, sy+4*k)], (150, 210, 255, 255), None)
        pen.ell(sx, sy+4*k, 11*k, 10*k, fill=(150, 210, 255, 255), outline=INK, width=3)
    if 'vein' in marks:
        pul = 1+.15*math.sin(t*12)
        vx, vy = cx+f*r*.55, cy-r*.72
        for a in range(4):
            ang = a*math.pi/2+math.pi/4
            x1, y1 = vx+math.cos(ang)*6*k*pul, vy+math.sin(ang)*6*k*pul
            x2, y2 = vx+math.cos(ang)*20*k*pul, vy+math.sin(ang)*20*k*pul
            pen.line(bez((x1, y1), ((x1+x2)/2+math.sin(ang)*5*k, (y1+y2)/2-math.cos(ang)*5*k), (x2, y2), 6),
                     fill=(220, 30, 40, 255), width=6)
    if 'blush' in marks:
        for sx in (-1, 1):
            pen.ell(cx+sx*r*.55, cy+r*.32, 20*k, 9*k, fill=(255, 140, 150, 150))
    if 'tear' in marks:
        ty = cy+.2*r+(t*40 % 50)*k
        pen.ell(cx-f*.38*r, ty, 7*k, 10*k, fill=(150, 210, 255, 255), outline=INK, width=2)
    if 'question' in marks:
        pen.text(cx+f*r*.9, cy-r*1.25+3*math.sin(t*5)*k, '?', 64*k, (255, 255, 255, 255))
    if 'exclaim' in marks:
        pen.text(cx+f*r*.85, cy-r*1.25, '!', 70*k, (255, 230, 90, 255))
    if 'sparkle' in marks:
        for i, (dx, dy) in enumerate(((-1.15, -.9), (1.15, -.8), (1.25, .2))):
            q = .6+.4*math.sin(t*9+i*2)
            x, y, L = cx+dx*r, cy+dy*r, 16*k*q
            pen.poly([(x, y-L), (x+L*.3, y-L*.3), (x+L, y), (x+L*.3, y+L*.3), (x, y+L), (x-L*.3, y+L*.3),
                      (x-L, y), (x-L*.3, y-L*.3)], (255, 230, 120, 255), INK, 2)
    if 'hearts' in marks:
        for i in range(2):
            x = cx+(i*2-1)*r*.9; y = cy-r*1.1-((t*40+i*30) % 60)*k
            hs = 14*k; c = (255, 90, 120, 255)
            pen.ell(x-hs*.5, y-hs*.3, hs*.6, hs*.6, fill=c); pen.ell(x+hs*.5, y-hs*.3, hs*.6, hs*.6, fill=c)
            pen.poly([(x-hs*1.05, y-hs*.1), (x+hs*1.05, y-hs*.1), (x, y+hs*1.1)], c, None)
    if 'zzz' in marks:
        pen.text(cx+f*r*1.0, cy-r*1.2-((t*20) % 20)*k, 'z z', 40*k, (255, 255, 255, 255))


# ------------------------------------------------------------------ props
def draw_prop(pen, prop, hand, s, angle=0.):
    k = s['scale']; f = s['f']; x, y = hand
    if prop == 'phone':
        pen.rrect(x-18*k, y-40*k, x+18*k, y+24*k, 6*k, (25, 25, 30, 255), INK, 3)
        pen.rrect(x-13*k, y-34*k, x+13*k, y+16*k, 3*k, (120, 190, 255, 255), None)
    elif prop == 'remote':
        pen.rrect(x-10*k, y-48*k, x+10*k, y+18*k, 5*k, (40, 40, 46, 255), INK, 3)
        pen.ell(x, y-36*k, 4*k, 4*k, fill=(220, 40, 40, 255))
    elif prop == 'ladle':
        a = math.radians(-20+angle)*f
        tx, ty = x+math.sin(a)*140*k, y-math.cos(a)*140*k
        pen.line([(x, y+30*k), (tx, ty)], fill=(150, 150, 158, 255), width=9)
        pen.ell(tx, ty-10*k, 24*k, 22*k, fill=(178, 178, 186, 255), outline=INK, width=5)
    elif prop == 'spoon':
        pen.line([(x, y+20*k), (x+f*20*k, y-70*k)], fill=(170, 170, 178, 255), width=6)
        pen.ell(x+f*22*k, y-78*k, 9*k, 13*k, fill=(185, 185, 192, 255), outline=INK, width=3)
    elif prop == 'cup':
        pen.rrect(x-20*k, y-34*k, x+20*k, y+8*k, 6*k, (245, 240, 230, 255), INK, 4)
        pen.ell(x+f*24*k, y-14*k, 10*k, 12*k, outline=INK, width=4)
        for i in (-6, 6):
            pen.line(bez((x+i*k, y-44*k), (x+i*k+6*k, y-58*k), (x+i*k, y-72*k), 8), fill=(255, 255, 255, 150), width=3)
    elif prop == 'paper':
        pen.rrect(x-30*k, y-70*k, x+30*k, y+6*k, 3*k, (250, 248, 238, 255), INK, 3)
        for j in range(4):
            pen.line([(x-20*k, y-56*k+j*14*k), (x+18*k, y-56*k+j*14*k)], fill=(120, 120, 130, 255), width=3,
                     round_caps=False)
    elif prop == 'rose':
        pen.line([(x, y+30*k), (x+f*10*k, y-80*k)], fill=(40, 120, 40, 255), width=6)
        pen.ell(x+f*12*k, y-92*k, 16*k, 16*k, fill=(210, 30, 50, 255), outline=INK, width=4)


# ------------------------------------------------------------------ body
def arm_points(name, side, s, sh, head, r):
    f = s['f']; k = s['scale']
    spec = POSES.get(name, POSES['idle'])[side]
    hspec, (bx, by) = spec
    if hspec[0] == 'head':
        hand = (head[0]+f*hspec[1]*r, head[1]+hspec[2]*r)
    else:
        hand = (sh[0]+f*hspec[0]*k, sh[1]+hspec[1]*k)
    bend = (sh[0]+f*bx*k, sh[1]+by*k)
    return hand, bend


def pose_arm(s, side, sh, head, r):
    hand, bend = arm_points(s.get('pose', 'idle'), side, s, sh, head, r)
    q = s.get('pose_q', 1.)
    if q < 1 and s.get('pose_prev'):
        h0, b0 = arm_points(s['pose_prev'], side, s, sh, head, r)
        hand = (lerp(h0[0], hand[0], q), lerp(h0[1], hand[1], q)); bend = (lerp(b0[0], bend[0], q), lerp(b0[1], bend[1], q))
    t = s.get('t', 0.); k = s['scale']
    if s.get('pose') == 'explain' and side == 'near':
        hand = (hand[0]+8*k*math.sin(t*7), hand[1]+14*k*math.sin(t*5))
    if s.get('pose') == 'point' and side == 'near':
        hand = (hand[0]+s['f']*6*k*s.get('talk', 0), hand[1])
    if s.get('pose') == 'raise' and side == 'near' and s.get('face') == 'angry':
        hand = (hand[0]+10*k*math.sin(t*16), hand[1])
    return hand, bend


def limb(pen, a, ctrl, b, width=11):
    pen.line(bez(a, ctrl, b), width=width)


def hand_blob(pen, p, k, r=14):
    pen.ell(p[0], p[1], r*k, r*.85*k, fill=INK)


def draw(who, s):
    k = s['scale']; f = s['f']; x = s['x']; foot = s['foot']; t = s.get('t', 0.)
    sit = s.get('sit', False)
    W, H = int(560*k), int(1400*k)
    origin = (x-W/2, foot-H+60*k)
    pen = Pen((W, H), origin, k)
    breathe = 2.5*k*math.sin(t*2.2+(0 if who == 'husband' else 1.3))
    if who == 'husband':
        hip_y = foot-(300 if not sit else 150)*k; sh_y = hip_y-230*k+breathe; hr = 118*k
    else:
        hip_y = foot-(300 if not sit else 150)*k; sh_y = hip_y-215*k+breathe; hr = 112*k
    sh = (x, sh_y)
    bob = s.get('bob', 0.)
    head = (x+f*4*k+bob*.3*f, sh_y-hr+6*k-bob)
    # shadow
    pen.ell(x, foot+4*k, 100*k, 13*k, fill=(0, 0, 0, 70))
    # legs / skirt
    if who == 'husband':
        for dx in (-30, 30):
            if sit:
                pen.line([(x+dx*.6*k, hip_y), (x+dx*1.3*k, hip_y+20*k), (x+dx*1.3*k, foot-6*k)], fill=TROUSER, width=26)
                fx = x+dx*1.3*k
            else:
                pen.line([(x+dx*.6*k, hip_y), (x+dx*k, foot-6*k)], fill=TROUSER, width=26)
                fx = x+dx*k
            pen.ell(fx+(8 if dx > 0 else -8)*k, foot-4*k, 22*k, 10*k, fill=INK)
    else:
        if sit:
            pen.poly([(x-62*k, hip_y-20*k), (x+62*k, hip_y-20*k), (x+110*k, hip_y+30*k), (x+96*k, foot-8*k),
                      (x-96*k, foot-8*k), (x-110*k, hip_y+30*k)], RED)
        else:
            pen.poly([(x-62*k, hip_y-20*k), (x+62*k, hip_y-20*k), (x+96*k, foot-8*k), (x-96*k, foot-8*k)], RED)
        for i in range(-2, 3):
            pen.line([(x+i*10*k, hip_y+30*k), (x+i*22*k, foot-14*k)], fill=DRED, width=4, round_caps=False)
        pen.line([(x-93*k, foot-26*k), (x+93*k, foot-26*k)], fill=GOLD, width=10, round_caps=False)
        for dx in (-30, 30):
            pen.ell(x+dx*k, foot-3*k, 18*k, 9*k, fill=INK)
    # torso
    if who == 'husband':
        pen.poly([(x-62*k, sh_y+8*k), (x+62*k, sh_y+8*k), (x+74*k, hip_y+18*k), (x-74*k, hip_y+18*k)], SHIRT)
        pen.poly([(x-46*k, sh_y+60*k), (x-18*k, sh_y+60*k), (x-18*k, sh_y+92*k), (x-46*k, sh_y+92*k)], SHIRT, SHIRT_D, 4)
        for j in range(4):
            pen.ell(x, sh_y+(60+50*j)*k, 4*k, 4*k, fill=(240, 240, 236, 255))
        pen.poly([(x-30*k, sh_y+6*k), (x, sh_y+40*k), (x-6*k, sh_y+6*k)], (240, 240, 236, 255), INK, 4)
        pen.poly([(x+30*k, sh_y+6*k), (x, sh_y+40*k), (x+6*k, sh_y+6*k)], (240, 240, 236, 255), INK, 4)
        sw = 58
    else:
        pen.poly([(x-52*k, sh_y+6*k), (x+52*k, sh_y+6*k), (x+60*k, hip_y-12*k), (x-60*k, hip_y-12*k)], RED)
        # pallu over the shoulder away from the partner
        pen.poly([(x+f*58*k, hip_y-14*k), (x+f*20*k, hip_y-14*k), (x-f*50*k, sh_y+4*k), (x-f*20*k, sh_y+2*k)], DRED, INK, 4)
        pen.line([(x+f*58*k, hip_y-14*k), (x-f*20*k, sh_y+2*k)], fill=GOLD, width=8)
        sw = 50
    near_sh = (x+f*sw*k, sh_y+20*k); far_sh = (x-f*sw*k, sh_y+20*k)
    pose = s.get('pose', 'idle')
    over_head = pose in ('scratch', 'facepalm', 'chin', 'oops', 'call') or (s.get('pose_prev') in ('scratch', 'facepalm', 'chin', 'oops', 'call') and s.get('pose_q', 1) < 1)
    nh, nb = pose_arm(s, 'near', near_sh, head, hr)
    fh, fb = pose_arm(s, 'far', far_sh, head, hr)
    crossed = pose == 'crossed'

    def arms():
        limb(pen, far_sh, fb, fh); hand_blob(pen, fh, k)
        limb(pen, near_sh, nb, nh)
        if s.get('prop'):
            draw_prop(pen, s['prop'], nh, s, 25*math.sin(t*16) if pose == 'raise' and s.get('face') == 'angry' else 0)
        hand_blob(pen, nh, k)
        if who == 'wife':
            for i, (hx, hy) in enumerate((nh, fh)):
                pen.ell(hx-f*4*k, hy+18*k, 13*k, 5*k, outline=GOLD, width=4)
    if not over_head:
        arms()
    # head
    if who == 'wife':
        pen.ell(head[0]-f*80*k, head[1]-hr+8*k, 40*k, 38*k, fill=INK)          # bun at the back
        pen.ell(head[0]-f*78*k, head[1]-hr-16*k, 8*k, 8*k, fill=(255, 140, 160, 255))
    pen.ell(head[0], head[1], hr*1.06, hr, fill=SKIN, outline=INK, width=7)
    if who == 'husband':
        pen.chord(head[0], head[1]-hr*.41, hr*.95, hr*.61, 200, 340, INK)
    else:
        pen.chord(head[0], head[1]-hr*.335, hr*1.07, hr*.685, 185, 355, INK)
        pen.line([(head[0], head[1]-hr*1.0), (head[0], head[1]-hr*.62)], fill=SKIN, width=4, round_caps=False)
        pen.line([(head[0], head[1]-hr*.98), (head[0], head[1]-hr*.66)], fill=SINDOOR, width=3, round_caps=False)
        ey = head[1]+.08*hr
        pen.ell(head[0], ey-41*k, 7*k, 7*k, fill=SINDOOR)
        for sx in (-1, 1):
            pen.ell(head[0]+sx*hr*1.02, head[1]+.25*hr+7*k, 7*k, 7*k, fill=GOLD, outline=INK, width=2)
    draw_face(pen, who, head[0], head[1], hr, s)
    draw_marks(pen, head[0], head[1], hr, s)
    if over_head:
        arms()
    im = pen.im.resize((W, H), Image.Resampling.LANCZOS)
    return im, (int(round(origin[0])), int(round(origin[1])))
