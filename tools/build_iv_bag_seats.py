"""Add a spike socket to the ACE3 medical_treatment IVBag source meshes.
Pass the three ACE3 IVBag_{250,500,1000}ml.p3d MLODs, in that order.
Retains the ACE3 artwork, UVs, materials and camo selection.
"""
from pathlib import Path
import argparse
import numpy as np
from build_ventway_o2 import read, write

OUT = Path(__file__).resolve().parents[1] / "addons/acm_extended/models"

def build(path, volume):
    # The distant ACE visual LODs drop both outlet stems. At 296 points the
    # full bag can keep them at every distance where a spike is visible.
    visual = read(path)[0]
    points = np.array(visual["pts"])[:, :3]
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    points -= center
    visual["pts"] = [(*pt, row[3]) for pt, row in zip(points, visual["pts"])]
    prop = [b"#Property#", b"autocenter".ljust(64,bytes(1)) + b"0".ljust(64,bytes(1))]
    visual["tags"].append(prop)
    rim = points[(points[:,0] > 0) & (points[:,1] > points[:,1].max()-.002)]
    assert len(rim) == 7
    port = rim.mean(axis=0)
    # Recess the shoulder slightly into the mouth along its five-degree axis.
    port -= .0012 * np.array([.087156,.996195,0])
    memory = dict(flags=0, pts=[(*port,0)], nrm=[], faces=[], res=1e15,
                  tags=[[b"iv_port",bytes([1])],prop])
    write(OUT/f"IVBag_{volume}ml.p3d",[visual,memory])

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models",type=Path,nargs=3)
    for volume, path in zip((250,500,1000),parser.parse_args().models):
        build(path,volume)
