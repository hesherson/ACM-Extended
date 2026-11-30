// Bone and local skin offset for ACM's IV site (upper/middle/lower, or left/right EJ) or IO.
params ["_part", "_site", "_iv"];
private _side = ["Left", "Right"] select (_part in ["rightarm", "rightleg"]);
private _sign = [-1, 1] select (_side == "Right");
switch (_part) do {
    case "head": {["Neck", [[-0.048, 0.048] select (_site == 1), 0.035, 0.02]]};
    case "body": {["Spine3", [0, 0.12, 0.02]]};
    case "leftarm";
    case "rightarm": {
        if (!_iv) exitWith {[_side + "Arm", [0.045 * _sign, 0.035, 0]]};
        switch (_site) do {
            case 0: {[_side + "ArmRoll", [-0.035 * _sign, 0.025, 0]]};
            case 2: {[_side + "Hand", [0.018 * _sign, 0.018, 0.015]]};
            default {[_side + "ForeArm", [0, 0.035, 0]]};
        }
    };
    case "leftleg";
    case "rightleg": {
        if (!_iv) exitWith {[_side + "Leg", [-0.025 * _sign, 0.045, -0.035]]};
        switch (_site) do {
            case 0: {[_side + "UpLeg", [-0.055 * _sign, 0.035, -0.18]]};
            case 2: {[_side + "Foot", [0, 0.06, 0.025]]};
            default {[_side + "Leg", [0, -0.055, 0]]};
        }
    };
    default {["", [0, 0, 0]]};
}
