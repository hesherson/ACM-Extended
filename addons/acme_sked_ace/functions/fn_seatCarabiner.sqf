// Model the last wrist movement into the hook bowl. Both inputs use the same
// frame (litter space for drawing, world space for the owning medic's contact).
params ["_bearing","_gate","_age"];
private _turn = linearConversion [.90,1.23,_age,0,1,true];
private _reach = linearConversion [.105,.070,_bearing distance _gate,0,1,true];
_bearing vectorAdd ((_gate vectorDiff _bearing) vectorMultiply (_reach*_turn*_turn*(3-2*_turn)))
