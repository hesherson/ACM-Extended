/* B452: with "Reusable Syringes" on (the default), a syringe pushed from the Narc Box comes back empty, as one that is drawn
   and pushed at once always did. It was used up.
   Asked once for each push, when the syringe's own record is closed (fn_inventoryLedgerReply.sqf). Not for a syringe that
   was thrown away, or that belonged to a kit he no longer has.
   Only a syringe that took an empty one when it was drawn. A mixture, a flush and cardiac epinephrine left the empty one
   in the kit when they were made (with this setting on), so a second one would come from nowhere.
   [medic, what was reserved for the push] call ACME_fnc_syringeEmptyBack -> true when one was given */
params ["_medic",["_held",[],[[]]]];
if (isNull _medic || {!local _medic} || {!alive _medic} || {!(missionNamespace getVariable ["ACM_circulation_reusableSyringe",false])}) exitWith {false};
if ((_held param [2,""]) != "syringe" || {((_held param [6,[],[[]]]) param [0,""]) != "syringeDeliveryB285"}
    || {(_held param [4,-1]) != (_medic getVariable ["ACME_equipmentKitEpoch",0])}) exitWith {false};
private _row = (_held param [1,[],[[]]]) param [1,[],[[]]];
private _size = _row param [1,0,[0]];
if ((_row param [6,"",[""]]) != "" || {(_row param [0,"",[""]]) in ["","EpinephrineCardiac"]} || {!(_size in [1,3,5,10])}) exitWith {false};
private _class = format ["ACME_Syringe_%1",_size];
// (a full medic: into a worn container, as a freshly drawn syringe goes, fnc_Syringe_PrepareFinish.sqf; ACE puts it on the ground)
private _worn = [uniformContainer _medic,vestContainer _medic,backpackContainer _medic] select {!isNull _x};
if (_worn isEqualTo [] || {_medic canAdd [_class,1,true]}) then {
    [_medic,_class] call ace_common_fnc_addToInventory;
} else {(_worn select (count _worn - 1)) addItemCargoGlobal [_class,1];};
true
