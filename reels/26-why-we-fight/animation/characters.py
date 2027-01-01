"""Toon couple for @yes.dear.toons (look approved by Vishnu 2026-12-16).

Big round white head with a thick black outline, expressive black eyes and brows,
simple stick arms and legs. Husband: blue shirt, dark trousers, short hair, moustache.
Wife: red saree with gold border, black hair with middle parting and a bun, bindi.

draw(who, state) returns (sprite RGBA, (x, y) paste position) for one frame.
`state` keys: x, foot (screen px), scale, f (+1 faces right, -1 faces left), face, pose,
prop, look, marks (list), talk (0..1 mouth opening), blink (bool), t, sit (bool),
rig (joint values for this moment from skeleton.py; without it the pose is drawn at rest).
The poses themselves live in skeleton.py.
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
import skeleton as K
from skeleton import POSES

SS = 2                     # supersampling inside the sprite
INK = (20, 18, 22, 255)
RIM = (226, 220, 208, 255)   # thin light edge behind arms and legs, so black limbs read on dark furniture
EDGE = 2.5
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

PROPS = ('phone', 'ladle', 'cup', 'remote', 'paper', 'blank', 'cash', 'rose', 'spoon', 'laddu')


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
    turn = s.get('turn', 0.)*f            # head turn in radians, + = to the right of the screen
    side = lambda sx: cx+1.06*r*math.sin(turn+sx*.367)   # features sit on a round head
    mid = cx+1.06*r*math.sin(turn)
    ey = cy+(.04 if who == 'husband' else .08)*r
    er = 15*k
    blink = s.get('blink') and eyes not in ('happy',)
    for sx in (-1, 1):
        x = side(sx)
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
        x = side(sx)
        if brows == 'one_up':
            up = -16*k if sx == f else 2*k
            a, b = (x-sx*16*k, by+up+4*k), (x+sx*24*k, by+up-2*k)
        else:
            inner, outer = brows
            a, b = (x-sx*18*k, by+inner*k), (x+sx*26*k, by+outer*k)
        pen.line([a, b], width=8)
    # mouth
    cx = mid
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
    turn = s.get('turn', 0.)*f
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
            pen.ell(cx+1.06*r*math.sin(turn+sx*.55), cy+r*.32, 20*k, 9*k, fill=(255, 140, 150, 150))
    if 'tear' in marks:
        ty = cy+.2*r+(t*40 % 50)*k
        pen.ell(cx+1.06*r*math.sin(turn-f*.367), ty, 7*k, 10*k, fill=(150, 210, 255, 255), outline=INK, width=2)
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
    elif prop == 'blank':      # a sheet with nothing written on it
        pen.rrect(x-36*k, y-88*k, x+36*k, y+6*k, 3*k, (252, 251, 245, 255), INK, 3)
    elif prop == 'cash':       # a small fan of notes
        for a in (-24, 0, 24):
            r = math.radians(a); ux, uy = math.sin(r), -math.cos(r); vx, vy = -uy, ux
            q = lambda u, v: (x+(ux*u+vx*v)*k, y+(uy*u+vy*v)*k)
            pen.poly([q(0, -19), q(92, -19), q(92, 19), q(0, 19)], (150, 190, 140, 255), INK, 4)
            c = q(58, 0); pen.ell(c[0], c[1], 10*k, 10*k, fill=(214, 232, 200, 255), outline=(70, 110, 70, 255), width=3)
    elif prop == 'laddu':      # round orange sweet
        pen.ell(x, y-34*k, 36*k, 36*k, fill=(240, 160, 40, 255), outline=INK, width=5)
        for a, b in ((-14, -44), (4, -54), (-20, -24), (2, -30), (12, -14), (-6, -12)):
            pen.ell(x+a*k, y+b*k, 5*k, 5*k, fill=(200, 105, 20, 255), outline=(200, 105, 20, 255), width=1)
    elif prop == 'rose':
        pen.line([(x, y+30*k), (x+f*10*k, y-80*k)], fill=(40, 120, 40, 255), width=6)
        pen.ell(x+f*12*k, y-92*k, 16*k, 16*k, fill=(210, 30, 50, 255), outline=INK, width=4)


# ------------------------------------------------------------------ body
def hand_shape(pen, p, elbow, shape, k, f, ink=INK, grow=0):
    """Small ink hand at the end of the forearm: relaxed, open, point or fist."""
    dx, dy = p[0]-elbow[0], p[1]-elbow[1]; n = math.hypot(dx, dy) or 1.
    a = math.atan2(dy, dx); at = lambda ang, d: (p[0]+math.cos(a+ang)*d*k, p[1]+math.sin(a+ang)*d*k)
    if shape == 'open':
        for ang, d in ((-.75, 27), (-.27, 33), (.2, 33), (.68, 28)):
            pen.line([p, at(ang, d)], fill=ink, width=7+2*grow)
        pen.line([p, at(-1.55 if dx*f > 0 else 1.55, 23)], fill=ink, width=7+2*grow)
        pen.ell(p[0], p[1], (14+grow)*k, (13+grow)*k, fill=ink)
    elif shape == 'point':
        pen.line([p, at(0, 42)], fill=ink, width=8+2*grow)
        pen.line([p, at(-1.3 if dx*f > 0 else 1.3, 20)], fill=ink, width=7+2*grow)
        pen.ell(p[0], p[1], (14+grow)*k, (13+grow)*k, fill=ink)
    elif shape == 'fist':
        pen.ell(p[0], p[1], (15+grow)*k, (14+grow)*k, fill=ink)
    else:
        pen.line([p, at(.12, 17)], fill=ink, width=14+2*grow); pen.ell(p[0], p[1], (12+grow)*k, (12+grow)*k, fill=ink)


def soft_joint(a, j, b, cut=.22):
    """Bone chain a-j-b with the joint slightly rounded."""
    p = (lerp(j[0], a[0], cut), lerp(j[1], a[1], cut)); q = (lerp(j[0], b[0], cut), lerp(j[1], b[1], cut))
    return [a]+bez(p, j, q, 8)+[b]


def shoe(pen, ankle, k, toe, heel, ink=INK, grow=0):
    """toe: -1..1 direction the foot points; heel: 0 flat .. 1 on the toes."""
    x, y = ankle; tx = x+toe*24*k; hx = x-toe*7*k
    pen.line([(hx, y-heel*13*k), (tx, y+heel*5*k)], fill=ink, width=19+2*grow)


def draw(who, s):
    k = s['scale']; f = s['f']; x = s['x']; foot = s['foot']; t = s.get('t', 0.)
    sit = s.get('sit', False); man = who == 'husband'
    r = s.get('rig') or K.Track([(0., s)]).rig(9.)
    W, H = int(900*k), int(1400*k)
    origin = (round(x-W/2), round(foot-H+60*k))
    pen = Pen((W, H), origin, k)
    breathe = 2.5*k*math.sin(t*2.2+(0 if man else 1.3))
    hr = (118 if man else 112)*k; spine = (230 if man else 215)*k
    air = r.get('air', 0.)*k; walk = r.get('walk', 0.); wdir = r.get('walk_dir', 1)*f
    ground = foot; foot -= air
    # pelvis, then the spine leaning from it
    hip = (x+f*r['px']*k*(0 if sit else 1), foot-(150 if sit else 300)*k+r['py']*k*(.3 if sit else 1))
    lean = math.radians(r['lean'])
    chest = (hip[0]+f*math.sin(lean)*spine, hip[1]-math.cos(lean)*spine-r['rise']*k*.35+breathe)
    bend = (hip[0]+f*math.sin(lean*.45)*spine*.5, hip[1]-spine*.5)     # belly stays behind: a curved back
    tilt = math.radians(r['tilt'])*f; yaw = r['yaw']; narrow = 1-.2*abs(max(-1., min(1., yaw)))
    side_shift = f*yaw*16*k

    def body(u, v):
        """Torso point: u = units sideways, v = 0 at the shoulders .. 1 at the hips."""
        q = 1-v; cx = (1-q)**2*hip[0]+2*q*(1-q)*bend[0]+q*q*chest[0]; cy = (1-q)**2*hip[1]+2*q*(1-q)*bend[1]+q*q*chest[1]
        ang = tilt*q+f*lean*(.4+.6*q)
        return (cx+u*k*narrow*math.cos(ang), cy+u*k*narrow*math.sin(ang))

    neck = body(0, 0)
    rest_head = (chest[0]+f*4*k, chest[1]-hr+6*k)
    # the head leads the lean a little and hangs forward/down with hx, hy
    head = (neck[0]+f*(4+r['hx'])*k+f*math.sin(lean*.8+math.radians(r['htilt'])*.55)*hr*.9,
            neck[1]-hr*(.9*math.cos(lean*.8)+.1)+(6+r['hy']+r['rise']*.25)*k)
    # shadow stays on the floor
    sq = 1-.35*min(1., air/(60*k) if air else 0.)
    pen.ell(hip[0]*.6+x*.4, ground+4*k, 100*k*sq, 13*k*sq, fill=(0, 0, 0, 70))
    # arms: angles from the rig, then hands pinned to the head / hips are corrected and the elbow re-solved
    arms = []; sw = 58 if man else 50
    for side, a, b, m, shape in (('far', r['f1'], r['f2'], -1, r['hands'][1]), ('near', r['n1'], r['n2'], 1, r['hands'][0])):
        sh = body(m*f*sw, .09); sh = (sh[0], sh[1]-r['rise']*k*.65)
        up, fore = r[side[0]+'_up'], r[side[0]+'_fore']; e, h = K.arm_joints(a, b, up, fore, side)
        hw, pw = r[side[0]+'_head'], r[side[0]+'_hip']
        rest_sh = (chest[0]+m*f*sw*k, chest[1]+20*k)
        dx, dy = pw*((hip[0]-sh[0])+m*f*sw*k), pw*((hip[1]-sh[1])-(spine-20*k))
        if abs(dx)+abs(dy) > .5: e, h = K.solve(h[0]+f*dx/k, h[1]+dy/k, up, fore, e)
        dx = f*hw*((head[0]-sh[0])-(rest_head[0]-rest_sh[0]))/k; dy = hw*((head[1]-sh[1])-(rest_head[1]-rest_sh[1]))/k
        e = (e[0]+dx*.4, e[1]+dy*.4); h = (h[0]+dx, h[1]+dy)
        E = (sh[0]+f*e[0]*k, sh[1]+e[1]*k); P = (sh[0]+f*h[0]*k, sh[1]+h[1]*k)
        arms.append((side, sh, E, P, shape, hw))

    for side, sh, e, h, shape, _ in arms:
        pen.line(soft_joint(sh, e, h), fill=RIM, width=11+2*EDGE)
        hand_shape(pen, h, e, 'fist' if side == 'near' and s.get('prop') else shape, k, f, RIM, EDGE)
    # feet: near = partner side
    feet = [(x+f*r[c]*k, foot-6*k-r[c+'_up']*k, r.get(c+'_heel', 0.), 1 if c == 'foot_n' else -1) for c in ('foot_f', 'foot_n')]
    if man:
        legs = []
        for fx, fy, heel, side in feet:
            sx = side*f; h0 = (hip[0]+sx*18*k, hip[1])
            if sit:
                fx = x+sx*39*k; fy = foot-6*k; path = [h0, (fx, hip[1]+20*k), (fx, fy)]
            else:
                ankle = (fx, fy-heel*10*k); dx, dy = ankle[0]-h0[0], ankle[1]-h0[1]; d = math.hypot(dx, dy) or 1.
                L = (K.THIGH+K.SHIN)*k; out = math.sqrt(max(0., (L/2)**2-(d/2)**2))
                way = lerp(sx*.4, wdir, walk)       # knees go outwards standing, forwards walking
                knee = (h0[0]+dx/2+out*way*dy/d, h0[1]+dy/2-out*way*dx/d); path = soft_joint(h0, knee, ankle, .3)
            legs.append((path, ((fx, fy+(2-8*heel)*k), k, lerp(sx*.55, wdir, walk), heel)))
        for path, sh in legs:
            pen.line(path, fill=RIM, width=26+2*EDGE); shoe(pen, *sh, ink=RIM, grow=EDGE)
        for path, sh in legs:
            pen.line(path, fill=TROUSER, width=26); shoe(pen, *sh)
    else:
        xs = sorted(q[0] for q in feet); spread = 66*k
        lag = -wdir*walk*10*k                          # the hem trails behind
        flare = 6*k*walk*math.sin(t*9)
        hl, hrx = min(xs[0]-spread*.8, x-84*k)-12*k*(1-walk)+lag+flare, max(xs[1]+spread*.8, x+84*k)+12*k*(1-walk)+lag+flare
        hem = foot-8*k; top = hip[1]-20*k
        for fx, fy, heel, side in feet:
            shoe(pen, (fx, fy+3*k), k*.8, lerp(side*f*.4, wdir, walk), heel)
        front = max(q[0]*wdir for q in feet)*wdir if walk else x
        knee = walk*.5*(front-x)                       # the forward knee pushes the cloth
        l, rr = hip[0]-62*k*narrow, hip[0]+62*k*narrow
        kl, kr = lerp(l, hl, .5)+min(0., knee), lerp(rr, hrx, .5)+max(0., knee)
        if sit:
            pen.poly([(l, top), (rr, top), (x+110*k, hip[1]+30*k), (x+96*k, hem), (x-96*k, hem), (x-110*k, hip[1]+30*k)], RED)
            hl, hrx = x-96*k, x+96*k
        else:
            pen.poly([(l, top)]+[(rr, top)]+bez((rr, top), (kr, (top+hem)/2), (hrx, hem), 10)[1:]
                     + bez((hl, hem), (kl, (top+hem)/2), (l, top), 10)[:-1], RED)
        c0, c1 = hip[0], (hl+hrx)/2
        for i in range(-2, 3):
            pen.line(bez((c0+i*10*k, hip[1]+30*k), ((c0+c1)/2+i*16*k+knee*.5, (hip[1]+hem)/2), (c1+i*22*k*(hrx-hl)/(192*k), hem-6*k), 8),
                     fill=DRED, width=4, round_caps=False)
        pen.line([(hl+3*k, hem-18*k), (hrx-3*k, hem-18*k)], fill=GOLD, width=10, round_caps=False)
    # torso
    down = [i/6 for i in range(7)]
    if man:
        edge = lambda sgn: [body(sgn*lerp(62, 74, v)/(narrow if v > .9 else 1), v+(.078 if v == 1 else 0)) for v in down]
        pen.poly(edge(-1)+edge(1)[::-1], SHIRT)
        u0 = side_shift/k
        pen.poly([body(u0*.7+u, v) for u, v in ((-46, .26), (-18, .26), (-18, .4), (-46, .4))], SHIRT, SHIRT_D, 4)
        for j in range(4):
            c = body(u0, .26+.217*j); pen.ell(c[0], c[1], 4*k, 4*k, fill=(240, 240, 236, 255))
        for sgn in (-1, 1):
            pen.poly([body(u0*.5+sgn*30, .026), body(u0, .174), body(u0*.5+sgn*6, .026)], (240, 240, 236, 255), INK, 4)
    else:
        edge = lambda sgn: [body(sgn*lerp(52, 60, v), .03+v*.915) for v in down]
        pen.poly(edge(-1)+edge(1)[::-1], RED)
        # pallu over the shoulder away from the partner
        pen.poly([body(f*58, .935), body(f*20, .935), body(-f*50, .02), body(-f*20, .01)], DRED, INK, 4)
        pen.line([body(f*58, .935), body(-f*20, .01)], fill=GOLD, width=8)
    def draw_arm(arm):
        side, sh, e, h, shape, _ = arm
        pen.line(soft_joint(sh, e, h), width=11)
        if side == 'near' and s.get('prop'):
            draw_prop(pen, s['prop'], h, s, 25*math.sin(t*16) if s.get('pose') == 'raise' and s.get('face') == 'angry' else 0)
            shape = 'fist'
        hand_shape(pen, h, e, shape, k, f)
        if not man:
            c = (lerp(h[0], e[0], .16), lerp(h[1], e[1], .16)); d = math.hypot(h[0]-e[0], h[1]-e[1]) or 1.
            nx, ny = -(h[1]-e[1])/d*11*k, (h[0]-e[0])/d*11*k
            pen.line([(c[0]-nx, c[1]-ny), (c[0]+nx, c[1]+ny)], fill=GOLD, width=6)      # bangle
    for arm in arms:
        if arm[5] < .35: draw_arm(arm)
    # head on its own layer so it can tilt
    R = 2.1*hr; hp = Pen((int(2*R), int(2*R)), (head[0]-R, head[1]-R), k); s = dict(s, turn=max(-1., min(1., yaw))*.62)
    draw_head(hp, who, head, hr, s, yaw)
    ang = f*(r['htilt']+r['lean']*.35)
    him = hp.im.rotate(-ang, Image.Resampling.BICUBIC) if abs(ang) > .15 else hp.im
    paste_over(pen.im, him, (round((head[0]-R-origin[0])*SS), round((head[1]-R-origin[1])*SS)))
    for arm in arms:
        if arm[5] >= .35: draw_arm(arm)
    im = pen.im.resize((W, H), Image.Resampling.LANCZOS)
    return im, origin


def paste_over(im, top, at):
    x, y = at; cx, cy = max(0, -x), max(0, -y)
    im.alpha_composite(top, (max(0, x), max(0, y)), (cx, cy, min(top.width, im.width-x), min(top.height, im.height-y)))


def draw_head(pen, who, head, hr, s, yaw):
    k = s['scale']; f = s['f']; turn = s['turn']*f; shift = 1.0*hr*math.sin(turn)
    if who == 'wife':   # bun at the back: it swings round when she turns away
        b = -f*max(-1., min(1., (yaw+.1)/.15))
        pen.ell(head[0]+b*80*k, head[1]-hr+8*k, 40*k, 38*k, fill=INK)
        pen.ell(head[0]+b*78*k, head[1]-hr-16*k, 8*k, 8*k, fill=(255, 140, 160, 255))
    pen.ell(head[0], head[1], hr*1.06, hr, fill=SKIN, outline=INK, width=7)
    if who == 'husband':
        pen.chord(head[0], head[1]-hr*.41, hr*.95, hr*.61, 200, 340, INK)
    else:
        pen.chord(head[0], head[1]-hr*.335, hr*1.07, hr*.685, 185, 355, INK)
        part = [(head[0]+shift*.55, head[1]-hr*.985), (head[0]+shift*.9, head[1]-hr*.63)]
        pen.line(part, fill=SKIN, width=4, round_caps=False); pen.line(part, fill=SINDOOR, width=3, round_caps=False)
        ey = head[1]+.08*hr
        pen.ell(head[0]+1.06*hr*math.sin(turn), ey-41*k, 7*k, 7*k, fill=SINDOOR)
        for sx in (-1, 1):
            if sx*turn < .32:      # the ear on the far side goes out of view
                pen.ell(head[0]+sx*hr*1.02+(shift*.35 if sx*turn < 0 else 0), head[1]+.25*hr+7*k, 7*k, 7*k, fill=GOLD,
                        outline=INK, width=2)
    draw_face(pen, who, head[0], head[1], hr, s)
    draw_marks(pen, head[0], head[1], hr, s)
