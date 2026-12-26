/* Downed casualties lying on the ground can't be pushed around by the people walking into them. Once, on every
 * machine: ACME_fnc_downedNoPush runs 4 times a second and sends nothing over the network.
 */
if (isNil "ACME_noPushPFH") then {
    ACME_noPushPFH = [{call ACME_fnc_downedNoPush}, 0.25, []] call CBA_fnc_addPerFrameHandler;
};
