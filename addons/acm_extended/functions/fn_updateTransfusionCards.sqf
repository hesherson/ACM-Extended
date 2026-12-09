/* B277: fixed native card pools. Original lists remain the single selection/workflow model.
 * Up to twenty-three cards are allocated on demand per display; scrolling rebinds slots, never copies or removes a bag. */
disableSerialization;
params [["_display",findDisplay 86000]];
if (isNull _display || {!isNull (findDisplay 86200)} || {!isNull (findDisplay 84000)}) exitWith {};
// B430: one layout pass at a time. Hiding or disabling a control that has the keyboard focus makes the engine move
// the focus before that write is finished. A card's focus or hover handler then called this function again from
// inside its own pass, the nested pass did the same write, and so on about 2,300 calls deep until the game ended
// with a stack overflow (0xC00000FD, crash report of 2026-12-09). A call that arrives while a pass is running is
// noted and answered with one more pass on the next frame. The marker is the time the running pass began and is
// cleared when it ends; one that a script error left behind stops counting after a second.
private _passAt = _display getVariable ["ACME_txCardsPass",-1];
if (_passAt >= 0 && {diag_tickTime - _passAt < 1}) exitWith {
    if !(_display getVariable ["ACME_txCardsAgain",false]) then {
        _display setVariable ["ACME_txCardsAgain",true];
        [{
            params ["_display"];
            if (isNull _display) exitWith {};
            _display setVariable ["ACME_txCardsAgain",false];
            [_display] call ACME_fnc_updateTransfusionCards;
        },[_display]] call CBA_fnc_execNextFrame;
    };
};
_display setVariable ["ACME_txCardsPass",diag_tickTime];
private _menu = _display getVariable ["ACME_txActionMenu",""];
private _preparedMode = uiNamespace getVariable ["ACME_preparedListMode",false];
private _patient = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull];
private _visualCards = [];
private _endpoints = createHashMap;
private _layout = createHashMap;
private _uiW = safeZoneW min (safeZoneH * 1.7777778);
private _panes = [[86004,5,_menu != "bag"],[86129,2,_menu != "infusion"],[86005,6,!_preparedMode],[86145,5,_preparedMode],[86127,5,true]];
{
    _x params ["_idc","_capacity","_shown"];
    private _paneIndex = _forEachIndex;
    // A card's action menu drops down from under that card: the cards after it move down with it
    // and the line connectors follow them.
    private _listShown = _shown;
    private _menuOpen = !_shown && {_idc in [86004,86129]};
    if (_menuOpen) then {_shown = true;};
    private _reactPane = _paneIndex == 0 && {_display getVariable ["ACME_reactActive",false]};
    private _list = _display displayCtrl _idc;
    if (!isNull _list) then {
        private _rect = ctrlPosition _list;
        _rect params ["_px","_py","_listW","_h"];
        private _viewportX = _px;
        // Reserve a stable gutter inside the native list viewport. Cards and
        // their text/artwork cannot reach the scrollbar, even at a narrow UI scale.
        private _railW = 3 * pixelW;
        // Reference pixels of the 8 px layout grid (1920 x 1080 canvas).
        private _ux = _uiW / 1920;
        // Cards span the whole column in both mirrored panes. The overflow thumb sits in the
        // window margin beside the column, so it can never cover card text or artwork.
        private _w = _listW max (10 * pixelW);
        private _hasControls = _idc in [86004,86129];
        private _compact = _paneIndex in [0,2,3,4];
        private _uy = safeZoneH / 1080;
        private _gap = 8 * _uy;
        private _rowH = (_h - _gap * (_capacity - 1)) / _capacity;
        private _offsetKey = format ["ACME_txCardOffset_%1",_idc];
        private _offset = _display getVariable [_offsetKey,0];
        private _context = [missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart",""],missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV",true],missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",-1],_patient];
        private _contextKey = format ["ACME_txCardContext_%1",_idc];
        if ((_display getVariable [_contextKey,[]]) isNotEqualTo _context) then {
            _display setVariable [_contextKey,_context];
            _offset = 0;
        };
        private _window = [lbSize _list,_capacity,_offset] call ACME_fnc_transfusionCardWindow;
        private _menuSlot = -1;
        private _menuSpan = 0;
        if (_menuOpen) then {
            ([lbSize _list,_capacity,_offset,lbCurSel _list,[2,1] select (_idc == 86129)] call ACME_fnc_transfusionMenuSlots)
                params ["_menuOffset","_menuRows","_menuAt","_menuPitches"];
            _window = [_menuOffset,_menuRows];
            _menuSlot = _menuAt;
            _menuSpan = _menuPitches;
        };
        private _menuFrame = _display displayCtrl ([86401,86402] select (_idc == 86129));
        private _menuFramed = false;
        _offset = _window select 0;
        _display setVariable [_offsetKey,_offset];
        _layout set [_idc,[_rect,_capacity,_rowH,_offset,_listShown]];
        // The clamp switch belongs to the access; every card on it shows the same pause/play state.
        private _lineOpen = true;
        if (_hasControls && {!isNull _patient}) then {
            private _flowPart = ["head","body","leftarm","rightarm","leftleg","rightleg"] find (toLowerANSI (_context select 0));
            if (_flowPart >= 0) then {
                private _flowValue = if (_context select 1) then {
                    private _flowRow = (_patient getVariable ["ACM_circulation_FluidBagsFlow_IV",[]]) param [_flowPart,[]];
                    if (_flowRow isEqualType []) then {_flowRow param [_context select 2,1]} else {1}
                } else {
                    (_patient getVariable ["ACM_circulation_FluidBagsFlow_IO",[]]) param [_flowPart,1]
                };
                _lineOpen = !(_flowValue isEqualType 0) || {_flowValue > 0};
            };
        };
        for "_slot" from 0 to (_capacity - 1) do {
            private _groupId = 86500 + _paneIndex * 10 + _slot;
            private _group = _display displayCtrl _groupId;
            private _row = (_window select 1) select _slot;
            private _identity = if (_row >= 0) then {[_list,_row] call ACME_fnc_transfusionCardIdentity} else {[]};
            private _visible = _shown && {_identity isNotEqualTo []};
            // Keep the slot IDs stable, but allocate child controls only when the slot has a row.
            if (_identity isEqualTo [] || {!_shown && {!_reactPane}}) then {
                if (!isNull _group) then {[_group,"show",false] call ACME_fnc_transfusionUiSet;};
                continue;
            };
            private _menuHere = _menuOpen && {_slot == _menuSlot};
            // Cards after the open menu sit below it.
            private _slotY = _py + (_slot + ([0,_menuSpan] select (_menuOpen && {_slot > _menuSlot}))) * (_rowH + _gap);
            if (isNull _group) then {
                _group = _display ctrlCreate ["ACME_TransfusionCard",_groupId];
                [_group,"enable",true] call ACME_fnc_transfusionUiSet;
                private _hit = _group controlsGroupCtrl 9;
                [_hit,"enable",true] call ACME_fnc_transfusionUiSet;
                _hit ctrlAddEventHandler ["ButtonClick",{[_this select 0] call ACME_fnc_transfusionCardSelect;}];
                _hit ctrlAddEventHandler ["MouseZChanged",{[_this select 0,"wheel",_this select 1] call ACME_fnc_transfusionCardSelect;}];
                _hit ctrlAddEventHandler ["KeyDown",{[_this select 0,"key",_this select 1] call ACME_fnc_transfusionCardSelect;}];
                _hit ctrlAddEventHandler ["MouseEnter",{[_this select 0,"ACME_txHover",true] call ACME_fnc_transfusionCardFlag;}];
                _hit ctrlAddEventHandler ["MouseExit",{[_this select 0,"ACME_txHover",false] call ACME_fnc_transfusionCardFlag;}];
                _hit ctrlAddEventHandler ["SetFocus",{[_this select 0,"ACME_txFocus",true] call ACME_fnc_transfusionCardFlag;}];
                _hit ctrlAddEventHandler ["KillFocus",{[_this select 0,"ACME_txFocus",false] call ACME_fnc_transfusionCardFlag;}];
                for "_child" from 10 to 40 do {(_group controlsGroupCtrl _child) ctrlEnable false;};
                private _flowHit = _group controlsGroupCtrl 42;
                _flowHit ctrlAddEventHandler ["ButtonClick",{[_this select 0] call ACME_fnc_transfusionCardFlow;}];
                private _menuHit = _group controlsGroupCtrl 43;
                _menuHit ctrlAddEventHandler ["ButtonClick",{[_this select 0] call ACME_fnc_transfusionCardMenu;}];
                // The buttons are part of the card: it stays highlighted while the pointer is on them.
                {
                    _x ctrlAddEventHandler ["MouseEnter",{[_this select 0,"ACME_txHover",true] call ACME_fnc_transfusionCardFlag;}];
                    _x ctrlAddEventHandler ["MouseExit",{[_this select 0,"ACME_txHover",false] call ACME_fnc_transfusionCardFlag;}];
                } forEach [_flowHit,_menuHit];
            };
            [_group,"show",_visible && {!_reactPane}] call ACME_fnc_transfusionUiSet;
            if (_identity isNotEqualTo []) then {
                private _data = [_list,_row] call ACME_fnc_transfusionCardData;
                _data params ["_name","_detail","_status","_thermal","_color","_icon","_vial","_fraction",["_total",0],["_flowing",false]];
                if (_name == "") exitWith {
                    [_group,"show",false] call ACME_fnc_transfusionUiSet;
                    (_group controlsGroupCtrl 9) setVariable ["ACME_txIdentity",[]];
                };
                private _selected = (lbCurSel _list) == _row;
                private _isPib = (_name find "[PiB]") >= 0;
                private _profile = if (_selected) then {["selected","piggyback_selected"] select _isPib} else {
                    if (_group getVariable ["ACME_txFocus",false]) then {"popup"} else {if (_isPib) then {"piggyback"} else {["panel","button"] select (_group getVariable ["ACME_txHover",false])}}
                };
                private _cardRect = [_px,_slotY,_w,_rowH];
                [_group,_cardRect,_profile,0.007,_visible && {!_reactPane}] call ACME_fnc_transfusionRoundedFrame;
                // The menu is a drawer under its card: the card's own width and resting material,
                // flush against the card's bottom edge, with the card's shadow on its top.
                if (_menuHere) then {
                    [_menuFrame,[_px,_slotY + _rowH,_w,_menuSpan * (_rowH + _gap)],"dropdown",0.007,_visible && {!_reactPane}] call ACME_fnc_transfusionRoundedFrame;
                    _menuFramed = true;
                };
                private _hit = _group controlsGroupCtrl 9;
                _hit setVariable ["ACME_txListIDC",_idc];
                _hit setVariable ["ACME_txCapacity",_capacity];
                _hit setVariable ["ACME_txIdentity",_identity];
                _hit setVariable ["ACME_txPatient",_patient];
                // A hanging bag's list tooltip only repeats its volume, and ACM and ACME both rewrite it as
                // the bag drains, so two wordings alternated. The detail line already gives the volume.
                private _listTip = if (_idc == 86004 && {(_identity select 0) == "active"}) then {""} else {_list lbTooltip _row};
                private _tooltip = ([_name,_detail,_status,_thermal,_listTip] select {_x != ""}) joinString (toString [10]);
                if ((_hit getVariable ["ACME_txTooltip",""]) != _tooltip) then {_hit ctrlSetTooltip _tooltip;_hit setVariable ["ACME_txTooltip",_tooltip];};
                // The card's own buttons are not under the select target: a focused button face comes to
                // the front, so a full-width target took the clicks meant for pause and the action menu.
                [_hit,"position",[0,0,_w - ([0,88 * _ux] select _hasControls),_rowH]] call ACME_fnc_transfusionUiSet;
                private _pad = 8 * _ux;
                private _paint = [_data,_cardRect,_profile,_visible,_reactPane,safeZoneH,pixelW,pixelH,_lineOpen,_menuHere];
                // Endpoints and flowing masks are rebuilt on every pass, including cache hits.
                if ((_identity select 0) == "active" && {(_identity select 4) != ""}) then {_endpoints set [_identity select 4,[_cardRect select 0,(_cardRect select 1) + _rowH / 2]];};
                private _iconH = (_rowH * ([0.62,0.80] select _compact)) min (safeZoneH * 0.052);
                private _iconW = _iconH * (pixelW / pixelH);
                // One 56 px icon column on every card keeps titles and scales on a shared left edge.
                private _iconColumnW = 56 * _ux;
                private _iconX = _pad + (_iconColumnW - _iconW) / 2;
                private _iconY = if (_compact) then {(_rowH - _iconH) / 2} else {0};
                private _textX = _pad + _iconColumnW + 8 * _ux;
                // Fluid and infusion cards reserve their right end for the pause/play and menu buttons.
                private _controlsW = if (_hasControls) then {88 * _ux} else {0};
                private _vialH = (safeZoneH * 0.026) min (_rowH * 0.30);
                private _vialW = _vialH * 0.55 * (pixelW / pixelH);
                private _textW = (_w - _textX - _pad - _controlsW - (if (_vial != "") then {_vialW} else {0})) max 0;
                // Center the occupied caption block vertically, with one shared left edge for title/detail/status.
                // Thermal text ends at the progress track's right edge, above its graduations.
                private _hasTrack = _fraction >= 0;
                private _trackW = _w - _textX - _pad - _controlsW;
                if (_visible && {!_reactPane} && {_flowing}) then {_visualCards pushBack [_groupId,_trackW,safeZoneH * 0.0025];};
                if (_paint isEqualTo (_group getVariable ["ACME_txCardPaint",[]])) then {continue;};
                private _trackY = _rowH * ([0.79,0.72] select _compact);
                private _captionBottom = if (_hasTrack) then {_rowH * 0.75} else {_rowH * 0.91};
                private _nameH = (safeZoneH * 0.021) min (_rowH * 0.25);
                private _detailH = (safeZoneH * 0.017) min (_rowH * 0.22);
                private _statusH = (safeZoneH * 0.015) min (_rowH * 0.20);
                private _thermalH = (safeZoneH * 0.014) min (_rowH * 0.19);
                private _contentH = _nameH + (if (_detail != "") then {_detailH} else {0}) + (if (_status != "") then {_statusH} else {0}) + (if (_thermal != "") then {_thermalH} else {0});
                private _captionTop = ((_captionBottom - _contentH) / 2) max 0;
                private _detailY = _captionTop + _nameH;
                private _statusY = _detailY + (if (_detail != "") then {_detailH} else {0});
                private _thermalW = _trackW;
                private _thermalY = _statusY + (if (_status != "") then {_statusH} else {0});
                private _metaPositions = [
                    [10,[_textX,_captionTop,_textW,_nameH]],
                    [11,[_textX,_detailY,_textW,_detailH]],
                    [12,[_textX,_statusY,_trackW,_statusH]],
                    [13,[_textX + _trackW - _thermalW,_thermalY,_thermalW,_thermalH]]
                ];
                if (_compact) then {
                    // Two compact text lines retain full hover information while fitting five bags.
                    _captionTop = if (_paneIndex == 2 && {_detail == ""} && {_status == ""} && {_thermal == ""}) then {(_rowH - safeZoneH * 0.017) / 2} else {safeZoneH * 0.0015};
                    private _nameW = _trackW * (if (_status == "") then {1} else {0.66});
                    private _detailW = _trackW * (if (_thermal == "") then {1} else {0.56});
                    _metaPositions = [
                        [10,[_textX,_captionTop,_nameW,safeZoneH * 0.017]],
                        [11,[_textX,safeZoneH * 0.0185,_detailW,safeZoneH * 0.013]],
                        [12,[_textX + _trackW * 0.70,_captionTop,(_trackW * 0.30 - (if (_vial != "") then {_vialW} else {0})) max 0,safeZoneH * 0.017]],
                        [13,[_textX + _trackW * 0.60,safeZoneH * 0.0185,_trackW * 0.40,safeZoneH * 0.013]]
                    ];
                    {
                        private _label = _group controlsGroupCtrl (10 + _forEachIndex);
                        private _font = safeZoneH * _x;
                        if ((_label getVariable ["ACME_txCompactFont",0]) != _font) then {
                            _label ctrlSetFontHeight _font;_label setVariable ["ACME_txCompactFont",_font];
                        };
                    } forEach [0.014,0.011,0.010,0.010];
                };
                // Fresh card children start shown. Give unused progress controls no drawable area,
                // including when a pooled slot switches from a measured bag to an empty line.
                private _trackRect = [0,0,0,0];
                private _fillRect = [0,0,0,0];
                if (_hasTrack) then {
                    _trackRect = [_textX,_trackY,_trackW,safeZoneH * 0.0025];
                    _fillRect = [_textX,_trackY,_trackW * (_fraction min 1),safeZoneH * 0.0025];
                };
                {
                    _x params ["_child","_position"];
                    [(_group controlsGroupCtrl _child),"position",_position] call ACME_fnc_transfusionUiSet;
                } forEach (_metaPositions + [
                    [14,[_iconX,if (_compact) then {_iconY} else {((_captionBottom - _iconH) / 2) max 0},_iconW,_iconH]],
                    [15,[_w - _pad - _controlsW - _vialW,_captionTop,_vialW,_vialH]],
                    [16,_trackRect],
                    [17,_fillRect]
                ]);
                {[_group controlsGroupCtrl _x,"show",_hasTrack] call ACME_fnc_transfusionUiSet;} forEach [16,17];
                private _mask = _group controlsGroupCtrl 40;
                [_mask,"position",if (_flowing) then {_fillRect} else {[0,0,0,0]}] call ACME_fnc_transfusionUiSet;
                [_mask,"show",_flowing && {_hasTrack}] call ACME_fnc_transfusionUiSet;
                _mask ctrlEnable false;
                (_mask controlsGroupCtrl 41) ctrlEnable false;
                private _marks = [_total] call ACME_fnc_transfusionGraduations;
                for "_mark" from 0 to 10 do {
                    private _tick = _group controlsGroupCtrl (18 + _mark);
                    private _label = _group controlsGroupCtrl (29 + _mark);
                    private _shownMark = _hasTrack && {_mark < count _marks};
                    if (_shownMark) then {
                        (_marks select _mark) params ["_markFraction","_markMl"];
                        private _tickX = _textX + _trackW * _markFraction;
                        [_tick,"position",[_tickX - pixelW / 2,_trackY - safeZoneH * 0.002, pixelW max 0.0004,safeZoneH * 0.006]] call ACME_fnc_transfusionUiSet;
                        // Center endpoint numbers on their ticks too. Half a label fits into the card padding;
                        // clamping them into the track would halve the 0/next and last/previous spacing.
                        private _labelW = (_trackW / ((count _marks) max 2)) min (_w * 0.15) min (32 * _ux);
                        private _labelX = _tickX - _labelW / 2;
                        [_label,"position",[_labelX,_trackY + safeZoneH * ([0.003,0.0015] select _compact),_labelW,_rowH * ([0.17,0.225] select _compact)]] call ACME_fnc_transfusionUiSet;
                        private _scale = [_fraction,_markFraction,count _marks] call ACME_fnc_transfusionMarkScale;
                        private _markFont = safeZoneH * ([0.010,0.009] select _compact) * _scale;
                        if ((_label getVariable ["ACME_txMarkFont",0]) != _markFont) then {
                            _label ctrlSetFontHeight _markFont;_label setVariable ["ACME_txMarkFont",_markFont];
                        };
                        [_label,"text",str _markMl] call ACME_fnc_transfusionUiSet;
                    } else {
                        {[_x,"position",[0,0,0,0]] call ACME_fnc_transfusionUiSet;} forEach [_tick,_label];
                    };
                    {[_x,"show",_shownMark] call ACME_fnc_transfusionUiSet;} forEach [_tick,_label];
                };
                {[_group controlsGroupCtrl (10 + _forEachIndex),"text",_x] call ACME_fnc_transfusionUiSet;} forEach [_name,_detail,_status,_thermal];
                [(_group controlsGroupCtrl 10),"color",_color] call ACME_fnc_transfusionUiSet;
                [(_group controlsGroupCtrl 12),"color",if (_isPib) then {[0.79,0.73,0.89,1]} else {[0.66,0.66,0.66,1]}] call ACME_fnc_transfusionUiSet;
                [(_group controlsGroupCtrl 13),"color",if ((_thermal find "Warming") >= 0) then {[1,0.55,0.13,1]} else {[0.66,0.66,0.66,1]}] call ACME_fnc_transfusionUiSet;
                [(_group controlsGroupCtrl 14),"text",_icon] call ACME_fnc_transfusionUiSet;
                [(_group controlsGroupCtrl 15),"text",_vial] call ACME_fnc_transfusionUiSet;
                // Pause/play acts on the line this bag hangs on; an empty port has nothing to pause.
                private _flowButton = _group controlsGroupCtrl 42;
                private _menuButton = _group controlsGroupCtrl 43;
                private _showFlow = _hasControls && {(_identity select 0) == "active"};
                private _buttonY = (_rowH - 32 * _uy) / 2;
                [_flowButton,"position",if (_showFlow) then {[_w - 80 * _ux,_buttonY,32 * _ux,32 * _uy]} else {[0,0,0,0]}] call ACME_fnc_transfusionUiSet;
                [_menuButton,"position",if (_hasControls) then {[_w - 40 * _ux,_buttonY,32 * _ux,32 * _uy]} else {[0,0,0,0]}] call ACME_fnc_transfusionUiSet;
                [_flowButton,"show",_showFlow] call ACME_fnc_transfusionUiSet;
                [_menuButton,"show",_hasControls] call ACME_fnc_transfusionUiSet;
                if (_hasControls) then {
                    [_flowButton,"text",format ["\acm_extended\ui\transfusion\icon_%1_ca.paa",["play","pause"] select _lineOpen]] call ACME_fnc_transfusionUiSet;
                    [_menuButton,"text",format ["\acm_extended\ui\transfusion\icon_%1_ca.paa",["more","less"] select _menuHere]] call ACME_fnc_transfusionUiSet;
                    private _flowTip = ["Resume this line","Pause this line"] select _lineOpen;
                    if ((_group getVariable ["ACME_txFlowTip",""]) != _flowTip) then {_flowButton ctrlSetTooltip _flowTip;_group setVariable ["ACME_txFlowTip",_flowTip];};
                    private _menuTip = [["Bag actions","Infusion actions"] select (_idc == 86129),"Close actions"] select _menuHere;
                    if ((_group getVariable ["ACME_txMenuTip",""]) != _menuTip) then {_menuButton ctrlSetTooltip _menuTip;_group setVariable ["ACME_txMenuTip",_menuTip];};
                };
                _group setVariable ["ACME_txCardPaint",_paint];
            };
        };
        if (_hasControls && {!_menuFramed}) then {[_menuFrame,"show",false] call ACME_fnc_transfusionUiSet;};
        // A bag the open menu pushed out of view keeps its line: its connector runs to the edge of
        // the list it left through, without a branch to a card that is not there.
        if (_menuOpen) then {
            for "_hiddenRow" from 0 to ((lbSize _list) - 1) do {
                if !(_hiddenRow in (_window select 1)) then {
                    private _hidden = [_list,_hiddenRow] call ACME_fnc_transfusionCardIdentity;
                    if (_hidden isNotEqualTo [] && {(_hidden select 0) == "active"} && {(_hidden select 4) != ""}) then {
                        _endpoints set [_hidden select 4,[_px,[_py,_py + _h] select (_hiddenRow >= _offset),true]];
                    };
                };
            };
        };
        private _visibleCapacity = _capacity - _menuSpan;
        private _emptyCaption = _display displayCtrl (86600 + _paneIndex);
        if (isNull _emptyCaption) then {_emptyCaption = _display ctrlCreate ["ACME_TransfusionCaption",86600 + _paneIndex];_emptyCaption ctrlEnable false;};
        private _hasCard = false;
        for "_candidate" from 0 to ((lbSize _list) - 1) do {if (([_list,_candidate] call ACME_fnc_transfusionCardIdentity) isNotEqualTo []) exitWith {_hasCard = true;};};
        if (_paneIndex == 0) then {_display setVariable ["ACME_txFluidHasCard",_hasCard];};
        [_emptyCaption,"text",["No fluids at this access","No infusions at this access","No available fluids","No prepared IV sets","No prepared infusions"] select _paneIndex] call ACME_fnc_transfusionUiSet;
        [_emptyCaption,"position",[_px + 8 * _ux,_py + 8 * _uy,_w - 16 * _ux,24 * _uy]] call ACME_fnc_transfusionUiSet;
        [_emptyCaption,"show",_shown && {!_menuOpen} && {!_hasCard}] call ACME_fnc_transfusionUiSet;
        // A quiet thumb communicates overflow; the full card is the wheel hit target.
        for "_piece" from 0 to 1 do {
            private _rail = _display displayCtrl (86610 + _paneIndex * 2 + _piece);
            if (isNull _rail) then {_rail = _display ctrlCreate ["RscText",86610 + _paneIndex * 2 + _piece];_rail ctrlEnable false;_rail ctrlSetBackgroundColor ([[0.20,0.20,0.20,1],[0.54,0.54,0.54,1]] select _piece);};
            private _overflow = _shown && {lbSize _list > _visibleCapacity};
            [_rail,"show",_overflow] call ACME_fnc_transfusionUiSet;
            if (_overflow) then {
                private _thumbH = (_h * _visibleCapacity / lbSize _list) max (safeZoneH * 0.025);
                private _thumbY = _py + (_h - _thumbH) * _offset / (((lbSize _list) - _visibleCapacity) max 1);
                [_rail,"position",[(if (_paneIndex in [0,1]) then {_viewportX - 8 * _ux} else {_viewportX + _listW + 8 * _ux - _railW}),if (_piece == 0) then {_py} else {_thumbY},_railW,if (_piece == 0) then {_h} else {_thumbH}]] call ACME_fnc_transfusionUiSet;
            };
        };
        // Preserve lbValue/lbData/handlers. Only the native flat drawing is replaced by the card pool.
        [_list,"show",false] call ACME_fnc_transfusionUiSet;
    };
} forEach _panes;
_display setVariable ["ACME_txVisualCards",_visualCards];
_display setVariable ["ACME_txVisualRefresh",diag_tickTime];
_display setVariable ["ACME_txCardsReady",true];
_display setVariable ["ACME_txCardEndpoints",_endpoints];
_display setVariable ["ACME_txCardLayout",_layout];
_display setVariable ["ACME_txCardsPass",-1];
// B294: the optional React renderer occupies this existing pane only. Keep native data,
// endpoints, rails and handlers current so fallback never reconstructs a workflow.
if (missionNamespace getVariable ["ACME_reactTransfusion",false] || {_display getVariable ["ACME_reactActive",false]}) then {
    [_display] call ACME_fnc_reactMedicalOpen;
};
if (_display getVariable ["ACME_reactActive",false]) then {
    {[_display displayCtrl _x,"show",false] call ACME_fnc_transfusionUiSet;} forEach [86500,86501,86502,86503,86504,86178];
};
