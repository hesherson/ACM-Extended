/*
 * B439: whether a thing hangs on another one, directly or through what it hangs on (at most four links): the straps
 * of a Talon in a wheeled carrier's clamps hang on the Talon, which sits on the carrier's seat point, which is fixed on
 * the carrier (until B437 two links reached the carrier; the seat point is a third).
 * Arguments: 0: the thing, 1: the other one. Returns: bool.
 */
params ["_object", "_base"];
private _on = attachedTo _object;
private _links = 0;
while {!isNull _on && {_on isNotEqualTo _base} && {_links < 4}} do {_on = attachedTo _on; _links = _links + 1;};
!isNull _on && {_on isEqualTo _base}
