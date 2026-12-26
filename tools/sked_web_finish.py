"""Short radiused bead left on the cut end of nylon webbing."""
import numpy as np

MATERIAL=rb"acme_sked\data\sked_seal.rvmat"
DARK=rb"#(argb,8,8,3)color(0.047,0.043,0.039,1,co)"
BROWN=rb"#(argb,8,8,3)color(0.20,0.13,0.069,1,co)"


def sealed(rings):
    """Ease the last two millimetres up to a small fused lip."""
    first,last=rings[-2:]
    axis=last.mean(0)-first.mean(0)
    run=min(.00235,.74*np.linalg.norm(axis))
    out=list(rings[:-1])
    for f,scale in [(0.,1.),(.48,1.19),(.75,1.27),(1.,.78)]:
        q=last+(first-last)*((1.-f)*run/np.linalg.norm(axis))
        # Thickness edges are the shorter pair in either exporter.
        pair=[1,0,3,2] if np.linalg.norm(q[0]-q[1])<.01 else [3,2,1,0]
        q=q+(scale-1.)*.5*(q-q[pair])
        # A heat cut recedes a little farther at one selvage and
        # pools on the opposite corner. Keep the measured centreline.
        skew=np.array([-1.,-1.,1.,1.] if pair[0]==1 else [-1.,1.,1.,-1.])
        q+=np.outer(skew,axis/np.linalg.norm(axis))*(.00034*f)
        out.append(q)
    return np.asarray(out)


def finish(faces, tan):
    # Last three intervals (four sides apiece) and the actual cut face.
    for i in [*range(len(faces)-14,len(faces)-2),len(faces)-1]:
        v,flags,_,_=faces[i]
        faces[i]=(v,flags,BROWN if tan else DARK,MATERIAL)
