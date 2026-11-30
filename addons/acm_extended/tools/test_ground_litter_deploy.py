import pytest
from test_menu_death_lifecycle import ROOT, execute


@pytest.mark.parametrize("action,item,packed", [
    ("deployGroundSked", "ACME_SKED_Item", "ACME_SKED_Open"),
    ("deployGroundTalon", "ACME_TestZone_Talon", "ACME_Talon_Folded"),
])
@pytest.mark.parametrize("case", ["success", "two", "far", "missing", "wrongHolder", "createFailed", "removeFailed"])
def test_ground_deploy(action, item, packed, case):
    source = (ROOT / "addons/acme_sked_ace/functions/fn_request.sqf").read_text()
    source = source[source.index('if (_action in ["ACME_SKED_Item"'):source.index('if (_action == "adoptPlacedLitter"')]
    for old, new in {
        "isNull _target": "false",
        "_actor distance _target": "([1,5] select (_case == \"far\"))",
        "!isNull objectParent _target": "false",
        '_target isKindOf "GroundWeaponHolder"': '(_case != "wrongHolder")',
        '_target isKindOf "WeaponHolderSimulated"': "false",
        '_target isKindOf "Item_Base_F"': "false",
        "itemCargo _target": "_stockItems",
        "getPosASL _target": "[1,2,10.2]",
        "ASLToATL _pos": "_pos",
        "getDir _actor": "90",
        "isNull _litter": '(_case == "createFailed")',
        "_target addItemCargoGlobal [_item, -1]": 'if (_case != "removeFailed") then {_stockItems deleteAt (_stockItems find _item)}',
        "deleteVehicle _litter": "_placed = _placed - 1",
    }.items():
        assert old in source
        source = source.replace(old, new)
    execute(f'private _action="{action}"; private _testItem="{item}"; private _packed="{packed}"; private _case="{case}";'
            + "private _deploy = {" + source + "};" + '''
        private _actor = _medic; private _target = _patient;
        private _stockItems = ["ItemMap"];
        if (_case != "missing") then {_stockItems pushBack _testItem};
        if (_case == "two") then {_stockItems pushBack _testItem};
        private _orig = +_stockItems; private _placed=0; private _unfolded=0;
        acme_sked_fnc_dragSupport = {[10,[0,0,1]]};
        acme_sked_fnc_place = {
            [_this isEqualTo [_packed,[1,2,10],90,[0,0,1]],"wrong placement"] call _check;
            if (_case != "createFailed") then {_placed=_placed+1}; _patient
        };
        acme_sked_fnc_talonTransition = {_unfolded=_unfolded+1};
        call _deploy;
        if (_case=="success") then {call _deploy};
        private _worked = _case in ["success","two"];
        if (_worked) then {_orig deleteAt (_orig find _testItem)};
        [_stockItems isEqualTo _orig,"wrong cargo"] call _check;
        [_placed == ([0,1] select _worked),"lost or duplicated stretcher"] call _check;
        [_unfolded == ([0,1] select (_worked && {_action=="deployGroundTalon"})),"wrong animation"] call _check;
    ''')
