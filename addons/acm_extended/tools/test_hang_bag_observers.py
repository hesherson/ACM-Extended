"""Execute observer visual lifecycle with native object/rope creation simulated."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[3]


def execute(scenario):
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    s = (ROOT / 'addons/acm_extended/functions/fn_hangBagVisualSync.sqf').read_text()
    replacements = {
        '_rope setVariable ["ACME_ivLineBinding", [_objects, 3]];': '_binding = [_objects, 3];',
        '!isNull objectParent _medic': '_vehicle',
        'isNull _medic': '_nullMedic',
        'isNull _patient': '_nullPatient',
        'local _medic': '_local',
        'owner _medic': '(if (_server) then {_testOwner} else {0})',
        'clientOwner': '_client',
        'isServer': '_server',
        'alive _medic': '_alive',
        'hasInterface': '_interface',
        'createSimpleObject [_bagModel, [0,0,0], true]': '([_bagModel] call _create)',
        '_bag setObjectTexture [0,_bagTexture];': '_texture = _bagTexture;',
    }
    for a,b in replacements.items():
        s = s.replace(a,b)
    s = re.sub(r'\bisNull (_\w+)', r'(\1 isEqualTo objNull)', s)
    s = re.sub(r'\b_\w+ (?:allowDamage|hideObject|attachTo|disableCollisionWith) [^;]+;', '0;', s)
    s = re.sub(r'\bdetach _\w+;', '0;', s)
    s = re.sub(r'\bdeleteVehicle (_\w+);', r'_deleted pushBack \1;', s)
    code=r'''
        private _ok = true;
        private _medic = uiNamespace;
        private _patient = profileNamespace;
        private _interface = true;
        private _local = false;
        private _testOwner = 7;
        private _client = 8;
        private _server = false;
        private _alive = true;
        private _vehicle = false;
        private _nullMedic = false;
        private _nullPatient = false;
        private _created = [];
        private _deleted = [];
        private _destroyedRopes = [];
        private _handlers = [];
        private _waits = [];
        private _ropeArgs = [];
        private _binding = [];
        private _texture = "";
        private _hand = [];
        private _rotations = [];
        private _create = {_created pushBack (_this select 0); count _created};
        private _patientEnd = [];
        private _bagEnd = [];
        ACME_fnc_ivLineAnchor = {
            // B430: a fourth argument re-seats an existing helper (placement tuning) instead of making one
            if (count _this == 4) exitWith {_patientEnd = _this select [0,3]; _this select 3};
            if (count _this == 3) then {_patientEnd = +_this;} else {_bagEnd = +_this;};
            ["helper"] call _create
        };
        private _data = [_patient, "bag_model.p3d", "blood_500.paa", [1,2,3], "RightHand", [4,5,6],
            "RightHand", [0.018,0.018,0.015], [0.024348,0,0.284696], "ACME_IVLine_Rope_Blood", 3, 24, true];
        _medic setVariable ["ACME_hang_VisualEpisode", [1, true]];
        CBA_fnc_addPerFrameHandler = {_handlers pushBack [_this select 0, _this select 2, true]; count _handlers - 1};
        CBA_fnc_removePerFrameHandler = {(_handlers select (_this select 0)) set [2, false];};
        CBA_fnc_waitUntilAndExecute = {_waits pushBack _this;};
        BIS_fnc_setObjectRotation = {_rotations pushBack _this;};
        ACME_fnc_hangBagGrip = {_hand = [_this#2,_this#3]; [_this#0,_this#4] call BIS_fnc_setObjectRotation;};
        ACME_fnc_ivDripChamber = {[0.024348,0,0.284696]};
        ACME_fnc_ivSetLine = {_ropeArgs = _this; ["rope"] call _create};
        ACME_fnc_ivLineDestroy = {_destroyedRopes pushBack (_this select 0);};
        private _tick = {
            params [["_id", 0]];
            private _h = _handlers select _id;
            if (_h select 2) then {[_h select 1, _id] call (_h select 0);};
        };
        private _show = {[_medic, 1, "show", _data, 7] call ACME_fnc_hangBagVisualSync;};
        private _hide = {[_medic, 1, "hide"] call ACME_fnc_hangBagVisualSync;};
        private _check = {if !(_this select 0) then {_ok = false; diag_log ("BAG_FIX_FAIL " + (_this select 1));};};
        ACME_fnc_hangBagVisualSync = {''' + s + '};\n' + scenario + r'''
        diag_log (if (_ok) then {"BAG_FIX_OK"} else {"BAG_FIX_FAIL"});
    '''
    result=subprocess.run([vm,'--automated','--suppress-welcome','--no-execute-print','--no-work-print','--sqf',code],capture_output=True,text=True,timeout=15)
    output=result.stdout+result.stderr
    assert result.returncode==0 and '[ERR]' not in output and '[FAT]' not in output,output
    assert 'BAG_FIX_OK' in output and 'BAG_FIX_FAIL' not in output,output


def test_observer_creates_matching_bag_and_custom_line_only_once():
    execute('''
        call _show; call _show;
        [count _created == 4 && {count _handlers == 1}, "missing or duplicate objects"] call _check;
        [_texture == "blood_500.paa" && {_hand isEqualTo [[1,2,3], "RightHand"]}, "bag presentation mismatch"] call _check;
        [_patientEnd isEqualTo [_patient, [0.018,0.018,0.015], "RightHand"], "wrong IV site"] call _check;
        [_bagEnd isEqualTo [1, [0.024348,0,0.284696]], "wrong bag outlet"] call _check;
        [(_ropeArgs select [0,4]) isEqualTo [2,3,1,[0.024348,0,0.284696]], "rope did not join the helper origins"] call _check;
        [(_ropeArgs select 6) == "ACME_IVLine_Rope_Blood", "rope class mismatch"] call _check;
    ''')


@pytest.mark.parametrize('context',['_local = true; _client = 7;','_interface = false;'])
def test_holder_and_dedicated_server_do_not_create_duplicate_replicas(context):
    execute(context+' call _show; [count _created == 0, "unwanted replica"] call _check;')


def test_props_remain_through_lowering_then_hide_rejects_late_show():
    execute('''
        call _show;
        _medic setVariable ["ACME_hang_Active", false];
        [] call _tick;
        [count _deleted == 0, "props removed before lowering finished"] call _check;
        call _hide; call _show;
        [count _deleted == 3 && {count _destroyedRopes == 1} && {count _created == 4}, "hide/late show cleanup failed"] call _check;
    ''')


def test_old_hide_cannot_delete_new_hold():
    execute('''
        call _show;
        _medic setVariable ["ACME_hang_VisualEpisode", [2, true]];
        [_medic, 2, "show", _data, 7] call ACME_fnc_hangBagVisualSync;
        call _hide;
        [count _created == 8 && {count _deleted == 3} && {(_handlers select 1) select 2}, "old hide removed new props"] call _check;
    ''')


def test_joining_observer_waits_for_episode_before_creating_props():
    execute('''
        _medic setVariable ["ACME_hang_VisualEpisode", [-1, false]];
        call _show;
        [count _created == 0 && {count _waits == 1}, "JIP did not wait"] call _check;
        _medic setVariable ["ACME_hang_VisualEpisode", [1, true]];
        private _wait = _waits select 0;
        (_wait select 2) call (_wait select 1);
        [count _created == 4, "JIP did not create props"] call _check;
    ''')


def test_release_wins_over_pending_jip_show():
    execute('''
        _medic setVariable ["ACME_hang_VisualEpisode", [-1, false]];
        call _show; call _hide;
        _medic setVariable ["ACME_hang_VisualEpisode", [1, true]];
        private _wait = _waits select 0;
        (_wait select 2) call (_wait select 1);
        [count _created == 0, "late JIP recreated ended props"] call _check;
    ''')


@pytest.mark.parametrize('end',['_alive = false;','_server = true; _testOwner = 8;','_local = true;','_vehicle = true;','_nullPatient = true;','_nullMedic = true;'])
def test_abandoned_or_deleted_session_destroys_all_local_objects(end):
    execute('call _show; '+end+'''
        [] call _tick;
        [count _deleted == 3 && {count _destroyedRopes == 1}, "orphaned props"] call _check;
        [!((_handlers select 0) select 2), "orphaned handler"] call _check;
    ''')


def test_listen_server_observer_uses_server_owner_query():
    execute('_server = true; _client = 2; call _show; [count _created == 4, "listen server lost remote bag"] call _check;')


def test_locality_transfer_never_duplicates_the_original_holder_bag():
    execute('_local = true; call _show; [count _created == 0, "new owner created an abandoned bag"] call _check;')


def test_tuning_moves_both_remote_attachments_in_the_same_episode():
    execute('''
        call _show;
        _medic setVariable ["ACME_hang_VisualPlacement", [1, [9,8,7], [6,5,4], [0.01,0.02,0.03]]];
        [] call _tick;
        [_patientEnd isEqualTo [_patient,[0.01,0.02,0.03],"RightHand"] && {_hand isEqualTo [[9,8,7],"RightHand"]},
            "replica lost tuned bone or hand placement"] call _check;
        [count _created == 4 && {count _destroyedRopes == 0}, "tuning replaced the rope"] call _check;
    ''')
