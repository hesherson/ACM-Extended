"""B451: hands that are not free. A rescuer in handcuffs, or with his hands up, lets go of what he drags, carries, pushes,
bears or treats; one who holds something cannot take hold of a second thing; one who walks into deep water lets go at the
edge; and a player who leaves the game lets go of a Talon's foot end. The real SQF runs in SQF-VM; units and litters are
namespaces there, the engine's own commands are stand-ins."""
import re

import pytest

from test_b206_hang_bag_network_owner import setup as bag_setup
from test_menu_death_lifecycle import F, ROOT, adapt, execute, hold_setup

SKED = ROOT / "addons/acme_sked_ace"
CAPTIVE = ["ace_captives_isHandcuffed", "ace_captives_isSurrendering"]
HOLDS = ["acme_drag_target", "acme_cartInHand", "acme_frontObject", "acme_sked_bearing", "acme_carry_litter"]
ACE_HOLDS = ["ace_dragging_isDragging", "ace_dragging_isCarrying"]
CARE_HOLDS = ["ACME_hang_Active", "ACM_circulation_isPerformingCPR", "ACM_breathing_isUsingBVM"]
SESSIONS = ["ACM_circulation_CPR_LocalSession", "ACM_breathing_BVM_LocalSession"]


def source(path):
    return path.read_text(encoding="utf-8")


def code(path):
    """The file without its comments (the code says it, not only a comment)."""
    text = re.sub(r"/\*.*?\*/", "", source(path), flags=re.S)
    return re.sub(r"(?m)//.*$", "", text)


def null_checks(text):
    """isNull (...) of a stored namespace: SQF-VM's isNull only takes real objects."""
    while (at := text.find("isNull (")) >= 0:
        opening = at + len("isNull ")
        depth, end = 0, opening
        while True:
            depth += {"(": 1, ")": -1}.get(text[end], 0)
            end += 1
            if depth == 0:
                break
        text = f"{text[:at]}({text[opening:end]} isEqualTo objNull){text[end:]}"
    return text


def vm(text, **engine):
    for old, new in engine.pop("engine", {}).items():
        assert old in text, old
        text = text.replace(old, new)
    return adapt(null_checks(text))


def sked(name, engine=None):
    return f"acme_sked_fnc_{name}={{" + vm(source(SKED / f"functions/fn_{name}.sqf"), engine=engine or {}) + "};\n"


def hands():
    """The medic is uiNamespace, the litter missionNamespace, any other thing parsingNamespace."""
    return '''
        private _litter=missionNamespace; private _other=parsingNamespace; private _swims=false;
        ace_common_fnc_isSwimming={_swims};
    ''' + sked("isCaptive") + sked("holding") + sked("handsFree")


# ---- what a rescuer can take hold of ------------------------------------------------------------------------------

@pytest.mark.parametrize("state,free", [("", True)]
                         + [(f'_medic setVariable ["{name}",_other];', False) for name in HOLDS]
                         + [(f'_medic setVariable ["{name}",true];', False) for name in ACE_HOLDS + CARE_HOLDS + CAPTIVE]
                         + [(f'missionNamespace setVariable ["{name}",[_medic,_other,3]];', False) for name in SESSIONS]
                         + [(f'missionNamespace setVariable ["{name}",[_other,_medic,3]];', True) for name in SESSIONS]
                         + [('_medic setVariable ["acme_slingWorkLitter",_litter]; _litter setVariable ["acme_slingWork",[_medic,_other,1]];', False),
                            # (a hook-up that is over, or another man's: a mark left on him blocks nothing)
                            ('_medic setVariable ["acme_slingWorkLitter",_litter];', True),
                            ('_medic setVariable ["acme_slingWorkLitter",_litter]; _litter setVariable ["acme_slingWork",[_other,_other,1]];', True)]
                         + [("_swims=true;", False)])
def test_hands_are_free_only_when_they_hold_nothing(state, free):
    execute(hands() + state + f'[([_medic] call acme_sked_fnc_handsFree) isEqualTo {str(free).lower()},"wrong answer"] call _check;')


@pytest.mark.parametrize("state,moves", [("", False)]
                         + [(f'_medic setVariable ["{name}",_other];', True) for name in HOLDS]
                         + [(f'_medic setVariable ["{name}",true];', True) for name in ACE_HOLDS]
                         + [(f'_medic setVariable ["{name}",true];', False) for name in CARE_HOLDS])
def test_what_he_moves_is_asked_for_alone(state, moves):
    """(before compressions, bagging and raising a bag: those three do not count there)"""
    execute(hands() + state + f'[([_medic, "moves"] call acme_sked_fnc_holding) isEqualTo {str(moves).lower()},"wrong answer"] call _check;')


@pytest.mark.parametrize("state,stays", [("", False)]
                         + [(f'_medic setVariable ["{name}",_other];', name == "acme_frontObject") for name in HOLDS]
                         + [(f'_medic setVariable ["{name}",true];', True) for name in CARE_HOLDS]
                         + [(f'missionNamespace setVariable ["{name}",[_medic,_other,3]];', True) for name in SESSIONS])
def test_what_he_does_not_let_go_of_by_himself(state, stays):
    """ACE's Carry and Drag end a tow and a handle (their own loops see it): one who tows changes over with one click."""
    execute(hands() + state + f'[([_medic, "stays"] call acme_sked_fnc_holding) isEqualTo {str(stays).lower()},"wrong answer"] call _check;')


@pytest.mark.parametrize("name", ["dragLocal", "bearerLocal", "carryRearLocal"])
def test_a_tow_and_a_handle_end_as_ace_takes_over(name):
    text = code(SKED / f"functions/fn_{name}.sqf")
    assert '_unit getVariable ["ace_dragging_isDragging", false]} || {_unit getVariable ["ace_dragging_isCarrying", false]}' in text


@pytest.mark.parametrize("name", ["canCarry", "canDrag"])
def test_ace_drag_and_carry_are_refused_with_what_stays_in_his_hands(name):
    text = code(ROOT / f"addons/core/overrides/fnc_{name}.sqf")
    assert 'if (!isNil "acme_sked_fnc_holding" && {[_unit, "stays"] call acme_sked_fnc_holding}) exitWith {false};' in text


def test_a_casualty_out_of_a_vehicle_does_not_come_into_full_arms():
    """This way goes past ACE's own question: asked before he is taken out, and again where the carry begins."""
    text = code(ROOT / "addons/core/functions/fnc_unloadAndCarryPatient.sqf")
    assert text.index('[_medic, "stays"] call acme_sked_fnc_holding') < text.index("unloadUnit")
    start = code(ROOT / "addons/core/overrides/fnc_startCarryLocal.sqf")
    asked = start.index('[_unit, "stays"] call acme_sked_fnc_holding')
    release = start.index("[objNull, _target, true] call ACEFUNC(common,claim);", asked)
    assert asked < release < start.index("ACME_headElev_transportDown") < start.index("QACEGVAR(dragging,isCarrying)")


@pytest.mark.parametrize("held,treatment,full", [
    ("", "CPR", False), ("", "PressureBandage", False),
    ("acme_frontObject", "CPR", True), ("acme_frontObject", "PressureBandage", True),
    ("acme_drag_target", "CPR", True), ("acme_drag_target", "UseBVM_PortableOxygen", True), ("acme_drag_target", "PressureBandage", False),
    ("acme_sked_bearing", "UseBVM", True), ("acme_cartInHand", "cpr", True), ("acme_carry_litter", "CPR", True),
    ("acme_drag_target", "ACME_DirectPressure", True), ("", "ACME_DirectPressure", False),
    ("acme_frontObject", "ACME_StopDirectPressure", False), ("acme_drag_target", "ACME_StopDirectPressure", False),
])
def test_no_compressions_with_something_in_hand(held, treatment, full):
    """A litter carried in front, and at the same time an ACE drag of one casualty or compressions on another (2026-12-24)."""
    text = code(ROOT / "addons/core/overrides/fnc_treatment.sqf")
    rule = text[text.index('if (!isNull _medic && {local _medic} && {!isNil "acme_sked_fnc_holding"}'):text.index("private _animationsEnabled")]
    rule = rule.replace("!isNull _medic && {local _medic}", "true").replace("ACEFUNC(common,displayTextStructured)", "{_said = true}")
    state = f'_medic setVariable ["{held}",_other];' if held else ""
    execute(hands() + state + 'private _said=false; private _start={ params ["_medic","_classname"]; ' + null_checks(rule) + ' true };'
            + f'private _went=[_medic,"{treatment}"] call _start; [_went isEqualTo {str(not full).lower()} && {{_said isEqualTo {str(full).lower()}}},str [_went,_said]] call _check;')


LITTER_ENGINE = {
    "isNull attachedTo _litter": "true", "isNull objectParent _player": "true", "isNull attachedTo _player": "true",
}


def handle_setup():
    side = dict(LITTER_ENGINE)
    side.update({
        '!(_litter isKindOf "ACME_Talon_Occupied")': "true",
        'count getArray (configOf _litter >> "acmeLitterHandles") == 4': "true",
        "isNull attachedTo _pt || {(attachedTo _pt) isEqualTo _litter}": "true",
    })
    server = {
        "!isServer": "false", "!isNull attachedTo _litter": "false", "!isNull objectParent _unit": "false",
        "!isNull attachedTo _unit": "false",
        'getArray (configOf _litter >> "acmeLitterHandles")': '["a","b","c","d"]',
        '_unit distance (_litter modelToWorld (_litter selectionPosition [_x, "Memory"]))': "_forEachIndex + 1",
        "isNull (_bearers select _forEachIndex)": "((_bearers select _forEachIndex) isEqualTo objNull)",
    }
    return hands() + '''
        _litter setVariable ["acme_sked_patient",_patient];
        _litter setVariable ["acme_sked_bearers",[objNull,objNull,objNull,objNull]];
        private _sent=[];
        acme_sked_fnc_bearerLimits={[2,4]}; acme_sked_fnc_reach={1};
        acme_sked_fnc_traceTransport={}; ace_dragging_fnc_setDraggable={};
        acme_sked_fnc_sendLocal={_sent pushBack _this;};
    ''' + sked("canTakeHandle", LITTER_ENGINE) + sked("canSideLift", side) + sked("srvTakeHandle", server)


BUSY = ([f'_medic setVariable ["{name}",_other];' for name in HOLDS]
        + [f'_medic setVariable ["{name}",true];' for name in ACE_HOLDS + CAPTIVE]
        + ['_litter setVariable ["acme_drag_by",_other];'])


def test_a_free_rescuer_takes_a_handle_and_a_side():
    execute(handle_setup() + '''
        [[_medic,_litter] call acme_sked_fnc_canTakeHandle,"handle refused"] call _check;
        [[_medic,_litter,1] call acme_sked_fnc_canSideLift,"side refused"] call _check;
        [_medic,_litter] call acme_sked_fnc_srvTakeHandle;
        [(_medic getVariable ["acme_sked_bearing",objNull]) isEqualTo _litter && {count _sent==1},"server refused"] call _check;
    ''')


@pytest.mark.parametrize("busy", BUSY)
def test_one_who_holds_something_gets_no_handle_and_no_side(busy):
    """And none of a litter which somebody drags. The server asks the same, whatever the client sent."""
    execute(handle_setup() + busy + '''
        private _before=_medic getVariable ["acme_sked_bearing",objNull];
        [!([_medic,_litter] call acme_sked_fnc_canTakeHandle),"handle offered"] call _check;
        [!([_medic,_litter,1] call acme_sked_fnc_canSideLift),"side offered"] call _check;
        [_medic,_litter] call acme_sked_fnc_srvTakeHandle;
        [_sent isEqualTo [] && {(_medic getVariable ["acme_sked_bearing",objNull]) isEqualTo _before},"server gave a handle"] call _check;
    ''')


@pytest.mark.parametrize("name", ["dragCan", "carryCan", "carrierCan", "canTakeHandle", "canSideLift", "srvTakeHandle"])
def test_every_start_condition_asks_the_one_list(name):
    text = code(SKED / f"functions/fn_{name}.sqf")
    assert text.count("call acme_sked_fnc_handsFree") == 1
    # (carrierCan reads what he holds to dock it; no start condition keeps a list of its own)
    for variable in HOLDS + ACE_HOLDS + CARE_HOLDS:
        assert not re.search(rf'getVariable \["{variable}"', text)


def test_new_functions_are_registered():
    config = source(SKED / "config.cpp")
    for name in ("isCaptive", "holding", "handsTaken", "handsFree", "handsLetGo", "tooDeep"):
        assert config.count(f"class {name} {{}};") == 1
        assert (SKED / f"functions/fn_{name}.sqf").is_file()


# ---- handcuffs, hands up -------------------------------------------------------------------------------------------

def let_go_setup():
    engine = {"!local _unit": "!_unitLocal"}
    postinit = source(SKED / "XEH_postInit.sqf")
    assert postinit.count('["ace_captiveStatusChanged", {') == 1
    handler = postinit.split('["ace_captiveStatusChanged", {', 1)[1].split("\n}] call CBA_fnc_addEventHandler;", 1)[0]
    return hands() + '''
        private _unitLocal=true; private _done=[]; private _frames=[];
        ACM_circulation_CPR_LocalSession=[];
        CBA_fnc_execNextFrame={_frames pushBack _this;};
        acme_sked_fnc_dragStop={_done pushBack ["drag",_this select 1];};
        acme_sked_fnc_carryRearStop={_done pushBack ["foot",_this select 1];};
        acme_sked_fnc_request={_done pushBack (_this select [1,2]);};
        private _run={private _next=_frames; _frames=[]; {(_x select 1) call (_x select 0);} forEach _next;};
        private _later={private _next=_waits; _waits=[]; {(_x select 1) call (_x select 0);} forEach _next;};
    ''' + sked("handsLetGo", engine) + "private _event={" + vm(handler, engine=engine) + "};\n"


@pytest.mark.parametrize("hold,done", [
    ('_medic setVariable ["acme_drag_state",[_other]];', '[["drag",true]]'),
    ('_medic setVariable ["acme_carry_pfh",3];', '[["foot",true]]'),
    ('_medic setVariable ["acme_frontObject",_other];', '[["frontPlace",_other]]'),
    ('_medic setVariable ["acme_sked_bearing",_other];', '[["letGo"]]'),
    ("", "[]"),
])
@pytest.mark.parametrize("captive", CAPTIVE)
def test_a_captive_lets_go_the_way_each_hold_ends(hold, done, captive):
    execute(let_go_setup() + hold + f'''
        _medic setVariable ["{captive}",true];
        [_medic,true,"why"] call _event;
        [_done isEqualTo [],"let go inside the event: the request would be lost in a remote call"] call _check;
        call _run;
        [_done isEqualTo {done},"wrong way to let go"] call _check;
        [isNil {{_medic getVariable "ACM_circulation_CPR_Cancel"}},"CPR of nobody was cancelled"] call _check;
    ''')


def test_what_the_server_granted_meanwhile_is_let_go_a_second_later():
    execute(let_go_setup() + '''
        _medic setVariable ["ace_captives_isHandcuffed",true];
        [_medic,true] call _event; call _run;
        _medic setVariable ["acme_sked_bearing",_other];
        call _later;
        [_done isEqualTo [["letGo"]],"handle kept"] call _check;
    ''')


@pytest.mark.parametrize("scenario", [
    # set free again; somebody else's unit; free before the second look
    '[_medic,false] call _event;', '_unitLocal=false; [_medic,true] call _event;',
    '[_medic,true] call _event; _medic setVariable ["ace_captives_isHandcuffed",false];',
])
def test_nobody_else_lets_go(scenario):
    execute(let_go_setup() + '''
        _medic setVariable ["ace_captives_isHandcuffed",true];
        _medic setVariable ["acme_sked_bearing",_other];
    ''' + scenario + '''
        call _run; call _later;
        [_done isEqualTo [],"let go"] call _check;
    ''')


@pytest.mark.parametrize("whose,cancelled", [("_medic", "true"), ("_other", "false")])
def test_his_own_cpr_ends(whose, cancelled):
    execute(let_go_setup() + f'''
        ACM_circulation_CPR_LocalSession=[{whose},_patient,1];
        [_medic] call acme_sked_fnc_handsLetGo;
        [(_medic getVariable ["ACM_circulation_CPR_Cancel",false]) isEqualTo {cancelled},"wrong CPR ended"] call _check;
    ''')


def test_the_cpr_controller_reads_that_flag():
    text = code(ROOT / "addons/circulation/functions/fnc_beginCPR.sqf")
    assert "QGVAR(CPR_Cancel)" in text and "GVAR(CPR_LocalSession)" in text


def test_letting_go_plays_no_stand_against_the_captive_pose():
    for name, move in (("dragStop", 'playActionNow "PlayerStand"'), ("carryRearStop", 'playMoveNow "AmovPercMstpSnonWnonDnon"'),
                       ("bearerRelease", 'playMoveNow "AmovPercMstpSnonWnonDnon"')):
        text = code(SKED / f"functions/fn_{name}.sqf")
        assert text.count(move) == 1
        assert "acme_sked_fnc_isCaptive" in text[:text.index(move)]


@pytest.mark.parametrize("captive", CAPTIVE)
def test_a_captive_starts_no_continuous_action(captive):
    execute(hold_setup() + f'''
        _medic setVariable ["{captive}",true];
        [_medic,_patient] call _start;
        [!ACM_core_ContinuousAction_Active && {{_moves isEqualTo []}},"started"] call _check;
    ''')


@pytest.mark.parametrize("captive", CAPTIVE)
def test_a_continuous_action_ends_for_a_captive(captive):
    """As for one who is knocked out: released, no move out of the pose, no menu."""
    execute(hold_setup() + f'''
        private _menus=0; ace_medical_gui_fnc_openMenu={{_menus=_menus+1;}};
        [_medic,_patient] call _start;
        [ACM_core_ContinuousAction_Active,"did not start"] call _check;
        call _tick; [ACM_core_ContinuousAction_Active,"ended by itself"] call _check;
        _moves=[]; _medic setVariable ["{captive}",true];
        call _tick;
        [!ACM_core_ContinuousAction_Active,"still active"] call _check;
        [!(_patient getVariable ["ACM_airway_HeadTilt_State",false]),"patient still held"] call _check;
        [_moves isEqualTo [] && {{_menus==0}},"a move or a menu against the captive pose"] call _check;
    ''')


@pytest.mark.parametrize("captive", CAPTIVE)
def test_a_captive_raises_no_bag(captive):
    execute(bag_setup() + f'''
        _medic setVariable ["{captive}",true];
        [_medic,_patient,"leftarm",0] call ACME_fnc_hangBagStart;
        [_requests isEqualTo [] && {{count _restores==1}},"bag raised"] call _check;
    ''')


@pytest.mark.parametrize("captive", [""] + CAPTIVE)
def test_a_raised_bag_comes_down_for_a_captive(captive):
    text = source(F / "fn_hangBagTick.sqf")
    part = text[text.index('private _stop = false;'):text.index("// B430: the bag in the other hand has its own line")]
    part = re.sub(r"if \(!_stop && \{!isNull _outlet\}\) then \{.*?\n\};\n", "", part, flags=re.S)
    execute('''
        private _stops=[]; private _hints=[]; private _pfhId=1;
        ACME_fnc_hangBagStop={_stops pushBack (_this select 0);};
        ace_common_fnc_displayTextStructured={_hints pushBack (_this select 0);};
    ''' + (f'_medic setVariable ["{captive}",true];' if captive else "") + "call {"
            + vm(part, engine={"!isNull objectParent _medic": "false", "animationState _medic": '"amovpercmstpsnonwnondnon"'}) + "};"
            + ('[_stops isEqualTo [true] && {_hints isEqualTo ["Bag lowered."]},"bag still up"] call _check;' if captive
               else '[_stops isEqualTo [] && {_hints isEqualTo []},"bag lowered for nothing"] call _check;'))


@pytest.mark.parametrize("captive", [""] + CAPTIVE)
def test_direct_pressure_ends_for_a_captive(captive):
    text = source(F / "fn_directPressureTick.sqf")
    part = text[text.index('private _stop = "";'):text.index("// Higher-priority interventions win BEFORE")]
    execute('''
        private _stops=0; private _hints=[]; private _pfhId=0; private _mode="limb"; _handlers=[[{},[],true]];
        ACME_fnc_directPressureStop={_stops=_stops+1;}; ACME_fnc_patientInteractionDistance={1};
        ace_common_fnc_displayTextStructured={_hints pushBack (_this select 0);};
    ''' + (f'_medic setVariable ["{captive}",true];' if captive else "") + "call {" + vm(part) + "};"
            + ('[_stops==1 && {_hints isEqualTo ["Direct pressure released."]},"still pressing"] call _check;' if captive
               else '[_stops==0 && {_hints isEqualTo []},"released for nothing"] call _check;'))


def test_direct_pressure_neither_starts_nor_plays_its_way_out_for_a_captive():
    start = code(F / "fn_directPressureStart.sqf")
    for captive in CAPTIVE:
        assert captive in start.split("exitWith {false};", 2)[1]
        execute('''
            private _stanceFreed=false; private _played=[];
            ace_common_fnc_isAwake={true}; ACME_fnc_animBlocked={false}; ACME_fnc_directPressurePoseBusy={false};
            ACME_fnc_providerAnimation={"AmovPpneMstpSnonWnonDnon"}; ACME_fnc_doAnim={_played pushBack (_this select 1);};
            private _exit={''' + vm(source(F / "fn_directPressurePoseExit.sqf"), engine={
                "_m getUnitMovesInfo 2": "2", "_m getUnitMovesInfo 1": "1"}) + '''};
            private _left=[_medic,true] call _exit;
            [_left && {_stanceFreed} && {count _played==1},"a free medic does not get up"] call _check;
            _stanceFreed=false; _played=[]; _medic setVariable ["''' + captive + '''",true];
            _left=[_medic,true] call _exit;
            [!_left && {_played isEqualTo []},"a move against the captive pose"] call _check;
            [_stanceFreed,"his stance stays fixed"] call _check;
        ''')


def test_a_captive_hooks_no_slings():
    """The server's own watch over the hook-up gives it up, with the reasons it already had."""
    watch = code(SKED / "functions/fn_hoistHandle.sqf").split("isNull _hook || {([_litter]", 1)[1]
    assert "{[_actor] call acme_sked_fnc_isCaptive}" in watch.split('"slingAbort"', 1)[0]


def test_no_slings_are_hooked_with_something_in_hand():
    start = code(SKED / "functions/fn_hoistHandle.sqf").split('if (_action == "hookSlings") exitWith {', 1)[1]
    assert start.index("[_actor] call acme_sked_fnc_holding") < start.index('_litter setVariable ["acme_slingWork",_job,true]')


@pytest.mark.parametrize("hook", ["objNull", "_hook"])
def test_a_hook_that_is_gone_frees_him_and_the_litter(hook):
    """The helicopter stowed its hook while he clipped the slings on: the job stayed, and with it his hands were full until he
    died (objNull != objNull is true). The same for a hook that is still there."""
    text = code(SKED / "functions/fn_hoistHandle.sqf")
    end = text[text.index("if (_job isEqualTo []"):]
    end = end.replace("if (!isNull _actor)", "if (_actor isNotEqualTo objNull)").replace("if (!isNull _hook)", "if (_hook isNotEqualTo objNull)")
    execute(hands() + f'''
        private _hook=_other; private _now=1; private _action="slingAbort"; private _actor=_medic;
        private _job=[_medic,{hook},1];
        _litter setVariable ["acme_slingWork",_job]; _medic setVariable ["acme_slingWorkLitter",_litter];
        _hook=_job select 1;
        acme_sked_fnc_hoistVisual={{}}; acme_sked_fnc_hoistNear={{objNull}};
        call {{ ''' + end.replace(", true]", "]").replace(",true]", "]") + ''' };
        [isNil {_litter getVariable "acme_slingWork"},"the job stays on the litter"] call _check;
        [isNil {_medic getVariable "acme_slingWorkLitter"},"his hands stay full"] call _check;
    ''')


@pytest.mark.parametrize("mark", ["ACE carries somebody", "front object", "nothing"])
def test_nobody_out_of_a_vehicle_into_full_arms(mark):
    text = code(ROOT / "addons/core/functions/fnc_unloadAndCarryPatient.sqf")
    rule = text[text.index("if (_medic getVariable"):text.index(") exitWith {")] + ")"
    rule = rule.replace("QACEGVAR(dragging,isCarrying)", '"ace_dragging_isCarrying"')
    state = {"ACE carries somebody": '_medic setVariable ["ace_dragging_isCarrying",true];',
             "front object": '_medic setVariable ["acme_frontObject",_other];', "nothing": ""}[mark]
    execute(hands() + state + "private _full=false; " + rule + " then {_full=true;}; "
            + f'[_full isEqualTo {str(mark != "nothing").lower()},"{mark}"] call _check;')


def test_bagging_wears_the_gloves_once():
    """Bagging is a continuous maneuver as well: one hold, not two (fn_examGlovesTick.sqf)."""
    text = code(ROOT / "addons/acme_gloves/functions/fn_examGlovesTick.sqf")
    count = text[text.index("private _holds = ["):text.index('_unit setVariable ["ACME_examGloves_holds"')]
    for bagging, active, expected in (("true", "true", 1), ("false", "true", 1), ("false", "false", 0)):
        execute(f'''
            private _unit=_medic; private _session=[_patient,1];
            _unit setVariable ["ACM_breathing_isUsingBVM",{bagging}];
            missionNamespace setVariable ["ACM_core_ContinuousAction_Active",{active}];
            {count}
            [_begun == {expected},str _begun] call _check;
        ''')


def test_no_kneel_as_aces_carry_begins():
    """ACE has just asked him to stand up and waits for that before a crate comes into his arms."""
    text = code(ROOT / "addons/core/functions/fnc_beginContinuousAction.sqf")
    way_out = text[text.index('"ACME_poseOwnsExitUntil"'):text.index('"AmovPpneMstpSnonWnonDnon"] select _proneNow')]
    assert "{!(_medic getVariable [QACEGVAR(dragging,isCarrying), false])}" in way_out[:way_out.index(") then {")]


# ---- care that ends as he takes something up -------------------------------------------------------------------------

@pytest.mark.parametrize("held,pressed,ended", [
    ("[_medic,_patient,3]", "true", "[1,1,false,true]"),
    ("[_medic,_patient,3]", "false", "[1,0,false,true]"),
    ("[]", "true", "[0,1,true,false]"),
    ("[_other,_patient,3]", "true", "[0,1,true,false]"),     # (another unit of this machine: an AI medic)
])
def test_pressure_and_a_held_treatment_end(held, pressed, ended):
    execute(f"""
        private _other=parsingNamespace; private _stopped=0; private _released=0;
        ACME_DP_transportStop={{if ({pressed}) then {{_released=_released+1;}};}};
        ACM_core_fnc_setContinuousActionActive={{missionNamespace setVariable ["ACM_core_ContinuousAction_Active",_this select 0];_stopped=_stopped+1;}};
        ace_common_fnc_displayTextStructured={{}};
        missionNamespace setVariable ["ACM_core_ContinuousAction_Active",true];
        missionNamespace setVariable ["ACM_core_ContinuousAction_Controller",{held}];
    """ + sked("handsTaken", {"!hasInterface": "false", "!local _unit": "false", "!isNull _patient": "true"}) + f"""
        [_medic] call acme_sked_fnc_handsTaken;
        private _got=[_stopped,_released,missionNamespace getVariable ["ACM_core_ContinuousAction_Active",false],!isNil {{_patient getVariable "ACME_movedAt"}}];
        [_got isEqualTo {ended},str _got] call _check;
    """)


@pytest.mark.parametrize("state,anim,expected", [
    # ACE's Carry of a litter or a crate out of a held pose: his stance is his own again and he goes straight up
    ('_medic setVariable ["ace_dragging_isCarrying",true]; _medic setVariable ["ace_dragging_carriedObject",_other];', "ACME_DirectPressureHold", '["AUTO","AmovPercMstpSnonWnonDnon"]'),
    ('_medic setVariable ["ace_dragging_isCarrying",true]; _medic setVariable ["ace_dragging_carriedObject",_other];', "ACM_GenericContinuous", '["AUTO","AmovPercMstpSnonWnonDnon"]'),
    # he stands or kneels already: ACE's own request is enough
    ('_medic setVariable ["ace_dragging_isCarrying",true]; _medic setVariable ["ace_dragging_carriedObject",_other];', "AmovPknlMstpSnonWnonDnon", '["AUTO"]'),
    # a casualty: ACE plays its own pick-up on him
    ('_man=true; _medic setVariable ["ace_dragging_isCarrying",true]; _medic setVariable ["ace_dragging_carriedObject",_other];', "ACME_DirectPressureHold", '["AUTO"]'),
    ('_medic setVariable ["ace_dragging_isDragging",true];', "ACME_DirectPressureHold", '["AUTO"]'),
    # the mod's own lifts and tows have their own poses
    ("", "ACME_DirectPressureHold", "[]"),
])
def test_aces_carry_after_pressure_gets_him_on_his_feet(state, anim, expected):
    execute(f"""
        private _other=parsingNamespace; private _man=false; private _did=[]; private _animation="{anim}";
        ACME_DP_transportStop={{}};
        ACME_fnc_doAnim={{_did pushBack (_this select 1);}};
        {state}
    """ + sked("handsTaken", {"!hasInterface": "false", "!local _unit": "false", "!isNull _patient": "true",
                              '_unit setUnitPos "AUTO";': '_did pushBack "AUTO";', "animationState _unit": "_animation",
                              "!isNull _load": "(_load isNotEqualTo objNull)", '_load isKindOf "CAManBase"': "_man"}) + f"""
        [_medic] call acme_sked_fnc_handsTaken;
        [_did isEqualTo {expected},str _did] call _check;
    """)


@pytest.mark.parametrize("state,stopped", [
    ('_medic setVariable ["ACM_circulation_isPerformingCPR",true]; _medic setVariable ["ACM_circulation_CPR_Patient",_other];', True),
    ('_medic setVariable ["ACM_breathing_isUsingBVM",true]; missionNamespace setVariable ["ACM_breathing_BVMTarget",_other];', True),
    # on the same casualty it waits and comes back
    ('_medic setVariable ["ACM_circulation_isPerformingCPR",true]; _medic setVariable ["ACM_circulation_CPR_Patient",_patient];', False),
    ('_medic setVariable ["ACM_breathing_isUsingBVM",true]; missionNamespace setVariable ["ACM_breathing_BVMTarget",_patient];', False),
    # the last session is over
    ('_medic setVariable ["ACM_circulation_CPR_Patient",_other]; missionNamespace setVariable ["ACM_breathing_BVMTarget",_other];', False),
    ('_medic setVariable ["ACM_breathing_isUsingBVM",true]; missionNamespace setVariable ["ACM_breathing_BVMTarget",objNull];', False),
    ("", False),
])
def test_care_for_somebody_else_ends_the_pressure(state, stopped):
    text = code(ROOT / "addons/acm_extended/functions/fn_directPressureTick.sqf")
    rule = text[text.index('if (_stop == "") then {'):text.index("private _leash")]
    rule = rule.replace("isNull _other", "(_other isEqualTo objNull)")
    execute(f"""
        private _other=parsingNamespace; private _stop=""; {state}
        {rule.replace("private _other", "private _whom").replace("_other ", "_whom ").replace("(_other", "(_whom").replace("{{_other", "{{_whom")}
        [(_stop == "other") isEqualTo {str(stopped).lower()},_stop] call _check;
    """)
    assert '_stop in ["far", "captive", "other"]' in text


def test_every_way_of_taking_something_up_ends_that_care():
    for name in ("applyLocal", "dragLocal", "carryRearLocal", "bearerLocal"):
        assert code(SKED / f"functions/fn_{name}.sqf").count("call acme_sked_fnc_handsTaken") == 1, name
    front = code(SKED / "functions/fn_applyLocal.sqf").split('case "frontControls": {', 1)[1].split('case "frontSeat"', 1)[0]
    assert "[_actor] call acme_sked_fnc_handsTaken;" in front
    # (not when a partner takes the other handle: only as he takes his own)
    bearer = code(SKED / "functions/fn_bearerLocal.sqf")
    assert bearer.index('getVariable ["acme_sked_bearerWatch", -1]) >= 0) exitWith {}') < bearer.index("handsTaken")
    ace = code(SKED / "XEH_postInit.sqf").split("acme_sked_fnc_handsTaken", 1)
    assert '} forEach ["ace_dragging_setupDrag", "ace_dragging_setupCarry"];' in ace[1][:200]


ON_FEET = {"stance _unit": "_stance", "!local _unit": "!_local", "!alive _unit": "!_alive", "!isNull objectParent _unit": "!(_seat isEqualTo objNull)",
           '_unit playActionNow "PlayerStand"': '_did=_did+1', "diag_tickTime": "_clock", "hasInterface": "true", "_unit isEqualTo (call ace_common_fnc_player)": "true"}


@pytest.mark.parametrize("state,steps,holds,told,said", [
    # steps: [seconds since the last one, stance, he takes hold now]
    ("", '[[0,"PRONE",true],[0.1,"PRONE",false],[0.5,"STAND",false],[5,"STAND",false]]', "[true,true,true,true]", 1, 0),
    # asked again once a second, as long as he has to get up; after three seconds he lets go
    ("", '[[0,"PRONE",true],[0.5,"PRONE",false],[0.6,"PRONE",false],[1.1,"PRONE",false],[1,"PRONE",false],[0.1,"PRONE",false]]', "[true,true,true,true,false,false]", 3, 1),
    # up, and later down of his own will: he is left lying and lets go after half a second
    ("", '[[0,"PRONE",true],[1,"CROUCH",false],[0.2,"PRONE",false],[0.3,"PRONE",false],[0.3,"PRONE",false]]', "[true,true,true,true,false]", 1, 1),
    ("", '[[0,"STAND",true],[9,"PRONE",false],[0.6,"PRONE",false]]', "[true,true,false]", 0, 1),
    # down for a moment only (a roll, a stumble)
    ("", '[[0,"STAND",true],[9,"PRONE",false],[0.4,"STAND",false],[1,"PRONE",false],[0.4,"PRONE",false]]', "[true,true,true,true,true]", 0, 0),
    # in water, or in a move without a stance: nothing is known of him
    ("", '[[0,"UNDEFINED",true],[9,"",false]]', "[true,true]", 0, 0),
    # he cannot stand: he is not made to
    ('_medic setVariable ["ACME_AAJT_zone3",true];', '[[0,"PRONE",true],[0.4,"PRONE",false],[0.2,"PRONE",false]]', "[true,true,false]", 0, 1),
    ('_medic setVariable ["ACME_blast_stanceToken",["a",1]];', '[[0,"PRONE",true],[0.6,"PRONE",false]]', "[true,false]", 0, 1),
    # (these end every hold elsewhere)
    ('_medic setVariable ["ACE_isUnconscious",true];', '[[0,"PRONE",true],[9,"PRONE",false]]', "[true,true]", 0, 0),
    ("_alive=false;", '[[0,"PRONE",true],[9,"PRONE",false]]', "[true,true]", 0, 0),
    ("_local=false;", '[[0,"PRONE",true],[9,"PRONE",false]]', "[true,true]", 0, 0),
    ("_seat=_patient;", '[[0,"PRONE",true],[9,"PRONE",false]]', "[true,true]", 0, 0),
])
def test_what_hangs_at_his_hands_is_not_held_lying_down(state, steps, holds, told, said):
    execute(f"""
        private _did=0; private _texts=0; private _alive=true; private _local=true; private _seat=objNull; private _clock=100; private _stance="";
        ace_common_fnc_displayTextStructured={{_texts=_texts+1;}};
        {state}
    """ + sked("onFeet", ON_FEET) + f"""
        private _got=[];
        {{
            _clock=_clock+(_x select 0); _stance=_x select 1;
            _got pushBack ([_medic,_x select 2] call acme_sked_fnc_onFeet);
        }} forEach {steps};
        [[_got,_did,_texts] isEqualTo [{holds},{told},{said}],str [_got,_did,_texts]] call _check;
    """)


def test_every_hold_at_hand_height_asks_for_it():
    # the foot end goes by his eye height (knocked out and awake again he lay prone, and the litter hung aslant between the two)
    foot = code(SKED / "functions/fn_carryRearLocal.sqf")
    begins, asked = "[_unit, true] call acme_sked_fnc_onFeet;", "{!([_unit] call acme_sked_fnc_onFeet)}"
    assert foot.index(begins) < foot.index("private _pfh = [{") < foot.index(asked) < foot.index("[_unit, true] call acme_sked_fnc_carryRearStop;")
    # the head end of a Talon and the carrier's grips; a SKED's tow and a casualty by the collar work prone
    drag = code(SKED / "functions/fn_dragLocal.sqf")
    assert drag.count("acme_sked_fnc_onFeet") == 2
    assert drag.index("_lift = _cartLift;") < drag.index("if (_lift > 0) then {" + begins + "};") < drag.index("private _pfh = [{")
    assert drag.index("private _pfh = [{") < drag.index("{_lift > 0 && " + asked + "}") < drag.index("[_unit, true] call acme_sked_fnc_dragStop;")
    front = code(SKED / "functions/fn_applyLocal.sqf").split('case "frontControls": {', 1)[1].split('case "frontSeat"', 1)[0]
    assert "[_actor, true] call acme_sked_fnc_onFeet;" in front
    assert front.index("{!([_actor] call acme_sked_fnc_onFeet)}") < front.index('[_actor,"frontPlace",_load] call acme_sked_fnc_request;')
    # at a handle from when it is lifted: before that he may wait for the others lying down
    bearer = code(SKED / "functions/fn_bearerLocal.sqf")
    assert "private _lies = _isUp && {!([_unit, !(_args param [3, false])] call acme_sked_fnc_onFeet)};" in bearer
    assert bearer.index("|| {_lies}) then {") < bearer.index('[_unit, "letGo"] call acme_sked_fnc_request;\n        };\n    };')
    assert "class onFeet {};" in source(SKED / "config.cpp")


@pytest.mark.parametrize("name", ["carryRearLocal", "carryRearStop", "bearerLocal", "bearerRelease"])
def test_who_lies_down_is_not_stood_up_by_the_steps_of_the_carry(name):
    lines = [x for x in code(SKED / f"functions/fn_{name}.sqf").splitlines() if "_unit playMoveNow" in x]
    assert lines and all('stance _unit != "PRONE"' in x for x in lines), lines


def test_pressure_granted_after_he_took_something_up_is_given_back():
    text = code(ROOT / "addons/acm_extended/functions/fn_directPressureClaimAck.sqf")
    valid = text[text.index("private _stillValid"):text.index("if (!_stillValid) exitWith")]
    assert '{isNil "acme_sked_fnc_holding" || {!([_medic,"moves"] call acme_sked_fnc_holding)}}' in valid


@pytest.mark.parametrize("name,who", [("canHandleEmpty", "_player"), ("canStrapIn", "_medic")])
def test_nobody_straps_a_casualty_in_with_both_arms_full(name, who):
    assert f'isNull ({who} getVariable ["acme_frontObject", objNull])' in code(SKED / f"functions/fn_{name}.sqf")


def test_a_limping_medic_is_not_offered_the_talon_off_its_carrier():
    """ACE's Carry refuses him at the end of the lift: the Talon hung in the air over the carrier for 12 seconds."""
    lift = code(SKED / "functions/fn_carrierCan.sqf").split('_action == "cartLift"', 1)[1]
    assert '(_actor getHitPointDamage "HitLegs") < 0.5' in lift
    assert '(_unit getHitPointDamage "HitLegs") >= 0.5' in code(ROOT / "addons/core/overrides/fnc_canCarry.sqf")


# ---- deep water ----------------------------------------------------------------------------------------------------

def deep_setup():
    return '''
        private _swims=false; private _water=true; private _boat=false; private _feetZ=0;
        ace_common_fnc_isSwimming={_swims};
        private _at={_feetZ=-_this; _nowTime=_nowTime+0.1; [_medic] call acme_sked_fnc_tooDeep};
    ''' + sked("tooDeep", {"!isNull objectParent _unit": "_boat", "getPosASL _unit": "[0,0,_feetZ]",
                           "surfaceIsWater _feet": "_water"})


@pytest.mark.parametrize("scenario,expected", [
    # ashore, on a pier or a deck over the sea, in a boat, on dry ground under the sea level
    ("private _r=[-3 call _at,0 call _at];", "[false,false]"),
    ("_boat=true; private _r=[2 call _at];", "[false]"),
    ("_water=false; private _r=[2 call _at];", "[false]"),
    # he wades on until his feet are 0.9 m under, and lets go there; well before he swims
    ("private _r=[0.3 call _at,0.6 call _at,0.89 call _at,0.91 call _at];", "[false,false,false,true]"),
    # he walked in and swims
    ("private _r=[0.6 call _at]; _swims=true; _r pushBack (1.5 call _at);", "[false,true]"),
    # taken hold of further out: brought in, not taken further out; the limit comes along
    ("private _r=[1.2 call _at,1.3 call _at,1.36 call _at];", "[false,false,true]"),
    ("private _r=[1.2 call _at,1 call _at,0.7 call _at,0.89 call _at,0.95 call _at];", "[false,false,false,false,true]"),
    # a casualty taken in the water with ACE's own drag: until he has stood
    ("_medic setVariable ['ace_dragging_isDragging',true]; _swims=true; private _r=[1.8 call _at,1.5 call _at]; _swims=false; _r pushBack (1.2 call _at); _swims=true; _r pushBack (1.5 call _at);",
     "[false,false,false,true]"),
    # one of our own holds cannot begin while he swims: he was put into the sea with it, and lets go
    ("_swims=true; private _r=[1.8 call _at,1.8 call _at];", "[true,true]"),
    # not asked for a second: he has taken hold anew
    ("private _r=[0.5 call _at]; _nowTime=_nowTime+2; _r pushBack (1.2 call _at);", "[false,false]"),
])
def test_deep_water(scenario, expected):
    execute(deep_setup() + scenario + f'''
        [_r isEqualTo {expected},str _r] call _check;
        [({{_x}} count _r)==({{(_x select 0)=="ace_common_displayTextStructured" && {{(_x select 2) isEqualTo _medic}}}} count _events),"he was not told, or told for nothing"] call _check;
    ''')


@pytest.mark.parametrize("path,ends", [
    ("functions/fn_dragLocal.sqf", "[_unit, true] call acme_sked_fnc_dragStop;"),
    ("functions/fn_carryRearLocal.sqf", "[_unit, true] call acme_sked_fnc_carryRearStop;"),
    ("functions/fn_bearerLocal.sqf", '[_unit, "letGo"] call acme_sked_fnc_request;'),
    ("functions/fn_frontCarry.sqf", "call acme_sked_fnc_frontRelease"),
    ("XEH_postInit.sqf", "private _before = [];"),
])
def test_the_loops_that_run_already_ask(path, ends):
    text = code(SKED / path)
    assert text.count("call acme_sked_fnc_tooDeep") == 1
    assert ends in text.split("call acme_sked_fnc_tooDeep", 1)[1]


# ---- a player who leaves the game ----------------------------------------------------------------------------------

@pytest.mark.parametrize("bears,rides", [(True, True), (True, False), (False, False)])
def test_a_foot_bearer_who_leaves_the_game_lets_go(bears, rides):
    text = source(SKED / "XEH_postInit.sqf")
    handlers = [part.split("\n        false\n    }];", 1)[0]
                for part in text.split('addMissionEventHandler ["HandleDisconnect", {')[1:]]
    body = [part for part in handlers if "acme_carry_litter" in part]
    assert len(body) == 1
    execute(hands() + '''
        private _ended=0; private _detached=0; private _freed=[];
        acme_sked_fnc_dragSrvEnd={}; acme_sked_fnc_carrySrvEnd={_ended=_ended+1;};
        ace_common_fnc_statusEffect_set={if !(_this select 3) then {_freed pushBackUnique [_this select 1,_this select 2];};};
    ''' + (f'_medic setVariable ["acme_carry_litter",_litter];' if bears else "")
            + f'_other setVariable ["acme_drag_carrier",{str(rides).lower()}]; private _leave={{'
            + vm(body[0], engine={"(attachedTo _unit)": "_other", "detach _unit;": "_detached=_detached+1;", "alive _unit": "true"})
            + f'''}}; [_medic] call _leave;
        [_ended=={int(bears)} && {{_detached=={int(rides)}}},"foot end not let go the right way"] call _check;
        [count _freed==8,"he can still only walk: "+str _freed] call _check;
    ''')


@pytest.mark.parametrize("state,ticks,answer,asked", [
    ("", 5, 99, 0),                                                    # he bears it
    ("_medic setVariable ['ACE_isUnconscious',true];", 5, 99, 1),      # knocked out by a script from another machine
    ("_far=true;", 5, 99, 1),                                          # one word, and not one more until a second has gone by
    ("_far=true;", 25, 99, 3),
    ("_far=true;", 25, 4, 1),                                          # the server has answered
])
def test_a_bearer_asks_once_a_second_to_let_go(state, ticks, answer, asked):
    text = code(SKED / "functions/fn_bearerLocal.sqf")
    text = text[text.index("if (_unit distance _litter > ([3.5, 8]"):text.index("}, 0.1, [_unit, _litter]]")]
    execute(hands() + f'''
        private _far=false; private _clock=100; private _asked=0; private _bears=true;
        acme_sked_fnc_request={{if ((_this select 1)=="letGo") then {{_asked=_asked+1;}};}};
        acme_sked_fnc_dragClimbing={{false}}; acme_sked_fnc_tooDeep={{false}};
        private _unit=_medic; {state}
        for "_i" from 1 to {ticks} do {{
            if (_i > {answer}) then {{_bears=false;}};
            if (_bears) then {{ ''' + vm(text, engine={"_unit distance _litter": "([1,9] select _far)", "!isNull objectParent _unit": "false",
                                                 "diag_tickTime": "_clock"}) + f''' }};
            _clock=_clock+0.1;
        }};
        [_asked=={asked},"asked "+str _asked] call _check;
    ''')


def test_every_hold_ends_on_a_ladder():
    for path, ends in (("functions/fn_dragLocal.sqf", "acme_sked_fnc_dragStop;"), ("functions/fn_carryRearLocal.sqf", "acme_sked_fnc_carryRearStop;"),
                       ("functions/fn_bearerLocal.sqf", '"letGo"'), ("functions/fn_frontCarry.sqf", "acme_sked_fnc_frontRelease"),
                       ("XEH_postInit.sqf", "private _before = [];")):
        assert ends in code(SKED / path).split("call acme_sked_fnc_dragClimbing", 1)[1], path


@pytest.mark.parametrize("phase,stopped,quits", [(0, 10.1, True), (0, 9, False), (0, None, False), (1, 10.1, False)])
def test_a_lift_that_was_let_go_at_once_does_not_go_on(phase, stopped, quits):
    text = code(SKED / "functions/fn_glide.sqf")
    text = "private _quit = " + text.split("private _quit = ", 1)[1].split(";", 1)[0] + ";"
    execute(hands() + f'''
        private _object=_litter; private _helper=_other; private _goal=[1]; private _phase={phase}; private _since=10;
        {"" if stopped is None else f'_litter setVariable ["acme_glideStop",{stopped}];'}
    ''' + vm(text, engine={"attachedTo _object": "_other"}) + f'''
        [_quit isEqualTo {str(quits).lower()},"wrong"] call _check;
    ''')
    down = code(SKED / "functions/fn_srvSetDown.sqf")
    assert 'if (!_glide) then {detach _litter; _litter setVariable ["acme_glideStop", diag_tickTime];};' in down


def test_a_litter_in_front_is_set_down_when_its_player_is_gone():
    """No handler needed: the server's own loop asks whether a player still has him."""
    text = code(SKED / "functions/fn_frontCarry.sqf")
    assert "!_wasPlayer || {isPlayer _actor}" in text and "!isNull _actor" in text
