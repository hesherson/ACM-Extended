/* Paint one action button's frame from its hover, focus and tab state, at once. The pointer and focus
   handlers call this, so a highlight does not wait for the menu's next layout refresh. The layout
   stores what it last painted (frame, rect, profiles, flat row, tint) on the button. */
disableSerialization;
params ["_button",["_key",""],["_value",false]];
if (isNull _button) exitWith {false};
if (_key != "") then {_button setVariable [_key,_value];};
private _paint = _button getVariable ["ACME_txRoundPaint",[]];
if (_paint isEqualTo []) exitWith {false};
_paint params ["_frame","_rect","_profiles","_flatRow","_tint"];
private _lit = (_button getVariable ["ACME_txTabSelected",false])
    || {_button getVariable ["ACME_txRoundHover",false]} || {_button getVariable ["ACME_txRoundFocus",false]};
[_frame,_rect,if (_flatRow) then {"button"} else {_profiles select _lit},0.007,ctrlShown _button && {_lit || {!_flatRow}},_tint] call ACME_fnc_transfusionRoundedFrame;
true
