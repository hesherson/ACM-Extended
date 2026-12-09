/*
 * How a rescuer holds the wheeled carrier he wheels (fn_dragLocal.sqf, fn_carrierCommand.sqf cartPull).
 * B426: one movement, no modes ("i want it to be like it was before where i could spin 360 but depending on the
 * direction i am looking, it will still always pivot off the wheels and not physically turn the litter just because
 * i spun around", mavis 2026-12-09). It is steered as B424 pulled it, about its wheels from the point B424 pinned
 * walking straight, acmeSteerReach behind his feet (acmeSteerLean: none), and kept clear of his body by rolling it along its own length only
 * (acmeHoldStandOff: "the character stands too close to the carrier", 2026-12-08). Empty he holds the carrier's grips;
 * with a Talon in its clamps, the Talon's head handles (WheelCarrier.hpp; tools/carrier_pull_sim.py).
 * Arguments: 0: carrier. Returns: [steering point behind his feet (m), its lean toward the wheels (m), how much
 * nearer the wheels than the point the drag pins the held point rides (m), how far ahead of (or behind) his feet,
 * along the carrier, the held point is kept (m), how far the handle end is raised (m)].
 */
params ["_cart"];
private _cfg = configOf _cart;
private _i = parseNumber !isNull (_cart getVariable ["acme_cartLitter", objNull]);
private _pick = {
    params ["_key", "_fallback"];
    private _a = getArray (_cfg >> _key);
    if (count _a == 2) then {_a select _i} else {_fallback}
};
[
    (getNumber (_cfg >> "acmeSteerReach")) max 0.05,
    getNumber (_cfg >> "acmeSteerLean"),
    ["acmeHoldLean", getNumber (_cfg >> "acmeGripLean")] call _pick,
    (["acmeHoldStandOff", 0.4] call _pick) max 0.2,
    (["acmeHoldLift", getNumber (_cfg >> "acmeDragLift")] call _pick) max 0.02
]
