/*
 * (Re)build the cable between a Megacode Kelly manikin and its laptop. Called on the server.
 *
 * B441 (mavis 2026-12-13: "fix the megacode kelly so the cable attaches to the actual dummy and make sure the iv line
 * fixes transfer to these as well"): the cable is no longer server-side engine ropes. Those were left where they were
 * made once their ends hung on attached helpers, so the manikin end lay on the floor beside the body, and the server
 * simulated and sent them to everyone. The server now only makes the plug on the laptop (one static attached object)
 * and tells every player's machine to draw the cable itself (ACME_fnc_megacodeCableLocal), the way IV lines and
 * oxygen hoses are drawn since B438: local, no engine rope, budgets, the Tubing physics setting. The call is kept in
 * the JIP queue under the manikin, so players who join later draw it too, and it is replaced by the next rebuild.
 *
 * Laptop end: Land_Laptop_03_olive_F, measured from its game model (geometry LOD, model axes x right, y forward,
 * z up): base x -0.177..0.178, y -0.135..0.157, z -0.167..-0.128; the screen stands at the back, y 0.134..0.157,
 * z -0.128..0.162. The spawn turns the laptop round, so its +y (the back, behind the screen) faces the manikin.
 * The port is on the back face of the base, right of center, at mid height of the base:
 * ACME_megacode_laptopHoseOffset [0.10, 0.152, -0.143]. A plug (ACME_MegacodePlug) sits on it, pointing out along
 * +y, and the cable starts ACME_megacode_plugLength (0.036 m) out along the plug, a few millimeters inside the
 * plug's tail (which ends at 0.042), so the cable comes out of the plug instead of hanging in the air.
 * Manikin end: on the manikin's shoulder nearer the laptop, on its surface (ACME_fnc_megacodeCableLocal).
 *
 * Arguments: 0 the manikin. Returns the plug (or objNull when there is no laptop).
 */
params [["_u", objNull, [objNull]]];
if (!isServer || {isNull _u}) exitWith {objNull};
private _laptop = _u getVariable ["ACME_MC_laptop", objNull];

// tear down the old plug (and any engine ropes and helpers a save from before B441 still has).
{if (!isNull _x) then {ropeDestroy _x;};} forEach ((_u getVariable ["ACME_MC_ropes", []]) + [_u getVariable ["ACME_MC_rope", objNull]]);
_u setVariable ["ACME_MC_ropes", [], false];
{if (!isNull _x) then {deleteVehicle _x;};} forEach (_u getVariable ["ACME_MC_helpers", []]);
_u setVariable ["ACME_MC_rope", objNull, false];
_u setVariable ["ACME_MC_helpers", [], false];
if (isNull _laptop) exitWith {
    [_u, objNull] remoteExecCall ["ACME_fnc_megacodeCableLocal", 0, _u];  // players drop their drawn cable.
    objNull
};

private _port = +(missionNamespace getVariable ["ACME_megacode_laptopHoseOffset", [0.10, 0.152, -0.143]]);
private _plugLen = missionNamespace getVariable ["ACME_megacode_plugLength", 0.036];
private _tip = _port vectorAdd [0, _plugLen, 0];
private _dHose = +(missionNamespace getVariable ["ACME_megacode_dummyHoseOffset", [0, 0, 0.11]]);
private _slack = missionNamespace getVariable ["ACME_megacode_ropeSlack", 0.2];

// the plug, on the port, turned with the laptop (an attached object keeps the parent's axes, so it points out of
// the back face with no turning of its own, which would not reach other machines reliably).
private _plug = createVehicle ["ACME_MegacodePlug", [0, 0, 0], [], 0, "CAN_COLLIDE"];
_plug allowDamage false;
_plug setPosWorld (_laptop modelToWorldWorld _port);
_plug attachTo [_laptop, _port];
_plug disableCollisionWith _laptop;

// the cable itself is drawn on every player's machine (none on a dedicated server), from these ends.
_u setVariable ["ACME_MC_helpers", [_plug], false];
_laptop setVariable ["ACME_MC_cablePort", [_port, _tip], true];  // for checks and the debug tuner.
[_u, _laptop, _tip, _dHose, _slack] remoteExecCall ["ACME_fnc_megacodeCableLocal", 0, _u];
_plug
