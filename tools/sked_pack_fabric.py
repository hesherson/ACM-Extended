"""Procedural coyote Cordura, printed pocket, stitched webbing and spacer mesh."""
from pathlib import Path
import subprocess,tempfile,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from o2_tank_textures import normal_map

DATA=Path(__file__).resolve().parents[1]/'addons/acme_sked/data'
def artwork():
    # The two-pocket Rapid Extraction bag. The print bends with the fabric vertices.
    mask=Image.new('L',(4096,2048))
    font=ImageFont.truetype('C:/Windows/Fonts/ariblk.ttf',290)
    def glyph(c,x,y,w,h,logo=False):
        tile=Image.new('L',(480,460))
        ImageDraw.Draw(tile).text((15,5),c,font=font,fill=255)
        tile=tile.crop(tile.getbbox()).resize((w,h),Image.Resampling.LANCZOS)
        if logo:
            v,u=np.indices((h,w))
            m=np.array(tile)
            r=abs(x+u-w/2-223)/130
            ii=((v-h*.5)/np.clip(1-.60*r,.35,1)+h*.5).astype(int)
            tile=Image.fromarray(np.where((ii>=0)&(ii<h),m[ii.clip(0,h-1),u],0).astype('uint8'))
        mask.paste(tile,(round(x-w/2),round(y-h/2)),tile)
    d=ImageDraw.Draw(mask)
    for scale,width in [(1,12),(.905,4)]:
        pts=[(223+int(x*scale),218+int(y*scale)) for x,y in [(0,-127),(141,-59),(141,59),(0,127),(-141,59),(-141,-59),(0,-127)]]
        d.line(pts,fill=255,width=width,joint='curve')
    for j,c in enumerate('SKEDCO'):glyph(c,223+(j-2.5)*40,218,38,177,True)
    glyph('Â®',399,105,25,26)
    for word,x,start,end,w,h in [('RAPID',162,443,1007,109,107),('EXTRACTION',308,413,1034,81,61),('SKED',696,155,986,180,179)]:
        for c,y in zip(word,np.linspace(start,end,len(word))):
            glyph(c,x,y,round(w*(.44 if c=='I' else 1)),h)
    return np.asarray(mask,dtype='f')/255

def maps(ao,sky,fold):
    rng=np.random.default_rng(16504)
    shape=(2048,4096)
    y,x=np.indices(shape,dtype='f')
    noise=rng.standard_normal(shape,dtype='f')
    def scale(n):
        a=rng.standard_normal((n,n),dtype='f')
        return np.asarray(Image.fromarray(a).resize(shape[::-1],Image.Resampling.BICUBIC))
    def bell(v):return np.exp(-v*v)
    weave=np.cos(1.55*x+1.40*y+.18*np.sin(y*.4))*.65+.35*np.cos(1.7*y-1.55*x)
    grain=weave*3.1+noise*1.7+scale(660)*1.16
    tone=scale(28)*1.15+scale(96)*.86
    height=weave*.056+.023*noise
    spec=.187+.017*weave+.007*noise
    gloss=.31+.018*weave+.007*noise
    # Sun-faded edges, fine puckering next to seams. No overhead light baked into the ink.
    shade=np.zeros_like(x)
    for lo,hi in [(16,1152),(1192,2020)]:
        a=(x<937)&(y>=lo-16)&(y<hi+16)
        v=(y-lo)/(hi-lo)
        u=(x-16)/896
        edge=np.minimum(np.minimum(u,1-u)*896,np.minimum(v,1-v)*(hi-lo))
        centre=abs(x-464)
        fold=(np.sin(x*.09+y*.036)+np.sin(y*.048-x*.024))*bell(edge/78)
        shade+=a*(5*bell((edge-19)/10)-10*bell(edge/8)-19*bell(centre/43)-6*bell(centre/84)+fold*3)
        height+=a*fold*.32
        # Irregular short compression folds starting at the panel binding.
        for k in [0,1]:
            coord=(x if k else y)
            d=(np.minimum(v,1-v)*(hi-lo) if k else np.minimum(u,1-u)*896)
            phase=coord*.075+np.sin(d*.017)*2.4+np.sin(coord*.037)*1.5
            wrinkle=(np.sin(phase)+.4*np.sin(phase*1.6))*bell(d/57)*a
            height+=wrinkle*.64
            shade+=wrinkle*3.4
        dash=bell((edge-9)/1.35)*(np.sin((x+y)*.51)>0)*a
        height+=.42*dash
        shade+=dash*27
        # Small eased creases fade out from the bound edges into the panel.
        wrinkles=np.zeros_like(u)
        for j in range(17):
            cy=rng.uniform(.035,.965)
            span=rng.uniform(.11,.33)
            dist=u if j%2 else 1-u
            centre=cy+dist*rng.uniform(-.52,.52)+.012*np.sin(dist*12+j)
            w=(v-centre)/(rng.uniform(.005,.011)+.015*abs(dist))
            wrinkles+=(bell(w+1.42)*.59-bell(w))*bell(dist/span)*a
        height+=wrinkles*.87
        shade+=wrinkles*8
    for edge in [2116,2480,3280,3648]:
        # Stitches following the long axis of the side reinforcements.
        shade-=8*bell((x-edge)/8)
        height+=bell((x-edge)/1.6)*.43*(np.sin(y*.76)>0)
    # Two parallel lockstitches, plus a thin rolled edge around the cap.
    # Keep this island independent of the gusset and its contact shadows.
    cap=(x>950)&(x<1650)&(y>1460)
    rad=(abs((x-1294)/253)**2.6+abs((y-1750)/232)**2.6)**(1/2.6)
    phi=np.arctan2(y-1750,x-1294)
    seam=bell((rad-.885)/.007)+.7*bell((rad-.855)/.007)
    thread=cap*seam*(np.sin(phi*162)>.0)
    height+=thread*.45-.19*seam*cap
    shade+=24*thread-10*cap*bell((rad-.875)/.036)-13*cap*bell((rad-.986)/.08)
    side=(x>2048)&(x<3700)
    offset=np.minimum(abs(x-2472),abs(x-3288))
    ripples=(np.sin(.129*y+.059*x)+np.sin(.167*y-.078*x))*.5*bell(offset/53)*side
    height+=.58*ripples
    shade+=ripples*5.
    # Two rows of backstitch, woven tapes and dark mesh.
    for boundary in (1691,1797,1940,1990,3754,3874):
        dist=abs(x-boundary)
        thread=bell(dist/1.35)*(np.sin(y*.71)>.0)
        shade+=thread*26-17*bell(dist/3.2)
        height+=thread*.41-.23*bell(dist/2.9)
    tape=(x>=1668)&(x<1818)
    rib=np.cos(y*1.85)
    shade+=tape*(rib*5-8-15*bell((abs(x-1744)-62)/4))
    height+=tape*rib*.072
    color=np.array([94,77,53],dtype='f')+(tone+grain+shade)[...,None]
    mesh=(x>=1818)&(x<1922)
    cell=(np.cos(x*.91+y*.52)+np.cos(x*.91-y*.52))
    color[mesh]=np.array([53,60,71])+((cell*14+noise*1.8)[mesh,None])
    height[mesh]=cell[mesh]*.28
    metal=(x>=2005)&(x<2047)
    # Previously bare tan wire: darker bronze on the slider cheeks, polished
    # high corners, dark coil teeth with small bright wear on the crowns.
    edge_metal=bell((x-2027)/3)+bell((x-2012)/2)
    color[metal]=np.array([65,55,43])+(grain*.64+edge_metal*28)[metal,None]
    tooth=(x>=1818)&(x<1838)
    color[tooth]=np.array([42,38,32])+(noise*2.1+14*bell((x-1832)/2))[tooth,None]
    spec[tooth]=.34
    gloss[tooth]=.43
    height[tooth]=.014*noise[tooth]
    spec[metal]=.58+noise[metal]*.045
    gloss[metal]=.61
    height[metal]=.023*noise[metal]
    ink=artwork()*np.clip(.96+.037*noise+.021*weave+.025*scale(115),.62,1)
    color+=(np.array([93,93,102],dtype='f')+(grain*.77+shade+tone)[...,None]-color)*ink[...,None]
    # Keep soft sky occlusion separate from short-range contact. Shade ink
    # and cloth together, so printed letters roll through the same valleys.
    def full(layer):
        return np.asarray(Image.fromarray(layer).resize(shape[::-1],Image.Resampling.BILINEAR))
    contact=full(ao).clip(0,1)**.79
    shelter=full(sky).clip(0,1)
    relief=full(fold)
    ambient=1-.72*contact-.15*shelter
    fabric=(x<1655)|((x>2050)&(x<3890))
    gain=(1+.115*fabric)*(1-.43*contact)*(1-.25*shelter)*(1+.42*relief)
    color*=gain.clip(.38,1.43)[...,None]
    # Broaden the crease at the bottom of each fold in the tangent map,
    # keeping the fine twill highlights on the exposed ridges.
    height-=1.14*contact+.48*shelter
    # The zipper tape and foam trim reuse a narrow UV strip. Give them
    # local occlusion so folds elsewhere on the body cannot bleed across.
    ambient-=.17*(bell((x-3750)/8)+bell((x-3880)/7))
    ambient-=.12*(bell((x-1684)/8)+bell((x-1804)/8))
    ambient=np.clip(ambient,.08,1)
    color+=((bell((x-1954)/9)*-11)+bell((x-1963)/6)*6)[...,None]
    polymer=(x>=3904)&(x<3964)
    color[polymer]=np.array([75,60,39])+(noise*2.0)[polymer,None]
    height[polymer]=noise[polymer]*.019
    spec[polymer]=.24
    gloss[polymer]=.39
    # Dedicated folded webbing island. Raised lockstitches and darker needle
    # holes run around the load-bearing box and both diagonals of its X.
    sewn=(x>=3968)&(y<265)
    cx=(x-4032)/50
    cy=(y-130)/85
    def thread_along(dx,dy):
        return bell(dx/1.48)*np.clip((.44-abs((dy/9.0)%1-.5))*18,0,1)
    stitch=np.maximum(thread_along((abs(cx)-1)*50,y)*(abs(cy)<=1),
                      thread_along((abs(cy)-1)*85,x)*(abs(cx)<=1))
    diag=thread_along((abs(cx)-abs(cy))*43,cy*99)
    stitch=np.maximum(stitch,diag*(abs(cy)<=1)*(abs(cx)<=1))
    tack=bell((abs(cy)-1.13)*18)*(abs(cx)<1.08)
    stitch+=tack*(.58+.42*np.cos(1.82*x))
    dent=bell((abs(cx)-1)*15)+bell((abs(cy)-1)*24)+tack
    shade_web=8*np.cos(y*1.56)+noise*1.6-22*dent+44*stitch-12*bell((abs(cx)-1.15)*17)
    color[sewn]=np.array([83,67,44])+shade_web[sewn,None]
    height[sewn]=(.13*np.cos(y*1.56)-.38*dent+.74*stitch)[sewn]
    ambient[sewn]=.91
    spec[sewn]=.14
    gloss[sewn]=.24
    spec*=1-.61*contact
    spec+=.063*ink
    gloss+=.093*ink
    return {"co":color,"nohq":normal_map(height+.09*ink),"smdi":255*np.stack([np.ones_like(x),spec,gloss],axis=-1),
            "as":255*np.stack([np.ones_like(x),ambient,np.ones_like(x)],axis=-1)}

def build(ao,sky,fold):
    detail()
    with tempfile.TemporaryDirectory() as folder:
        for kind,arr in maps(ao,sky,fold).items():
            tmp=Path(folder)/('sked_cordura_'+kind+'.png')
            Image.fromarray(arr.clip(0,255).astype('uint8')).save(tmp)
            paa=tmp.with_suffix('.paa')
            subprocess.run(['hemtt','utils','paa','convert',str(tmp),str(paa)],check=True,stdout=subprocess.DEVNULL)
            (DATA/paa.name).write_bytes(paa.read_bytes())
    path=DATA/'sked_cordura.rvmat'
    s=path.read_text()
    import re
    s=re.sub(r'^// SKED carry bag:.*','// SKED carry bag: coyote nylon, ink, webbing and pulls.',s)
    s=re.sub(r'^specular\[\].*','specular[] = {0.13, 0.13, 0.13, 1};',s,flags=re.M)
    s=re.sub(r'^specularPower.*','specularPower = 28;',s,flags=re.M)
    s=s.replace('#(argb,8,8,3)color(1,1,1,1,AS)',r'acme_sked\data\sked_cordura_as.paa')
    path.write_text(s)
def detail():
    # A continuous twill repeat, mixed by the Super shader at inspection distance.
    # Center it at neutral gray so the lower mip levels preserve the fabric tone.
    y,x=np.indices((512,512),dtype='f')*np.pi*2/512
    rng=np.random.default_rng(242)
    warp=38*x+.16*np.sin(5*y+7*x)+.07*np.cos(11*y-4*x)
    weft=40*y+.09*np.sin(11*x+3*y)
    fibre=np.cos(warp-weft)*.66+np.cos(2*warp+weft)*.21+np.cos(2*weft+warp)*.18
    a=fibre*15+np.sin(4*warp)*3+np.sin(3*weft)*3+rng.standard_normal(x.shape)*2.5
    tile=np.repeat(np.clip(128+a-a.mean(),0,255).astype('uint8')[...,None],3,axis=2)
    with tempfile.TemporaryDirectory() as d:
        png=Path(d)/'sked_cordura_dt.png'
        Image.fromarray(tile).save(png)
        paa=png.with_suffix('.paa')
        subprocess.run(['hemtt','utils','paa','convert',str(png),str(paa)],check=True)
        (DATA/paa.name).write_bytes(paa.read_bytes())
    f=DATA/'sked_cordura.rvmat'
    s=f.read_text()
    a=s.index('class Stage2')
    b=s.index('class Stage3')
    s=s[:a]+r"""class Stage2 {
    texture = "acme_sked\data\sked_cordura_dt.paa";
    uvSource = "tex";
    class uvTransform { aside[] = {34, 0, 0}; up[] = {0, 17, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
"""+s[b:]
    f.write_text(s)

if __name__=='__main__':
    # Bake fresh contact shadows with sked_pack_bake.py after changing geometry.
    with np.load(sys.argv[1]) as layers:
        build(**layers)

