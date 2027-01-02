"""Warm-state presentation, stable topology, inventory source routing and mirrored native geometry."""
import re
from pathlib import Path
import pytest
from test_menu_death_lifecycle import ROOT,adapt,execute,read
from test_b275_transfusion_presentation import presentation_setup
from test_b278_transfusion_geometry import renderer_setup,renderer_source
from test_b273_transfusion_layout import fixed_layout

BASE='4944aaa6bae41fb06a4576c925805d657d386294'

@pytest.mark.parametrize('second,tail',[(30,'.'),(31,'..'),(32,'...'),(33,'.')])
@pytest.mark.parametrize('kind',['Saline','ACME_Propofol','Magnesium'])
def test_flowing_supported_infusion_has_orange_ascii_warmer_and_native_dots(kind,second,tail):
    execute(presentation_setup()+f'''
        _secondary set [0,"{kind}"];_nowTime={second};
        private _result=[_patient,"leftarm",_secondary,"Carrier"] call ACME_fnc_transfusionBagPresentation;
        [(_result select 2)=="LW Quantum / Warming{tail}" && {{(_result select 1) isEqualTo [1,.55,.13,1]}},"flowing infusion lost orange warming status/dots"] call _check;
        private _held=[_patient,"leftarm",_primary,"Saline"] call ACME_fnc_transfusionBagPresentation;
        [!(_held select 4) && {{(_held select 2)=="LW Quantum / Inline"}},"held primary falsely claims warming"] call _check;
    ''')


def paint_function():
    source=read('paintTransfusionYBracket')
    # B316 dropped the create-on-demand _ensure helper: rails are now dialog-owned controls fetched by IDC.
    # The fixture models each rail control by its IDC, as the old _ensure stub did.
    assert source.count('apply {_display displayCtrl _x};')==2
    source=source.replace('apply {_display displayCtrl _x};','apply {_x};')
    source=source.replace('_display displayCtrl 86004','86004').replace('_display displayCtrl 86160','86160')
    source=source.replace('isNull _list','false').replace('ctrlPosition _list','(_positions get _list)')
    source=source.replace('lbSize _list','(_counts get _list)').replace('_list lbValue _row','_row').replace('_list lbValue _x','_x')
    source=source.replace('ctrlShown _list','false')
    for a,b in [('safeZoneW','1.7777778'),('safeZoneH','1'),('pixelW','(1/1920)'),('pixelH','(1/1080)')]:source=source.replace(a,b)
    from test_historical_vial_execution import map_defaults
    return 'ACME_fnc_paintTransfusionYBracket={'+map_defaults(adapt(source))+'};'


def topology_setup():
    return renderer_setup()+r'''
        _counts set [86004,2];_counts set [86129,1];_counts set [86005,0];_counts set [86145,0];_counts set [86127,0];
        ACME_fnc_transfusionCardIdentity={params ["_l","_r"];if (_r<0) exitWith {[]};["active","leftarm",true,0,if (_l==86004) then {["a","b"] select _r} else {"c"}]};
        private _a=[];_a set [9,"a"];private _b=[];_b set [9,"b"];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags",[_a,_b]];
        ACME_fnc_transfusionYRows={[[0,1],"leftarm#true#0"]};
        ACME_fnc_piggybackLine={["a","c",1]};
    '''+paint_function()

@pytest.mark.parametrize('menu',['bag','infusion',''])
def test_y_and_piggyback_rails_keep_the_same_live_endpoints_during_popovers(menu):
    execute(topology_setup()+r'''
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [missionNamespace] call ACME_fnc_paintTransfusionYBracket;
        private _before=missionNamespace getVariable "ACME_txCardEndpoints";
        private _railBefore=+(_controlValues get "86220:position");
        private _yBefore=+(_controlValues get "86184:position");
    '''+f'private _menu="{menu}";missionNamespace setVariable ["ACME_txActionMenu",_menu];'+r'''
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [missionNamespace] call ACME_fnc_paintTransfusionYBracket;
        private _after=missionNamespace getVariable "ACME_txCardEndpoints";
        // The bag menu belongs to bag "a" (row 0) and pushes bag "b" down by its two 64 px pitches.
        // Every other endpoint stays exactly where it was.
        private _push=128/1080;
        [count _after==count _before,"popover discarded a physical UID endpoint"] call _check;
        {
            private _was=_before get _x;private _now=if (_x in _after) then {_after get _x} else {[]};
            private _moved=if (_menu=="bag" && {_x=="b"}) then {_push} else {0};
            [count _now==2 && {(_now select 0)==(_was select 0)} && {abs ((_now select 1)-(_was select 1)-_moved)<.00001},"popover discarded or misplaced a physical UID endpoint"] call _check;
        } forEach ["a","b","c"];
        {[_controlValues get format["%1:show",_x],"opening actions hid a live connector"] call _check;} forEach [86184,86185,86186,86220,86221,86222,86223,86224,86225,86226,86227];
        [(_controlValues get "86220:position") isEqualTo _railBefore,"piggyback rail jumped although neither of its bags moved"] call _check;
        private _yAfter=_controlValues get "86184:position";
        [(_yAfter select 1)==(_yBefore select 1) && {abs ((_yAfter select 3)-(_yBefore select 3)-([0,_push] select (_menu=="bag")))<.00001},"Y rail did not stretch to the pushed bag"] call _check;
        [abs (((_controlValues get "86186:position") select 1)-((_after get "b") select 1))<.00001,"Y branch left its pushed bag"] call _check;
    ''')


def test_bag_pushed_out_of_view_by_an_open_menu_keeps_its_rail_without_a_branch():
    execute(topology_setup()+r'''
        _counts set [86004,4];
        ACME_fnc_transfusionCardIdentity={params ["_l","_r"];if (_r<0) exitWith {[]};["active","leftarm",true,0,if (_l==86004) then {["a","b","d","e"] select _r} else {"c"}]};
        private _bags=[];{private _bag=[];_bag set [9,_x];_bags pushBack _bag;} forEach ["a","b","d","e"];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Selection_IVBags",_bags];
        ACME_fnc_transfusionYRows={[[0,3],"leftarm#true#0"]};
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [missionNamespace] call ACME_fnc_paintTransfusionYBracket;
        [count ((missionNamespace getVariable "ACME_txCardEndpoints") get "e")==2 && {((_controlValues get "86186:position") select 2)>0},"closed menu clipped a bag that fits"] call _check;
        missionNamespace setVariable ["ACME_txActionMenu","bag"];
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [missionNamespace] call ACME_fnc_paintTransfusionYBracket;
        // Three cards fit beside the open menu, so the fourth bag leaves through the bottom edge.
        private _list=_positions get 86004;private _bottom=(_list select 1)+(_list select 3);
        [((missionNamespace getVariable "ACME_txCardEndpoints") get "e") isEqualTo [_list select 0,_bottom,true],"pushed-out bag lost its place on the line"] call _check;
        {[_controlValues get format["%1:show",_x],"open menu hid the Y connector of a pushed-out bag"] call _check;} forEach [86184,86185,86186];
        private _rail=_controlValues get "86184:position";
        [abs ((_rail select 1)+(_rail select 3)-_bottom)<.00001,"Y rail does not run to the edge the bag left through"] call _check;
        [((_controlValues get "86185:position") select 2)>0 && {((_controlValues get "86186:position") select 2)==0},"pushed-out bag kept a branch to nothing"] call _check;
    ''')


def test_removed_carrier_drops_its_endpoint_instead_of_caching_an_old_line():
    execute(topology_setup()+r'''
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        _counts set [86129,0];
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        [missionNamespace] call ACME_fnc_paintTransfusionYBracket;
        [!("c" in (missionNamespace getVariable "ACME_txCardEndpoints")),"removed carrier retained stale endpoint"] call _check;
        [!(_controlValues get "86220:show"),"orphaned piggyback rail remained"] call _check;
    ''')

@pytest.mark.parametrize('aspect',[4/3,16/9,21/9,32/9])
def test_column_pairs_are_exact_mirrors_and_share_header_list_and_action_rows(aspect):
    rects=fixed_layout();canvas=min(aspect,1.7777778)
    for a,b in [(86160,86161),(86128,86130)]:
        left,right=rects[a],rects[b]
        assert left[1:]==pytest.approx(right[1:])
        assert (left[0]+right[0]+left[2])*canvas==pytest.approx(canvas)
    # The lower lists mirror and share one top edge; each is exactly as tall as its own cards
    # (two 96 px infusion cards, five 32 px prepared cards, 8 px gaps).
    left,right=rects[86129],rects[86127]
    assert (left[0]+right[0]+left[2])*canvas==pytest.approx(canvas) and left[1:3]==pytest.approx(right[1:3])
    assert left[3]*1080==pytest.approx(2*96+8) and right[3]*1080==pytest.approx(5*32+4*8)
    # The upper lists mirror horizontally. Fluid cards start on the tab row because their pause/play
    # and menu buttons are on the cards; inventory cards start one row lower, under its tabs.
    left,right=rects[86004],rects[86145]
    assert (left[0]+right[0]+left[2])*canvas==pytest.approx(canvas) and left[2]==right[2]
    assert left[1]==rects[86214][1] and right[1]==pytest.approx(rects[86214][1]+40/1080)
    a,b=rects[86214],rects[86144]
    assert a[1:]==b[1:] and b[0]-a[0]-a[2]==pytest.approx(8/1920)
    assert rects[86005]==rects[86145]
    footer=rects[86171]
    assert footer[0]==rects[86129][0] and footer[2]==rects[86129][2] and footer[1]>rects[86129][1]+rects[86129][3]
    assert not {86003,86037}.intersection(rects)


def test_native_cards_are_centered_and_scrollbars_face_outward_without_browser_drift():
    execute(renderer_setup()+r'''
        _positions set [86004,[.125*1.7777778,.228,.212*1.7777778,.210]];
        _positions set [86005,[.663*1.7777778,.228,.212*1.7777778,.210]];
        [missionNamespace] call ACME_fnc_updateTransfusionCards;
        private _left=_controlValues get "86500:position";private _right=_controlValues get "86520:position";
        [abs ((_left select 0)+(_right select 0)+(_left select 2)-1.7777778)<.00001,"card surfaces not mirrored"] call _check;
        [(_left select 1)==(_right select 1) && {(_left select 3)>(_right select 3)},"compact fluid row lost its shared top or density"] call _check;
        private _ls=_controlValues get "86610:position";private _rs=_controlValues get "86614:position";
        [(_ls select 0)<(_left select 0) && {(_rs select 0)>(_right select 0)+(_right select 2)},"scrollbars encroach on mirrored card areas"] call _check;
    '''+'ACME_fnc_reactMedicalRect={'+renderer_source('reactMedicalRect')+'};'+r'''
        private _layout=(missionNamespace getVariable "ACME_txCardLayout") get 86004;
        private _browser=[_layout] call ACME_fnc_reactMedicalRect;
        [abs ((_browser select 0)-(_left select 0))<.00001 && {abs ((_browser select 2)-(_left select 2))<.00001},"browser and native card changed horizontal origin"] call _check;
    ''')


def switch_setup():
    source=(ROOT/'addons/circulation/functions/fnc_TransfusionMenu_SwitchTargetInventory.sqf').read_text()
    source=source[source.index('// Native button callbacks'):source.index('private _cachedItems')]
    source=source.replace('objectParent _medic','_mounted').replace('private _display = uiNamespace getVariable [QGVAR(TransfusionMenu_DLG), displayNull];','private _display=missionNamespace;').replace('_display displayCtrl 86214','86214')
    source=adapt(source,component='circulation').replace('_medic == ACM_circulation_TransfusionMenu_Target','_medic isEqualTo ACM_circulation_TransfusionMenu_Target')
    return r'''
      private _mounted=objNull;private _labels=[];ACE_player=_medic;
      ACME_fnc_controlledProvider={_medic};
      missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Medic",_medic];
      missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Target",_patient];
      ACM_circulation_TransfusionMenu_Selected_Inventory=0;
      ACME_fnc_transfusionUiSet={params ["_c","_op","_text"];_labels pushBack [_c,_text];};
    '''+'ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory={'+source+'};'


def test_inventory_source_cycles_on_one_button_and_false_refresh_does_not_advance():
    execute(switch_setup()+r'''
      [false] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
      [ACM_circulation_TransfusionMenu_Selected_Inventory==0 && {(_labels select 0 select 1)=="Inventory (Self)"},"refresh advanced or lost self source"] call _check;
      [true] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
      [ACM_circulation_TransfusionMenu_Selected_Inventory==1 && {(_labels select 1 select 1)=="Inventory (Patient)"},"button failed to select patient inventory"] call _check;
      [true] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
      [ACM_circulation_TransfusionMenu_Selected_Inventory==0,"unavailable vehicle was not skipped"] call _check;
      _mounted=uiNamespace;
      [true] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
      [true] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory;
      [ACM_circulation_TransfusionMenu_Selected_Inventory==2 && {(_labels select ((count _labels)-1) select 1)=="Inventory (Vehicle)"},"existing vehicle inventory was lost"] call _check;
    ''')


def test_inventory_click_returns_from_prepared_view_before_advancing_source():
    source=read('layoutTransfusionMenu');a=source.index('_inventoryTab ctrlAddEventHandler ["ButtonClick",{')
    a=source.index('{',a);from test_historical_core_boundaries import block_at
    callback=block_at(source,a)
    execute(r'''
      private _cycle=0;private _refresh=0;
      ACME_fnc_togglePreparedSets={uiNamespace setVariable ["ACME_preparedListMode",_this select 0];};
      ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory={_cycle=_cycle+1;};
      ACME_fnc_updateTransfusionControls={_refresh=_refresh+1;};
      uiNamespace setVariable ["ACME_preparedListMode",true];
    '''+'private _click='+callback+';'+r'''
      call _click;
      [_cycle==0 && {!(uiNamespace getVariable "ACME_preparedListMode")},"returning to inventory unexpectedly changed source"] call _check;
      call _click;
      [_cycle==1 && {_refresh==1},"inventory press did not cycle through the native handler once"] call _check;
    ''')


def test_removed_target_controls_are_inert_and_only_own_ascii_status_changes():
    source=read('layoutTransfusionMenu');assert 'forEach [86003,86037]' in source
    dialog=(ROOT/'addons/circulation/TransfusionMenu_Dialog.hpp').read_text()
    for name in ['SelectedInventoryText','SwitchTargetInventory']:
        body=dialog[dialog.index('class '+name+':'):];body=body[:body.index('};')]
        assert 'w = QUOTE(0);' in body and 'h = QUOTE(0);' in body
    assert 'LW Quantum ·' not in read('transfusionBagPresentation')
    assert 'LW Quantum / Warming' in read('transfusionBagPresentation')
    assert '[".","..","..."]' in read('transfusionBagPresentation')


def test_b301_scope_keeps_ace_clinical_inventory_custody_and_original_body_art_exact():
    import subprocess
    def baseline(path):
        return subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT)
    protected=['addons/gui','addons/acm_extended/ui/iv','addons/acm_extended/ui/transfusion']
    assert not subprocess.check_output(['git','diff','--name-only',BASE,'de71fb771a30ae4e3cc25e1c115b65e7753a47d2','--',*protected],cwd=ROOT).strip()
    native='addons/circulation/functions/fnc_TransfusionMenu_SwitchTargetInventory.sqf'
    marker=b'private _cachedItems'
    # Compare text, not checkout bytes (core.autocrlf turns LF blobs into CRLF files), and apply the later
    # one-set ACM_ -> ACME_ item-class rename to the baseline; nothing else after the marker may change.
    import re
    current_tail=(ROOT/native).read_bytes().replace(b'\r\n',b'\n').split(marker,1)[1]
    base_tail=re.sub(rb'"ACM(_[A-Z]|")',rb'"ACME\1',baseline(native).replace(b'\r\n',b'\n').split(marker,1)[1])
    assert current_tail==base_tail
    for name in ['updateTransfusionControls','updateTransfusionAccessHotspots','transfusionTagLeader','transfusionTagRect','piggybackAttachRequest','piggybackAttachLocal','reactMedicalMessage','reactMedicalValid']:
        path='addons/acm_extended/functions/fn_'+name+'.sqf'
        # Keep the historical B301 boundary for files subsequently changed
        # by blood-expiry handling and the neck access controls. The live
        # hotspot handlers, flags and geometry are covered in test_b300.
        current=(subprocess.check_output(['git','show','de71fb771a30ae4e3cc25e1c115b65e7753a47d2:'+path],cwd=ROOT)
                 if name in {'updateTransfusionControls','updateTransfusionAccessHotspots','piggybackAttachLocal'} else (ROOT/path).read_bytes())
        assert current.replace(b'\r\n',b'\n')==baseline(path).replace(b'\r\n',b'\n')  # autocrlf-neutral
    dialog='addons/circulation/TransfusionMenu_Dialog.hpp'
    from source_scan import lex,matching
    def class_block(source,name):
        fragment=source[source.index("class "+name+":"):];tokens=lex(fragment)
        start=next(i for i,t in enumerate(tokens) if t.value=="{");end=matching(tokens)[start]
        return fragment[tokens[start].offset:tokens[end].offset]
    old=baseline(dialog).decode();new=subprocess.check_output(['git','show','de71fb771a30ae4e3cc25e1c115b65e7753a47d2:'+dialog],cwd=ROOT,text=True)
    for name in ['BodyBackground','BodyBackground_IO_Torso','BodyBackground_Tourniquet_RightArm','StopTransfusionButton']:
        # Stop height follows the shared row; its handler must remain byte-exact.
        a=class_block(old,name);b=class_block(new,name)
        if name=='StopTransfusionButton':b=b.replace('0.033','0.029')
        assert a==b
