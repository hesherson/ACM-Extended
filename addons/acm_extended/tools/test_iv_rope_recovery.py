"""Run the production reconnect decision with a detached or attached PhysX endpoint."""
from test_menu_death_lifecycle import ROOT, execute


def test_line_reattaches_only_while_detached_and_within_physical_reach():
    folder = ROOT / "addons/acm_extended/functions"
    create = (folder / "fn_ivLineCreate.sqf").read_text()
    destroy = (folder / "fn_ivLineDestroy.sqf").read_text()
    assert "ropeCreate [" in create and "ropeDestroy _rope;" in destroy
    assert destroy.index("removePerFrameHandler") < destroy.index("ropeDestroy _rope;")
    callback = create.split("private _handler = [{", 1)[1].split("}, 0.35,", 1)[0]
    for name in ("_rope", "_source", "_bag", "_fresh"):
        callback = callback.replace("isNull " + name, "(" + name + " == -1)")
    callback = (callback.replace("ropesAttachedTo _bag", "_owners")
                .replace("ropeLength _rope", "_length")
                .replace("ropeAttachTo _rope", "call _attach")
                .replace("ropeEndPosition _rope", "_endsAGL")
                .replace("AGLToASL ", "")
                .replace("diag_tickTime", "_clock")
                .replace('_rope getVariable ["ACME_ivLineBinding", []]', "_bindingInput")
                .replace('_fresh setVariable ["ACME_ivLineBinding", _binding]', "_nextBinding = _binding"))
    execute("""
        private _owners = [1]; private _length = 3; private _attached = [];
        private _attach = {_attached pushBack _this;};
        private _removed = [];
        CBA_fnc_removePerFrameHandler = {_removed pushBack (_this select 0);};
        private _resolve = { _this select 1 };
        private _tick = {""" + callback + """};
        private _outlet = [0.02,0.04,1.2];
        private _start = [0.5,0.2,0.1];
        private _spec = [1,_start,2,_outlet,3,24,"ACME_IVLine_Rope_Blood"];
        private _args = [5,_spec,_resolve,-1];
        private _clock = 1;
        private _endsAGL = [_start,_outlet];
        private _drawing = [0,0,0,5];
        private _bindingInput = [_drawing,3];
        private _nextBinding = [];
        private _newSpecs = [];
        private _retired = [];
        ACME_fnc_ivLineCreate = {_newSpecs pushBack +_this; 6};
        ACME_fnc_ivLineDestroy = {_retired pushBack (_this select 0);};
        [_args,17] call _tick;
        [count _attached == 0 && {_newSpecs isEqualTo []},"continuous connection disturbed"] call _check;
        _owners = []; [_args,17] call _tick;
        [_attached isEqualTo [[2,_outlet,[0,0,-1]]],"detached end missed its outlet"] call _check;
        _spec set [1,[50,0,0]]; [_args,17] call _tick;
        [count _attached == 1,"out-of-reach line reattached"] call _check;
        _spec set [1,_start]; _owners = [1];
        _endsAGL set [0,[10,0,0]]; [_args,17] call _tick;
        [count _newSpecs == 0,"transient solver drift caused a rebuild"] call _check;
        _clock = 2; [_args,17] call _tick;
        [_newSpecs isEqualTo [_spec] && {_retired isEqualTo [5]} && {_drawing select 3 == 6}
            && {_nextBinding isEqualTo _bindingInput},"stale simulated source failed to follow pole"] call _check;
        _spec set [2,-1]; [_args,17] call _tick;
        [_removed isEqualTo [17],"deleted bag retained worker"] call _check;
    """)
