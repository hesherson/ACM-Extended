"""B453: a casualty wrapped in the HPMK lies face up, whatever the body geometry of his pose says.

Four players, 2026-12-25, and again on B452 (2026-12-26, 2 of 2): the chest seal screen never opened on a casualty
in an HPMK with the chest exposed. ACME_fnc_chestSealActualSide knows a few lying poses by name; the wrapped pose
acme_litter_side is none of them, and its body geometry was read as "back". The casualty's owner then asked for a
roll "to the front" every 2.6 s (ACME_CS_frontBusy changed each time), the animation arbiter refused each one for a
wrapped casualty, readiness was never published, and the medic's wait gave up after 30 s.
"""
import pytest
from test_historical_chest_workspace import F, execute, setup, side_code

# points the geometry reads as "back": (head - pelvis) x (rightshoulder - leftshoulder) has a positive z
BACK = [[0, 0, 0], [0, 1, 0], [1, 0, 0], [0, 0, 0]]


def side(state, animations, cached):
    return (setup() + side_code() + f'ACME_interventionAnimations={animations}; _animation="acme_litter_side"; '
            f'private _points={BACK}; _patient setVariable ["ACME_CS_facing","{cached}"]; '
            f'_patient setVariable ["ACME_hpmk_state","{state}"]; '
            'private _side=[_patient,"front"] call ACME_fnc_chestSealActualSide; ')


@pytest.mark.parametrize('state', ['wrapped', 'exposed'])
@pytest.mark.parametrize('animations', ['true', 'false'])
@pytest.mark.parametrize('cached', ['front', 'back'])
def test_a_casualty_in_the_hpmk_lies_face_up(state, animations, cached):
    execute(side(state, animations, cached) + '[_side=="front","a wrapped casualty was read as lying on his front"] call _check;')


@pytest.mark.parametrize('state', ['', 'prepped'])
def test_nothing_changes_for_a_casualty_who_is_not_wrapped(state):
    # the sheet under him is not the shell: his pose is read as before, by its geometry or, with animations off, as stored
    execute(side(state, 'true', 'front') + '[_side=="back","the geometry is no longer read for an unwrapped casualty"] call _check;')
    execute(side(state, 'false', 'back') + '[_side=="back","the stored side is no longer used with animations off"] call _check;')
    execute(side(state, 'false', 'front') + '[_side=="front","the stored side is no longer used with animations off"] call _check;')


def test_the_wrapped_pose_is_decided_before_anything_else_is_read():
    text = (F / 'fn_chestSealActualSide.sqf').read_text(encoding='utf-8')
    wrapped = text.index('if ((_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]) exitWith {"front"};')
    assert text.index('if (isNull _patient) exitWith {_fallback};') < wrapped
    assert wrapped < text.index('ACME_interventionAnimations') < text.index('animationState _patient')
    # these are the states in which he is held in the wrapped pose and no animation is granted
    assert '(_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]' in (F / 'fn_hpmkPose.sqf').read_text(encoding='utf-8')
    arbiter = (F / 'fn_patientAnimRequest.sqf').read_text(encoding='utf-8')
    assert 'ACME_hpmk_state' in arbiter and '"wrapped"' in arbiter and '"exposed"' in arbiter
