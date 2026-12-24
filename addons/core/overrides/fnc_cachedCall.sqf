// ACE common's cachedCall (ace/addons/common/functions/fnc_cachedCall.sqf), with one fix.
// v1.4.1.2: current ACE stores the clear-events argument in the cache entry, but many ACE callers (medical facility
// and vehicle checks, repair, tagging, quickmount) pass only five arguments. _events is then nil, and storing it
// threw "Undefined variable in expression: _events" (fnc_cachedCall line 65) every time the self-interaction menu
// walked a condition that reaches one of those callers. The only change from ACE is the [] default for _events.
// Drop this override once ACE ships its own fix.
/*
 * Arguments:
 * 0: Parameters <ANY>
 * 1: Function <CODE>
 * 2: Namespace (any type that supports setVariable) to store the cache on <ANY>
 * 3: Cache uid <STRING>
 * 4: Max duration of the cache <NUMBER>
 * 5: Events that clear the cache <STRING or ARRAY of STRINGs> (default: [])
 *
 * Return Value:
 * Result of the function <ANY>
 */

params ["_params", "_function", "_namespace", "_uid", "_duration", ["_events", []]];

if ((_namespace getVariable [_uid, [-99999]]) select 0 < diag_tickTime) then {
    if (_events isEqualType "") then { _events = [_events]; };
    // Register the clear events only once, not again on every recompute. No events means nothing to register.
    if (_events isNotEqualTo [] && {((_namespace getVariable [_uid, []]) param [2, []]) isNotEqualTo _events}) then {
        {
            private _varName = format ["ace_common_clearCache_%1", _x];
            private _cacheList = missionNamespace getVariable _varName;

            // If there was no event handler to clear these caches, add one
            if (isNil "_cacheList") then {
                _cacheList = [];
                missionNamespace setVariable [_varName, _cacheList];

                [_x, {
                    //IGNORE_PRIVATE_WARNING ["_eventName"];
                    // _eventName is defined by CBA in the function that raises the event
                    private _varName = format ["ace_common_clearCache_%1", _eventName];
                    private _cacheList = missionNamespace getVariable [_varName, []];
                    {
                        _x call ace_common_fnc_eraseCache;
                    } forEach _cacheList;
                    missionNamespace setVariable [_varName, []];
                }] call CBA_fnc_addEventHandler;
            };

            _cacheList pushBack [_namespace, _uid];
        } forEach _events;
    };

    _namespace setVariable [_uid, [diag_tickTime + _duration, _params call _function, _events]];
};

(_namespace getVariable _uid) select 1
