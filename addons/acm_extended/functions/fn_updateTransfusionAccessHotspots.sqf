/*
 * Exact transfusion access-site interaction layer.
 * Uses the same measured alpha bounds as the Narc Box, but maps them onto ACM's KeepAspect body image so the
 * click target is the catheter/IO artwork, including EJ and IJ. It also annotates each occupied line by fluid type.
 */
disableSerialization;
private _display = findDisplay 86000;
if (isNull _display) exitWith {};
private _patient = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target", objNull];
if (isNull _patient) exitWith {};

// Any stock IV/IO overlay has the same BodyBackground rect. IDC 86010 is always constructed even when hidden.
private _ref = _display displayCtrl 86010;
if (isNull _ref) exitWith {};
(ctrlPosition _ref) params ["_outerX", "_outerY", "_outerW", "_outerH"];

// body_background.paa and every access overlay are square canvases. RscPictureKeepAspect letterboxes the square
// inside the authored box, so map the measured UVs onto the actual square pixels, not the outer control box.
private _drawW = _outerW;
private _drawH = _outerW * (pixelH / pixelW);
if (_drawH > _outerH) then {
    _drawH = _outerH;
    _drawW = _outerH * (pixelW / pixelH);
};
private _drawX = _outerX + ((_outerW - _drawW) / 2);
private _drawY = _outerY + ((_outerH - _drawH) / 2);

private _imageByNativeIDC = createHashMapFromArray [
    [70130,86020],[70131,86021],[70132,86022],
    [70133,86023],[70134,86024],[70135,86025],
    [70140,86026],[70141,86027],[70142,86028],
    [70143,86029],[70144,86030],[70145,86031],
    [70136,86011],[70137,86012],[70146,86013],[70147,86014],[70113,86010]
];
private _showNeck = !(_display getVariable ["ACME_cordPrep",false]);
private _ijSide = if (_showNeck) then {([_patient] call ACME_fnc_pijLine) param [1,""]} else {""};
// Keep both IJ controls in the refresh loop so switching sides or removing
// the catheter also clears the old image, outline, hit area and fluid tag.
private _geometry = [_ijSide,true] call ACME_fnc_neckSiteGeometry;
private _selectedPart = toLowerANSI (missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart", ""]);
private _selectedIV = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV", true];
private _selectedSite = missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite", -1];
private _bagsMap = _patient getVariable ["ACM_circulation_IV_Bags", createHashMap];
private _bagMedications = _patient getVariable ["ACME_infusion_BagMedications", []];

private _partLabel = {
    params ["_part"];
    if (!isNil "ACM_core_fnc_getBodyPartString") exitWith {[_part] call ACM_core_fnc_getBodyPartString};
    _part
};

private _pijSelected = _selectedPart == "head" && {_selectedIV} && {_selectedSite == 2};
private _selectedNeck = if (_selectedPart == "head" && {_selectedIV}) then {_selectedSite} else {-1};
private _placedLabels = [_display,_patient,[_drawX,_drawY,_drawW,_drawH],false,
    _showNeck,_selectedNeck] call ACME_fnc_pijMenu;
{
    private _siteIndex = _forEachIndex;
    _x params ["_key", "_part", "_site", "_nativeImageIDC", "_unusedInputIDC", "_uv", ["_offset",[0,0]]];
    private _isIO = _site < 0;
    private _isNeck = _part == "head";
    private _side = _nativeImageIDC mod 2;
    private _sameSide = _isNeck && {_ijSide == (["left","right"] select _side)};
    private _has = if (_isIO) then {
        [_patient, _part, 0] call ACM_circulation_fnc_hasIO
    } else {
        if (_isNeck) exitWith {
            _showNeck && {if (_site == 2) then {_sameSide} else {[_patient,_part,0,_site] call ACM_circulation_fnc_hasIV}}
        };
        [_patient, _part, 0, _site] call ACM_circulation_fnc_hasIV
    };

    // The neck controls mirror medical menu IDCs 7290020..23 in 7290120..23.
    private _imageIDC = if (_isNeck) then {_nativeImageIDC + 100} else {_imageByNativeIDC getOrDefault [_nativeImageIDC, -1]};
    private _imageRect = [_outerX,_outerY,_outerW,_outerH];
    private _image = if (_imageIDC >= 0) then {_display displayCtrl _imageIDC} else {controlNull};
    if (_isNeck) then {
        if (isNull _image) then {
            _image = _display ctrlCreate ["RscPictureKeepAspect", _imageIDC];
            _image ctrlEnable false;
            [_image,"text",[_side] call ACME_fnc_ejTexturePath] call ACME_fnc_transfusionUiSet;
        };
        _offset params ["_dx","_dy"];
        _imageRect = [_outerX + _dx * _drawW / 1024,_outerY + _dy * _drawH / 1024,_outerW,_outerH];
        [_image,"position",_imageRect] call ACME_fnc_transfusionUiSet;
        [_image,"show",_has] call ACME_fnc_transfusionUiSet;
    };

    _uv params ["_u", "_v", "_uw", "_uh"];
    // The measured alpha bounds remain authoritative, with a small physical-pixel margin so the catheter is easy
    // to click without turning the entire limb into a hidden button. Every established site remains independently
    // selectable, including both EJs and each individual peripheral-IV position.
    private _padX = 6 * pixelW;
    private _padY = 6 * pixelH;
    private _hx = _drawX + (_u * _drawW) - _padX;
    private _hy = _drawY + (_v * _drawH) - _padY;
    private _hw = (_uw * _drawW) + (2 * _padX);
    private _hh = (_uh * _drawH) + (2 * _padY);

    private _outline = _display displayCtrl (87300 + _siteIndex);
    if (isNull _outline) then {
        _outline = _display ctrlCreate ["RscPictureKeepAspect",87300 + _siteIndex];
        _outline ctrlEnable false;
        [_outline,"text",format ["\acm_extended\ui\transfusion\access\%1_ca.paa",toLowerANSI _key]] call ACME_fnc_transfusionUiSet;
    };
    [_outline,"position",_imageRect] call ACME_fnc_transfusionUiSet;
    private _hotIDC = 86900 + _siteIndex;
    private _hot = _display displayCtrl _hotIDC;
    if (isNull _hot) then {
        _hot = _display ctrlCreate ["ACME_EJTransfusionHotspot", _hotIDC];
        _hot ctrlAddEventHandler ["MouseEnter", {
            params ["_ctrl"];
            _ctrl setVariable ["ACME_TX_Hover", true];
            _ctrl ctrlSetBackgroundColor [0,0,0,0];
        }];
        _hot ctrlAddEventHandler ["MouseExit", {
            params ["_ctrl"];
            _ctrl setVariable ["ACME_TX_Hover", false];
            _ctrl ctrlSetBackgroundColor [0,0,0,0];
        }];
        _hot ctrlAddEventHandler ["ButtonClick", {
            params ["_ctrl"];
            (_ctrl getVariable ["ACME_TX_Access", ["",true,-1]]) call ACME_fnc_selectTransfusionAccess;
        }];
    };
    _hot setVariable ["ACME_TX_Access", [_part, !_isIO, _site]];
    private _hotRect = [_hx,_hy,_hw,_hh];
    if (_isNeck) then {
        // Trim only the input rectangle. The original ink bounds still
        // anchor fluid flags. Split paired hubs halfway between their centers.
        private _midX = _drawX + _drawW / 2;
        private _x0 = if (_side == 0) then {_hx max _midX} else {_hx};
        private _x1 = if (_side == 1) then {(_hx + _hw) min _midX} else {_hx + _hw};
        private _y0 = _hy;
        private _y1 = _hy + _hh;
        if (_sameSide && {[_patient,"head",0,_side] call ACM_circulation_fnc_hasIV}) then {
            private _halfGap = 14 * _drawH / 1024;
            if (_site == 2) then {_y1 = _hy + _hh / 2 + _halfGap;} else {_y0 = _hy + _hh / 2 - _halfGap;};
        };
        _hotRect = [_x0,_y0,_x1 - _x0,_y1 - _y0];
    };
    if ((_hot getVariable ["ACME_TX_Rect",[]]) isNotEqualTo _hotRect) then {
        _hot setVariable ["ACME_TX_Rect",_hotRect];
        [_hot,"position",_hotRect] call ACME_fnc_transfusionUiSet;
    };
    private _siteText = if (_isNeck) then {[_part,_site,false,_ijSide] call ACME_fnc_skSiteName} else {
        private _n = [_part, _site max 0, _isIO] call ACME_fnc_skSiteName;
        format ["%1 - %2", [_part] call _partLabel, _n]
    };
    if ((_hot getVariable ["ACME_TX_Tooltip",""]) != _siteText) then {
        _hot ctrlSetTooltip _siteText; _hot setVariable ["ACME_TX_Tooltip",_siteText];
    };
    if ((_hot getVariable ["ACME_TX_Visible",-1]) isNotEqualTo _has) then {
        _hot setVariable ["ACME_TX_Visible",_has]; [_hot,"enable",_has] call ACME_fnc_transfusionUiSet; [_hot,"show",_has] call ACME_fnc_transfusionUiSet;
    };

    private _selected = _has && {(_selectedPart == _part)} && {_selectedIV isEqualTo (!_isIO)} && {if (_isIO) then {true} else {_selectedSite == _site}};
    _hot setVariable ["ACME_TX_Selected",_selected];
    private _hover = _hot getVariable ["ACME_TX_Hover", false];
    _hot ctrlSetBackgroundColor [0,0,0,0];
    [_outline,"color",if (_selected) then {[1,1,1,1]} else {[0.45,1,0.45,1]}] call ACME_fnc_transfusionUiSet;
    [_outline,"show",_has && {_selected || {_hover}}] call ACME_fnc_transfusionUiSet;
    if (_has && {!isNull _image}) then {
        // Same interaction language as Body Map: the real device artwork is the target. Selected/hovered = 100%;
        // other established sites stay slightly dim so selection is obvious without changing hue.
        private _col = if (_selected || {_hover}) then {[0.20,0.65,0.20,1]} else {[0.20,0.65,0.20,0.42]};
        [_image,"color",_col] call ACME_fnc_transfusionUiSet;
    };

    // Only bags/infusions on this exact access label it. Empty sites remain artwork only.
    private _text = if (_has) then {[_bagsMap getOrDefault [_part, []],_bagMedications,!_isIO,_site] call ACME_fnc_transfusionAccessLabel} else {""};
    private _labelIDC = 87000 + _siteIndex;
    private _label = _display displayCtrl _labelIDC;
    if (isNull _label) then {
        _label = _display ctrlCreate ["RscText", _labelIDC];
        _label ctrlSetBackgroundColor [0.055,0.055,0.055,0.94];
        _label ctrlSetFont "RobotoCondensed";
        [_label,"enable",false] call ACME_fnc_transfusionUiSet;
    };
    private _leader = _display displayCtrl (87030 + _siteIndex);
    private _dot = _display displayCtrl (87330 + _siteIndex);
    private _tagHit = _display displayCtrl (87240 + _siteIndex);
    private _borders = [];
    for "_edge" from 0 to 3 do {_borders pushBack (_display displayCtrl (87130 + _siteIndex * 4 + _edge));};
    private _showLabel = _has && {_text != ""};
    if (_showLabel) then {
        // Reuse native line/text controls; no texture, draw loop or custom body artwork.
        if (isNull _leader) then {
            _leader = _display ctrlCreate ["RscLine", 87030 + _siteIndex];
            [_leader,"enable",false] call ACME_fnc_transfusionUiSet;
        };
        if (isNull _dot) then {
            _dot = _display ctrlCreate ["RscPictureKeepAspect",87330 + _siteIndex];
            [_dot,"enable",false] call ACME_fnc_transfusionUiSet;
            [_dot,"text","\acm_extended\ui\transfusion\access\site_dot_ca.paa"] call ACME_fnc_transfusionUiSet;
        };
        // Indexed loop keeps the site's control range intact across all four edges.
        for "_edge" from 0 to 3 do {
            if (isNull (_borders select _edge)) then {
                private _border = _display ctrlCreate ["RscText", 87130 + _siteIndex * 4 + _edge];
                [_border,"enable",false] call ACME_fnc_transfusionUiSet;
                _borders set [_edge,_border];
            };
        };
        if (isNull _tagHit) then {
            _tagHit = _display ctrlCreate ["ACME_EJTransfusionHotspot", 87240 + _siteIndex];
            _tagHit ctrlAddEventHandler ["ButtonClick", {
                params ["_ctrl"];
                (_ctrl getVariable ["ACME_TX_Access", ["",true,-1]]) call ACME_fnc_selectTransfusionAccess;
            }];
        };
        _tagHit setVariable ["ACME_TX_Access", [_part, !_isIO, _site]];
        _tagHit ctrlSetTooltip _siteText;
        private _isPiggyback = !isNil "ACME_fnc_piggybackLine"
            && {([_patient,_part,!_isIO,_site] call ACME_fnc_piggybackLine) isNotEqualTo []};
        private _tagColor = if (_isPiggyback) then {[0.79,0.73,0.89,1]} else {[0.82,0.82,0.82,1]};
        [_label,"color",_tagColor] call ACME_fnc_transfusionUiSet;
        [_dot,"color",_tagColor] call ACME_fnc_transfusionUiSet;
        [_leader,"color",_tagColor] call ACME_fnc_transfusionUiSet;
        {if ((_x getVariable ["ACME_TX_BorderColor",[]]) isNotEqualTo _tagColor) then {_x ctrlSetBackgroundColor _tagColor;_x setVariable ["ACME_TX_BorderColor",_tagColor];};} forEach _borders;
        private _labelH = (_drawH * 0.035) max (14 * pixelH);
        _label ctrlSetFontHeight (_labelH * 0.68);
        [_label,"text",_text] call ACME_fnc_transfusionUiSet;
        private _labelW = ((ctrlTextWidth _label) + 8 * pixelW) max (22 * pixelW);
        _labelW = _labelW min (_drawW * 0.18);
        private _left = (_hx + _hw / 2) < (_drawX + _drawW / 2);
        private _above = _isNeck || {_v < 0.35} || {!_left && {_v < 0.55}};
        private _anchor = [_hx + _padX,_hy + _padY,_hw - 2 * _padX,_hh - 2 * _padY];
        private _flagOverhang = (_drawW * 0.035) max (10 * pixelW);
        private _rect = [_anchor,[_labelW + _flagOverhang,_labelH],[_outerX,_outerY,_outerW,_outerH],_placedLabels,3 * pixelH,_left,_above] call ACME_fnc_transfusionTagRect;
        if (_rect isEqualTo []) then {_showLabel = false;} else {
            _placedLabels pushBack (+_rect); // Reserve the entire flag, including its overhang.
            private _flagRect = +_rect;
            // Hang the box at the far end, leaving a visible neck after the diagonal.
            if (!_left) then {_rect set [0,(_rect select 0) + _flagOverhang];};
            _rect set [2,_labelW];
            [_label,"position",_rect] call ACME_fnc_transfusionUiSet;
            [_tagHit,"position",_rect] call ACME_fnc_transfusionUiSet;
            [_leader,"position",[_anchor,_flagRect,_left] call ACME_fnc_transfusionTagLeader] call ACME_fnc_transfusionUiSet;
            _rect params ["_tx","_ty","_tw","_th"];
            private _dotX = if (_left) then {_anchor select 0} else {(_anchor select 0) + (_anchor select 2)};
            [_dot,"position",[_dotX - 1.5 * pixelW,(_anchor select 1) - 1.5 * pixelH,3 * pixelW,3 * pixelH]] call ACME_fnc_transfusionUiSet;
            // One rail runs from the diagonal junction to the outer end of the box.
            {
                [(_borders select _forEachIndex),"position",_x] call ACME_fnc_transfusionUiSet;
            } forEach [[_flagRect select 0,_ty,_flagRect select 2,pixelH],[_tx,_ty,pixelW,_th],[_tx,_ty + _th - pixelH,_tw,pixelH],[_tx + _tw - pixelW,_ty,pixelW,_th]];
        };
    };
    [_label,"show",_showLabel] call ACME_fnc_transfusionUiSet;
    [_dot,"show",_showLabel] call ACME_fnc_transfusionUiSet;
    [_leader,"show",_showLabel] call ACME_fnc_transfusionUiSet;
    [_tagHit,"show",_showLabel] call ACME_fnc_transfusionUiSet;
    [_tagHit,"enable",_showLabel] call ACME_fnc_transfusionUiSet;
    {[_x,"show",_showLabel] call ACME_fnc_transfusionUiSet;} forEach _borders;
} forEach _geometry;

// Keep ACM's header descriptive now that there is no route toggle and the artwork itself is the selector.
private _ctrlSelectionText = _display displayCtrl 86002;
if (!isNull _ctrlSelectionText && {_selectedIV}) then {
    if (_pijSelected) exitWith {
        private _line = [_patient] call ACME_fnc_pijLine;
        _ctrlSelectionText ctrlSetText (if (_line isEqualTo []) then {"No IV / IO access selected"} else {
            ["head",2,false,_line select 1] call ACME_fnc_skSiteName
        });
    };
    if (_selectedPart == "head" && {_selectedSite in [0,1]}) then {
        _ctrlSelectionText ctrlSetText format ["Head - IV (%1)", ["Left EJ","Right EJ"] select _selectedSite];
    } else {
        if (_selectedPart in ["leftarm","rightarm","leftleg","rightleg"] && {missionNamespace getVariable ["ACME_hc_descriptors", false]}) then {
            private _name = [_selectedPart, ((_selectedSite max 0) min 2), false] call ACME_fnc_skSiteName;
            if (_name != "") then {_ctrlSelectionText ctrlSetText format ["%1 - IV (%2)", [_selectedPart] call _partLabel, _name];};
        };
    };
};
