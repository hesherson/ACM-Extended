// SKED litter settings (CBA, server wide).
[
    "acme_sked_bearersRequired", "SLIDER",
    ["Rescuers to lift", "How many rescuers must hold a handle before the SKED can be lifted and carried."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], [1, 2, 2, 0], 1
] call CBA_fnc_addSetting;
[
    "acme_sked_allowConscious", "CHECKBOX",
    ["Strap in conscious casualties", "Off: only unconscious or dead casualties can be strapped into a SKED."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], false, 1
] call CBA_fnc_addSetting;
[
    "acme_sked_strip", "CHECKBOX",
    ["Undress casualties on a litter", "A casualty strapped on a SKED or litter is undressed so the blanket fits. Everything is kept and given back when they are unstrapped; their pack lies on their legs meanwhile."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
[
    "acme_drag_maxMass", "SLIDER",
    ["Drag: heaviest thing (kg)", "Things heavier than this cannot be dragged behind you. Casualties and litters always can."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], [50, 5000, 1500, 0], 1
] call CBA_fnc_addSetting;
[
    "acme_drag_onto", "CHECKBOX",
    ["Drag: onto a litter loads the casualty", "A casualty who is dragged onto a laid out, empty SKED or Talon is put into it without the loading timer."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
[
    "acme_slide", "CHECKBOX",
    ["Casualties slide on steep slopes", "A casualty who is left lying on a steep slope, or strapped into a litter nobody holds, slides down it. Nothing moves on shallower ground."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
[
    "acme_slide_angle", "SLIDER",
    ["Slide: from this slope", "The angle of the ground (degrees) from which a casualty on the ground slides. A SKED is a plastic sled and goes 8 degrees earlier. Just over the angle the slide is a crawl; the steeper, the faster."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], [15, 50, 30, 0], 1
] call CBA_fnc_addSetting;
[
    "acme_drag_jog", "CHECKBOX",
    ["Transport: faster pace with the sprint key", "Hold sprint for a slowed sprint with a SKED or Talon, or a jog with other dragged loads. ACE fatigue still applies. Disable for walking pace."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
[
    "acme_drag_jogPace", "SLIDER",
    ["Transport: faster pace", "Fraction of normal movement speed while holding sprint. SKED and Talon sprints are capped at 80%."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], [0.5, 1, 0.72, 2], 1
] call CBA_fnc_addSetting;
[
    "acme_drag_jogDuty", "SLIDER",
    ["Drag: jog effort", "How many times the effort of an unladen jog it costs (ACE advanced fatigue)."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], [1, 8, 3.5, 1], 1
] call CBA_fnc_addSetting;
[
    "acme_drag_strapRope", "CHECKBOX",
    ["Drag: lift SKED tow handle", "Hold the tow handle in the left hand. When disabled, the webbing trails on the ground."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
[
    "acme_drag_dust", "CHECKBOX",
    ["Drag: dust", "Dust where a dragged litter, box or casualty scrapes over dry ground. Made on your machine only."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 0
] call CBA_fnc_addSetting;
[
    "acme_drag_sound", "CHECKBOX",
    ["Drag: sound", "The sound of a dragged litter, box or casualty scraping over the ground, by the kind of ground. Made on your machine only."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 0
] call CBA_fnc_addSetting;
[
    "acme_drag_limp", "CHECKBOX",
    ["Drag: limp casualty", "A casualty who is dragged behind you lies in a limp pose of his own, with loose limbs while he is moved. Off: he keeps the pose he lay in."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
[
    "acme_sked_patientAnim", "EDITBOX",
    ["Casualty pose", "Animation a strapped casualty is held in (lying on the back, arms at the sides)."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], "ACM_LyingState", 1
] call CBA_fnc_addSetting;
[
    "acme_sked_liftHeight", "SLIDER",
    ["Carry height (m)", "Height of the SKED above the ground while a team carries it."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], [0.3, 1.0, 0.55, 2], 1
] call CBA_fnc_addSetting;
[
    "acme_sked_hpmkSqueeze", "CHECKBOX",
    ["Squeeze the HPMK-I shell", "A casualty in the HPMK-I gets the squeezed shell while strapped into a SKED."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], true, 1
] call CBA_fnc_addSetting;
// (which vehicles, by class: fn_vehicleLitterKinds.sqf. A casualty in any other vehicle rides in a seat.)
[
    "acme_sked_vehicleLitterClasses", "EDITBOX",
    ["Vehicles that take litters on the floor", "Class names, separated by commas. A Talon with its casualty goes on the cabin floor of these vehicles; in all others he rides in a seat and the litter is put away. A vehicle needs a cargo bay in its config. The height of the floor was checked in the H-60 only: look at a litter in any other vehicle before you use it. Empty: none."],
    ["ACME: Evacuation & Transport", "Litters & dragging"], "vtx_H60_base", 1,
    {params ["_value"]; [_value] call acme_sked_fnc_vehicleLitterKinds;}
] call CBA_fnc_addSetting;
// Calibration: move the casualty in the SKED (SKED axes: X right, Y toward the head, Z up), metres.
{
    [
        format ["acme_sked_offset%1", _x], "SLIDER",
        [format ["Casualty offset %1 (m)", _x], "Fine adjustment of where the casualty lies in the SKED."],
        ["ACME: Evacuation & Transport", "Litters & dragging"], [-0.3, 0.3, 0, 3], 1
    ] call CBA_fnc_addSetting;
} forEach ["X", "Y", "Z"];
[
    "acme_sked_debug", "CHECKBOX",
    ["Medical transport diagnostics", "Log transport handoffs to RPT and show the read-only audit in ACE Self Interaction."],
    ["ACME: Systems", "Diagnostics"], false, 1
] call CBA_fnc_addSetting;

if (hasInterface) then {
    ["ACME Transport","raiseLoad",["Raise held load","Raise your end of a Talon or a light object."],
        {[0.1] call acme_sked_fnc_adjustCarryHeight},{false},[201,[false,false,false]],true] call CBA_fnc_addKeybind;
    ["ACME Transport","lowerLoad",["Lower held load","Lower your end of a Talon or a light object."],
        {[-0.1] call acme_sked_fnc_adjustCarryHeight},{false},[209,[false,false,false]],true] call CBA_fnc_addKeybind;
};
