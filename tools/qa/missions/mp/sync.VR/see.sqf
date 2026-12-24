// What a player sees when this variable is different on his machine. The first row with a matching part of the name counts.
SYN_seeTable = [
    [["syn_probe"], "nothing: a test variable"],
    [["#anim"], "the casualty lies or moves in another pose"],
    [["#attached"], "the casualty is not on the litter or seat others see him on"],
    [["#vehicle"], "the casualty is in the vehicle for some and outside for others"],
    [["#place"], "the casualty lies somewhere else, or turned another way"],
    [["#things"], "tubes, bags, monitors or a blanket on the casualty that others do not see, or that are missing"],
    [["#hidden"], "the body is missing, or shows through the wrap"],
    [["#speed"], "the casualty moves too fast, too slow, or is frozen"],
    [["#alive", "#life"], "the casualty is dead for some and alive for others"],
    [["#worn"], "other clothes or gear on the casualty"],
    [["heartrate", "bloodpressure", "spo2", "respiration", "resp_", "peripheral"], "another pulse, pressure, oxygen or breathing value when he examines"],
    [["iv_bags", "bagsequence", "bagmoves", "ylines", "piggyback", "yflush"], "another bag, volume or flow on the transfusion screen, and other tubing at the casualty"],
    [["iv_placement", "io_placement", "ivcompromised", "iv_band", "ivinfiltration"], "a needle on the body picture that is not there, or one that is missing; treatments through it are refused"],
    [["infusion_"], "another drug, dose or drip rate in the bag on the transfusion screen"],
    [["medicationadmitted", "medicationdrive", "pendingflush", "medicationreceipts", "ace_medical_medications", "serumlevel", "narcstore", "syringe"], "another list of given drugs or remaining push; a medic may give a drug twice"],
    [["tourniquet"], "a tourniquet that is not there, or one that is missing on the body picture"],
    [["wound", "bodypartdamage", "injurypaint", "hemorrhage", "bleed"], "other wounds, colors or bleeding text in the medical menu"],
    [["fracture", "splint"], "a splint or fracture that is not there in the medical menu"],
    [["airwayitem", "ett_", "surgicalairway", "airway"], "another airway device in the menu and in the mouth; the wrong actions are offered"],
    [["vent_bpm", "vent_vt", "vent_peep", "vent_mode", "vent_fio2", "vent_pinsp", "vent_psup", "vent_ie", "vent_trig", "vent_alert"], "another setting on the ventilator panel than the one that is used"],
    [["vent_"], "another ventilator state, reading or alarm on the panel and monitor"],
    [["cpr_", "resus_cpr"], "CPR that has ended still blocks others, or a second medic is offered CPR"],
    [["bvm", "resus_bvm"], "bagging that has ended still blocks others, or a second medic is offered the bag"],
    [["seizure", "lido_"], "the casualty shakes for some and lies still for others"],
    [["cs_", "chestseal", "ncd", "thora", "pneumothorax", "hemothorax", "ptx"], "other seals or holes on the chest screen; a seal may be used twice"],
    [["hpmk"], "the casualty is wrapped for some and bare for others"],
    [["nrb", "o2", "oxygen"], "a mask that is not there, or another oxygen supply"],
    [["eq_", "tempus", "aed", "pulseox", "capno", "ekg", "autobp"], "other cables, sensors or numbers on the monitor"],
    [["acme_sked", "acme_drag", "litter", "headelev"], "the casualty is strapped, carried or raised for some and not for others"],
    [["bloodvolume", "blood_volume", "plasma", "saline", "circulatingvolume"], "another blood loss text and other vital signs"],
    [["pain"], "another pain text in the medical menu"],
    [["hypo_", "temp"], "another temperature on the monitor or in the menu"],
    [["isunconscious", "incardiacarrest", "obtunded", "lying"], "awake for some and unconscious for others; other actions are offered"],
    [["rhythm", "cardiac"], "another heart trace on the monitor"],
    [["circ_state", "tbi_", "pupil"], "other lab values, pupils or response when he examines"],
    [["patientanim"], "the casualty can be locked in, or freed from, a pose for some"],
    [["epoch", "token", "request", "receipt", "seq"], "nothing at once; the next treatment can be refused or counted twice"]
];
SYN_seeText = {
    params ["_n"];
    private _i = SYN_seeTable findIf {((_x select 0) findIf {_x in _n}) >= 0};
    if (_i < 0) then {"not known: look up who reads it (make_vars.py --explain " + _n + ")"} else {(SYN_seeTable select _i) select 1}
};
