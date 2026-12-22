"""Exercise the packed-litter inventory commit with engine calls stubbed at their boundaries."""
import pytest
from test_menu_death_lifecycle import ROOT, execute


FUNCTIONS = ROOT / "addons/acme_sked_ace/functions"


def fixture(name, replacements):
    source = (FUNCTIONS / f"fn_{name}.sqf").read_text()
    for original, replacement in replacements.items():
        assert original in source
        source = source.replace(original, replacement)
    return source


@pytest.mark.parametrize("item,expected", [("ACME_SKED_Item", "ACME_SKED_Open"), ("ACME_TestZone_Talon", "ACME_Talon_Folded")])
@pytest.mark.parametrize("case", ["success", "wall", "drop", "createFailed", "removeFailed", "missing"])
def test_inventory_placement(item, expected, case):
    source = fixture("deployInventoryLitter", {
        "_player getRelPos [[1.7, 1.2] select _talon, 0]": "[2,3,0]",
        "getPosASL _player": "[0,0,12]",
        "lineIntersects [_feet vectorAdd [0,0,0.45], _at vectorAdd [0,0,0.45], _player]": '(_case == "wall")',
        "ASLToATL _at": "_at",
        "getDir _player": "0",
        "isNull _litter": '(_case == "createFailed")',
        "([_player, _item, false] call ACME_fnc_itemCount)": "(count _inventory)",
        "[_player, _item] call ACME_fnc_itemTake": 'if (_case != "removeFailed") then {_inventory deleteAt 0; true} else {false}',
        "deleteVehicle _litter": "_deleted = true",
        "!isServer": "true",
        # B427: a packed Talon can ride in the launcher slot in its carry bag; these cases carry it as an item.
        "secondaryWeapon _player": '""',
        "_player removeWeapon _bag": "nil",
    })
    execute('private _deploy = {' + source + '};' + f'private _testItem="{item}"; private _expected="{expected}"; private _case="{case}";' + '''
        private _inventory=[_testItem,_testItem]; private _spawn=[]; private _adopt=false; private _deleted=false;
        acme_sked_fnc_canLayOutItem={_case != "missing"};
        acme_sked_fnc_dragSupport={[[12,-10] select (_case=="drop"),[0,0,1]]};
        ace_common_fnc_displayTextStructured={};
        acme_sked_fnc_place={_spawn=+_this; _patient};
        acme_sked_fnc_request={_adopt=true};
        [_medic,_testItem] call _deploy;
        [count _inventory == ([2,1] select (_case=="success")), "wrong inventory balance"] call _check;
        [_adopt == (_case=="success"), "incorrect adoption"] call _check;
        [_deleted == (_case=="removeFailed"), "rollback"] call _check;
        if (_case in ["success","createFailed","removeFailed"]) then {
            [_spawn isEqualTo [_expected,[2,3,12],0,[0,0,1]],"wrong object or floor"] call _check;
        } else {[_spawn isEqualTo [],"spawned despite invalid placement"] call _check};
    ''')


@pytest.mark.parametrize("case", ["fits", "full", "failedAdd"])
def test_ground_litter_only_removed_after_item_added(case):
    source = fixture("storeInventoryLitter", {
        "[backpackContainer _actor, vestContainer _actor, uniformContainer _actor]": "[_medic]",
        "!isNull _x && {_x canAdd _item}": '_case != "full"',
        "itemCargo _container": "_cargo",
        "_container addItemCargoGlobal [_item, 1]": 'if (_case=="fits") then {_cargo pushBack _item}',
        '_target setVariable ["acme_talon_busy", true, true]': '_target setVariable ["acme_talon_busy", true]',
        "deleteVehicle _target": "_deleted=true",
    })
    execute('private _store={' + source + '};' + f'private _case="{case}";' + '''
        private _cargo=[];private _deleted=false;
        private _okStore=[_medic,_patient,"ACME_TestZone_Talon"] call _store;
        [_okStore == (_case=="fits") && {_deleted == _okStore} && {count _cargo == ([0,1] select _okStore)}, "lost or duplicated litter"] call _check;
    ''')

