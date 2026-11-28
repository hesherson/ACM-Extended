/* Real source-owner charge transaction. Public high-water receipts follow source locality.
   Probe reads reserve only; draw debits exactly one unit (about 1.5 L) once, from the tank
   ACME_fnc_oxygenTankCarried names (M9 or D). The receipt also carries that tank's short name and the
   litres left, so the patient's display shows the tank in use and its real amount. */
params [["_patient",objNull,[objNull]],["_source",objNull,[objNull]],["_session","",[""]],
    ["_sequence",0,[0]],["_kind","",[""]],["_hops",0,[0]]];
if (isNull _patient || {isNull _source} || {_session==""} || {_sequence<1}
    || {!(_kind in ["probe","draw"])}) exitWith {};
if (!local _source) exitWith {
    if (_hops<4) then {["ACME_ventOxygenDraw",[_patient,_source,_session,_sequence,_kind,_hops+1],_source] call CBA_fnc_targetEvent;};
};
private _ledger=_source getVariable ["ACME_vent_o2DrawLedger",createHashMap];
private _receipt=_ledger getOrDefault [_session,[]];
if (count _receipt>0 && {_sequence<=(_receipt select 0)}) exitWith {
    if (_sequence==(_receipt select 0) && {_kind==(_receipt select 1)} && {(_receipt select 4) isEqualTo _patient}) then {
        ["ACME_ownerCommand",[_patient,"ventOxygenAck",[_patient,_source,_session,_sequence,_kind,_receipt select 2,_receipt select 3]],_patient] call CBA_fnc_targetEvent;
    };
};
private _pending=_patient getVariable ["ACME_vent_o2Pending",[]];
if (count _pending!=4 || {(_pending select 0)!=_session} || {(_pending select 1)!=_sequence}
    || {(_pending select 2)!=_kind}
    || {(_patient getVariable ["ACME_vent_o2Session",""])!=_session}
    || {!((_patient getVariable ["ACME_vent_o2Source",objNull]) isEqualTo _source)}
    || {(_patient getVariable ["ACME_vent_o2Epoch",-1])!=([_patient] call ACME_fnc_clinicalEpoch)}
    || {(_patient getVariable ["ACME_vent_o2Custody",""])!=(_patient getVariable ["ACME_vent_custodyId",""])}
    || {!(_patient getVariable ["ACME_vent_onPatient",false])}
    || {!alive _patient}) exitWith {};
private _reserve=[_source] call ACME_fnc_ventOxygenReserve;
private _sourceNear=(_source isEqualTo _patient) || {[_source,_patient] call ACME_fnc_ventRecoveryNear};
private _available=(_reserve select 0) && {_sourceNear};
private _remaining=_reserve select 1;
private _remainingL=_reserve param [2,-1];
private _types=call ACME_fnc_oxygenTankTypes;
// The tank the next unit comes from; for a probe that is the tank shown, for a draw the tank debited.
private _tank=[_source,true] call ACME_fnc_oxygenTankCarried;
private _tankName=_tank param [0,_patient getVariable ["ACME_vent_o2Tank",""]];
private _ok=_available;
if (_kind=="probe") then {
    // A last paid charge remains usable even after the full cylinder becomes its own empty item.
    if (!_ok && {_sourceNear} && {(_patient getVariable ["ACME_vent_o2Credit",0])>0}
        && {(_types findIf {([_source,_x select 1] call ACME_fnc_itemCount)>0})>=0}) then {_ok=true;};
} else {
    _ok=false;
    if (_available) then {
        if (_remaining>0) then {
            // ACM returns false when the last unit empties a cylinder although the debit succeeded.
            // Its owner-local, unscheduled cargo mutation therefore uses the positive pre-draw reserve.
            [_source] call ACM_breathing_fnc_useOxygenTankReserve;
            _remaining=(_remaining-1) max 0;
            if (count _tank>0) then {_remainingL=(_remainingL-((_tank select 5)/(_tank select 6))) max 0;};
            _ok=true;
        } else {
            // Packed in an EFAK kit: drawCharge answers -1 when no kit holds that tank, so try each in turn.
            // No kit tank at all reads as an empty supply, as before.
            _remaining=0;
            _remainingL=0;
            {
                _x params ["_packedClass","_packedEmpty","_full","_size","_short"];
                private _left=[_source,_packedClass] call efak_medical_fnc_drawCharge;
                if (_left>=0) exitWith {
                    _ok=true;
                    _remaining=_left;
                    _remainingL=_left*_size/_full;
                    _tankName=_short;
                    if (_left==0) then {[_source,_packedEmpty] call ace_common_fnc_addToInventory;};
                };
            } forEach _types;
        };
    };
};
// Retired sessions can never authorize another cargo draw. Keep every live/pending
// certificate without allowing repeated reconnects to grow each probe's payload.
{
    private _row=_ledger get _x;
    private _p=_row select 4;
    if (_x!=_session && {isNull _p || {(_p getVariable ["ACME_vent_o2Session",""])!=_x}}) then {_ledger deleteAt _x;};
} forEach keys _ledger;
_ledger set [_session,[_sequence,_kind,_ok,_remaining,_patient,_tankName,_remainingL]];
_source setVariable ["ACME_vent_o2DrawLedger",_ledger,true];
["ACME_ownerCommand",[_patient,"ventOxygenAck",[_patient,_source,_session,_sequence,_kind,_ok,_remaining]],_patient] call CBA_fnc_targetEvent;
