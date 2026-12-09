/*
 * B426: the wheeled carrier's rolling sound for a wheel speed (fn_cartSoundLocal.sqf), as a vehicle's tyre sound: silent
 * below a creep, then rising smoothly in volume and pitch with the speed, levelling off at a jog. Loose ground is
 * quieter than a hard floor. Mirrored in tools/carrier_sound_sim.py.
 * Arguments: 0: axle speed over the ground (m/s), 1: hard ground. Returns: [playSound3D volume (0: silent), pitch].
 */
params ["_speed", "_hard"];
// silent below 0.12 m/s (a pivot on the spot, a stop), fully in by 0.5 m/s (smoothstep)
private _in = (((_speed - 0.12) / 0.38) max 0) min 1;
_in = _in * _in * (3 - 2 * _in);
private _pace = (_speed / 2.5) min 1;
private _volume = 0.07 * ([0.6, 1] select _hard) * _in * (0.35 + 0.65 * _pace);
[[0, _volume] select (_in > 0), 0.95 + 0.3 * ((_speed / 2.5) min 1.2)]
