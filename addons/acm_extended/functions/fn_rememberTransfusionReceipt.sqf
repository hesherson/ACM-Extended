// Store a completed request with a bounded insertion-order replay window.
params ["_scope", "_name", "_cache", "_id", "_value", "_limit"];
private _orderName = _name + "Order";
private _order = _scope getVariable _orderName;
if (isNil "_order") then {
    // An existing cache predating the order list has no recoverable chronology.
    // Keep its entries ahead of every request observed after migration.
    _order = keys _cache;
    _order sort true;
};
if !(_id in _cache) then {_order pushBack _id;};
_cache set [_id, _value];
while {count _order > _limit} do {_cache deleteAt (_order deleteAt 0);};
_scope setVariable [_orderName, _order];
_scope setVariable [_name, _cache];
