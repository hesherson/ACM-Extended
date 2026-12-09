"""Run the chart formatter on the same component rows accepted by patient-owner settlement."""
from pathlib import Path

from b281_flight_fixture import execute
from test_historical_vial_execution import map_defaults


def test_medication_chart_components_and_access():
    functions = Path(__file__).resolve().parents[1] / "functions"
    # The VM implements native maps but lacks Arma's getOrDefault command.
    program = """
        private _mapDefault = {
            params ["_map","_args"];
            _args params ["_key","_default"];
            if (_key in _map) then {_map get _key} else {_default}
        };
    """
    for function in ("bodyPartName", "ivVeinCatalog", "ivLogSite", "skSiteName", "formatDose", "medicationLogText"):
        source = (functions / f"fn_{function}.sqf").read_text()
        program += f"ACME_fnc_{function} = {{{map_defaults(source)}}};\n"
    execute(program + """
        private _same = [["Midazolam_IV",5,true,"long recipe"],["Midazolam_IV",5,true,"long recipe"]];
        private _epi = [["Epinephrine_IV",0.01,true,"B13_MEASURED_EPI"]];
        private _mix = [["Ketamine_IV",5,true,"ketofol"],["Propofol_IV",1,true,"ketofol"]];
        private _format = ACME_fnc_medicationLogText;
        [([_same,"rightarm",1,true] call _format) isEqualTo ["10mg Midazolam","Right Arm"],"split vials"] call _check;
        missionNamespace setVariable ["ACME_hc_descriptors",true];
        [([_epi,"rightarm",1,true] call _format) isEqualTo ["10mcg Push-dose Epinephrine","R AC"],"measured epi"] call _check;
        [([_mix,"head",0,true] call _format) isEqualTo ["5mg Ketamine + 1mg Propofol","L EJ"],"mixed syringe"] call _check;
        [([_same,"body",-1,true] call _format) isEqualTo ["10mg Midazolam","Sternal FAST1 IO"],"IO"] call _check;
        [([_same,"rightarm",-1,false] call _format) isEqualTo ["10mg Midazolam","Right Arm"],"IM"] call _check;
    """)
