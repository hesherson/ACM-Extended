// Test-only addon for hidden runs with the 10th SFG mods (never shipped): their configs raise "Warning Message"
// boxes that would wait for a click forever on the test window station. Every RscMsgBox logs its text and closes itself.
class CfgPatches {
    class ts10_fix {
        units[] = {};
        weapons[] = {};
        requiredVersion = 0.1;
        requiredAddons[] = {"A3_Ui_F"};
    };
};
class RscMsgBox {
    onLoad = "[""onLoad"",_this,""RscMsgBox"",'GUI'] call (uinamespace getvariable 'BIS_fnc_initDisplay'); diag_log text ('TS10FIX|msgbox|' + str ((allControls (_this select 0)) apply {ctrlText _x})); (_this select 0) spawn {uiSleep 0.05; _this closeDisplay 1;};";
};
class CfgFunctions {
    class TS10FIX {
        class fix {
            class closer {
                preStart = 1;
                file = "\ts10_fix\closer.sqf";
            };
        };
    };
};
