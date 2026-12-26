/* The carried cooler shown beside a medic who is setting up blood. Once, on every machine with a player: the prop is
 * a local simple object (ACME_fnc_coolerPropShow).
 */
if (hasInterface && {isNil "ACME_coolerPropEH"}) then {
    ACME_coolerPropEH = ["ACME_coolerProp", {_this call ACME_fnc_coolerPropShow;}] call CBA_fnc_addEventHandler;
};
