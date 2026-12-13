// ACME eFAST (dev only): multiplayer sync, every frame on a machine that shows somebody else's scan.
// NOT TESTED in this round (multiplayer; see fn_efastSyncInit.sqf). Returns quietly on anything unexpected.
//
// Runs from one EachFrame mission handler that ACME_fnc_efastSyncRecv adds with the first entry of
// ACME_EFAST_syncMap; removes that handler itself when the map is empty. Per entry:
//  - removed (probe and phone deleted) on "end", when the medic or the casualty is null, or 2 s without a packet;
//  - the probe is placed between the last two packets by the times they came, so it shows the place one send
//    interval late and moves evenly; when the two came more than 0.5 s apart it is put at the newer one at once.
//    The place is kept in the casualty's model space and turned into the world with the Visual commands every
//    frame, so the probe stays on this machine's own copy of the casualty;
//  - the reach pose: see the note at the gesture check below.
//
// The entry (THE SAME LIST IS IN fn_efastSyncRecv.sqf, with what each slot holds: keep the two alike)
#define EFS_PROBE 0
#define EFS_PHONE 1
#define EFS_MED 2
#define EFS_CAS 3
#define EFS_TIP 4
#define EFS_P0 5
#define EFS_P1 6
#define EFS_LAST 7
#define EFS_REACH 8
#define EFS_REACHT 9
#define EFS_GNEXT 10
#define EFS_COUNT 11
#define EFS_END 12
#define EFS_PSI 13
#define EFS_HIDDEN 14

private _map = missionNamespace getVariable ["ACME_EFAST_syncMap", 0];
if (hasInterface && {_map isEqualType createHashMap}) then {
    private _now = diag_tickTime;
    private _drop = [];
    {
        private _e = _y;
        private _probe = _e select EFS_PROBE;
        private _med = _e select EFS_MED;
        private _cas = _e select EFS_CAS;
        if ((_e select EFS_END) || {isNull _med} || {isNull _cas} || {(_now - (_e select EFS_LAST)) > 2}) then {
            _drop pushBack _x;
        } else {
            private _p1 = _e select EFS_P1;
            if (!isNull _probe && {_p1 isNotEqualTo []}) then {
                private _pos = _p1 select 1; private _dir = _p1 select 2; private _up = _p1 select 3;
                private _p0 = _e select EFS_P0;
                if (_p0 isNotEqualTo []) then {
                    private _t1 = _p1 select 0;
                    private _gap = _t1 - (_p0 select 0);
                    // two packets in one frame, or a pause: the newer place at once
                    if (_gap > 0.001 && {_gap <= 0.5}) then {
                        private _k = (_now - _t1) / _gap;
                        if (_k < 1) then {
                            _k = _k max 0;
                            private _j = 1 - _k;
                            _pos = ((_p0 select 1) vectorMultiply _j) vectorAdd (_pos vectorMultiply _k);
                            private _u = ((_p0 select 3) vectorMultiply _j) vectorAdd (_up vectorMultiply _k);
                            if ((vectorMagnitude _u) > 0.01) then {_up = vectorNormalized _u;};
                            // the y axis between the two, then square to the z axis again
                            private _d = ((_p0 select 2) vectorMultiply _j) vectorAdd (_dir vectorMultiply _k);
                            _d = _d vectorDiff (_up vectorMultiply (_d vectorDotProduct _up));
                            if ((vectorMagnitude _d) > 0.01) then {_dir = vectorNormalized _d;};
                        };
                    };
                };
                // proof 2's EFP_put: the model's own point "tip" at the skin point, its y axis along dir, z along up
                private _wp = _cas modelToWorldVisualWorld _pos;
                private _wd = _cas vectorModelToWorldVisual _dir;
                private _wu = _cas vectorModelToWorldVisual _up;
                private _ws = _wd vectorCrossProduct _wu;
                private _tip = _e select EFS_TIP;
                _probe setPosWorld (_wp vectorDiff (((_ws vectorMultiply (_tip select 0)) vectorAdd (_wd vectorMultiply (_tip select 1))) vectorAdd (_wu vectorMultiply (_tip select 2))));
                _probe setVectorDirAndUp [_wd, _wu];
                if (_e select EFS_HIDDEN) then {
                    _probe hideObject false;
                    _e set [EFS_HIDDEN, false];
                };
            };
            // The reach pose. The scan core plays it with playActionNow on the medic's own machine, and the mod
            // counts on that command being seen everywhere (acme_gloves fn_examGlovesGesture.sqf says its effect
            // is global), so normally there is nothing to do here. The mod's held gestures are all the same sent
            // again to the other machines, which switch their copy only when it shows something else
            // (fn_hangBagGesture.sqf, fn_initHangBagRuntime.sqf; switchGesture is seen on the calling machine only,
            // fn_seizureGestureSync.sqf). The same safety net here, looked at twice a second and only once a pose
            // has stood for 0.4 s, so a pose that did arrive is never started again.
            if (_now >= (_e select EFS_GNEXT)) then {
                _e set [EFS_GNEXT, _now + 0.5];
                private _reach = _e select EFS_REACH;
                if (_reach >= 0 && {!local _med} && {(_now - (_e select EFS_REACHT)) > 0.4}) then {
                    private _state = format ["ACME_EFAST_R%1", _reach];
                    if ((toLowerANSI (gestureState _med)) != (toLowerANSI _state)) then {
                        _med switchGesture [_state, 0, 1, false];
                    };
                };
            };
        };
    } forEach _map;

    {
        private _e = _map deleteAt _x;
        if (!isNil "_e") then {
            private _med = _e select EFS_MED;
            {
                if (!isNull _x) then {detach _x; deleteVehicle _x;};
            } forEach [_e select EFS_PHONE, _e select EFS_PROBE];
            // the scan core ends the pose on the medic's own machine; where this machine's copy still holds one
            // (a switchGesture there, or one made by the safety net above), end it the way the mod does
            if (!isNull _med && {!local _med} && {((toLowerANSI (gestureState _med)) find "acme_efast_") == 0}) then {
                _med switchGesture ["GestureEmpty", 0, 0.1, false];
            };
            if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {
                diag_log text format ["ACME_EFAST| sync: scan of %1 no longer shown (end %2, last packet %3 s ago)", _med, _e select EFS_END, (round ((_now - (_e select EFS_LAST)) * 10)) / 10];
            };
        };
    } forEach _drop;
};

// nothing left to show (or nothing to show it on): the handler goes, ACME_fnc_efastSyncRecv adds it again
if (!(_map isEqualType createHashMap) || {(count _map) == 0}) then {
    private _eh = missionNamespace getVariable ["ACME_EFAST_syncFrameEH", -1];
    if (_eh isEqualType 0 && {_eh >= 0}) then {removeMissionEventHandler ["EachFrame", _eh];};
    ACME_EFAST_syncFrameEH = -1;
};
