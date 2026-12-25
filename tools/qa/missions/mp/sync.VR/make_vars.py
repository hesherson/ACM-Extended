"""Writes vars.sqf: how every variable name of the mod is sent, read from the source.

    python make_vars.py [--ace <folder with unpacked ACE addons>] [--explain NAME]

Run it again after a change in the addons. Without --ace the names that only ACE writes come from ACE_NAMES below.
Classes:
  PUBLIC  some code writes it with a public flag or through ACME_fnc_setVarNet. All machines must agree.
  AGED    public, but sent only now and then. The number is the longest wait in seconds that the source allows.
  LOCAL   every writer in the source keeps it on one machine. A difference is meant.
A name that is in no list is compared like a public one, and reported as unknown.
"""
import argparse, collections, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ADDONS = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', 'addons'))

# Read by hand (writers of both kinds, or a flag that is worked out at run time). name: (class, seconds or reason)
VITAL = 20      # fnc_handleUnitVitals.sqf sends the vital signs every 10 to 20 s
HAND = {
    'ace_medical_bloodVolume': ('AGED', VITAL), 'ace_medical_heartRate': ('AGED', VITAL),
    'ace_medical_bloodPressure': ('AGED', VITAL), 'ace_medical_spo2': ('AGED', VITAL),
    'ace_medical_peripheralResistance': ('AGED', VITAL), 'ace_medical_painSuppress': ('AGED', VITAL),
    'ace_medical_pain': ('AGED', VITAL), 'ace_medical_oxygenDemand': ('LOCAL', 'owner'),
    'ACM_circulation_Blood_Volume': ('AGED', VITAL), 'ACM_circulation_Plasma_Volume': ('AGED', VITAL),
    'ACM_circulation_Saline_Volume': ('AGED', VITAL), 'ACM_circulation_Platelet_Count': ('AGED', VITAL),
    'ACM_circulation_Calcium_Count': ('AGED', VITAL), 'ACM_circulation_Overload_Volume': ('AGED', VITAL),
    'ACM_circulation_TransfusedBlood_Volume': ('AGED', VITAL),
    'ACM_circulation_HemolyticReaction_Volume': ('AGED', VITAL),
    'ACM_circulation_IV_Bags_FreshBloodEffect': ('AGED', VITAL),
    'ACM_breathing_Hemothorax_Fluid': ('AGED', VITAL), 'ACM_breathing_RespirationRate': ('AGED', VITAL),
    'ACME_circulatingVolume': ('AGED', VITAL), 'ACME_resp_neuralRR': ('AGED', VITAL),
    'ACME_resp_deliveredRR': ('LOCAL', 'owner'), 'ACME_hypo_temp': ('AGED', VITAL),
    # whole tables, exact on the owner, sent at a fixed pace
    # read by the owner's own loops only (2026-12-24, after the first whole run)
    'ace_dragging_canDrag': ('LOCAL', 'screen'), 'ace_dragging_canCarry': ('LOCAL', 'screen'),   # ACE sets it on players' machines only
    'ACM_airway_AirwayObstructionVomit_Count': ('LOCAL', 'owner'), 'ACME_sked_fallUntil': ('LOCAL', 'clock'),
    'ACME_nrb_lastSpontaneousO2Breath': ('LOCAL', 'clock'), 'ACME_aspiration_state': ('AGED', 10),   # fn_aspirationTick.sqf: every 10 s
    'ace_medical_treatment_inMedicalFacilityCache': ('LOCAL', 'cache'),   # each machine asks for itself
    'ACME_nrb_lastO2Uptake': ('LOCAL', 'clock'), 'ACME_juncLeakNext': ('LOCAL', 'clock'),
    'ace_medical_statemachine_cardiacArrestTimeLeft': ('LOCAL', 'owner'),
    'ACME_airwayWork': ('LOCAL', 'clock'),      # who works in the airway, for 1 to 3 s; two at once settle it by the end time
    'ACME_circ_State': ('AGED', 10), 'ACME_tbi_State': ('AGED', 1), 'ACME_tbi_ownerState': ('LOCAL', 'owner'),
    'ACM_circulation_IV_Bags': ('AGED', 1), 'ACME_infusion_BagMedications': ('AGED', 1),
    'ACME_infusion_HasBagMedications': ('AGED', 1), 'ACME_medicationDriveQueue': ('AGED', 10),
    # while a drip runs, every ten seconds (fnc_sendMedications.sqf); a push at once
    'ace_medical_medications': ('AGED', 10), 'ACME_medicationAdmitted': ('AGED', 10), 'ACME_medicationGenerations': ('AGED', 10),
    # (their end is sent, and all of it by the owner who loses him)
    'ACME_vent_fightHRAdjust': ('LOCAL', 'owner'), 'ACME_vent_fightResistAdjust': ('LOCAL', 'owner'),
    'ACME_vent_mlPerKg': ('LOCAL', 'owner'),   # only cleared for everybody
    'ACME_yFlushJobs': ('AGED', 2), 'ACME_sug_spent': ('AGED', 2), 'ACME_adenosineEpisodes': ('AGED', 2),
    'ACME_medicationReceiptsB14': ('AGED', 2),
    'ACM_breathing_BVM_lastBreath': ('AGED', 6), 'ACM_breathing_BVM_lastBreathOxygen': ('AGED', 6),   # fnc_setRuntimeState.sqf: every 5 s
    'ACME_circ_salineGivenMl': ('AGED', 180),   # sent every 5 mL (a slow drip: over half a minute), and by the owner who loses him
    # kept by the owner for its own loops: when it looks again, what it sent last, its handles
    'ace_medical_blood_nextTime': ('LOCAL', 'clock'), 'ACME_nrb_o2Pending': ('LOCAL', 'owner'),
    'ACM_circulation_AED_PFH': ('LOCAL', 'handle'),      # each machine's own worker (-1 and nothing both mean: none)
    'ACM_disability_TourniquetEffects_Necrosis': ('LOCAL', 'owner'),            # told to the others only at a new stage,
    'ACM_disability_TourniquetEffects_Necrosis_Threshold': ('LOCAL', 'owner'),  # a machine that takes over goes on from there
    # read by the owner's own loop only, told to the others for a take-over after a step of 0.25 l and of 0.005
    'ACME_hypo_cumLoss': ('LOCAL', 'owner'), 'ACME_preox_reserve': ('LOCAL', 'owner'),
    'ACM_CBRN_Filter_State': ('LOCAL', 'owner'), 'ACME_sucRunSince': ('LOCAL', 'clock'),
    'ACM_breathing_Pneumothorax_PFH': ('LOCAL', 'handle'), 'ACME_chestAccess_vestPFH': ('LOCAL', 'handle'),
    'ACME_CS_vestPFH': ('LOCAL', 'handle'), 'ACME_bvmFacilityCache': ('LOCAL', 'cache'),
    'ACM_breathing_ForkStatePublished': ('LOCAL', 'cache'), 'ACM_breathing_ForkStatePublishOwner': ('LOCAL', 'cache'),
    'ACM_circulation_ForkStatePublished': ('LOCAL', 'cache'), 'ACM_circulation_ForkStatePublishOwner': ('LOCAL', 'cache'),
    'ACM_core_AceState_ForkPublished': ('LOCAL', 'cache'), 'ACM_core_AceState_ForkPublishOwner': ('LOCAL', 'cache'),
    'ACM_core_TargetVitals_ForkPublished': ('LOCAL', 'cache'), 'ACM_core_TargetVitals_ForkPublishOwner': ('LOCAL', 'cache'),
    # drawn or heard by each machine for itself
    'ACME_CS_sealRevisions': ('LOCAL', 'server'),
    'ACME_thora_bloodDecals': ('LOCAL', 'screen'), 'ACME_vent_sndLoopAt': ('LOCAL', 'screen'),
    'ACME_vent_sndSrc': ('LOCAL', 'screen'), 'ACME_vent_breathAcc': ('LOCAL', 'owner'),
    'ACME_vent_breathTimes': ('LOCAL', 'owner'), 'ACME_vent_manualBreathT': ('LOCAL', 'owner'),
    'ACME_vent_manualBreathTimes': ('LOCAL', 'owner'), 'ACME_vent_booted': ('LOCAL', 'screen'),
    'ACME_patientAnimSpeedToken': ('LOCAL', 'token'), 'ACME_obtunded_wakeStimGraceUntil': ('LOCAL', 'clock'),
    'ACM_circulation_ReversibleCardiacArrest_PFH': ('LOCAL', 'handle'),
    'ACM_circulation_CardiacArrest_PFH': ('LOCAL', 'handle'),
    'ACM_airway_AirwayObstructionVomit_PFH': ('LOCAL', 'handle'),
    'ACM_circulation_CardiacArrest_TargetRhythm': ('LOCAL', 'owner'),
    'ACM_core_KnockOut_State': ('LOCAL', 'owner'), 'ace_medical_lastWakeUpCheck': ('LOCAL', 'clock'),
    'ace_medical_damage_storedBurnDamage': ('LOCAL', 'owner'), 'ACME_hang_Start': ('LOCAL', 'clock'),
    'ace_dogtags_dogtagData': ('LOCAL', 'screen'),
    # flag worked out at run time, true in every caller that ends an episode
    'ACME_narcStore': ('PUBLIC', 0), 'ACME_YLines': ('PUBLIC', 0), 'ACME_vent_shunt': ('PUBLIC', 0),
    'ACME_obtunded': ('PUBLIC', 0), 'ACME_obtunded_posture': ('PUBLIC', 0), 'ACME_roc_paralyzed': ('PUBLIC', 0),
}
# written through a function that is given the name as text (fn_nrbStateCommit, fn_ettAirwayStateCommit,
# fn_thoraSideStateCommit, fn_thoraOutputStateCommit, fn_roc*StateCommit, fn_blastLungEpisodeCommit, fn_resusCommit)
for _n in '''ACME_nrb_on ACME_nrb_hasO2 ACME_nrb_delivering ACME_ETT_Inserted ACME_ETT_CuffInflated ACME_ETT_Secured
ACME_ETT_Unsecured ACME_thora_outputMl ACME_thora_outputPerHour ACME_thora_outputStart ACME_thora_outputHist
ACME_thora_fluidSeen ACME_roc_awarenessEvent ACME_roc_awarenessAt ACME_roc_awarenessSeconds ACME_roc_awakeDwell
ACME_roc_awakeResistAdd ACME_roc_postROSCGraceUntil ACME_hrDrive_roc ACME_blastLung_Onset ACME_blastLung_Time
ACME_blastLung_exposures ACME_resus_cpr ACME_resus_bvm ACME_eq_pro ACME_eq_ls ACME_eq_accu'''.split():
    HAND[_n] = ('PUBLIC', 0)
for _s in ('left', 'right'):
    for _f in 'incision incisionscore prep infection open ribtarget site tube sealed closed'.split():
        HAND[f'ACME_thora_{_f}_{_s}'] = ('PUBLIC', 0)
for _n in 'Propofol Rocuronium Opioid Midazolam'.split():
    HAND[f'ACME_hcMed_rapid{_n}'] = ('AGED', 1)
HAND_PREFIX = [('acm_circulation_aed_', 'LOCAL', 'screen'), ('acme_junc_packstamp_', 'LOCAL', 'clock'),
               ('acme_clock_', 'LOCAL', 'clock'), ('acme_slice_', 'LOCAL', 'clock'), ('acme_net_', 'LOCAL', 'cache'), ('acme_reconcile', 'LOCAL', 'clock'), ('acm_cbrn_', 'AGED', VITAL),
               # ACE's own: how hot a rifle is on the machine of the one who holds it
               ('ace_overheating_', 'LOCAL', 'owner'), ('ace_oldvalue_', 'LOCAL', 'owner')]
# of the defibrillator only what each client draws or beeps for itself; the rest is classed by its writers
AED_DRAWN = re.compile(r'(?i)display|last|refresh|ekgrhythm|porhythm|corhythm|updatestep|monitor_')
# names only ACE itself writes with a public flag (ACE 3.21.4)
ACE_NAMES = '''ace_isunconscious ace_medical_tourniquets ace_medical_openwounds ace_medical_bandagedwounds
ace_medical_stitchedwounds ace_medical_woundbleeding ace_medical_hemorrhage ace_medical_inpain ace_medical_fractures
ace_medical_bodypartdamage ace_medical_incardiacarrest ace_medical_medications ace_medical_ivbags
ace_medical_occludedmedications ace_medical_triagelevel ace_medical_triagecard ace_medical_islimping
ace_medical_cpr_provider ace_medical_deathblocked ace_medical_causeofdeath ace_medical_lastdamagesource
ace_medical_lastinstigator ace_dragging_isdragging ace_dragging_iscarrying ace_dragging_draggedobject
ace_dragging_carriedobject ace_dragging_candrag ace_dragging_cancarry ace_iscaptive ace_captives_ishandcuffed
ace_medical_statemachine_cardiacarresttimeleft'''.split()
ACE_LOCAL = '''ace_medical_vitals_lasttimeupdated ace_medical_vitals_lastmomentvaluessynced ace_medical_lastwakeupcheck
ace_medical_statemachine_cardiacarresttimelastupdate ace_medical_engine_effectimportance ace_common_effect_forcewalk
ace_common_effect_blocksprint ace_common_effect_setcaptive ace_common_effect_blockdamage ace_medical_feedback_effectunconscioustimeout
ace_medical_engine_hitpoints ace_medical_engine_animlocked ace_interact_menu_atcache ace_common_playerowner
ace_advanced_fatigue_ae1reserve ace_advanced_fatigue_ae2reserve ace_advanced_fatigue_anreserve
ace_advanced_fatigue_animhandler ace_advanced_fatigue_respiratoryrate ace_movement_totalload ace_goggles_condition
ace_interact_menu_selfactions ace_missileguidance_gps_actionsadded ace_nametags_flagscache
ace_nametags_drawparameters ace_medical_status_killed ace_common_oldvisibility
ace_medical_handledamageehid ace_action_defaultaction'''.split()

REASON = [
    ('handle', r'pfh|handle|worker|_eh\b|eh$|keyids|draw3d|_id$'),
    ('cache', r'net|cache|publish|sig$|sync|sent'),
    ('screen', r'_sk_|_tx|menu|display|panel|_field|draw|cam|rect|_mc_|decal|snd|sfx|monitor|_ui_'),
    ('token', r'token|epoch|gen$|generation|serial|busy|lock|session|req'),
    ('clock', r'last|next|until|at$|time|stamp|tick|acc$|start|since|clock|_t$|_t0$'),
]


def reason(n):
    for k, p in REASON:
        if re.search(p, n, re.I):
            return k
    return 'owner'


def comp(addon):
    p = f'{ADDONS}/{addon}/script_component.hpp'
    if os.path.exists(p):
        m = re.search(r'#define COMPONENT (\w+)', open(p, encoding='utf-8').read())
        if m:
            return m[1]
    return None


def macros():
    out = {}
    t = open(ADDONS + '/main/script_macros.hpp', encoding='utf-8').read()
    for m in re.finditer(r'#define (VAR_\w+)\s+QACEGVAR\((\w+),(\w+)\)', t):
        out[m[1]] = f'ace_{m[2]}_{m[3]}'
    for m in re.finditer(r'#define (VAR_\w+)\s+QEGVAR\((\w+),(\w+)\)', t):
        out[m[1]] = f'ACM_{m[2]}_{m[3]}'
    return out


def resolve(e, c, pre, vm):
    e = e.strip()
    m = re.fullmatch(r'"([^"]*)"', e) or re.fullmatch(r"'([^']*)'", e)
    if m:
        return m[1]
    for rx, f in ((r'Q{0,2}GVAR\((\w+)\)', lambda m: f'{pre}_{c}_{m[1]}'),
                  (r'Q{0,2}EGVAR\((\w+),\s*(\w+)\)', lambda m: f'{pre}_{m[1]}_{m[2]}'),
                  (r'Q{0,2}ACEGVAR\((\w+),\s*(\w+)\)', lambda m: f'ace_{m[1]}_{m[2]}')):
        m = re.fullmatch(rx, e)
        if m:
            return f(m)
    if e in vm:
        return vm[e]
    m = re.match(r'format \["([^"]*)"', e)
    if m:
        return re.sub(r'%\d', '*', m[1])
    m = re.match(r'\(?"([^"]+)"\s*\+', e)
    if m:
        return m[1] + '*'
    return None


def parts_at(s, i):
    d, out, cur, q, j = 0, [], '', None, i
    while j < len(s):
        ch = s[j]
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in '"\'':
            q = ch
            cur += ch
        elif ch in '[({':
            d += 1
            if d > 1:
                cur += ch
        elif ch in '])}':
            d -= 1
            if d == 0:
                out.append(cur)
                return out
            cur += ch
        elif ch == ',' and d == 1:
            out.append(cur)
            cur = ''
        else:
            cur += ch
        j += 1
    return out


def strip(s):
    s = re.sub(r'/\*.*?\*/', lambda m: '\n' * m[0].count('\n'), s, flags=re.S)
    return re.sub(r'(?<!:)//[^\n]*', '', s)


def scan(folder, pre, vm, out):
    for dp, _, fn in os.walk(folder):
        for f in fn:
            if not f.endswith(('.sqf', '.hpp', '.cpp')):
                continue
            p = os.path.join(dp, f).replace('\\', '/')
            rel = p[len(folder) + 1:]
            a = rel.split('/')[0]
            c = comp(a) if pre == 'ACM' else a[4:]
            s = strip(open(p, encoding='utf-8', errors='replace').read())
            for m in re.finditer(r'(\S+)\s+setVariable\s*\[', s):
                if re.search(r'(ui|mission|local|parsing|profile)Namespace', m[1]):
                    continue
                q = parts_at(s, m.end() - 1)
                n = resolve(q[0], c, pre, vm)
                if n:
                    flag = q[2].strip() if len(q) > 2 else 'none'
                    out[n].append((flag, rel, s.count('\n', 0, m.start()) + 1, 0))
            for m in re.finditer(r'\bcall\s+ACME_fnc_setVarNet(Approx)?\b', s):
                k = s.rfind('[', 0, m.start())
                # walk back to the bracket that opens this argument list
                d, j = 0, m.start() - 1
                while j > 0:
                    if s[j] in ')]}':
                        d += 1
                    elif s[j] in '[({':
                        d -= 1
                        if d == 0:
                            break
                    j -= 1
                q = parts_at(s, j)
                n = resolve(q[1], c, pre, vm) if len(q) > 1 else None
                if not n:
                    continue
                age = 0
                if m[1]:
                    try:
                        age = float(q[4])
                    except (IndexError, ValueError):
                        age = 5
                    age = age or 5
                out[n].append(('NETA' if m[1] else 'NET', rel, s.count('\n', 0, m.start()) + 1, age))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ace')
    ap.add_argument('--explain')
    a = ap.parse_args()
    W = collections.defaultdict(list)
    vm = macros()
    scan(ADDONS.replace('\\', '/'), 'ACM', vm, W)
    # names set through the two module-state functions: "name" keys mapped to a variable, sent once per change
    for mod in ('circulation', 'breathing'):
        p = f'{ADDONS}/{mod}/functions/fnc_setRuntimeState.sqf'
        t = strip(open(p, encoding='utf-8').read())
        for m in re.finditer(r'\[(QE?GVAR\([^)]*\)|"\w+"),\s*_value\]\s*call _publish', t):
            W[resolve(m[1], mod, 'ACM', vm)].append(('NET', f'{mod}/functions/fnc_setRuntimeState.sqf', 0, 0))
    if a.ace:
        scan(a.ace.replace('\\', '/').rstrip('/'), 'ace', vm, W)
    if a.explain:
        for n in W:
            if n.lower() == a.explain.lower():
                for r in W[n]:
                    print(*r)
        return
    pub, aged, loc, star = set(), {}, {}, []
    for n in ACE_NAMES:
        pub.add(n)
    for n in ACE_LOCAL:
        loc[n] = reason(n)
    for n, rows in W.items():
        l = n.lower()
        if not l.startswith(('acm', 'ace')):
            continue
        if n in HAND:
            continue
        flags = {r[0] for r in rows}
        if 'NETA' in flags:
            k, v = 'AGED', max(r[3] for r in rows)
        elif flags - {'none', 'false'}:
            k, v = 'PUBLIC', 0
        else:
            k, v = 'LOCAL', reason(l)
        for p, pk, pv in HAND_PREFIX:
            if l.startswith(p) and not (p == 'acm_circulation_aed_' and not AED_DRAWN.search(l)):
                if pk == 'LOCAL' or k != 'LOCAL':       # (a chemical value with only local writers stays local)
                    k, v = pk, pv
        if '*' in l:
            pre = l.split('*')[0]
            if len(pre) > 7:
                star.append((pre, k, v))
            continue
        if k == 'PUBLIC':
            pub.add(l)
        elif k == 'AGED':
            aged[l] = v
        elif l not in pub:
            loc[l] = v
    for p, pk, pv in HAND_PREFIX:
        if pk != 'AGED':
            star.append((p, pk, pv))
    for n, (k, v) in HAND.items():
        l = n.lower()
        pub.discard(l); aged.pop(l, None); loc.pop(l, None)
        if k == 'PUBLIC':
            pub.add(l)
        elif k == 'AGED':
            aged[l] = v
        else:
            loc[l] = v
    for l in list(loc):
        if l in pub:
            del loc[l]

    def wrap(items):
        out, line = [], '   '
        for it in items:
            if len(line) + len(it) > 150:
                out.append(line)
                line = '   '
            line += ' ' + it + ','
        out.append(line)
        return '\n'.join(out).rstrip(',')
    best = {'acme_serum_': ('AGED', 10)}   # fn_circHandle.sqf builds these names once, away from where it sends them
    for p, k, v in star:
        if p not in best or best[p][0] == 'LOCAL':
            best[p] = (k, v)
    groups = collections.defaultdict(list)
    for l, r in loc.items():
        groups[r].append(l)
    with open(os.path.join(HERE, 'vars.sqf'), 'w', newline='\n') as f:
        f.write('// Written by make_vars.py from the source. Do not edit by hand: change the table in make_vars.py.\n')
        f.write('// Sent to every machine: all copies must agree.\n')
        f.write('SYN_vPublic = [\n' + wrap(f'"{x}"' for x in sorted(pub)) + '\n];\n')
        f.write('// Sent only now and then: [name, longest wait in seconds].\n')
        f.write('SYN_vAged = [\n' + wrap(f'["{x}",{aged[x]:g}]' for x in sorted(aged)) + '\n];\n')
        f.write('// Kept on one machine on purpose: [why, names].\n')
        f.write('SYN_vLocal = [\n' + ',\n'.join(
            f'["{r}", [\n' + wrap(f'"{x}"' for x in sorted(groups[r])) + '\n]]' for r in sorted(groups)) + '\n];\n')
        f.write('// Names that are built at run time: [first part, class, seconds or why].\n')
        f.write('SYN_vStart = [\n' + wrap(
            f'["{p}","{k}",{v if isinstance(v, (int, float)) else chr(34) + v + chr(34)}]'
            for p, (k, v) in sorted(best.items(), key=lambda t: (-len(t[0]), t[0]))) + '\n];\n')
    print(f'names in the source {len(W)}; public {len(pub)}, aged {len(aged)}, local {len(loc)}, built {len(best)}')


if __name__ == '__main__':
    sys.exit(main())
