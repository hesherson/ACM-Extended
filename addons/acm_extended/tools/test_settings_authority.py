from collections import Counter
from functools import lru_cache
from pathlib import Path
import re

from test_b451_options_have_readers import KNOWN

ROOT = Path(__file__).resolve().parents[1]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8-sig", errors="strict")


def _setting_array(text: str, name: str) -> str:
    needle = f'"{name}"'
    idx = text.find(needle)
    assert idx >= 0, f"missing setting: {name}"
    start = text.rfind("[", 0, idx)
    assert start >= 0

    depth = 0
    in_string = False
    in_line_comment = False
    in_block_comment = False
    i = start
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue
        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 2
            else:
                i += 1
            continue
        if in_string:
            if ch == '"' and nxt == '"':
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == "/" and nxt == "/":
            in_line_comment = True
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True
            i += 2
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
        i += 1

    raise AssertionError(f"unterminated setting array: {name}")


def _top_level_parts(array_text: str) -> list[str]:
    body = array_text[1:-1]
    parts: list[str] = []
    start = 0
    square = curly = paren = 0
    in_string = False
    in_line_comment = False
    in_block_comment = False

    i = 0
    while i < len(body):
        ch = body[i]
        nxt = body[i + 1] if i + 1 < len(body) else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue
        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 2
            else:
                i += 1
            continue
        if in_string:
            if ch == '"' and nxt == '"':
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == "/" and nxt == "/":
            in_line_comment = True
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True
            i += 2
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue

        if ch == "[":
            square += 1
        elif ch == "]":
            square -= 1
        elif ch == "{":
            curly += 1
        elif ch == "}":
            curly -= 1
        elif ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "," and square == 0 and curly == 0 and paren == 0:
            parts.append(body[start:i].strip())
            start = i + 1
        i += 1

    parts.append(body[start:].strip())
    return parts


def setting_scope(text: str, name: str) -> int:
    parts = _top_level_parts(_setting_array(text, name))
    assert len(parts) >= 6, f"setting has no explicit CBA scope: {name}"
    assert parts[5] in {"0", "1", "2"}, (name, parts[5])
    return int(parts[5])


def _all_setting_names(text: str) -> list[str]:
    return [
        m.group(1)
        for m in re.finditer(
            r'\[\s*"(ACME_[^"]+)"\s*,\s*"(?:CHECKBOX|SLIDER|LIST|EDITBOX|COLOR)"',
            text,
        )
    ]


def test_true_client_preferences_are_local_only_and_non_overridable():
    pre = read("XEH_preInit.sqf")
    extra = read("XEH_settings.hpp")

    pre_client = [
        "ACME_hc_descriptors",
        "ACME_iv_uiScaleV3",
        "ACME_iv_bruiseMaxAlpha",
        "ACME_iv_bruiseBoost14",
        "ACME_iv_palpModel",
        "ACME_iv_phenotypeForce",
        "ACME_iv_dotSize",
        "ACME_iv_prepDabAlpha",
        "ACME_iv_prepDabSize",
        "ACME_iv_prepHoldSec",
        "ACME_iv_prepFadeSec",
        "ACME_infusion_clampScrollStep",
        "ACME_infusion_clampScrollInvert",
        "ACME_infusion_clampSfxEnabled",
        "ACME_debug_enabled",
        "ACME_hang_useRope",
        "ACME_perf_tubePhysics",
        "ACME_perf_tubeBudgetMs",
        "ACME_seizure_animEnabled",
    ]
    extra_client = [
        "ACME_a11y_colorblindMode",
        "ACME_a11y_bvmVentCircle",
        "ACME_a11y_bvmVentInflateSec",
        "ACME_a11y_menuLeftAlign",
        "ACME_menuNestEnabled",
        "ACME_menuColorHeaders",
        "ACME_a11y_colorblindStrength",
        "ACME_bloodTypeLock",
        "ACME_motion_interpolate",
        "ACME_motion_interpolationTime",
        "ACME_minigameNV_focusBlur",
    ]

    for name in pre_client:
        assert setting_scope(pre, name) == 2, name
    for name in extra_client:
        assert setting_scope(extra, name) == 2, name


def test_shared_gameplay_settings_are_global_only():
    pre = read("XEH_preInit.sqf")
    for name in [
        "ACME_obtunded_autoEnable",
        "ACME_iv_prepMarksToClean",
        "ACME_iv_fossaSpread",
        "ACME_hc_medications",
        "ACME_sys_tbi",
        "ACME_sys_junc",
        "ACME_allowThoracostomy",
        "ACME_skillMedicationPreparation",
    ]:
        assert setting_scope(pre, name) == 1, name


def test_no_acme_setting_uses_ambiguous_overridable_scope_zero():
    # CBA scope 0 means local but mission/server-overridable. ACME intentionally uses only:
    # 1 = shared gameplay, 2 = genuinely client-owned presentation/accessibility.
    pre = read("XEH_preInit.sqf")
    extra = read("XEH_settings.hpp")
    for text in (pre, extra):
        names = _all_setting_names(text)
        assert names
        for name in names:
            assert setting_scope(text, name) in (1, 2), name


REPO = ROOT.parents[1]
REGISTERED = re.compile(r'(?:"(\w+)"|QGVAR\((\w+)\))\s*,\s*"(?:SLIDER|CHECKBOX|LIST|EDITBOX|TIME|COLOR)"')
NAMES = re.compile(r"\bQ?(?:(EGVAR)\((\w+),(\w+)\)|(GVAR)\((\w+)\))|\b(ACM\w+)", re.I)


@lru_cache(maxsize=1)
def _sources() -> dict[str, str]:
    """Every script and header of the mod, by its path under addons, without comments."""
    out = {}
    addons = REPO / "addons"
    for path in addons.glob("*/**/*"):
        if path.suffix in (".sqf", ".hpp", ".cpp", ".h"):
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
            out[path.relative_to(addons).as_posix()] = re.sub(r"(?m)(^|\s)//.*$", "", text)
    return out


@lru_cache(maxsize=1)
def _registered() -> frozenset[str]:
    """The full variable name of every setting the mod adds to the addon options."""
    return frozenset(plain or f"ACM_{path.split('/')[0]}_{macro}"
                     for path, text in _sources().items() if '"SLIDER"' in text or '"CHECKBOX"' in text or '"LIST"' in text
                     for plain, macro in REGISTERED.findall(text))


def test_every_setting_does_something():
    # 2026-12-24: 15 sliders and boxes stood in the addon options that nothing read any more.
    uses: Counter[str] = Counter()
    for path, text in _sources().items():
        addon = path.split("/")[0]
        for far, far_addon, far_name, near, near_name, plain in NAMES.findall(text):
            uses[(f"ACM_{far_addon}_{far_name}" if far else f"ACM_{addon}_{near_name}" if near else plain).lower()] += 1
    settings = _registered()
    assert len(settings) > 300
    # (KNOWN: the few whose value goes on through their own script, with the reason)
    unread = sorted(name for name in settings if uses[name.lower()] < 2 and name not in KNOWN)  # 1 is its own registration
    assert not unread, unread


def test_start_up_code_does_not_write_a_second_value_for_a_setting():
    # CBA sets every setting again one frame after postInit, so a number in the start-up code never counts and only
    # misleads (herniation stages read 360 s there and played with 240 s). The setting's default is the one number.
    settings = _registered()
    settings = {name.lower() for name in settings}
    twice = [(path, name) for path, text in _sources().items() if "/functions/" in path
             for name in re.findall(r"(?mi)^[ \t]*(ACME_\w+)[ \t]*=[^=]", text) if name.lower() in settings]
    assert not twice, twice
