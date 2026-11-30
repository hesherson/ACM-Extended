// Returns [recipient identity, display name]. Freshly collected donor bags are unrestricted.
params ["_row"];
if (count _row >= 12) exitWith {_row select 11};
if ((_row param [1,""]) in ["Blood","FreshBlood"] && {(_row param [0,""]) find "used_pull:" == 0}) exitWith {
    ["recipient:unknown","Unknown recipient"]
};
[]
