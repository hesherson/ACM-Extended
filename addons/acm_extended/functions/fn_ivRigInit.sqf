// In slot coordinates the cord runs along X through the origin. The clip's upper
// inner face is 34.214 mm high at Y = -8 mm. Seat it on the 2 mm cord radius.
ACME_ivRigClipOffset = [0,0.008,-0.032214];
// A child of a simulation-disabled slot can keep its old world position after
// setPosASL moves the slot. Swinging bags receive a fresh pose on every step.
// For a resting prop, compare against the current slot transform on each tick.
ACME_ivRigSeat = {
    params ["_slot","_prop","_offset","_up",["_watch",false]];
    _prop attachTo [_slot,_offset];
    _prop setVectorDirAndUp [[0,1,0],_up];
    if (!_watch) exitWith {};
    [{
        params ["_mount","_pfh"];
        _mount params ["_slot","_prop","_offset"];
        if (isNull _slot || {isNull _prop} || {attachedTo _prop isNotEqualTo _slot}) exitWith {
            [_pfh] call CBA_fnc_removePerFrameHandler;
        };
        private _target = _slot modelToWorldVisualWorld _offset;
        if ((getPosWorldVisual _prop) vectorDistance _target > 0.00075) then {
            _mount call ACME_ivRigSeat;
        };
    },0.05,[_slot,_prop,_offset,_up]] call CBA_fnc_addPerFrameHandler;
};
ACME_ivRigQuantumCompatible = {
    params ["_set"];
    (_set param [8,"yset"]) in ["single","blood","yset","poleRecovered"] &&
        {(([_set] call ACME_fnc_ivPreparedContents) findIf {(_x#0) in ["blood","plasma"]}) >= 0}
};
if (isServer) then {
    ACME_ivRig_draws = [];
    ACME_ivRig_spans = [];
    ["ACME_ivRigCommand",{_this call ACME_fnc_ivRigServer}] call CBA_fnc_addEventHandler;
    [{
        ACME_ivRig_draws = ACME_ivRig_draws select {
            _x params ["_unit","_anchor","_until"];
            if (isNull _anchor || {isNull (_anchor getVariable ["ACME_ivRigDrawing",objNull]) && {!isNull (_anchor getVariable ["ACME_ivRigRoot",objNull])}}) then {false} else {
                private _keep = alive _unit && {isPlayer _unit} && {isNull objectParent _unit} && {!(_unit getVariable ["ACE_isUnconscious",false])} && {serverTime < _until};
                if (!_keep) then {if (!isNull _unit) then {_unit setVariable ["ACME_ivRigPending",nil,true];}; deleteVehicle _anchor;};
                _keep
            };
        };
        ACME_ivRig_spans = ACME_ivRig_spans select {!isNull ((_x select 0) select 0)};
        {
            _x params ["_objects","_nodes"];
            private _last = count _objects - 1;
            private _fractions = _x param [2,[]];
            if (_fractions isEqualTo []) then {
                private _start = _nodes select 0;
                private _width = _start distance2D (_nodes select _last);
                _fractions = _nodes apply {(_start distance2D _x) / _width};
                _x set [2,_fractions];
            };
            private _loads = [];
            for "_i" from 1 to (_last - 1) do {
                private _hook = _objects#_i;
                if (!isNull (_hook getVariable ["ACME_ivRigPrimary",objNull]) || {!isNull ((_hook getVariable ["ACME_ivStand_slots",[objNull]])#0)}
                    || {((_hook getVariable ["ACME_ivStand_staged",[[]]])#0) isNotEqualTo []}) then {_loads pushBack (_fractions select _i);};
            };
            for "_i" from 1 to (_last - 1) do {
                private _hook = _objects#_i;
                // A point load bends both arms of the span, including the empty slots between it and each pin.
                private _z = 0;
                private _t = _fractions select _i;
                {
                    _z = _z + ((_t / _x) min ((1 - _t) / (1 - _x)));
                } forEach _loads;
                _z = 0.065 * _z / (count _loads max 1);
                private _target = (_nodes select _i) vectorDiff [0,0,_z];
                private _cur = getPosASL _hook;
                if (_cur vectorDistance _target > 0.001) then {_hook setPosASL (_cur vectorAdd ((_target vectorDiff _cur) vectorMultiply 0.35));};
            };
        } forEach ACME_ivRig_spans;
    },0.15] call CBA_fnc_addPerFrameHandler;
};
if (!hasInterface) exitWith {};
private _place = ["ACME_IVCordPlace","Set up 550 cord","\acm_extended\ui\actions\rig_setup_ca.paa",{
    [_player] call ACME_fnc_ivRigControls;
},{
    isNil "ACME_ivRigControl" && {isNull objectParent _player} && {missionNamespace getVariable ["ACME_sys_hang",true]}
}] call ace_interact_menu_fnc_createAction;
["CAManBase",1,["ACE_SelfActions","ACE_Equipment"],_place,true] call ace_interact_menu_fnc_addActionToClass;

// Every position on a span has its own hook ledger. Choose the centre first,
// then the closest free clip within reach of the medic.
ACME_ivRigFreeClip = {
    params ["_target","_player",["_setId",""]];
    private _root = _target getVariable ["ACME_ivRigRoot",objNull];
    private _nodes = _root getVariable ["ACME_ivRigNodes",[]];
    private _hooks = _nodes select {_x isKindOf "ACME_IVCarabiner" && {eyePos _player vectorDistance getPosWorld _x <= (getNumber (configFile >> "CfgVehicles" >> "ACME_IVRigAnchor" >> "ACME_placementReach") + .25)} && {[_x] call ACME_ivStand_freeHookCode}};
    if (_setId != "") then {
        private _sets = _player getVariable ["ACME_preparedIVSets",[]];
        private _paired = _sets findIf {(_x#0) == _setId && {(_x param [3,""]) != ""}};
        if (_paired >= 0) then {_hooks = _hooks select {[_x,true,true] call ACME_fnc_ivRigPair}};
    };
    if (_hooks isEqualTo []) exitWith {objNull};
    private _middle = getPosWorld (_nodes select (floor ((count _nodes)/2)));
    ([_hooks,[],{_middle vectorDistance getPosWorld _x},"ASCEND"] call BIS_fnc_sortBy) select 0;
};
private _prep = ["ACME_IVCordPrep","Set up IV bag", "\acm_extended\ui\actions\iv_prepare_ca.paa", {
    [_player,_target,"leftarm"] call ACM_circulation_fnc_openTransfusionMenu;
},{
    !dialog && {missionNamespace getVariable ["ACME_sys_hang",true]} &&
    {(if (_target isKindOf "Land_IntravenStand_01_base_F") then {
            ([_target] call ACME_fnc_ivStandFreeSlots) isNotEqualTo []
        } else {!isNull ([_target,_player] call ACME_ivRigFreeClip)})}
}] call ace_interact_menu_fnc_createAction;
ACME_ivStand_prepareAction = _prep;
{[_x,0,["ACE_MainActions"],_prep] call ace_interact_menu_fnc_addActionToClass;} forEach ["ACME_IVRigAnchor","ACME_IVCarabiner"];
private _stage = ["ACME_IVCordStage","Stage IV bag on cord","\acm_extended\ui\actions\iv_stage_ca.paa",{},{
    private _root = _target getVariable ["ACME_ivRigRoot",objNull];
    !isNull _root && {missionNamespace getVariable ["ACME_sys_hang",true]}
        && {(_player getVariable ["ACME_preparedIVSets",[]]) isNotEqualTo []}
        && {((_root getVariable ["ACME_ivRigNodes",[]]) findIf {
            _x isKindOf "ACME_IVCarabiner" && {eyePos _player vectorDistance getPosWorld _x <= (getNumber (configFile >> "CfgVehicles" >> "ACME_IVRigAnchor" >> "ACME_placementReach") + .25)} && {[_x] call ACME_ivStand_freeHookCode}
        }) >= 0}
},{
    private _actions = [];
    {
        private _id = _x select 0;
        private _clip = [_target,_player,_id] call ACME_ivRigFreeClip;
        if (isNull _clip) then {continue};
        _actions pushBack [["ACME_IVCordStage_" + _id,[_x] call ACME_ivStand_setLabelCode,"\acm_extended\ui\actions\iv_stage_ca.paa",{
            params ["","","_args"];
            _args call ACME_fnc_ivStandStage;
        },{true},{},[_clip,_id,0]] call ace_interact_menu_fnc_createAction,[],_target]
    } forEach (_player getVariable ["ACME_preparedIVSets",[]]);
    _actions
}] call ace_interact_menu_fnc_createAction;
{[_x,0,["ACE_MainActions"],_stage] call ace_interact_menu_fnc_addActionToClass;} forEach ["ACME_IVRigAnchor","ACME_IVCarabiner"];
// Use the same action tree from either 550-cord anchor or any of its clips.
ACME_ivRigQuantumRows = {
    params ["_target","_medic"];
    private _rows = [];
    private _root = _target getVariable ["ACME_ivRigRoot",objNull];
    private _locations = if (_target isKindOf "Land_IntravenStand_01_base_F") then {
        [[_target,0,1],[_target,1,2]]
    } else {
        // apply has no _forEachIndex: number each clip by its place in the node list, as the cord rows did before
        // the pole hooks were added (a nil here gave every clip the same action id and an "any" label).
        private _nodes = _root getVariable ["ACME_ivRigNodes",[]];
        _nodes apply {[_x,0,_nodes find _x]}
    };
    {
        _x params ["_clip","_slot","_number"];
        private _entry = (_clip getVariable ["ACME_ivStand_staged",[[],[]]]) param [_slot,[]];
        if (_entry isEqualTo [] || {!([_medic,_clip] call ACME_fnc_ivStandInReach)}) then {continue};
        private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1",_entry#2],[]];
        private _set = (_record param [2,[]]) param [1,[]];
        if ([_set] call ACME_ivRigQuantumCompatible) then {
            _rows pushBack [_clip,_entry#6,_record#6,(_set param [14,""]) == "",_entry#3,_number,_slot];
        };
    } forEach _locations;
    _rows
};
private _quantum = ["ACME_IVCordQuantum","LifeWarmer Quantum","\acm_extended\ui\actions\quantum_ca.paa",{},{
    ([_target,_player] call ACME_ivRigQuantumRows) isNotEqualTo []
},{
    ([_target,_player] call ACME_ivRigQuantumRows) apply {
        _x params ["_clip","_stamp","_revision","_install","_label","_index","_slot"];
        private _location = ["clip","hook"] select (_clip isKindOf "Land_IntravenStand_01_base_F");
        private _text = format ["%1 %2 (%4 %3)",["Remove from","Fit to"] select _install,_label,_index,_location];
        [[format ["ACME_IVCordQuantum_%1",_index],_text,"\acm_extended\ui\actions\quantum_ca.paa",{
            params ["","_medic","_args"];
            _args params ["_clip","_stamp","_revision","_install","_slot"];
            ["ACME_ivStandStaging",["quantum",[_clip,_medic,_stamp,_revision,_install,_slot]]] call CBA_fnc_serverEvent;
        },{true},{},[_clip,_stamp,_revision,_install,_slot]] call ace_interact_menu_fnc_createAction,[],_target]
    }
}] call ace_interact_menu_fnc_createAction;
ACME_ivStand_quantumAction = _quantum;
{[_x,0,["ACE_MainActions"],_quantum] call ace_interact_menu_fnc_addActionToClass;} forEach ["ACME_IVRigAnchor","ACME_IVCarabiner"];
private _remove = ["ACME_IVRigRemove","Take down hanging rig","\acm_extended\ui\actions\rig_remove_ca.paa",{
    ["ACME_ivRigCommand",["remove",_player,[],[],_target]] call CBA_fnc_serverEvent;
},{!isNull (_target getVariable ["ACME_ivRigRoot",objNull])}] call ace_interact_menu_fnc_createAction;
["ACME_IVRigAnchor",0] call ace_interact_menu_fnc_addMainAction;
{[_x,0,["ACE_MainActions"],_remove] call ace_interact_menu_fnc_addActionToClass;} forEach ["ACME_IVRigAnchor","ACME_IVCarabiner"];
// Replicated endpoints also reconstruct completed spans for late joiners. Only scan near the observer.
[{
    {
        private _anchor = _x;
        if (_anchor isKindOf "ACME_IVCarabiner") then {
            private _loaded = !isNull (_anchor getVariable ["ACME_ivRigPrimary",objNull]) || {!isNull ((_anchor getVariable ["ACME_ivStand_slots",[objNull]]) select 0)}
                || {((_anchor getVariable ["ACME_ivStand_staged",[[]]]) select 0) isNotEqualTo []};
            private _clip = _anchor getVariable ["ACME_ivRigClipVisual",objNull];
            if (_loaded && {isNull _clip}) then {
                _clip = createSimpleObject ["acm_extended\models\iv_carabiner.p3d",getPosWorld _anchor,true];
                // The slot faces across the span. Thread the cord through the top of the clip
                // with its gate vertical and its broad face perpendicular to the cord.
                [_anchor,_clip,ACME_ivRigClipOffset,[0,0,1],true] call ACME_ivRigSeat;
                _anchor setVariable ["ACME_ivRigClipVisual",_clip];
                if (isNil {_anchor getVariable "ACME_ivRigClipEH"}) then {
                    _anchor setVariable ["ACME_ivRigClipEH",_anchor addEventHandler ["Deleted",{
                        deleteVehicle ((_this select 0) getVariable ["ACME_ivRigClipVisual",objNull]);
                    }]];
                };
            };
            if (!_loaded && {!isNull _clip}) then {deleteVehicle _clip;};
        };
        private _drawing = _anchor getVariable ["ACME_ivRigDrawing",objNull];
        if (!isNull _drawing && {(_drawing getVariable ["ACME_ivRigPending",objNull]) isEqualTo _anchor}
            && {isNull (_anchor getVariable ["ACME_ivRigPayRope",objNull])}) then {
            [_anchor,_drawing,true] call ACME_fnc_ivRigPreview;
        };
        private _nodes = _anchor getVariable ["ACME_ivRigNodes",[]];
        if (count _nodes > 1 && {(_nodes findIf {isNull _x}) < 0}) then {
            for "_i" from 1 to (count _nodes - 1) do {
                private _start = _nodes select (_i-1);
                if (isNull (_start getVariable ["ACME_ivRigFixedRope",objNull])) then {
                    [_start,_nodes select _i] call ACME_fnc_ivRigPreview;
                };
            };
        };
    } forEach (nearestObjects [player,["ACME_IVRigAnchor"],45]);
},0.5] call CBA_fnc_addPerFrameHandler;
