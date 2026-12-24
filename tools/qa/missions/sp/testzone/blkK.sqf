// Block K (2026-12-23): the fixed Talon carry bag, with no backpack and with a Kitbag, rifle raised and lowered.
private _base = [5015, 5020, 0];
[_base, 0] call TQ_place;
sleep 1;
if (primaryWeapon player == "") then {player addWeapon "arifle_MX_F"};
{
    _x params ["_tag", "_pack"];
    removeBackpack player;
    if (_pack != "") then {player addBackpack _pack};
    if (secondaryWeapon player != "") then {player removeWeapon secondaryWeapon player};
    sleep 1;
    ["give", player] call acme_sked_fnc_talonBag; sleep 1.5; ["fit", player] call acme_sked_fnc_talonBag; sleep 1;
    {
        _x params ["_st", "_move"];
        player switchMove _move; sleep 1.5;
        private _c = player getVariable ["acme_sked_talonWornCopy", objNull];
        private _bb = boundingBoxReal _c; private _lo = _bb select 0; private _hi = _bb select 1; private _zmin = 1e9;
        {_zmin = _zmin min ((player worldToModelVisual (_c modelToWorldVisual _x)) select 2)} forEach [[_lo#0,_lo#1,_lo#2],[_hi#0,_lo#1,_lo#2],[_lo#0,_hi#1,_lo#2],[_hi#0,_hi#1,_lo#2],[_lo#0,_lo#1,_hi#2],[_hi#0,_lo#1,_hi#2],[_lo#0,_hi#1,_hi#2],[_hi#0,_hi#1,_hi#2]];
        private _pel = (player selectionPosition ["pelvis", "FireGeometry", "AveragePoint"]) select 2;
        (format ["K BAG %1 %2: model '%3' lowest box corner %4 m above his feet, pelvis %5", _tag, _st, _c getVariable ["acme_sked_talonWornModel", ""], _zmin toFixed 3, _pel toFixed 3]) call TQ_log;
        [player modelToWorldVisual [0, -2.2, 1.3], player modelToWorldVisual [0, 0, 1.15], 0.6, format ["k_%1_%2_back", _tag, _st]] call TQ_at;
        [player modelToWorldVisual [-1.5, -1.6, 1.4], player modelToWorldVisual [0, 0, 1.15], 0.6, format ["k_%1_%2_back34", _tag, _st]] call TQ_at;
        [player modelToWorldVisual [-2.2, -0.2, 1.3], player modelToWorldVisual [0, -0.1, 1.15], 0.6, format ["k_%1_%2_left", _tag, _st]] call TQ_at;
        [player modelToWorldVisual [-0.9, -0.9, 1.6], player modelToWorldVisual [-0.1, -0.1, 1.35], 0.45, format ["k_%1_%2_strap", _tag, _st]] call TQ_at;
        [player modelToWorldVisual [0, 0.3, 3.2], player modelToWorldVisual [0, -0.1, 1.2], 0.6, format ["k_%1_%2_above", _tag, _st]] call TQ_at;
        call TQ_camOff;
    } forEach [["rifle", "AmovPercMstpSrasWrflDnon"], ["lowered", "AmovPercMstpSlowWrflDnon"]];
} forEach [["nopack", ""], ["kitbag", "B_Kitbag_mcamo"]];
"K"
