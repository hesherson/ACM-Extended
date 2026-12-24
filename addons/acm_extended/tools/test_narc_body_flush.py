"""Exercise a sealed flush starting from an unarmed Narc Box Body Map.

Display controls and engine transport are stand-ins. The selection, site click,
supply reservation, exact line identity and medication queue run in SQF-VM.
"""
import pytest

from test_bounded_flush_patient_context import setup, source
from test_bounded_staged_push_contracts import contains
from test_menu_death_lifecycle import F, execute, read


def button_setup():
    return setup() + '''
        uiNamespace setVariable ["ACME_SK_SelFlush",""];
        uiNamespace setVariable ["ACME_SK_Route","im"];
        uiNamespace setVariable ["ACME_SK_DiscardArmedId","saved"];
        private _previews=[];
        ACME_fnc_skDynamicLayout={};
        ACME_fnc_skCarouselRender={_previews pushBack (uiNamespace getVariable ["ACME_SK_SelFlush",""]);};
        ACME_fnc_skToggleFlush={''' + source('skToggleFlush') + '};'


def test_visible_control_reaches_the_flush_handler_and_preparation_stays_separate():
    inject = read('skInject')
    assert 'class skToggleFlush {};' in (F.parent / 'config.cpp').read_text()
    assert contains(inject, 'private _flushBtn = _display ctrlCreate ["ACME_SK_PulseButton", 84159];')
    assert contains(inject, '_flushBtn ctrlAddEventHandler ["ButtonClick", {_this call ACME_fnc_skToggleFlush;}];')
    assert contains(inject, '_flushList ctrlAddEventHandler ["LBSelChanged", {_this call ACME_fnc_skPickFlush}];')
    assert contains(read('skDynamicLayout'), '[84158, _flushRect], [84159, _flushRect]')
    assert contains(read('skBuildHotspots'), '_flushBtn ctrlShow _showFlush;')
    for name in ('skClose', 'skSetView', 'skInject'):
        assert contains(read(name), 'uiNamespace setVariable ["ACME_SK_SelFlush",""];')


def test_highlight_tracks_the_current_catheter_even_without_a_prepared_syringe():
    # Record the tint applied to the access icon in place of the native drawing command.
    hot = source('skBuildHotspots')
    marker = hot[hot.index('private _needsFlush'):hot.index('_uv params')]
    marker = marker.replace('_image ctrlSetTextColor _tint;', '_color = _tint;')
    execute(button_setup() + 'ACME_fnc_medicationLineIdentity={' + source('medicationLineIdentity') + '};' + '''
        _patient setVariable ["ACM_circulation_IV_Placement",[[],[],[0,2,0],[0,2,0]]];
        _patient setVariable ["ACM_circulation_IO_Placement",[0,0,2]];
        private _pending=[["leftarm","Adenosine_IV",1,true,"Adenosine",1,[1,0,2]]];
        private _have=true; private _image=missionNamespace; private _show=false;
        private _vascularColor=[0,1,0,1];
        ACME_fnc_a11yColor={_this select 0};
        private _marked={
            params ["_part","_site"];
            private _color=[];
    ''' + marker + '''
            _color isEqualTo "warning"
        };
        [["leftarm",1] call _marked,"queued line was not marked"] call _check;
        [!(["rightarm",1] call _marked),"marked a different limb"] call _check;
        [!(["leftarm",-1] call _marked),"marked IO for an IV push"] call _check;
        _patient setVariable ["ACME_medicationLineGenerations",createHashMapFromArray [["leftarm:1",1]]];
        [!(["leftarm",1] call _marked),"marked a replacement catheter"] call _check;
    ''')


def test_arm_and_cancel_do_not_consume_a_flush_or_change_prepared_syringes():
    execute(button_setup() + '''
        [_ctrl] call ACME_fnc_skToggleFlush;
        [(uiNamespace getVariable "ACME_SK_Route")=="vascular","flush left IM selected"] call _check;
        [(uiNamespace getVariable "ACME_SK_PendingInjection") isEqualTo [],"staged push survived"] call _check;
        [(uiNamespace getVariable "ACME_SK_DiscardArmedId")=="","discard confirmation survived"] call _check;
        [_ctrl] call ACME_fnc_skToggleFlush;
        [_previews isEqualTo ["ACME_SalineFlush_10",""],"preview did not follow selection"] call _check;
        [_stock==2 && {_requests isEqualTo []},"toggle spent stock or treated"] call _check;
        [(_medic getVariable "ACME_narcStore") isEqualTo ["untouched"],"changed store"] call _check;
    ''')


@pytest.mark.parametrize('denial', [
    '_stock=0;',
    '_clickedDisplay=profileNamespace;',
    'uiNamespace setVariable ["ACME_SK_CloseEpoch",2];',
    'uiNamespace setVariable ["ACME_SK_View","syringe"];',
    '_drawDisplay setVariable ["ACME_SK_Return",[1]];',
    'uiNamespace setVariable ["ACME_SK_TagEditMode",true];',
    'uiNamespace setVariable ["ACME_SK_InjectionBusy",true];',
    'uiNamespace setVariable ["ACME_SK_CarouselBusy",true];',
])
def test_unavailable_flush_preserves_staged_action(denial):
    execute(button_setup() + denial + '''
        [_ctrl] call ACME_fnc_skToggleFlush;
        [(uiNamespace getVariable "ACME_SK_SelFlush")=="" && {_previews isEqualTo []},"invalid arm"] call _check;
        [(uiNamespace getVariable "ACME_SK_Route")=="im","unexpected route change"] call _check;
        [(uiNamespace getVariable "ACME_SK_PendingInjection") isEqualTo ["leftarm",0,"vascular"],"lost staged push"] call _check;
    ''')


@pytest.mark.parametrize('site', [1, -1], ids=['iv', 'io'])
def test_flush_after_last_syringe_delivers_only_the_clicked_line(site):
    functions = ('medicationLineIdentity', 'medicationEscrowCommit', 'medicationLineLocal', 'medicationRequest')
    # SQF-VM has no engine network ID or finite command. All doses here are finite.
    code = ''.join('ACME_fnc_' + name + '={' + source(name) + '};' for name in functions)
    code = code.replace('netId _medic', '"medic"').replace('finite (_x select 1)', '((_x select 1) isEqualType 0)')
    execute(button_setup() + code + f'private _clicked={site};' + '''
        private _delivered=[];
        private _saline=[];
        ACME_fnc_clinicalEpoch={1};
        ACME_fnc_ownerRegister={};
        ACME_fnc_ownerDispatch={(_this select 2) call ACME_fnc_medicationLineLocal;};
        ACME_fnc_medicationRouteAllowed={true};
        ACME_fnc_medicationLineBloodBusy={false};
        ACME_fnc_medicationLineFraction={1};
        ACME_fnc_medicationLeak={};
        ACME_fnc_ioPainResponse={};
        ace_medical_treatment_fnc_addToTriageCard={};
        ace_medical_treatment_fnc_medicationLocal={_delivered pushBack [_this select 2,_this select 6 select 0];};
        ACM_circulation_fnc_setRuntimeState={_saline append (_this select 1);};
        missionNamespace setVariable ["ACME_flushReqMeds",["Adenosine","Amiodarone"]];
        _patient setVariable ["ACM_circulation_IV_Placement",[[],[],[0,2,0]]];
        _patient setVariable ["ACM_circulation_IO_Placement",[0,0,1]];
        _patient setVariable ["ACME_medicationLineGenerations",createHashMapFromArray [["leftarm:1",4],["leftarm:-1",5]]];
        [_medic,_patient,"leftarm",[["Adenosine_IV",1,true,"Adenosine"]],"administer",1] call ACME_fnc_medicationRequest;
        [_medic,_patient,"leftarm",[["Amiodarone_IV",1,true,"Amiodarone"]],"administer",-1] call ACME_fnc_medicationRequest;
        [count (_patient getVariable "ACME_pendingFlush")==2 && {_delivered isEqualTo []},"push did not queue"] call _check;
        _stock=1;
        _medic setVariable ["ACME_narcStore",[]];
        [_ctrl] call ACME_fnc_skToggleFlush;
        _ctrl setVariable ["ACME_SK_Target",["leftarm",_clicked,9000,true]];
        [_ctrl] call ACME_fnc_skSiteClick;
        private _expected=if (_clicked==1) then {"Adenosine_IV"} else {"Amiodarone_IV"};
        [_delivered isEqualTo [[_expected,_clicked]],"wrong medication or site"] call _check;
        private _left=_patient getVariable "ACME_pendingFlush";
        [count _left==1 && {(_left select 0 select 5)!=_clicked},"other line lost its dose"] call _check;
        [_saline isEqualTo [["salineVolume",0.01]],"incorrect flush volume"] call _check;
        [_stock==0 && {count _removedItems==1} && {_staged isEqualTo []},"incorrect debit or staged a syringe"] call _check;
        [_previews isEqualTo ["ACME_SalineFlush_10",""],"empty flush preview stayed armed"] call _check;
    ''')
