"""B438: an IV line or oxygen hose is a local line record, not an engine rope, so there is nothing to recover.

The old rope (a 63-piece PhysX rope per hose, polled three times a second and rebuilt when PhysX left an end
behind) cost frame time and was reported with desync and server crashes. fn_pinnedCord.sqf only ever read its
length. The record keeps the length and class; destroying it removes its drawn links and the record itself.
"""
from test_menu_death_lifecycle import ROOT


def test_line_record_is_local_and_has_no_engine_rope_or_poller():
    folder = ROOT / "addons/acm_extended/functions"
    create = (folder / "fn_ivLineCreate.sqf").read_text()
    destroy = (folder / "fn_ivLineDestroy.sqf").read_text()
    span = (folder / "fn_ivLineSpan.sqf").read_text()
    set_line = (folder / "fn_ivSetLine.sqf").read_text()
    code = "\n".join(line for line in create.splitlines() if not line.lstrip().startswith(("/*", "*", "B438", "draw", "a casualty", "behind", "2026", "class", "Arguments", "Returns", "Line record", "0:", "1:", "2:", "3:", "4:", "5:", "6:", "7:")))
    assert "ropeCreate" not in code and "addPerFrameHandler" not in code and "enableRopeAttach" not in code
    assert 'createSimpleObject ["\\A3\\Weapons_F\\empty.p3d", getPosWorld _fromObject, true];' in create
    for line in ('_line hideObject true;', '_line setVariable ["ACME_lineVirtual", true];',
                 '_line setVariable ["ACME_lineLength", _length];', '_line setVariable ["ACME_lineClass", _ropeClass];'):
        assert line in create
    # a record is deleted, an engine rope (the cord rigs' preview) is still destroyed as one
    assert 'if (_rope getVariable ["ACME_lineVirtual", false]) then {deleteVehicle _rope;} else {ropeDestroy _rope;};' in destroy
    assert destroy.index("removePerFrameHandler") < destroy.index("ACME_ivPinnedLinks") < destroy.index("deleteVehicle _rope;")
    # the length is read from the record, and never by ropeLength on a record
    assert '{if (_rope getVariable ["ACME_lineVirtual", false]) then {_rope getVariable ["ACME_lineLength", -1]} else {ropeLength _rope}}' in span
    assert '_rope getVariable ["ACME_lineLength",_length]' in set_line and "ropeLength" not in set_line
