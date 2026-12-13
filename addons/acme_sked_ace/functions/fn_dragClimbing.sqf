/*
 * Is the unit climbing, vaulting or on a ladder (the game's own step over, Enhanced Movement and mods like it)?
 * Whatever he drags or carries is then let go where it lay before he went up, instead of going over the wall or the
 * fence with him (mavis 2026-12-11: "if you try to climb things like with enhanced movement, the sked goes over the
 * wall with you instead of staying behind").
 * The animation names are matched by part (acme_drag_climbAnims, lower case): a mod with other names can be added
 * there without a new build.
 * Enhanced Movement (and Enhanced Movement Rework, which reuses its moves) names them Babe_climbOn*, Babe_climbOver*,
 * Babe_vaultover_*, Babe_stepOn_*, Babe_drop_* and babe_em_jump_*: "babe_" takes them all.
 * Arguments: 0: unit. Returns: <BOOL>.
 */
params [["_unit", objNull]];
if (isNull _unit) exitWith {false};
private _anim = toLowerANSI animationState _unit;
private _keys = missionNamespace getVariable ["acme_drag_climbAnims", ["babe_", "aovr", "climb", "vault", "ladder", "emr_"]];
(_keys findIf {(_anim find _x) >= 0}) >= 0
