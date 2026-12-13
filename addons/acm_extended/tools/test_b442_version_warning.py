"""B442 (2026-12-13): a player on a server with another ACM Extended version gets a notice they must accept after 5
seconds, over a tiled ACME/OUTDATED watermark that is up only with the notice and fades out once it is accepted, saying the author takes no responsibility for an outdated server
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


def test_watermark_is_tiled_logo_pattern_only_while_the_notice_is_up_then_fades():
    fn = code((EXT / "functions/fn_versionWarning.sqf").read_text(encoding="utf-8"))
    assert "acme_outdated_tile_ca.paa" in fn and (EXT / "ui/acme_outdated_tile_ca.paa").is_file()
    # (no watermark that lives on for the whole mission)
    assert "CBA_fnc_addPerFrameHandler" not in fn.split("ACME_versionNoticeOpen = {")[0]
    assert "_x ctrlSetFade 1; _x ctrlCommit 3;" in fn
    assert "call ACME_versionWatermarkFade;" in fn
    # (while the notice is up the watermark is drawn in the notice's own display before the panel, so the panel is on
    # top whatever the engine's order of title layers and displays; the title layer only carries the fade)
    notice = fn.split("ACME_versionNoticeOpen = {")[1]
    assert notice.index("[_display] call ACME_versionWatermarkDraw;") < notice.index('private _panel = ')
    fade = fn.split("ACME_versionWatermarkFade = {")[1].split("ACME_versionNoticeOpen = {")[0]
    assert fade.index('cutRsc ["ACME_VersionWatermark"') < fade.index("[_display] call ACME_versionWatermarkDraw;")
    assert "[{call ACME_versionWatermarkFade; _this closeDisplay 1;}" in fn
