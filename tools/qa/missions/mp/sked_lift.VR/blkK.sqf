// ======== K: blood coolers and the mixing of a drug, on a dedicated server: the medic is on one machine, the server decides ========
// Every machine counts for itself how often it took a unit over (ACME_providerLocalityEpoch). The server compared its own
// count with the medic's: no cooler could be set down, drawn from or picked up, and nobody took a Golden Hour 4U. These
// steps run with the two counts different, as they are for every player, and once more after a respawn-like change.
LFT_K_say = [];
// (what the server answers, as the medic reads it)
LFT_K_eh = ["ACME_coolerBoxReply", {params ["_mode", "", "", "", "", "_ok", "", "", ["_reason", ""]]; LFT_K_say pushBack [_mode, _ok, _reason]}] call CBA_fnc_addEventHandler;
LFT_K_eh4 = ["ACME_coolerTake4UDone", {params ["", "", "_ok", "_reason"]; LFT_K_say pushBack ["take4U", _ok, _reason]}] call CBA_fnc_addEventHandler;
LFT_K_count = {params ["_item"]; {_x == _item} count (items player + magazines player)};
LFT_K_blood = {{(_x find "ACME_BloodBag_") == 0} count _this};
LFT_K_rows = {[player] call ACME_fnc_coolerRows};
["the two machines count differently", {
    if (backpack player == "") then {player addBackpack "B_Carryall_khk"};
    private _srv = ["server", {params ["_u"]; [_u getVariable ["ACME_providerLocalityEpoch", 0], _u getVariable ["ACME_equipmentKitEpoch", 0], owner _u]}, [player]] call LFT_on;
    private _own = [player getVariable ["ACME_providerLocalityEpoch", 0], player getVariable ["ACME_equipmentKitEpoch", 0], clientOwner];
    // (the same by chance would prove nothing: the medic's own count goes on by one, as it does when a unit changes hands)
    if ((_srv select 0) == (_own select 0)) then {player setVariable ["ACME_providerLocalityEpoch", (_own select 0) + 1]; _own set [0, (_own select 0) + 1];};
    ["the medic's count is not the server's", (_srv select 0) != (_own select 0) && {(_srv select 1) == (_own select 1)}, format ["count, kit, owner: server %1, medic %2", _srv, _own]] call LFT_ok;
}, 20] call LFT_step;
["a cooler set down, drawn from and picked up", {
    [LFT_station vectorAdd [0, -8, 0], 0] call LFT_put; sleep 0.5;
    clearAllItemsFromBackpack player;
    // (it is made a cooler of its own, with its units, a moment after he has it)
    player addItemToBackpack "ACME_BloodCooler_CSWB2U";
    [{count (call LFT_K_rows) == 1}, 12] call LFT_wait; sleep 1;
    private _rows = call LFT_K_rows;
    if !(["he carries a filled cooler", count _rows == 1 && {count (((_rows select 0) select 1) select 2) > 0}, str _rows] call LFT_ok) exitWith {};
    private _sid = (_rows select 0) select 0;
    private _units = count (((_rows select 0) select 1) select 2);
    LFT_K_say = [];
    private _asked = ["deploy", player, _sid] call ACME_fnc_coolerBoxRequest;
    private _find = {(nearestObjects [player, ["ACME_BloodCoolerBox_CSWB2U"], 6]) param [0, objNull]};
    [{!isNull (call _find) && {(call LFT_K_rows) isEqualTo []}}, 15] call LFT_wait;
    private _box = call _find;
    if !(["it stands on the ground, and he no longer carries it", _asked && {!isNull _box} && {(call LFT_K_rows) isEqualTo []}, format ["asked %1, box %2, still carried %3, answers %4", _asked, _box call LFT_name, count (call LFT_K_rows), LFT_K_say]] call LFT_ok) exitWith {};
    sleep 2;
    private _in = (itemCargo _box) call LFT_K_blood;
    ["its units are in it", _in == _units, format ["%1 of %2: %3", _in, _units, itemCargo _box]] call LFT_ok;
    private _bag = ((itemCargo _box) select {(_x find "ACME_BloodBag_") == 0}) param [0, ""];
    private _had = [_bag] call LFT_K_count;
    LFT_K_say = [];
    [player, _bag] call ACME_fnc_coolerDraw;
    private _got = [{([_bag] call LFT_K_count) == _had + 1}, 12] call LFT_wait; sleep 1.5;
    ["he draws a unit from it", _got && {((itemCargo _box) call LFT_K_blood) == _in - 1}, format ["%1: %2 to %3 on him, %4 to %5 in it, answers %6", _bag, _had, [_bag] call LFT_K_count, _in, (itemCargo _box) call LFT_K_blood, LFT_K_say]] call LFT_ok;
    // the other medic, at the same box
    private _hisBag = ["helper", {
        params ["_box", "_bag", "_at"];
        [_at, 180] call LFT_put; if (backpack player == "") then {player addBackpackGlobal "B_Carryall_khk"}; sleep 1;
        private _n = {_x == _bag} count (items player + magazines player);
        ["draw", player, _bag, _box] call ACME_fnc_coolerBoxRequest;
        private _t = diag_tickTime; waitUntil {sleep 0.1; ({_x == _bag} count (items player + magazines player)) > _n || {diag_tickTime - _t > 10}};
        [_n, {_x == _bag} count (items player + magazines player)]
    }, [_box, _bag, (getPosATL _box) vectorAdd [0, 1.4, 0]], 18] call LFT_on;
    if (_in > 1) then {["another medic draws one too", _hisBag isEqualTo [_hisBag param [0, 0], (_hisBag param [0, 0]) + 1] && {((itemCargo _box) call LFT_K_blood) == _in - 2}, format ["on him %1, in it %2", _hisBag, (itemCargo _box) call LFT_K_blood]] call LFT_ok;};
    private _rest = (itemCargo _box) call LFT_K_blood;
    LFT_K_say = [];
    ["pack", player, "", _box] call ACME_fnc_coolerBoxRequest;
    [{isNull (call _find) && {count (call LFT_K_rows) == 1}}, 15] call LFT_wait; sleep 1;
    _rows = call LFT_K_rows;
    ["he picks it up again, with what is left in it", isNull (call _find) && {count _rows == 1} && {count (((_rows param [0, ["", ["", 0, []]]]) select 1) select 2) == _rest},
        format ["box %1, carried %2, units left %3, answers %4", (call _find) call LFT_name, _rows, _rest, LFT_K_say]] call LFT_ok;
    ["nothing is left waiting for the server", count (player getVariable ["ACME_coolerBoxRequests", createHashMap]) == 0 && {count (player getVariable ["ACME_coolerIntents", createHashMap]) == 0},
        format ["%1, %2", player getVariable ["ACME_coolerBoxRequests", createHashMap], player getVariable ["ACME_coolerIntents", createHashMap]]] call LFT_ok;
}, 110] call LFT_step;
["Take Golden Hour 4U", {
    [LFT_station vectorAdd [14, -8, 0], 0] call LFT_put; clearAllItemsFromBackpack player; sleep 0.5;
    private _crate = createVehicle ["Box_NATO_Support_F", LFT_station vectorAdd [14, -5.6, 0], [], 0, "CAN_COLLIDE"];
    clearItemCargoGlobal _crate; clearMagazineCargoGlobal _crate; clearWeaponCargoGlobal _crate; clearBackpackCargoGlobal _crate;
    _crate addItemCargoGlobal ["ACME_BloodCooler_CSWB4U", 1]; sleep 2;
    private _in = {"ACME_BloodCooler_CSWB4U" in itemCargo _crate || {"ACME_CoolerCarrier_CSWB4U" in magazineCargo _crate}};
    private _on = {({_x in ["ACME_BloodCooler_CSWB4U", "ACME_CoolerCarrier_CSWB4U"]} count (items player + magazines player)) > 0};
    ["it is found in the crate", ([player] call ACME_fnc_coolerFind4U) isNotEqualTo [], str (magazinesAmmoCargo _crate + itemCargo _crate)] call LFT_ok;
    LFT_K_say = [];
    call ACME_fnc_take4U;
    [{(call _on) && {!(call _in)} && {(player getVariable ["ACME_coolerTake4UPending", []]) isEqualTo []}}, 15] call LFT_wait; sleep 1;
    ["he takes it out of the crate", (call _on) && {!(call _in)}, format ["on him %1, in the crate %2, answers %3, asked for %4", call _on, call _in, LFT_K_say, player getVariable ["ACME_coolerTake4UPending", []]]] call LFT_ok;
    deleteVehicle _crate; clearAllItemsFromBackpack player;
}, 40] call LFT_step;
["a running bag pauses while a drug is mixed into it", {
    private _p = 0 call LFT_pat;
    [_p, 1] call LFT_by; sleep 0.5;
    ["server", {params ["_m", "_u"]; [_m, _u, "leftarm", 1, true, 0] call ACM_circulation_fnc_setIVLocal; true}, [player, _p]] call LFT_on; sleep 2;
    ["server", {params ["_m", "_u"]; [_u, "leftarm", "SalineIV_500", 1, true, 0] call ace_medical_treatment_fnc_ivBagLocal; true}, [player, _p]] call LFT_on;
    private _bags = {(_p getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault ["leftarm", []]};
    private _flow = {((_p getVariable ["ACM_circulation_FluidBagsFlow_IV", []]) param [2, []]) param [0, -1]};
    [{(call _bags) isNotEqualTo [] && {(((call _bags) select 0) param [8, ""]) != ""}}, 12] call LFT_wait; sleep 1;
    private _before = call _flow;
    if !(["a bag runs into his arm", (call _bags) isNotEqualTo [] && {_before > 0}, format ["flow %1, bags %2", _before, call _bags]] call LFT_ok) exitWith {};
    // (as the mixing window asks for it, fn_openFromTransfusionMenu.sqf)
    private _request = format ["mix-flow:%1:%2:%3", clientOwner, serverTime, 1];
    private _args = ["pause", _p, player, _request, "leftarm", true, 0, [_p] call ACME_fnc_clinicalEpoch, [_p, "leftarm", 0] call ACME_fnc_bagIdentity,
        player getVariable ["ACME_equipmentKitEpoch", 0], player getVariable ["ACME_providerLocalityEpoch", 0]];
    player setVariable ["ACME_infusionMixFlowInput", [_request, _p, _args select 7], true];
    [_p, "transfusionMixFlow", _args] call ACME_fnc_ownerDispatch;
    private _held = [{(call _flow) == 0}, 8] call LFT_wait;
    ["the line stands still while he mixes", _held, format ["flow %1 to %2", _before, call _flow]] call LFT_ok;
    // the server looks after 30 s whether he is still at it, and must not open the line under his hands
    sleep 34;
    ["and still after half a minute", (call _flow) == 0, format ["flow %1", call _flow]] call LFT_ok;
    player setVariable ["ACME_infusionMixFlowInput", [], true];
    private _back = +_args; _back set [0, "resume"];
    [_p, "transfusionMixFlow", _back] call ACME_fnc_ownerDispatch;
    ["it runs on as before when he is done", [{(call _flow) == _before}, 8] call LFT_wait, format ["flow %1, before %2", call _flow, _before]] call LFT_ok;
}, 90] call LFT_step;
// The thrown grenade is handed from the thrower's machine to the server, which makes the gas cloud where it lies.
// (the gas module is off by default and its handlers are not there then: they are added by hand for this step)
["a CS grenade a player throws", {
    private _at = LFT_station vectorAdd [60, -40, 0];
    [_at, 0] call LFT_put; sleep 0.5;
    ["server", {LFT_K_gas = missionNamespace getVariable ["ACM_CBRN_enable", false]; ACM_CBRN_enable = true; true}] call LFT_on;
    LFT_K_shot = objNull;
    private _fired = player addEventHandler ["Fired", {LFT_K_shot = _this select 6; _this call ACM_CBRN_fnc_handleFiredGrenade;}];
    if (backpack player == "") then {player addBackpack "B_Carryall_khk"};
    for "_i" from 1 to 3 do {player addItemToBackpack "ACME_Grenade_CS"};
    player switchMove ""; sleep 1.5;
    private _way = "";
    {
        if (isNull LFT_K_shot) then {_way = _x select 0; call (_x select 1); [{!isNull LFT_K_shot}, 3] call LFT_wait;};
    } forEach [["forceWeaponFire", {player forceWeaponFire ["ACM_Grenade_CS_Muzzle", "ACM_Grenade_CS_Muzzle"]}], ["BIS_fnc_fire", {[player, "ACM_Grenade_CS_Muzzle"] call BIS_fnc_fire}],
        ["useWeapon", {private _i = 0; for "_n" from 0 to 200 do {player action ["SwitchWeapon", player, player, _n]; if (currentMuzzle player == "ACM_Grenade_CS_Muzzle") exitWith {_i = _n}}; player action ["UseWeapon", player, player, _i]}]];
    ["the throw", format ["%1, grenades %2, muzzle '%3', throwables %4", _way, {_x == "ACME_Grenade_CS"} count magazines player, currentMuzzle player, currentThrowable player]] call LFT_info;
    sleep 5;
    player removeEventHandler ["Fired", _fired];
    private _lies = getPosATL LFT_K_shot;
    private _zone = ["server", {
        params ["_near", "_shot"];
        private _o = (nearestObjects [_near, ["ACM_HazardObject"], 60]) param [0, objNull];
        private _corner = count (nearestObjects [[0, 0, 0], ["ACM_HazardObject"], 30]);
        [isNull _shot, !isNull _o, if (isNull _o) then {[]} else {getPosATL _o}, _corner, count (missionNamespace getVariable ["ACM_CBRN_chemical_cs_HazardZones", createHashMap])]
    }, [_at, LFT_K_shot]] call LFT_on;
    if (isNull LFT_K_shot) then {["a CS grenade a player throws", "he did not throw it"] call LFT_no} else {
        ["the server makes the cloud where the grenade lies", (_zone select 1) && {(_zone select 3) == 0} && {((_zone select 2) distance2D _lies) < 12},
            format ["grenade at %1, server: grenade unknown %2, cloud %3 at %4, clouds at the corner of the map %5, listed %6", _lies, _zone select 0, _zone select 1, _zone select 2, _zone select 3, _zone select 4]] call LFT_ok;
    };
    ["server", {params ["_near"]; {deleteVehicle _x} forEach (nearestObjects [_near, ["ACM_HazardObject"], 60]); ACM_CBRN_enable = LFT_K_gas; true}, [_at]] call LFT_on;
}, 40] call LFT_step;
["ACME_coolerBoxReply", LFT_K_eh] call CBA_fnc_removeEventHandler;
["ACME_coolerTake4UDone", LFT_K_eh4] call CBA_fnc_removeEventHandler;
