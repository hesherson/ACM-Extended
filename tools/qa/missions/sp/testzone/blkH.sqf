// Block H (2026-12-23): where the worn Talon carry bag sits on the man, per stance, with no backpack and a Kitbag.
// Logs the drawn copy's bounding box in the man's model frame (x right, y forward, z up) and his body points.
private _base = [5015, 5020, 0];
[_base, 0] call TQ_place;
sleep 1;
if (primaryWeapon player == "") then {player addWeapon "arifle_MX_F"};
TQ_bbMan = {
    params ["_o"];
    private _bb = boundingBoxReal _o; private _lo = _bb select 0; private _hi = _bb select 1;
    private _mn = [1e9,1e9,1e9]; private _mx = [-1e9,-1e9,-1e9];
    {
        private _p = player worldToModelVisual (_o modelToWorldVisual _x);
        for "_i" from 0 to 2 do {_mn set [_i, (_mn select _i) min (_p select _i)]; _mx set [_i, (_mx select _i) max (_p select _i)]};
    } forEach [[_lo#0,_lo#1,_lo#2],[_hi#0,_lo#1,_lo#2],[_lo#0,_hi#1,_lo#2],[_hi#0,_hi#1,_lo#2],[_lo#0,_lo#1,_hi#2],[_hi#0,_lo#1,_hi#2],[_lo#0,_hi#1,_hi#2],[_hi#0,_hi#1,_hi#2]];
    [_mn call TQ_f3, _mx call TQ_f3, (player worldToModelVisual (_o modelToWorldVisual [0,0,0])) call TQ_f3,
     (player vectorWorldToModelVisual (vectorDirVisual _o)) call TQ_f3, (player vectorWorldToModelVisual (vectorUpVisual _o)) call TQ_f3]
};
TQ_body = {
    private _r = [];
    {
        private _p = player selectionPosition [_x, "FireGeometry", "AveragePoint"];
        _r pushBack [_x, _p call TQ_f3];
    } forEach ["spine3", "spine2", "pelvis", "leftshoulder", "rightshoulder", "leftarm", "neck"];
    _r pushBack ["launcherProxy", (player selectionPosition ["proxy:\a3\characters_f\proxies\launcher.001", 1]) call TQ_f3];
    _r
};
{
    _x params ["_tag", "_pack"];
    removeBackpack player;
    if (_pack != "") then {player addBackpack _pack};
    if (secondaryWeapon player != "") then {player removeWeapon secondaryWeapon player};
    sleep 1;
    ["give", player] call acme_sked_fnc_talonBag;
    sleep 1.5;
    ["fit", player] call acme_sked_fnc_talonBag;
    sleep 1;
    {
        _x params ["_st", "_move"];
        player switchMove _move; sleep 1.5;
        private _copy = player getVariable ["acme_sked_talonWornCopy", objNull];
        (format ["H BAG %1 %2: pack '%3' bag '%4' model '%5' bb[min,max,origin,dir,up] %6 body %7", _tag, _st, backpack player, secondaryWeapon player,
            _copy getVariable ["acme_sked_talonWornModel", ""], [_copy] call TQ_bbMan, call TQ_body]) call TQ_log;
        [player modelToWorldVisual [0, -2.2, 1.3], player modelToWorldVisual [0, 0, 1.15], 0.6, format ["h_%1_%2_back", _tag, _st]] call TQ_at;
        [player modelToWorldVisual [-2.2, -0.2, 1.3], player modelToWorldVisual [0, -0.1, 1.15], 0.6, format ["h_%1_%2_left", _tag, _st]] call TQ_at;
        [player modelToWorldVisual [0, 0.3, 3.2], player modelToWorldVisual [0, -0.1, 1.2], 0.6, format ["h_%1_%2_above", _tag, _st]] call TQ_at;
        call TQ_camOff;
    } forEach [["rifle", "AmovPercMstpSrasWrflDnon"], ["unarmed", "AmovPercMstpSnonWnonDnon"], ["lowered", "AmovPercMstpSlowWrflDnon"]];
} forEach [["nopack", ""], ["kitbag", "B_Kitbag_mcamo"]];
"H"
