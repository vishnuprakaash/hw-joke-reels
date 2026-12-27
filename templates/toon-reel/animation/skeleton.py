"""Jointed skeleton, pose library and motion for the toon couple.

A pose is a set of joint values (hips, spine, head, two-bone arms, feet). Moving between poses is a sum of
damped-spring steps on the joint angles, so hands travel in arcs, overshoot a little and settle, the head and
forearms trail the body, and a change that interrupts another one never jumps. Every value depends only on the
time t, so frames can be rendered in any order (render_parallel.py relies on this).

Directions: "near" is the arm/foot on the partner's side. +x is towards the partner, +y is down.
Units are character units (multiply by the character's scale to get pixels).
"""
import math
import numpy as np

UPPER, FORE = 120., 116.        # arm bones
THIGH, SHIN = 147.5, 147.5      # leg bones
HEAD_REST = {'near': (-54., -132.), 'far': (54., -132.)}   # head centre seen from each shoulder
HEAD_R = 115.

CHANNELS = ('lean', 'px', 'py', 'tilt', 'rise', 'htilt', 'hx', 'hy', 'yaw', 'foot_n', 'foot_f',
            'n1', 'n2', 'f1', 'f2', 'n_up', 'n_fore', 'f_up', 'f_fore', 'n_head', 'f_head', 'n_hip', 'f_hip')
IX = {c: i for i, c in enumerate(CHANNELS)}
REST = dict(yaw=.2, foot_n=30., foot_f=-30.)
#            speed, damping, delay (s): hips lead, then spine, upper arm, forearm, head
SPRING = {c: (10.5, .62, .02) for c in CHANNELS}
SPRING.update({c: (11., .8, 0.) for c in ('lean', 'px', 'py', 'tilt')})
SPRING.update({c: (12., .7, .05) for c in ('htilt', 'hx', 'hy', 'yaw')})
SPRING.update({c: (10.5, .6, .055) for c in ('n2', 'f2')})
SPRING.update({c: (12., 1., .03) for c in ('foot_n', 'foot_f', 'n_up', 'n_fore', 'f_up', 'f_fore', 'n_head', 'f_head', 'n_hip',
                                         'f_hip')})

DOWN_N, DOWN_F = ((36, 222), (70, 118)), ((-36, 222), (-70, 118))
HIP_N, HIP_F = ((18, 166), (132, 100)), ((-18, 166), (-132, 100))

# near / far: (hand, elbow hint) from that shoulder; a hand given as ('head', fx, fy) is in head radii from the
# head centre. bent='near far' (or one of them) puts that elbow exactly at the hint, so the arm can point at the
# camera and look shorter (hand to the face, phone in front of the chest). hands: relaxed, open, point, fist (near, far). `on` pins hands to the head or hips as the body moves.
# The rest are body joints: lean (deg, + towards the partner), px/py (hips sideways / down, bends the knees),
# tilt (deg, near shoulder lower), rise (shoulders up), htilt (deg, head towards the partner), hx/hy (head shift),
# yaw (0 = to camera, 1 = side-on to the partner, negative = turned away), foot_n / foot_f.
POSES = {
    'idle':     dict(near=DOWN_N, far=DOWN_F, px=-5, tilt=1.5, htilt=1),
    'hips':     dict(near=HIP_N, far=HIP_F, px=-12, tilt=4, htilt=3, lean=-2, foot_n=46, foot_f=-34, on='hip hip'),
    'point':    dict(near=((214, 14), (112, 50)), far=HIP_F, lean=8, px=8, tilt=-3, htilt=3, yaw=.5, foot_n=60,
                     foot_f=-40, hands=('point', 'relaxed'), on='- hip'),
    'crossed':  dict(near=((-52, 112), (66, 132)), far=((56, 92), (-66, 128)), lean=-4, px=-10, rise=4, htilt=-3,
                     foot_n=42, foot_f=-30, hands=('fist', 'fist')),
    'shrug':    dict(near=((122, 62), (92, 150)), far=((-122, 62), (-92, 150)), rise=20, htilt=9, py=3,
                     hands=('open', 'open')),
    'scratch':  dict(near=DOWN_N, far=(('head', -1.0, -.42), (-150, -20)), lean=-3, htilt=8, px=-8,
                     hands=('relaxed', 'relaxed'), on='- head'),
    'facepalm': dict(near=(('head', .2, -.02), (50, -16)), far=((-24, 150), (-90, 110)), bent='near', lean=5, htilt=8, hy=12, py=4,
                     hands=('open', 'relaxed'), on='head -'),
    'phone':    dict(near=((66, 34), (44, 110)), far=((-10, 150), (-90, 110)), bent='near', lean=3, hy=8, htilt=3,
                     hands=('fist', 'relaxed')),
    'hands_up': dict(near=((104, -178), (110, -40)), far=((-104, -178), (-110, -40)), rise=10, lean=-3,
                     foot_n=48, foot_f=-48, hands=('open', 'open')),
    'explain':  dict(near=((132, 62), (90, 140)), far=((-112, 92), (-86, 140)), lean=4, px=5, yaw=.35, htilt=2,
                     hands=('open', 'open')),
    'chin':     dict(near=(('head', .3, .9), (44, 84)), bent='near', far=((52, 128), (-60, 128)), lean=-2, px=-8, htilt=-6,
                     hands=('fist', 'relaxed'), on='head -'),
    'raise':    dict(near=((132, -48), (118, 60)), far=HIP_F, lean=3, tilt=-6, px=-4, htilt=3, foot_n=44,
                     hands=('fist', 'relaxed'), on='- hip'),
    'plead':    dict(near=((-44, 82), (86, 124)), far=((44, 82), (-86, 124)), lean=9, py=16, hy=4, htilt=7, yaw=.45,
                     hands=('open', 'open')),
    'oops':     dict(near=(('head', .12, .66), (62, 54)), bent='near', far=((-30, 214), (-70, 118)), lean=-6, px=-6, rise=8,
                     htilt=-4, hands=('open', 'open'), on='head -'),
    'offer':    dict(near=((166, 56), (110, 130)), far=DOWN_F, lean=6, px=6, yaw=.4, htilt=4, foot_n=48,
                     hands=('fist', 'relaxed')),
    'call':     dict(near=(('head', .92, .22), (98, 34)), far=DOWN_F, bent='near', px=-6, htilt=5, hands=('fist', 'relaxed'),
                     on='head -'),   # phone at the ear
    # new with the skeleton
    'lean_in':  dict(near=HIP_N, far=HIP_F, lean=17, px=-10, hx=10, hy=4, htilt=5, yaw=.6, foot_n=58, foot_f=-44, py=5,
                     on='hip hip'),
    'lean_back': dict(near=((104, 60), (84, 130)), far=((-104, 60), (-84, 130)), lean=-13, px=10, hx=-6, htilt=-5,
                      foot_n=30, foot_f=-62, py=5, hands=('open', 'open')),
    'turn_away': dict(near=((-52, 112), (66, 132)), far=((56, 92), (-66, 128)), lean=-5, htilt=-6, yaw=-.75, rise=4,
                      hands=('fist', 'fist')),
    'slump':    dict(near=((26, 224), (40, 118)), far=((-14, 224), (-30, 118)), lean=9, py=9, rise=-10, hy=18, hx=4,
                     htilt=6),
    'wave':     dict(near=((92, -132), (120, 20)), far=DOWN_F, tilt=-6, htilt=5, px=-6, hands=('open', 'relaxed')),
    'stop':     dict(near=((176, -8), (110, 80)), far=((-40, 208), (-80, 116)), lean=-4, yaw=.4, foot_n=48,
                     hands=('open', 'relaxed')),
    'count':    dict(near=((70, 20), (86, 128)), far=((44, 96), (-70, 128)), htilt=4, yaw=.3, hands=('point', 'open')),
    'heart':    dict(near=((-46, 66), (84, 118)), far=((44, 74), (-84, 118)), rise=6, htilt=8, lean=-2,
                     hands=('open', 'open')),
    'victory':  dict(near=((74, -190), (96, -60)), far=HIP_F, tilt=-9, lean=-3, px=-8, htilt=-3, foot_n=52, foot_f=-40,
                     hands=('fist', 'relaxed'), on='- hip'),
    # talking-with-the-hands loop, used by itself while an "idle" person speaks (see talk_steps)
    'talk1':    dict(near=((104, 84), (78, 138)), far=((-34, 210), (-72, 118)), lean=4, px=5, yaw=.35, htilt=4,
                     hands=('open', 'relaxed')),
    'talk2':    dict(near=((82, 104), (86, 124)), far=((-82, 104), (-86, 124)), lean=1, px=-3, yaw=.25, htilt=-3,
                     hands=('open', 'open')),
    'talk3':    dict(near=((98, 34), (92, 124)), far=((-50, 156), (-92, 110)), lean=5, px=3, tilt=-3, yaw=.38, htilt=2,
                     hands=('open', 'relaxed')),
}
TALK_LOOP = ('talk1', 'talk2', 'talk3')
# the body also reacts to the face and to where the person looks (added to the pose)
FACE_BODY = {'shocked': dict(lean=-5, rise=8, hy=-4), 'sad': dict(rise=-6, hy=9, lean=2), 'angry': dict(lean=4, hx=4),
             'guilty': dict(rise=5, hy=5, htilt=3), 'nervous': dict(rise=6, lean=-2), 'smug': dict(lean=-3, htilt=-4),
             'excited': dict(rise=4, hy=-3), 'love': dict(htilt=5), 'thinking': dict(htilt=-4)}
LOOK_BODY = {'camera': dict(yaw=-.15), 'away': dict(yaw=-.35, htilt=-4), 'down': dict(hy=8, htilt=3), 'up': dict(hy=-5)}
MOVES = {'nod': .8, 'shake': .9, 'jump': .62, 'laugh': 1.3, 'stomp': .5}


def smooth(x):
    x = max(0., min(1., x)); return x*x*(3-2*x)


# ------------------------------------------------------------------ bones
def solve(dx, dy, a, b, hint):
    """Two-bone joint position for a hand/foot at (dx, dy), on the hint's side."""
    d = math.hypot(dx, dy) or 1e-6; reach = min(d, (a+b)*.999); reach = max(reach, abs(a-b)+1)
    ux, uy = dx/d, dy/d
    m = (a*a-b*b+reach*reach)/(2*reach); h = math.sqrt(max(0., a*a-m*m))
    side = 1 if (-uy*hint[0]+ux*hint[1]) >= 0 else -1
    return (ux*m-uy*h*side, uy*m+ux*h*side), (ux*reach, uy*reach)


def arm_angles(spec, side, bent=False):
    """Pose hand target -> (upper arm angle, elbow bend, upper length, forearm length).
    Angles in degrees: 0 = hanging down, + = away from the body."""
    hand, hint = spec; m = 1 if side == 'near' else -1
    if hand[0] == 'head':
        hx, hy = HEAD_REST[side]; hand = (hx+hand[1]*HEAD_R, hy+hand[2]*HEAD_R)
    if bent: elbow = hint
    else: elbow, hand = solve(hand[0], hand[1], UPPER, FORE, hint)
    a1 = math.degrees(math.atan2(elbow[0]*m, elbow[1]))
    a2 = math.degrees(math.atan2((hand[0]-elbow[0])*m, hand[1]-elbow[1]))
    if a1 < -120: a1 += 360
    return a1, (a2-a1+180) % 360-180, math.hypot(*elbow), math.hypot(hand[0]-elbow[0], hand[1]-elbow[1])


def arm_joints(a1, a2, up, fore, side):
    m = 1 if side == 'near' else -1
    p, q = math.radians(a1), math.radians(a1+a2)
    e = (math.sin(p)*up*m, math.cos(p)*up)
    return e, (e[0]+math.sin(q)*fore*m, e[1]+math.cos(q)*fore)


def target(pose='idle', face=None, look=None):
    """Joint vector of a pose, including what the face and the look do to the body."""
    if pose not in POSES: raise ValueError(f'unknown pose {pose!r}; choose from {", ".join(POSES)}')
    spec = POSES[pose]; v = {c: 0. for c in CHANNELS}; v.update(REST)
    v.update({c: float(x) for c, x in spec.items() if c in IX})
    for side in ('near', 'far'):
        a = side[0]; bent = side in spec.get('bent', '').split()
        v[a+'1'], v[a+'2'], v[a+'_up'], v[a+'_fore'] = arm_angles(spec[side], side, bent)
    for side, on in zip('nf', spec.get('on', '- -').split()):
        if on != '-': v[f'{side}_{on}'] = 1.
    for extra in (FACE_BODY.get(face), LOOK_BODY.get(look)):
        for c, x in (extra or {}).items(): v[c] += x
    return np.array([v[c] for c in CHANNELS])


# ------------------------------------------------------------------ motion
_W, _Z, _D = (np.array([SPRING[c][i] for c in CHANNELS]) for i in range(3))
_ANTICIPATE = np.array([.06 if c in ('n1', 'n2', 'f1', 'f2', 'lean', 'yaw') else 0. for c in CHANNELS])


def spring(tau):
    """Step response per channel: a tiny pull the other way, then a quick rise, slight overshoot and settle."""
    x = np.maximum(tau-_D-.05, 0.); wd = _W*np.sqrt(np.maximum(1-_Z*_Z, 1e-4)); e = np.exp(-_Z*_W*x)
    out = 1-e*(np.cos(wd*x)+_Z*_W/wd*np.sin(wd*x))
    if tau < .14: out = out-_ANTICIPATE*math.sin(math.pi*tau/.14)
    return out


class Track:
    """Pose changes over time for one person. keys: [(time, acting state)], sorted; the state is complete at each key."""
    def __init__(self, keys):
        self.keys = [(at, target(s.get('pose', 'idle'), s.get('face'), s.get('look')),
                      POSES[s.get('pose', 'idle')].get('hands', ('relaxed', 'relaxed'))) for at, s in keys]
        self.steps = [(b[0], b[1]-a[1]) for a, b in zip(self.keys, self.keys[1:]) if np.any(b[1] != a[1])]

    def values(self, t):
        v = self.keys[0][1].copy()
        for at, dv in self.steps:
            if at >= t: break
            v += dv if t-at > 1.6 else dv*spring(t-at)
        return v

    def rig(self, t):
        v = self.values(t); was = self.values(t-1/30)
        r = dict(zip(CHANNELS, v.tolist()))
        for c in ('foot_n', 'foot_f'):    # a foot that changes place is picked up, not slid
            r[c+'_up'] = min(16., abs(v[IX[c]]-was[IX[c]])*6)
        r['hands'] = self.keys[0][2]
        for at, _, hands in self.keys:
            if at+.12 <= t: r['hands'] = hands
        return r


def talk_steps(start, end, seed=0):
    """Hand-gesture changes while someone speaks: one roughly every second, ending before the line does."""
    out = []; t = start+.05; i = seed
    while t < end-.35:
        out.append((t, TALK_LOOP[i % 3])); t += (.95, 1.15, .8)[i % 3]; i += 1
    return out


def beat_gesture(r, t, voice):
    """Small emphasis on top of any pose while the person speaks. voice: smoothed loudness 0..1."""
    s = math.sin(t*8.2); s2 = math.sin(t*5.1+.8)
    free_n, free_f = 1-r['n_hip']*.8-r['n_head'], 1-r['f_hip']*.8-r['f_head']
    r['n2'] += 9*voice*s*free_n; r['n1'] += 4*voice*s2*free_n; r['f2'] += 5*voice*s2*free_f
    r['hy'] += 5*voice*(s*.6+.2); r['htilt'] += 2.4*voice*s2; r['lean'] += 1.3*voice*s2


def alive(r, t, seed):
    """Nobody stands frozen: slow weight shift and a drifting head."""
    r['px'] += 4*math.sin(t*.95+seed); r['lean'] += .7*math.sin(t*.95+seed+2.6)
    r['htilt'] += 1.3*math.sin(t*.7+seed*2); r['n1'] += 1.2*math.sin(t*1.3+seed); r['f1'] += 1.2*math.sin(t*1.1+seed+1)


def pose_loop(r, pose, face, tau, t):
    """Poses that keep moving by themselves."""
    q = smooth(tau/.35)
    if pose == 'wave': r['n2'] += 24*q*math.sin(t*13)
    elif pose == 'raise' and face == 'angry': r['n2'] += 13*q*math.sin(t*16)
    elif pose == 'count': r['n2'] += 9*q*max(0., math.sin(t*7))
    elif pose == 'victory': r['py'] += 7*q*max(0., math.sin(t*9))
    elif pose == 'plead': r['n2'] += 4*q*math.sin(t*9); r['f2'] += 4*q*math.sin(t*9)
    elif pose == 'scratch': r['f2'] += 6*q*math.sin(t*17); r['f_head'] *= .8


def one_shot(r, move, tau):
    """nod, shake, jump, laugh, stomp: a short move on top of the pose."""
    d = MOVES[move]
    if not 0 <= tau < d: return
    env = math.sin(math.pi*tau/d)
    if move == 'nod': r['hy'] += 13*env*max(0., math.sin(tau/d*4*math.pi)); r['htilt'] += 3*env
    elif move == 'shake': r['yaw'] += .34*env*math.sin(tau/d*6*math.pi)
    elif move == 'laugh': r['rise'] += 9*env*math.sin(tau*24); r['lean'] -= 7*env; r['hy'] += 5*env*math.sin(tau*24+.6)
    elif move == 'stomp':
        q = tau/d; r['foot_n_up'] = max(r['foot_n_up'], 46*math.sin(math.pi*min(1, q/.55)) if q < .55 else 0.)
        r['py'] += 9*math.sin(math.pi*(q-.55)/.45) if q > .55 else 0.
    elif move == 'jump':   # crouch, leave the floor, land with soft knees
        q = tau/d
        if q < .22: r['py'] += 20*math.sin(math.pi*q/.22)
        elif q < .74:
            a = (q-.22)/.52; r['air'] = 62*4*a*(1-a); r['n1'] += 22*math.sin(math.pi*a); r['f1'] += 22*math.sin(math.pi*a)
        else: r['py'] += 18*math.sin(math.pi*(q-.74)/.26)


# ------------------------------------------------------------------ walking
class Walk:
    """One walk from x0 to x1 (pixels). A planted foot stays put on the floor until its next step."""
    def __init__(self, at, x0, x1, scale, step, speed):
        self.at, self.x0, self.x1, self.k = at, x0, x1, scale
        dist = abs(x1-x0); self.dir = 1 if x1 > x0 else -1
        self.steps = max(1, round(dist/(step*scale))); self.stride = dist/self.steps
        self.time = max(.45, dist/speed+.2); self.end = at+self.time

    def progress(self, t):      # constant speed with a short start and stop
        q = max(0., min(1., (t-self.at)/self.time)); r = .2; v = 1/(1-r)
        if q < r: return v*q*q/(2*r)
        if q > 1-r: return 1-v*(1-q)**2/(2*r)
        return v*(q-r/2)

    def x(self, t):
        return self.x0+(self.x1-self.x0)*self.progress(t)

    def apply(self, r, t, f, swing=1.):
        """Add the gait to the rig while walking."""
        if not self.at < t < self.end: return
        w = smooth((t-self.at)/.2)*smooth((self.end-t)/.2)
        step = self.stride/self.k; phase = .25+self.progress(t)*self.steps/2
        d = self.dir*f              # +1 = walking towards the partner
        for foot, off in (('foot_n', 0.), ('foot_f', .5)):
            p = (phase+off) % 1.
            if p < .5: rel, up, heel = step/2-2*step*p, 0., 0.
            else:
                a = (p-.5)*2; e = a*a*(3-2*a); rel, up, heel = -step/2+step*e, 30*math.sin(math.pi*a), 1-a
            r[foot] = r[foot]*(1-w)+w*d*rel; r[foot+'_up'] = max(r[foot+'_up'], up*w); r[foot+'_heel'] = heel*w
        s = math.cos(2*math.pi*phase)   # near foot in front at +1
        r['walk'] = w; r['walk_dir'] = d
        r['py'] += w*(5+5*math.cos(4*math.pi*phase)); r['lean'] += w*d*5; r['tilt'] += w*2*s
        r['yaw'] = r['yaw']*(1-w)+w*.8*d; r['htilt'] += w*d*2; r['hy'] += w*2*math.sin(4*math.pi*phase)
        for a, b, m in (('n1', 'n2', -1), ('f1', 'f2', 1)):    # arms swing against the legs if they hang free
            free = smooth((62-abs(r[a]))/30)*smooth((75-abs(r[b]))/30)
            g = w*(.15+.85*free)*swing
            r[a] = r[a]*(1-.6*g)-g*30*d*s; r[b] += g*(d if a == 'n1' else -d)*(14+8*m*s)
