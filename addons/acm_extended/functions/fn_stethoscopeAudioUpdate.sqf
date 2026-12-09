// Arma latches volume at launch and some audio backends ignore file seeks.
// Each short clip starts at zero and ends in a soft fade. Adjacent clips
// overlap by 60 ms, so movement never cuts or seeks into a playing sample.
if (canSuspend) exitWith {private _args = _this; isNil {_args call ACME_fnc_stethoscopeAudioUpdate;};};
params ["_channels","_targets","_dt","_now",["_requests",[]]];
if (isNil "ACME_stethClipDurations") then {
    ACME_stethClipDurations = createHashMapFromArray
#include "..\sound\scope\durations.inc"
    ;
};
{
    _x params ["_index","_class","_pitch","_cadence"];
    private _ch = _channels select _index;
    _ch set [1,_class];
    _ch set [3,_pitch];
    _ch set [4,_now];
    _ch set [5,ACME_stethClipDurations getOrDefault [_class,_cadence]];
    _ch set [7,-1];
    _ch set [9,_now];
} forEach _requests;

private _sum = 0;
{
    private _target = _targets select _forEachIndex;
    private _gain = (_x select 2) + (_target - (_x select 2)) * (1 - exp (-_dt / 0.11));
    if (_dt <= 0 && {(_x select 4) == _now}) then {_gain = _target;};
    _x set [2,_gain];
    if ((_x select 1) != "") then {_sum = _sum + _gain;};
} forEach _channels;

{
    private _ch = _x;
    _ch params ["","_class","_gain","_pitch","_origin","_duration"];
    private _live = (_ch param [11,[]]) select {_now < (_x select 9)};
    _ch set [11,_live];
    if (_class != "") then {
        private _phase = ((_now - _origin) max 0) * _pitch;
        private _chunk = floor (_phase / 0.120);
        if (_phase >= _duration) then {
            _ch set [1,""];
        } else {
            private _level = 0.85 * _gain / (_sum max 1);
            if (_level >= 0.001 && {_chunk != (_ch select 7)} && {_now >= (_ch select 9)}) then {
                private _path = format ["acm_extended\sound\scope\%1_%2.wav",_class,_chunk];
                // UI channel (not an effect): ACE's lowered outside audio must not turn the chest sounds down.
                private _id = playSoundUI [_path,_level,_pitch,false];
                _ch set [9,_now + 0.045];
                if (_id >= 0) then {
                    private _info = soundParams _id;
                    if (count _info >= 5 && {(_info select 2)>0}) then {
                        _ch set [7,_chunk];
                        private _proof = [_info select 0,_info select 2,_info select 3,_info select 1,_now];
                        _live pushBack [_id,_path,0,_pitch,0,0,_proof,0,_level,_now + (_info select 2)/_pitch + 0.12];
                    } else {stopSound _id;};
                };
            };
        };
    };
} forEach _channels;
