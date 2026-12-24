"""Keep raised details, wear and material assignments consistent across litter states."""
from pathlib import Path
import sys
import re
import numpy as np
import pytest
from collections import Counter
sys.path.insert(0,str(Path(__file__).parent))
from talon_contact_uv import read,ADDON,ATLAS,material,FILES

def meshes(name):
    return [L for L in read(ADDON/(name+'.p3d'))[1] if L['res']<=4]

def signatures(L):
    return Counter((m,tuple(tuple(v[2:]) for v in vs)) for vs,_,t,m in L['faces']
                   if t==ATLAS or m in (material('rivet'),material('enamel')))

def test_folded_contact_maps():
    deck=meshes('talon_open')
    for i,L in enumerate(meshes('talon_folded')):
        # The wider storage bands have their own buckle widths, with the same face count.
        a,b=signatures(L),signatures(deck[i])
        assert Counter(m for m,_ in a.elements())==Counter(m for m,_ in b.elements())
        for delta in (a-b,b-a):
            assert all(m==material('buckle') for m,uv in delta)
    parts=Counter()
    for i in range(1,5):
        parts.update(signatures(meshes(f'talon_fold_{i}')[0]))
    assert parts==signatures(deck[0])

@pytest.mark.parametrize('name',FILES+['talon_fold_1','talon_fold_4'])
def test_atlas(name):
    for L in meshes(name):
        mapped=set()
        for vs,_,t,m in L['faces']:
            if t!=ATLAS: continue
            assert m in [material(n) for n in ('contact','buckle','grip')]
            for _,_,u,v in vs:
                assert 0<u<1 and 0<v<1
                if m==material('buckle'):assert u>.5 and v<.625
                if m==material('grip'):assert u<.5 and v>.5
            mapped.add(m)
        assert mapped
        if name.startswith('talon_strap_'):assert mapped=={material('buckle')}
        for _,k,buf in L['tags']:
            if k=='#UVSet#':
                uvs=np.frombuffer(buf,dtype='<f4',offset=4)
                assert np.array_equal(uvs,np.array([v[2:] for vs,*_ in L['faces'] for v in vs],np.float32).ravel())

def test_sole_location():
    for L in meshes('talon_open'):
        feet=set()
        for vs,_,t,m in L['faces']:
            if m!=material('contact'):continue
            if vs[0][2]<.5:
                idx={int(u*8) for _,_,u,v in vs}
                assert len(idx)==1
                feet.update(idx)
                for i,_,u,v in vs:
                    x,y,z,_=L['pts'][i]
                    assert .234<abs(x)<.256 and .53<abs(z)<.61
                    assert (2 if x>0 else 0)+(z>0) in idx
                    assert 0<v<.5
        assert feet==set(range(4))

def test_maps_resolve():
    for mat in ('hw','enamel','grip','buckle','mesh','web','seam','contact','rivet'):
        s=(ADDON/'data'/('talon_'+mat+'.rvmat')).read_text()
        for key in re.findall(r'texture = "acme_talon\\([^"]+)"',s):
            assert (ADDON/key.replace('\\','/')).is_file()

