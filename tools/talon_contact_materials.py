"""Procedural Talon II surface data. Rebuild with python tools/talon_contact_materials.py.
The matching UVs are authored once by talon_contact_uv.py. Arma 3 Tools converts
the colour, tangent normals, specular/gloss and fabric macro channels to PAA.
"""
from pathlib import Path
import os,re,subprocess,tempfile
import numpy as np
from PIL import Image
from talon_mesh_macro import DATA,IMAGE_TO_PAA,macro,periodic_noise
from o2_tank_textures import normal_map
rng=np.random.default_rng(915053)
clip=lambda x: np.clip(x,0.,1.)
def bump(x):
    return np.exp(-np.square(x))
def noise(shape,scale):
    h,w=shape
    y,x=np.ogrid[:h,:w]
    # Bilinear value noise. Stretch along the axis of travel for drag grooves.
    sx,sy=(scale,scale) if np.isscalar(scale) else scale
    a=rng.standard_normal((int(h/sy)+2,int(w/sx)+2))
    i,j=(x/sx).astype(int),(y/sy).astype(int)
    u,v=x/sx-i,y/sy-j
    return ((1-u)*a[j,i]+u*a[j,i+1])*(1-v)+((1-u)*a[j+1,i]+u*a[j+1,i+1])*v

def scratches(shape,n,angle,spread,length,width):
    h,w=shape
    mask=np.zeros(shape,np.float32)
    for _ in range(n):
        phi=rng.normal(angle,spread)
        cs,sn=np.cos(phi),np.sin(phi)
        a=rng.uniform(*length)*.5
        b=rng.uniform(*width)
        x,y=rng.uniform(0,w),rng.uniform(0,h)
        rx,ry=int(abs(a*cs)+b*3+2),int(abs(a*sn)+b*3+2)
        box=np.s_[max(0,int(y)-ry):min(h,int(y)+ry+1),max(0,int(x)-rx):min(w,int(x)+rx+1)]
        yy,xx=np.ogrid[box]
        u=(xx-x)*cs+(yy-y)*sn
        v=(yy-y)*cs-(xx-x)*sn
        line=clip(1-(u/a)**4)*bump(v/b)*rng.uniform(.3,1.)
        mask[box]=np.maximum(mask[box],line)
    return mask

def drags(shape, seed, count, length, angle, spread, width):
    """Short sets of curved scuffs left by one rub. Independent seeds keep the
    deck stains and individual foot patterns fixed across material revisions."""
    rr=np.random.default_rng(seed)
    h,w=shape
    scratch=np.zeros(shape,np.float32)
    for _ in range(count):
        x,y=rr.uniform(0,w),rr.uniform(0,h)
        cs=rr.normal(angle,spread)
        c,sn=np.cos(cs),np.sin(cs)
        a=rr.uniform(*length)/2
        r=int(a+21)
        box=np.s_[max(0,int(y)-r):min(h,int(y)+r),max(0,int(x)-r):min(w,int(x)+r)]
        yy,xx=np.ogrid[box]
        t=((xx-x)*c+(yy-y)*sn)/a
        v=(yy-y)*c-(xx-x)*sn
        curve=rr.uniform(-.065,.065)*a*(1-t*t)+rr.uniform(-.32,.32)*np.sin(t*6)
        force=rr.uniform(.45,1.)
        for j in range(rr.choice([1,1,2,3,4])):
            v0=curve+rr.normal(0,3.3)*j+rr.uniform(-.56,.56)*t
            w0=rr.uniform(*width)*(1 if j==0 else .7)
            stroke=clip(1-(t+rr.uniform(-.22,.22))**4)
            a0=force if j==0 else force*rr.uniform(.23,.69)
            scratch[box]=np.maximum(scratch[box],a0*stroke*bump((v-v0)/w0))
    return scratch

def contact():
    co=np.empty((1024,2048,3),'f')
    hgt=np.empty((1024,2048),'f')
    sm=np.empty_like(co)
    def put(x,y,rgb,h,spec,gloss):
        region=np.s_[y:y+h.shape[0],x:x+h.shape[1]]
        co[region]=rgb
        hgt[region]=h
        sm[region]=np.stack([np.ones_like(h),clip(spec),clip(gloss)],-1)*255
    paint=np.array([25,28,16])
    for i in range(4):
        shape=(512,256)
        y,x=np.indices(shape)
        U,V=(x-128)/8.4,(y-256)/8
        grain=noise(shape,1)
        chips=noise(shape,8)*.55+noise(shape,3)*.35+noise(shape,21)*.45
        tracks=noise(shape,(1.3,42))
        scoring=scratches(shape,340,1.57,.074,(20,320),(.35,1.25))
        scuff=scratches(shape,85,1.48,.51,(9,72),(.45,1.4))
        # Paint islands near the shoulders and random high points on each foot.
        roll=abs(V)+1.2*np.sin(U*.4+i)+chips*1.3+tracks*.44
        field=clip((24-roll)*.2)*clip((12-abs(U))*.85)
        score=0.86-.010*abs(V)**1.64+.5*bump((abs(U)-9)/1.25)
        score+=chips*.45+tracks*.34+noise(shape,38)*.55+scoring*2.0+scuff*.9
        silver=field*clip(.57+score*2)
        brushed=clip(.23+.52*silver+.3*scoring+.2*tracks)
        shade=tracks*10+grain*4+chips*5+scoring*24+scuff*26
        metal=np.array([89,91,89])+shade[...,None]
        colour=paint+(grain*.5+chips*.6+field*5)[...,None]
        put(i*256,0,colour*(1-silver[...,None])+metal*silver[...,None],
            .022*grain-.18*silver-.13*scoring-.05*scuff+.026*tracks,
            .23+.39*silver+.06*tracks,.29+.38*brushed+.14*scoring)
    shape=(512,1024)
    y,x=np.indices(shape)
    grain=noise(shape,1)
    # Rubber burnishes at the scallops and the raised cap where it touches the floor.
    z=974+(x-187)/4.65
    raised=sum(bump((z-p)/6.4) for p in [1026,1047,1067,1088,1108,1135])
    cuts=scratches(shape,95,.2,.65,(5,43),(.38,.9))
    rub=clip(raised*(.65+.14*noise(shape,20))+bump((z-1140)/3))
    # Old handling marks span ridges. Shorter cuts and palm polish sit over them.
    drag=drags(shape,902,107,(29,149),.16,.58,(.54,1.15))
    rub=clip(.87*rub+.24*bump((z-1065)/53)*bump((y-258)/92))
    value=.78*grain+noise(shape,8)*.2+rub*(2.4+cuts*12)+cuts*6+drag*(13+rub*7)
    put(0,512,np.array([13,14,15])+value[...,None],grain*(.036-.017*rub)-.045*cuts-.073*drag,
        .184+.18*rub+grain*.02-.06*drag,.16+.17*rub+.04*cuts-.04*drag)
    shape=(640,1024)
    y,x=np.indices(shape)
    # Moulded socket. Fine hairlines gather on raised lips and release tabs.
    u,v=(x-512)/8.88,(y-320)/8.49
    grain=noise(shape,1)
    patina=noise(shape,34)
    swipe=scratches(shape,215,-.4,.68,(9,103),(.42,1.25))
    rim=clip(bump((abs(u)-41)/3)+bump((abs(v)-25)/2.5)+bump((u+19)/2))
    rub=clip(.6+patina*.32)*rim
    swipe=clip(swipe+.76*drags(shape,903,55,(24,135),-.18,.59,(.4,.95)))
    value=grain*.54+patina*.15+rub*4.7+swipe*(9+15*rim)
    put(1024,0,np.array([12,13,15])+value[...,None],.022*grain+.010*noise(shape,3)-.055*swipe,
        .28+.11*rub+.019*patina+.08*swipe,.34+.126*rub-.07*swipe+.025*grain)
    shape=(384,608)
    y,x=np.indices(shape)
    grain=noise(shape,1)
    ring=bump((x-536)/12)+bump((x-49)/10)
    scratches1=scratches(shape,125,0,.19,(10,76),(.36,1.1))
    scratches1=clip(scratches1+.88*drags(shape,904,64,(32,122),.04,.26,(.45,.93)))
    travel=bump((x-497)/36)+.7*bump((x-76)/37)
    abrasion=clip(ring*(noise(shape,5)*.45+.23)+scratches1*(ring+.16+.26*travel))
    rgb=np.array([9,11,14])+(grain*.8+noise(shape,22)*.67+abrasion*41+scratches1*6)[...,None]
    put(1024,640,rgb,.016*grain-.065*scratches1-.05*abrasion,
        .36+.19*abrasion+.03*grain,.53+.13*ring+.05*grain)
    shape=(384,416)
    y,x=np.indices(shape)
    grain=noise(shape,1)
    wear=scratches(shape,125,.1,.44,(7,43),(.45,1.4))
    edge=bump((abs(x-198)-142)/13)+bump((abs(x-198)-9)/7)
    a=clip(edge*(wear+.19*noise(shape,7)+.043))*clip(.7+noise(shape,45)*.5)
    put(1632,640,paint+(grain*1.1+noise(shape,13)*1.5+a*92)[...,None],
        grain*.021-a*.12,.22+.38*a+.03*grain,.32+.26*a+.02*grain)
    return dict(co=co,nohq=normal_map(hgt),smdi=sm)

def enamel():
    # Powder coat grain lives chiefly in the tangent normals and gloss.
    # The colour stays on the same 565 quantisation steps across broad flats.
    shape=(1024,2048)
    y,x=np.indices(shape,dtype=np.float32)
    grain=noise(shape,1)
    chips=scratches(shape,455,.12,.86,(3,24),(.46,.95))
    rub=scratches(shape,79,.1,.52,(19,68),(.48,1.04))
    d=np.hypot(x-1792,y-256)
    # Broken sweep marks where the joint turns. The pin recess catches dark dust.
    phase=np.arctan2(y-256,x-1792)
    arc=clip(.23+.36*np.sin(phase*3)+.23*np.cos(phase*5)+.2*noise(shape,8))
    ring=bump((d-41)/3.8)*arc
    sweep=bump((d-48)/9)*arc
    grime=bump((d-38)/3.4)
    # Restore the long skates on the tubes and fine groups of short contact lines.
    # Variation of roughness catches daylight without large colour patches.
    drag=drags(shape,730,265,(36,162),.07,.42,(.48,1.14))
    scuff=drags(shape,820,530,(9,42),.15,1.12,(.45,1.4))
    polish=np.tanh(.81*noise(shape,(38,14))+.45*noise(shape,7)+.43*noise(shape,73))
    # Keep smooth stretches between the clusters, especially on the broad flat faces.
    cluster=clip(.68+.41*polish+.15*noise(shape,29))
    abrasion=clip(.35*chips+.34*rub+(.70*drag+.51*scuff)*cluster+.83*ring+.12*sweep)
    hair=abrasion*clip(.93+.14*grain+.14*polish)
    col=np.array([25.,28.,16.])+(grain*.52+hair*39+1.18*polish-5.4*grime)[...,None]
    hgt=.024*grain+.017*noise(shape,2)+.012*noise(shape,6)-.086*hair
    spec=.25+.016*grain+.165*hair+.058*polish+.054*sweep-.092*grime
    gloss=.354+.023*grain+.125*hair+.082*polish+.072*sweep-.08*grime
    return dict(co=col,nohq=normal_map(hgt),smdi=np.stack([np.ones_like(hgt),clip(spec),clip(gloss)],-1)*255)

def nylon():
    # One deck-wide UV field. 14.7059 repeats/m, +z toward head and v=1 at centre.
    img,a=macro()
    n=len(a)
    y,x=np.indices(a.shape)
    u=(x/n-.50)*1.04
    v=(.50-y/n)*2.18
    cloud=noise(a.shape,36)
    grain=noise(a.shape,2)
    ripple=.038*noise(a.shape,7)+.018*grain+.063*cloud
    # Water wicked sideways, then dried. A faint broken tide line, clean centre.
    for cx,cz,rx,rz,angle,strength in [
        (.030,.370,.153,.209,-.33,1.),(-.055,-.498,.121,.168,.72,.77)]:
        X,Y=u-cx,v-cz
        d=(X*np.cos(angle)+Y*np.sin(angle))/rx
        e=(Y*np.cos(angle)-X*np.sin(angle))/rz
        t=np.arctan2(e,d)
        field=np.hypot(d,e)+.087*np.sin(3*t)+.047*np.cos(5*t+.8)+.04*np.sin(8*t)+ripple
        edge=bump((field-1.0)/.074)
        body=clip((1.05-field)*5)
        bleed=bump((field-.95)/.21)
        amount=strength*clip(.191*body+.109*bleed+.345*edge)*clip(.76+.21*cloud+.095*grain)
        # Muted warm grey. Let the weave show through.
        tone=np.array([10,6,4])+edge[...,None]*np.array([1.7,.6,.2])
        # The last water wicked out into the threads, leaving a discontinuous
        # pale trace outside the darker border. It only catches on a few arcs.
        chalk=bump((field-1.108)/.054)*clip(.47+noise(a.shape,24)*.34)
        amount+=.10*chalk
        tone+=chalk[...,None]*np.array([35,31,25])
        # Preserve the few frays and holes from the original generator.
        amount*=clip(1-a*2.0)
        new=amount+a*(1-amount)
        img=(img*(a*(1-amount))[...,None]+tone*amount[...,None])/np.maximum(new[...,None],1e-8)
        a=new
    return np.dstack([img,a*255])

def web():
    shape=(512,1024)
    y,x=np.indices(shape)
    # U starts at the strap end on each side. Short polished/fuzzy bands near
    # the keeper and the rail, with some broken high threads at the selvedge.
    mask=clip((bump((x-34)/56)+bump((x-680)/64))*(.5+.18*noise(shape,18)))
    edge=bump(((y+3)%128-5)/2)+bump(((y+3)%128-125)/2.8)
    fibre=scratches(shape,940,.0,.055,(3,23),(.34,.7))
    # Isolated pulled fibres and lightened selvage where the strap feeds through a slot.
    fuzz=drags(shape,905,1200,(3,18),0,.072,(.34,.66))
    a=clip(.052*mask+.107*mask*edge+fibre*mask*.43+fibre*edge*.38+fuzz*(.08+.19*edge))
    return np.dstack([np.full(shape,c) for c in (54,52,47)]+[a*255])

def seam():
    # Binding atlas rows, 8 px/mm. Fade only the raised rim and individual
    # exposed fibres. Leave the dark stitch rows and mid-strip weave intact.
    shape=(1024,2048)
    y,x=np.indices(shape,dtype=np.float32)
    rim=np.zeros(shape,'f')
    for start,end in [(0,304),(320,480),(496,656)]:
        rim+=bump((y-start-3)/6.7)+bump((y-end+4)/7.9)
    fibre=drags(shape,946,5900,(3,29),.04,.17,(.5,1.13))
    lint=drags(shape,217,2000,(3,11),.0,.65,(.39,.86))
    raised=clip(.58+.34*noise(shape,(60,12))+.12*noise(shape,4))
    wicking=clip(rim*raised*(.092+.54*fibre+.30*lint)+.047*fibre)
    wicking[y>656]=0
    return np.dstack([np.full(shape,k) for k in (56,55,51)]+[wicking*255])

def material(name,spec,power,fresnel,base=None,mc=None):
    path=DATA/f'talon_{name}.rvmat'
    s=(base or path).read_text(encoding='utf8')
    s=s[s.index('ambient[]'):]
    s=re.sub(r'specular\[\] = [^;]+;',f'specular[] = {{{spec}, {spec}, {spec}, 1}};',s)
    s=re.sub(r'specularPower = [^;]+;',f'specularPower = {power};',s)
    s=re.sub(r'fresnel\([^)]+\)',f'fresnel({fresnel})',s)
    def texture(stage,ref):
        nonlocal s
        s=re.sub(fr'(class Stage{stage} \{{\s*texture = ")[^"]+',lambda m:m[1]+'acme_talon\\data\\talon_'+ref+'.paa',s)
    if name=='enamel':
        texture(1,'enamel_nohq')
        texture(5,'enamel_smdi')
    if name in ('grip','contact','buckle'):
        texture(1,'contact_nohq')
        texture(5,'contact_smdi')
    if mc:
        du,dv,ox,oy=mc
        texture(3,name+'_mc')
        stage=s[s.index('class Stage3'):s.index('class Stage4')]
        revised=stage
        for label,val in [('aside',f'{du}, 0, 0'),('up',f'0, {dv}, 0'),('pos',f'{ox}, {oy}, 0')]:
            revised=re.sub(label+r'\[\] = [^;]+;',label+'[] = {'+val+'};',revised)
        s=s.replace(stage,revised)
    path.write_text('// Talon II '+name+' | tools/talon_contact_materials.py\n'+s,encoding='utf8',newline='\n')

def main():
    with tempfile.TemporaryDirectory() as tmp:
        def convert(key,arr):
            path=Path(tmp)/('talon_'+key+'.png')
            Image.fromarray(np.clip(arr.round(),0,255).astype(np.uint8)).save(path)
            out=path.with_suffix('.paa')
            subprocess.run([os.environ.get('IMAGETOPAA',str(IMAGE_TO_PAA)),str(path),str(out)],check=True,capture_output=True)
            assert out.stat().st_size>256
            (DATA/out.name).write_bytes(out.read_bytes())
            print(out.name,out.stat().st_size,flush=True)
        for key,arr in contact().items():convert('contact_'+key,arr)
        convert('mesh_mc',nylon())
        convert('web_mc',web())
        for key,arr in enamel().items():convert('enamel_'+key,arr)
        convert('seam_mc',seam())
    material('enamel',.45,77,'1.4,0.64',DATA/'talon_hw.rvmat')
    material('buckle',.28,50,'1.34,0.25')
    material('grip',.24,26,'1.32,0.16')
    material('contact',.52,83,'1.42,0.66',DATA/'talon_hw.rvmat')
    material('rivet',.62,106,'1.48,0.95',DATA.parent/'carrier/data/wlc.rvmat')
    material('hw',.43,77,'1.4,0.65')
    material('mesh',.285,54,'1.32,0.48',mc=(.0653846,.03119266,.50,.46880734))
    material('web',.235,38,'1.32,0.42',mc=(.25,1,0,0))
    material('seam',.17,29,'1.3,0.32',mc=(.25,1,0,0))
if __name__=='__main__':main()

