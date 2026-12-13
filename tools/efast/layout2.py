import numpy as np, layout as L
d0 = L.unit(L.boxC - L.HEAD)
P = L.HEAD + d0 * 0.16 + [0, 0, 0.04]
LSH = np.array([-0.19, 0.726, 0.762])
for fov in (0.8,):
    pr, d, u = L.cam(P, L.boxC, fov)
    rows = []
    for x in np.arange(-0.42, -0.19, 0.02):
        for y in np.arange(0.44, 0.72, 0.02):
            for z in np.arange(0.26, 0.50, 0.02):
                X = np.array([x, y, z]); q = pr(X)
                reach = np.linalg.norm(X - LSH)
                if 250 < q[0] < 420 and 780 < q[1] < 880 and reach < 0.50:
                    rows.append((q[2], x, y, z, q[0], q[1], reach))
    rows.sort()
    for r in rows[:6] + rows[-12:]:
        print("fov %.2f z %.2f  X [%.2f %.2f %.2f] px (%.0f, %.0f) reach %.2f size %.0f" % (fov, r[0], r[1], r[2], r[3], r[4], r[5], r[6], 720 / fov * 0.14 / r[0]))
# what the casualty's right arm / ground is there: height of the chest near x=-0.33,y=0.56?
print("surf near flank th=84 v=0.09", np.round(L.surf(84, 0.09), 3), "th=60 v=.09", np.round(L.surf(60, 0.09), 3))
