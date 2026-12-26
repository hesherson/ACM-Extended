// A bag hung on an IV pole that stands still hangs the right way up at once (picture fault 2 of the handbook pictures).
// The pole is put to rest as the end of a drag does it (its physics off), then the bag of a running line is hung on it
// with the request the menu sends. Read: the bag's own up direction (0,0,-1 is right: the model hangs from its top).
// Called from init.sqf. Needs B52_case and _home.
params ["_home"];
private _pat = (createGroup west) createUnit ["B_Soldier_F", _home vectorAdd [3, -3, 0], [], 0, "NONE"];
_pat disableAI "ALL";
sleep 1;
B52_standSaid = "nothing";
["ACME_ivStandMessage", {B52_standSaid = _this param [0, ""]}] call CBA_fnc_addEventHandler;
private _item = (getArray (configFile >> "ace_medical_treatment_actions" >> "SalineIV" >> "items")) param [0, "ACE_salineIV"];
player addItem _item;
player setPosATL ((getPosATL _pat) vectorAdd [-1.1, 0, 0]); player setDir 90;
sleep 0.5;
["ACM_circulation_setIVLocal", [player, _pat, "leftarm", 1, true, 0], _pat] call CBA_fnc_targetEvent;
private _t = time + 3;
waitUntil {sleep 0.1; time > _t || {(((_pat getVariable ["ACM_circulation_IV_Placement", []]) param [2, [0]]) select 0) == 1}};
isNil {[player, _pat, "leftarm", "SalineIV", player, _item, true, 0] call ace_medical_treatment_fnc_ivBag};
_t = time + 3;
waitUntil {sleep 0.1; time > _t || {((_pat getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault ["leftarm", []]) isNotEqualTo []}};
private _line = ((_pat getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault ["leftarm", []]) isNotEqualTo [];

private _stand = createVehicle ["Land_IntravenStand_01_empty_F", (getPosATL _pat) vectorAdd [-0.6, 0.9, 0], [], 0, "CAN_COLLIDE"];
sleep 0.5;
["ACME_ivStandPhysics", [_stand, false, (getPosASL player) select 2]] call CBA_fnc_serverEvent;
sleep 1.5;
private _rest = !simulationEnabled _stand;
private _standAt = getPosWorld _stand;
isNil {[_stand, _pat, true, "leftarm"] call ACME_fnc_ivStandRequest};
_t = time + 5;
waitUntil {sleep 0.1; time > _t || {"leftarm" in (_pat getVariable ["ACME_hang_StandParts", []])}};
private _hung = "leftarm" in (_pat getVariable ["ACME_hang_StandParts", []]);
// (the bag is read a little later, and once more after two seconds)
sleep 0.3;
private _find = {
    private _v = (values (missionNamespace getVariable ["ACME_ivStand_local", createHashMap])) select {(_x param [4, objNull]) isEqualTo _stand && {!isNull (_x param [0, objNull])}};
    (_v param [0, []]) param [0, objNull]
};
private _bag = call _find;
private _t1 = time + 3;
waitUntil {sleep 0.1; _bag = call _find; time > _t1 || {!isNull _bag}};
sleep 0.3;
private _up1 = if (isNull _bag) then {[0, 0, 0]} else {vectorUp _bag};
// (where the bag and its drip chamber are in the pole's own frame: compared below with where the engine puts them)
private _chamber = if (isNull _bag) then {objNull} else {_bag getVariable ["ACME_dripChamber", objNull]};
private _inStand = {if (isNull _this) then {[0, 0, 0]} else {_stand worldToModel (ASLToAGL (getPosWorld _this))}};
private _at1 = [_bag call _inStand, _chamber call _inStand];
private _cUp1 = if (isNull _chamber) then {0} else {(vectorUp _chamber) select 2};
sleep 2;
private _up2 = if (isNull _bag) then {[0, 0, 0]} else {vectorUp _bag};
private _standMoved = ((getPosWorld _stand) distance _standAt) * 1000;
["a bag hung on a pole at rest hangs the right way up at once", _line && {_rest} && {_hung} && {!isNull _bag} && {(_up1 select 2) < -0.9} && {(_up2 select 2) < -0.9} && {!simulationEnabled _stand} && {_standMoved < 2},
    format ["line with a bag %1, pole at rest before %2 and after %3, hung %4 (the server said: %5), bag found %6, its up at once %7, two seconds later %8, %9 m from the pole, the pole moved %10 mm",
        _line, _rest, !simulationEnabled _stand, _hung, B52_standSaid, !isNull _bag, _up1 apply {_x toFixed 2}, _up2 apply {_x toFixed 2}, (player distance _stand) toFixed 1, _standMoved toFixed 1]] call B52_case;
// the same pole moved: nothing changes (the bag was already right)
if (!isNull _bag) then {
    ["ACME_ivStandPhysics", [_stand, true]] call CBA_fnc_serverEvent;
    sleep 1;
    private _up3 = vectorUp _bag;
    // (read while the physics run: that is where the engine itself puts what hangs on the pole)
    private _at3 = [_bag call _inStand, _chamber call _inStand];
    private _cUp3 = if (isNull _chamber) then {0} else {(vectorUp _chamber) select 2};
    ["ACME_ivStandPhysics", [_stand, false, (getPosASL player) select 2]] call CBA_fnc_serverEvent;
    sleep 1;
    private _bagOff = ((_at1 select 0) distance (_at3 select 0)) * 1000;
    private _chamberOff = ((_at1 select 1) distance (_at3 select 1)) * 1000;
    // (for the notes: set down, the pole is stood up by ACME_ivStand_settle with its physics off, and what hangs on it
    // does not come along: it stays that far from its hook until the pole moves again. As before B452.)
    private _setDown = (((_bag call _inStand) distance (_at1 select 0)) * 1000);
    ["with the pole's physics on for a moment the bag and its chamber hang as they did at once",
        (_up3 select 2) < -0.9 && {((vectorUp _bag) select 2) < -0.9} && {_bagOff < 3} && {_chamberOff < 3} && {abs (_cUp1 - _cUp3) < 0.05},
        format ["bag's up with physics on %1, at rest again %2; with the physics on the bag is %3 mm and the chamber %4 mm from where they were on the pole at once (chamber there %5, its up %6 then %7); set down again the bag is %8 mm from there",
            _up3 apply {_x toFixed 2}, (vectorUp _bag) apply {_x toFixed 2}, _bagOff toFixed 1, _chamberOff toFixed 1, !isNull _chamber, _cUp1 toFixed 2, _cUp3 toFixed 2, _setDown toFixed 1]] call B52_case;
};

// --- The pole must stay where it stands (B452). A pole at rest lost its physics because the engine threw it into
// people (fn_ivStandInit.sqf), and it may stand with its foot in a litter, a table or a wall. The first fix of the bag
// switched the pole's physics on for two frames: that throws such a pole 0.9 m (the last lines below). The bag is now
// placed without it (fn_ivPoleBag.sqf). Here the real function fixes a part, as it fixes a bag, to a pole at rest
// INSIDE a lying casualty, a wall and a table, five times each. Read every frame: is the pole simulated, and how far
// is it from where it stood. After each: where the part is in the pole's own frame, against a pole that stands free
// and whose physics ran (that is where the engine itself puts it), and how it is turned. And what the casualty took.
_pat allowDamage true;
isNil {[_pat, true] call ace_medical_fnc_setUnconscious};
sleep 6;
private _wall = createVehicle ["Land_VR_Block_02_F", _home vectorAdd [14, -14, 0], [], 0, "CAN_COLLIDE"];
private _table = createVehicle ["Land_CampingTable_F", _home vectorAdd [8, -14, 0], [], 0, "CAN_COLLIDE"];
sleep 1;
private _sphere = getText (configFile >> "CfgVehicles" >> "Sign_Sphere10cm_F" >> "model");
if ((_sphere select [0, 1]) == "\") then {_sphere = _sphere select [1];};
if ((_sphere select [(count _sphere) - 4]) != ".p3d") then {_sphere = _sphere + ".p3d";};
private _bagOn = {
    // a part fixed as a bag is: a simple object of this machine, by the real function (hook 0)
    params ["_pole"];
    private _o = createSimpleObject [_sphere, getPosWorld _pole, true];
    isNil {[_pole, _o, "", 0] call ACME_fnc_ivPoleBag};
    _o
};
private _inPole = {params ["_o", "_pole"]; _pole worldToModel (ASLToAGL (getPosWorld _o))};
B52_pole = objNull; B52_pole0 = [0, 0, 0]; B52_poleFar = 0; B52_poleAwake = 0;
private _eh = addMissionEventHandler ["EachFrame", {
    if (isNull B52_pole) exitWith {};
    B52_poleFar = B52_poleFar max ((getPosWorld B52_pole) distance B52_pole0);
    if (simulationEnabled B52_pole) then {B52_poleAwake = B52_poleAwake + 1;};
}];
private _restPole = {
    // made aside and put to rest as the end of a drag does it
    private _p = createVehicle ["Land_IntravenStand_01_empty_F", _home vectorAdd [20, -20, 0], [], 0, "CAN_COLLIDE"];
    sleep 0.5;
    ["ACME_ivStandPhysics", [_p, false, (getPosASL player) select 2]] call CBA_fnc_serverEvent;
    sleep 1.5;
    _p
};
// where the engine puts it: on a pole that stands free, read at once and again after the pole's physics ran
private _pRef = call _restPole;
private _oRef = [_pRef] call _bagOn;
private _refNow = [_oRef, _pRef] call _inPole;
private _refUpNow = (vectorUp _oRef) select 2;
sleep 0.3;
_pRef enableSimulation true;
sleep 0.6;
_pRef enableSimulation false;
sleep 0.3;
private _refAt = [_oRef, _pRef] call _inPole;
["a part fixed to a pole at rest by the bag's function is at once where the engine puts it when the pole's physics run",
    (_refNow distance _refAt) < 0.003 && {_refUpNow < -0.9} && {((vectorUp _oRef) select 2) < -0.9},
    format ["in the pole's frame at once %1 (up %2), after the physics ran %3 (up %4): %5 mm apart",
        _refNow apply {round (_x * 1000)}, _refUpNow toFixed 2, _refAt apply {round (_x * 1000)}, ((vectorUp _oRef) select 2) toFixed 2, round ((_refNow distance _refAt) * 1000)]] call B52_case;
deleteVehicle _oRef; deleteVehicle _pRef;
{
    _x params ["_name", "_spot", "_man"];
    private _p = call _restPole;
    // set into the thing: at rest nothing pushes it out
    _p setPosWorld [_spot select 0, _spot select 1, (getPosWorld _p) select 2];
    sleep 0.5;
    private _stood = getPosWorld _p;
    private _upWas = vectorUp _p;
    private _hp = if (isNull _man) then {[]} else {[damage _man, str (_man getVariable ["ace_medical_openWounds", ""]), _man getVariable ["ace_medical_pain", 0], getPosWorld _man]};
    B52_pole0 = _stood; B52_poleFar = 0; B52_poleAwake = 0; B52_pole = _p;
    private _offs = []; private _ups = [];
    for "_i" from 1 to 5 do {
        private _part = [_p] call _bagOn;
        sleep 0.4;
        _offs pushBack ((([_part, _p] call _inPole) distance _refAt) * 1000);
        _ups pushBack ((vectorUp _part) select 2);
        deleteVehicle _part;
        sleep 0.1;
    };
    B52_pole = objNull;
    private _tilt = acos ((((vectorUp _p) vectorDotProduct _upWas) min 1) max -1);
    private _unhurt = true;
    private _manText = "";
    if (!isNull _man) then {
        private _same = str (_man getVariable ["ace_medical_openWounds", ""]) == (_hp select 1);
        _unhurt = alive _man && {(damage _man) <= (_hp select 0)} && {_same};
        _manText = format [", the casualty: alive %1, damage %2 -> %3, wounds as before %4, pain %5 -> %6, moved %7 mm",
            alive _man, _hp select 0, damage _man, _same, _hp select 2, _man getVariable ["ace_medical_pain", 0], round (((getPosWorld _man) distance (_hp select 3)) * 1000)];
    };
    [format ["a bag fixed five times to a pole at rest inside %1: the pole is not woken and does not move, the bag is on its hook and turned, nobody is hurt", _name],
        B52_poleAwake == 0 && {B52_poleFar < 0.001} && {_tilt < 0.1} && {(selectMax _offs) < 3} && {(selectMax _ups) < -0.9} && {!simulationEnabled _p} && {_unhurt},
        format ["frames with the pole's physics on %1, farthest from its place %2 mm, tilt %3 deg, the part off its place on the pole by %4 mm, its up %5%6",
            B52_poleAwake, (B52_poleFar * 1000) toFixed 1, _tilt toFixed 2, _offs apply {round _x}, _ups apply {_x toFixed 2}, _manText]] call B52_case;
    deleteVehicle _p;
} forEach [
    ["a lying casualty", _pat modelToWorldWorld (_pat selectionPosition "spine3"), _pat],
    ["a wall", _wall modelToWorldWorld [(((boundingBoxReal _wall) select 1) select 0) - 0.1, 0, 0], objNull],
    ["a table", getPosWorld _table, objNull]
];
removeMissionEventHandler ["EachFrame", _eh];

// For the notes (no pass or fail): what the engine does with a part on a pole at rest. A part is fixed and turned upside
// down by hand here, without the bag's function.
private _hook = [0, 0.1, 0.6];
private _hang = {
    params ["_pole"];
    private _o = createSimpleObject [_sphere, getPosWorld _pole, true];
    _o attachTo [_pole, _hook];
    _o setVectorDirAndUp [[0, 1, 0], [0, 0, -1]];
    _o
};
private _fromHook = {params ["_o", "_pole"]; ((getPosWorld _o) distance (_pole modelToWorldWorld _hook)) * 1000};
private _p2 = call _restPole;
{
    _x params ["_label", "_method"];
    private _o = [_p2] call _hang;
    sleep 0.3;
    private _a = (vectorUp _o) select 2;
    [_o] call _method;
    sleep 0.3;
    (format ["INFO|a part fixed upside down to a pole at rest, its up (z): as fixed %1, after '%2' %3", _a toFixed 2, _label, ((vectorUp _o) select 2) toFixed 2]) call B52_log;
    deleteVehicle _o;
} forEach [
    ["nothing", {}],
    ["the part turned again", {params ["_o"]; _o setVectorDirAndUp [[0, 1, 0], [0, 0, -1]];}],
    ["the part's scale set to 1", {params ["_o"]; _o setObjectScale 1;}],
    ["the pole's physics on for one frame", {isNil {_p2 enableSimulation true; [{_this enableSimulation false;}, _p2] call CBA_fnc_execNextFrame;};}]
];
private _o = [_p2] call _hang;
_o setObjectScale 1;
sleep 0.3;
private _d0 = [_o, _p2] call _fromHook;
_p2 setPosWorld ((getPosWorld _p2) vectorAdd [0.5, 0, 0]);
sleep 0.4;
(format ["INFO|a pole at rest set 0.5 m aside: its part was %1 mm from its hook before and is %2 mm from it after, the pole's physics %3",
    round _d0, round ([_o, _p2] call _fromHook), ["off", "on"] select (simulationEnabled _p2)]) call B52_log;
deleteVehicle _o;
deleteVehicle _p2;
private _p3 = call _restPole;
_p3 setPosWorld [(getPosWorld _table) select 0, (getPosWorld _table) select 1, (getPosWorld _p3) select 2];
sleep 0.5;
private _s3 = getPosWorld _p3;
isNil {_p3 enableSimulation true; [{_this enableSimulation false;}, _p3] call CBA_fnc_execNextFrame;};
sleep 0.5;
(format ["INFO|a pole at rest inside a table, its physics on for one frame: it moved %1 mm", round (((getPosWorld _p3) distance _s3) * 1000)]) call B52_log;
deleteVehicle _p3;
{deleteVehicle _x} forEach [_wall, _table];
