/* Compliant vein model for the IV game. Coordinates and radii are fractions
   of the acoustic field. Only the current display retains deformation. Both
   hit testing and the scan consume these exact ellipses. No patient writes. */
params ["_d","_rest","_tip","_deficit","_arrest","_site","_probeU","_span","_locked"];
private _now = diag_tickTime;
private _history = _d getVariable ["ACME_IV_USWall",[]];
// Leave some filling even in severe shock. Arrest has the least wall support.
private _target = if (_arrest) then {1} else {0.82 * (_deficit max 0 min 1)};
private _prior = [];
private _dt = 0;
private _loss = _target;
if (count _history == 4 && {(_history select 0) == _site}) then {
    _dt = ((_now - (_history select 1)) max 0) min 2;
    _loss = _history select 2;
    _prior = _history select 3;
    // Refilling trails unloading. Elapsed time, not number of mouse events,
    // governs relaxation at a given load.
    private _tau = [0.68,0.18] select (_target > _loss);
    _loss = _target + (_loss - _target) * exp (-_dt/_tau);
};
private _next = [];
private _shapes = [];
private _press = count _tip >= 2;
{
    _x params ["_x0","_y0","_r","_height"];
    // Identify a strip by its position on the patient, not its index. The
    // order and count can change as a second branch enters the scan plane.
    private _key = _x param [5,round (100000 * (_probeU + (_x0 - 0.5) * _span))];
    private _index = _prior findIf {(_x select 0) == _key};
    private _old = if (_index < 0) then {[_key,0,0,false,0]} else {_prior select _index};
    _old params ["","_strain","_side","_buckled","_roll"];
    private _load = 0;
    private _dx = 0;
    if (_press) then {
        _dx = ((_tip select 0) - _x0) / _r;
        private _approach = linearConversion [-1.35,-0.06,((_tip select 1) - _y0) / _r,0,1,true];
        private _contact = 1 - linearConversion [0.75,1.95,abs _dx,0,1,true];
        _load = _contact * _approach * _approach;
    };
    // The leading wall folds at a higher load than it takes to keep the
    // fold. Backing off lifts it, with slower recoil in a depleted patient.
    if (_load > 0.72) then {_buckled = true;};
    if (_load < 0.34) then {_buckled = false;};
    if (_load > 0.12 && {_side == 0}) then {
        // An eccentric stick rolls the wall away. A dead-centre approach
        // follows a consistent local tissue bias, never a random miss roll.
        _side = if (abs _dx < 0.08) then {[-1,1] select ((_key mod 2) == 0)} else {[1,-1] select (_dx > 0)};
    };
    private _stress = _load * (0.14 + 0.86*_loss) * ([0.70,1] select _buckled);
    private _release = 0.13 + 0.54 * _loss;
    // Elastic response to a short, fast push must also be visible when the
    // mouse crosses the whole near wall in one frame.
    _strain = _stress max (_stress + (_strain - _stress) * exp (-_dt/_release));
    // Keep B2's vertical compliance. Fascial support limits sideways roll.
    private _shift = 0.44 * _side * _strain * (0.05 + 0.96*_loss*_loss);
    if (abs _shift >= abs _roll) then {
        _roll = _shift;
    } else {
        _roll = _shift + (_roll - _shift) * exp (-_dt/(0.11+0.22*_loss));
    };
    if (_strain < 0.025 && {_load < 0.05}) then {_side = 0;};
    _next pushBack [_key,_strain,_side,_buckled,_roll];
    private _rx = _r * (1 - 0.245*_loss + 0.075*_strain);
    private _compression = (0.49 + ([0,0.036] select _locked))*_loss + 0.14*_strain;
    private _ry = (_height - _r*_compression) max (0.14*_r);
    _shapes pushBack [_x0 + _r*_roll, _y0 + 0.09*_r*_strain, _rx, _ry, 0];
} forEach _rest;
_d setVariable ["ACME_IV_USWall",[_site,_now,_loss,_next]];
_shapes
