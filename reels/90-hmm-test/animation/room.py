"""Warm living room, native 540 x 960 logical stage (B10 warm-life method).

Left: sofa (husband). Right: small dining table + chair (wife). Centre: night window.
"""
from functools import lru_cache
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from drawing import Painter

INK = '#574735'


class StagePainter(Painter):
    def __init__(self, im, zoom=1., offset=(0., 0.)):
        super().__init__(im, zoom, offset)
        self.scale = im.width/540

    def clone(self, im):
        return StagePainter(im, self.zoom, self.offset)


WIN = (196, 300, 344, 470)  # glass box


def night_view(p):
    x0, y0, x1, y1 = WIN
    for y in range(y0, y1):
        q = (y-y0)/(y1-y0)
        c = tuple(round(a+(b-a)*q) for a, b in zip((14, 23, 36), (52, 66, 77)))
        p.rect((x0, y, x1, y+1), c)
    p.glow(305, 330, 26, '#b9ced5', .17)
    p.ellipse((299, 324, 311, 336), '#d6ddd3')
    for x, y in [(210, 322), (238, 340), (282, 312), (330, 362), (222, 360)]:
        p.ellipse((x-.5, y-.5, x+.5, y+.5), '#bdcbd0', a=.6)
    p.path([('M', x0, 412), ('C', 220, 398, 236, 406, 256, 398), ('C', 280, 390, 300, 401, 320, 394),
            ('C', 330, 391, 338, 396, x1, 394), ('L', x1, y1), ('L', x0, y1)], '#344550')
    for x, y, w, h in [(200, 408, 13, 62), (218, 396, 17, 74), (240, 405, 12, 65), (258, 398, 19, 72),
                       (282, 390, 13, 80), (300, 400, 16, 70), (321, 404, 19, 66)]:
        p.rect((x, y, x+w, y+h), '#293945')
        p.poly([(x-1, y), (x+w*.53, y-5), (x+w+1, y)], '#24333e')
        for dx, dy in [(3, 9), (w-6, 24), (4, 40)]:
            p.rect((x+dx, y+dy, x+dx+2, y+dy+3), '#d9bd82', a=.55)
    p.poly([(x0, 470), (x0, 440), (215, 430), (235, 444), (235, 470)], '#101a22')


def window(p):
    x0, y0, x1, y1 = WIN
    p.rect((x0-10, y0-7, x1+12, y1+16), '#322923', radius=2, a=.25)
    p.rect((x0-13, y0-11, x1+13, y1+11), '#5d4936', '#282723', 1.5, 2)
    p.rect((x0-6, y0-5, x1+6, y1+5), '#c1ad84', '#262c2b', 1)
    night_view(p)
    cx = (x0+x1)/2
    p.rect((cx-3, y0, cx+3, y1), '#c5ba9a', '#594f3e', .6)
    p.rect((x0, 383, x1, 389), '#c3b797', '#594f3e', .6)
    p.rect((x0-16, y1+9, x1+16, y1+19), '#ccb389', '#342f28', 1.2, 1)
    p.line([(x0-13, y1+10), (x1+13, y1+10)], '#f2dba8', 1.1)
    # rod + curtains
    p.line([(x0-26, y0-20), (x1+26, y0-20)], '#785a3e', 3, caps=True)
    p.path([('M', x0-24, y0-16), ('L', x0+8, y0-16), ('C', x0+4, 340, x0+6, 380, x0-6, 410),
            ('L', x0+2, y1+12), ('L', x0-26, y1+16), ('L', x0-26, y0-16)], '#a56452', '#49362e', 1.1)
    p.path([('M', x1-8, y0-16), ('L', x1+24, y0-16), ('L', x1+28, y1+16), ('L', x1-2, y1+12),
            ('L', x1+6, 410), ('C', x1-6, 380, x1-4, 340, x1-8, y0-16)], '#955541', '#49332c', 1.1)
    for x in (x0-20, x0-12, x0-4):
        p.path([('M', x, y0-12), ('C', x-1, 350, x+2, 390, x-3, 420)], stroke='#df9672', width=.8, a=.42)
    for x in (x1+4, x1+11, x1+18):
        p.path([('M', x, y0-12), ('C', x-3, 350, x, 390, x+2, 420)], stroke='#d58b65', width=.8, a=.4)


def frame_picture(p, box):
    x0, y0, x1, y1 = box
    p.rect(box, '#9c7248', INK, 1.4)
    p.rect((x0+5, y0+5, x1-5, y1-5), '#f0e1bb', INK, .7)
    p.rect((x0+10, y0+10, x1-10, y1-10), '#b1c7bc')
    p.ellipse((x1-26, y0+15, x1-16, y0+25), '#e8c478')
    p.path([('M', x0+10, y1-22), ('C', x0+30, y1-38, x0+50, y1-26, x1-10, y1-24),
            ('L', x1-10, y1-10), ('L', x0+10, y1-10)], '#84976c')


def plant(p, x0):
    p.ellipse((x0-30, 818, x0+40, 832), '#172021', a=.3)
    for x, y, dx in [(x0+5, 747, -19), (x0+2, 727, 21), (x0, 769, -26), (x0+4, 700, 11), (x0+4, 760, 27)]:
        p.line([(x0+5, 801), (x, y)], '#263a2d', 1.6)
        p.path([('M', x, y+10), ('C', x+dx*1.5, y+2, x+dx*1.3, y-19, x+dx, y-23),
                ('C', x, y-20, x-3, y-3, x, y+10)], '#344b36', '#1c2d25', .7)
    p.poly([(x0-15, 786), (x0+24, 786), (x0+18, 822), (x0-9, 822)], '#875238', '#342e26', 1)
    p.rect((x0-18, 784, x0+27, 791), '#ac7551', '#3d3329', 1, 2)


def sofa_back(p):
    # Sofa body behind the husband; he sits on the cushion at y≈700.
    p.ellipse((12, 790, 262, 812), '#2c241b', a=.18)
    p.rect((22, 590, 250, 712), '#5f7f86', INK, 1.4, 14)     # backrest
    for x in (30, 140):
        p.rect((x, 598, x+104, 700), '#6b8d93', '#4b6a70', .9, 12)
        p.line([(x+8, 606), (x+96, 606)], '#8fb0b2', 1.2, a=.6)
    p.rect((18, 690, 256, 744), '#56757c', INK, 1.3, 8)       # seat base
    p.rect((26, 684, 248, 706), '#74979c', INK, 1.1, 8)       # cushion top
    p.line([(32, 688), (242, 688)], '#9bbcbd', 1.1, a=.55)
    for x in (28, 238):
        p.rect((x, 744, x+12, 778), '#4a3626', INK, 1)
    # cushion pillow on left
    p.path([('M', 34, 650), ('C', 30, 628, 44, 620, 66, 624), ('C', 84, 628, 88, 646, 82, 680),
            ('C', 66, 688, 44, 686, 36, 676)], '#d8a35e', INK, 1)
    p.path([('M', 44, 636), ('C', 56, 640, 66, 650, 70, 668)], stroke='#b9823f', width=1, a=.6)


def sofa_arm(p):
    # Left arm-rest drawn in front of the cushion.
    p.rect((4, 650, 36, 748), '#5a7a81', INK, 1.3, 10)
    p.line([(10, 658), (30, 658)], '#8fb0b2', 1.1, a=.6)


def wife_chair(p):
    # Chair faces left; its back stands behind her spine (x≈452-474).
    p.ellipse((380, 794, 500, 812), '#644f35', a=.17)
    p.poly([(452, 616), (474, 612), (480, 724), (456, 728)], '#78836a', INK, 1.3)
    for x in (459, 467):
        p.line([(x, 622), (x+3, 716)], '#58694e', .9)
    p.poly([(372, 718), (470, 716), (474, 728), (376, 732)], '#84916f', INK, 1.25)
    p.poly([(378, 732), (387, 732), (383, 804), (375, 804)], '#726c50', INK, 1.2)
    p.poly([(462, 731), (471, 731), (475, 806), (467, 806)], '#726c50', INK, 1.2)


@lru_cache(maxsize=1)
def table_shadow(width):
    s = width/540
    patch = Image.new('RGBA', (round(230*s), round(40*s)))
    ImageDraw.Draw(patch).ellipse(tuple(round(n*s) for n in (6, 6, 224, 34)), fill=(18, 25, 27, 70))
    return patch.filter(ImageFilter.GaussianBlur(3*s))


def table(p):
    sh = table_shadow(p.im.width)
    p.im.paste(sh, tuple(round(v) for v in p.p((262, 812))), sh)
    for x, yy in [(276, 830), (430, 846)]:
        p.poly([(x, 655), (x+12, 655), (x+8, yy), (x+1, yy)], '#51422f', '#252924', 1.3)
        p.line([(x+3, 666), (x+4, yy-5)], '#b78c59', .9, a=.7)
    p.poly([(262, 646), (440, 646), (436, 668), (266, 668)], '#715033', '#342c24', 1.2)
    p.poly([(262, 631), (424, 627), (446, 650), (266, 653)], '#cda36a', INK, 1.3)
    p.line([(268, 648), (440, 646)], '#e2bd82', .8, a=.65)
    # tea cup on the far end
    p.ellipse((274, 632, 302, 640), '#e4ddbf', INK, .7)
    p.path([('M', 279, 618), ('L', 297, 618), ('L', 295, 634), ('L', 281, 634)], '#f1e9d0', INK, .8)
    p.path([('M', 297, 621), ('C', 305, 621, 305, 630, 296, 630)], stroke=INK, width=1)


def room_lighting(im):
    a = np.asarray(im).astype(np.float32)
    x = np.linspace(0, 1, im.width, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, im.height, dtype=np.float32)[:, None]
    pool = np.exp(-((x-.5)/.45)**2-((y-.5)/.42)**2)
    sides = (np.abs(x-.5)/.57)**1.6
    lower = np.clip((y-.7)/.3, 0, 1)
    ceiling = np.exp(-y/.075)
    shade = np.clip(.07+.15*sides+.17*lower+.075*ceiling-.065*pool, 0, .42)
    s = im.width/540
    x0, y0, x1, y1 = (round(n*s) for n in WIN)
    shade[y0:y1, x0:x1] = 0
    a = a*(1-shade[:, :, None])+np.array([22, 29, 33], dtype=np.float32)*shade[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@lru_cache(maxsize=2)
def background(width):
    im = Image.new('RGB', (width, round(width*16/9)), '#e7cf9e')
    p = StagePainter(im)
    p.rect((0, 0, 540, 770), '#ead4a7')
    for x in range(-8, 541, 33):
        p.rect((x, 0, x+12, 770), '#d5b579', a=.22)
        p.line([(x+15, 0), (x+15, 770)], '#f9e8c2', 1, a=.5)
    for j, y in enumerate(range(48, 735, 78)):
        for x in range(20+(j % 2)*38, 540, 77):
            for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3)]:
                p.ellipse((x+dx-1.7, y+dy-1.7, x+dx+1.7, y+dy+1.7), '#bc9471', a=.23)
    frame_picture(p, (60, 430, 150, 500))
    # wall calendar (story prop: "the date") on the right wall
    p.rect((430, 338, 496, 420), '#f4ead0', INK, 1.1, 2)
    p.rect((430, 338, 496, 358), '#c4543f', INK, 1.1, 2)
    p.ellipse((446, 333, 451, 341), '#3a3128'); p.ellipse((475, 333, 480, 341), '#3a3128')
    for r in range(4):
        for c in range(5):
            p.rect((436+c*12, 364+r*13, 443+c*12, 371+r*13), '#d8ccb0')
    p.rect((448, 377, 455, 384), '#c4543f')  # the 13th, circled-ish
    window(p)
    # wall clock above the sofa
    p.ellipse((106, 318, 156, 368), '#92724f', INK, 1.2)
    p.ellipse((111, 323, 151, 363), '#f3e8cb', INK, .8)
    for a_ in range(0, 360, 30):
        r = math.radians(a_); x = 131+16*math.sin(r); y = 343-16*math.cos(r)
        p.ellipse((x-.6, y-.6, x+.6, y+.6), '#88785a')
    # wainscot, skirting, floor
    p.rect((0, 674, 540, 774), '#b89564')
    for x in range(8, 541, 54):
        p.rect((x, 687, x+37, 757), '#b28c5a', '#9d7c53', .8)
    p.rect((0, 671, 540, 682), '#d0ad79', INK, .8)
    p.rect((0, 765, 540, 777), '#8d6b47', INK, 1.2)
    p.rect((0, 778, 540, 960), '#a87b50')
    for y in (801, 837, 879, 927):
        p.line([(0, y), (540, y)], '#7e5d40', 1, a=.65)
        p.line([(0, y+2), (540, y+2)], '#d4a46b', 1, a=.33)
    for x in range(-100, 700, 90):
        p.line([(270+(x-270)*.65, 778), (x, 960)], '#86613f', .9, a=.5)
    # rug
    p.ellipse((70, 830, 470, 920), '#9c4f3f', '#6f3a2e', 1.2, a=.85)
    p.ellipse((96, 842, 444, 908), '#b86a50', a=.6)
    plant(p, 510)
    sofa_back(p)
    wife_chair(p)
    # pendant lamp
    p.glow(300, 250, 200, '#fff2bc', .09)
    p.line([(300, 0), (300, 166)], '#605748', 2.1)
    p.poly([(280, 166), (320, 166), (338, 202), (262, 202)], '#bd9e65', INK, 1.2)
    p.ellipse((262, 197, 338, 208), '#f4dda0', INK, 1)
    a = np.asarray(im).astype(np.int16)
    rng = np.random.default_rng(1312)
    grain = rng.normal(0, .72, (im.height, im.width, 1))
    yy, xx = np.mgrid[:im.height, :im.width]
    vignette = 1-.047*((xx/im.width-.5)**2*2+(yy/im.height-.48)**2)
    a = np.clip((a+grain)*vignette[:, :, None], 0, 255).astype(np.uint8)
    return room_lighting(Image.fromarray(a))
