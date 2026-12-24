"""Check the shipped MLODs against the socket, hook seats and ACE settings."""
import re
import numpy as np
from build_sked_folds import lod
from build_talon_knuckles import ADDON
from build_talon_iv import MAT

ACE = ADDON.parent / "acme_sked_ace"
SCRIPT = (ACE/"functions/fn_talonPole.sqf").read_text()


def read(name):
    points, normals, faces, _, _ = lod((ADDON/f"talon_{name}.p3d").read_bytes(), 12)
    return np.asarray(points)[:, :3]*1000, np.asarray(normals), faces


def test_knuckle_bore():
    socket = re.search(r"private _socket = \[([^\]]+)\]", SCRIPT).group(1)
    center = np.array(list(map(float, socket.split(","))))[[0,2,1]]*1000
    np.testing.assert_allclose(center,[266.95,144.65,0],atol=.01)
    deck = read("open")[0]-center
    ring = deck[np.abs(np.linalg.norm(deck[:, [0,2]],axis=1)-7)<.01]
    assert len(ring[abs(ring[:,1])<.2]) >= 18
    post = read("iv_post")[0]
    pin = post[post[:,1] < -.5]
    assert ring[:,1].min() < pin[:,1].min() < -42
    assert np.linalg.norm(pin[:,[0,2]],axis=1).max() < 7
    assert post[abs(post[:,1])<.01,0].max() > 7


def test_travel_and_hooks():
    post, head = read("iv_post")[0], read("iv_head")[0]
    travel = re.search(r"private _height = ([.0-9]+) \+ ([.0-9]+) \* _step", SCRIPT)
    low, step = map(float, travel.groups())
    heights = (low + step * np.arange(28))*1000
    assert np.allclose(heights[[0,13,27]],[18.5*25.4,25*25.4,32*25.4])
    assert np.allclose(np.diff(heights),12.7)
    assert heights.max()+head[:,1].min() < 422.6-38
    assert heights.min()+head[:,1].min() > 0
    assert heights.min()-44 > post[:,1].max()
    assert abs(np.ptp(head[:,2])-8.86*25.4) < .1
    assert abs(head[:,1].max()) < .01
    for side in (-1,1):
        assert np.min(np.linalg.norm(head-[0,-36,side*91.972],axis=1)) < .5


def test_mesh():
    for part in ("iv_head","iv_post"):
        points,normals,faces = read(part)
        assert np.allclose(np.linalg.norm(normals,axis=1),1)
        for face,_,_,material in faces:
            assert material==MAT
            verts = points[[v[0] for v in face]]
            axis = normals[[v[1] for v in face]].mean(axis=0)
            assert np.dot(np.cross(verts[1]-verts[0],verts[2]-verts[0]),axis)>1.e-6


def test_talon_actions():
    cpp = (ACE/"Talon.hpp").read_text()
    assert cpp.count('#include "TalonPole.hpp"') == 2
    for name in ("ACME_Talon_Open","ACME_Talon_Occupied"):
        assert '#include "TalonPole.hpp"' in cpp.split('class '+name+':')[1].split('\n    };')[0]
    assert not re.search(r'ACME_SKED_',SCRIPT)
    assert 'isNull (_target getVariable [\'acme_talon_pole\',objNull])' in cpp


def test_height_action_and_request_routing():
    functions = ACE / "functions"
    menu = (functions / "fn_talonPoleMenu.sqf").read_text()
    assert menu.count('"Adjust IV Pole Height"') == 1
    assert all(s not in menu for s in ("poleLow", "poleMid", "poleHigh"))
    request = (functions / "fn_request.sqf").read_text()
    server = request.split("owner _actor != remoteExecutedOwner", 1)[1]
    assert server.count('if (_action == "poleHeight")') == 1
    route = server.split('if (_action == "poleHeight") exitWith {')[1].split("};")[0]
    assert "call acme_sked_fnc_talonPole" in route and "remoteExec" not in route
    ui = (functions / "fn_adjustPole.sqf").read_text()
    for event in ["MouseZChanged", "MouseButtonDown", "KeyDown"]:
        assert f'displayAddEventHandler ["{event}"' in ui
        assert f'displayRemoveEventHandler ["{event}"' in ui
