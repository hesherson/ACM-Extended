"""SKED bag art, worn versions, and placement invariants."""
from pathlib import Path
from collections import Counter
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).parent))
from build_sked_pack import ROOT,MAT,read

@pytest.mark.parametrize("model",["sked_pack","sked_slung","sked_slung_pack","sked_slung_vest","sked_slung_light_pack"])
def test_pack(model):
    _,lods=read(ROOT/(model+'.p3d'))
    assert [L['res'] for L in lods[:5]]==[0,1,2,3,10000]
    if model!='sked_pack':
        assert len(lods)==6 and np.isclose(lods[-1]["res"],1e15)
        assert {"pad_origin","pad_x","pad_y","pad_z"} <= {n for _,n,_ in lods[-1]["tags"]}
        for level in lods[:5]:
            count=len(level["pts"])
            def weights(name):
                data=next(data for _,key,data in level["tags"] if key==name)
                assert len(data)==count+len(level["faces"])
                raw=np.frombuffer(data,dtype="u1",count=count).astype(int)
                return np.where(raw==0,0,257-raw)
            crown=weights("pad_crown")
            assert np.max(crown)>225 and np.any((crown>15)&(crown<200))
            assert np.all(np.abs(weights("pack_root")+weights("roll")+crown-256)<=1)
            # Only the shoulder arc and its binding should follow the arm.
            assert np.count_nonzero(crown)<count*.22
            if level["res"]<10000:
                for vs,*_ in level["faces"]:
                    if any(v[2]*4096>3904 for v in vs):
                        assert all(crown[v[0]]==0 for v in vs)
        assert all(any(k=='#Property#' and b.startswith(b'autocenter\0') and b[64:65]==b'0' for _,k,b in L['tags']) for L in lods)
    else:
        assert any({'center','ground'}<={k for _,k,_ in L['tags']} for L in lods)
    for i,L in enumerate(lods[:5]):
        p=np.asarray(L['pts'])[:,:3]
        n=np.asarray(L['nrm'])
        assert np.isfinite(p).all() and np.isfinite(n).all()
        assert np.allclose(np.linalg.norm(n,axis=1),1,atol=.001)
        assert len(p)<45000
        tri=np.array([[vs[0][0],vs[j][0],vs[j+1][0]] for vs,*_ in L['faces'] for j in range(1,len(vs)-1)])
        a,b,c=p[tri].transpose(1,0,2)
        assert np.linalg.norm(np.cross(b-a,c-a),axis=1).min()>1e-11
        if i==4:
            # Both the side harness and the pockets must contribute to the shadow.
            assert len(tri)>400
            if model=='sked_pack':
                assert np.ptp(p[:,2])>.44 and p[:,1].max()>.298
            edges=Counter((j,k) for x,y,z in tri for j,k in [(x,y),(y,z),(z,x)])
            assert all(count==1 and edges[k,j]==1 for (j,k),count in edges.items())
            assert (a*np.cross(b,c)).sum()<0
            continue
        assert all((t,m)==MAT for vs,_,t,m in L['faces'])
        uv=np.array([v[2:] for vs,*_ in L['faces'] for v in vs])
        if i==0:
            # Both die-cast pulls and the alternating teeth must survive export.
            assert (uv[:,0]*4096>2005).sum()>1500
            assert np.sum((uv[:,0]*4096>=1818)&(uv[:,0]*4096<1838))>7200
            if model=='sked_pack':
                # A half-turn in the seam correspondence inverted both caps.
                cap=(p[tri,0].min(1)>.400)|(p[tri,0].max(1)<-.400)
                assert np.linalg.norm(a[cap]-b[cap],axis=1).max()<.105
        assert (uv>0).all() and (uv<1).all()
        stored=next(b for _,k,b in L['tags'] if k=='#UVSet#')
        assert np.array_equal(uv.ravel(),np.frombuffer(stored,dtype='<f4',offset=4))
        assert ((uv[:,0]<.225)&(uv[:,1]<.56)).any()
        # Pocket face and side gusset share the complete perimeter, even
        # where their UVs split. A separate piping rod must never bridge a gap.
        edge_uses=Counter()
        front=Counter()
        for vs,*_ in L['faces']:
            ids=[v[0] for v in vs]
            edges=[tuple(sorted(e)) for e in zip(ids,ids[1:]+ids[:1])]
            edge_uses.update(edges)
            if all(v[2]*4096<930 for v in vs):front.update(edges)
        seams=[edge for edge,n in front.items() if n==1]
        assert len(seams)==4*([40,24,14,8][i]+[56,31,17,9][i])
        assert all(edge_uses[x]==2 for x in seams)
        if model=='sked_pack':
            assert -.004<p[:,1].min()<.006
            # The packed top stands proud of the seam, without moving
            # the foot or shoulder attachment. Check every visual LOD.
            assert .913<np.ptp(p[:,0])<.926
            cap=p[p[:,0]>.395]
            assert cap[:,0].max()>.471
            assert cap[:,1].max()>.258
            assert .45<np.ptp(p[:,2])<.52

def test_assets():
    for name in ['sked_cordura_as.paa','sked_cordura_dt.paa','sked_cordura_co.paa','sked_cordura_nohq.paa','sked_cordura_smdi.paa','sked_cordura.rvmat','ui/sked_bag_x_ca.paa','ui/sked_packed_ca.paa']:
        assert (ROOT/'data'/name).stat().st_size>1024
    src=ROOT.parent/'acme_sked_ace'
    cfg=(src/'config.cpp').read_text(encoding='utf8')
    assert 'class ACME_SKEDCarryBag: ACME_TalonCarryBag' in cfg
    for op in ['Sling','Store','Ground','SetDown']:
        assert "['can"+op+"', _player" in cfg and "['"+op+"', _player" in cfg
    bag=(src/'functions/fn_skedBag.sqf').read_text()
    assert 'remoteExecutedOwner != 2' in bag
    assert 'typeOf _target == "ACME_SKED_Pack"' in bag
    assert 'secondaryWeapon _unit == ""' in bag


def test_top_weave_planar_and_full_density():
    L=read(ROOT/'sked_pack.p3d')[1][0]
    cap=[v for vs,*_ in L['faces'] for v in vs if 950<v[2]*4096<1665 and v[3]*2048>1460]
    assert cap
    p=np.array(L['pts'])[[v[0] for v in cap],:3]*1000
    uv=np.array([v[2:] for v in cap])*[4096,2048]
    np.testing.assert_allclose(uv[:,0],1294-2.32*p[:,2],atol=.001)
    np.testing.assert_allclose(uv[:,1],1750+2.32*(p[:,1]-133),atol=.001)
    assert min(np.ptp(uv,axis=0))>440


@pytest.mark.parametrize("role",[1,2,3,4])
def test_worn_webbing_turns_inboard_before_elbow(role):
    from build_sked_pack import Bag
    bag=Bag(0,role)
    # The two main runs meet at the adjuster. Test their centrelines
    # before the export rotation, in the standing torso frame (mm).
    runs=[]
    bag.band=lambda line,*args,**kwargs:runs.append(np.array(line)@bag.rot.T+bag.origin)
    bag.rod=lambda *args,**kwargs:None
    bag.shadow=True
    bag.harness()
    upper,lower=runs[:2]
    np.testing.assert_allclose(upper[-1],lower[0])
    assert upper[:,0].min() < -140
    side=lower[(lower[:,1]<-35)&(lower[:,1]>-155)]
    assert len(side)>=2 and side[:,2].max() < -43
    assert side[:,0].max()<170


@pytest.mark.parametrize("asset,dimensions",[
    ("acme_talon/data/talon_carry_bag_x_ca.paa",(512,256)),
    ("acme_sked/data/ui/sked_bag_x_ca.paa",(512,256)),
    ("burns/ui/cream.paa",(256,256)),
])
def test_arsenal_picture_aspect(asset,dimensions):
    import struct
    buf=(ROOT.parent/asset).read_bytes()
    pos=2
    while buf[pos:pos+4]==b"GGAT":
        pos+=12+struct.unpack_from("<I",buf,pos+8)[0]
    pos+=2+struct.unpack_from("<H",buf,pos)[0]
    width,height=struct.unpack_from("<HH",buf,pos)
    assert (width & 0x7fff,height)==dimensions

@pytest.mark.parametrize("state",["open","wrapped","hoist_shell"])
def test_sked_head_finish(state):
    import struct
    from build_sked_head_finish import FINISH, MAT
    from build_sked_folds import components
    for level in read(ROOT/("sked_"+state+".p3d"))[1][:3]:
        pts,faces=level["pts"],level["faces"]
        groups=[c for c in components(faces) if c[0][2]==FINISH]
        count=144 if level["res"]<1 else 50
        assert len([c for c in groups if len(c)==count])==3
        assert all(f[3]==MAT for group in groups for f in group)
        for _,key,data in level["tags"]:
            if not key.startswith("#"):
                assert len(data)==len(pts)+len(faces)
            if key=="#UVSet#":
                assert data[4:]==b"".join(struct.pack("<ff",*v[2:]) for vs,*_ in faces for v in vs)


def test_sked_harness_hardware_and_mesh():
    for name in ["sked_pack","sked_slung","sked_slung_pack","sked_slung_vest","sked_slung_light_pack"]:
        level=read(ROOT/(name+".p3d"))[1][0]
        x=np.array([v[2] for vs,*_ in level["faces"] for v in vs])*4096
        assert np.count_nonzero((x>=3904)&(x<3964))>500  # moulded adjusters
        assert np.count_nonzero((x>=1840)&(x<1920))>300  # pad underside

@pytest.mark.parametrize("role",range(5))
def test_sewn_strap_frames(role):
    from build_sked_pack import Bag
    bag=Bag(0,role)
    bag.trunk()
    band=bag.band
    straps=[]
    def inspect(line,out,width,thick,pad=False,start=None,finish=None):
        if pad:
            t=np.gradient(line,axis=0)
            w=np.cross(out,t)
            w/=np.linalg.norm(w,axis=1)[:,None]
            assert (w[1:]*w[:-1]).sum(axis=1).min()>.86
            if role == 0:
                # Mirrored resting straps rise from the stitched tabs.
                # Their tan exterior must crest above the grey mesh.
                peak = np.argmax(np.asarray(line)[:,1])
                up = np.cross(t[peak], w[peak])
                assert up[1]/np.linalg.norm(up) > .95
                assert abs(w[peak,2]) > .94
                assert line[peak][1] - line[0][1] > 30
            if role in (2,4) and width==55:
                # In the spine frame +X points down and +Z is outboard.
                # Keep the foam pitched across the stock backpack pad:
                # raising the whole strip to clear it leaves an air gap.
                path=np.array(line)@bag.rot.T+bag.origin
                i=path[:,0].argmin()
                edge=bag.rot@w[i]*width
                if edge[2]<0:edge=-edge
                assert 20<edge[0]<38
                assert -158<path[i,0]<-139
                assert -54<path[i,2]<-32
                assert -201<path[0,1]<-172
            straps.append(width)
        band(line,out,width,thick,pad,start,finish)
    bag.band=inspect
    bag.harness()
    assert len(straps)==2
    # Each stitched tongue shares a perimeter with the webbing fold.
    # Check edge connectivity across UV islands, not just proximity.
    stitched=Counter()
    other=Counter()
    for ids,uv in zip(bag.f,bag.tex):
        edges=[tuple(sorted(e)) for e in zip(ids,ids[1:]+ids[:1])]
        (stitched if all(u>3968 for u,v in uv) else other).update(edges)
    assert sum(n==1 and other[e]==1 for e,n in stitched.items())>=100


def test_packed_cloth_bake(tmp_path):
    """Check the final compressed textures, away from print and edge seams."""
    from PIL import Image
    from build_talon_carry_bag import paa_convert

    def green(kind):
        name = "sked_cordura_" + kind
        path = tmp_path / (name + ".png")
        paa_convert(ROOT / "data" / (name + ".paa"), path)
        with Image.open(path) as source:
            assert source.size == (4096, 2048)
            return np.asarray(source.getchannel("G"), dtype=float)

    ao = green("as")
    color = green("co")
    # Both faces must have relief even in diffuse light, with the deepest
    # contact concealed under the storm flap, away from the printed fabric.
    for y in (slice(66, 1100), slice(1230, 1970)):
        panel = ao[y, 560:870]
        assert np.ptp(np.percentile(panel, [5, 95])) > 40
        assert np.median(ao[y, 450:475]) < np.median(panel) - 110
    lower = color[1230:1970, 560:870]
    assert np.ptp(np.percentile(lower, [5, 95])) > 23
    assert np.median(ao[300:1600, 1850:1910]) > 245  # shared mesh strip
