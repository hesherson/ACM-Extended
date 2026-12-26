// Block I (2026-12-23): the spine3-drawn bag (C) against the bag where the vanilla launcher proxy would put it (V).
private _base = [5015, 5020, 0];
[_base, 0] call TQ_place;
sleep 1;
if (primaryWeapon player == "") then {player addWeapon "arifle_MX_F"};
removeBackpack player;
if (secondaryWeapon player != "") then {player removeWeapon secondaryWeapon player};
sleep 1;
["give", player] call acme_sked_fnc_talonBag; sleep 1.5; ["fit", player] call acme_sked_fnc_talonBag; sleep 1;
// stop the 4 Hz watcher touching this copy, so hideObject sticks
acme_sked_talonWorn = [];
TQ_prox = "proxy:\a3\characters_f\proxies\launcher.001";
TQ_V = createSimpleObject ["\acme_talon\talon_carry_bag.p3d", getPosASL player, true];
TQ_Von = true;
addMissionEventHandler ["EachFrame", {
    if (isNull TQ_V) exitWith {};
    private _p = player selectionPosition [TQ_prox, 1];
    (player selectionVectorDirAndUp [TQ_prox, 1]) params ["_d", "_u"];
    TQ_V setPosWorld (player modelToWorldVisualWorld _p);
    TQ_V setVectorDirAndUp [player vectorModelToWorldVisual _d, player vectorModelToWorldVisual _u];
    TQ_V hideObject !TQ_Von;
}];
{
    _x params ["_st", "_move"];
    player switchMove _move; sleep 1.5;
    private _c = player getVariable ["acme_sked_talonWornCopy", objNull];
    (player selectionVectorDirAndUp [TQ_prox, 1]) params ["_pd", "_pu"];
    private _pp = player selectionPosition [TQ_prox, 1];
    private _rel = [
        (_c worldToModelVisual (player modelToWorldVisual _pp)) call TQ_f3,
        (_c vectorWorldToModelVisual (player vectorModelToWorldVisual _pd)) call TQ_f3,
        (_c vectorWorldToModelVisual (player vectorModelToWorldVisual _pu)) call TQ_f3];
    (format ["I %1: proxy in copy frame [pos,dir,up] %2; proxy in man [pos,dir,up] %3; copy in man [origin,dir,up] %4", _st, _rel,
        [_pp call TQ_f3, _pd call TQ_f3, _pu call TQ_f3],
        [(player worldToModelVisual (_c modelToWorldVisual [0,0,0])) call TQ_f3, (player vectorWorldToModelVisual (vectorDirVisual _c)) call TQ_f3, (player vectorWorldToModelVisual (vectorUpVisual _c)) call TQ_f3]]) call TQ_log;
    {
        _x params ["_who"];
        TQ_Von = _who == "V"; _c hideObject (_who == "V"); sleep 0.3;
        [player modelToWorldVisual [0, -2.2, 1.3], player modelToWorldVisual [0, 0, 1.15], 0.6, format ["i_%1_%2_back", _st, _who]] call TQ_at;
        [player modelToWorldVisual [0, 0.3, 3.2], player modelToWorldVisual [0, -0.1, 1.2], 0.6, format ["i_%1_%2_above", _st, _who]] call TQ_at;
    } forEach [["C"], ["V"]];
    _c hideObject false; TQ_Von = false;
    call TQ_camOff;
} forEach [["rifle", "AmovPercMstpSrasWrflDnon"], ["lowered", "AmovPercMstpSlowWrflDnon"], ["walk", "AmovPercMwlkSlowWrflDf"]];
"I"
