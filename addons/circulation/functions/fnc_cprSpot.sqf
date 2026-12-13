#include "..\script_component.hpp"
/*
 * Author: mavis
 * B373: the place and the direction at which the authored compressions (ACME_CPR) put the provider's hands on
 * the casualty's sternum, on the side of the casualty where the provider is now.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * [position ASL, direction, loop state, entry state, hold state, exit state, rest state] <ARRAY>, or [] when there is no
 * usable place (rest state: the plain one the set starts from and ends in, the unarmed kneel or, B439, the stand)
 *
 * Example:
 * [player, cursorTarget] call ACM_circulation_fnc_cprSpot;
 *
 * Public: No
 */

params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]]];
if (isNull _medic || {isNull _patient}) exitWith {[]};

// From the build of the animation: the sternum is 0.733 m in front of the unit and 0.021 m to its right,
// and 0.063 m from the spine3 bone toward the pelvis.
#define CPR_FRONT 0.733
#define CPR_RIGHT 0.021
#define CPR_STERNUM_DOWN 0.063
#define CPR_MAX_MOVE 3

private _spine3 = _patient modelToWorldVisualWorld (_patient selectionPosition "spine3");
private _pelvis = _patient modelToWorldVisualWorld (_patient selectionPosition "pelvis");
private _head = _patient modelToWorldVisualWorld (_patient selectionPosition "head");
private _axis = _head vectorDiff _pelvis;
_axis set [2, 0];
if ((vectorMagnitude _axis) < 0.2) exitWith {[]};
_axis = vectorNormalized _axis;

private _sternum = _spine3 vectorAdd (_axis vectorMultiply (-CPR_STERNUM_DOWN));
private _perp = [-(_axis select 1), _axis select 0, 0];
private _medicPos = getPosASL _medic;

private _side = [1, -1] select (((_medicPos vectorDiff _sternum) vectorDotProduct _perp) < 0);
private _face = _perp vectorMultiply (-_side);
private _rightDir = [_face select 1, -(_face select 0), 0];
private _pos = (_sternum vectorDiff (_face vectorMultiply CPR_FRONT)) vectorDiff (_rightDir vectorMultiply CPR_RIGHT);
if ((_medicPos distance2D _pos) > CPR_MAX_MOVE) exitWith {[]};

// ("starting CPR is unreliable ... sometimes depending on the terrain", 2026-11-27): the height of the place comes from the casualty, not from where the
// provider happened to stand. The animations put the hands at a fixed height over the provider's knees, authored for a
// casualty lying on the same ground as the provider (the raised ACME_CPR_T* set: on a bed 0.148 m up), so that fixed
// height is the sternum's own height over the ground the casualty lies on: world height = sternum height minus that =
// the height of that ground, carried across to the place. It is measured here, per casualty, because the sternum's
// height over his ground differs between the lying poses by centimetres (ACE's unconscious pose against ACM's flat
// one: see the mask heights in tools/build_bvm_poses.py) and no single number would be right for both. On a cross
// slope this keeps the hands on the chest; CPR_MAX_STEP keeps the knees from floating or sinking absurdly, measured
// from the surface (terrain or a floor) at the place itself. On flat ground both heights are the ground: as before.
#define CPR_MAX_STEP 0.25
// B439: a sternum this far over the ground at the place takes the standing set (ACME_CPR_S*: a Talon II docked on the
// wheeled carrier, about 0.98 m). That set is the Talon set raised by the carrier (tools/build_standing_poses.py), so
// it is placed the same way, from the sternum's height over the ground under the litter (what the litter rides on,
// the carrier and its seat point, is no floor).
#define CPR_STAND_MIN 0.8
private _litter = _patient getVariable ["acme_sked_litter", objNull];
private _under = [];
if (!isNull _litter) then {private _u = attachedTo _litter; while {!isNull _u} do {_under pushBack _u; _u = attachedTo _u;};};
// The surface under a point: the first hit going down that is the terrain or a real object other than the two units,
// the litter and anything fixed to the casualty or the litter (a shell, a prop, the litter's own parts).
// (Filtered by hand: an ignored object that is attached hides its parent too, measured in game.)
private _fnc_surface = {
    params ["_at", "_top"];
    private _floor = getTerrainHeightASL _at;
    {
        _x params ["_hitPos", "_normal", "_obj"];
        if (isNull _obj) exitWith {_floor = _hitPos select 2;};
        // (B439: and what the litter rides on, the wheeled carrier: its frame and poles are no floor to stand on)
        private _mine = _obj in [_medic, _patient] || {_obj isKindOf "CAManBase"} || {!isNull _litter && {_obj isEqualTo _litter}} || {_obj in _under};
        private _up = attachedTo _obj;
        while {!_mine && {!isNull _up}} do {
            _mine = _up isEqualTo _patient || {!isNull _litter && {_up isEqualTo _litter}};
            _up = attachedTo _up;
        };
        if (!_mine) exitWith {_floor = _hitPos select 2;};
    } forEach (lineIntersectsSurfaces [[_at select 0, _at select 1, _top], [_at select 0, _at select 1, _top - 3], objNull, objNull, true, 8, "GEOM", "FIRE"]);
    _floor
};
private _bedGround = [_sternum, _sternum select 2] call _fnc_surface;
private _placeGround = [_pos, ((_sternum select 2) max (_medicPos select 2)) + 0.3] call _fnc_surface;
private _authored = (_sternum select 2) - _bedGround;
private _stand = ((_sternum select 2) - _placeGround) > CPR_STAND_MIN;
_pos set [2, _placeGround + ((((_sternum select 2) - _authored) - _placeGround) max (-CPR_MAX_STEP) min CPR_MAX_STEP)];

// Nothing solid between the provider and the place, at the height of the hips over each one's ground. The terrain is
// no obstacle (on a slope that line used to meet the ground and left the provider unplaced, his hands off the chest).
// (B439: standing beside a litter on the carrier, whose bed is 0.9 m up, the line goes at chest height over it)
private _lineH = [0.9, 1.5] select _stand;
private _hits = lineIntersectsSurfaces [_medicPos vectorAdd [0, 0, _lineH], _pos vectorAdd [0, 0, _lineH], _medic, _patient, true, 5, "GEOM", "NONE"];
if ((_hits findIf {!isNull (_x select 2)}) >= 0) exitWith {[]};

// The looks to the casualty's face go to the left in ACME_CPR and to the right in ACME_CPR_L.
private _leftDir = [-(_face select 1), _face select 0, 0];
private _headLeft = (_axis vectorDotProduct _leftDir) > 0;

// On a litter whose bed is well off the ground (the Talon II: 0.148 m) the hands of the ground animations would be
// inside the chest: the raised set (ACME_CPR_T*, the hands that much higher over the same place) is used.
// ("there needs to be a small adjusted version for doing CPR on the TALON II litter", 2026-11-21)
private _set = switch (true) do {
    case _stand: {"ACME_CPR_S"};
    case (!isNull _litter && {getNumber (configOf _litter >> "acmeLitterBedHeight") >= 0.1}): {"ACME_CPR_T"};
    default {"ACME_CPR"};
};

[_pos, (_face select 0) atan2 (_face select 1), [_set + "_L", _set] select _headLeft, [_set + "_In_L", _set + "_In"] select _headLeft, _set + "_Hold", _set + "_Out",
    ["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select _stand]
