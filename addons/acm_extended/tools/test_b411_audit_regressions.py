"""Regression cases for the six B411 audit repairs."""
import re

import pytest

import test_b291_infection as infection
from test_b213_respiration_observation import setup as breathing
from test_menu_death_lifecycle import ROOT, adapt, execute, read


@pytest.mark.parametrize("phase", range(8))
def test_bandaged_patient_survives_until_its_first_slice(phase):
    post = infection.code((infection.I / "XEH_postInit.sqf").read_text())
    execute(infection.setup() + post + f"ACM_infection_slicePhase={phase};" + '''
        _units=[];
        for "_i" from 1 to 8 do {
            CBA_missionTime=CBA_missionTime+0.25;
            [[],0] call (_handlers select 0 select 0);
        };
        [(_patient getVariable ["ACM_infection_Infection_EligibleTime",-1])>=4000,
            "first evaluation lost between slices"] call _check;
    ''')


def test_visible_assisted_breaths_at_zero_pulse():
    execute(breathing() + '''
        _patient setVariable ["ace_medical_heartRate",0];
        _patient setVariable ["ACM_breathing_RespirationRate",12];
        _bagging=true;
        [([_patient] call ACME_fnc_respirationRate)==12,"assisted breaths hidden"] call _check;
        _bagging=false;
        [([_patient] call ACME_fnc_respirationRate)==0,"stale rate shown"] call _check;
    ''')


def test_hazard_is_invariant_over_elapsed_time():
    expr = re.search(r"private _chanceThisStep = (.+?);", read("circHandle"))[1]
    execute("private _risk={params ['_torsChance','_dt'];"+expr+"};"+'''
        {
            private _hot=[_x,0.25] call _risk;
            private _cold=[_x,1] call _risk;
            [abs (_cold-(1-(1-_hot)^4)) < 0.000001,"cold risk differs"] call _check;
            [abs (_hot-_x)<0.000001,"changed reference probability"] call _check;
        } forEach [0,0.0004,0.0012,0.5,1];
    ''')


def test_bvm_requires_this_patients_pose_or_a_deliberate_bypass():
    src = read("bvmPose")
    ready = src[src.index('if (_what isEqualTo "ready")'):src.index('// (A deleted casualty')]
    execute('private _ready={private _what="ready";' + adapt(ready) + '};' + '''
        [!(call _ready),"refused pose still delivered a breath"] call _check;
        _medic setVariable ["ACME_bvmPoseBypass",_medic];
        [!(call _ready),"other patient's bypass accepted"] call _check;
        _medic setVariable ["ACME_bvmPoseBypass",_patient];
        [call _ready,"intentional bypass refused"] call _check;
        _medic setVariable ["ACME_bvmPose",[_patient,"head",1,[0,0,0,"slide"]]];
        [!(call _ready),"hands still approaching"] call _check;
        _medic setVariable ["ACME_bvmPose",[_patient,"head",1,[0,0,0,"hold"]]];
        [call _ready,"settled pose refused"] call _check;
    ''')


def test_last_charge_is_paid_next_source_or_room_air():
    native = (ROOT / "addons/breathing/functions/fnc_useOxygenTankReserve.sqf").read_text()
    # the fourth slot is an oxygen bottle held in hand
    native = native.replace('[uniformContainer _unit, vestContainer _unit, backpackContainer _unit, _unit getVariable ["ACME_nrb_handBottle",objNull]]', "[0,1,2,3]")
    native = native.replace("_container addMagazineAmmoCargo [_fullClass, -1, _charge]", "_charges set [_container,0]")
    native = native.replace("_container addMagazineAmmoCargo [_fullClass, 1, _newCount]", "_charges set [_container,_newCount]")
    execute("private _draw={"+adapt(native)+"};"+'''
        private _charges=[1,2]; private _empty=[]; private _kit=false; private _kitCharge=1;
        ace_common_fnc_addToInventory={_empty pushBack (_this select 1)};
        ACME_fnc_oxygenTankTypes={ [["m9","em9"],["d","ed"]] };
        ACME_fnc_oxygenTankCarried={
            private _i=_charges findIf {_x>0};
            if (_i==-1) exitWith {if (_kit) then {["M9","m9","em9",-1,-1]} else {[]}};
            [["M9","D"] select _i,["m9","d"] select _i,["em9","ed"] select _i,_i,_charges select _i]
        };
        efak_medical_fnc_drawCharge={
            if (_kitCharge==0 || {(_this select 1)!="m9"}) exitWith {-1};
            _kitCharge=_kitCharge-1;_kitCharge
        };
        [([_medic] call _draw) && {_charges isEqualTo [0,2]},"last M9 unit lost"] call _check;
        [([_medic] call _draw) && {_charges isEqualTo [0,1]},"D fallback failed"] call _check;
        [([_medic] call _draw) && {_empty isEqualTo ["em9","ed"]},"last D unit lost"] call _check;
        [!([_medic] call _draw),"empty supply paid breath"] call _check;
        _kit=true;
        [([_medic] call _draw) && {_kitCharge==0},"last kit charge lost"] call _check;
        [!([_medic] call _draw),"spent kit paid twice"] call _check;
    ''')
