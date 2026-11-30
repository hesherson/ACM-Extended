// Drag admission already checks the object's cargo, ownership and configured mass limit.
params ["_object"];
!isNull _object && {simulationEnabled _object} && {!(_object isKindOf "CAManBase")}
