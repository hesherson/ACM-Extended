"""UV artwork for the moulded and printed faces of the Quantum warmer."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SAND = (144, 125, 93)
INK = (42, 38, 31)
RED = (139, 51, 40)
CREAM = (236, 221, 186)


def lettering(draw, xy, text, size, fill, bold=False):
    font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    draw.text(xy, text, fill=fill, font=font, anchor="mm")


def emblem(draw, x, y, width, height, fill):
    # The three sloped moulded facets share the same baseline.
    for i, bottom in enumerate((.55, .35, .18)):
        left = .245 * i
        points = [(left, 0), (left+.225, 0), (left+.50, .78),
                  (left+.50-bottom*.36, 1), (left+.33, 1)]
        draw.polygon([(x+a*width, y+b*height) for a,b in points], fill=fill)


def grained(base, signal, grain, seed):
    rng = np.random.default_rng(seed)
    variation = signal + rng.normal(0, grain, signal.shape)
    return Image.fromarray(np.uint8(np.clip(np.asarray(base)+variation[:,:,None], 0, 255)))


def battery_surface():
    # Physical coordinates avoid stretching the diamonds on the tall face.
    yy, xx = np.mgrid[:1024, :1024]
    x = (xx+.5)/1024*82.55 - 41.275
    y = (yy+.5)/1024*114.3 - 57.15
    coarse = np.minimum(abs((.62*x+y+4.7)%9.4-4.7),
                        abs((.62*x-y+4.7)%9.4-4.7))
    fine = np.minimum(abs((.62*x+y+.94)%1.88-.94),
                      abs((.62*x-y+.94)%1.88-.94))
    rib = np.clip((1.05-coarse)/.52,0,1)
    field = np.clip((35.8-abs(x))/.55,0,1)*np.clip((49-abs(y-2))/1.4,0,1)
    # Keep the texture off the sloping shoulders and the recessed jack.
    field *= np.clip((39 + .48*(y+34) - abs(x))/.7,0,1)
    field *= np.clip((52-np.maximum(12-abs(x),0)*.25-y)/.9,0,1)
    relief = field*(.38*rib + .09*(1-rib)*np.clip((.27-fine)/.16,0,1))
    mark = Image.new("L",(1024,1024))
    emblem(ImageDraw.Draw(mark),375,159,274,87,255)
    logo = np.asarray(mark.filter(ImageFilter.GaussianBlur(1.5)))/255
    relief = relief*(1-logo) + logo*.72
    gy,gx=np.gradient(relief,114.3/1024,82.55/1024)
    normal=np.dstack((-gx,gy,np.ones_like(gx)))
    normal/=np.linalg.norm(normal,axis=2)[:,:,None]
    nohq=Image.fromarray(np.uint8(np.clip(127.5*(1+normal),0,255)))
    albedo=grained(SAND,4*relief-3*field+np.clip(-6*gx-5*gy,-11,11),1.8,278)
    return albedo,nohq


def battery_panel():
    image=grained((151,129,94),np.zeros((512,1024)),1.2,77)
    pen=ImageDraw.Draw(image)
    pen.rounded_rectangle((4,4,1019,507),radius=27,outline=(107,92,65),width=7)
    pen.rounded_rectangle((11,12,1010,500),radius=22,outline=(192,169,118),width=3)
    emblem(pen,295,43,75,39,RED)
    lettering(pen,(535,67),"LIFEWARMER",50,RED,True)
    pen.ellipse((151,99,229,177),fill=(114,98,68),outline=(66,56,43),width=4)
    pen.ellipse((156,103,225,171),fill=(161,139,94),outline=(193,167,119),width=3)
    for col,word in ((190,"Status"),(457,"Low"),(619,"Med"),(774,"High")):
        if word != "Status":
            pen.ellipse((col-15,124,col+15,154),fill=(43,50,32),outline=(95,88,57),width=3)
            pen.ellipse((col-7,128,col+1,134),fill=(98,100,72))
        lettering(pen,(col,214),word,42,INK,True)
    lettering(pen,(512,273),"FLASHING RED: OVERTEMP ALERT",42,INK,True)
    lettering(pen,(512,336),"Disconnect System",40,INK)
    lettering(pen,(512,424),"Quantum",79,RED)
    return image


def controller_panel():
    # Projected onto the tapered tan insert. Keep lettering inside its narrow tip.
    image=grained((156,128,88),np.zeros((1024,512)),1.8,35)
    pen=ImageDraw.Draw(image)
    emblem(pen,142,120,227,113,(149,121,79))
    pen.line((35,282,477,282),fill=(128,102,71),width=4)
    lettering(pen,(256,321),"Life Warmer, Inc.",28,CREAM,True)
    lettering(pen,(256,354),"Addison, TX 75001",23,CREAM)
    lettering(pen,(256,422),"Quantum",54,RED)
    lettering(pen,(256,473),"Controller",33,CREAM,True)
    pen.line((104,510,408,510),fill=CREAM,width=3)
    lettering(pen,(256,546),"Storage    Operating",20,CREAM)
    for x in (194,311):
        pen.ellipse((x-5,622,x+5,632),fill=CREAM)
        pen.line((x,625,x,589,x+6,580),fill=CREAM,width=3)
        pen.line((x-12,619,x+14,594),fill=CREAM,width=3)
    lettering(pen,(256,690),"Set Point",29,CREAM)
    lettering(pen,(256,730),"38°C",30,CREAM)
    pen.line((186,763,326,763),fill=CREAM,width=3)
    lettering(pen,(256,797),"Rx Only",24,CREAM)
    pen.ellipse((231,838,281,888),fill=(53,91,116))
    pen.line([(238,852),(255,857),(255,875),(240,868),(238,852)],fill=CREAM,width=3)
    pen.line([(274,852),(257,857),(257,875),(272,868),(274,852)],fill=CREAM,width=3)
    pen.line([(237,933),(275,933),(256,954),(237,933)],fill=CREAM,width=4)
    return image


def rubber_surface():
    rng=np.random.default_rng(48)
    noise=rng.normal(0,1,(512,256))
    pores=Image.fromarray(np.uint8(np.clip(130+noise*32,0,255))).filter(ImageFilter.GaussianBlur(.85))
    return grained((48,47,42),(np.asarray(pores,dtype=float)-130)*.27,2.1,70)

