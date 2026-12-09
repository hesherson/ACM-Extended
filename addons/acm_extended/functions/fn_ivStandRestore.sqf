/* Restore a recovered physical set under the ordinary prepared-hang certificate.
 * Original UIDs are retired. Only the new access and new identities change. */
params ["_patient","_part","_iv","_site","_rec","_request"];
(_rec select 13) params ["_rows","_isY","_doses"];
private _map = +(_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]);
private _bags = +(_map getOrDefault [_part,[]]);
if ((_bags findIf {(_x select 3) == _site && {(_x select 4) == _iv}}) >= 0
    || {[_patient,_part,_iv,_site] call ACME_fnc_isYLineAccess}) exitWith {""};
if (((_rows select 0) param [5,""]) == "bagOnly" && {([_patient,_part,_iv,_site] call ACME_fnc_ivLineSlot) isEqualTo []}) exitWith {""};
private _pi = ACME_infusion_bodyParts find _part;
private _access = [_patient,_iv,_pi,_site] call ACM_circulation_fnc_getAccessType;
if (_access <= 0) exitWith {""};
private _first = count _bags;
private _uid = "pole:" + _request;
{
    _x params ["_type","_ml","_blood","_fill","_capacity","_apparatus"];
    private _bag = [_type,_ml,_access,_site,_iv,_blood,_fill,-1,format ["%1:%2",_uid,_forEachIndex],_capacity,[],_apparatus];
    if (_forEachIndex == 0) then {
        _bag set [10,_rec select 11];
        private _clock = _rec select 12;
        if (_clock isNotEqualTo []) then {_bag = [_bag,"native","set",0,_clock] call ACME_fnc_bloodUseRow;};
    };
    _bags pushBack _bag;
} forEach _rows;
_map set [_part,_bags];
[_patient,_map,true] call ACME_fnc_ivBagsCommit;
if (_isY) then {
    private _lines = +(_patient getVariable ["ACME_YLines",[]]);
    _lines pushBackUnique format ["%1#%2#%3",_part,_iv,_site];
    [_patient,_lines] call ACME_fnc_yLinesCommit;
};
private _main = _bags select _first;
private _id = _main select 8;
if (_doses isNotEqualTo []) then {
    private _entries = +(_patient getVariable ["ACME_infusion_BagMedications",[]]);
    {
        _x params ["_med","_class","_dose","_duration","_dropSet","_drops","_clamp"];
        _entries pushBack [format ["%1:med:%2",_id,_forEachIndex],_part,_first,_main select 0,_site,_iv,
            _main select 5,_main select 6,-1,_main select 6,_main select 1,_med,_class,_dose,_dose,0,CBA_missionTime,0,
            CBA_missionTime,_duration,_dropSet,_drops,_clamp,_id,0,0,_dose / (_main select 1),1,[]];
    } forEach _doses;
    [_patient,_entries] call ACME_fnc_infusionMedicationStateCommit;
    [_patient,_entries select (count _entries - 1)] call ACME_fnc_infusionFlow;
    ACME_infusion_activePatients pushBackUnique _patient;
};
[_patient,_part] call ACM_circulation_fnc_updateActiveFluidBags;
[_patient,_part,_iv,_site] call ACME_fnc_resumeSiteFlow;
_id
