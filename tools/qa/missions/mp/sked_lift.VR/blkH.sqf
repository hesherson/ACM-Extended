// ======== H: what a player who is the casualty runs into: eye shield, carried and awake, muffled hearing, his kit after a respawn ========
LFT_H0 = 0 call LFT_pat;
if (!LFT_hasHelper) exitWith {{[_x, "no helper"] call LFT_no} forEach ["an eye shield goes onto a player", "carried on when he passes out again", "his hearing stays muffled", "he respawns with his own kit"]};
LFT_H_h = {(missionNamespace getVariable ["LFT_in_helper", [objNull]]) select 0};
LFT_H_down = {
    params ["_at"];
    ["helper", {params ["_a"]; [_a, 90] call LFT_put; [player, true, 1e6, true] call ace_medical_fnc_setUnconscious; true}, [_at]] call LFT_on;
    sleep 12;
};
["an eye shield on a player", {
    private _h = call LFT_H_h;
    // (the machine of the casualty decides, and it cannot ask who owns the medic)
    ["helper", {player setVariable ["ACM_ophthalmology_eyeInjuries", [0.3, 1], true]; true}] call LFT_on; sleep 1;
    if (backpack player == "") then {player addBackpack "B_Carryall_khk"};
    player addItem "ACME_EyeCover"; player addItem "ACME_EyeCover";
    private _have = {{_x == "ACME_EyeCover"} count (items player)};
    private _n = call _have;
    [_h, 1] call LFT_by; sleep 0.5;
    private _can = [player, _h, "head", "EyeShield"] call ace_medical_treatment_fnc_canTreat;
    [player, _h, "head", "EyeShield"] call ace_medical_treatment_fnc_treatment;
    private _on = [{(hmd _h) find "ACME_EyeCover" == 0}, 14] call LFT_wait; sleep 1.5;
    private _his = ["helper", {[hmd player, player getVariable ["ACM_ophthalmology_eyeShieldItem", ""]]}] call LFT_on;
    ["an eye shield goes onto a player", _on, format ["offered %1, worn here '%2', on his machine %3, shields %4 to %5", _can, hmd _h, _his, _n, call _have]] call LFT_ok;
    ["and it costs one shield", (call _have) == _n - 1, format ["%1 to %2", _n, call _have]] call LFT_ok;
    ["helper", {player setVariable ["ACM_ophthalmology_eyeInjuries", [1, 1], true]; if ((hmd player) find "ACME_EyeCover" == 0) then {player unlinkItem (hmd player)}; true}] call LFT_on;
}, 40] call LFT_step;
["a carried player", {
    private _h = call LFT_H_h;
    [LFT_station vectorAdd [0, 12, 0]] call LFT_H_down;
    [_h, 1] call LFT_by; sleep 0.4;
    if !(["he can be carried", [{[player, _h] call ace_dragging_fnc_canCarry}, 8] call LFT_wait, animationState _h] call LFT_ok) exitWith {};
    [player, _h] call ace_dragging_fnc_startCarry;
    private _up = {player getVariable ["ace_dragging_isCarrying", false] && {(player getVariable ["ace_dragging_carriedObject", objNull]) isEqualTo _h} && {(attachedTo _h) isEqualTo player}};
    if !(["he lies on the shoulder", [_up, 20] call LFT_wait, ""] call LFT_ok) exitWith {}; sleep 2;
    ["helper", {[false] call LFT_wake}] call LFT_on; sleep 4;
    private _awake = !(_h getVariable ["ACE_isUnconscious", false]);
    private _p = ["helper", {[dialog, !isNil {player getVariable "ACM_core_CancelCarryingActionID"}]}] call LFT_on;
    if !(["awake he is carried on", _awake && {call _up}, format ["awake %1, dialog and prompt on his screen %2", _awake, _p]] call LFT_ok) exitWith {};
    ["he has the prompt to be put down", (_p param [1, false]) isEqualTo true, str _p] call LFT_ok;
    ["helper", {[player, true, 1e6, true] call ace_medical_fnc_setUnconscious; true}] call LFT_on; sleep 5;
    _p = ["helper", {[dialog, !isNil {player getVariable "ACM_core_CancelCarryingActionID"}]}] call LFT_on;
    ["carried on when he passes out again", (_h getVariable ["ACE_isUnconscious", false]) && {call _up}, format ["out %1, still carried %2, dialog and prompt %3", _h getVariable ["ACE_isUnconscious", false], call _up, _p]] call LFT_ok;
    ["no prompt while he is out", (_p param [1, true]) isEqualTo false, str _p] call LFT_ok;
    ["helper", {[false] call LFT_wake}] call LFT_on; sleep 4;
    _p = ["helper", {[dialog, !isNil {player getVariable "ACM_core_CancelCarryingActionID"}]}] call LFT_on;
    ["awake again he has the prompt again", (call _up) && {(_p param [1, false]) isEqualTo true}, format ["carried %1, %2", call _up, _p]] call LFT_ok;
    [player, _h] call ace_dragging_fnc_dropObject_carry; sleep 4;
    _p = ["helper", {[dialog, !isNil {player getVariable "ACM_core_CancelCarryingActionID"}]}] call LFT_on;
    ["put down, the prompt is gone", isNull attachedTo _h && {(_p param [1, true]) isEqualTo false}, str _p] call LFT_ok;
    ["helper", {[] call LFT_wake}] call LFT_on; sleep 2;
}, 90] call LFT_step;
["muffled hearing", {
    private _r = ["helper", {
        private _before = soundVolume; private _was = missionNamespace getVariable ["ACME_sys_obtunded", false];
        ACME_sys_obtunded = true; player setVariable ["ACME_obtunded_manual", true, true]; player setVariable ["ACME_obtunded", true, true];
        private _heard = []; for "_i" from 1 to 6 do {sleep 1; _heard pushBack (parseNumber (soundVolume toFixed 2))};
        player setVariable ["ACME_obtunded_manual", false, true]; player setVariable ["ACME_obtunded", false, true]; ACME_sys_obtunded = _was;
        sleep 3;
        [_before, _heard, soundVolume, missionNamespace getVariable ["ace_hearing_enableCombatDeafness", "none"], uiNamespace getVariable ["ACME_ObtundedActive", false]]
    }, [], 20] call LFT_on;
    if (!(_r isEqualType []) || {count _r != 5}) exitWith {["his hearing stays muffled", str _r] call LFT_no};
    _r params ["_before", "_heard", "_after"];
    ["his hearing stays muffled", selectMax (_heard select [2, 4]) < 0.85, format ["volume before %1, each second %2, after %3, ACE combat deafness %4", _before, _heard, _after, _r select 3]] call LFT_ok;
    ["and comes back", _after > 0.9, format ["%1", _after]] call LFT_ok;
}, 30] call LFT_step;
["his kit after a respawn", {
    private _h = call LFT_H_h;
    LFT_newBody = nil;
    private _kit = ["helper", {
        ace_respawn_SavePreDeathGear = true;
        [player, ["arifle_MX_F", "", "", "", ["30Rnd_65x39_caseless_mag", 30], [], ""]] call {params ["_u", "_w"]; private _l = getUnitLoadout _u; _l set [0, _w]; _l set [6, "H_HelmetB"]; _l set [7, "G_Tactical_Clear"]; _u setUnitLoadout _l};
        sleep 0.5; private _l = getUnitLoadout player;
        [(_l select 0) param [0, ""], (_l select 3) param [0, ""], (_l select 4) param [0, ""], (_l select 5) param [0, ""], _l select 6, _l select 7]
    }] call LFT_on;
    private _o = objNull;
    [LFT_station vectorAdd [0, 24, 0]] call LFT_H_down;
    _o = ["ACME_SKED_Open", _h] call LFT_beside; sleep 1.5; _o = [_h, _o] call LFT_quick; sleep 1;
    ["he is strapped in and undressed", !isNull _o && {uniform _h == ""} && {primaryWeapon _h == ""}, format ["on %1, uniform '%2'", _o call LFT_name, uniform _h]] call LFT_ok;
    ["helper", {player allowDamage true; player setDamage 1; true}, [], 6] call LFT_on;
    if !(["he respawns after that", [{!isNil "LFT_newBody"}, 20] call LFT_wait, ""] call LFT_ok) exitWith {};
    LFT_newBody params ["_new", "_old"]; sleep 4;
    LFT_in_helper = [_new, false, 0]; publicVariable "LFT_in_helper";
    private _now = ["helper", {
        ace_respawn_SavePreDeathGear = false; private _l = getUnitLoadout player;
        [(_l select 0) param [0, ""], (_l select 3) param [0, ""], (_l select 4) param [0, ""], (_l select 5) param [0, ""], _l select 6, _l select 7]
    }] call LFT_on;
    ["he respawns with his own kit", _now isEqualTo _kit, format ["had %1, has %2", _kit, _now]] call LFT_ok;
    ["his old body lies there strapped in", !isNull _old && {!alive _old} && {(attachedTo _old) isEqualTo _o}, _old call LFT_name] call LFT_ok;
}, 70] call LFT_step;
["his plate carrier beside him at his death", {
    LFT_newBody = nil;
    private _h = call LFT_H_h;
    ["server", {addMissionEventHandler ["EntityRespawned", {
        params ["_new", "_old"];
        diag_log text format ["LFT|INFO|server kit and locality numbers at the respawn|new body %1, old body %2", [_new getVariable ["ACME_equipmentKitEpoch", -1], _new getVariable ["ACME_providerLocalityEpoch", -1]], [_old getVariable ["ACME_equipmentKitEpoch", -1], _old getVariable ["ACME_providerLocalityEpoch", -1]]];
    }]; true}] call LFT_on;
    private _syringe = ["helper", {
        ace_respawn_SavePreDeathGear = true;
        // (no other pocket: the prepared syringe goes into the vest. Its contents are kept by the server under its own
        // number, which has to be asked for again when it comes back)
        removeVest player; removeUniform player; removeBackpackGlobal player; player addVest "V_PlateCarrier1_rgr"; private _v = vestContainer player;
        _v addItemCargoGlobal ["ACE_fieldDressing", 4]; _v addMagazineCargoGlobal ["30Rnd_65x39_caseless_mag", 2];
        private _entry = ["EpinephrineCardiac", 10, 1, "Test syringe", 9, [], "epiMixB12"]; while {count _entry < 13} do {_entry pushBack ""}; _entry set [12, "flush"];
        [player, [_entry]] call ACME_fnc_narcStoreCommit;
        // (and an opened vial of morphine, half used)
        [player, createHashMapFromArray [["Morphine", ((["Morphine"] call ACME_fnc_vialCapacity) / 2) max 0.1]]] call ACME_fnc_openVialStoreCommit; sleep 3;
        [magazineCargo vestContainer player, count (player getVariable ["ACME_narcStore", []])]
    }, [], 12] call LFT_on;
    ["he has a prepared syringe in his vest", ((_syringe select 0) findIf {(_x find "ACME_PreparedSyringe") == 0}) >= 0 && {(_syringe select 1) == 1}, str _syringe] call LFT_ok;
    [LFT_station vectorAdd [0, 36, 0]] call LFT_H_down;
    private _cargoOf = {(LFT_in_helper select 0) getVariable ["ACME_carrierCargo", objNull]};
    [player, _h, false] call ACME_fnc_manualPlateCarrierCommit;
    if !(["his carrier comes off", [{!isNull (call _cargoOf) && {vest _h == ""} && {(_h getVariable ["ACME_manualPlateCarrierState", ""]) == "off"}}, 25] call LFT_wait, format ["vest '%1', state '%2'", vest _h, _h getVariable ["ACME_manualPlateCarrierState", ""]]] call LFT_ok) exitWith {};
    sleep 1; private _cargo = call _cargoOf;
    _cargo addItemCargoGlobal ["ACE_fieldDressing", -3]; sleep 1;
    private _left = {{_x == "ACE_fieldDressing"} count _this};
    ["three dressings are used out of it", ((itemCargo _cargo) call _left) == 1, str (itemCargo _cargo)] call LFT_ok;
    // another medic puts a prepared syringe of his own into it, as through the inventory: the server has it down as his
    removeBackpackGlobal player; player addBackpackGlobal "B_Carryall_khk"; sleep 0.5;
    private _entry = ["EpinephrineCardiac", 10, 1, "Another medic's syringe", 9, [], "epiMixB12"]; while {count _entry < 13} do {_entry pushBack ""}; _entry set [12, "flush"];
    [player, [_entry]] call ACME_fnc_narcStoreCommit;
    private _mine = [];
    [{
        {if (!isNull _x) then {{if (((_x select 0) find "ACME_PreparedSyringe") == 0) then {_mine = _x}} forEach magazinesAmmoCargo _x}} forEach [uniformContainer player, vestContainer player, backpackContainer player];
        _mine isNotEqualTo []
    }, 8] call LFT_wait;
    if (_mine isNotEqualTo []) then {
        [player, _mine select 0, _mine select 1] call ace_common_fnc_removeSpecificMagazine;
        _cargo addMagazineAmmoCargo [_mine select 0, 1, _mine select 1]; sleep 2;
    };
    private _heldBy = (missionNamespace getVariable [format ["ACME_inventoryToken_%1", _mine param [1, 0]], []]) param [3, objNull];
    ["another medic's syringe lies in it too", ({((_x select 0) find "ACME_PreparedSyringe") == 0} count magazinesAmmoCargo _cargo) == 2 && {_heldBy isEqualTo player},
        format ["%1, written down to %2; his own: %3, asked for %4", magazinesAmmoCargo _cargo, _heldBy call LFT_name, _mine, values (player getVariable ["ACME_inventoryPending", createHashMap])]] call LFT_ok;
    // every change of what he carries and of the restore, from his death on
    ["helper", {
        LFT_kitTrace = [diag_tickTime, "", player];
        [{
            LFT_kitTrace params ["_since", "_last", "_old"];
            if (diag_tickTime - _since > 25) exitWith {[_this select 1] call CBA_fnc_removePerFrameHandler;};
            private _cargo = player getVariable ["ACME_carrierCargo", objNull];
            private _pend = player getVariable ["ACME_persistenceRestorePending", []];
            private _keys = {keys (_this getVariable ["ACME_inventoryPending", createHashMap])};
            private _now = str [["new body", player isNotEqualTo _old, alive player, "kit", player getVariable ["ACME_equipmentKitEpoch", -1]],
                ["restore", if (_pend isEqualTo []) then {"none"} else {(_pend select 5) >= 0}, player getVariable ["ACME_persistenceLastRestoreOK", "-"], count (player getVariable ["ACME_equipmentRestoreJournal", []])],
                ["vest", vest player, magazinesAmmoCargo vestContainer player], ["cargo", netId _cargo, if (isNull _cargo) then {[]} else {magazinesAmmoCargo _cargo}],
                ["asked", player call _keys, if (isNull _cargo) then {[]} else {_cargo call _keys}],
                ["syringes", count (player getVariable ["ACME_narcStore", []])], ["vials", str (player getVariable ["ACME_infusion_openVials", createHashMap])]];
            if (_now != _last) then {LFT_kitTrace set [1, _now]; diag_log text format ["LFT|KIT|+%1 s|%2", (diag_tickTime - _since) toFixed 2, _now];};
        }, 0] call CBA_fnc_addPerFrameHandler;
        // (No save is asked for here: the one at his death has to be the first since his carrier came off. That one took the
        // syringe out of the carrier for a moment, came back empty, and he respawned without syringe and vials.)
        true
    }] call LFT_on;
    ["helper", {player allowDamage true; player setDamage 1; true}, [], 6] call LFT_on;
    if !(["he respawns after that too", [{!isNil "LFT_newBody"}, 20] call LFT_wait, ""] call LFT_ok) exitWith {};
    LFT_newBody params ["_new"]; sleep 8;
    LFT_in_helper = [_new, false, 0]; publicVariable "LFT_in_helper";
    private _now = ["helper", {
        ace_respawn_SavePreDeathGear = false;
        [vest player, itemCargo vestContainer player, magazineCargo vestContainer player, player getVariable ["ACME_persistenceLastRestoreOK", "none"], player getVariable ["ACME_manualPlateCarrierState", ""], count (player getVariable ["ACME_narcStore", []])]
    }] call LFT_on;
    ["he has his carrier back, with what was left in it", (_now select 0) == "V_PlateCarrier1_rgr" && {((_now select 1) call _left) == 1} && {({_x == "30Rnd_65x39_caseless_mag"} count (_now select 2)) == 2}, str _now] call LFT_ok;
    private _vial = ["helper", {[(player getVariable ["ACME_infusion_openVials", createHashMap]) getOrDefault ["Morphine", 0], [player] call ACME_fnc_persistenceReady, player getVariable ["ACME_bloodLastRestoreOK", "none"],
        [([player, "holder"] call ACME_fnc_coolerSnapshot) isEqualTo [], ([player] call ACME_fnc_inventorySnapshot) isEqualTo [], ([player] call ACME_fnc_equipmentSnapshot) isEqualTo []],
        (player getVariable ["ACME_persistenceRestorePending", []]) param [5, "settled"], player getVariable ["ACME_bloodRestoreOutbox", "none"], player getVariable ["ACME_bloodRestoreUnresolved", "none"]]}] call LFT_on;
    ["and his opened vial is as it was", (_vial select 0) > 0, format ["left in it, ready, blood answered, parts busy, restore under way: %1", _vial]] call LFT_ok;
    ["and both prepared syringes, with what is in them", ({(_x find "ACME_PreparedSyringe") == 0} count (_now select 2)) == 2 && {(_now select 5) == 2}, str _now] call LFT_ok;
    [LFT_station vectorAdd [0, 36, 0]] call LFT_H_down; _h = call LFT_H_h;
    [player, _h, false] call ACME_fnc_manualPlateCarrierCommit;
    ["and it comes off him again in his new life", [{!isNull (call _cargoOf) && {vest _h == ""}}, 25] call LFT_wait, format ["vest '%1', state '%2'", vest _h, _h getVariable ["ACME_manualPlateCarrierState", ""]]] call LFT_ok;
    ["helper", {[] call LFT_wake}] call LFT_on; sleep 2;
}, 130] call LFT_step;
["strapped in while somebody is at his chest", {
    private _h = call LFT_H_h;
    ["helper", {
        if (uniform player == "") then {player forceAddUniform "U_B_CombatUniform_mcam"}; if (backpack player == "") then {player addBackpackGlobal "B_Carryall_khk"};
        removeVest player; player addVest "V_PlateCarrier1_rgr"; private _v = vestContainer player;
        _v addItemCargoGlobal ["ACE_fieldDressing", 4]; _v addMagazineCargoGlobal ["30Rnd_65x39_caseless_mag", 2]; true
    }] call LFT_on;
    [LFT_station vectorAdd [0, 48, 0]] call LFT_H_down;
    private _cargo = {_h getVariable ["ACME_carrierCargo", objNull]};
    [_h, player, "lfth:chest", true, "auscultation"] call ACME_fnc_chestAccessVestEvent;
    if !(["his carrier comes off for the chest", [{!isNull (call _cargo) && {vest _h == ""}}, 25] call LFT_wait, format ["vest '%1'", vest _h]] call LFT_ok) exitWith {};
    private _o = ["ACME_SKED_Open", _h] call LFT_beside; sleep 1.5; _o = [_h, _o] call LFT_quick; sleep 1;
    ["strapped in without it", !isNull _o && {uniform _h == ""} && {!isNull (call _cargo)}, format ["on %1, uniform '%2'", _o call LFT_name, uniform _h]] call LFT_ok;
    [_h, player, "lfth:chest", false, "auscultation"] call ACME_fnc_chestAccessVestEvent; sleep 5;
    ["the care ends: it stays beside him while he is undressed", vest _h == "" && {!isNull (call _cargo)}, format ["vest '%1', cargo %2", vest _h, !isNull (call _cargo)]] call LFT_ok;
    [player, "unstrap", _o] call acme_sked_fnc_request;
    ["unstrapped he has it on again", [{vest _h == "V_PlateCarrier1_rgr" && {uniform _h != ""}}, 20] call LFT_wait, format ["vest '%1', uniform '%2'", vest _h, uniform _h]] call LFT_ok; sleep 4;
    private _in = ["helper", {[vest player, itemCargo vestContainer player, magazineCargo vestContainer player]}] call LFT_on;
    private _ground = (_h nearObjects 12) select {("V_PlateCarrier1_rgr" in (itemCargo _x))};
    ["once, with all that was in it", ({_x == "ACE_fieldDressing"} count (_in select 1)) == 4 && {count (_in select 2) == 2} && {_ground isEqualTo []} && {isNull (call _cargo)}, format ["%1, on the ground %2, cargo %3", _in, _ground apply {typeOf _x}, !isNull (call _cargo)]] call LFT_ok;
    ["helper", {[] call LFT_wake}] call LFT_on; sleep 2;
}, 90] call LFT_step;
