// Display teardown may race a replacement display. Retire only owned decoder IDs.
if (canSuspend) exitWith {private _args = _this; isNil {_args call ACME_fnc_stethoscopeAudioStop;};};
params ["_channels",["_resetGain",false]];
private _now = diag_tickTime;
{
    {
        if ([_x,_now] call ACME_fnc_stethoscopeAudioOwned) then {stopSound (_x select 0);};
    } forEach (_x param [11,[]]);
    if (_resetGain) then {_x set [2,0];};
    _x set [11,[]];
    _x set [1,""];
} forEach _channels;
