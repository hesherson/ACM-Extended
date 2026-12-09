// Server. The field hospital ward: each medic keeps his mission facing, and one 550 cord is strung above
// every bed with the same anchors, clips and hanging rules as a cord a player sets up (acm_extended fn_ivRigServer).
if (!isServer) exitWith {};

private _beds = [ACME_hospitalCarrier1,ACME_hospitalCarrier2,ACME_hospitalCarrier3,
    ACME_hospitalCarrier4,ACME_hospitalCarrier5,ACME_hospitalCarrier6] select {!isNil "_x" && {!isNull _x}};
private _medics = [medic1,medic2,medic3,medic4,medic5,medic6] select {!isNil "_x" && {!isNull _x}};

// --- Medics -----------------------------------------------------------------------------------------------
// Each medic keeps the facing he was given in the mission (mavis, 2026-12-08: no turning in circles, no looking
// away; he need not look down at the litter). Targeting and the danger FSM are off, so he no longer turns to
// follow players or noise; doWatch holds a point straight ahead at eye height, and a slow check turns him back
// if anything (a push, a heal animation) moves him.
ACME_testZoneHoldFacing = {
    params ["_medic",["_force",false]];
    if (!alive _medic || {!local _medic}) exitWith {};
    if (_medic getVariable ["ACME_wardBusyUntil",0] > time) exitWith {};
    private _want = _medic getVariable ["ACME_wardDir",getDir _medic];
    _medic doWatch ((getPosATL _medic) vectorAdd [20 * sin _want,20 * cos _want,1.6]);
    private _off = (((getDir _medic) - _want) + 540) % 360 - 180;
    if (_force || {abs _off > 5}) then {_medic setDir _want;};
};
{
    private _medic = _x;
    _medic setVariable ["ACME_wardDir",getDir _medic];
    {_medic disableAI _x} forEach ["MOVE","PATH","TARGET","AUTOTARGET","AUTOCOMBAT","FSM","COVER","SUPPRESSION","RADIOPROTOCOL"];
    _medic setBehaviourStrong "CARELESS";
    _medic setCombatMode "BLUE";
    _medic allowFleeing 0;
    [_medic,true] call ACME_testZoneHoldFacing;
} forEach _medics;
ACME_testZoneWardMedics = _medics;
[{
    {[_x] call ACME_testZoneHoldFacing;} forEach (ACME_testZoneWardMedics select {!isNull _x});
},1.5] call CBA_fnc_addPerFrameHandler;

// --- 550 cord over each bed ---------------------------------------------------------------------------------
// The cord is tied to the tent at the head of the bed, about 2 m up, and runs over the bed to the roof straight
// above its foot end, so the hooks sit over the casualty.
ACME_testZoneStringBedCord = {
    params ["_bed"];
    private _floor = getPosASL _bed;
    private _foot = vectorDir _bed;
    _foot = vectorNormalized [_foot select 0,_foot select 1,0];
    private _head = _foot vectorMultiply -1;
    // The tent behind the head of the bed.
    private _first = [];
    {
        private _from = _floor vectorAdd (_foot vectorMultiply 0.4) vectorAdd [0,0,_x];
        private _hit = [_from,_from vectorAdd (_head vectorMultiply 4),objNull] call ACME_fnc_ivRigSurface;
        if (_hit isNotEqualTo [] && {!((_hit select 2) isKindOf "Land_IntravenStand_01_base_F")}
            && {!(toLowerANSI typeOf (_hit select 2) find "lamp" >= 0)}) exitWith {_first = _hit;};
    } forEach [2.0,2.1,1.9,2.2,1.8];
    if (_first isEqualTo []) exitWith {diag_log text format ["ACME|WARD|cord|%1|no head anchor",_bed]; []};
    private _a = (_first select 0) vectorAdd ((_first select 1) vectorMultiply 0.045);
    // The roof straight above the foot end of the bed, so the cord covers the bed and no more (a cord run out
    // until it met the tent crossed the aisle to the far row, test 2026-12-08).
    private _second = [];
    {
        private _from = _floor vectorAdd (_foot vectorMultiply _x) vectorAdd [0,0,1.7];
        private _hit = [_from,_from vectorAdd [0,0,2.5],objNull] call ACME_fnc_ivRigSurface;
        if (_hit isNotEqualTo []) exitWith {
            _second = [(_hit select 0) vectorAdd ((_hit select 1) vectorMultiply 0.045),_hit select 1];
        };
    } forEach [1.05,0.9,1.2,0.75];
    if (_second isEqualTo []) exitWith {diag_log text format ["ACME|WARD|cord|%1|no foot anchor",_bed]; []};
    _second params ["_b","_bFace"];
    private _nodes = [_a,_b] call ACME_fnc_ivRigLayout;
    if (_nodes isEqualTo []) exitWith {diag_log text format ["ACME|WARD|cord|%1|layout refused %2",_bed,_a vectorDistance _b]; []};
    private _facing = vectorNormalized ((_b vectorDiff _a) vectorCrossProduct [0,0,1]);
    private _loaded = +_nodes;
    for "_i" from 1 to (count _loaded - 2) do {_loaded set [_i,(_nodes select _i) vectorDiff [0,0,0.065]];};
    private _clear = [_nodes,_facing] call ACME_fnc_ivRigClear && {[_loaded,_facing] call ACME_fnc_ivRigClear};
    // Same knot orientation as fn_ivRigServer: the bight into the surface, rolled toward the span.
    private _orientKnot = {
        params ["_pin","_face","_toward"];
        private _across = _toward vectorDiff (_face vectorMultiply (_toward vectorDotProduct _face));
        if (vectorMagnitude _across < 0.001) then {
            private _axis = if (abs (_face select 2) < 0.9) then {[0,0,1]} else {[0,1,0]};
            _across = _axis vectorDiff (_face vectorMultiply (_axis vectorDotProduct _face));
        };
        _pin setVectorDirAndUp [_face,vectorNormalized _across];
    };
    private _make = {
        params ["_class","_p"];
        private _node = createVehicle [_class,ASLToAGL _p,[],0,"CAN_COLLIDE"];
        _node enableSimulationGlobal false;
        _node allowDamage false;
        _node setVectorDirAndUp [_facing,[0,0,1]];
        _node setPosWorld _p;
        if (_class == "ACME_IVCarabiner") then {_node setVariable ["ACME_ivStand_hookIndices",[0],true];};
        _node
    };
    private _objects = [["ACME_IVRigAnchor",_a] call _make];
    for "_i" from 1 to (count _nodes - 2) do {_objects pushBack (["ACME_IVCarabiner",_nodes select _i] call _make);};
    _objects pushBack (["ACME_IVRigAnchor",_b] call _make);
    private _span = _b vectorDiff _a;
    [_objects select 0,_first select 1,_span] call _orientKnot;
    [_objects select (count _objects - 1),_bFace,_span vectorMultiply -1] call _orientKnot;
    ACME_ivRig_spans pushBack [_objects,_nodes];
    private _root = _objects select 0;
    {_x setVariable ["ACME_ivRigRoot",_root,true];} forEach _objects;
    _root setVariable ["ACME_ivRigNodes",_objects,true];
    _bed setVariable ["ACME_wardCord",_root,true];
    diag_log text format ["ACME|WARD|cord|%1|ok|clips=%2|span=%3|clear=%4|tiedTo=%5|headH=%6|footH=%7|a=%8|b=%9",
        _bed,count _nodes - 2,(_a vectorDistance _b) toFixed 2,_clear,typeOf (_first select 2),
        (_a select 2) - (_floor select 2),(_b select 2) - (_floor select 2),_a,_b];
    _objects
};
// The cord rig's server state comes up in acm_extended's postInit.
[{!isNil "ACME_ivRig_spans" && {!isNil "ACME_fnc_ivRigLayout"}}, {
    params ["_beds"];
    {
        if (isNull (_x getVariable ["ACME_wardCord",objNull])) then {[_x] call ACME_testZoneStringBedCord;};
    } forEach _beds;
}, [_beds], 60] call CBA_fnc_waitUntilAndExecute;
