// Draws one section of a 550 cord (between two of its nodes), or the cord being walked out to a medic's hand.
// B445 (2026-12-13, "the 550 cord causes frame issues when more than about 5 are placed"): every section used to
// be a 48-piece PhysX engine rope (ropeCreate) between two local helpers, made on every client within 45 m. A cord
// has up to 14 sections, so five cords were about 70 engine ropes per player, simulated every frame, and engine
// ropes are also sent to the server and the other players. ACME_fnc_pinnedCord already drew the cord with its own
// links and only read the rope's length. The section is now a local line record (ACME_fnc_ivLineCreate, as the IV
// lines and oxygen hoses since B438): nothing is simulated by the engine or sent over the network. A fixed section
// is drawn as its sag curve and then sleeps; the cord being walked out is solved by pinnedCord on its query budget.
// B445: the cord reaches twice as far, 11.7 m (fn_ivRigLayout.sqf).
params ["_start","_end",["_draw",false]];
private _reach = 11.7;
private _hand = {params ["_unit"]; _unit modelToWorldVisualWorld (_unit selectionPosition ["LeftHand","FireGeometry"])};
private _origin = getPosWorld _start;
private _target = if (_draw) then {[_end] call _hand} else {getPosWorld _end};
if (_draw && {_origin vectorDistance _target > _reach}) then {_target = _origin vectorAdd ((vectorNormalized (_target vectorDiff _origin)) vectorMultiply _reach);};
private _length = ((_origin vectorDistance _target) * 1.006 + 0.005) max 0.10 min (_reach + 0.15);
// The free end of a cord being walked out follows the hand: one hidden local helper, moved by the handler below.
private _tip = objNull;
if (_draw) then {
    _tip = "ACME_TubeLink_Parent" createVehicleLocal [0,0,0];
    if (!isNull _tip) then {
        _tip enableSimulation false;
        _tip hideObject true;
        _tip setPosWorld _target;
    };
};
if (_draw && {isNull _tip}) exitWith {};
// A line's links are scaled whole to the distance between its points, so they also grow or shrink in thickness.
// The cord being walked out is made for 1.5, 3, 6 or 11.85 m of cord (a link per 15 cm) and made again for the
// next size when the medic walks past it, so its links stay between half and full size.
private _build = {
    params ["_start","_to","_length","_made","_sag"];
    private _line = [_start,[0,0,0],_to,[0,0,0],_length,0,"ACME_IVRigCord"] call ACME_fnc_ivLineCreate;
    if (!isNull _line) then {[_line,_start,_to,_made,false,[0,0,0],[0,0,0],_sag] call ACME_fnc_pinnedCord;};
    _line
};
private _size = {params ["_wanted","_reach"]; ([1.5,3,6] select {_x >= _wanted}) param [0,_reach + 0.15]};
// All sections belong to one hanging cord. The sag between samples of its parabola
// scales with the square of their spacing. Point loads are already applied at the slots.
private _sectionSag = -1;
if (!_draw) then {
    private _root = _start getVariable ["ACME_ivRigRoot",objNull];
    private _nodes = _root getVariable ["ACME_ivRigNodes",[]];
    if (count _nodes >= 3) then {
        private _first = _nodes select 0;
        private _last = _nodes select (count _nodes - 1);
        private _dip = 0.22 min (0.055 * (_first distance _last));
        private _fraction = (_start distance2D _end) / (_first distance2D _last);
        _sectionSag = _dip * _fraction^2;
    };
};
private _made = if (_draw) then {[_length,_reach] call _size} else {_length};
private _rope = [_start,[_end,_tip] select _draw,_length,_made,_sectionSag] call _build;
if (isNull _rope) exitWith {deleteVehicle _tip;};
_start setVariable [["ACME_ivRigFixedRope","ACME_ivRigPayRope"] select _draw,_rope];
[{
    params ["_args","_pfh"];
    _args params ["_start","_end","_tip","_rope","_draw","_hand","_length","_reach","_made","_build","_size"];
    if (player distance _start > 55 || {isNull _start} || {isNull _end} || {isNull _rope} || {_draw && {(_end getVariable ["ACME_ivRigPending",objNull]) isNotEqualTo _start}}) exitWith {
        [_pfh] call CBA_fnc_removePerFrameHandler;
        [_rope] call ACME_fnc_ivLineDestroy;
        deleteVehicle _tip;
    };
    if (!_draw) exitWith {};
    private _origin = getPosWorldVisual _start;
    private _target = [_end] call _hand;
    private _delta = _target vectorDiff _origin;
    private _distance = vectorMagnitude _delta;
    if (_distance > _reach) then {_target = _origin vectorAdd ((vectorNormalized _delta) vectorMultiply _reach);};
    if ((getPosWorld _tip) vectorDistance _target > 0.002) then {_tip setPosWorld _target;};
    private _wanted = (((_distance + 0.12) min (_reach + 0.15)) max 0.18);
    if (_wanted > _made + 0.001) exitWith {
        // walked past the size this line was made for: the next size, laid again from the pin to the hand
        _made = [_wanted,_reach] call _size;
        [_rope] call ACME_fnc_ivLineDestroy;
        _rope = [_start,_tip,_wanted,_made,-1] call _build;
        _start setVariable ["ACME_ivRigPayRope",_rope];
        _args set [3,_rope]; _args set [6,_wanted]; _args set [8,_made];
    };
    if (abs (_wanted - _length) > 0.045) then {_rope setVariable ["ACME_lineLength",_wanted]; _args set [6,_wanted];};
},[0.25,0] select _draw,[_start,_end,_tip,_rope,_draw,_hand,_length,_reach,_made,_build,_size]] call CBA_fnc_addPerFrameHandler;
