// ACE normally uses native lifeState. On a stretcher ACE can incapacitate the
// patient before the native fall is permitted, and treatments must see the same state.
params ["_unit"];
lifeState _unit in ["HEALTHY", "INJURED"] && {!(_unit getVariable ["acme_sked_deferredFall", false])}
