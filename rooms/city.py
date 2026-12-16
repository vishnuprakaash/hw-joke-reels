from PIL import Image, ImageDraw, ImageFilter
import random
random.seed(7)
W,H=1600,1200
im=Image.new("RGB",(W,H))
d=ImageDraw.Draw(im)
for y in range(H):  # sky gradient
    t=y/H; d.line([(0,y),(W,y)],fill=(int(8+20*t),int(14+28*t),int(40+40*t)))
for layer,(cmin,cmax,dark,prob) in enumerate([(300,700,(14,20,38),0.18),(450,1000,(8,11,22),0.3)]):
    x=-50
    while x<W:
        bw=random.randint(90,260); top=H-random.randint(cmin,cmax)
        d.rectangle([x,top,x+bw,H],fill=dark)
        for wy in range(top+20,H,34):
            for wx in range(x+12,x+bw-14,26):
                if random.random()<prob:
                    c=random.choice([(255,196,120),(255,220,160),(200,220,255),(255,170,90)])
                    d.rectangle([wx,wy,wx+12,wy+18],fill=c)
        x+=bw+random.randint(5,40)
im=im.filter(ImageFilter.GaussianBlur(6))
import os; im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "city.png"))
