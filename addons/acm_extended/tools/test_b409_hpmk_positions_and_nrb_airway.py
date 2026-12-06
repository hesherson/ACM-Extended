"""B409 (2026-11-28): "ensure that recovery position and semi fowler's cannot be done if the patient is in an HPMK.
make it say a small short and concise dialog of why. i want you to also ensure that the NRB cannot be placed if they
have an i-gel or ETT." The source is read as text; how it plays was not run in game here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FUN = ROOT / "addons/acm_extended/functions"
NOTICE = '"In an HPMK. Unwrap it first."'
IN_HPMK = '(_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]'


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_choosing_either_position_for_a_casualty_in_an_hpmk_starts_nothing_and_says_why():
    treat = read("addons/core/overrides/fnc_treatment.sqf")
    gate = treat.index('if ((toLowerANSI _classname) in ["recoveryposition", "acme_elevatehead"]')
    block = treat[gate:treat.index('if (_classname in ["ACME_FeelSkin", "ACME_ReadCoreTemp"])', gate)]
    assert IN_HPMK in block                                      # wrapped or chest opened, not merely prepped
    assert '"prepped"' not in block
    assert NOTICE + ", 2, _medic] call ace_common_fnc_displayTextStructured;" in block
    assert block.rstrip().endswith("false\n};")                  # nothing started
    # ... before anything that starts a treatment: the timed treatment, the provider's animation, the patient's roll
    for later in ("ACM_core_fnc_treatmentNative", "ACME_fnc_treatmentGesture", "ACME_fnc_providerAnimation",
                  "ACME_fnc_feelSkinStart", '"manualPlateCarrier"'):
        assert gate < treat.index(later, gate), later
    # ... and after the checks every click passes
    assert treat.index("ACME_fnc_procedureActionAllowed) exitWith {false};") < gate
    # the notice is said on the click, never from a menu condition (those run with every refresh)
    for path in ("addons/acm_extended/functions/fn_headElevateCanStart.sqf", "addons/core/overrides/fnc_canTreatCached.sqf",
                 "addons/airway/ACE_Medical_Treatment_Actions.hpp", "addons/gui/overrides/fnc_updateActions.sqf"):
        assert "In an HPMK" not in read(path), path


def test_both_rows_stay_in_the_list_for_a_wrapped_casualty():
    can = read("addons/core/overrides/fnc_canTreatCached.sqf")
    wrapped = can[can.index('&& {_state == "wrapped"}'):can.index("// partially exposed:")]
    # the recovery position is a body row: it alone is let through the wrapped gate (Elevate Head is a head row)
    assert '&& {_part != "head"}' in wrapped
    assert '&& {(toLowerANSI _className) != "recoveryposition"}' in wrapped
    actions = read("addons/airway/ACE_Medical_Treatment_Actions.hpp")
    row = actions[actions.index("class RecoveryPosition: CheckAirway {"):actions.index("class CancelRecoveryPosition:")]
    assert 'allowedSelections[] = {"Body"};' in row and "hpmk" not in row.lower()
    cfg = read("addons/acm_extended/config.cpp")
    head = cfg[cfg.index("class ACME_ElevateHead: CheckPulse {"):cfg.index("class ACME_LowerHead: CheckPulse {")]
    assert 'allowedSelections[] = {"Head"};' in head
    assert 'condition = "[_patient, _medic] call ACME_fnc_headElevateCanStart";' in head
    assert "hpmk" not in read("addons/acm_extended/functions/fn_headElevateCanStart.sqf").lower()


def test_the_callbacks_refuse_as_well():
    start = read("addons/acm_extended/functions/fn_headElevateStart.sqf")
    gate = start.index("if (" + IN_HPMK + ") exitWith {")
    assert "if (!_auto) then {[" + NOTICE + ", 2, _medic] call ACME_fnc_netNotice;};" in start[gate:gate + 260]
    # on his owner, before he is checked, undressed of his carrier, rolled or posed
    assert start.index("if (!local _patient) exitWith {") < gate
    for later in ("call ACME_fnc_headElevateCanStart) exitWith {};", "ACME_headElev_startEpoch", "ACME_fnc_chestSealActualSide"):
        assert gate < start.index(later), later

    recovery = read("addons/airway/functions/fnc_setRecoveryPosition.sqf")
    gate = recovery.index("if (" + IN_HPMK + ") exitWith {")
    block = recovery[gate:recovery.index("// B216: fitted adjuncts", gate)]
    assert '[_medic, _patient, false, true, "cancel", _token] call FUNC(setRecoveryPosition);' in block
    assert 'if (_phase in ["", "begin"]) then {[' + NOTICE + ", 2, _medic] call ACME_fnc_netNotice;};" in block
    # turning it off and interrupting it stay possible; nothing is recorded or posed before the gate
    assert recovery.index('if (_phase == "interrupt") exitWith {') < gate
    assert recovery.index('if (_phase == "cancel" || {!_state}) exitWith {') < gate
    for later in ('if (_phase == "commit") exitWith {', 'if (_phase == "apply") exitWith {',
                  "call FUNC(handleRecoveryPosition);"):
        assert gate < recovery.index(later), later


def test_wrapping_ends_both_positions_before_the_state_changes():
    wrap = read("addons/acm_extended/functions/fn_hpmkWrap.sqf")
    commit = wrap.index('[_patient, "wrapped", true, false] call ACME_fnc_hpmkStateCommit;')
    head = wrap.index('if (_patient getVariable ["ACME_headElevated", false]) then {')
    assert '[objNull, _patient, true] call ACME_fnc_headElevateStop;' in wrap[head:commit]     # quiet: no lowering animation
    side = wrap.index('if (_patient getVariable ["ACM_airway_RecoveryPosition_State", false]')
    assert '(_patient getVariable ["ACM_airway_RecoveryPosition_Pending", []]) isNotEqualTo []' in wrap[side:commit]
    assert '[_medic, _patient, false, true, "interrupt"] call ACM_airway_fnc_setRecoveryPosition;' in wrap[side:commit]
    assert wrap.index("if (!local _patient) exitWith {") < head < side < commit
    # a quiet stop gives back what propped the head and plays no release; an interrupt plays no lying move
    stop = read("addons/acm_extended/functions/fn_headElevateStop.sqf")
    assert "&& {!_quiet} && {!_wasSuspended} && {isNull objectParent _patient}" in stop
    quiet = stop[stop.index("} else {", stop.index("if (_visibleLower) then {")):]
    assert "[_patient] call ACME_fnc_headElevVestRestore;" in quiet
    recovery = read("addons/airway/functions/fnc_setRecoveryPosition.sqf")
    interrupt = recovery[recovery.index('if (_phase == "interrupt") exitWith {'):recovery.index('if (_phase == "cancel" || {!_state}) exitWith {')]
    assert "_patient setVariable [QGVAR(RecoveryPosition_State), false, true];" in interrupt
    assert "switchMove" not in interrupt and "doAnim" not in interrupt


def test_an_nrb_is_refused_over_an_igel_an_ett_or_any_other_advanced_airway():
    compat = read("addons/acm_extended/functions/fn_nrbAirwayCompatible.sqf")
    assert '(_oral in ["", "OPA"]) && {!_ett} && {!_surgical} && {!(_patient getVariable ["ACME_vent_nivMask", false])}' in compat
    assert 'private _ett = _patient getVariable ["ACME_ETT_Inserted", false];' in compat
    # what is in the way, by name, for the notice
    names = compat[compat.index("if (_name) exitWith {"):]
    for line in ('if (_ett) exitWith {"ETT"};', 'if (_oral == "SGA") exitWith {"i-gel"};',
                 'if (_surgical) exitWith {"surgical airway"};',
                 'if (_patient getVariable ["ACME_vent_nivMask", false]) exitWith {"ventilator mask"};'):
        assert line in names, line
    # the row, the click's callback and the owner's own state change all ask it; the two that refuse say what is there
    cfg = read("addons/acm_extended/config.cpp")
    row = cfg[cfg.index("class ACME_ApplyNRB: CheckAirway {"):cfg.index("class ACME_RemoveNRB: CheckAirway {")]
    assert "{[_patient] call ACME_fnc_nrbAirwayCompatible}" in row
    said = 'format ["NRB not placed: %1 in place.", [_patient, true] call ACME_fnc_nrbAirwayCompatible], 2.5, _medic]'
    apply = read("addons/acm_extended/functions/fn_nrbApply.sqf")
    gate = apply.index("if !([_patient] call ACME_fnc_nrbAirwayCompatible) exitWith {")
    assert said + " call ace_common_fnc_displayTextStructured;" in apply[gate:gate + 300]
    assert gate < apply.index('"nrbState"')
    local = read("addons/acm_extended/functions/fn_nrbStateLocal.sqf")
    gate = local.index("if (_on && {!([_patient] call ACME_fnc_nrbAirwayCompatible)}) exitWith {")
    assert said + " call ACME_fnc_netNotice;" in local[gate:gate + 300]
    assert gate < local.index("call ACME_fnc_nrbStateCommit;")
    for text in (apply, local):
        assert "Cannot apply NRB" not in text


def test_every_way_an_nrb_goes_on_passes_the_owners_gate():
    # the only writer that turns the mask on outside the gated state change is the restore of a saved casualty, which
    # takes it off again and puts it on through the gate, after his airway devices are back
    writers = {}
    for path in sorted((ROOT / "addons").rglob("*.sqf")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "call ACME_fnc_nrbStateLocal" in text or "call ACME_fnc_nrbStateCommit" in text or '"nrbState"' in text:
            writers[path.name] = text
    assert set(writers) == {
        "fn_clearAllAilments.sqf", "fn_clinicalReset.sqf", "fn_clinicalRestore.sqf", "fn_nrbApply.sqf",
        "fn_nrbOxygenAck.sqf", "fn_nrbRemove.sqf", "fn_nrbStateLocal.sqf", "fn_nrbTick.sqf", "fn_ownerDispatch.sqf",
        "fn_respawnClinicalReset.sqf",
    }
    assert 'case "nrbState": { _args call ACME_fnc_nrbStateLocal; };' in writers["fn_ownerDispatch.sqf"]
    restore = writers["fn_clinicalRestore.sqf"]
    saved = restore.index('_nrbRestore getOrDefault ["ACME_nrb_on", -1],')
    again = restore.index('if (_patient getVariable ["ACME_nrb_on", false]) then {', saved)
    block = restore[again:again + 420]
    assert block.index("[_patient, false, -1, -1, true, false] call ACME_fnc_nrbStateCommit;") < block.index("call ACME_fnc_nrbStateLocal;")
    assert saved < restore.index("ACME_ETT_Inserted", saved) < again
    # every other direct write takes the mask off or leaves that field alone
    for name in ("fn_clinicalReset.sqf", "fn_respawnClinicalReset.sqf", "fn_nrbOxygenAck.sqf", "fn_nrbTick.sqf"):
        for line in writers[name].splitlines():
            if "call ACME_fnc_nrbStateCommit" in line:
                end = line.index("] call ACME_fnc_nrbStateCommit")
                args = line[line.rindex("[", 0, end) + 1:end].split(",")
                assert args[1].strip() in ("false", "-1"), (name, line)
    assert '[_patient, objNull, false, false, true] call ACME_fnc_nrbStateLocal;' in writers["fn_clearAllAilments.sqf"]


def test_an_advanced_airway_and_an_nrb_never_stay_together():
    # the i-gel, the tube and the surgical airway are refused while the mask is on ...
    cfg = read("addons/acm_extended/config.cpp")
    igel = cfg[cfg.index("class InsertIGel:"):cfg.index("// CPR remains", cfg.index("class InsertIGel:"))]
    assert "!(_patient getVariable ['ACME_nrb_on', false])" in igel
    assert "ACME_nrb_on" in cfg[cfg.index("class ACME_IntubateStart:"):cfg.index("class ACME_Extubate:")]
    assert 'if (_type == "SGA" && {_patient getVariable ["ACME_nrb_on", false]}) exitWith {' in read("addons/airway/functions/fnc_insertAirwayItem.sqf")
    assert 'if (_patient getVariable ["ACME_nrb_on", false]) exitWith {false};' in read("addons/airway/functions/fnc_canEstablishSurgicalAirway.sqf")
    # ... and one that appears another way takes the mask off at the owner's next look, every half second
    tick = read("addons/acm_extended/functions/fn_nrbTick.sqf")
    gate = tick.index("if !([_u] call ACME_fnc_nrbAirwayCompatible) then {")
    block = tick[gate:tick.index("continue;", gate)]
    assert "[_u, false, false, -1, true, true] call ACME_fnc_nrbStateCommit;" in block
    assert 'format ["NRB removed: %1 in place.", [_u, true] call ACME_fnc_nrbAirwayCompatible], 2.5, _maskMedic] call ACME_fnc_netNotice;' in block
    assert "[{call ACME_fnc_nrbTick}, 0.5, []] call CBA_fnc_addPerFrameHandler;" in read("addons/acm_extended/functions/fn_initNrbRuntime.sqf")
