"""The carrier's own frame (the spec's, used in Blender) and the game builder's bag frame.

Spec frame, metres: A across (+ the wearer's left), D depth (0 at the back panel's outer face, + away from the
wearer), H up from the carrier's bottom. Builder bag frame (build_talon_carry_bag.py): x down his spine, y forward,
z to his left; the back panel's face at y = Y_IN, the carrier's bottom at x = BOTTOM, its middle at z = ZC.
The map is a reflection, so a face wound counter-clockwise from outside in the spec frame is wound clockwise from
outside in the bag frame, which is what a p3d wants: face corner order is kept as it is.
"""
import numpy as np

FLOOR = 0.004            # the carrier's bottom panel: the folded litter stands this far above H = 0
LITTER_AT_D = 0.085      # the folded litter's middle, from the back panel's outer face
SQUEEZE = (0.72, 0.80)   # the game's folded Talon is drawn this much slimmer (depth, width) inside the carrier


def spec_from_bag(P, B):
    P = np.asarray(P, float)
    return np.stack([P[..., 2] - B.ZC, B.Y_IN - P[..., 1], B.BOTTOM - P[..., 0]], -1)


def bag_from_spec(P, B):
    P = np.asarray(P, float)
    return np.stack([B.BOTTOM - P[..., 2], B.Y_IN - P[..., 1], P[..., 0] + B.ZC], -1)


def dir_spec_from_bag(N):
    N = np.asarray(N, float)
    return np.stack([N[..., 2], -N[..., 1], -N[..., 0]], -1)


def dir_bag_from_spec(N):
    N = np.asarray(N, float)
    return np.stack([-N[..., 2], -N[..., 1], N[..., 0]], -1)


def spec_from_talon(P, height):
    """The folded Talon's own model points (talon_folded.p3d: y from its handle end down) into the spec frame:
    handles up, standing on the carrier's floor, squeezed."""
    P = np.asarray(P, float)
    return np.stack([P[..., 2] * SQUEEZE[1], LITTER_AT_D + P[..., 0] * SQUEEZE[0], FLOOR + height - P[..., 1]], -1)
