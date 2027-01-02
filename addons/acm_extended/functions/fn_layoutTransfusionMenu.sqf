/* B277: rounded cards and final presentation of existing native transfusion controls, without replacing their actions. */
disableSerialization;
params [["_display", findDisplay 86000]];
if (isNull _display || {!isNull (findDisplay 86200)} || {!isNull (findDisplay 84000)}) exitWith {};

private _uiW = safeZoneW min (safeZoneH * 1.7777778);
private _uiX = safeZoneX + ((safeZoneW - _uiW) / 2);
private _fontH = safeZoneH * 0.020;
if ((_display getVariable ["ACME_txHeaderFontH",0]) != safeZoneH) then {
    (_display displayCtrl 86001) ctrlSetFontHeight (safeZoneH * 0.026);
    _display setVariable ["ACME_txHeaderFontH",safeZoneH];
};
// Every rectangle below is written in reference pixels of a 1920 x 1080 canvas and sits on an
// 8 px grid: 24 px window margins, 408 px side columns, 32 px controls, 8 px gaps.
private _ux = _uiW / 1920;
private _uy = safeZoneH / 1080;
// Hairline rules: under the header, between the two sections of each column, and between the columns and the body map.
{
    _x params ["_id","_rx","_ry","_rw"];
    private _rule = _display displayCtrl _id;
    [_rule,"position",[_uiX + _rx * _ux,safeZoneY + _ry * _uy,_rw * _ux,pixelH max 0.0005]] call ACME_fnc_transfusionUiSet;
    _rule ctrlEnable false;
} forEach [[86404,240,160,1440],[86405,240,568,408],[86406,1272,568,408]];
{
    _x params ["_id","_rx","_ry","_rh"];
    private _rule = _display displayCtrl _id;
    [_rule,"position",[_uiX + _rx * _ux,safeZoneY + _ry * _uy,pixelW max 0.0005,_rh * _uy]] call ACME_fnc_transfusionUiSet;
    _rule ctrlEnable false;
} forEach [[86407,672,176,792],[86408,1248,176,792]];
// The authored native window draws first, so its center never covers the body or device overlays.
// Glass: the fill is partly see-through over the blurred scene (the blur is a real post-process, see the hooks below).
[(_display displayCtrl 86400),[_uiX + 216 * _ux,safeZoneY + 88 * _uy,1488 * _ux,904 * _uy],"window",0.007,true,[1,1,1,0.86]] call ACME_fnc_transfusionRoundedFrame;
{[(_display displayCtrl _x),"show",false] call ACME_fnc_transfusionUiSet;} forEach [86008,86091,86180,86181,86182,86003,86037];
// Flat look: no soft glow behind the body map.
[(_display displayCtrl 86215),"show",false] call ACME_fnc_transfusionUiSet;
{[(_display displayCtrl _x),"enable",false] call ACME_fnc_transfusionUiSet;} forEach [86003,86037];
private _moveBusy = (missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Move_Active", false])
    || {missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Move_Active_Moving", false]};

// Captured native anchors stay immutable. The managed flag prevents the legacy controller's intermediate
// rectangles from being written every tick; only this final presentation is allowed to move managed controls.
_display setVariable ["ACME_txLayoutManaged", true];
_display setVariable ["ACME_txLayoutWriting", true];

private _ensure = {
    params ["_idc", "_class", "_text"];
    private _ctrl = _display displayCtrl _idc;
    if (isNull _ctrl) then {
        _ctrl = _display ctrlCreate [_class, _idc];
        if (_class != "ACME_TransfusionInlineDetails") then {_ctrl ctrlSetText _text;};
    };
    if (_class == "ACME_TransfusionCaption") then {_ctrl ctrlEnable false;};
    _ctrl
};
private _bagActions = [86170,"ACME_TransfusionActionButton","Bag Actions >"] call _ensure;
private _lineDetails = [86171,"ACME_TransfusionInlineDetails",""] call _ensure;
private _infActions = [86172,"ACME_TransfusionActionButton","Infusion Actions >"] call _ensure;
private _bagBackdrop = [86173,"ACME_TransfusionCaption",""] call _ensure;
private _infBackdrop = [86174,"ACME_TransfusionCaption",""] call _ensure;
private _infEmpty = [86176,"ACME_TransfusionCaption","No infusions at this access"] call _ensure;
private _preparedEmpty = [86177,"ACME_TransfusionCaption","No prepared infusions"] call _ensure;
private _fluidEmpty = [86178,"ACME_TransfusionCaption","No fluids at this access"] call _ensure;
private _piggyback = [86194,"ACME_TransfusionMenuRow","Piggyback Fluid"] call _ensure;
private _warmer = [86195,"ACME_TransfusionMenuRow","Add Fluid Warmer"] call _ensure;
private _warmerNotice = [86196,"ACME_TransfusionCaption","This is your only fluid warmer. Add it?"] call _ensure;
private _warmerYes = [86197,"ACME_TransfusionActionButton","Yes"] call _ensure;
private _warmerNo = [86198,"ACME_TransfusionActionButton","No"] call _ensure;
private _bloodType = [86199,"ACME_TransfusionCenteredCaption","Blood Type: ???"] call _ensure;
if ((_bloodType getVariable ["ACME_txFontH",0]) != safeZoneH) then {_bloodType ctrlSetFontHeight (safeZoneH * 0.014);_bloodType setVariable ["ACME_txFontH",safeZoneH];};
private _accessKind = [86210,"ACME_TransfusionAccessCaption",""] call _ensure;
private _accessIcon = [86211,"RscPictureKeepAspect",""] call _ensure;
private _spikeDropdown = [86212,"ACME_TransfusionActionButton","v"] call _ensure;
private _warming = [86213,"ACME_TransfusionCaption",""] call _ensure;
private _sourceIndex = (missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_Inventory",0]) max 0 min 2;
private _inventoryLabel = format ["Inventory (%1)",["Self","Patient","Vehicle"] select _sourceIndex];
private _inventoryTab = [86214,"ACME_TransfusionTabButton",_inventoryLabel] call _ensure;
[_inventoryTab,"text",_inventoryLabel] call ACME_fnc_transfusionUiSet;
_inventoryTab ctrlSetTooltip "Click to switch between Self and Patient inventory. Vehicle inventory is also available when occupied.";

if !(_display getVariable ["ACME_txLayoutHooks", false]) then {
    _display setVariable ["ACME_txLayoutHooks", true];
    _display setVariable ["ACME_txActionMenu", ""];
    _display setVariable ["ACME_txSpikeDropdown", false];
    {
        _x params ["_ctrl", "_menu", "_pane"];
        _ctrl setVariable ["ACME_txActionMenuName", _menu];
        _ctrl setVariable ["ACME_txPane", _pane];
        _ctrl ctrlAddEventHandler ["ButtonClick", {
            params ["_ctrl"];
            private _parent = ctrlParent _ctrl;
            uiNamespace setVariable ["ACME_lineWarmerConfirm",[]];
            private _menu = _ctrl getVariable ["ACME_txActionMenuName", ""];
            _parent setVariable ["ACME_txActivePane", _ctrl getVariable ["ACME_txPane", "transfusion"]];
            _parent setVariable ["ACME_txActionMenu", if ((_parent getVariable ["ACME_txActionMenu", ""]) == _menu) then {""} else {_menu}];
            [_parent] call ACME_fnc_layoutTransfusionMenu;
        }];
    } forEach [[_bagActions,"bag","transfusion"],[_infActions,"infusion","infusion"]];
    _inventoryTab ctrlAddEventHandler ["ButtonClick",{
        if (uiNamespace getVariable ["ACME_preparedListMode",false]) then {
            [false] call ACME_fnc_togglePreparedSets;
        } else {
            [true] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
            call ACME_fnc_updateTransfusionControls;
        };
    }];
    _piggyback ctrlAddEventHandler ["ButtonClick", { ["start"] call ACME_fnc_piggybackWorkflow; }];
    {
        _x params ["_button","_operation"];
        _button setVariable ["ACME_warmerOperation",_operation];
        _button ctrlAddEventHandler ["ButtonClick", {
            params ["_ctrl"];
            private _ctx = [_ctrl getVariable ["ACME_txPane","transfusion"]] call ACME_fnc_getSelectedActiveBagContext;
            if (_ctx isEqualTo []) exitWith {};
            private _physical = ((_ctx select 0) getVariable ["ACM_circulation_IV_Bags",createHashMap]) getOrDefault [_ctx select 1,[]];
            private _uid = (_physical param [_ctx select 2,[]]) param [8,""];
            [_ctrl getVariable ["ACME_warmerOperation","add"],_uid] call ACME_fnc_lineWarmerRequest;
            [ctrlParent _ctrl] call ACME_fnc_layoutTransfusionMenu;
        }];
    } forEach [[_warmer,"add"],[_warmerYes,"yes"],[_warmerNo,"no"]];
    _spikeDropdown ctrlAddEventHandler ["ButtonClick", {
        params ["_ctrl"];
        private _display = ctrlParent _ctrl;
        _display setVariable ["ACME_txSpikeDropdown",!(_display getVariable ["ACME_txSpikeDropdown",false])];
        [_display] call ACME_fnc_layoutTransfusionMenu;
    }];
    // Closing a local popover never replays the control action. Its config handler remains the single
    // treatment/move/remove entry point, including the native Move -> Place operation.
    {
        private _ctrl = _display displayCtrl _x;
        if (!isNull _ctrl) then {
            _ctrl ctrlAddEventHandler ["ButtonClick", {
                params ["_ctrl"];
                // Config action / ButtonClick ordering varies between native controls. Retain the hidden-list
                // selection context until both have run, then dismiss only the local presentation next frame.
                [{
                    params ["_parent"];
                    if (!isNull _parent) then {
                        _parent setVariable ["ACME_txActionMenu", ""];
                        [_parent] call ACME_fnc_layoutTransfusionMenu;
                    };
                    false
                },[ctrlParent _ctrl]] call CBA_fnc_execNextFrame;
                false
            }];
        };
    } forEach [86007,86146,86120,86147,86134,86132,86133];
    // (false: a close handler that answers true ends the event before the window's older handlers)
    _display displayAddEventHandler ["Unload",{uiNamespace setVariable ["ACME_lineWarmerConfirm",[]]; [ACE_player,"close"] call ACME_fnc_coolerPropCue; false}];
    // v1.4.1.2: Dismantle Set asks "Confirm?" first (fn_preparedDismantle). Any other button, tab or body part press in
    // the menu drops that question; picking another set does too (fn_updateTransfusionControls).
    {
        if ((ctrlType _x) in [1,11,16] && {ctrlIDC _x != 86142}) then {
            _x ctrlAddEventHandler ["ButtonClick",{(ctrlParent (_this select 0)) setVariable ["ACME_txDismantleArm",""]; false}];
        };
    } forEach (allControls _display);
    // Glass without baked images: the engine blurs the 3D scene behind the menu while it is open.
    [_display] call ACME_fnc_transfusionGlass;
    _display displayAddEventHandler ["KeyDown",{
        params ["_display","_key"];
        if (_key == 1) then {
            uiNamespace setVariable ["ACME_lineWarmerConfirm",[]];
            ["cancel"] call ACME_fnc_piggybackWorkflow;
        };
        // (B443: Escape canceling a bag build lives in the dialog's own key handler, which closes the menu.)
        false
    }];
    // B443: picking the flush saline for a pending Y set builds it at once. Only the medic's own click or key on
    // the bag list counts, never a selection the list makes for itself while it rebuilds. The time of that pick also
    // tells a cooler draw (fn_coolerDrawDone) whether the medic chose something else while the unit came out.
    // v1.4.1.2: picking a cooled unit from a carried cooler sets that cooler down open beside the medic (cosmetic).
    private _bagList = _display displayCtrl 86005;
    if (!isNull _bagList) then {
        _bagList ctrlAddEventHandler ["MouseButtonUp",{
            params ["_ctrl","_button"];
            if (_button == 0) then {uiNamespace setVariable ["ACME_txUserPickAt",diag_tickTime]; [{[ACE_player,"pick"] call ACME_fnc_coolerPropCue; call ACME_fnc_yAutoBuild;}] call CBA_fnc_execNextFrame;};
            false
        }];
        _bagList ctrlAddEventHandler ["KeyUp",{
            params ["_ctrl","_key"];
            if (_key in [28,156,200,208]) then {uiNamespace setVariable ["ACME_txUserPickAt",diag_tickTime]; [{[ACE_player,"pick"] call ACME_fnc_coolerPropCue; call ACME_fnc_yAutoBuild;}] call CBA_fnc_execNextFrame;};
            false
        }];
        _bagList ctrlAddEventHandler ["LBDblClick",{uiNamespace setVariable ["ACME_txUserPickAt",diag_tickTime]; [{[ACE_player,"pick"] call ACME_fnc_coolerPropCue; call ACME_fnc_yAutoBuild;}] call CBA_fnc_execNextFrame; false}];
    };
    // An unrelated treatment cancels intent only; the staged bag stays in provider custody.
    {
        private _ctrl = _display displayCtrl _x;
        if (!isNull _ctrl) then {_ctrl ctrlAddEventHandler ["ButtonClick",{
            uiNamespace setVariable ["ACME_lineWarmerConfirm",[]];
            ["cancel"] call ACME_fnc_piggybackWorkflow;
            // This observer must not override the button's native/config action.
            false
        }];};
    } forEach [86006,86007,86146,86120,86147,86134,86148,86132,86133,86149,86131,86142,86950,86951];
    // Returning from Inventory or the body map to a popover action restores its owning pane before
    // the native handler resolves selection. No treatment action is bound to these focus hooks.
    {
        _x params ["_ids", "_pane"];
        {
            private _ctrl = _display displayCtrl _x;
            if (!isNull _ctrl) then {
                _ctrl setVariable ["ACME_txPane", _pane];
                {
                    _ctrl ctrlAddEventHandler [_x, {
                        params ["_ctrl"];
                        (ctrlParent _ctrl) setVariable ["ACME_txActivePane", _ctrl getVariable ["ACME_txPane", "transfusion"]];
                    }];
                } forEach ["MouseEnter","MouseButtonDown","SetFocus"];
            };
        } forEach _ids;
    } forEach [[[86007,86146,86120,86147,86134,86148],"transfusion"],[[86132,86133,86149,86131],"infusion"]];
};

if !(_display getVariable ["ACME_txStylesReady", false]) then {
    _display setVariable ["ACME_txStylesReady", true];
    {
        private _ctrl = _display displayCtrl _x;
        if (!isNull _ctrl) then {
            _ctrl ctrlSetFont "RobotoCondensed";
            _ctrl ctrlSetFontHeight _fontH;
            _ctrl ctrlSetTextColor [1,1,1,1];
            _ctrl ctrlSetBackgroundColor [0,0,0,0];
        };
    } forEach [86006,86007,86146,86120,86147,86121,86122,86131,86132,86133,86134,86141,86142,86148,86149];
    {
        private _ctrl = _display displayCtrl _x;
        if (!isNull _ctrl) then {
            _ctrl ctrlSetFont "RobotoCondensed";
            _ctrl ctrlSetFontHeight (safeZoneH * 0.019);
            _ctrl ctrlSetBackgroundColor [0,0,0,0];
        };
    } forEach [86004,86005,86127,86129,86145];
};

// _place takes reference pixels (see the grid note above), never screen fractions.
private _place = {
    params ["_idc", "_x", "_y", "_w", "_h"];
    private _ctrl = _display displayCtrl _idc;
    if (!isNull _ctrl) then {
        [_ctrl,"position",[_uiX + _x * _ux,safeZoneY + _y * _uy,_w * _ux,_h * _uy]] call ACME_fnc_transfusionUiSet;
    };
};
// The entire BodyBackground rect, overlays, and exact-site hotspots are deliberately untouched. They share
// their existing KeepAspect square and letterboxing transform across every medical menu.
{
    _x call _place;
} forEach [
    [86002,672,800,576,32],
    [86199,672,136,576,24],
    [86210,736,840,448,24],
    [86211,696,840,32,24],
    [86213,248,480,392,24],
    [86160,240,168,408,24],
    [86161,1272,168,408,24],
    // The pause and action-menu header buttons are replaced by the buttons on each card; they stay parked and hidden.
    [86006,240,200,200,32],
    [86170,448,200,200,32],
    [86214,1272,200,200,32],
    [86144,1480,200,200,32],
    // Five 56 px fluid cards from the top of the column; six 40 px inventory cards under the tabs; 8 px gaps.
    [86004,240,200,408,312],
    [86005,1272,240,408,280],
    [86145,1272,240,408,280],
    [86128,240,576,408,24],
    [86130,1272,576,408,24],
    // Two 96 px infusion cards (four stacked text lines above the scale); five 32 px prepared cards; 8 px gaps.
    [86129,240,608,408,200],
    [86127,1272,608,408,192],
    [86172,448,808,200,32],
    [86121,1480,528,200,32],
    [86122,1272,808,408,32],
    [86171,240,856,408,112],
    [86176,248,616,392,24],
    [86177,1280,616,392,24],
    [86178,248,208,392,24],
    [86126,240,968,1440,24]
];
private _yButton = _display displayCtrl 86142;
private _preparedMode = uiNamespace getVariable ["ACME_preparedListMode", false];
private _showY = !_preparedMode && {_display getVariable ["ACME_txShowY",false]};
// B443: in Prepared IV sets the same control is Dismantle Set. v1.4.1.2: it sits in the action row, on the right, in red.
private _showDismantle = _preparedMode && {_display getVariable ["ACME_txShowY",false]};
[_yButton,"show",_showY || {_showDismantle}] call ACME_fnc_transfusionUiSet;
{
    _x params ["_tab","_selected"];
    // The rounded frame owns the fill; an opaque native rectangle covers its corners.
    _tab ctrlSetBackgroundColor [0,0,0,0];
    _tab setVariable ["ACME_txTabSelected",_selected];
    [_tab,"color",if (_selected) then {[1,1,1,1]} else {[0.75,0.75,0.75,1]}] call ACME_fnc_transfusionUiSet;
} forEach [[_inventoryTab,!_preparedMode],[_display displayCtrl 86144,_preparedMode]];
if (_preparedMode) then {
    if (_showDismantle) then {
        // Hang Set, Prep Infusion, Dismantle Set: 128 + 8 + 128 + 8 + 136 px across the 408 px column.
        [86141,1272,528,128,32] call _place;
        [86121,1408,528,128,32] call _place;
        [86142,1544,528,136,32] call _place;
    } else {
        [86141,1272,528,200,32] call _place;
        [86121,1480,528,200,32] call _place;
    };
    [_spikeDropdown,"show",false] call ACME_fnc_transfusionUiSet;
} else {
    if (_showY) then {
        // Blood defaults to the native Y-set action; the native Spike Bag path stays in its dropdown.
        [86142,1272,528,368,32] call _place;
        [86212,1648,528,32,32] call _place;
        [86141,1272,528,368,32] call _place;
        [_yButton,"show",!(_display getVariable ["ACME_txSpikeDropdown",false])] call ACME_fnc_transfusionUiSet;
        [_spikeDropdown,"show",true] call ACME_fnc_transfusionUiSet;
        [(_display displayCtrl 86141),"show",_display getVariable ["ACME_txSpikeDropdown",false]] call ACME_fnc_transfusionUiSet;
    } else {
        [86141,1272,528,408,32] call _place;
        [_spikeDropdown,"show",false] call ACME_fnc_transfusionUiSet;
    };
};
[(_display displayCtrl 86121),"show",_preparedMode] call ACME_fnc_transfusionUiSet;

private _menu = _display getVariable ["ACME_txActionMenu", ""];
if (_moveBusy) then {_menu = "bag"; _display setVariable ["ACME_txActionMenu",_menu];};
private _ctrlFluids = _display displayCtrl 86004;
private _ctrlInfusions = _display displayCtrl 86129;
private _ctrlPrepared = _display displayCtrl 86127;
private _patient = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target", objNull];
private _part = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart", ""];
private _iv = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV", true];
private _site = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite", -1];
private _valid = !isNull _patient && {[_patient,_part,_iv,_site] call ACME_fnc_transfusionAccessValid};
// The selected location belongs under the familiar body map; no repeated line-status header/footer.
{[(_display displayCtrl _x),"show",false] call ACME_fnc_transfusionUiSet;} forEach [86162,86163,86175];
private _knownType = [ACE_player,_patient] call ACME_fnc_knownBloodType;
[_bloodType,"text",format ["Blood Type: %1",_knownType]] call ACME_fnc_transfusionUiSet;
private _partIdx = ["head","body","leftarm","rightarm","leftleg","rightleg"] find toLowerANSI _part;
private _accessText = "";
private _iconClass = "";
private _pij = _part == "head" && {_site == 2} && {_iv};
if (!_valid && {_part == "head"}) then {
    [(_display displayCtrl 86002),"text","No IV / IO access selected"] call ACME_fnc_transfusionUiSet;
};
if (_valid && {_partIdx >= 0}) then {
    if (_pij) exitWith {
        private _line = [_patient] call ACME_fnc_pijLine;
        if (_line isEqualTo []) exitWith {};
        private _location = ["head",2,false,_line select 1] call ACME_fnc_skSiteName;
        [(_display displayCtrl 86002),"text",_location] call ACME_fnc_transfusionUiSet;
        _accessText = format ["%1G IV",_line select 2];
        _iconClass = format ["ACME_IV_%1g",_line select 2];
    };
    private _location = if (_part == "head") then {["Left EJ","Right EJ"] param [_site,"EJ"]} else {
        [_part] call ACM_core_fnc_getBodyPartString
    };
    [(_display displayCtrl 86002),"text",_location] call ACME_fnc_transfusionUiSet;
    if (_iv) then {
        private _type = ((_patient getVariable ["ACM_circulation_IV_Placement",[]]) param [_partIdx,[]]) param [_site,0];
        private _gauge = switch (_type) do {case 2:{14};case 5:{18};case 6:{20};default {16};};
        private _marks = _patient getVariable ["ACME_IV_Marks",[]];
        private _mi = _marks findIf {
            (_x param [4,""]) == "hub"
                && {(if ((_x param [0,""]) == "ej") then {"head"} else {_x param [0,""]}) == _part}
                && {([_x param [10,""]] call ACME_fnc_ivSiteIndex) == _site}
        };
        private _accessory = if (_mi >= 0) then {(_marks select _mi) param [15,[]]} else {[]};
        private _fieldGauge = _accessory param [5,0];
        _accessText = if (_fieldGauge > 0) then {format ["%1G field IV",_fieldGauge]} else {format ["%1G IV",_gauge]};
        if (_accessory param [0,false]) then {_accessText = _accessText + " + extension";};
        _iconClass = format ["ACME_IV_%1g",if (_fieldGauge > 0) then {_fieldGauge} else {_gauge}];
    } else {
        private _type = (_patient getVariable ["ACM_circulation_IO_Placement",[]]) param [_partIdx,0];
        _accessText = ["EZ-IO","FAST1 IO"] select (_type == 4);
        _iconClass = ["ACME_IO_EZ","ACME_IO_FAST"] select (_type == 4);
    };
};
[_accessKind,"text",_accessText] call ACME_fnc_transfusionUiSet;
[_accessKind,"show",_valid] call ACME_fnc_transfusionUiSet;
[_accessIcon,"text",getText (configFile >> "CfgWeapons" >> _iconClass >> "picture")] call ACME_fnc_transfusionUiSet;
[_accessIcon,"show",_valid] call ACME_fnc_transfusionUiSet;
if (_valid) then {
    // Center the combined native icon + short descriptor so the icon stays beside the actual text.
    private _textW = ((ctrlTextWidth _accessKind) max (_uiW * 0.032)) min (_uiW * 0.225);
    private _iconW = 24 * _ux;
    private _gap = 8 * _ux;
    private _startX = _uiX + _uiW * 0.5 - ((_textW + _iconW + _gap) / 2);
    [_accessIcon,"position",[_startX,safeZoneY + 840 * _uy,_iconW,24 * _uy]] call ACME_fnc_transfusionUiSet;
    [_accessKind,"position",[_startX + _iconW + _gap,safeZoneY + 840 * _uy,_textW,24 * _uy]] call ACME_fnc_transfusionUiSet;
};
[_lineDetails,"show",_valid] call ACME_fnc_transfusionUiSet;
[_bagActions,"enable",_moveBusy || {!isNull _ctrlFluids && {lbCurSel _ctrlFluids >= 0}}] call ACME_fnc_transfusionUiSet;
[_infActions,"enable",!isNull _ctrlInfusions && {lbCurSel _ctrlInfusions >= 0}] call ACME_fnc_transfusionUiSet;
// Empty sections keep their heading and a quiet nonselectable caption, rather than changing the menu layout.
{
    private _ctrl = _display displayCtrl _x;
    if (!isNull _ctrl) then {[_ctrl,"show",true] call ACME_fnc_transfusionUiSet;};
} forEach [86128,86129,86130,86127];
[_infEmpty,"show",_menu != "infusion" && {isNull _ctrlInfusions || {lbSize _ctrlInfusions == 0}}] call ACME_fnc_transfusionUiSet;
[_preparedEmpty,"show",isNull _ctrlPrepared || {lbSize _ctrlPrepared == 0}] call ACME_fnc_transfusionUiSet;
[_fluidEmpty,"show",_menu != "bag" && {isNull _ctrlFluids || {lbSize _ctrlFluids == 0}}] call ACME_fnc_transfusionUiSet;
{
    private _ctrl = _display displayCtrl _x;
    if (!isNull _ctrl) then {
        _ctrl ctrlSetFontHeight (safeZoneH * 0.021);
        _ctrl ctrlSetTextColor [1,1,1,1];
        _ctrl ctrlSetBackgroundColor [0,0,0,0];
    };
} forEach [86128,86130];

// Mirrored top actions and lower footer rows keep both sides on the same grid.
private _service = _display displayCtrl 86143;
if (!isNull _service && {ctrlShown _service}) then {
    [86143,240,528,408,32] call _place;
};

[_ctrlFluids,"show",_menu != "bag"] call ACME_fnc_transfusionUiSet;
[_ctrlInfusions,"show",_menu != "infusion"] call ACME_fnc_transfusionUiSet;
private _rate = _display displayCtrl 86126;
if (!isNull _rate) then {_rate ctrlSetFontHeight (safeZoneH * 0.017);};
[(_display displayCtrl 86163),"show",false] call ACME_fnc_transfusionUiSet;
[_bagActions,"text",if (_menu == "bag") then {"< Bag Actions"} else {"Bag Actions >"}] call ACME_fnc_transfusionUiSet;
[_infActions,"text",if (_menu == "infusion") then {"< Infusion Actions"} else {"Infusion Actions >"}] call ACME_fnc_transfusionUiSet;
_bagBackdrop ctrlSetBackgroundColor [0,0,0,0];
_infBackdrop ctrlSetBackgroundColor [0,0,0,0];
// Each action menu is a drawer under its own card (fn_transfusionMenuSlots): the card's width, two
// fluid pitches or one infusion pitch tall, and the cards after it move down. Actions are flat rows
// of 24 px, 16 px from the card above and from the bottom edge. Their labels start on the card's own
// text edge (72 px in), in two columns with a 16 px gutter and 16 px to the right edge.
[_bagBackdrop,"show",_menu == "bag"] call ACME_fnc_transfusionUiSet;
[_infBackdrop,"show",_menu == "infusion"] call ACME_fnc_transfusionUiSet;
private _cardLayout = _display getVariable ["ACME_txCardLayout",createHashMap];
private _menuRect = {
    params ["_idc","_span"];
    (_cardLayout getOrDefault [_idc,[]]) params [["_rect",[0,0,0,0]],["_capacity",1],["_rowH",0]];
    private _list = _display displayCtrl _idc;
    ([lbSize _list,_capacity,_display getVariable [format ["ACME_txCardOffset_%1",_idc],0],lbCurSel _list,_span] call ACME_fnc_transfusionMenuSlots)
        params ["","","_slot","_pitches"];
    private _pitch = _rowH + 8 * _uy;
    [_rect select 0,(_rect select 1) + _slot * _pitch + _rowH,_rect select 2,_pitches * _pitch]
};
// A closed menu keeps its last rectangle; nothing is measured or moved until it opens again.
private _bagRect = if (_menu == "bag") then {[86004,2] call _menuRect} else {ctrlPosition _bagBackdrop};
private _infRect = if (_menu == "infusion") then {[86129,1] call _menuRect} else {ctrlPosition _infBackdrop};
[_bagBackdrop,"position",_bagRect] call ACME_fnc_transfusionUiSet;
[_infBackdrop,"position",_infRect] call ACME_fnc_transfusionUiSet;
private _menuCell = {
    params ["_ctrl","_rect","_cell"];
    private _cellW = ((_rect select 2) - 104 * _ux) / 2;
    [_ctrl,"position",[(_rect select 0) + 72 * _ux + (_cell mod 2) * (_cellW + 16 * _ux),(_rect select 1) + 16 * _uy + (floor (_cell / 2)) * 24 * _uy,_cellW,24 * _uy]] call ACME_fnc_transfusionUiSet;
};
private _bagCtx = ["transfusion"] call ACME_fnc_getSelectedActiveBagContext;
private _canPiggyback = _valid && {!(_bagCtx isEqualTo [])}
    && {[_patient,_part,_iv,_site,_bagCtx param [3,""],false] call ACME_fnc_piggybackEligible};
[_piggyback,"enable",_canPiggyback] call ACME_fnc_transfusionUiSet;
private _warmerPane = if (_menu == "infusion") then {"infusion"} else {"transfusion"};
private _warmerCtx = [_warmerPane] call ACME_fnc_getSelectedActiveBagContext;
private _warmerUID = "";
if (_warmerCtx isNotEqualTo []) then {
    private _physical = (_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]) getOrDefault [_part,[]];
    _warmerUID = (_physical param [_warmerCtx select 2,[]]) param [8,""];
};
{_x setVariable ["ACME_txPane",_warmerPane];} forEach [_warmer,_warmerYes,_warmerNo];
([_patient,_part,_iv,_site,_warmerUID,ACE_player] call ACME_fnc_lineWarmerActionState)
    params ["_warmerShow","_warmerInstalled","_warmerAvailable","_lastWarmer","_confirmWarmer"];
_warmer setVariable ["ACME_warmerOperation",["add","remove"] select _warmerInstalled];
[_warmer,"text",["Add Fluid Warmer","Remove Fluid Warmer"] select _warmerInstalled] call ACME_fnc_transfusionUiSet;
[_warmer,"enable",_warmerInstalled || {_warmerAvailable > 0}] call ACME_fnc_transfusionUiSet;
{
    private _ctrl = _display displayCtrl _x;
    if (!isNull _ctrl) then {
        [_ctrl,_bagRect,_forEachIndex] call _menuCell;
        // The warmer confirmation needs the whole last row, which Piggyback otherwise shares.
        [_ctrl,"show",_menu == "bag" && {!(_confirmWarmer && {_x == 86194})}] call ACME_fnc_transfusionUiSet;
    };
} forEach [86007,86146,86147,86134,86148,86120,86194];
// The warmer is the last cell of whichever menu is open; its confirmation takes that cell's whole row.
private _warmerRect = [_bagRect,_infRect] select (_menu == "infusion");
private _warmerCell = [7,4] select (_menu == "infusion");
[_warmer,_warmerRect,_warmerCell] call _menuCell;
private _confirmX = (_warmerRect select 0) + 16 * _ux;
private _confirmY = (_warmerRect select 1) + 16 * _uy + (floor (_warmerCell / 2)) * 24 * _uy;
[_warmerNotice,"position",[_confirmX,_confirmY,248 * _ux,24 * _uy]] call ACME_fnc_transfusionUiSet;
[_warmerYes,"position",[_confirmX + 256 * _ux,_confirmY,56 * _ux,24 * _uy]] call ACME_fnc_transfusionUiSet;
[_warmerNo,"position",[_confirmX + 320 * _ux,_confirmY,56 * _ux,24 * _uy]] call ACME_fnc_transfusionUiSet;
[_warmer,"show",_menu in ["bag","infusion"] && {_warmerShow} && {!_confirmWarmer}] call ACME_fnc_transfusionUiSet;
{[_x,"show",_menu in ["bag","infusion"] && {_confirmWarmer}] call ACME_fnc_transfusionUiSet;} forEach [_warmerNotice,_warmerYes,_warmerNo];
[_warming,"show",_menu != "bag" && {ctrlText _warming != ""}] call ACME_fnc_transfusionUiSet;
{
    private _ctrl = _display displayCtrl _x;
    if (!isNull _ctrl) then {
        [_ctrl,_infRect,_forEachIndex] call _menuCell;
        [_ctrl,"show",_menu == "infusion"] call ACME_fnc_transfusionUiSet;
    };
} forEach [86131,86132,86133,86149];
// Pause/play and the action menus live on the cards now.
{[(_display displayCtrl _x),"show",false] call ACME_fnc_transfusionUiSet;} forEach [86006,86170,86172];
// Cuff meters are created by the existing pressure painter. Keep them attached to the final button rectangle
// and hidden together with their collapsed popover, without introducing another state refresh worker.
{
    _x params ["_buttonIDC","_barIDC"];
    private _button = _display displayCtrl _buttonIDC;
    private _bar = _display displayCtrl _barIDC;
    if (!isNull _button && {!isNull _bar}) then {
        private _pos = ctrlPosition _button;
        private _height = (4 * pixelH) max ((_pos select 3) * 0.12);
        [_bar,"position",[_pos select 0,(_pos select 1)+(_pos select 3)-_height,_pos select 2,_height]] call ACME_fnc_transfusionUiSet;
        [_bar,"show",ctrlShown _button] call ACME_fnc_transfusionUiSet;
    };
} forEach [[86148,86151],[86149,86152]];
[_display] call ACME_fnc_updateTransfusionLineDetails;
// Native action handlers stay on their original controls. Their nine-slice backgrounds live in ControlsBackground.
private _roundButtons = [86006,86007,86146,86120,86147,86121,86122,86131,86132,86133,86134,86141,86142,86143,86144,86148,86149,86170,86172,86194,86195,86197,86198,86212,86214];
{
    private _button = _display displayCtrl _x;
    private _frame = _display displayCtrl (86410 + _forEachIndex);
    if (!isNull _button) then {
        if !(_button getVariable ["ACME_txRoundedHooks",false]) then {
            _button setVariable ["ACME_txRoundedHooks",true];
            _button ctrlSetBackgroundColor [0,0,0,0];
            // The frame follows the pointer and focus at once, not at the next layout refresh.
            _button ctrlAddEventHandler ["MouseEnter",{[_this select 0,"ACME_txRoundHover",true] call ACME_fnc_transfusionButtonFrame;}];
            _button ctrlAddEventHandler ["MouseExit",{[_this select 0,"ACME_txRoundHover",false] call ACME_fnc_transfusionButtonFrame;}];
            _button ctrlAddEventHandler ["SetFocus",{[_this select 0,"ACME_txRoundFocus",true] call ACME_fnc_transfusionButtonFrame;}];
            _button ctrlAddEventHandler ["KillFocus",{[_this select 0,"ACME_txRoundFocus",false] call ACME_fnc_transfusionButtonFrame;}];
        };
        private _selectedFrame = (_button getVariable ["ACME_txTabSelected",false])
            || {_button getVariable ["ACME_txRoundHover",false]} || {_button getVariable ["ACME_txRoundFocus",false]};
        private _frameProfiles = if ((ctrlIDC _button) in [86144,86214]) then {["tab","tab_selected"]} else {["button","selected"]};
        private _tint = _button getVariable ["ACME_txSkinTint",[1,1,1,1]];
        if (ctrlIDC _button == 86142 && {ctrlEnabled _button} && {ctrlText _button == "Build Y Tubing"}) then {
            _tint = [[0.55,1,0.62,1],[0.18,1,0.29,1]] select ((floor (diag_tickTime / 0.75) mod 2) == 0);
        };
        // v1.4.1.2: Dismantle Set is red, and turns a strong red with a white label while it asks "Confirm?".
        if (ctrlIDC _button == 86142) then {
            private _armed = (_display getVariable ["ACME_txDismantleArm",""]) != "";
            if (_preparedMode) then {_tint = [[0.86,0.30,0.28,1],[1,0.10,0.08,1]] select _armed;};
            private _label = if (_preparedMode && {!_armed}) then {[1,0.62,0.6,1]} else {[1,1,1,1]};
            if ((_button getVariable ["ACME_txLabelShown",[]]) isNotEqualTo _label) then {
                _button setVariable ["ACME_txLabelShown",_label];
                _button ctrlSetTextColor _label;
            };
        };
        // Rows of a card's dropdown are flat: no box of their own, only a plain highlight under the
        // pointer, which reaches 8 px past the label on both sides.
        private _flatRow = (ctrlIDC _button) in [86007,86146,86147,86134,86148,86120,86194,86195,86131,86132,86133,86149];
        private _frameRect = ctrlPosition _button;
        private _frameProfile = _frameProfiles select _selectedFrame;
        if (_flatRow) then {
            _frameRect = [(_frameRect select 0) - 8 * _ux,_frameRect select 1,(_frameRect select 2) + 16 * _ux,_frameRect select 3];
            _frameProfile = "button";
        };
        [_frame,_frameRect,_frameProfile,0.007,ctrlShown _button && {_selectedFrame || {!_flatRow}},_tint] call ACME_fnc_transfusionRoundedFrame;
        _button setVariable ["ACME_txRoundPaint",[_frame,_frameRect,_frameProfiles,_flatRow,_tint]];
        private _enabled = ctrlEnabled _button;
        if ((_frame getVariable ["ACME_txButtonEnabled",-1]) isNotEqualTo _enabled) then {
            _frame setVariable ["ACME_txButtonEnabled",_enabled];
            _frame ctrlSetFade (if (_enabled) then {0} else {0.45});
            _frame ctrlCommit 0;
        };
        _frame ctrlEnable false;
        // B277 prepared chooser caption fits a narrow screen while retaining the familiar workflow text.
        // One label size for every action button and tab, the same one fn_updateTransfusionControls writes.
        private _fontHeight = safeZoneH * 0.017;
        if ((_button getVariable ["ACME_txFontH",0]) != _fontHeight) then {_button ctrlSetFontHeight _fontHeight;_button setVariable ["ACME_txFontH",_fontHeight];};
    };
} forEach _roundButtons;
// An open menu's drawer is painted with its card (fn_updateTransfusionCards); a closed one has none.
if (_menu != "bag") then {[(_display displayCtrl 86401),"show",false] call ACME_fnc_transfusionUiSet;};
if (_menu != "infusion") then {[(_display displayCtrl 86402),"show",false] call ACME_fnc_transfusionUiSet;};
[(_display displayCtrl 86403),ctrlPosition _lineDetails,"panel",0.007,_valid] call ACME_fnc_transfusionRoundedFrame;
{(_display displayCtrl _x) ctrlEnable false;} forEach [86400,86401,86402,86403];
// Dose/temperature information belongs to its card and the selected-line panel; the roller-clamp bottom stats are untouched.
{[(_display displayCtrl _x),"show",false] call ACME_fnc_transfusionUiSet;} forEach [86126,86213,86176,86177,86178];
[_display] call ACME_fnc_updateTransfusionCards;
[_display] call ACME_fnc_paintTransfusionYBracket;
_display setVariable ["ACME_txLayoutWriting", false];
