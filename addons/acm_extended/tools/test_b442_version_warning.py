"""B442 (2026-12-13): a player on a server with another ACM Extended version gets a gigantic watermark for the whole
mission and a notice they must accept after 5 seconds, saying the author takes no responsibility for an outdated server
(mavis: "MASSIVE with a gigantic obnoxious water mark ... a timer over 5 seconds that makes them accept")."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / "addons/acm_extended"


def code(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def test_registered_and_titles_resource():
    cfg = (EXT / "config.cpp").read_text(encoding="utf-8")
    assert "class versionWarning {};" in cfg
    assert "class ACME_VersionWatermark {" in cfg


def test_handshake_reply_calls_it_only_on_a_version_or_build_difference():
    rec = code((EXT / "functions/fn_networkCompatReceive.sqf").read_text(encoding="utf-8"))
    reply = rec[rec.index('case "reply"'):]
    assert "call ACME_fnc_versionWarning;" in reply
    assert "_srvVer != _myVer || {_srvBuild != _myBuild}" in reply


def test_warning_is_local_once_per_mission_with_a_five_second_accept():
    fn = code((EXT / "functions/fn_versionWarning.sqf").read_text(encoding="utf-8"))
    assert "if (!hasInterface || {missionNamespace getVariable [\"ACME_versionWarningShown\", false]}) exitWith {};" in fn
    for networked in ("remoteExec", "publicVariable", "globalEvent", "serverEvent", ", true]"):
        assert networked not in fn, networked
    assert "diag_tickTime + 5" in fn and "_button ctrlEnable false;" in fn
    assert "(_this select 1) == 1" in fn
    assert "does not accept any responsibility" in fn
    assert "cutRsc [\"ACME_VersionWatermark\"" in fn
