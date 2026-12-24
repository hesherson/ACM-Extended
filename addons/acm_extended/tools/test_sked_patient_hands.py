"""Check the shipped bare SKED pose against the scan and the two surfaces beside a hand."""
import json
import re
import sys

import numpy as np
import pytest

from test_menu_death_lifecycle import ROOT, adapt, execute

sys.path.insert(0, str(ROOT / "tools"))
import build_litter_poses as poses
import build_sked_strap_hpmk as straps
import litter_body


def read_pose(name):
    bones, frames = poses.read_rtm(poses.OUTPUT / f"acme_litter_{name}.rtm")
    assert len(frames) == 2
    np.testing.assert_array_equal(frames[0], frames[1])
    return dict(zip(map(str.lower, bones), frames[0]))


def test_both_sked_fits_share_the_supported_torso_and_leg_pose():
    shared, sked = read_pose("sked_covered"), read_pose("sked")
    movable = set(poses.tree("leftforearm") + poses.tree("rightforearm"))
    assert shared.keys() == sked.keys()
    for bone in shared.keys() - movable:
        np.testing.assert_array_equal(sked[bone], shared[bone])
    for side in ("left", "right"):
        bone = side + "forearm"
        np.testing.assert_allclose(poses.joint(sked, bone), poses.joint(shared, bone), atol=1e-6)


@pytest.mark.parametrize("name", ["sked", "sked_covered"])
def test_loaded_pelvis_and_heel_heights(name):
    old, fitted = read_pose("side"), read_pose(name)
    def rise(bone):
        return poses.joint(fitted,bone)[2]-poses.joint(old,bone)[2]
    # At +65 mm the underside capture still showed the pelvis through the sheet.
    assert .075 < rise("pelvis") < .095
    for side in ("left","right"):
        assert abs(rise(side+"foot")) < .018


def hand_samples(pose, side):
    """Sample the fleshy palm and each digit, including the tip past the last joint."""
    wrist = poses.joint(pose, side + "hand")
    for finger in poses.FINGERS:
        joints = [poses.joint(pose, f"{side}hand{finger}{i}") for i in (1, 2, 3)]
        tip = joints[-1] + .018 * poses.unit(joints[-1] - joints[-2])
        for start, end, radius in zip([wrist] + joints, joints + [tip], (.014, .009, .008, .007)):
            for point in np.linspace(start, end, 7):
                yield point, radius


def triangles(path, material=None):
    points, _, faces, _ = straps.talon.read_lod0(path)
    indices = []
    for vertices, _, _, rvmat in faces:
        if material and material not in rvmat:
            continue
        for i in range(1, len(vertices) - 1):
            indices.append([vertices[j][0] for j in (0, i, i + 1)])
    return np.asarray(points)[:, :3][indices]


def surface_distance(point, mesh):
    # Only nearby triangles can violate the hand allowance. Project onto a face
    # when the projection is inside, otherwise use the closest of its three edges.
    low, high, faces = mesh
    near = faces[np.all((low <= point + .04) & (high >= point - .04), axis=1)]
    if not len(near):
        return .04
    a, b, c = near.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    norm = np.linalg.norm(normal, axis=1)
    inside = norm > 1e-10
    distances = []
    for start, end in ((a, b), (b, c), (c, a)):
        edge, delta = end - start, point - start
        t = np.sum(delta * edge, axis=1) / np.maximum(np.sum(edge * edge, axis=1), 1e-20)
        distances.append(np.linalg.norm(delta - edge * np.clip(t, 0, 1)[:, None], axis=1))
        inside &= np.sum(np.cross(edge, delta) * normal, axis=1) >= 0
    height = np.abs(np.sum((point - a) * normal, axis=1)) / np.maximum(norm, 1e-20)
    return np.min(np.where(inside, height, np.min(distances, axis=0)))


@pytest.mark.parametrize("side,sign", [("left", 1), ("right", -1)])
def test_thigh_shell_and_pelvic_strap_clearance(side, sign):
    pose = read_pose("sked")
    origin, _, left, _ = poses.body_frame(pose)
    # The old scan includes hands. Use the unobstructed thigh rows beyond the
    # fingertips, expanded by half a scan cell, as a lateral thigh envelope.
    scan = json.loads(litter_body.SCAN.read_text())
    step = scan["across_step"]
    edge = max(sign * (scan["across_first"] + i * step) for station in scan["stations"]
               if -.33 <= station["along"] <= -.25 for i, z in enumerate(station["up"]) if z >= 0) + step / 2
    meshes = []
    for faces in (triangles(straps.SOURCE, b"sked_hdpe.rvmat"),
                  triangles(straps.ROOT / "sked_strap_pelvis_bare.p3d")):
        meshes.append((faces.min(axis=1), faces.max(axis=1), faces))
    # Apply fn_align's head-pelvis yaw and chest/bed offsets before comparing
    # to the SKED model (P3D axes are across, up, along).
    axis = poses.unit((poses.joint(pose, "head") - poses.joint(pose, "pelvis")) * [1, 1, 0])
    across = [axis[1], -axis[0], 0]
    cfg = (ROOT / "addons/acme_sked/config.cpp").read_text()
    chest_x, chest_y = map(float, re.search(r"acmeLitterChest\[\] = \{([^}]+)\}", cfg)[1].split(","))
    bed = float(re.search(r"acmeLitterBedHeight = ([\d.]+)", cfg)[1])
    gaps = []
    for point, radius in hand_samples(pose, side):
        chest = point - poses.joint(pose, "spine3")
        model = np.array([chest @ across + chest_x, point[2] + bed, chest @ axis + chest_y])
        gaps.append([sign * ((point - origin) @ left) - edge - radius,
                     *(surface_distance(model, mesh) - radius for mesh in meshes)])
    minimum = np.min(gaps, axis=0)
    print(f"{side} estimated thigh, shell, strap clearance (mm): {minimum * 1000}")
    assert np.all(minimum >= .004), minimum


def test_sked_pose_assignment():
    sked = ROOT / "addons/acme_sked_ace"
    config = (ROOT / "addons/acme_sked/config.cpp").read_text()
    talon = (sked / "Talon.hpp").read_text()
    def configured(text, key="acmeLitterPose"):
        return re.search(key + r' = "([^"]+)"', text)[1]
    # each litter has its own pose, and one for a casualty in an HPMK shell
    assert configured(config) == "ACME_Litter_Side_SKED"
    assert configured(config, "acmeLitterCoveredPose") == "ACME_Litter_Side_SKED_Covered"
    assert configured(talon) == "ACME_Litter_Talon"
    assert configured(talon, "acmeLitterCoveredPose") == "ACME_Litter_Side"
    moves = (sked / "config.cpp").read_text()
    for state, name in (("ACME_Litter_Side_SKED", "sked"), ("ACME_Litter_Side_SKED_Covered", "sked_covered"),
                        ("ACME_Litter_Talon", "talon")):
        assert (rf'class {state}: ACME_Litter_Side {{ file = "\acme_sked_ace\anim\acme_litter_{name}.rtm";') in moves
        assert (sked / f"anim/acme_litter_{name}.rtm").is_file()
    code = (sked / "functions/fn_patientPose.sqf").read_text()
    code = code.replace('vest _patient', '_vest').replace('getText (configOf _litter >> (["acmeLitterPose","acmeLitterCoveredPose"] select _wrapped))', '([_configured,_covered] select _wrapped)')
    code = code.replace('isClass (_states >> _pose)', '(_pose in _available)')
    code = code.replace('isClass (_states >> "ACME_Litter_Side")', '("ACME_Litter_Side" in _available)')
    execute('private _resolve = {' + adapt(code) + '};' + f'''
        private _configured = "{configured(config)}";
        private _covered = "{configured(config, "acmeLitterCoveredPose")}";
        private _available = [_covered, _configured, "{configured(talon)}", "ACME_Litter_Side", "Custom", "ACM_LyingState", "unconsciousfaceup"];
        private _vest = "";
        private _litter = uiNamespace;
        [([_patient, _litter] call _resolve) == _configured, "bare placement"] call _check;
        _patient setVariable ["acme_sked_litter", _litter];
        [([_patient] call _resolve) == _configured, "secured guard"] call _check;
        {{
            _vest = _x;
            [([_patient] call _resolve) == _covered, "HPMK vest"] call _check;
        }} forEach ["ACME_HPMK_Worn", "ACME_HPMK_Worn_Sked", "ACME_HPMK_Worn_Open", "ACME_HPMK_Worn_Open_Sked", "ACME_HPMK_Worn_T1", "ACME_HPMK_Worn_Sked_T4"];
        _vest = "";
        // B443: wrapped, he is held in the one pose the shell is made for, whatever the litter or the setting says
        {{
            _patient setVariable ["ACME_hpmk_state", _x];
            [([_patient] call _resolve) == "ACME_Litter_Side", "HPMK state"] call _check;
            acme_sked_patientAnim = "Custom";
            [([_patient] call _resolve) == "ACME_Litter_Side", "HPMK state under a mission override"] call _check;
            acme_sked_patientAnim = "";
        }} forEach ["wrapped", "exposed"];
        _patient setVariable ["ACME_hpmk_state", ""];
        acme_sked_patientAnim = "Custom";
        [([_patient] call _resolve) == "Custom", "mission override"] call _check;
        acme_sked_patientAnim = "";
        _configured = "{configured(talon)}"; _covered = "{configured(talon, "acmeLitterCoveredPose")}";
        [([_patient] call _resolve) == _configured, "Talon"] call _check;
        _vest = "ACME_HPMK_Worn";
        [([_patient] call _resolve) == _covered, "HPMK vest on a Talon"] call _check;
        _vest = "";
        _patient setVariable ["acme_sked_litter", objNull];
        [([_patient] call _resolve) == "ACME_Litter_Side", "unassigned fallback"] call _check;
    ''')
