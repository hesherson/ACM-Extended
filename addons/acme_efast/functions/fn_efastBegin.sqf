// ACME eFAST (dev only): the scan begins.
// [_medic, _patient] call ACME_fnc_efastBegin -> true when the scan is running.
// Call it unscheduled (ACME_fnc_efastStart does, from its CBA wait): the chest is measured here with 1173 rays and
// fitted in one go, and nothing may move in between. Geometry and order are proof 2's (EF2.VR\ef2.sqf:
// EFP_p_setup, EFP_p_surface, EFP_p_box, EFP_p_props); what it measured is in _review\efast-proof\results2.txt.
// Whatever fails on the way, ACME_fnc_efastStop takes down what was set up so far.
disableSerialization;
params [["_med", objNull, [objNull]], ["_cas", objNull, [objNull]]];

if (!hasInterface || {isNil "ACME_EFAST_canAct"}) exitWith {false};
if (ACME_EFAST_on || {ACME_EFAST_live}) exitWith {false};
// both still there, the medic still able (ACME_fnc_efastStart checked a moment ago; a direct call did not)
if (!([_med] call ACME_EFAST_canAct) || {isNull _cas} || {!alive _cas} || {_cas isEqualTo _med}
    || {!([_cas] call ACME_EFAST_casFree)} || {!([_cas] call ACME_EFAST_lying)}) exitWith {
    [_cas, _med] call ACME_EFAST_release;
    "begin|refused: the medic cannot act or the casualty cannot be scanned" call ACME_EFAST_log;
    false
};
private _by = _cas getVariable ["ACME_EFAST_scannedBy", objNull];
if (!isNull _by && {alive _by} && {_by isNotEqualTo _med}) exitWith {
    "begin|refused: someone else scans him" call ACME_EFAST_log;
    false
};

// ---- from here a stop has something to take down ------------------------------------------------------------------
ACME_EFAST_live = true;
ACME_EFAST_pending = false;
ACME_EFAST_stopReason = "";
ACME_EFAST_med = _med; ACME_EFAST_cas = _cas;
ACME_EFAST_th = 0; ACME_EFAST_v = 0; ACME_EFAST_psi = 0;
ACME_EFAST_fr = []; ACME_EFAST_cur = []; ACME_EFAST_reachCur = -1;
ACME_EFAST_cursor = [];
ACME_EFAST_chaseCur = []; ACME_EFAST_chaseDone = false; ACME_EFAST_chaseErr = -1;
ACME_EFAST_zSeen = [-1, ""];
ACME_EFAST_moves = 0; ACME_EFAST_direct = 0;
ACME_EFAST_skin = ACME_EFAST_skinDefault;
ACME_EFAST_posed = false;
ACME_EFAST_costSum = 0; ACME_EFAST_costMax = 0; ACME_EFAST_costN = 0;
// (the picture's loops start at the top of a breath and a beat; the first state gives the rates)
ACME_EFAST_breathPh = 0; ACME_EFAST_pulsePh = 0; ACME_EFAST_rrNow = 0; ACME_EFAST_hrNow = 0; ACME_EFAST_phAt = diag_tickTime;
[_cas, _med] call ACME_EFAST_claim;

// (the medic is told, the scan's own stop does the rest; gives false)
private _fail = {
    params ["_why", ["_text", ""]];
    private _m = ACME_EFAST_med;
    [format ["begin failed: %1", _why]] call ACME_fnc_efastStop;
    if (_text != "") then {[_text, _m] call ACME_EFAST_say;};
    false
};

// ---- bones ---------------------------------------------------------------------------------------------------------
ACME_EFAST_bn = createHashMap;
private _bonesOk = true;
{
    private _ok = [_cas, _x select 0, _x select 1] call ACME_EFAST_resolve;
    if (!_ok && {(_x select 0) != "head"}) then {_bonesOk = false;};
} forEach [
    ["spine3", ["spine3"]], ["pelvis", ["pelvis"]], ["neck", ["neck"]], ["head", ["head"]],
    ["lsh", ["leftshoulder", "leftarm"]], ["rsh", ["rightshoulder", "rightarm"]]
];
// (the medic's hands: for the debug log's hand-to-probe gap only)
{[_med, _x select 0, _x select 1] call ACME_EFAST_resolve;} forEach [["rhand", ["righthand"]], ["lhand", ["lefthand"]]];
if (!_bonesOk) exitWith {["a chest bone was not found on the casualty's model", "This casualty cannot be scanned."] call _fail};

// ---- the chest: measured on the fire geometry, fitted, the arms' limits (proof 2: EFP_p_surface) ----------------------
private _fr = call ACME_EFAST_frame;
_fr params ["_o", "_r", "_up", "_n"];
[_o] call ACME_EFAST_groundSet;
private _t0 = diag_tickTime;
private _free = call ACME_EFAST_measure;
ACME_EFAST_fitMs = (diag_tickTime - _t0) * 1000;
if (ACME_EFAST_debug) then {
    (format ["frame|origin spine3 ASL %1|right %2|up %3|normal %4|ground under the chest %5|measured and fitted in %6 ms", _o call ACME_EFAST_r3, _r call ACME_EFAST_r3,
        _up call ACME_EFAST_r3, _n call ACME_EFAST_r3, ACME_EFAST_floorZ call ACME_EFAST_r3, ACME_EFAST_fitMs call ACME_EFAST_r1]) call ACME_EFAST_log;
    call ACME_EFAST_fitReport;
};
// too little of the chest in reach of the rays: under something, or not the lying body the box is made for
if (_free < ACME_EFAST_freeMin) exitWith {
    [format ["only %1 rays found free chest", _free], "The chest cannot be reached for a scan here."] call _fail
};

// ---- the box: its center on the sternum, the probe's first place (proof 2: EFP_p_box, EFP_p_props) -------------------
private _vMid = (ACME_EFAST_vTop + (0 call ACME_EFAST_vBot)) / 2;
ACME_EFAST_boxC = ([_fr, 0, _vMid] call ACME_EFAST_surfAt) select 2;
// (kept in the chest's own axes: the camera aims at it every frame from that frame's bones)
ACME_EFAST_boxL = [_fr, ACME_EFAST_boxC] call ACME_EFAST_worldToFrame;
ACME_EFAST_th = 0; ACME_EFAST_v = _vMid; ACME_EFAST_psi = 0;
call ACME_EFAST_clampState;

// ---- the medic as he is now: what the stop gives back ----------------------------------------------------------------
ACME_EFAST_view0 = cameraView;
ACME_EFAST_anim0 = animationState _med;
// The weapon away the way CPR does it (ACME_fnc_efastStart has done so already and left its name; this is for a
// direct call). As after CPR, the mod never draws it again by itself: nor does the stop.
if (currentWeapon _med != "") then {
    ACME_EFAST_weapon0 = currentWeapon _med;
    if (!isNil "ace_weaponselect_fnc_putWeaponAway") then {[_med] call ace_weaponselect_fnc_putWeaponAway;};
};
// A pose owner of the mod that still holds the medic (its roll theatre, an assessment's hold) is retired first, as
// CPR does before it takes him over (fnc_beginCPR.sqf); as a hand-over, so that it plays no exit under the kneel.
if (!isNil "ACME_fnc_treatmentPoseStop" && {(_med getVariable ["ACME_treatmentPoseState", []]) isNotEqualTo []}) then {
    [_med, "", -1, true] call ACME_fnc_treatmentPoseStop;
};
["ace_common_setAnimSpeedCoef", [_med, 1]] call CBA_fnc_globalEvent;

// ---- the medic: kneeling at the CPR place on the casualty's right, fixed to him (proof 2: EFP_p_setup) ---------------
// The reach poses and the phone's place are built for exactly this place: 0.733 m from the sternum point (spine3
// 0.063 m toward the pelvis) along the casualty's right, 0.021 m to the medic's own left, facing the casualty.
private _stp = _o vectorAdd (_up vectorMultiply -0.063);
private _rh = vectorNormalized [_r select 0, _r select 1, 0];
private _face = _rh vectorMultiply -1;
private _rightDir = [_face select 1, -(_face select 0), 0];
private _pos = (_stp vectorAdd (_rh vectorMultiply 0.733)) vectorDiff (_rightDir vectorMultiply 0.021);
// (proof 2 took the terrain's height; the same in the open, and on a floor the floor's)
_pos set [2, [_pos, (_o select 2) + 0.5] call ACME_EFAST_surfaceZ];
private _rel = ((_face select 0) atan2 (_face select 1)) - (getDir _cas);
private _off = _cas worldToModel (ASLToAGL _pos);
// (twice: after one attachTo + setDir a unit faces along what it is attached to for some frames; measured, B403)
_med attachTo [_cas, _off]; _med setDir _rel;
_med attachTo [_cas, _off]; _med setDir _rel;
ACME_EFAST_posed = true;
ACME_EFAST_kneel = if (isClass (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACME_CPR_Hold")) then {"ACME_CPR_Hold"} else {"ACM_CPR_Stop"};
// (global, as the mod switches moves)
["ace_common_switchMove", [_med, ACME_EFAST_kneel]] call CBA_fnc_globalEvent;

// ---- the probe and the phone (local; other machines make their own, ACME_fnc_efastSyncRecv) ---------------------------
([getPosASL _cas] call ACME_EFAST_makeProbe) params ["_probe", "_ownProbe"];
ACME_EFAST_probe = _probe;
if (isNull _probe) exitWith {["no probe object", "The ultrasound probe could not be shown."] call _fail};
ACME_EFAST_tip = [_probe, _ownProbe] call ACME_EFAST_tipOf;
if (!_ownProbe) then {"probe|OWN MODEL MISSING: a phone prop stands in" call ACME_EFAST_log;};
ACME_EFAST_phone = [_med] call ACME_EFAST_makePhone;
if (isNull ACME_EFAST_phone) then {"phone|no smartphone prop" call ACME_EFAST_log;};

// ---- the first reach pose: the one nearest the probe's first place -----------------------------------------------------
ACME_EFAST_reachCur = [ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_nodeAt;
private _gest = format ["ACME_EFAST_R%1", ACME_EFAST_reachCur];
// (playActionNow for the other players, switchGesture so that it is there at once and not blended in from the kneel)
_med playActionNow _gest;
_med switchGesture _gest;

// ---- the probe on the skin once, so that ACME_EFAST_cur holds from the first frame on ----------------------------------
[_fr] call ACME_EFAST_place;

// ---- the camera: the medic's view (the contract's "medic's view"; proof 2: EFP_viewA) -------------------------------
// The first frame's view from where he was just put (his own visual place follows a frame later); the tick holds
// the view from his head point every frame after that.
private _hp = ACME_EFAST_headPoint;
private _eye = ((_pos vectorAdd (_rightDir vectorMultiply (_hp select 0))) vectorAdd (_face vectorMultiply (_hp select 1))) vectorAdd [0, 0, _hp select 2];
private _view = if ((missionNamespace getVariable ["ACME_EFAST_viewMode", 0]) == 1) then {
    [_eye, ACME_EFAST_boxC, _up, _face] call ACME_EFAST_viewCalc
} else {
    [_eye, ACME_EFAST_boxC, _face, _up] call ACME_EFAST_viewCalc
};
ACME_EFAST_cam = "camera" camCreate (ASLToAGL (_view select 0));
if (isNull ACME_EFAST_cam) exitWith {["no camera"] call _fail};
ACME_EFAST_cam cameraEffect ["internal", "back"];
showCinemaBorder false;
ACME_EFAST_cam camSetFov ACME_EFAST_camFov;
ACME_EFAST_cam camCommit 0;
_view call ACME_EFAST_camPut;

// ---- the window: the transparent surface takes the mouse, the panel shows the picture -------------------------------
ACME_EFAST_panelKey = "";       // a new window has no picture yet: the panel sets it on its first update
uiNamespace setVariable ["ACME_EFAST_display", displayNull];
// (a window that is still open now would take ours with it when it goes)
ace_medical_gui_pendingReopen = false;
private _made = !dialog && {createDialog "ACME_EFAST_Dialog"};
private _disp = if (_made) then {findDisplay 86700} else {displayNull};
if (isNull _disp) exitWith {
    if (_made) then {closeDialog 0;};
    ["the scan window did not open", "The scan could not start: another window is open."] call _fail
};
uiNamespace setVariable ["ACME_EFAST_display", _disp];
// One cursor source: the surface control (a controls group) reports the cursor in dialog UI coordinates, right in
// every display mode (the mod's convention: fn_chestSealInit.sqf, fn_laryngoInit.sqf). The display's own
// MouseMoving gives movement, not a place: it drives the relative mode only (ACME_fnc_efastMouseMove tells the
// two apart by who sent the event).
private _surf = _disp displayCtrl 86701;
if (!isNull _surf) then {
    _surf ctrlEnable true; _surf ctrlShow true;
    _surf ctrlAddEventHandler ["MouseMoving", {_this call ACME_fnc_efastMouseMove}];
    _surf ctrlAddEventHandler ["MouseHolding", {_this call ACME_fnc_efastMouseMove}];
    _surf ctrlAddEventHandler ["MouseButtonDown", {_this call ACME_fnc_efastMouseButton}];
    _surf ctrlAddEventHandler ["MouseZChanged", {[_this, "surface"] call ACME_fnc_efastMouseZ}];
};
_disp displayAddEventHandler ["MouseMoving", {_this call ACME_fnc_efastMouseMove}];
_disp displayAddEventHandler ["MouseZChanged", {[_this, "display"] call ACME_fnc_efastMouseZ}];
_disp displayAddEventHandler ["MouseButtonDown", {_this call ACME_fnc_efastMouseButton}];
// (Esc closes the window by itself, and its onUnload ends the scan: no key handler is needed)

// ---- running ----------------------------------------------------------------------------------------------------------
ACME_EFAST_casAt = getPosWorld _cas;
private _now = diag_tickTime;
ACME_EFAST_panelNext = 0; ACME_EFAST_logNext = _now + 1; ACME_EFAST_animNext = _now + 1; ACME_EFAST_animFix = 0; ACME_EFAST_gestFix = 0; ACME_EFAST_reachAt = _now;
// the medic's death ends the scan at once (the tick's watchdog would see it a frame later)
ACME_EFAST_killEH = _med addEventHandler ["Killed", {["medic died"] call ACME_fnc_efastStop;}];
// every rendered frame (the camera must be given its place every frame; proof 2 ran the same handler)
ACME_EFAST_efh = addMissionEventHandler ["EachFrame", {call ACME_fnc_efastTick}];
ACME_EFAST_on = true;
// The picture shows air and fluid on the side the mod has marked in ACM_breathing_Stethoscope_LungState, and the
// mod only marks a side when its lung state is worked out again: a hemothorax nobody has listened to has none and
// would scan as a normal chest. The stethoscope asks the casualty's owner for that when it opens
// (breathing fnc_useStethoscope.sqf); the scan asks the same way, once (fn_ownerDispatch.sqf "stethoscopeLungs":
// routed to his owner, at most every 0.5 s, nothing written when nothing changed).
if (!isNil "ACME_fnc_ownerDispatch" && {!isNil "ACME_fnc_clinicalEpoch"}) then {
    [_cas, "stethoscopeLungs", [[_cas] call ACME_fnc_clinicalEpoch]] call ACME_fnc_ownerDispatch;
};
if (!isNil "ACME_fnc_efastSyncSend") then {["begin"] call ACME_fnc_efastSyncSend;};

if (ACME_EFAST_debug) then {
    (format ["begin|medic attached at %1 dir %2 (proof 2: [-0.743,0.136,-0.001] dir 82)|kneel %3|box center in his axes %4 (proof 2: [-0.042,0.725,0.19]), %5 cm over the ground|probe own model %6, contact face %7|phone %8|first pose %9|view mode %10, mouse mode %11|camera view before %12, weapon before '%13'",
        _off call ACME_EFAST_r3, round _rel, ACME_EFAST_kneel, (_med worldToModel (ASLToAGL ACME_EFAST_boxC)) call ACME_EFAST_r3,
        (((ACME_EFAST_boxC select 2) - (ACME_EFAST_boxC call ACME_EFAST_terr)) * 100) call ACME_EFAST_r1, _ownProbe, ACME_EFAST_tip call ACME_EFAST_r3,
        !isNull ACME_EFAST_phone, ACME_EFAST_reachCur, missionNamespace getVariable ["ACME_EFAST_viewMode", 0], missionNamespace getVariable ["ACME_EFAST_mouseMode", 0],
        ACME_EFAST_view0, ACME_EFAST_weapon0]) call ACME_EFAST_log;
};
true
