"""Run the guided bevel and wheel paths against a fixed B-mode scan in SQF-VM."""
import pytest

from test_b234_field_iv import ui_source
from test_menu_death_lifecycle import execute


def test_probe_and_entry_keep_the_same_native_branches():
    # An angled silhouette and an off-center entry used to shift or remove
    # individual veins, especially the two short M-pattern branches.
    names = ("ivVeinSet", "ivVenousPhenotype", "ivUSScan", "ivUSGuidance")
    source = "".join(f"ACME_fnc_{name} = {{{ui_source(name)}}};\n" for name in names)
    execute(source.replace("finite _off", "(_off isEqualType 0)") + r'''
        private _d = missionNamespace;
        private _mapDefault = {params ["_map","_args"]; _args select 1};
        ACME_fnc_ivLimbBounds = {private _dx=0.4*((_this select 2)-0.4); [0.4+_dx,0.6+_dx]};
        ACME_fnc_ivSiteAtPoint = {"middle"};
        ACME_fnc_ivSiteData = {["front","",0.5,0.3,0.5,0.4,"AC"]};
        ACME_fnc_ivVeinCatalog = {createHashMap};
        ACME_fnc_ivSiteDifficulty = {[1]};
        ACME_fnc_ivUSPerfusion = {[0,false,85]};
        ACME_fnc_ivUSAnatomy = {[[],[],3,0.24]};
        ACME_fnc_ivUSAllowed = {true};
        uiNamespace setVariable ["ACME_IV_Patient",_patient];
        uiNamespace setVariable ["ACME_IV_View","front"];
        uiNamespace setVariable ["ACME_IV_StripHalf",0.045];
        _d setVariable ["ACME_IV_USReady",true];
        _d setVariable ["ACME_IV_USVariant",2];
        {
            private _part = _x;
            uiNamespace setVariable ["ACME_IV_BodyPart",_part];
            _d setVariable ["ACME_IV_USLock",[0.5,0.39,_part,"front","middle"]];
            {
                _patient setVariable ["ACME_iv_phenotype",_x];
                _patient setVariable ["ACME_iv_phenotypeSide",1];
                private _live = [_patient,_part,"middle",0.5,0.4] call ACME_fnc_ivVeinSet;
                private _scan = [0.5,0.39] call ACME_fnc_ivUSScan;
                private _targets = _scan select 2;
                [count _targets==count _live,"wrong branch count"] call _check;
                {
                    private _u = _x select 0;
                    private _cx = 0.5+(_u-0.5)/(_scan select 1);
                    [(_targets findIf {abs ((_x select 0)-_cx)<0.0001})>=0,"branch drift"] call _check;
                    private _guide = [_d,"middle",_u,0.43] call ACME_fnc_ivUSGuidance;
                    [(_guide param [4,[]]) isEqualTo _targets,"entry changed the locked slice"] call _check;
                } forEach _live;
                private _empty = [0.5,0.47] call ACME_fnc_ivUSScan;
                [(_empty select 2)+(_empty select 3) isEqualTo [],"phantom vein beyond strip"] call _check;
            } forEach ["n","m","separate","dominant"];
        } forEach ["leftarm","rightarm"];
    ''')


@pytest.mark.parametrize("part,site,depth", [
    ("leftarm", "middle", 0.24),
    ("rightleg", "lower", 0.22),
    ("leftleg", "middle", 0.47),
])
@pytest.mark.parametrize("recover", [True, False])
def test_wheel_commits_the_current_tip_after_an_overshoot(part, site, depth, recover):
    functions = ("ivMinigameInsertStart", "ivMinigameInsertAdvance", "ivMinigameScroll",
                 "ivUSNeedle", "ivUSClearance", "ivUSWall", "ivUSAim", "ivUSSlotFree", "ivUSCancel")
    source = "".join(f"ACME_fnc_{name} = {{{ui_source(name)}}};\n" for name in functions)
    execute(source + f'private _part="{part}"; private _tier="{site}"; private _depth={depth}; private _recover={str(recover).lower()};' + r'''
        private _d=missionNamespace;
        private _mouse=[0.5,0.5];
        private _zoneW=1; private _zoneH=1; private _pixelW=1; private _pixelH=1;
        private _clicks=0; private _write={};
        ACME_iv_cathTravel=0.1;
        ACME_fnc_ivCathGeometry={[1,1,[0,0],[0,-1]]};
        ACME_fnc_ivCathPose={[0,0,1,1]};
        ACME_fnc_ivCathTex={"frame"}; ACME_fnc_ivCathSetFrame={};
        ACME_fnc_treatmentSupplyTake={["receipt"]};
        ACME_fnc_treatmentSupplyRefund={};
        ACME_fnc_ivUSAllowed={true};
        ACME_fnc_ivUSGuidance={["B",0.5,0.4,0.1,[[0.5,_depth,0.06,0.05,0,7]]]};
        _d setVariable ["ACME_IV_USLock",[0.5,0.4,_part,"front",_tier]];
        _d setVariable ["ACME_IV_USReady",true];
        {uiNamespace setVariable ["ACME_IV_"+(_x select 0),_x select 1];} forEach [
            ["DLG",_d],["CathCtrl",_d],["BodyRect",[0,0,1,1]],["CathScale",1],
            ["Patient",_patient],["Medic",_medic],["BodyPart",_part],["View","front"],
            ["Gauge",18],["Site","upper"]
        ];
        private _guide=["entry",_d,_tier,0.5,0.4,1,0.003,0] call ACME_fnc_ivUSNeedle;
        [0.5,0.4,true,_tier,_guide select 1] call ACME_fnc_ivMinigameInsertStart;
        private _drag={
            _mouse=[0.5,0.5-_this*0.165*0.9/0.68];
            [true] call ACME_fnc_ivMinigameInsertAdvance;
        };
        private _hit={uiNamespace getVariable ["ACME_IV_InsHit",false]};
        private _frame={uiNamespace getVariable ["ACME_IV_InsFrame",0]};
        [!(call _hit),"skin entry counted as a hit"] call _check;
        (_depth-0.04) call _drag;
        [call _hit && {(call _frame)<6},"expected flashback without threading"] call _check;
        0.15 call _drag;
        [!(call _hit) && {(call _frame)<6},"overshoot retained flashback"] call _check;
        if (_recover) then {-0.15 call _drag;};
        private _tip=+(_d getVariable "ACME_IV_USTip");
        [[1] call ACME_fnc_ivMinigameScroll && {(call _frame)==7},"first notch must advance"] call _check;
        [(call _hit) isEqualTo _recover,"wheel latched a previous hit"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsSite")==_tier,"band replaced the puncture site"] call _check;
        [-1] call ACME_fnc_ivMinigameScroll;
        0.2 call _drag;
        [(call _frame)==6 && {(_d getVariable "ACME_IV_USTip") isEqualTo _tip},"wheel reversal released the bevel"] call _check;
        for "_i" from 1 to 5 do {[1] call ACME_fnc_ivMinigameScroll;};
        [(call _frame)==11,"could not complete threading"] call _check;
        [(call _hit) isEqualTo _recover,"threading changed hit or miss"] call _check;
        if (!_recover) then {[(uiNamespace getVariable "ACME_IV_StickAcc")==1,"miss accuracy lost"] call _check;};
    ''')
