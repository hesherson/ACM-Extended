/* Phase 121 / B405: prepared-syringe carousel navigation.
   Selection changes at once (one transaction); the cards then glide by engine-side control interpolation over
   ACME_SK_CarouselAnimSecs (default 0.12 s, 0 = the old instant behaviour). A step only re-lays the Body Map when the
   expanded state actually changes; otherwise it repaints the carousel alone and lets the UI tick refresh the body
   hotspots on its next pass. No per-frame SQF and no deferred second step. */
disableSerialization;
params [["_dir", 1, [0]], ["_steps", 1, [0]]];
if (_dir == 0) exitWith {};
_dir = if (_dir < 0) then {-1} else {1};
// Existing A/D callers remain one step; only an outer-slot click requests two.
_steps = if (_steps == 2) then {2} else {1};
private _d = findDisplay 84000;
if (isNull _d || {(uiNamespace getVariable ["ACME_SK_View", "syringe"]) != "body"}) exitWith {};
if (uiNamespace getVariable ["ACME_SK_TagEditMode", false]) exitWith {};
if (uiNamespace getVariable ["ACME_SK_InjectionBusy", false]) exitWith {};

private _store = [ACE_player] call ACME_fnc_skStoreEnsureIds;
private _n = count _store;
if (_n < 1) exitWith {};

// Preserve the old navigation presentation/selection policy, but commit the result immediately.
// A selected flush owns different geometry and hotspots; leaving it needs the full pass like an expansion.
private _wasExpanded = (uiNamespace getVariable ["ACME_SK_CarouselExpanded", false]) && {(uiNamespace getVariable ["ACME_SK_SelFlush", ""]) == ""};
uiNamespace setVariable ["ACME_SK_CarouselExpanded", true];
uiNamespace setVariable ["ACME_SK_CarouselHover", false];
uiNamespace setVariable ["ACME_SK_CarouselCollapseAt", diag_tickTime + 1.35];
uiNamespace setVariable ["ACME_SK_DiscardArmedId", ""];
uiNamespace setVariable ["ACME_SK_CarouselBusy", false];

private _idx = [_store] call ACME_fnc_skSelectedIndex;
if (_idx < 0) then {_idx = 0;};
private _moved = 0;
if (_n > 1) then {
    private _new = ((_idx + (_dir * _steps)) mod _n);
    if (_new < 0) then {_new = _new + _n;};
    [_new, _store] call ACME_fnc_skSelectStored;
    if (_new != _idx) then {_moved = _dir * _steps;};
};
// The render consumes this once and turns it into the slide's start offset.
uiNamespace setVariable ["ACME_SK_CarouselSlideSteps", _moved];
uiNamespace setVariable ["ACME_SK_EpiDoseChoice", 0];
uiNamespace setVariable ["ACME_SK_SelFlush", ""];
uiNamespace setVariable ["ACME_SK_SiteIdx", -1];
// The [0] argument keeps callers' "no explicit request" meaning; a step asks for its glide through this one-shot
// flag (layout reads it, render consumes it) and through ACME_SK_CarouselSlideSteps above.
if (!_wasExpanded) then {uiNamespace setVariable ["ACME_SK_CarouselAnimOnce", true];};
if (!_wasExpanded) then {[0] call ACME_fnc_skDynamicLayout;};
[0] call ACME_fnc_skCarouselRender;
if (!_wasExpanded) then {call ACME_fnc_skBuildHotspots;} else {_d setVariable ["ACME_SK_NextHotspots", 0];};
