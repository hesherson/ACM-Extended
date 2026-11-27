/* The Pocket BVM as it is seen in use (B398): ACME_fnc_bvmVisualTick every frame on this machine. Once. */
if (!hasInterface || {!isNil "ACME_bvmVisualPFH"}) exitWith {};
ACME_bvmVisuals = createHashMap;
ACME_bvmVisualPFH = [{call ACME_fnc_bvmVisualTick}, 0, []] call CBA_fnc_addPerFrameHandler;
