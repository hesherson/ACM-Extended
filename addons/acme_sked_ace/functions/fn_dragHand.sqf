params ["_medic",["_handBone","lefthand"]];
// Across the curled fingers, rather than across the rescuer's torso.
// Place the sleeve through both finger curls. The knuckles alone sit
// behind the grip and their line has a different slope.
private _curlCentre = {
    private _prefix = _handBone+_this;
    private _base = _medic selectionPosition [_prefix+"1",1];
    private _fold = _medic selectionPosition [_prefix+"3",1];
    if ([0,0,0] in [_base,_fold]) exitWith {[]};
    (_base vectorAdd _fold) vectorMultiply 0.5
};
private _index = "index" call _curlCentre;
private _pinky = "pinky" call _curlCentre;
private _axis = (vectorDirVisual _medic) vectorCrossProduct (vectorUpVisual _medic);
private _hold = _medic selectionPosition _handBone;
if (_index isNotEqualTo [] && {_pinky isNotEqualTo []} && {_index distance _pinky > 0.02}) then {
    _axis = vectorNormalized (_medic vectorModelToWorldVisual (_pinky vectorDiff _index));
    _hold = (_index vectorAdd _pinky) vectorMultiply 0.5;
} else {
    // Vanilla uniforms expose the hand marker but no individual fingers.
    // Measured in the animated marker's axes from both ends of the
    // closed glove and centred between the index and little fingers.
    (_medic selectionVectorDirAndUp [_handBone,"Memory"]) params ["_forward","_up"];
    private _side = _forward vectorCrossProduct _up;
    if (vectorMagnitude _side > 0.5) then {
        // Arma's right-hand Memory marker has a different origin and basis.
        // Both offsets locate the centre of the finger curl in the visible mesh.
        private _offset = [[.017,.0044,.0309],[-.0722,-.0530,.0403]] select (_handBone == "righthand");
        _hold = ((_hold vectorAdd (_side vectorMultiply (_offset#0))) vectorAdd (_forward vectorMultiply (_offset#1))) vectorAdd (_up vectorMultiply (_offset#2));
        private _across = ((_forward vectorMultiply 0.9997) vectorAdd (_side vectorMultiply 0.0216)) vectorDiff (_up vectorMultiply 0.0115);
        _axis = vectorNormalized (_medic vectorModelToWorldVisual _across);
    };
};
private _hand = _medic modelToWorldVisualWorld _hold;
[_hand,_axis]
