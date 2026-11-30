// Called on the carrier owner. Let short equipment gestures finish, then take the grip back.
params ["_unit"];
if (diag_tickTime < (_unit getVariable ["acme_drag_nextGripCheck",0])) exitWith {};
_unit setVariable ["acme_drag_nextGripCheck",diag_tickTime + 0.2];
private _current = toLowerANSI gestureState _unit;
private _rifle = currentWeapon _unit != "" && {currentWeapon _unit == primaryWeapon _unit};
private _want = ["ACME_CollarGrip","ACME_DragRifleGrip"] select _rifle;
if (_current == toLowerANSI _want) exitWith {};
if ((["reload","switchweapon","throw"] findIf {_current find _x >= 0}) >= 0) exitWith {};
["acme_drag_poseOnly",[_unit,_want]] call CBA_fnc_globalEvent;
