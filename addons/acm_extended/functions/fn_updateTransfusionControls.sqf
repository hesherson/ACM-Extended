private _display = findDisplay 86000;
if (isNull _display) exitWith {};

// while the roller clamp dialog, 86200, is open on top of the transfusion menu, do not rebuild the lists of the
// menu. churning the infusions sub-list, with lbclear, lbadd and lbSetCurSel, every frame behind the dialog was
// disrupting the live selection of the clamp, so "Adjust Infusion" could not change anything. the clamp dialog
// runs off its own stored context, ACME_RollerClamp_Context, and the menu refreshes the instant the dialog
// closes.
if (!isNull (findDisplay 86200)) exitWith {};
// the same applies to the narc box and syringe-draw dialog, 84000. when prep infusion opens it on top of the
// menu, churning the layout of the menu behind it, and racing ACM's control teardown and rebuild, is what left
// the menu scrambled after spike, prep and give. the menu refreshes cleanly the instant the draw dialog
// closes.
if (!isNull (findDisplay 84000)) exitWith {};

// UI never writes a remote patient's complete bag map. Ask the owner to repair empty slots
// from its current topology instead, at most once a second per open display.
private _yTarget = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target", objNull];
if (!isNull _yTarget && {count (_yTarget getVariable ["ACME_YLines", []]) > 0}
    && {diag_tickTime >= (_display getVariable ["ACME_ySlotsNextCheck", 0])}) then {
    _display setVariable ["ACME_ySlotsNextCheck", diag_tickTime + 1];
    private _bagsNow = _yTarget getVariable ["ACM_circulation_IV_Bags", createHashMap];
    private _needsSlots = ((_yTarget getVariable ["ACME_YLines", []]) findIf {
        private _bits = (toLowerANSI _x) splitString "#";
        if (count _bits != 3) exitWith {false};
        _bits params ["_part", "_ivText", "_siteText"];
        private _iv = _ivText == "true"; private _site = parseNumber _siteText;
        private _arr = _bagsNow getOrDefault [_part, []];
        !(["Blood","FreshBlood","ACME_Empty"] findIf {
            private _type = _x;
            (_arr findIf {(_x param [0, ""]) == _type && {(_x param [3,-1]) == _site} && {(_x param [4,true]) isEqualTo _iv}}) >= 0
        } >= 0) || {
            (["Saline","ACME_SalineY","ACME_EmptySaline"] findIf {
                private _type = _x;
                (_arr findIf {(_x param [0, ""]) == _type && {(_x param [3,-1]) == _site} && {(_x param [4,true]) isEqualTo _iv}}) >= 0
            }) < 0
        }
    }) >= 0;
    if (_needsSlots) then {[_yTarget, "yEnsureSlots", []] call ACME_fnc_ownerDispatch;};
};

// compatible-saline cue, shown only during the mid-y-line "Select Flush Saline" step, where a blood unit is
// pending its pairing. every valid ACM saline can be the clamped limb, so each saline row in the available-bags
// list is tinted a steady soft green, as an at-a-glance indicator of which bag to pick to flush
// or pair. outside that step, with nothing pending, the rows keep their default color. it is re-applied every
// pass, so it holds through rebuilds.
private _selectingSalineInventoryB274 = call ACME_fnc_transfusionFilterInventory;
private _piggybackPending = missionNamespace getVariable ["ACME_piggybackPending",[]];
private _selectingPiggyback = count _piggybackPending >= 6;
private _rl = _display displayCtrl 86005;
if (!isNull _rl) then {
    private _selectingSaline = (missionNamespace getVariable ["ACME_yPending", ""]) != ""
        && {(missionNamespace getVariable ["ACME_yPendingSaline", ""]) == ""};
    for "_r" from 0 to ((lbSize _rl) - 1) do {
        ((_rl lbData _r) splitString "|") params [["_rClass", ""], ["_rAction", ""]];
        if (_rClass != "" && {[_rClass, _rAction] call ACME_fnc_isSalineItem}) then {
            _rl lbSetColor [_r, if (_selectingSaline) then {[0.45,0.95,0.55,0.85]} else {if (_selectingPiggyback) then {[0.79,0.73,0.89,1]} else {[1,1,1,1]}}];
        };
    };
};

private _ctrlInject = _display displayCtrl 86120;
private _ctrlInfuse = _display displayCtrl 86147;
private _ctrlPrep = _display displayCtrl 86121;
private _ctrlGivePrep = _display displayCtrl 86122;
private _ctrlPreparedList = _display displayCtrl 86127;
private _ctrlActiveInfTitle = _display displayCtrl 86128;
private _ctrlActiveInfList = _display displayCtrl 86129;
private _ctrlPreparedTitle = _display displayCtrl 86130;
private _ctrlDrop = _display displayCtrl 86123;
private _ctrlRateDown = _display displayCtrl 86124;
private _ctrlRateUp = _display displayCtrl 86125;
private _ctrlRateText = _display displayCtrl 86126;
private _ctrlNativeStop = _display displayCtrl 86006;
private _ctrlAdjust = _display displayCtrl 86131;
private _ctrlInfMove = _display displayCtrl 86132;
private _ctrlInfRemove = _display displayCtrl 86133;
private _ctrlInfPressure = _display displayCtrl 86149;
private _ctrlLeftList = _display displayCtrl 86004;
private _ctrlRightList = _display displayCtrl 86005;
private _ctrlMove = _display displayCtrl 86007;
private _ctrlRemove = _display displayCtrl 86008;
private _ctrlPullBag = _display displayCtrl 86146;

call ACME_fnc_updateTransfusionAccessHotspots;

// the master gate for every bag and transfusion action button. an action that operates on a hung bag, which
// covers pull bag, hang bag, infuse, spike and add, y tubing, flush, prep, give, inject, the native move and
// remove, and iv sets, is only ever live when an actual bag row is selected in the transfusion list, 86004.
// with no bag row selected, every one of those buttons grays out, so nothing can fire against an empty or
// ambiguous selection. the infusion-specific controls, adjust infusion and the move and remove of the
// infusions list, are deliberately not gated on this, because they belong to the infusions sub-list and have
// their own selection.
private _ctrlTransfusionList = _display displayCtrl 86004;
private _bagRowSelected = (!isNull _ctrlTransfusionList) && {(lbCurSel _ctrlTransfusionList) >= 0};
private _lineContext = if (isNil "ACME_fnc_getSelectedIVLineContext") then {[]} else {call ACME_fnc_getSelectedIVLineContext};
private _selectedLineRow = if (!_bagRowSelected) then {[]} else {
    (missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags",[]]) param [_ctrlTransfusionList lbValue (lbCurSel _ctrlTransfusionList),[]]
};
private _isEmptyLineRow = (_selectedLineRow param [0, ""]) == "ACME_Line" || {(_selectedLineRow param [9,""]) find "yport:" == 0};

private _activeContext = [] call ACME_fnc_getSelectedActiveBagContext;
private _canActive = false;
private _hasInfusion = false;
private _rateText = "Select an infusion";

if ((uiNamespace getVariable ["ACME_infusion_LayoutDisplay", displayNull]) != _display) then {
    // a new menu instance. the entire custom layout, the spike, prep, give, prepared, infuse, flush and hang
    // positions, is computed from ACM's native move, remove, stop and list positions, captured here once.
    // the bug was that on a programmatic reopen, after spike, prep and give, the 0.05 s pfh could catch the dialog
    // mid-build, before ACM had created and positioned those native controls. we then cached empty base positions,
    // as [], so downstream the _moveBase isNotEqualTo [] test failed and the whole layout collapsed into scattered
    // fallback spots. that is the report that the menu gets completely messed up until you reopen it, and a manual
    // reopen caught a settled menu, so it worked.
    // the fix is not to lock in the bases until the native controls actually exist and are positioned. until then
    // layoutdisplay keeps pointing at the old display and we bail out below and retry next tick. it converges
    // within a frame or two once ACM finishes building the dialog.
    private _movePos = if (isNull _ctrlMove) then {[]} else {ctrlPosition _ctrlMove};
    private _ctrlsReady = !isNull _ctrlMove && {!isNull _ctrlRemove} && {!isNull _ctrlRightList}
        && {!isNull _ctrlNativeStop} && {!isNull _ctrlLeftList}
        && {(_movePos isNotEqualTo []) && {(_movePos select 2) > 0}};  // a real width means it is actually laid out.

    if (_ctrlsReady) then {
        uiNamespace setVariable ["ACME_infusion_LayoutDisplay", _display];
        uiNamespace setVariable ["ACME_infusion_BaseLeftListPos", ctrlPosition _ctrlLeftList];
        uiNamespace setVariable ["ACME_infusion_BaseRightListPos", ctrlPosition _ctrlRightList];
        uiNamespace setVariable ["ACME_infusion_BaseMovePos", ctrlPosition _ctrlMove];
        uiNamespace setVariable ["ACME_infusion_BaseRemovePos", ctrlPosition _ctrlRemove];
        uiNamespace setVariable ["ACME_infusion_BaseStopPos", ctrlPosition _ctrlNativeStop];
        uiNamespace setVariable ["ACME_infusion_PreparedListSignature", ""];
        uiNamespace setVariable ["ACME_infusion_ActiveInfusionListSignature", ""];

        // swap ACM's native remove button for our pull bag button. the native one rounds the returned volume and cannot
        // be safely reconfigured in config without collapsing the layout. the native position was just captured into
        // baseremovepos, and the layout anchors off that captured value, so hiding the live control here is safe.
        if (!isNull _ctrlRemove) then {
            private _rp = ctrlPosition _ctrlRemove;
            [_ctrlRemove,"show",false] call ACME_fnc_transfusionUiSet;
            [_ctrlRemove,"enable",false] call ACME_fnc_transfusionUiSet;
            if (!isNull _ctrlPullBag) then {
                [_ctrlPullBag,"position",_rp] call ACME_fnc_transfusionUiSet;

                [_ctrlPullBag,"show",true] call ACME_fnc_transfusionUiSet;
                [_ctrlPullBag,"enable",true] call ACME_fnc_transfusionUiSet;
            };
        };

        if (!isNull _ctrlLeftList) then {
            _ctrlLeftList ctrlAddEventHandler ["LBSelChanged", {
                params ["_ctrl", "_index"];
                if (_index >= 0 && {!((ctrlParent _ctrl) getVariable ["ACME_txRebuilding", false])}) then {
                    missionNamespace setVariable ["ACME_infusion_SelectedActiveInfusionSelectionIndex", -1];
                    missionNamespace setVariable ["ACME_infusion_SelectedActiveInfusionTrueIndex", -1];
                    private _inf = ctrlParent _ctrl displayCtrl 86129;
                    if (!isNull _inf) then {_inf lbSetCurSel -1;};
                    // remember the stable true index of the selected bag for pull bag. the infusions list clears the live selection
                    // of this list when it rebuilds, so lbCurSel is unreliable at click time and this is not. the -1 clears do not
                    // reach here, because they fail the _index >= 0 guard above.
                    private _sel = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags", []];
                    private _value = _ctrl lbValue _index;
                    missionNamespace setVariable ["ACME_pull_selTrueIndex", if (_value >= 0 && {_value < count _sel}) then {(_sel select _value) param [8, -1]} else {-1}];
                };
            }];
        };

        // the selection handler for the infusions list, 86129. without this the infusion selection was never recorded,
        // so it was silently dropped on every list rebuild, because the re-select pass below runs off these vars. that
        // grayed move and remove and made a dirty epi impossible to act on after any refresh or sub-menu round trip. it
        // records the stable true index of the selected bag, which survives ACM reordering the selection array, plus
        // its selection index, and points pull bag at the same bag, so move, remove and pull all target it.
        if (!isNull _ctrlActiveInfList) then {
            _ctrlActiveInfList ctrlAddEventHandler ["LBSelChanged", {
                params ["_ctrl", "_index"];
                if (_index >= 0 && {!((ctrlParent _ctrl) getVariable ["ACME_txRebuilding", false])}) then {
                    private _val = _ctrl lbValue _index;
                    private _sel = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags", []];
                    private _ti = if (_val >= 0 && {_val < count _sel}) then {(_sel select _val) param [8, -1]} else {-1};
                    missionNamespace setVariable ["ACME_infusion_SelectedActiveInfusionSelectionIndex", _val];
                    missionNamespace setVariable ["ACME_infusion_SelectedActiveInfusionTrueIndex", _ti];
                    (ctrlParent _ctrl) setVariable ["ACME_txInfusionUID",(_sel param [_val,[]]) param [9,""]];
                    missionNamespace setVariable ["ACME_pull_selTrueIndex", _ti];
                };
            }];
        };
    };
};

// Remember the list the medic is using. Moving to its action buttons keeps that pane.
if !(_display getVariable ["ACME_txPaneHooks", false]) then {
    _display setVariable ["ACME_txPaneHooks", true];
    _display setVariable ["ACME_txActivePane", "transfusion"];
    {
        _x params ["_idc", "_pane"];
        private _c = _display displayCtrl _idc;
        if (!isNull _c) then {
            _c setVariable ["ACME_txPane", _pane];
            {
                _c ctrlAddEventHandler [_x, {
                    params ["_c"];
                    (ctrlParent _c) setVariable ["ACME_txActivePane", _c getVariable ["ACME_txPane", "inventory"]];
                }];
            } forEach ["MouseEnter", "MouseButtonDown", "SetFocus"];
        };
    } forEach [[86004,"transfusion"],[86129,"infusion"],[86005,"inventory"],[86145,"prepared"],[86127,"prepared"]];
};

// if this is still a not-yet-captured new display, because the native controls were not ready above, skip the
// whole layout this frame at function scope. laying out against the now-invalid bases of the previous display
// is exactly what scrambled the menu. retry next tick, once ACM has finished building the reopened dialog.
if ((uiNamespace getVariable ["ACME_infusion_LayoutDisplay", displayNull]) != _display) exitWith {};

// B233: obsolete rate widgets stay hidden, but active buttons are not hidden and
// re-shown every tick. Their owning sections below decide visibility.

{
    if (!isNull _x) then { [_x,"show",false] call ACME_fnc_transfusionUiSet; };
} forEach [_ctrlDrop, _ctrlRateDown, _ctrlRateUp];

private _leftBase = +(uiNamespace getVariable ["ACME_infusion_BaseLeftListPos", []]);
private _rightBase = +(uiNamespace getVariable ["ACME_infusion_BaseRightListPos", []]);
private _moveBase = +(uiNamespace getVariable ["ACME_infusion_BaseMovePos", []]);
private _removeBase = +(uiNamespace getVariable ["ACME_infusion_BaseRemovePos", []]);
private _stopBase = +(uiNamespace getVariable ["ACME_infusion_BaseStopPos", []]);

// B116: the native Stop IV Transfusion row sat too close to the enlarged list beneath it. Move the stop row and
// the entire left-list stack down together, preserving the gap instead of letting the button cover the first line.
private _stopNudge = safeZoneH * 0.008;
if (_stopBase isNotEqualTo []) then {
    _stopBase set [1, (_stopBase select 1) + _stopNudge];
    if (!isNull _ctrlNativeStop) then {
        [_ctrlNativeStop,"position",_stopBase] call ACME_fnc_transfusionUiSet;

    };
};
if (_leftBase isNotEqualTo []) then {
    _leftBase set [1, (_leftBase select 1) + _stopNudge];
    _leftBase set [3, ((_leftBase select 3) - _stopNudge) max (safeZoneH * 0.20)];
};

private _uiW = safeZoneW min (safeZoneH * 1.7777778);
private _uiX = safeZoneX + ((safeZoneW - _uiW) / 2);

private _rightX = _uiX + (_uiW / 2) + (_uiW / 7.75);
private _rightY = safeZoneY + (safeZoneH / 2) - (safeZoneH / 6);
private _rightW = _uiW / 5.9;
private _rightH = safeZoneH * 0.62;

if (_rightBase isNotEqualTo []) then {
    _rightBase params ["_rx", "_ry", "_rw", "_rh"];
    _rightX = _rx;
    _rightY = _ry;
    _rightW = _rw;
    _rightH = _rh;
};

private _buttonW = _uiW / 12;
private _buttonH = safeZoneH / 40;
if (_stopBase isNotEqualTo []) then {
    _buttonW = _stopBase select 2;
    _buttonH = _stopBase select 3;
};
// match the size of ACM's native move and remove buttons, and the exact gap ACM uses between them, so the whole
// column reads as stock ACM.
private _btnGap = _buttonH * 0.28;
if (_moveBase isNotEqualTo []) then {
    _buttonW = _moveBase select 2;
    _buttonH = _moveBase select 3;
    if (_removeBase isNotEqualTo []) then {
        private _g = (_removeBase select 1) - ((_moveBase select 1) + (_moveBase select 3));
        if (_g > 0) then {_btnGap = _g};
    };
};
// Every transfusion button label uses one size; fn_layoutTransfusionMenu writes the same height.
private _fontH = safeZoneH * 0.017;

private _rowStep = _buttonH * 2;
private _buttonX = _rightX + ((_rightW - _buttonW) / 2);
// mirror the left column: the native fluids list on top, then the prepared-infusion block, the prep and give
// buttons, then the title and list, below it. this column was previously the reverse, with the infusion block
// on top and the fluids beneath, which did not match the left side where infusions sit at the bottom.
private _preparedTitleH = _buttonH * 0.85;
private _preparedH = _rowStep * 2;
private _gap = _buttonH * 0.25;
// the right column, top to bottom: the "Prepared IV sets" toggle button, then the available-bag list, then the
// spike and add button, which acts on the selected bag so it sits right under the list, then the
// prepared-infusion block of prep, give, title and list. a row is reserved for the spike button, so it is
// always visible.
private _spikeRowH = _buttonH;
private _infBlockH = (2 * _buttonH) + (2 * _btnGap) + _preparedTitleH + _preparedH + _spikeRowH + _gap;
// the prepared iv sets toggle sits in its own compact row at the very top of the column, and the fluids list
// starts below it. shifting the list down by _setsBtnH plus _gap, and shrinking it by the same, keeps _spikeY
// and the whole lower block exactly where they were, so only the list gives up a sliver of height for the
// button.
private _setsBtnH = _buttonH;
private _setsBtnY = _rightY;  // the toggle at the very top.
private _nativeListY = _rightY + _setsBtnH + _gap;  // fluids below the sets toggle.
private _nativeListH = (_rightH - _infBlockH - _gap - _setsBtnH - _gap) max _rowStep;
private _spikeY = _nativeListY + _nativeListH + _gap;  // the spike and add button under the list.
private _infBlockY = _spikeY + _spikeRowH + _gap;  // the prepared block below the spike button.
private _prepY = _infBlockY;
private _giveY = _prepY + _buttonH + _btnGap;
private _preparedTitleY = _giveY + _buttonH + _btnGap;
private _preparedY = _preparedTitleY + _preparedTitleH;

if (!isNull _ctrlRightList) then {
    [_ctrlRightList,"position",[_rightX, _nativeListY, _rightW, _nativeListH max _rowStep]] call ACME_fnc_transfusionUiSet;

};

// the "Prepared IV sets" toggle button, 86144, in its own row at the top of the column, and the prepared-sets
// overlay list, 86145. with the mode off, the overlay is hidden and the native fluids list, 86005, shows. with
// the mode on, the native list is hidden and the overlay is shown over the same rectangle, so ACM's own
// updatebaglist, which clears and rebuilds 86005 on a body-part, iv or inventory change, never touches our set
// rows. it is re-asserted every pass, so it holds through ACM's event-driven rebuilds.
private _preparedMode = uiNamespace getVariable ["ACME_preparedListMode", false];
private _targetPatient = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target", objNull];
private _cordPrep = _display getVariable ["ACME_cordPrep",false];
private _poleRows = if (_cordPrep || {_selectingPiggyback} || {isNull _targetPatient}) then {[]} else {[ACE_player,_targetPatient,_display] call ACME_fnc_ivStandRows};
private _returnedBlood = if (_cordPrep || {_selectingPiggyback}) then {[]} else {
    (ACE_player getVariable ["ACME_usedBags",[]]) select {(_x param [1,""]) in ["Blood","FreshBlood"] && {(_x param [2,0]) > 0}}
};
private _preparedSetCountB50 = {(_x param [8, ""]) != "propofol"} count (ACE_player getVariable ["ACME_preparedIVSets", []]);
private _ctrlSetsBtn = _display displayCtrl 86144;
if (!isNull _ctrlSetsBtn) then {
    [_ctrlSetsBtn,"position",[_rightX, _setsBtnY, _rightW, _setsBtnH]] call ACME_fnc_transfusionUiSet;
    _ctrlSetsBtn ctrlSetFontHeight _fontH;
    // The rounded frame owns the visible grey fill. Its native button face stays transparent.
    // The label advertises the provider's prepared inventory records.
    _ctrlSetsBtn ctrlSetText (format ["Prepared IV sets (%1)",_preparedSetCountB50 + count _poleRows + count _returnedBlood]);
    _ctrlSetsBtn ctrlSetFontHeight (safeZoneH * 0.017);
    _ctrlSetsBtn ctrlSetBackgroundColor [0,0,0,0];

    [_ctrlSetsBtn,"show",true] call ACME_fnc_transfusionUiSet;
    // Browsing provider custody never requires an active patient bag or access.
    [_ctrlSetsBtn,"enable",true] call ACME_fnc_transfusionUiSet;
};
private _ctrlSetsList = _display displayCtrl 86145;
if (!isNull _ctrlSetsList) then {
    [_ctrlSetsList,"position",[_rightX, _nativeListY, _rightW, _nativeListH max _rowStep]] call ACME_fnc_transfusionUiSet;

    [_ctrlSetsList,"show",_preparedMode] call ACME_fnc_transfusionUiSet;
};
if (!isNull _ctrlRightList) then { [_ctrlRightList,"show",(!_preparedMode)] call ACME_fnc_transfusionUiSet; };

// the spike and add button, 86141, and y tubing, 86142. for a blood bag, or while a y pairing is pending, the
// two share the row as spike and y tubing. otherwise spike takes the full width and y tubing is hidden. in
// prepared iv sets mode neither builds, because the inventory list is hidden, so the y button is always hidden
// and spike becomes the full-width "Hang Set". the labels and the enable state are set in the relabel section
// below.
private _selRow0 = if (!isNull _ctrlRightList) then { lbCurSel _ctrlRightList } else { -1 };
// The lifecycle owns these requests until their completion/cancellation callback.
// A wall-clock deadline can elapse while CBA's mission-clock callback is paused.
private _yOwnsIntent = {
    params ["_pending"];
    if !(_pending isEqualType [] && {count _pending == 2}
        && {(_pending select 0) isEqualType 0} && {(_pending select 0) >= 0}) exitWith {false};
    private _context = _pending select 1;
    _context isEqualType [] && {count _context == 15}
        && {(_context select 0) isEqualTo ACE_player}
        && {(_context select 6) isEqualTo (ACE_player getVariable ["ACME_equipmentKitEpoch",0])}
        && {(_context select 7) isEqualTo (ACE_player getVariable ["ACME_providerLocalityEpoch",0])}
};
private _yBuildingUi = [missionNamespace getVariable ["ACME_yBuildPending",[]]] call _yOwnsIntent;
private _yDrawingUi = [missionNamespace getVariable ["ACME_yCoolerDrawPending",[]]] call _yOwnsIntent;
private _yBusyUi = _yBuildingUi || {_yDrawingUi};
private _selCls0 = if (_selRow0 >= 0) then { ((_ctrlRightList lbData _selRow0) splitString "|") param [0, ""] } else { "" };
// the classname of the FBTK contains "blood", from fieldbloodtransfusionkit, and it is not a blood product for
// y-set building. it is a single collection bag handled natively. exclude it, so the "Spike Y tubing" button
// never shows for it.
private _selIsBlood0 = ((_selCls0 find "FieldBloodTransfusionKit") < 0) && {((toLowerANSI _selCls0) find "blood") >= 0};
// B443: in prepared iv sets mode the y button becomes "Dismantle Set", beside Hang Set.
private _dismantleMode = _preparedMode && {!(_display getVariable ["ACME_cordPrep",false])} && {!_selectingPiggyback};
private _showY0 = _dismantleMode || {!_preparedMode && {!_selectingPiggyback} && {_selIsBlood0 || {(missionNamespace getVariable ["ACME_yPending", ""]) != ""} || {_yBusyUi}}};
_display setVariable ["ACME_txShowY",_showY0];
private _ctrlSpikeBtn = _display displayCtrl 86141;
private _ctrlYBtn = _display displayCtrl 86142;
if (!isNull _ctrlSpikeBtn) then {
    if (_showY0 && {!isNull _ctrlYBtn}) then {
        private _halfW = (_rightW - _gap) / 2;
        [_ctrlSpikeBtn,"position",[_rightX, _spikeY, _halfW, _spikeRowH]] call ACME_fnc_transfusionUiSet;
        [_ctrlYBtn,"position",[_rightX + _halfW + _gap, _spikeY, _halfW, _spikeRowH]] call ACME_fnc_transfusionUiSet;
        _ctrlYBtn ctrlSetFontHeight _fontH;  [_ctrlYBtn,"show",true] call ACME_fnc_transfusionUiSet;
    } else {
        [_ctrlSpikeBtn,"position",[_rightX, _spikeY, _rightW, _spikeRowH]] call ACME_fnc_transfusionUiSet;
        if (!isNull _ctrlYBtn) then { [_ctrlYBtn,"show",false] call ACME_fnc_transfusionUiSet; };
    };
    _ctrlSpikeBtn ctrlSetFontHeight _fontH;

    [_ctrlSpikeBtn,"show",true] call ACME_fnc_transfusionUiSet;
};
private _ctrlSpikeNative = _display displayCtrl 86140;
if (!isNull _ctrlSpikeNative) then { [_ctrlSpikeNative,"show",false] call ACME_fnc_transfusionUiSet; };

{
    if (!isNull _x) then {_x ctrlSetFontHeight _fontH;};
} forEach [_ctrlInject, _ctrlPrep, _ctrlGivePrep, _ctrlNativeStop, _ctrlMove, _ctrlRemove, _ctrlPullBag];

// These two controls previously kept their larger config size while the rest of
// this column received the runtime font height above. Use that same height at
// every UI scale; both already inherit the native RobotoCondensed font.
{
    private _ctrl = _display displayCtrl _x;
    if (!isNull _ctrl) then {_ctrl ctrlSetFontHeight _fontH;};
} forEach [86134, 86148];

if (!isNull _ctrlPrep) then {
    [_ctrlPrep,"position",[_rightX, _prepY, _rightW, _buttonH]] call ACME_fnc_transfusionUiSet;

};

if (!isNull _ctrlGivePrep) then {
    [_ctrlGivePrep,"position",[_rightX, _giveY, _rightW, _buttonH]] call ACME_fnc_transfusionUiSet;

};

if (!isNull _ctrlPreparedTitle) then {
    [_ctrlPreparedTitle,"position",[_rightX, _preparedTitleY, _rightW, _preparedTitleH]] call ACME_fnc_transfusionUiSet;
    _ctrlPreparedTitle ctrlSetFontHeight (_preparedTitleH * 0.62);

    [_ctrlPreparedTitle,"show",true] call ACME_fnc_transfusionUiSet;
};

if (!isNull _ctrlPreparedList) then {
    [_ctrlPreparedList,"position",[_rightX, _preparedY, _rightW, _preparedH]] call ACME_fnc_transfusionUiSet;

};

// B227: line service first, then bag movement/removal. Original anchor geometry is immutable.
private _ctrlFlush = _display displayCtrl 86143;
// Prime and Flush share the single service control (86143).
private _ctrlHang = _display displayCtrl 86134;
private _flTarget = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull];
private _flPart = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart",""];
private _flIV = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV",true];
private _flSite = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",-1];
private _flLineKey = toLowerANSI format ["%1#%2#%3",_flPart,_flIV,_flSite];
private _flLineYd = !isNull _flTarget && {[_flTarget,_flPart,_flIV,_flSite] call ACME_fnc_isYLineAccess};
if (_moveBase isNotEqualTo [] && {_removeBase isNotEqualTo []}) then {
    _moveBase params ["_mx","_my","_mw","_mh"];
    private _pitch = ((_removeBase select 1) - _my) max (_mh * 1.15);
    private _stack = if (_flLineYd) then {[_ctrlFlush]} else {[]};
    _stack append [_ctrlMove,_ctrlPullBag,_ctrlInject,_ctrlInfuse,_ctrlHang,(_display displayCtrl 86148)];
    {
        if (!isNull _x) then {
            [_x,"position",[_mx,_my + _forEachIndex * _pitch,_mw,_mh]] call ACME_fnc_transfusionUiSet;
            _x ctrlSetFontHeight _fontH;
        };
    } forEach _stack;
};

if !(_activeContext isEqualTo []) then {
    _activeContext params ["_patient", "_bodyPart", "_bagIndex", "_type", "_accessType", "_bagAccessSite", "_bagIV", "_bloodType", "_volume", "_freshBloodID", "_remainingVolume"];
    _canActive = [_activeContext] call ACME_fnc_canMedicateBagContext;
    // Owner registration can accept its dedicated emulsion carrier, but its UI
    // must never offer the saline admixture workspace for that bottle.
    if (_type == "ACME_Propofol") then {_canActive = false;};
    private _entries = _patient getVariable ["ACME_infusion_BagMedications", []];
    // the same matcher the infusions sub-list uses, so the adjust readout and the list can never disagree about
    // whether this bag is infusing. the active bag context carries the selected access site and true index, so hand
    // the matcher a bag row in the shape it expects.
    private _acRow = [_type, _remainingVolume, _accessType, _bagAccessSite, _bagIV, _bloodType, _volume, _freshBloodID, _bagIndex];
    private _hit = [_patient, _bodyPart, _acRow, _entries] call ACME_fnc_bagInfusionEntry;
    if !(_hit isEqualTo []) then {
        (_hit select 0) params ["", "", "", "", "", "", "", "", "", "", "", "_medication", "_classIV", "_doseTotal", "_doseRemaining", "_pendingDose", "_lastPulse", "_rateMgPerSecond", "_lastTick", "_durationSeconds", ["_dropSet", ACME_infusion_defaultDropSet], ["_dropsPerMinute", 60], ["_clampPosition", -1]];
        _hasInfusion = true;
        if (_clampPosition < 0) then {_clampPosition = [_dropsPerMinute] call ACME_fnc_dropsToClampPosition};
        private _medName = localize (format ["STR_ACM_Circulation_Medication_%1", _medication]);
        if (_medName == "") then {_medName = _medication};
        _rateText = format ["%1 | %2", _medName, [_doseRemaining, _remainingVolume, _dropSet, _dropsPerMinute, _clampPosition] call ACME_fnc_formatRate];
    };
};

private _selection = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags", []];

private _selectedAccessValid = false;
if (!isNull _targetPatient) then {
    private _txBodyPart = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart", ""];
    private _txIV = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV", true];
    private _txSite = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite", -1];
    _selectedAccessValid = [_targetPatient,_txBodyPart,_txIV,_txSite] call ACME_fnc_transfusionAccessValid;
};
private _targetBodyPart = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart", ""];
private _entriesForTarget = if (isNull _targetPatient) then {[]} else {_targetPatient getVariable ["ACME_infusion_BagMedications", []]};
private _infusionSelectionIndexes = [];
private _infusionLabels = [];

// bag to drug-entry binding, through the one shared matcher, ACME_fnc_bagInfusionEntry. it must be one to one:
// an entry backs exactly one bag row and a row holds exactly one entry, so two identical carriers, one with a
// drug and one plain, never both claim the same entry. exact bindings, on identity, bagindex and access site,
// are taken first, so they get first refusal on their entry before any looser identity-only match can steal it,
// and each claimed entry is then consumed so nothing double-binds. using the same matcher the adjust readout
// uses is what guarantees the list and the adjust button can never disagree about whether a bag is
// infusing.
private _claimed = [];  // indices into _entriesForTarget that are already bound to a row.
private _rowEntry = [];  // per bag row: its bound entry, or [] if it is a plain carrier.
{ _rowEntry pushBack []; } forEach _selection;

// pass 1: exact matches first. the matcher returns an exact one when the bagindex and the site line up.
{
    private _selIndex = _forEachIndex;
    private _hit = [_targetPatient, _targetBodyPart, _x, _entriesForTarget, _claimed] call ACME_fnc_bagInfusionEntry;
    if !(_hit isEqualTo []) then {
        _hit params ["_entry", "_entryIdx"];
        _entry params ["", "", "_hEBagIndex", "", "_hEAccessSite"];
        _x params ["", "", "", ["_sAccessSite", -1], "", "", "", "", ["_sTrueIndex", -1]];
        // bind here only if this is the exact one, and leave identity-only rows for pass 2, so an exact owner elsewhere
        // gets first refusal on its entry.
        if ((_hEBagIndex == _sTrueIndex) && {_hEAccessSite == _sAccessSite}) then {
            _rowEntry set [_selIndex, _entry];
            _claimed pushBack _entryIdx;
        };
    };
} forEach _selection;

// pass 2: rows still unbound take any remaining identity match from what is left.
{
    private _selIndex = _forEachIndex;
    if ((_rowEntry select _selIndex) isEqualTo []) then {
        private _hit = [_targetPatient, _targetBodyPart, _x, _entriesForTarget, _claimed] call ACME_fnc_bagInfusionEntry;
        if !(_hit isEqualTo []) then {
            _hit params ["_entry", "_entryIdx"];
            _rowEntry set [_selIndex, _entry];
            _claimed pushBack _entryIdx;
        };
    };
} forEach _selection;

// build the sub-list rows from the now unambiguous bindings.
{
    private _selIndex = _forEachIndex;
    _x params ["_sType", "_sRemaining", "_sAccessType", "_sAccessSite", "_sIV", ["_sBloodType", -1], ["_sVolume", 0], ["_sFreshBloodID", -1], ["_sTrueIndex", -1]];
    private _bestEntry = _rowEntry select _selIndex;
    if !(_bestEntry isEqualTo []) then {
        _infusionSelectionIndexes pushBackUnique _selIndex;
        private _infusionName = [_bestEntry, _targetPatient getVariable ["ACME_infusion_BagMedications", []]] call ACME_fnc_formatInfusionLabel;
        // The physical bag, not the drug-entry snapshot, owns remaining mL.
        private _liveLabel = [_infusionName, _sRemaining] call ACME_fnc_fluidLabelVolume;
        _infusionLabels pushBack [_selIndex, _liveLabel, _sRemaining, _sType, _sBloodType, _sVolume, (_bestEntry param [11, ""]), _sTrueIndex];
    };
} forEach _selection;

private _hasActiveInfusions = !(_infusionSelectionIndexes isEqualTo []);
// active drug infusions get their own sub-list directly below the transfusion list, so each one can be selected
// and have its drip rate adjusted. the matching bag rows are moved out of the main list into that sub-list
// below, and non-infusion bags stay in the main list. this was briefly forced off in favor of an inline
// "(Infusing...)" tag on the bag row, and the separate adjustable section is the intended ux.

if (!isNull _ctrlLeftList) then {
    if (_leftBase isNotEqualTo []) then {
        _leftBase params ["_lx", "_ly", "_lw", "_lh"];
        if (_hasActiveInfusions) then {
            // B261: give Adjust Infusion its own row, not the bottom of the
            // regular-fluid list. Anchor it below the shortened main pane.
            private _titleH = _buttonH * 0.85;
            private _gap = _buttonH * 0.25;
            private _adjustGap = safeZoneH * 0.003;
            private _normalH = ((_lh * 0.55) - _buttonH - _adjustGap) max _rowStep;
            private _adjustY = _ly + _normalH + _gap;
            private _infTitleY = _adjustY + _buttonH + _adjustGap;
            private _infListY = _infTitleY + _titleH;
            private _infListH = ((_ly + _lh) - _infListY) max 0;
            [_ctrlLeftList,"position",[_lx, _ly, _lw, _normalH]] call ACME_fnc_transfusionUiSet;

            if (!isNull _ctrlActiveInfTitle) then {
                [_ctrlActiveInfTitle,"position",[_lx, _infTitleY, _lw, _titleH]] call ACME_fnc_transfusionUiSet;
                _ctrlActiveInfTitle ctrlSetFontHeight (_titleH * 0.62);

                [_ctrlActiveInfTitle,"show",true] call ACME_fnc_transfusionUiSet;
            };
            if (!isNull _ctrlActiveInfList) then {
                [_ctrlActiveInfList,"position",[_lx, _infListY, _lw, _infListH max _rowStep]] call ACME_fnc_transfusionUiSet;

                [_ctrlActiveInfList,"show",true] call ACME_fnc_transfusionUiSet;
            };
        } else {
            [_ctrlLeftList,"position",_leftBase] call ACME_fnc_transfusionUiSet;

            if (!isNull _ctrlActiveInfTitle) then {[_ctrlActiveInfTitle,"show",false] call ACME_fnc_transfusionUiSet;};
            if (!isNull _ctrlActiveInfList) then {[_ctrlActiveInfList,"show",false] call ACME_fnc_transfusionUiSet; _display setVariable ["ACME_txRebuilding", true];
            lbClear _ctrlActiveInfList;};
        };
    };

    if (_hasActiveInfusions) then {
        _display setVariable ["ACME_txRebuilding", true];
        for "_r" from ((lbSize _ctrlLeftList) - 1) to 0 step -1 do {
            if ((_ctrlLeftList lbValue _r) in _infusionSelectionIndexes) then {
                _ctrlLeftList lbDelete _r;
            };
        };
    };

};

if (!isNull _ctrlActiveInfList) then {
    if (_hasActiveInfusions) then {
        // B261: the rendered label contains live mL. Never include that
        // changing number in the structural list rebuild signature.
        // Only status/drug name, row identity, and bag metadata rebuild it.
        private _signature = str (_infusionLabels apply {
            private _name = _x select 1;
            private _cut = _name find " | ";
            if (_cut >= 0) then {_name = _name select [0, _cut];};
            [_x select 0, _name, _x select 3, _x select 4, _x select 5, _x select 6, _x select 7]
        });
        if ((uiNamespace getVariable ["ACME_infusion_ActiveInfusionListSignature", ""]) != _signature
            || {(lbSize _ctrlActiveInfList) != (count _infusionLabels)}) then {
            private _oldUID = _display getVariable ["ACME_txInfusionUID",""];
            _display setVariable ["ACME_txRebuilding", true];
            lbClear _ctrlActiveInfList;
            {
                _x params ["_selIdx", "_label", "_remaining", "_pType", "_pBloodType", "_pVolume", "_pMedication", ["_pTrueIndex", -1]];
                private _i = _ctrlActiveInfList lbAdd _label;
                _ctrlActiveInfList lbSetValue [_i, _selIdx];
                _ctrlActiveInfList lbSetTooltip [_i, format ["%1 · %2 mL physically remaining in bag", _label, round _remaining]];
                // the same bag artwork ACM uses in its own list, with the vial icon at the right.
                private _bagClass = [_pType, _pVolume, _pBloodType] call ACM_circulation_fnc_formatFluidBagName;
                private _bagPic = getText (configFile >> "CfgWeapons" >> _bagClass >> "picture");
                if (_bagPic != "") then {_ctrlActiveInfList lbSetPicture [_i, _bagPic];};
                if (_pMedication isEqualType "" && {_pMedication != ""}) then {
                    private _vialPic = getText (configFile >> "CfgWeapons" >> ([_pMedication] call ACME_fnc_vialClass) >> "picture");
                    if (_vialPic != "") then {_ctrlActiveInfList lbSetPictureRight [_i, _vialPic];};
                };
                // Only the same physical UID survives a rebuild. Native storage and selection indices may both shift.
                private _newUID = ((missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags",[]]) param [_selIdx,[]]) param [9,""];
                if (_oldUID != "" && {_newUID == _oldUID}) then {_ctrlActiveInfList lbSetCurSel _i;};
            } forEach _infusionLabels;
            uiNamespace setVariable ["ACME_infusion_ActiveInfusionListSignature", _signature];
        };
        // Volumes repaint at the existing menu tick rate. Never clear the
        // list, lose selection, or trigger LBSelChanged for a fluid decrement.
        {
            _x params ["_selIdx", "_label", "_remaining"];
            private _row = -1;
            for "_r" from 0 to ((lbSize _ctrlActiveInfList) - 1) do {
                if ((_ctrlActiveInfList lbValue _r) == _selIdx) exitWith {_row = _r;};
            };
            if (_row >= 0 && {(_ctrlActiveInfList lbText _row) isNotEqualTo _label}) then {
                _ctrlActiveInfList lbSetText [_row, _label];
                _ctrlActiveInfList lbSetTooltip [_row, format ["%1 · %2 mL physically remaining in bag", _label, round _remaining]];
            };
        } forEach _infusionLabels;
    } else {
        if ((lbSize _ctrlActiveInfList) > 0) then {
            _display setVariable ["ACME_txRebuilding", true];
            lbClear _ctrlActiveInfList;
        };
    };
};

private _canPrep = false;
if (_preparedMode) then {
    // B50: Prep Infusion is ONLY a Prepared IV sets action.  It is enabled only when the currently selected set is
    // a staged saline record and its physical bag/action pair also passes the saline classifier.  A blood, FWB,
    // PlasmaLyte, HTS, magnesium, mannitol, other premix or malformed set can never light this button.
    private _selSet = if (!isNull _ctrlSetsList) then {lbCurSel _ctrlSetsList} else {-1};
    private _selSetId = if (_selSet >= 0 && {!isNull _ctrlSetsList}) then {_ctrlSetsList lbData _selSet} else {""};
    if (_selSetId != "") then {
        private _pSets = ACE_player getVariable ["ACME_preparedIVSets", []];
        private _pIdx = _pSets findIf {(_x param [0, ""]) isEqualTo _selSetId};
        if (_pIdx >= 0) then {
            private _prepRec = _pSets select _pIdx;
            private _prepClass = _prepRec param [1, ""];
            private _prepAction = _prepRec param [2, ""];
            _canPrep = ((_prepRec param [8, "yset"]) isEqualTo "saline")
                && {[_prepClass, _prepAction] call ACME_fnc_isSalineItem};
        };
    };
};
// In loose-bag view _canPrep deliberately remains false, even if a saline set exists elsewhere in inventory.
// The medic must open Prepared IV sets and deliberately select the carrier that will receive the medication.

private _preparedEntries = ACE_player getVariable ["ACME_infusion_PreparedBags", []];
private _preparedCount = count _preparedEntries;
private _selectedPrepared = -1;

_display setVariable ["ACME_txRebuilding", false];

private _shownPrepared = [];
{
    private _entry = _x;
    private _canShow = true;
    if (_selectingPiggyback) then {
        private _carrier = getText (configFile >> "ace_medical_treatment" >> "IV" >> (_entry param [2,""]) >> "type");
        _canShow = [_targetPatient,_targetBodyPart,_flIV,_flSite,_carrier,true] call ACME_fnc_piggybackEligible;
        private _setId = _entry param [0,""];
        private _sets = ACE_player getVariable ["ACME_preparedIVSets",[]];
        private _at = _sets findIf {(_x param [0,""]) == _setId};
        private _set = if (_at >= 0) then {_sets select _at} else {[]};
        private _nominal = getNumber (configFile >> "ace_medical_treatment" >> "IV" >> (_entry param [2,""]) >> "volume");
        _canShow = _canShow && {_at >= 0} && {[_set,_entry,_carrier,_nominal] call ACME_fnc_piggybackPreparedValid};
    };
    if (_canShow) then {_shownPrepared pushBack [_entry,_forEachIndex];};
} forEach _preparedEntries;
if (!isNull _ctrlPreparedList) then {
    private _signature = str [_selectingPiggyback,_shownPrepared apply {[_x select 1,(_x select 0) param [0,""],(_x select 0) param [3,""],(_x select 0) param [4,0],(_x select 0) param [10,-1]]}];
    if ((uiNamespace getVariable ["ACME_infusion_PreparedListSignature", ""]) != _signature) then {
        private _oldSelected = missionNamespace getVariable ["ACME_infusion_SelectedPreparedIndex", -1];
        private _oldIdentity = _display getVariable ["ACME_txPreparedIdentity",[]];
        if (_oldIdentity isEqualTo [] && {_oldSelected >= 0}) then {_oldIdentity = ["prepared",(_preparedEntries param [_oldSelected,[]]) param [0,""]];};
        lbClear _ctrlPreparedList;
        if (_shownPrepared isEqualTo []) then {
            private _i = _ctrlPreparedList lbAdd "No prepared infusions";
            _ctrlPreparedList lbSetValue [_i,-1];
        } else {
            {
                _x params ["_entry","_index"];
                private _label = [_entry] call ACME_fnc_formatPreparedLabel;
                if (_selectingPiggyback) then {_label = _label + " [PiB]";};
                private _i = _ctrlPreparedList lbAdd _label;
                _ctrlPreparedList lbSetValue [_i,_index];
                _ctrlPreparedList lbSetTooltip [_i,_label];
                if (_selectingPiggyback) then {_ctrlPreparedList lbSetColor [_i,[0.79,0.73,0.89,1]];};
                if (["prepared",_entry param [0,""]] isEqualTo _oldIdentity) then {_ctrlPreparedList lbSetCurSel _i;};
            } forEach _shownPrepared;
            if (lbCurSel _ctrlPreparedList < 0 && {_oldIdentity isEqualTo []}) then {_ctrlPreparedList lbSetCurSel 0;};
        };
        uiNamespace setVariable ["ACME_infusion_PreparedListSignature",_signature];
    };
    private _row = lbCurSel _ctrlPreparedList;
    if (_row < 0) then {missionNamespace setVariable ["ACME_infusion_SelectedPreparedIndex",-1];};
    if (_row >= 0) then {
        _selectedPrepared = _ctrlPreparedList lbValue _row;
        if (_selectedPrepared >= 0) then {missionNamespace setVariable ["ACME_infusion_SelectedPreparedIndex",_selectedPrepared];};
    };
    [_ctrlPreparedList,"show",true] call ACME_fnc_transfusionUiSet;
};

if (!isNull _ctrlPrep) then {[_ctrlPrep,"enable",_canPrep] call ACME_fnc_transfusionUiSet;};
// pull bag operates on the selected hung bag. it must never resolve to an infusion, and it must gray out
// entirely when no bag row is selected in the transfusion list.
if (!isNull _ctrlPullBag) then {[_ctrlPullBag,"enable",(_selectedAccessValid && {_bagRowSelected} && {!_isEmptyLineRow})] call ACME_fnc_transfusionUiSet;};
private _preparedLineIsY = [
    missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target", objNull],
    missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart", ""],
    missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV", true],
    missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite", -1]
] call ACME_fnc_isYLineAccess;
// 86120 is the repurposed "Discard Y Tubing" button. it is live only when the selected access actually carries
// a y and a bag row is selected in the transfusion list.
if (!isNull _ctrlInject) then {[_ctrlInject,"enable",(_bagRowSelected && {_preparedLineIsY})] call ACME_fnc_transfusionUiSet;};
// 86147 is the restored infuse. it is live only when the selected hung bag can carry a medication, which the
// central gate, canMedicateBagContext, now restricts to a plain normal saline bag with fluid left at any
// volume, and only when a bag row is actually selected in the transfusion list.
if (!isNull _ctrlInfuse) then {[_ctrlInfuse,"enable",(_bagRowSelected && {_canActive})] call ACME_fnc_transfusionUiSet;};
if (!isNull _ctrlGivePrep) then {
    private _canGive = _selectedAccessValid && {(_selectedPrepared >= 0 && {_selectedPrepared < _preparedCount})} && {!_preparedLineIsY};
    [_ctrlGivePrep,"enable",_canGive] call ACME_fnc_transfusionUiSet;
    _ctrlGivePrep ctrlSetText (["Give Infusion","Add to Piggyback"] select _selectingPiggyback);
    // Bag temperature and topology carry color; the action stays neutral.
    _ctrlGivePrep ctrlSetTextColor [1,1,1,1];
};

if (!isNull _ctrlDrop) then {[_ctrlDrop,"show",false] call ACME_fnc_transfusionUiSet;};
if (!isNull _ctrlRateDown) then {[_ctrlRateDown,"show",false] call ACME_fnc_transfusionUiSet;};
if (!isNull _ctrlRateUp) then {[_ctrlRateUp,"show",false] call ACME_fnc_transfusionUiSet;};
if (!isNull _ctrlRateText) then {
    // attached flush to the bottom edge of ACM's transfusion window. on menubackground, x is szx plus szw/4, w is
    // szw/2, and the bottom is szy plus 0.75 times szh.
    private _winX = _uiX + (_uiW / 2) - (_uiW * 0.35);
    private _winW = _uiW * 0.70;
    private _winBottom = safeZoneY + (safeZoneH * 0.865);
    [_ctrlRateText,"position",[_winX, _winBottom, _winW, _buttonH * 1.25]] call ACME_fnc_transfusionUiSet;

    [_ctrlRateText,"show",_hasInfusion] call ACME_fnc_transfusionUiSet;
    _ctrlRateText ctrlSetText _rateText;
};

// ACM's native move must never relocate a medicated bag, because its move flow breaks the entry linkage. it is
// disabled whenever the native list selection is one of our infusions, unless ACM's move flow is
// mid-transaction, because the same button completes and continues sanctioned moves started from our own
// button.
if (!isNull _ctrlMove) then {
    private _nativeSelMedicated = _hasInfusion && {!isNull _ctrlLeftList} && {(lbCurSel _ctrlLeftList) >= 0};
    private _acmMoveBusy = (missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Move_Active", false]) || {missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Move_Active_Moving", false]};
    [_ctrlMove,"enable",(_acmMoveBusy || {_selectedAccessValid && {_bagRowSelected} && {!_isEmptyLineRow} && {!_nativeSelMedicated}})] call ACME_fnc_transfusionUiSet;
};

// infusions-specific move and remove. it is a vertical stack to the right of the infusions list, mirroring ACM's
// native move and remove column. the side offset and the gap are taken from ACM's own geometry, so it reads as
// stock.
private _infSelected = false;
private _infPaneShown = !isNull _ctrlActiveInfList && {ctrlShown _ctrlActiveInfList
    || {(_display getVariable ["ACME_txActionMenu", ""]) == "infusion"}
    || {((_display getVariable ["ACME_txCardLayout",createHashMap]) getOrDefault [86129,[]]) param [4,false]}};
if (_infPaneShown) then {
    _infSelected = (lbCurSel _ctrlActiveInfList) >= 0;
};
private _sideGap = _btnGap;
if (_moveBase isNotEqualTo [] && {_leftBase isNotEqualTo []}) then {
    private _g = (_moveBase select 0) - ((_leftBase select 0) + (_leftBase select 2));
    if (_g > 0) then {_sideGap = _g};
};
{
    _x params ["_ctrl", "_slot"];
    if (!isNull _ctrl) then {
        if (!isNull _ctrlActiveInfList) then {
            (ctrlPosition _ctrlActiveInfList) params ["_listX", "_listY", "_listW", "_listH"];
            [_ctrl,"position",[_listX + _listW + _sideGap, _listY + (_slot * (_buttonH + _btnGap)), _buttonW, _buttonH]] call ACME_fnc_transfusionUiSet;
            _ctrl ctrlSetFontHeight _fontH;

            [_ctrl,"show",_infPaneShown] call ACME_fnc_transfusionUiSet;
        } else {
            [_ctrl,"show",false] call ACME_fnc_transfusionUiSet;
        };
        [_ctrl,"enable",_infSelected] call ACME_fnc_transfusionUiSet;
    };
} forEach [[_ctrlInfMove, 0], [_ctrlInfRemove, 1], [_ctrlInfPressure, 2]];
private _pane = _display getVariable ["ACME_txActivePane", "transfusion"];
private _txCtx = ["transfusion"] call ACME_fnc_getSelectedActiveBagContext;
private _inCtx = ["infusion"] call ACME_fnc_getSelectedActiveBagContext;
private _txSelected = _pane == "transfusion" && {!(_txCtx isEqualTo [])};
if (_txSelected) then {
    private _physical = ((_targetPatient getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault [_txCtx select 1, []]) param [(_txCtx select 2) max 0, []];
    private _id = _physical param [8, ""];
    if (_id != "" && {((_targetPatient getVariable ["ACME_infusion_BagMedications", []]) findIf {(_x param [23, ""]) == _id}) >= 0}) then {_txSelected = false;};
};
if (!isNull _ctrlHang) then {
    [_ctrlHang,"enable",(_selectedAccessValid && {_txSelected} && {(_txCtx param [10, 0]) > 0.5} && {(_txCtx param [3, ""]) in ["Blood","FreshBlood","Saline","Plasma","PlasmaLyte"]} && {!(ACE_player getVariable ["ACME_hang2_Active", false])} && {isNull objectParent ACE_player})] call ACME_fnc_transfusionUiSet;
};
[(_display displayCtrl 86148),"enable",(_txSelected && {[_txCtx, false] call ACME_fnc_pressureInfuserCan})] call ACME_fnc_transfusionUiSet;
if (!isNull _ctrlInfPressure) then {
    [_ctrlInfPressure,"enable",(_pane == "infusion" && {[_inCtx, true] call ACME_fnc_pressureInfuserCan})] call ACME_fnc_transfusionUiSet;
};

// a dedicated entry point. "Adjust Infusion" sits directly above the infusions section, anchored to the live
// position of the section title so it tracks any resolution or aspect ratio. it is visible with the section and
// enabled on selection.
if (!isNull _ctrlAdjust) then {
    if (!isNull _ctrlActiveInfTitle) then {
        (ctrlPosition _ctrlActiveInfTitle) params ["_titleX", "_titleY", "_titleW", "_titleH"];
        [_ctrlAdjust,"position",[_titleX, _titleY - _buttonH - (safeZoneH * 0.003), _titleW, _buttonH]] call ACME_fnc_transfusionUiSet;

        [_ctrlAdjust,"show",(ctrlShown _ctrlActiveInfTitle)] call ACME_fnc_transfusionUiSet;
    } else {
        [_ctrlAdjust,"show",false] call ACME_fnc_transfusionUiSet;
    };
    [_ctrlAdjust,"enable",_hasInfusion] call ACME_fnc_transfusionUiSet;
};
// do not add a "ButtonClick" event handler to the native stop control, 86006. it already carries ACM's config
// action, call func(transfusionmenu_toggleivflow), and that function is a pure toggle: a flow above 0 goes to
// 0, and otherwise it goes to 1. a second identical handler made it fire twice per click, toggling off then
// back on, so stop appeared to do nothing. the config action alone is correct.

// spike bag. relabel the renamed add bag button by the spike state of the selected bag, and ungray prep infusion
// only once a bag is spiked. each physical bag must be spiked, which consumes one iv line, before a medic can
// hang it. the spike persists on the medic until the bag is used, meaning hung, or removed, meaning dropped,
// which the availability clamp below detects automatically.
private _ctrlSpike = _display displayCtrl 86141;
private _spiked = ACE_player getVariable ["ACME_spikedBags", createHashMap];
private _selClass = "";
if (!isNull _ctrlRightList) then {
    private _si = lbCurSel _ctrlRightList;
    if (_si >= 0) then { _selClass = ((_ctrlRightList lbData _si) splitString "|") param [0, ""]; };
};
// clamp the spiked count of the selected class to what is actually on hand, across the medic and the patient. a
// hung or dropped bag drops the count, so its spike clears. that is the until-used-or-removed rule, for
// free.
if (_selClass != "") then {
    private _avail = [ACE_player, _targetPatient, _selClass] call ACME_fnc_treatmentSupplyCount;
    if ((_spiked getOrDefault [_selClass, 0]) > _avail) then {
        _spiked set [_selClass, _avail];
        ACE_player setVariable ["ACME_spikedBags", _spiked, true];
    };
};
private _spikingActive = missionNamespace getVariable ["ACME_spikingActive", []];
private _isSpikingSel = (count _spikingActive > 0) && {(_spikingActive param [0, ""]) == _selClass};

// the blood and y-line state for the selected bag and the selected access line. the FBTK is excluded, see the
// show-gate note above, because it is a native single-bag collection kit and never a y-set blood product.
private _selIsFBTK = (_selClass find "FieldBloodTransfusionKit") >= 0;
private _selIsBlood = !_selIsFBTK && {((toLowerANSI _selClass) find "blood") >= 0};
private _yPending = missionNamespace getVariable ["ACME_yPending", ""];
// Built sets have their own prepared-set rows; native bag rows use the selected live line.
private _bpSel = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart", ""];
private _ivSel = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV", true];
private _siteSel = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite", -1];
private _lineKey = format ["%1#%2#%3", _bpSel, _ivSel, _siteSel];
private _yLines = if (isNull _targetPatient) then {[]} else {_targetPatient getVariable ["ACME_YLines", []]};
private _lineYd = (toLowerANSI _lineKey) in (_yLines apply {toLowerANSI _x});
private _lineDirty = if (isNull _targetPatient) then {false} else {(_targetPatient getVariable ["ACME_YLineDirty", createHashMap]) getOrDefault [toLower (format ["%1#%2#%3", _bpSel, _ivSel, _siteSel]), false]};
private _yReady = _lineYd;

// the state for the selected bag and access line.
private _normalSpiked = (_spiked getOrDefault [_selClass, 0]) >= 1;
private _yPrepped = _selIsBlood && {_lineYd};
private _yPendingThis = (_yPending != "") && {_yPending == _selClass};
// the action class of the selected available row. it is used to validate the saline on pick saline, for the
// graying.
private _selAction = "";
if (!isNull _ctrlRightList) then {
    private _si2 = lbCurSel _ctrlRightList;
    if (_si2 >= 0) then { _selAction = ((_ctrlRightList lbData _si2) splitString "|") param [1, ""]; };
};
private _selValidSaline = (_selClass != "") && {[_selClass, _selAction] call ACME_fnc_isSalineItem};

// is a unit actively running on the selected y line? this stops add bag looking clickable mid-transfusion.
private _yActiveBlood = false;
private _yLiveReserve = false;
if (!isNull _targetPatient && _lineYd) then {
    private _lineBags = (_targetPatient getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault [_bpSel, []];
    _yActiveBlood = (_lineBags findIf {
        ((_x param [3, -1]) isEqualTo _siteSel) && {(_x param [4, true]) isEqualTo _ivSel} &&
        {((_x param [0, ""]) in ["Blood", "FreshBlood"]) && {(_x param [1, 0]) > 0.01}}
    }) >= 0;
    // a live clamped saline reserve on this line. there is nothing to refill until flush line bleeds it.
    _yLiveReserve = (_lineBags findIf {
        ((_x param [3, -1]) isEqualTo _siteSel) && {(_x param [4, true]) isEqualTo _ivSel} &&
        {((_x param [0, ""]) in ["ACME_SalineY", "Saline"]) && {(_x param [1, 0]) > 0.5}}
    }) >= 0;
};

// spike bag, 86141. it reads "Spike Bag" and becomes "Add Bag" once spiked, whether normally or y-prepped. for
// blood this is the non-y path and is mutually exclusive with spike y tubing. on a y line it is grayed while a
// unit runs and grayed while the line needs flushing, and it goes live again once the line is empty and
// flushed, which refills the empty bag slot.
if (!isNull _ctrlSpike) then {
    if (_preparedMode) then {
        // prepared iv sets mode. the spike button hangs the selected stored set. it is enabled only when a real set row,
        // with non-empty lbdata, is selected in the overlay list.
        private _setSel = if (!isNull _ctrlSetsList) then { lbCurSel _ctrlSetsList } else { -1 };
        private _polePrep = _display getVariable ["ACME_polePrep",false];
        private _selectedId = if (_setSel >= 0) then {_ctrlSetsList lbData _setSel} else {""};
        private _destinationReady = switch (true) do {
            case (!_cordPrep): {_selectedAccessValid};
            case (_selectedId == ""): {false};
            case _polePrep: {
                (([_targetPatient,ACE_player,_display getVariable ["ACME_prepHook",-1]] call ACME_ivStand_availableSets) findIf {_x#0 == _selectedId}) >= 0
            };
            default {!isNull ([_targetPatient,ACE_player,_selectedId] call ACME_ivRigFreeClip)};
        };
        private _setOk = _destinationReady && {(_setSel >= 0)} && {!isNull _ctrlSetsList} && {(_ctrlSetsList lbData _setSel) != ""};
        if (_setOk && {(_ctrlSetsList lbData _setSel) find "returned:" == 0}) then {
            private _id = (_ctrlSetsList lbData _setSel) select [9];
            private _index = _returnedBlood findIf {(_x select 0) == _id};
            _setOk = _index >= 0 && {
                private _recipient = [_returnedBlood select _index] call ACME_fnc_usedBloodRecipient;
                _recipient isEqualTo [] || {(_recipient select 0) == ([_targetPatient] call ACME_fnc_bloodRecipientKey)}
            };
        };
        private _take = _setSel >= 0 && {((_ctrlSetsList lbData _setSel) find "pole:active:") == 0};
        if (_take) then {_setOk = true;};
        _ctrlSpike ctrlSetText (if (_cordPrep) then {["Stage on cord","Stage on pole"] select _polePrep} else {if (_take) then {"Take down set"} else {["Hang Set","Add to Piggyback"] select _selectingPiggyback}});
        [_ctrlSpike,"enable",_setOk] call ACME_fnc_transfusionUiSet;
    } else {
        // loose-bag mode. by default the spike button spikes the selected bag and stages it into the prepared iv sets.
        // there are exceptions. a blood unit selected while this access site already carries a y line reads "Add to Y
        // tubing", which is a direct refill onto the existing y line, and a saline on a y'd site reads "Add Bag", which
        // is a direct reserve refill. blood shows "Unit running" while one is up and needs a flush when the line is
        // dirty, and saline shows "Reserve set" while a live reserve is still hanging. it is grayed during a spike
        // beat.
        private _txt = if (_selClass == "ACME_Vial_Propofol") then {"Spike Bottle"} else {"Spike Bag"};
        private _en = (_selClass != "");
        if (_isSpikingSel) then {
            _txt = if (_selClass == "ACME_Vial_Propofol") then {"Spiking Bottle..."} else {"Spiking Bag..."};
            _en = false;
        } else {
            if (_selIsBlood && _lineYd) then {
                if (_yActiveBlood) then {
                    _txt = "Unit running";
                    _en = false;
                } else {
                    _txt = "Add to Y tubing";
                    _en = !_lineDirty;
                };
            } else {
                if (_selValidSaline && _lineYd) then {
                    // a saline on a y'd site refills the clamped saline reserve in place, as "Add Bag". it is grayed while a live
                    // reserve is still hanging, because flush line bleeds it first.
                    if (_yLiveReserve) then {
                        _txt = "Reserve set";
                        _en = false;
                    } else {
                        _txt = "Add Bag";
                        _en = true;
                    };
                } else {
                    _en = (_selClass != "") && {!(_selIsBlood && _yPendingThis)};
                };
            };
        };
        if (_selIsFBTK) then {
            _txt="Hang Bag";
            _en=_selectedAccessValid && {_ivSel} && {([_flTarget,_bpSel,true,_siteSel] call ACME_fnc_preparedAttachBlockReason)==""}
                && {(ACE_player getVariable ["ACME_fbtkPending",[]]) isEqualTo []};
        };
        if (_selIsFBTK && {!_ivSel}) then {
            _txt = "IV required";
            _en = false;
        };
        if (_selClass == "ACME_Vial_Propofol") then {
            _en = _en && {(count _spikingActive) == 0}
                && {([ACE_player,_targetPatient,"ACME_IVLine"] call ACME_fnc_treatmentSupplyCount) > 0};
            _ctrlSpike ctrlSetTooltip "Spike an unopened 50 mL propofol bottle with one IV line. It becomes a Prepared Infusion.";
        } else {
            _ctrlSpike ctrlSetTooltip "Spike the selected bag with an IV line, or refill its existing Y tubing.";
        };
        private _attachType = if ((_selAction find "FreshBloodBag_") == 0) then {"FreshBlood"} else {getText (configFile >> "ace_medical_treatment" >> "IV" >> _selAction >> "type")};
        if (_selAction == "usedbag") then {_attachType = _selClass;};
        if (_lineContext isNotEqualTo [] && {_attachType in ["Saline","PlasmaLyte","Plasma","Blood","FreshBlood"]} && {!_isSpikingSel}) then {
            _txt = "Attach Bag";
            _en = (ACE_player getVariable ["ACME_lineBagPending",[]]) isEqualTo [];
            if (!_en) then {_txt = "Attaching Bag...";};
            _ctrlSpike ctrlSetTooltip "Connect this bag to the selected installed IV line. No additional tubing is consumed.";
        };
        if (_selectingPiggyback) then {
            private _needsBranchLine = true;
            private _usedRow = if (isNull _ctrlRightList) then {-1} else {lbCurSel _ctrlRightList};
            if (_selAction == "usedbag" && {_usedRow >= 0}) then {
                private _usedId = (((_ctrlRightList lbData _usedRow) splitString "|") param [3,""]);
                private _used = (ACE_player getVariable ["ACME_usedBags",[]]) select {(_x param [0,""]) == _usedId};
                _needsBranchLine = count _used != 1 || {((_used select 0) param [9,""]) == "bagOnly"};
            };
            private _busy = count _spikingActive > 0;
            _txt = ["Connect Piggyback","Preparing Piggyback..."] select _busy;
            _en = !_busy && {_selectedAccessValid} && {_selClass != ""}
                && {[_targetPatient,_targetBodyPart,_flIV,_flSite,_attachType,false] call ACME_fnc_piggybackEligible}
                && {!_needsBranchLine || {([ACE_player,_targetPatient,"ACME_IVLine"] call ACME_fnc_treatmentSupplyCount) > 0}};
            _ctrlSpike ctrlSetTooltip "Connect this fluid as the secondary. An unopened or bag-only fluid uses one IV line. Medication is optional.";
        };
        if (_cordPrep && {_selIsFBTK}) then {_txt = "Requires patient"; _en = false;};
        _ctrlSpike ctrlSetText _txt;
        [_ctrlSpike,"enable",_en] call ACME_fnc_transfusionUiSet;
    };
};

// spike y tubing, 86142. it has three states while building a prepared set. with nothing pending it reads "Spike
// Y tubing", grayed unless an eligible blood unit and Y tubing are available. with blood pending and saline not, it
// reads "Select Flush Saline", grayed unless a proper ACM saline is selected. with both pending it reads "Build
// Y Tubing", which assembles and stores the set.
private _ctrlY = _display displayCtrl 86142;
private _yPendingSaline = missionNamespace getVariable ["ACME_yPendingSaline", ""];
private _yTubingCount = if (_selIsBlood || {_yPending != ""}) then {
    [ACE_player,_targetPatient,"ACME_YTubing"] call ACME_fnc_treatmentSupplyCount
} else {0};
private _dismantleY = (uiNamespace getVariable ["ACME_preparedListMode", false]) && {!(_display getVariable ["ACME_cordPrep",false])}
    && {count (missionNamespace getVariable ["ACME_piggybackPending", []]) < 6};
if (!isNull _ctrlY && {_dismantleY}) then {
    // Dismantle Set: only a set that has never been on a patient comes apart, returning every part.
    private _dSel = if (!isNull _ctrlSetsList) then {lbCurSel _ctrlSetsList} else {-1};
    private _dId = if (_dSel >= 0) then {_ctrlSetsList lbData _dSel} else {""};
    private _dSets = ACE_player getVariable ["ACME_preparedIVSets", []];
    private _dIdx = if (_dId == "") then {-1} else {_dSets findIf {(_x param [0, ""]) isEqualTo _dId}};
    private _dMeds = ACE_player getVariable ["ACME_infusion_PreparedBags", []];
    private _dMedIdx = if (_dIdx < 0) then {-1} else {_dMeds findIf {(_x param [0, ""]) isEqualTo _dId}};
    private _dOk = _dIdx >= 0 && {([_dSets select _dIdx, if (_dMedIdx >= 0) then {_dMeds select _dMedIdx} else {[]}] call ACME_fnc_preparedDismantleParts) isNotEqualTo []}
        && {(ACE_player getVariable ["ACME_preparedDismantlePending",""]) == "" || {diag_tickTime >= (ACE_player getVariable ["ACME_preparedDismantleUntil",1e10])}};
    // v1.4.1.2: an armed "Confirm?" belongs to one set. Another set, or one that can no longer come apart, drops it.
    private _dArm = _display getVariable ["ACME_txDismantleArm",""];
    if (_dArm != "" && {!_dOk || {_dArm != _dId}}) then {_dArm = ""; _display setVariable ["ACME_txDismantleArm",""];};
    _ctrlY ctrlSetText (["Dismantle Set","Confirm?"] select (_dArm != ""));
    [_ctrlY,"enable",_dOk] call ACME_fnc_transfusionUiSet;
};
if (!_dismantleY) then {_display setVariable ["ACME_txDismantleArm",""];};
if (!isNull _ctrlY && {!_dismantleY}) then {
    if (_yBuildingUi) then {
        _ctrlY ctrlSetText "Building...";
        [_ctrlY,"enable",false] call ACME_fnc_transfusionUiSet;
    } else {
        if (_yDrawingUi) then {
            _ctrlY ctrlSetText "Withdrawing blood...";
            [_ctrlY,"enable",false] call ACME_fnc_transfusionUiSet;
        } else {
            if (_yPending != "" && {_yPendingSaline != ""}) then {
                _ctrlY ctrlSetText "Build Y Tubing";
                [_ctrlY,"enable",true] call ACME_fnc_transfusionUiSet;
            } else {
                if (_yPending != "") then {
                    _ctrlY ctrlSetText "Select Flush Saline";
                    [_ctrlY,"enable",_selValidSaline] call ACME_fnc_transfusionUiSet;
                } else {
                    _ctrlY ctrlSetText "Spike Y tubing";
                    // Staging a new set is provider inventory work, independent of the selected
                    // patient access and any already-attached Y line or legacy class spike counter.
                    [_ctrlY,"enable",(_selIsBlood && {_yTubingCount > 0}
                        && {count _spikingActive == 0})] call ACME_fnc_transfusionUiSet;
                };
            };
        };
    };
};

[_display,_flTarget,_flPart,_flIV,_flSite,_flLineYd] call ACME_fnc_transfusionServicePaint;

// B275: physical identity owns role, current-flow and temperature presentation in both panes.
// Volume ticks and 1 Hz warming dots are in-place writes; never clear a selected list.
private _warmingReadout = [];
{
    private _list = _display displayCtrl _x;
    if (!isNull _list) then {
        for "_r" from 0 to ((lbSize _list) - 1) do {
            private _selIdx = _list lbValue _r;
            if (_selIdx >= 0 && {_selIdx < count _selection}) then {
                private _selectedRow = _selection select _selIdx;
                private _physicalBags = (_targetPatient getVariable ["ACM_circulation_IV_Bags",createHashMap]) getOrDefault [_targetBodyPart,[]];
                private _physical = _physicalBags param [_selectedRow param [8,-1],[]];
                if (_physical isNotEqualTo [] && {(_selectedRow param [9,_physical param [8,""]]) == (_physical param [8,""])}) then {
                    ([_targetPatient,_targetBodyPart,_physical,_list lbText _r] call ACME_fnc_transfusionBagPresentation)
                        params ["_label","_color","_thermal","_role","_flowing"];
                    if ((_list lbText _r) != _label) then {_list lbSetText [_r,_label];};
                    if ((_list lbColor _r) isNotEqualTo _color) then {_list lbSetColor [_r,_color];};
                    private _tooltip = format ["%1 · %2 mL remaining",_label,round (_physical param [1,0])];
                    if (_role != "") then {_tooltip = format ["Piggyback %1 · %2",_role,_tooltip];};
                    if (_thermal != "") then {_tooltip = _tooltip + " · " + _thermal;};
                    private _tipKey = format ["ACME_txTooltip_%1",_r];
                    if ((_list getVariable [_tipKey,""]) != _tooltip) then {
                        _list lbSetTooltip [_r,_tooltip];
                        _list setVariable [_tipKey,_tooltip];
                    };
                    if (_thermal != "" && {_flowing}) then {_warmingReadout pushBackUnique _thermal;};
                    private _type = _physical param [0,""];
                    if (_type in ["Saline","ACME_SalineY"]) then {_list lbSetPicture [_r,"\z\ace\addons\medical_treatment\ui\salineIV_ca.paa"];};
                };
            };
        };
    };
} forEach [86004,86129];
private _warmingCaption = _display displayCtrl 86213;
[_warmingCaption,"text",_warmingReadout joinString " · "] call ACME_fnc_transfusionUiSet;
[_warmingCaption,"color",[1,0.55,0.13,1]] call ACME_fnc_transfusionUiSet;

// cooler blood surfaced in the available-bags list on the right.
// units sitting in the blood cooler of the medic appear as selectable [cooled] rows, so they can be spiked and
// hung without a manual unload first, and spiking one pulls it from the cooler, in
// fn_transfusionspikeoradd. ACM rebuilds this list only on inventory and target events, so we keep our rows in
// sync and touch the list only when they differ. that means no per-frame churn, and ACM's own rows and their
// selection are never altered.
// lbdata is ACM's own "class|fluidData" plus a trailing "|COOLER" marker. ACM's params read the first two fields
// only, so addbag still works, and our code keys on the marker. fresh-blood units carry per-unit ids that ACM
// lists dynamically and are not surfaced here, so those still need a manual unload.
private _ownInventory = (missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_Inventory", 0]) == 0;
private _coolerScanDue = diag_tickTime >= (_display getVariable ["ACME_txCoolerNextScan", 0]);
if (!isNull _ctrlRightList
    && {_coolerScanDue}
    && {missionNamespace getVariable ["ACME_coolerAutoUse", true]}
    && {!isNil "ACM_circulation_Fluids_Array"}) then {
    // Carried/nearby cooler contents are not a frame-time signal. nearestObjects plus inventory scans were being
    // repeated by the UI refresher; cache that discovery cadence independently from button/list repaint cadence.
    _display setVariable ["ACME_txCoolerNextScan", diag_tickTime + 0.75];
    private _want = createHashMap;
    private _rows=if (_ownInventory && {!_selectingSalineInventoryB274} && {!_selectingPiggyback}) then {[ACE_player] call ACME_fnc_coolerRows} else {[]};
    {
        private _state=[_x select 1] call ACME_fnc_coolerAdvance;
        {
            _x params ["_bc","_warm"];
            if (_bc find "ACME_BloodBag_"==0 && {!((["spoil"] call ACME_fnc_bloodTiming)) || {_warm<([_bc] call ACME_fnc_bloodWarmLimit)}}) then {_want set [_bc,(_want getOrDefault [_bc,0])+1];};
        } forEach (_state select 2);
    } forEach _rows;

    // also count blood inside any cooler box within reach, about 6 m. a box you are dragging rides just in front of
    // you, one set down by a casualty is a step away, and one in your vehicle is a couple of meters off. so a
    // nearby open box feeds the transfusion menu exactly like carrying a cooler does, and spiking pulls from it in
    // fn_transfusionspikeoradd.
    {
        private _bx = _x;
        if (_bx getVariable ["ACME_coolerRetired",false]) then {continue;};
        {
            if ((_x find "ACME_BloodBag_") == 0) then { _want set [_x, (_want getOrDefault [_x, 0]) + 1]; };
        } forEach (itemCargo _bx);
    } forEach (if (_ownInventory && {!_selectingSalineInventoryB274} && {!_selectingPiggyback}) then {nearestObjects [ACE_player, ["ACME_BloodCoolerBox_CSWB1U", "ACME_BloodCoolerBox_CSWB2U", "ACME_BloodCoolerBox_CSWB4U"], 4.5]} else {[]});

    // a signature of class and count, so we rebuild on a cooler-content change. the row-count check catches an ACM
    // list rebuild that wiped our rows. fn_transfusionspikeoradd sets the sig to "__force__" after a pull to force
    // this.
    private _wantKeys = keys _want; _wantKeys sort true;
    private _wantSig = "";
    { _wantSig = _wantSig + format ["%1:%2;", _x, _want get _x]; } forEach _wantKeys;
    private _ourRows = [];
    for "_r" from 0 to ((lbSize _ctrlRightList) - 1) do {
        if ((((_ctrlRightList lbData _r) splitString "|") param [2, ""]) == "COOLER") then { _ourRows pushBack _r; };
    };
    private _lastSig = uiNamespace getVariable ["ACME_coolerRowSig", ""];

    if (_wantSig != _lastSig || {(count _ourRows) != (count _wantKeys)}) then {
        for "_i" from ((count _ourRows) - 1) to 0 step -1 do { _ctrlRightList lbDelete (_ourRows select _i); };
        {
            private _bc = _x;
            private _fi = ACM_circulation_Fluids_Array find _bc;
            if (_fi >= 0) then {
                private _data = ACM_circulation_Fluids_Array_Data select _fi;
                private _cfg = configFile >> "CfgWeapons" >> _bc;
                private _nm = [getText (_cfg >> "displayName"), getText (_cfg >> "shortName")] select (isText (_cfg >> "shortName"));
                private _row = _ctrlRightList lbAdd (_nm + " [Cooled]");
                _ctrlRightList lbSetData [_row, format ["%1|%2|COOLER", _bc, _data]];
                _ctrlRightList lbSetPicture [_row, getText (_cfg >> "picture")];
                _ctrlRightList lbSetColor [_row, [0.45, 0.72, 1, 1]];  // light blue, matching the [cooled] active rows.
                _ctrlRightList lbSetTooltip [_row, format ["In cooler: %1", _want get _bc]];
            };
        } forEach _wantKeys;
        uiNamespace setVariable ["ACME_coolerRowSig", _wantSig];
    };
};

// used bags surfaced in the available list, 86005.
// a bag pulled off a y leg, in fn_transfusionpullbag, is parked in ACME_usedBags on the medic with its exact
// remaining volume. each one is surfaced here as a distinct orange "[Used]" row showing the remaining ml, so a
// partially spent bag can be re-hung later, because fn_transfusionspikeoradd reads the |USED marker and the id.
// it is signature-driven, so it rebuilds only when the used set changes, and the row-count check re-adds our
// rows after an ACM list rebuild wipes them.
if (!isNull _ctrlRightList) then {
    private _usedBags = if (_ownInventory) then {ACE_player getVariable ["ACME_usedBags", []]} else {[]};
    if (_selectingSalineInventoryB274) then {
        _usedBags = _usedBags select {(_x param [1, ""]) in ["Saline", "ACME_SalineY"]};
    };
    if (_selectingPiggyback) then {
        _usedBags = _usedBags select {[_targetPatient,_targetBodyPart,_flIV,_flSite,_x param [1,""],false] call ACME_fnc_piggybackEligible};
    };
    private _usedSig = "";
    { _usedSig = _usedSig + format ["%1:%2:%3;", (_x param [0, ""]), round (_x param [2, 0]),[_x,"used","expired"] call ACME_fnc_bloodUseRow]; } forEach _usedBags;
    private _ourUsedRows = [];
    for "_r" from 0 to ((lbSize _ctrlRightList) - 1) do {
        if ((((_ctrlRightList lbData _r) splitString "|") param [2, ""]) == "USED") then { _ourUsedRows pushBack _r; };
    };
    private _lastUsedSig = uiNamespace getVariable ["ACME_usedRowSig", ""];
    if (_usedSig != _lastUsedSig || {(count _ourUsedRows) != (count _usedBags)}) then {
        for "_i" from ((count _ourUsedRows) - 1) to 0 step -1 do { _ctrlRightList lbDelete (_ourUsedRows select _i); };
        {
            _x params [["_id", ""], ["_type", ""], ["_remVol", 0], ["_accessType", 0], ["_bloodType", -1], ["_origVol", 1000], ["_name", ""]];
            private _expired=[_x,"used","expired"] call ACME_fnc_bloodUseRow;
            private _row = _ctrlRightList lbAdd (format ["%1 %2 mL %3", _name, round _remVol,["[Used]","[SPOILED]"] select _expired]);
            if (_type in ["Blood","FreshBlood"]) then {
                private _class = [_type,_origVol,_bloodType] call ACM_circulation_fnc_formatFluidBagName;
                private _picture = getText (configFile >> "CfgWeapons" >> _class >> "picture");
                if (_picture == "") then {_picture = getText (configFile >> "CfgWeapons" >> "ACE_bloodIV" >> "picture");};
                _ctrlRightList lbSetPicture [_row,_picture];
                private _recipient = [_x] call ACME_fnc_usedBloodRecipient;
                if (_recipient isNotEqualTo []) then {_ctrlRightList lbSetText [_row,(_ctrlRightList lbText _row) + " | " + (_recipient select 1)];};
            };
            _ctrlRightList lbSetData [_row, format ["%1|usedbag|USED|%2", _type, _id]];
            _ctrlRightList lbSetColor [_row, if (_selectingPiggyback) then {[0.79,0.73,0.89,1]} else {[1,1,1,1]}];  // Purple identifies an eligible piggyback candidate; ordinary used stock stays neutral.
            private _tooltip=if (_expired) then {"Expired blood. Retained for disposal. Cannot be transfused."} else {format ["Used bag: %1 mL remaining of %2 mL. Hang to re-use.", round _remVol, round _origVol]};
            _ctrlRightList lbSetTooltip [_row,_tooltip];
        } forEach _usedBags;
        uiNamespace setVariable ["ACME_usedRowSig", _usedSig];
    };
};

// prepared iv sets surfaced in the overlay list, 86145.
// the rows show the label of each stored set, and lbdata carries the set id, read by hang set in
// fn_transfusionspikeoradd into fn_hangpreparedset. sets tied to a different casualty are hidden, because a set
// pulled off one patient can only go back on that patient, and untied sets, which is every freshly built set,
// show for everyone. it is signature-driven, so it rebuilds only when the shown set list changes, and
// fn_togglepreparedsets, build and hang set the sig to "__force__" to force it.
if (!isNull _ctrlSetsList) then {
    private _sets = ACE_player getVariable ["ACME_preparedIVSets", []];
    private _tgtNet = if (isNull _targetPatient) then { "" } else { netId _targetPatient };
    private _shown = [];
    {
        private _tied = _x param [5, ""];
        // Bottle infusions have paired custody records but belong exclusively
        // to Prepared Infusions, never the plain prepared-fluid overlay.
        private _canShow = (_x param [8,""]) != "propofol" && {_tied == "" || {_tied == _tgtNet} || {_tied == ([_targetPatient] call ACME_fnc_bloodRecipientKey)}};
        if (_canShow && {_selectingPiggyback}) then {
            private _candidateAction = _x param [2, ""];
            private _candidateType = if ((_candidateAction find "FreshBloodBag_") == 0) then {"FreshBlood"} else {getText (configFile >> "ace_medical_treatment" >> "IV" >> _candidateAction >> "type")};
            _canShow = !((_x param [8,"yset"]) in ["yset","propofol","bagOnly"])
                && {[_targetPatient,_targetBodyPart,_flIV,_flSite,_candidateType,false] call ACME_fnc_piggybackEligible};
        };
        if (_canShow) then {
            private _label = _x param [6,""];
            if ([_x,"prepared","expired"] call ACME_fnc_bloodUseRow) then {_label=_label+" [SPOILED]";};
            if (_selectingPiggyback) then {_label = _label + " [PiB]";};
            private _pics = ([_x] call ACME_fnc_ivPreparedContents) apply {_x select 2};
            _shown pushBack [_x param [0,""],_label,false,_pics param [0,""],_pics param [1,""]];
        };
    } forEach _sets;
    {
        _x params ["_id","_type","_remaining","","_bloodType","_capacity","_name"];
        private _group = if (_bloodType in [0,1,2,3,4,5,6,7]) then {[_bloodType,1] call ACM_circulation_fnc_convertBloodType} else {"Unknown type"};
        private _label = format ["%1 (%2) | %3 / %4 mL",_name,_group,round _remaining,_capacity];
        if ([_x,"used","expired"] call ACME_fnc_bloodUseRow) then {_label = _label + " [SPOILED]";};
        private _recipient = [_x] call ACME_fnc_usedBloodRecipient;
        if (_recipient isNotEqualTo []) then {_label = _label + " · " + (_recipient select 1);};
        private _class = [_type,_capacity,_bloodType] call ACM_circulation_fnc_formatFluidBagName;
        private _picture = getText (configFile >> "CfgWeapons" >> _class >> "picture");
        if (_picture == "") then {_picture = getText (configFile >> "CfgWeapons" >> "ACE_bloodIV" >> "picture");};
        _shown pushBack ["returned:" + _id,_label,false,_picture];
    } forEach _returnedBlood;
    {
        private _pics = _x param [8,[]];
        _shown pushBack [_x select 0,_x select 1,true,_pics param [0,""],_pics param [1,""]];
    } forEach _poleRows;
    private _wantSig = str _shown;
    // rebuild on a signature change, or when the displayed row count does not match what should show. the row-count
    // fallback, the same guard the cooler and used-bag rows use, catches the intermittent case where sets do not
    // appear until you leave and re-enter the prepared list. if a rebuild was ever missed, the next pass reconciles
    // it instead of waiting for a mode toggle to force the signature.
    private _wantRows = (count _shown) max 1;  // an empty set list still shows the one "No prepared IV sets" row.
    if (_wantSig != (uiNamespace getVariable ["ACME_preparedRowSig", ""]) || {(lbSize _ctrlSetsList) != _wantRows}) then {
        private _oldSel = lbCurSel _ctrlSetsList;
        private _oldSetId = if (_oldSel >= 0) then {_ctrlSetsList lbData _oldSel} else {""};
        lbClear _ctrlSetsList;
        if (_shown isEqualTo []) then {
            private _i = _ctrlSetsList lbAdd "No prepared IV sets";
            _ctrlSetsList lbSetData [_i, ""];
            _ctrlSetsList lbSetColor [_i, [0.8, 0.8, 0.8, 0.6]];
        } else {
            {
                _x params ["_sid", "_slabel", ["_pole",false], ["_picture",""], ["_secondPicture",""]];
                private _i = _ctrlSetsList lbAdd _slabel;
                _ctrlSetsList lbSetData [_i, _sid];
                _ctrlSetsList lbSetTooltip [_i, _slabel];
                if (_picture != "") then {_ctrlSetsList lbSetPicture [_i,_picture];};
                if (_secondPicture != "") then {_ctrlSetsList lbSetPictureRight [_i,_secondPicture];};
                if ((_slabel find "[Cooled]") >= 0) then { _ctrlSetsList lbSetColor [_i, [0.45, 0.72, 1, 1]]; };
                if (_selectingPiggyback) then {_ctrlSetsList lbSetColor [_i,[0.79,0.73,0.89,1]];};
                if (_pole) then {_ctrlSetsList lbSetColor [_i,[0.38,0.91,0.64,1]];};
            } forEach _shown;
            private _restore = _shown findIf {(_x param [0,""]) == _oldSetId};
            if (_oldSetId == "") then {_restore = 0;};
            // A set that was just spiked or built is marked once and its card brought into view. One this list does
            // not show yet waits for the next rebuild; a click by the medic drops it (fn_transfusionCardSelect).
            private _newSetId = _display getVariable ["ACME_txSelectSetId",""];
            private _newRow = if (_newSetId == "") then {-1} else {_shown findIf {(_x param [0,""]) == _newSetId}};
            if (_newRow >= 0) then {
                _restore = _newRow;
                _display setVariable ["ACME_txSelectSetId",""];
                // 5 cards: the size of this pane in fn_updateTransfusionCards.
                _display setVariable ["ACME_txCardOffset_86145",
                    ([count _shown,5,_display getVariable ["ACME_txCardOffset_86145",0],_newRow,true] call ACME_fnc_transfusionCardWindow) select 0];
            };
            _ctrlSetsList lbSetCurSel _restore;
        };
        uiNamespace setVariable ["ACME_preparedRowSig", _wantSig];
    };
};

// temporary diagnostic. it reached the end without aborting.

// B227: paint live cuff levels after control positioning, without an extra refresh worker.
[_display] call ACME_fnc_layoutTransfusionMenu;
// First-frame layout can be deferred for more than one frame by native dialog
// construction or another workspace. Complete the same pending reveal on this
// successful refresh; no additional worker or patient-state mutation is needed.
private _initialLayoutControls = _display getVariable ["ACME_txInitialLayoutControls", []];
if (_initialLayoutControls isNotEqualTo []) then {
    {
        private _ctrl = _display displayCtrl _x;
        if (!isNull _ctrl) then {
            _ctrl ctrlSetFade 0;
            _ctrl ctrlCommit 0;
        };
    } forEach _initialLayoutControls;
    _display setVariable ["ACME_txInitialLayoutControls", []];
    _display setVariable ["ACME_txInitialLayoutRevealed", true];
};
[_display,(_display displayCtrl 86148),["transfusion"] call ACME_fnc_getSelectedActiveBagContext,86151] call ACME_fnc_pressureInfuserPaint;
[_display,(_display displayCtrl 86149),["infusion"] call ACME_fnc_getSelectedActiveBagContext,86152] call ACME_fnc_pressureInfuserPaint;

// B280 native-input observation: only relevant changed states, at most 16 lines
// per opened display. Read after final layout so shown/enabled describe the face
// Arma receives, without installing another input handler or treatment action.
if (!isNull _ctrlY && {_selIsBlood || {_yPending != ""} || {_yBusyUi}}) then {
    private _inputState = [
        missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_Inventory",0],
        _preparedMode,if (isNull _ctrlRightList) then {-1} else {lbCurSel _ctrlRightList},
        _selClass,_selAction,_selIsBlood,_yPending,_yPendingSaline,_yTubingCount,
        count _spikingActive > 0,_yBuildingUi,
        ctrlShown _ctrlY,ctrlEnabled _ctrlY,ctrlText _ctrlY
    ];
    private _traceCount = _display getVariable ["ACME_txInputTraceCount",0];
    if (_traceCount < 16 && {_inputState isNotEqualTo (_display getVariable ["ACME_txInputTraceLast",[]])}) then {
        _display setVariable ["ACME_txInputTraceLast",_inputState];
        _display setVariable ["ACME_txInputTraceCount",_traceCount + 1];
        if (call ACME_fnc_debugEnabled) then {diag_log format ["[ACME B280 TX] [source,prepared,row,item,action,blood,pendingBlood,pendingSaline,tubing,busy,building,shown,enabled,label]=%1",_inputState];};
    };
};
