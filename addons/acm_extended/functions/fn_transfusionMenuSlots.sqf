/* An open action menu is part of its own card: the card grows downward by whole card pitches and the
 * cards after it move down with it. The list keeps its height, so it shows that many cards fewer and
 * always keeps the menu's card in view. Pure slot math shared by the card renderer and the layout, so
 * the menu, the cards and the line connectors can never disagree.
 * Returns [offset, rows (one per pool slot, -1 = unused), slot of the menu's card, pitches the menu takes]. */
params ["_count","_capacity",["_offset",0],["_selected",-1],["_span",1]];
_span = (_span max 0) min ((_capacity - 1) max 0);
private _window = [_count,_capacity - _span,_offset,_selected,true] call ACME_fnc_transfusionCardWindow;
private _rows = +(_window select 1);
private _slot = if (_selected < 0) then {0} else {(_rows find _selected) max 0};
for "_unused" from 1 to _span do {_rows pushBack -1;};
[_window select 0,_rows,_slot,_span]
