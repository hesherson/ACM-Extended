"""B452: with Reusable Syringes on, a syringe pushed from the Narc Box comes back empty, once, and never one that was not taken."""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

ROW = '["Ketamine", 5, 2, "", 0, [], "", "", "", "", "", "sid", "", "inventoryB279"]'


def run(held, before="", room="true"):
    body = code(F / "fn_syringeEmptyBack.sqf")
    for old, new in (("!alive _medic", "_dead"), ("[uniformContainer _medic,vestContainer _medic,backpackContainer _medic] select {!isNull _x}", '["u", "b"]'),
                     ("_medic canAdd [_class,1,true]", "_room"),
                     ("(_worn select (count _worn - 1)) addItemCargoGlobal [_class,1];", "_packed pushBack _class;")):
        assert old in body, old
        body = body.replace(old, new)
    return f"""
        private _dead = false; private _room = {room}; private _got = []; private _packed = [];
        missionNamespace setVariable ["ACM_circulation_reusableSyringe", true];
        ace_common_fnc_addToInventory = {{_got pushBack (_this select 1);}};
        private _held = {held}; {before}
        private _given = [_medic, _held] call {{{adapt(body)}}};
    """


def held(row=ROW, kit=0, purpose='["syringeDeliveryB285", 2]'):
    return f'[7, ["sid", {row}], "syringe", "r", {kit}, true, {purpose}]'


def test_one_empty_syringe_of_its_size_comes_back():
    execute(run(held()) + '[_given && {_got isEqualTo ["ACME_Syringe_5"]} && {_packed isEqualTo []}, str _got] call _check;')


def test_a_full_medic_gets_it_into_what_he_wears():
    execute(run(held(), room="false") + '[_given && {_got isEqualTo []} && {_packed isEqualTo ["ACME_Syringe_5"]}, str _packed] call _check;')


@pytest.mark.parametrize("what, before", [
    (held(purpose="[]"), ""),  # thrown away
    (held(kit=3), ""),  # another kit
    (held(row=ROW.replace('[], ""', '[["Ketamine", 1]], "compoundB13"', 1)), ""),
    (held(row=ROW.replace('[], ""', '[], "dilutionB13"', 1)), ""),
    (held(row=ROW.replace('[], ""', '[], "epiMixB12"', 1)), ""),
    (held(row=ROW.replace("Ketamine", "EpinephrineCardiac")), ""),
    (held(), '_dead = true;'),
    (held(), 'missionNamespace setVariable ["ACM_circulation_reusableSyringe", false];'),
])
def test_no_syringe_from_nowhere(what, before):
    execute(run(what, before) + '[!_given && {_got isEqualTo []} && {_packed isEqualTo []}, "given"] call _check;')


def test_which_draws_take_the_empty_syringe():
    # What fn_syringeEmptyBack relies on. A draw that changes its mind here must change it there too.
    root = F.parents[1]
    taken = code(root / "circulation/functions/fnc_Syringe_PrepareFinish.sqf")
    assert "if !([_medic, _empty] call ACME_fnc_itemTake) exitWith" in taken
    for name in ("fn_skCompoundCommit.sqf", "fn_epinephrineDrawCardiac.sqf"):
        assert '!(missionNamespace getVariable ["ACM_circulation_reusableSyringe"' in code(F / name)


def test_asked_once_when_the_record_is_closed():
    text = code(F / "fn_inventoryLedgerReply.sqf")
    end = text.split('if (_mode in ["return","consume"] && {_ok}) then {', 1)[1]
    gone, ask = end.index("if (_held isEqualTo []) exitWith {};"), end.index("call ACME_fnc_syringeEmptyBack")
    assert gone < end.index("_escrow deleteAt _request") < ask
    assert text.count("ACME_fnc_syringeEmptyBack") == 1
