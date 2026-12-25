#include "..\script_component.hpp"
/* B258: circulation-owned cleanup of machine-local CPR AnimDone ownership.
   Called by ACME's general locality handler on both edges. This does not
   change a patient reservation, clinical epoch or another provider's input. */
params [["_unit", objNull, [objNull]]];
if (isNull _unit) exitWith {false};
// B373: a provider that changes owner must not stay attached to the casualty by an episode that ended here.
private _held = _unit getVariable [QGVAR(CPR_Attached), objNull];
// The unit arrived here from another machine (review 2026-11-27): the episode's variables stayed behind there, so
// nothing on this one knows he is fixed to a casualty in a compression or bagging pose. The attachment and the pose
// came along. Let him go and put him in a kneel he can move out of.
if (isNull _held && {local _unit} && {!isNull attachedTo _unit}) then {
    private _pose = toLowerANSI animationState _unit;
    if ((_pose select [0, 8]) in ["acme_cpr", "acme_bvm"] || {_pose in ["acme_walkin", "acme_crawlin"]}) then {
        detach _unit;
        _unit setVariable ["ACME_poseFree", [], false];
        if (alive _unit && {isNull objectParent _unit} && {[_unit] call ACEFUNC(common,isAwake)}) then {
            // (B439: from a standing set, ACME_CPR_S* or ACME_BVM_*_ST*, into the stand)
            private _standing = (_pose select [0, 10]) == "acme_cpr_s" || {(_pose select [0, 8]) == "acme_bvm" && {"_st" in _pose}};
            [QACEGVAR(common,switchMove), [_unit, ["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select _standing]] call CBA_fnc_globalEvent;
        };
    };
};
// (B451: one who bagged walking beside a litter is attached to nothing; his walk, held by nobody now, would go on)
if (isNull _held && {local _unit} && {isNull attachedTo _unit} && {alive _unit} && {isNull objectParent _unit}
    && {(_unit getVariable ["ACME_bvmWalkMark", ""]) == ""} && {[_unit] call ACEFUNC(common,isAwake)}) then {
    private _pose = toLowerANSI animationState _unit;
    // (on his way to his place beside the face he plays the plain walk)
    if ((_pose select [0, 13]) == "acme_bvm_walk" || {_pose == "acme_walkin"}) then {
        [QACEGVAR(common,switchMove), [_unit, "AmovPercMstpSnonWnonDnon"]] call CBA_fnc_globalEvent;
    };
};
if (!isNull _held) then {
    if (local _unit && {(attachedTo _unit) in [_held, _unit getVariable [QGVAR(CPR_Anchor), _held]]}) then {detach _unit;};
    _unit setVariable [QGVAR(CPR_Attached), objNull, false];
    _unit setVariable [QGVAR(CPR_Anchor), objNull, false];
    _unit setVariable [QGVAR(CPR_Align), [], false];
};
private _handler = _unit getVariable [QGVAR(CPR_AnimEH), -1];
if (_handler < 0) exitWith {false};
_unit removeEventHandler ["AnimDone", _handler];
_unit setVariable [QGVAR(CPR_AnimEH), -1, false];
_unit setVariable [QGVAR(CPR_AnimLocalityEpoch), -1, false];
_unit setVariable [QGVAR(CPR_Loop), false, false];
true
