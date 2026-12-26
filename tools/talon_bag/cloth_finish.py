"""Fit cloth to the packed Talon and ray bake its contact and soft skylight maps.

Run after bake_np.bake on an unmodified carrier atlas. The fitted positions,
corner normals and atlas are written together so model and shadows agree.
Requires embreex and scipy in addition to the normal model build dependencies.
"""
from shutil import copyfile
from types import SimpleNamespace

import numpy as np
from PIL import Image



def ramp(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3.-2.*t)


def ridge(s, h, start, end, width, bend):
    """A turned fold with a narrow valley and a broader shoulder, in mm."""
    x, y = start
    dx, dy = end[0]-x, end[1]-y
    length = np.hypot(dx, dy)
    along = np.clip(((s-x)*dx+(h-y)*dy)/length**2, 0, 1)
    envelope = np.sin(np.pi*along)
    cross = ((s-x)*dy-(h-y)*dx)/length - bend*envelope
    d = cross/(width*(.58+.42*envelope))
    return envelope**1.4 * (.78*np.exp(-((d-1.36)/1.3)**2)-np.exp(-d*d))


def pocket(xyz):
    # The cloth, its lining and all four PALS rows bend together. The
    # back seam and the piped foot stay on their original stitch lines.
    x, y, z = xyz.T
    side = ramp((np.abs(x)-y+123)/46)
    a = np.sign(x)*side
    s = (1-side)*x + a*(302-y)
    h = z+28*ramp(y/200)
    pull = ramp((y-8)/47)*ramp((h-1)/13)*ramp((202-h)/20)
    crease = np.zeros_like(x)
    # Short opposing diagonals from the bar tacks and longer gathers
    # coming up from the two compressed bottom corners.
    for p, q, width, bend, mm in [
            ((-88,3),(-43,77),8,5,5.0), ((-71,1),(-24,38),5,-3,3.6),
            ((-51,55),(-8,122),7,-6,3.9), ((-15,14),(23,86),6,4,3.2),
            ((73,2),(33,100),9,-6,5.2), ((86,15),(62,58),5,3,3.1),
            ((43,73),(18,162),7,5,4.6), ((50,95),(78,172),6,-2,3.2),
            ((-26,117),(9,190),7,-5,4.0), ((-65,98),(-48,172),6,3,3.1),
            ((-239,21),(-159,115),9,8,4.4), ((-194,10),(-139,77),6,4,4.2),
            ((-140,72),(-175,185),9,-4,4.6), ((-222,100),(-193,174),6,4,3.2),
            ((124,2),(181,91),7,-4,4.6), ((151,13),(210,119),8,6,4.9),
            ((132,96),(177,168),8,4,4.3), ((208,185),(238,55),9,-8,4.2)]:
        crease += mm*ridge(s,h,p,q,width,bend)
    # Transverse tension pulls the webbing up between adjacent stitches.
    ripple = np.cos(2*np.pi*(s+.9*np.sin(h*.08))/38)
    bulge = .8*ripple + 1.45*np.sin(s*.053+h*.019)*np.cos(h*.047)
    depth = pull*(bulge+.87*crease)
    sag = -.17*pull*crease + 1.7*np.sin(.076*s+.5)*ramp((h-128)/65)*ramp(y/70)
    return np.column_stack((a*depth,(1-side)*depth,sag))


def mesh_wrap(xyz):
    # The raised lips of the folded mesh gather above the upper cinch.
    # Keep the rigid end fittings and the buckle seats clear.
    x,y,z=xyz.T
    s=x+.12*(200-y)
    sway = np.sin(.112*s+.007*z)+.62*np.sin(.205*s-.022*z)
    front=ramp((y-140)/50)
    loose=ramp((z-390)/40)*front
    gather = (ridge(s,z,(-59,389),(-12,452),8,5)*3.5+
              ridge(s,z,(52,388),(12,444),6,-4)*3.0)
    lift=loose*(2.4*sway-2*np.cos(.04*s))
    curve=front*ramp((z-201)/42)*(.75*np.sin(.12*s+.035*z)+1.1*np.cos(.15*z+.02*s))
    return np.column_stack((.45*loose*sway,curve+loose*(gather+1.85*sway),lift))


def fit(data):
    xyz, cn, cv = data['verts'], data['corner_normal'], data['corner_vert']
    by_corner=np.repeat(data['face_piece'],data['face_count'])
    for name, warp in [('pocket_',pocket),('litter_pack',mesh_wrap)]:
        use=np.char.startswith(data['piece_names'],name)[by_corner]
        ids, rev=np.unique(cv[use],return_inverse=True)
        pts=xyz[ids]*1000
        xyz[ids]+=warp(pts)/1000
        # Inverse transpose keeps the split normals at the stitched edges.
        jac=np.eye(3)+np.stack([(warp(pts+d)-warp(pts-d))/.4 for d in .2*np.eye(3)],axis=2)
        normals=np.einsum('ni,nij->nj',cn[use],np.linalg.inv(jac)[rev])
        cn[use]=normals/np.linalg.norm(normals,axis=1,keepdims=True)


def trace(scene, pts, n, rays, rng):
    # Cosine-weighted hemisphere and a broad, bag-relative sky. Distances
    # soften both terms so there is no hard sun direction in the texture.
    u=np.cross(n,np.where((np.abs(n[:,2])<.9)[:,None],[0.,0.,1.],[1.,0.,0.])).astype('f')
    u/=np.linalg.norm(u,axis=1,keepdims=True)
    v=np.cross(n,u)
    seed=rng.uniform(0,2*np.pi,(len(n),1)).astype('f')
    start=np.ascontiguousarray(pts+.00036*n,dtype='f')
    occ=np.zeros(len(n),'f')
    sky=occ.copy()
    for j in range(rays):
        phi=seed+j*2.39996323
        r=(j+.5)/rays
        d=(u*np.cos(phi)+v*np.sin(phi))*float(np.sqrt(r))+n*float(np.sqrt(1-r))
        dist=scene.run(start,np.ascontiguousarray(d,dtype='f'),query='DISTANCE')
        block=np.maximum(0,1-dist/.11)
        occ+=block
        sky+=block*np.clip(d[:,2]*1.9+.25,0,2)
    return np.column_stack((occ/rays,sky/rays,np.maximum(0,n[:,2]),np.maximum(0,-n[:,2])))


def shadow_maps(data, rest_normals, steps=56):
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    from embreex.mesh_construction import TriangleMesh
    from embreex.rtcore_scene import EmbreeScene
    from bake_np import rasterize, log

    first=data['face_start']
    quad=data['face_count']==4
    tri=np.concatenate((first[:,None]+[0,1,2],first[quad,None]+[0,2,3]))
    piece=np.r_[data['face_piece'],data['face_piece'][quad]]
    group=data['piece_group'][piece]
    size=int(data['size'])//2
    uv=data['corner_uv']*[size,-size]+[0,size]
    tid,b0,b1=rasterize(SimpleNamespace(tri=tri),uv,size)
    valid=tid>=0
    rows,cols=np.nonzero(valid)
    hits=tid[rows,cols]
    w=np.column_stack((b0[valid],b1[valid],1-b0[valid]-b1[valid])).astype('f')
    pos=data['verts'].astype('f')
    indices=data['corner_vert'][tri].astype('i')
    cn=data['corner_normal'].astype('f')
    layers=np.zeros((size,size,5),'f')
    rng=np.random.default_rng(1701)
    for variant in (1,2):
        scene=EmbreeScene()
        model=TriangleMesh(scene,pos,indices[(group==0)|(group==variant)])
        selected=np.flatnonzero((group[hits]==variant)|((variant==1)&(group[hits]==0)))
        for start in range(0,len(selected),98304):
            ids=selected[start:start+98304]
            face=hits[ids]
            points=np.einsum('ni,nij->nj',w[ids],pos[indices[face]])
            norm=np.einsum('ni,nij->nj',w[ids],cn[tri[face]])
            norm/=np.maximum(1e-7,np.linalg.norm(norm,axis=1,keepdims=True))
            layers[rows[ids],cols[ids],:4]=trace(scene,points,norm,steps,rng)
            # Only shade differences from the original shape. A soft
            # lateral fill on shallow pleats leaves rigid surfaces and
            # large changes of facing free to follow the game's lighting.
            base=np.einsum('ni,nij->nj',w[ids],rest_normals[tri[face]])
            base/=np.maximum(1e-7,np.linalg.norm(base,axis=1,keepdims=True))
            x,y,z=(norm-base).T
            layers[rows[ids],cols[ids],4]=.5+.5*np.tanh(2.2*(-x+.38*y+.24*z))
        log('Traced',len(selected),'samples on variant',variant)
    nearest=distance_transform_edt(~valid,return_distances=False,return_indices=True)
    layers=layers[tuple(nearest)]
    return gaussian_filter(layers,(.76,.76,0))

def finish(textures, layers, output, name="talon_bag"):
    """Keep the painted yarns and seam relief. Replace the coarse contact term
    with ray visibility and restrained ambient shading on each curved fold."""
    output.mkdir(exist_ok=True,parents=True)
    def read(key):
        return np.asarray(Image.open(textures/(name+'_'+key+'.png')).convert('RGB'))
    def save(key, value):
        Image.fromarray(value).save(output/(name+'_'+key+'.png'),compress_level=2)
    color=read("co").copy()
    old=read("as").copy()
    shine=read("smdi").copy()

    size=len(color)
    fields=[np.asarray(Image.fromarray(a).resize((size,size), Image.Resampling.BILINEAR))
            for a in layers.transpose(2,0,1)]
    for y in range(0,size,128):
        band=slice(y,y+128)
        ao,sky,up,down,pleat=(np.clip(a[band],0,1) for a in fields)
        # Preserve fine stitching. Broad occlusion is already partly present
        # in the painted atlas, so add contrast chiefly at the contact edge.
        previous=old[band,:,1]/np.float32(255)
        visibility=np.maximum(.14,1-.90*ao-.18*np.sqrt(ao))
        old[band,:,1]=np.rint(255*(.84*visibility+.16*previous)).astype('uint8')
        shade=(1-.38*np.sqrt(ao))*(1-.36*sky)
        form=1+.36*up-.29*down
        gain=1.39*form*shade*(1+.95*(pleat-.5))
        def byte(a):
            return np.clip(a+.5,0,255).astype('uint8')
        color[band]=byte(color[band]*gain[...,None])
        shine[band,:,1]=byte(shine[band,:,1]*(.57+.64*visibility))
        shine[band,:,2]=byte(shine[band,:,2]*(.84+.14*visibility))
        # Leave the woven tangent detail intact; the larger wrinkles are
        # real surfaces whose normals are updated by fit().
    save("co",color)
    save("as",old)
    save("smdi",shine)
    copyfile(textures/(name+"_nohq.png"),output/(name+"_nohq.png"))


def build(bake, textures, out):
    out.mkdir(parents=True,exist_ok=True)
    data=dict(np.load(bake/"bag_mesh.npz"))
    rest_normals=data["corner_normal"].astype("f")
    fit(data)
    np.savez_compressed(out/"bag_mesh.npz",**data)
    finish(textures,shadow_maps(data,rest_normals),out/"tex")
