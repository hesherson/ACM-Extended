/* v1.4.1.2: cosmetic only. While the medic sets up blood in the transfusion menu, the carried blood cooler is set down
   beside them, opened and drawn from, so other players can see what is going on. Nothing in the medic's inventory moves:
   the cooler stays a carried item and every draw still runs through fn_coolerDraw.
   Network: one small CBA event per phase ("open" once, "draw" at most every 1.5 s, "close" once). Each client draws its
   own local simple object (fn_coolerPropShow), so no global object is ever created (BattlEye) and the server does
   nothing. A deployed cooler box already shows itself open, so only carried coolers get a prop.
   Phases: "pick" (the medic picked a row in the bag list; only a cooled unit their own cooler holds counts),
   "open", "draw" (a unit comes out of a carried cooler, from fn_coolerDraw) and "close" (the menu closed). */
params [["_medic",objNull],["_phase",""],["_base",""]];
if (!hasInterface) exitWith {false};
private _cue = missionNamespace getVariable ["ACME_coolerPropCue",[]];
if (_phase == "close") exitWith {
    if (_cue isEqualTo []) exitWith {false};
    missionNamespace setVariable ["ACME_coolerPropCue",[]];
    // (for the medic who opened it: a Zeus may be someone else by the time the menu closes)
    ["ACME_coolerProp",[_cue param [6,_medic],"close",_cue select 0]] call CBA_fnc_globalEvent;
    true
};
if (isNull _medic || {_medic != ACE_player}) exitWith {false};
private _bag = "";
if (_phase == "pick") then {
    private _list = (findDisplay 86000) displayCtrl 86005;
    private _row = if (isNull _list) then {-1} else {lbCurSel _list};
    private _fields = if (_row < 0) then {[]} else {(_list lbData _row) splitString "|"};
    if ((_fields param [2,""]) == "COOLER") then {_bag = _fields select 0; _phase = "open";};
};
if !(_phase in ["open","draw"]) exitWith {false};
if (isNull (findDisplay 86000) || {!alive _medic} || {!isNull objectParent _medic}) exitWith {false};
private _now = diag_tickTime;
if (_cue isNotEqualTo []) exitWith {
    if (_phase == "open" || {_now < (_cue select 5) + 1.5}) exitWith {false};
    _cue set [5,_now];
    ["ACME_coolerProp",[_medic,"draw",_cue select 0,_cue select 1,_cue select 2,_cue select 3,_cue select 4]] call CBA_fnc_globalEvent;
    true
};
// Which carried cooler: the one the draw named, else the first one holding the picked unit (or any blood).
private _bases = ["ACME_BloodCooler_CSWB1U","ACME_BloodCooler_CSWB2U","ACME_BloodCooler_CSWB4U"];
if !(_base in _bases) then {
    _base = "";
    {
        private _state = _x select 1;
        if (((_state select 2) findIf {[((_x select 0) find "ACME_BloodBag_") == 0,(_x select 0) == _bag] select (_bag != "")}) >= 0) exitWith {_base = _state select 0;};
    } forEach ([_medic] call ACME_fnc_coolerRows);
};
private _index = _bases find _base;
if (_index < 0) exitWith {false};
private _size = [1,2,4] select _index;
// On the floor at the medic's right, a little forward, so it stays clear of a casualty lying in front of them.
private _dir = getDirVisual _medic;
private _side = _dir + 75;
private _at = (getPosASLVisual _medic) vectorAdd [0.55 * sin _side,0.55 * cos _side,0];
private _patient = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull];
private _hits = lineIntersectsSurfaces [_at vectorAdd [0,0,0.7],_at vectorAdd [0,0,-1.2],_medic,_patient,true,1,"GEOM","NONE"];
private _ground = if (_hits isEqualTo []) then {[_at select 0,_at select 1,(getPosASLVisual _medic) select 2]} else {(_hits select 0) select 0};
private _up = if (_hits isEqualTo []) then {[0,0,1]} else {(_hits select 0) select 1};
if ((_up select 2) < 0.8) then {_up = [0,0,1];};
private _face = _side + 180;
private _serial = (missionNamespace getVariable ["ACME_coolerPropSerial",0]) + 1;
missionNamespace setVariable ["ACME_coolerPropSerial",_serial];
_cue = [_serial,_size,_ground,[sin _face,cos _face,0],_up,[-100,_now] select (_phase == "draw"),_medic];
missionNamespace setVariable ["ACME_coolerPropCue",_cue];
["ACME_coolerProp",[_medic,_phase,_serial,_size,_ground,_cue select 3,_up]] call CBA_fnc_globalEvent;
true
