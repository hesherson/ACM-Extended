"""Native progress geometry on first paint, hover, and reuse of a fluid card."""
from test_b278_transfusion_geometry import control_metadata, renderer_setup
from test_historical_core_boundaries import block_at
from test_menu_death_lifecycle import execute, read


def hover_handler(event):
    source = read("updateTransfusionCards")
    registration = source.index(f'_hit ctrlAddEventHandler ["{event}",')
    callback = block_at(source, source.index("{", registration))
    # A fixture hit is [group IDC, child IDC], and the display is missionNamespace.
    callback = callback.replace("(ctrlParentControlsGroup (_this select 0))", "_group")
    callback = callback.replace("ctrlParent (_this select 0)", "missionNamespace")
    return "{private _group = _this select 0 select 0; " + control_metadata(callback)[1:]


def test_first_paint_and_hover_never_size_a_track_on_a_row_without_volume():
    execute(renderer_setup() + '''
        private _fraction = -1;
        private _flowing = false;
        { _counts set [_x,0]; } forEach [86129,86005,86145,86127];
        _counts set [86004,1];
        _selected set [86004,-1];
        ACME_fnc_transfusionCardData = {
            ["Fluid","","","",[1,1,1,1],"","",_fraction,if (_fraction < 0) then {0} else {500},_flowing]
        };
        private _assertEmpty = {
            {
                private _rect = _controlValues get format ["[86500,%1]:position",_x];
                [(_rect select 2) * (_rect select 3) == 0,"unmeasured row has drawable progress geometry"] call _check;
                [!(_controlValues get format ["[86500,%1]:show",_x]),"unmeasured row shows progress"] call _check;
            } forEach [16,17,40];
            for "_child" from 18 to 39 do {
                [!(_controlValues get format ["[86500,%1]:show",_child]),"unexpected graduation"] call _check;
                private _rect = _controlValues get format ["[86500,%1]:position",_child];
                [(_rect select 2) * (_rect select 3) == 0,"unused graduation has drawable geometry"] call _check;
            };
        };
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        call _assertEmpty;
    ''' + '[[86500,9]] call ' + hover_handler("MouseEnter") + '; call _assertEmpty;'
        + '[[86500,9]] call ' + hover_handler("MouseExit") + '; call _assertEmpty;' + '''
        _fraction = 0.5;
        _flowing = true;
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        private _track = _controlValues get "[86500,16]:position";
        private _fill = _controlValues get "[86500,17]:position";
        [(_track select 2) > 0 && {(_track select 3) > 0}, "missing measured track"] call _check;
        [(_fill select 2) == 0.5 * (_track select 2), "incorrect measured fill"] call _check;
        [_fill isEqualTo (_controlValues get "[86500,40]:position"), "flow not clipped to fill"] call _check;
        {[_controlValues get format ["[86500,%1]:show",_x],"missing measured decoration"] call _check;} forEach [16,17,18,29,40];
        _flowing = false;
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [!(_controlValues get "[86500,40]:show"),"paused row shows stripes"] call _check;
        private _mask = _controlValues get "[86500,40]:position";
        [(_mask select 2) * (_mask select 3) == 0,"paused row retained drawable flow mask"] call _check;
        [_fill isEqualTo (_controlValues get "[86500,17]:position"),"pause changed volume"] call _check;
        _fraction = 0;
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [_controlValues get "[86500,16]:show" && {((_controlValues get "[86500,17]:position") select 2) == 0},"zero volume lost its scale or retained fill"] call _check;
        _fraction = -1;
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        call _assertEmpty;
    ''')
