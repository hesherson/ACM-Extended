/* What is seen on and under the casualties near the camera: an airway adjunct on the face, the HPMK laid out under
 * one who is prepped for it (fn_casualtyVisualTick.sqf), a non-rebreather mask that is on (fn_nrbVisualTick.sqf, B409). On this machine for itself; once. (Moved out of
 * fn_postInit.sqf in B394: postInit only calls registration functions.) */
if (!hasInterface || {!isNil "ACME_casualtyVisualPFH"}) exitWith {};
ACME_casualtyVisuals = createHashMap;
ACME_casualtyVisualPFH = [{call ACME_fnc_casualtyVisualTick; call ACME_fnc_nrbVisualTick;}, 0.5, []] call CBA_fnc_addPerFrameHandler;
// Between two ticks: the face of a casualty on a litter is chosen for the length of the chain of attachments he hangs
// on (his animations run twice as fast for every further link, fn_casualtyVisualTick.sqf). When that length changes
// (a litter taken up, a carrier taken in hand: four or eight times as fast in one frame) the tick is run in that
// frame, so no face plays at the wrong speed until the next one.
ACME_faceLinksPFH = [{
    private _changed = false;
    {
        private _unit = _y select 0;
        private _for = _unit getVariable ["ACME_faceLinks", -1];
        if (!_changed && {!isNull _unit} && {_for >= 0}) then {
            private _top = _unit;
            private _links = 0;
            while {!isNull attachedTo _top} do {_top = attachedTo _top; _links = _links + 1;};
            _changed = _links != _for;
        };
    } forEach ACME_casualtyVisuals;
    if (_changed) then {call ACME_fnc_casualtyVisualTick;};
}, 0, []] call CBA_fnc_addPerFrameHandler;
[ACME_fnc_nrbMovingTube, 0, []] call CBA_fnc_addPerFrameHandler;
