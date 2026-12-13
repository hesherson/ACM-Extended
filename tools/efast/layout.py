"""Offline layout of the medic's view: where the chest box, the reach grips and the phone fall on the screen.
Uses the chest proof 2 measured (provider's SQF axes: right, forward, up) and the pinhole the proof checked
against the game (focal 720/fov px at 1920 wide)."""
import sys, re
from pathlib import Path
import numpy as np
PROOF = Path("F:/ACM-Extended/_review/efast-proof/tools")
sys.path.insert(0, str(PROOF))
import build_reach2 as R2
C = R2.chest_measured()
unit = R2.unit
HEAD = np.array([0.063, 0.826, 0.737]); EYE = np.array([0.001, 0.945, 0.809])
FWD = np.array([0.0, 1.0, 0.0])
def surf(th, v):
    return C["point"](th, v) + C["normal"](th, v) * R2.SKIN
boxC = surf(0, (R2.v_top(0) + R2.v_bot(0)) / 2)
def cam(P, tgt, fov, uph=FWD):
    d = unit(tgt - P); u = unit(uph - d * (uph @ d)); r = np.cross(d, u)
    f = 720 / fov
    def pr(X):
        rel = X - P; z = rel @ d
        return np.array([960 + f * (rel @ r) / z, 540 - f * (rel @ u) / z, z])
    return pr, d, u
def report(name, P, tgt, fov, phone=None, uph=FWD):
    pr, d, u = cam(P, tgt, fov, uph)
    pts = []
    for th in np.arange(-105, 106, 15):
        for v in (R2.v_top(th), R2.v_bot(th)):
            pts.append(pr(surf(th, v)))
    pts = np.array(pts)
    print("%s P %s d %s pitch %.0f fov %.2f" % (name, np.round(P, 3), np.round(d, 2), np.degrees(np.arcsin(-d[2])), fov))
    print("  box x %.0f..%.0f y %.0f..%.0f dist %.2f..%.2f" % (pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max(), pts[:, 2].min(), pts[:, 2].max()))
    for lab, th, v in (("notch", 0, R2.V_NOTCH), ("xiph", 0, R2.v_bot(0)), ("nearflank", 80, -0.05), ("farflank", -80, -0.05)):
        print("  %-9s %s" % (lab, np.round(pr(surf(th, v))[:2])))
    if phone is not None:
        print("  phone centre %s (z %.2f) ; size px ~%.0f" % (np.round(pr(phone)[:2]), pr(phone)[2], 720 / fov * 0.14 / pr(phone)[2]))
    for nm, X in (("head", HEAD), ("rsh", np.array([0.203, 0.726, 0.762])), ("lsh", np.array([-0.19, 0.726, 0.762]))):
        q = pr(X); print("  %-5s %s z %.2f" % (nm, np.round(q[:2]), q[2]))
if __name__ == "__main__":
    print("boxC", np.round(boxC, 3))
    d0 = unit(boxC - HEAD)
    old_phone = np.array([-0.0984, 0.7899, 0.4407])
    report("A(proof)", HEAD + d0 * 0.16 + [0, 0, 0.04], boxC, 0.75, old_phone)
    for ph in ([-0.34, 0.58, 0.40], [-0.30, 0.52, 0.36], [-0.36, 0.66, 0.42], [-0.32, 0.50, 0.30]):
        report("A phone %s" % ph, HEAD + d0 * 0.16 + [0, 0, 0.04], boxC, 0.75, np.array(ph))
    report("A fov.85", HEAD + d0 * 0.16 + [0, 0, 0.04], boxC, 0.85, np.array([-0.32, 0.52, 0.34]))
    report("A up6 fov.85", HEAD + d0 * 0.12 + [0, 0, 0.06], boxC, 0.85, np.array([-0.32, 0.52, 0.34]))
