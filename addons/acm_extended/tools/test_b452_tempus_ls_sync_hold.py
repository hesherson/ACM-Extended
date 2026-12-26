"""B452: a synchronized shock of the Tempus LS is given only while the shock key is held, as on the real device.

The page's own shock button always worked that way; the key that the game puts over the device was a click, so the
shock stayed set after the key was let go. The game's key now sends "shockdown" and "shockup" around its click.
The SQF runs in SQF-VM, the page in node, as in test_b451_tempus_ls_controls.py.
"""
from test_b451_tempus_ls_controls import key_setup, page, source
from test_menu_death_lifecycle import execute


def test_page_the_shock_comes_on_the_r_wave_while_the_key_is_held():
    page(r'''
    const x=charged();x.g.v.rhythm='vt';x.go(.3);x.p.act({type:'SYNC'});
    x.p.c.tls.key('shockdown');x.go(.1);assert(x.p.s.syncPending);assert.equal(x.p.s.shocks,0);
    x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,1);assert(!x.p.s.syncPending);
    // letting go and the click that ends the press change nothing any more
    x.p.c.tls.key('shockup');x.p.c.tls.key('shock');x.go(.3);assert.equal(x.p.s.shocks,1);
    ''')


def test_page_letting_go_before_the_r_wave_gives_no_shock_and_says_why():
    page(r'''
    const x=charged();x.g.v.rhythm='vt';x.go(.3);x.p.act({type:'SYNC'});
    x.p.c.tls.key('shockdown');x.go(.1);assert(x.p.s.syncPending);
    x.p.c.tls.key('shockup');x.p.c.tls.key('shock');x.go(.1);
    assert(!x.p.s.syncPending);assert.equal(x.p.s.message,'HOLD SHOCK UNTIL R WAVE');
    x.p.act({type:'R_WAVE'});x.go(.5);x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,0,'the old press shocked after the key was let go');
    assert.equal(x.p.s.phase,'charged');
    // the words go away by themselves, and the charge is still there for a press that is held
    x.go(4.2);assert.equal(x.p.s.message,'READY TO SHOCK');
    x.p.c.tls.key('shockdown');x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,1);
    ''')


def test_page_a_click_alone_gives_no_synchronized_shock():
    page(r'''
    const x=charged();x.g.v.rhythm='vt';x.go(.3);x.p.act({type:'SYNC'});
    x.p.c.tls.key('shock');x.go(.1);assert(!x.p.s.syncPending);x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,0);
    // down and up in the same moment: nothing waits
    x.p.c.tls.key('shockdown');x.p.c.tls.key('shockup');x.p.c.tls.key('shock');x.go(.1);x.p.act({type:'R_WAVE'});
    assert(!x.p.s.syncPending);assert.equal(x.p.s.shocks,0);
    ''')


def test_page_without_sync_the_click_shocks_as_before_and_holding_does_nothing_more():
    page(r'''
    const x=charged();
    x.p.c.tls.key('shockdown');x.go(.1);assert.equal(x.p.s.shocks,0);assert(!x.p.s.syncPending);
    x.p.c.tls.key('shockup');x.go(.1);assert.equal(x.p.s.shocks,0);assert.equal(x.p.s.message,'READY TO SHOCK');
    x.p.c.tls.key('shock');assert.equal(x.p.s.shocks,1);
    ''')


def test_page_hands_on_the_chest_still_cancel_a_held_shock():
    page(r'''
    const x=charged();x.g.v.rhythm='vt';x.go(.3);x.p.act({type:'SYNC'});x.p.c.tls.key('shockdown');x.go(.1);assert(x.p.s.syncPending);
    x.g.v.cpr=true;x.go(.5);assert(!x.p.s.syncPending);assert.equal(x.p.s.message,'SYNC CANCELLED, CPR');
    // the key comes up afterwards: the words about CPR stay
    x.p.c.tls.key('shockup');x.go(.1);assert.equal(x.p.s.message,'SYNC CANCELLED, CPR');
    ''')


def keys(code):
    execute(key_setup() + '''
      private _sent={_js apply {_x select 1}};
    ''' + code)


def test_the_key_tells_the_page_when_it_goes_down_and_comes_up():
    keys('''
      [_key,"down"] call ACME_fnc_tempusLsKey;
      [(call _sent) isEqualTo ["tls.key('shockdown')"],str (call _sent)] call _check;
      [_key,"up"] call ACME_fnc_tempusLsKey;
      // (the pointer leaves the key after that: it is not let go twice)
      [_key,"exit"] call ACME_fnc_tempusLsKey;
      [(call _sent) isEqualTo ["tls.key('shockdown')","tls.key('shockup')"],str (call _sent)] call _check;
      [_key] call ACME_fnc_tempusLsKey;
      [(call _sent) isEqualTo ["tls.key('shockdown')","tls.key('shockup')","tls.key('shock')"] && {_texts isEqualTo []},str (call _sent)] call _check;
      // the pointer only crosses the key: nothing is sent
      _js=[];[_key,"exit"] call ACME_fnc_tempusLsKey;[_js isEqualTo [],"a key that was not down came up"] call _check;
    ''')


def test_a_refusal_is_told_once_by_the_click():
    keys('''
      _armed=false;
      [_key,"down"] call ACME_fnc_tempusLsKey;
      [_js isEqualTo [] && {_texts isEqualTo []},"the press already said it"] call _check;
      [_key,"up"] call ACME_fnc_tempusLsKey;
      [_js isEqualTo [],"a key that was refused came up"] call _check;
      [_key] call ACME_fnc_tempusLsKey;
      [_texts isEqualTo ["Not charged"] && {_js isEqualTo []},str _texts] call _check;
    ''')


def test_the_click_after_a_shock_that_was_given_while_held_says_nothing():
    keys('''
      [_key,"down"] call ACME_fnc_tempusLsKey;
      // the R wave came: the charge is spent
      _armed=false;
      [_key,"up"] call ACME_fnc_tempusLsKey;
      [_key] call ACME_fnc_tempusLsKey;
      [_texts isEqualTo [],"it said: "+str _texts] call _check;
      [(call _sent) isEqualTo ["tls.key('shockdown')","tls.key('shockup')"],str (call _sent)] call _check;
      // the next click is a new press and is told again
      [_key] call ACME_fnc_tempusLsKey;
      [_texts isEqualTo ["Not charged"],str _texts] call _check;
    ''')


def test_a_press_that_ended_beside_the_key_is_forgotten():
    keys('''
      [_key,"down"] call ACME_fnc_tempusLsKey;
      // the pointer slides off the key while it is held: the wait ends, and no click follows
      [_key,"exit"] call ACME_fnc_tempusLsKey;
      [(call _sent) isEqualTo ["tls.key('shockdown')","tls.key('shockup')"],str (call _sent)] call _check;
      // the charge is lost later; a click without a press of its own (the keyboard) is told why nothing happens
      _armed=false;
      [_key] call ACME_fnc_tempusLsKey;
      [_texts isEqualTo ["Not charged"],"the refusal was swallowed: "+str _texts] call _check;
    ''')


def test_the_pointer_left_the_key_after_the_shock_was_given():
    keys('''
      [_key,"down"] call ACME_fnc_tempusLsKey;
      // the R wave came while the key was held: the charge is spent. Then the pointer slips off the key and back
      _armed=false;
      [_key,"exit"] call ACME_fnc_tempusLsKey;
      [_key,"up"] call ACME_fnc_tempusLsKey;
      [_key] call ACME_fnc_tempusLsKey;
      [_texts isEqualTo [],"a shock that was given was called not charged: "+str _texts] call _check;
      [(call _sent) isEqualTo ["tls.key('shockdown')","tls.key('shockup')"],str (call _sent)] call _check;
    ''')


def test_the_key_of_the_game_is_held_and_let_go():
    load = source('tempusLsUiOnLoad')
    for event in ('"MouseButtonDown", { if ((_this select 1) == 0) then { [_this select 0, "down"] call ACME_fnc_tempusLsKey }; false }',
                  '"MouseButtonUp", { if ((_this select 1) == 0) then { [_this select 0, "up"] call ACME_fnc_tempusLsKey }; false }',
                  '"MouseExit", { [_this select 0, "exit"] call ACME_fnc_tempusLsKey; false }'):
        assert load.count(event) == 1, event
    assert 'if (_target == "shock") then {' in load
    assert '"Shock. With SYNC on, hold it until the shock is given"' in load
