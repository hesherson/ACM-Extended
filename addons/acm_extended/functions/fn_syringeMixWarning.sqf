/* B452: the warning for a drug that must not go into one syringe with what is already in it.
   [drugs already in the syringe, drug that is drawn now] -> text of the warning, or "" when they may be mixed

   A warning only: the draw goes on and the mixture acts as it did before. The pairs are a short list of this mod, taken
   from the drugs' own product information; it is a game rule, not dosing guidance. A mission can replace the list
   (ACME_mix_rules). Only drugs that come in a vial can meet in a syringe (naloxone is a spray, so it has no rule).
   A rule: [drugs, partners ("*": every other drug), partners that are allowed all the same, reason]. */
params [["_inSyringe", [], [[]]], ["_drug", "", [""]]];
if (_drug == "" || {_inSyringe isEqualTo []}) exitWith {""};
private _rules = missionNamespace getVariable ["ACME_mix_rules", [
    [["Ceftriaxone"], ["CalciumChloride", "CalciumGluconate"], [], "they form a solid in the syringe"],
    [["Sugammadex"], ["Ondansetron"], [], "they do not keep together"],
    [["Hyaluronidase"], ["Midazolam"], [], "they do not keep together"],
    [["Ertapenem"], ["*"], [], "it is given by itself"],
    [["Dimercaprol"], ["*"], [], "it is an oil and is given by itself"],
    [["Propofol"], ["*"], ["Ketamine", "Lidocaine"], "it is an emulsion and breaks down"],
    [["Sugammadex"], ["Rocuronium"], [], "one cancels the other"],
    [["Phentolamine"], ["Epinephrine", "EpinephrineCardiac", "Norepinephrine"], [], "one cancels the other"]
]];
private _fnc_name = {
    params ["_med"];
    private _key = format ["STR_ACM_Circulation_Medication_%1", _med];
    private _name = localize _key;
    if (_name isEqualTo "" || {_name == _key}) then {_name = _med;};
    _name
};
private _fnc_hit = {
    params ["_one", "_other", "_rule"];
    _rule params [["_drugs", [], [[]]], ["_partners", [], [[]]], ["_allowed", [], [[]]]];
    (_one in _drugs) && {("*" in _partners) || {_other in _partners}} && {!(_other in _allowed)}
};
private _warning = "";
{
    private _other = _x;
    if (_other isEqualType "" && {_other != _drug}) then {
        {
            if ([_drug, _other, _x] call _fnc_hit || {[_other, _drug, _x] call _fnc_hit}) exitWith {
                _warning = format ["Warning: %1 and %2 must not be mixed in one syringe: %3.", [_drug] call _fnc_name, [_other] call _fnc_name, _x param [3, "they do not keep together"]];
            };
        } forEach _rules;
    };
    if (_warning != "") exitWith {};
} forEach _inSyringe;
_warning
