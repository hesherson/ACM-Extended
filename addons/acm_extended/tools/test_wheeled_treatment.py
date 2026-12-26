"""Carrier pose dispatch. Mock only Arma's object hierarchy and animation engine."""
from test_menu_death_lifecycle import adapt, execute, read


def test_patient_follows_live_mount_and_dismount():
    predicate = read("patientOnCarrier").replace('isKindOf "ACME_WheeledLitterCarrier"', 'isEqualTo "wheels"')
    execute("ACME_fnc_patientOnCarrier={" + adapt(predicate) + "};" + """
        private _patient=profileNamespace;
        private _holder="wheels";
        acme_sked_fnc_holder={_holder};
        [!([_patient] call ACME_fnc_patientOnCarrier),"unloaded"] call _check;
        _patient setVariable ["acme_sked_litter",uiNamespace];
        [[_patient] call ACME_fnc_patientOnCarrier,"wheeled"] call _check;
        _holder="bearer";
        [!([_patient] call ACME_fnc_patientOnCarrier),"carried"] call _check;
        _holder="";
        [!([_patient] call ACME_fnc_patientOnCarrier),"ground"] call _check;
    """)


def test_reach_yields_to_movement_other_stances_and_disabled_animations():
    src = (read("carrierReach").replace("stance _medic", "_stance")
           .replace("speed _medic", "_speed").replace("_medic distance2D _patient", "0.7")
           .replace("objectParent _medic", "objNull").replace("alive _medic", "true")
           .replace('_medic playActionNow "ACME_CarrierReach";', '_hits=_hits+1;'))
    execute("ACME_fnc_carrierReach={" + adapt(src) + "};" + """
        private _medic=uiNamespace;
        private _patient=profileNamespace;
        private _hits=0;
        private _stance="PRONE";
        private _speed=0;
        ACME_fnc_animBlocked={false};
        ACME_fnc_medicAnimationReady={true};
        CBA_missionTime=100;
        [_medic,_patient] call ACME_fnc_carrierReach;
        _stance="STAND";
        _speed=3;
        [_medic,_patient] call ACME_fnc_carrierReach;
        _speed=0;
        ACME_interventionAnimations=false;
        [_medic,_patient] call ACME_fnc_carrierReach;
        [_hits==0,"interrupting stance or presentation preference"] call _check;
        ACME_interventionAnimations=true;
        [_medic,_patient] call ACME_fnc_carrierReach;
        [_medic,_patient] call ACME_fnc_carrierReach;
        [_hits==1,"duplicate gesture on handoff"] call _check;
        CBA_missionTime=102;
        [_medic,_patient] call ACME_fnc_carrierReach;
        [_hits==2,"next treatment never reached"] call _check;
    """)
