/* Glass without baked images: blur the 3D scene behind the transfusion menu with the engine's own
 * post-process while the menu is open. Presentation only; the effect is destroyed with the display. */
params [["_display",displayNull]];
if (isNull _display) exitWith {};
private _staleBlur = uiNamespace getVariable ["ACME_txGlassBlur",-1];
if (_staleBlur >= 0) then {ppEffectDestroy _staleBlur;};
private _blur = -1;
private _blurPriority = 437;
while {_blur < 0 && {_blurPriority < 447}} do {
    _blur = ppEffectCreate ["DynamicBlur",_blurPriority];
    _blurPriority = _blurPriority + 1;
};
if (_blur >= 0) then {
    _blur ppEffectEnable true;
    _blur ppEffectAdjust [3.2];
    _blur ppEffectCommit 0.15;
};
uiNamespace setVariable ["ACME_txGlassBlur",_blur];
_display displayAddEventHandler ["Unload",{
    private _blur = uiNamespace getVariable ["ACME_txGlassBlur",-1];
    if (_blur >= 0) then {ppEffectDestroy _blur;};
    uiNamespace setVariable ["ACME_txGlassBlur",-1];
}];
