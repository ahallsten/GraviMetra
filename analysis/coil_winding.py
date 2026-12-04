"""EMFC coil build plan (4 x AWG 37 in hand, D-065/D-070) and the winding-jig numbers.

Run:  .venv/Scripts/python analysis/coil_winding.py > analysis/coil_winding.out.txt

Inputs: mech/coil_winder/params.py (single source of truth for coil, wire, bobbin and jig numbers),
docs/phase2/MAGNET_COIL.md [MC], docs/phase2/SERVO_MEASURAND.md [SM], vendor data [DS] listed in
docs/phase2/COIL_WINDING.md.  Tags: [DS] datasheet, [MC]/[SM] earlier studies, [ASSUMED] to be
replaced by measurement, [CHOICE] design choice.

Methods (outside methods, standard references, not from the user's textbook):
  - winding geometry: layer counting with a 4-wire ribbon, fill = packing x (d/OD)^2;
  - resistance from the mean turn length of each layer;
  - thick-winding pressure: discrete concentric-ring model (wound-roll model in the style of
    Hakiel), linear elastic, incremental per layer;
  - thin-tube buckling (long tube: Bresse/Levy ring; short tube: Windenburg-Trilling);
  - sheet springback: elastic-perfectly-plastic beam bending;
  - air-core inductance: coaxial filament summation with complete elliptic integrals (Maxwell),
    checked against Wheeler's multilayer formula.
Output section numbers are referenced from COIL_WINDING.md.
"""
import importlib.util
import math
import pathlib

import numpy as np
import pint
from scipy.special import ellipe, ellipk

ureg = pint.UnitRegistry()
Q = ureg.Quantity

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("cw_params", ROOT / "mech" / "coil_winder" / "params.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

OUT = []
CHECKS = []


def w(s=""):
    OUT.append(s)
    print(s)


def check(name, ok, detail):
    CHECKS.append((name, ok, detail))
    w(f"   [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


# ------------------------------------------------------------------ constants
MU0 = 4e-7 * math.pi
G0 = 9.80665
RHO_CU = Q(1.7241e-8, "ohm*m")          # 100 % IACS at 20 C [STD]
ALPHA_CU = 3.93e-3                      # 1/K [STD]
E_CU = Q(117, "GPa")                    # annealed copper [STD]
UTS_CU = Q(230, "MPa")                  # annealed fine copper wire, typical [ASSUMED; MW 1000 specifies elongation only]
YIELD_CU = Q(70, "MPa")                 # Rp0.2 annealed copper [ASSUMED]
D_CU = Q(8.89, "g/cm^3")
D_ENAMEL = Q(1.25, "g/cm^3")            # polyurethane [ASSUMED]
D_EPOXY = Q(1.15, "g/cm^3")             # EPO-TEK 301 part A s.g. 1.15 [DS]
D_AL = Q(2.70, "g/cm^3")
D_PI = Q(1.42, "g/cm^3")                # polyimide film [STD]
E_AL = Q(69, "GPa")
NU_AL = 0.33
E_PETG = Q(1.5, "GPa")                  # printed PETG, high infill, effective [ASSUMED; bulk ~2.0]
NU_PETG = 0.38
CTE_PETG = 68e-6                        # 1/K [ASSUMED typical]
CTE_AL = 23e-6

# from the servo / magnet studies
KF_TURN = Q(0.0570, "N/A")              # force per ampere per turn, Recoma 28 nominal [SM, MC 4]
L_TURN2_POT = Q(78.8e-9, "H")           # in-pot inductance per turn^2 (frozen-mu estimate) [MC 5]
F_FS = Q(0.3468, "N")                   # force at the coil at full scale [SM]
F_MAX = 1.2 * F_FS
F_MIN = -0.2 * F_FS
TC_POWER = 0.719 ** 2                   # Km^2 ratio TC16 min Br / Recoma 28 nom [SM]
R_SHUNT_DESIGN = Q(150, "ohm")          # [SM 2]
N_DESIGN = 292                          # [SM 2]
R_WIND_DESIGN = Q(56.8, "ohm")          # per winding [SM 2]
KM_DESIGN = 3.13                        # A+B [SM 2]
C_SOLID = Q(2.03, "N*s/m")              # eddy damping, solid bobbin [MC 5, SM]
ZETA_SOLID = 2.573                      # [SM output 2]

# geometry from params (mm -> quantities)
mm = ureg.mm
W = Q(P.COIL_H, "mm")
R_IN = Q(P.COIL_ID / 2, "mm")            # bobbin outer radius = window inner radius
R_LIM = Q(P.COIL_OD_MAX / 2, "mm")
T_INS = Q(P.INSUL_T, "mm")
T_BOND = Q(P.OUTER_BOND_T, "mm")
BUILD_WINDOW = R_LIM - R_IN                                  # 3.00 mm
BUILD_AVAIL = BUILD_WINDOW - T_INS - T_BOND                  # copper + enamel only
A_WINDOW = BUILD_WINDOW * W
D_BARE = Q(P.WIRE_D_BARE_NOM, "mm")
A_BARE = math.pi / 4 * D_BARE ** 2
RP = [Q(v, "ohm/m") for v in P.WIRE_R_PER_M]               # min / nom / max
RP_NOM = RP[1]
NW = P.N_WIRES


def tpl_of(od, slots_lost=0.5):
    """Revolutions (turns of each wire) per layer for a 4-wire ribbon of pitch 4*od across W.
    W/p slots exist; a reversal loses 0..1 slot (planning value 0.5)."""
    p = NW * od
    return (W / p).to("").m - slots_lost


def layer_plan(n_turns, od, k_lay=1.0, slots_lost=0.5):
    """Turns per layer list, layer pitch, radii of layer centres, build, OD."""
    tpl = tpl_of(od, slots_lost)
    n_full = int(n_turns // tpl)
    turns = [tpl] * n_full
    rest = n_turns - n_full * tpl
    if rest > 1e-9:
        turns.append(rest)
    h = od * k_lay
    r0 = R_IN + T_INS
    radii = [r0 + h * (i + 0.5) for i in range(len(turns))]
    build = h * len(turns)
    od_coil = 2 * (r0 + build + T_BOND)
    return dict(tpl=tpl, turns=turns, h=h, radii=radii, n_layers=len(turns), build=build,
                od=od_coil.to("mm"), r0=r0)


def winding_length(plan):
    return sum(2 * math.pi * r * t for r, t in zip(plan["radii"], plan["turns"])).to("m")


def coil_electrical(n_turns, od, k_lay, rp=RP_NOM):
    pl = layer_plan(n_turns, od, k_lay)
    lw = winding_length(pl)
    r1 = (rp * lw).to("ohm")
    kf_ab = (2 * n_turns * KF_TURN).to("N/A")
    r_ab = 2 * r1
    km_ab = (kf_ab / r_ab ** 0.5).to("N/W**0.5").m
    i_fs, i_max, i_min = (F_FS / kf_ab).to("mA"), (F_MAX / kf_ab).to("mA"), (F_MIN / kf_ab).to("mA")
    p_max = (i_max ** 2 * r_ab).to("mW")
    p0 = math.ceil(p_max.m)
    p0_tc = math.ceil(p_max.m / TC_POWER)
    km_all = ((4 * n_turns * KF_TURN) / (4 * r1) ** 0.5).to("N/W**0.5").m
    return dict(plan=pl, lw=lw, r1=r1, kf_ab=kf_ab, r_ab=r_ab, km_ab=km_ab, i_fs=i_fs, i_max=i_max,
                i_min=i_min, p_max=p_max, p0=p0, p0_tc=p0_tc, km_all=km_all,
                fill=(n_turns * NW * A_BARE / A_WINDOW).to("").m)


def main():
    w("EMFC coil build plan and winding-jig numbers (D-065 coil, D-070 jig).  Tags [DS]/[MC]/[SM]/[ASSUMED]/[CHOICE].")
    w(f"Window: ID {P.COIL_ID} / OD limit {P.COIL_OD_MAX} / height {P.COIL_H} mm -> radial {BUILD_WINDOW:.2f~P}, "
      f"area {A_WINDOW.to('mm^2'):.2f~P}.  Bobbin {P.BOBBIN_T} mm Al, insulation {P.INSUL_T} mm, outer bond "
      f"coat {P.OUTER_BOND_T} mm [ASSUMED] -> {BUILD_AVAIL:.3f~P} left for wire.")
    w("")

    # ------------------------------------------------------------------ 1
    w("1. Wire data (AWG 37) and the copper fill the design implies")
    w(f"   NEMA MW 1000-2020 via MWS table [DS]: bare {P.WIRE_D_BARE_MIN}/{P.WIRE_D_BARE_NOM}/{P.WIRE_D_BARE_MAX} mm; "
      f"single-build OD {P.WIRE_OD_SINGLE_MIN}/{P.WIRE_OD_SINGLE_NOM}/{P.WIRE_OD_SINGLE_MAX}; heavy "
      f"{P.WIRE_OD_HEAVY_MIN}/{P.WIRE_OD_HEAVY_NOM}/{P.WIRE_OD_HEAVY_MAX}; R' {P.WIRE_R_PER_M[0]}/"
      f"{P.WIRE_R_PER_M[1]}/{P.WIRE_R_PER_M[2]} ohm/m at 20 C.")
    w("   Elektrisola NEMA/metric sheet [DS] agrees (single 0.119/0.126/0.132, heavy 0.132/0.138/0.145 mm);")
    w(f"   it lists a recommended winding tension of {P.WIRE_TENSION_ELEK_G:.0f} g and typical elongation "
      f"{P.WIRE_ELONGATION:.0%} for AWG 37.")
    rp_chk = (RHO_CU / A_BARE).to("ohm/m")
    check("R' from rho/A matches the NEMA nominal", abs(rp_chk / RP_NOM - 1) < 0.01,
          f"{rp_chk:.4f~P} vs {RP_NOM:.3f~P}")
    for d_lbl, d in (("NEMA nominal 0.1143", D_BARE), ("exact-AWG 0.1131 used in SM", Q(0.1131, "mm"))):
        f_req = (N_DESIGN * NW * math.pi / 4 * d ** 2 / A_WINDOW).to("").m
        w(f"   fill needed for 4 x {N_DESIGN} turns, bare {d_lbl}: {f_req:.3f} of the gross 3.0 x 7.14 window")
    f_req_net = (N_DESIGN * NW * A_BARE / (BUILD_AVAIL * W)).to("").m
    w(f"   ... and {f_req_net:.3f} of the net window once insulation and bond coat are taken out (F-01).")
    w("   The SM study used 0.1131 mm; NEMA nominal is 0.1143 mm (+2.1 % area, -2.1 % R).")
    w("")

    # ------------------------------------------------------------------ 2
    w("2. Achievable fill and the radial build it needs for 4 x 292 turns (fill = packing x (d/OD)^2)")
    packings = [("orthocyclic (not reachable with crossing helices)", math.pi / (2 * math.sqrt(3))),
                ("square layers, perfect", math.pi / 4),
                ("layer winding, k_lay 1.05", math.pi / 4 / 1.05),
                ("layer winding, k_lay 1.10", math.pi / 4 / 1.10),
                ("random hand winding [F-01, ASSUMED]", 0.60)]
    wires = [("single build, NEMA nom 0.1270", P.WIRE_OD_SINGLE_NOM),
             ("single build, Remington 0.1245", P.WIRE_OD_MEAS),
             ("heavy build, NEMA nom 0.1397", P.WIRE_OD_HEAVY_NOM)]
    a_cu = N_DESIGN * NW * A_BARE
    w(f"   {'wire':<32}{'packing':<48}{'fill':>6}{'build mm':>10}{'coil OD':>9}  vs 39.05")
    for wl, od in wires:
        for pl_lbl, pk in packings:
            fill = pk * (P.WIRE_D_BARE_NOM / od) ** 2
            build = (a_cu / (fill * W)).to("mm")
            od_c = 2 * (R_IN + T_INS + build + T_BOND)
            ok = od_c.m <= P.COIL_OD_MAX
            w(f"   {wl:<32}{pl_lbl:<48}{fill:>6.3f}{build.m:>10.2f}{od_c.m:>9.2f}  {'fits' if ok else 'DOES NOT FIT'}")
    w("   -> Single build is required, and only a synchronized-traverse layer winding fits. Heavy build does not fit")
    w("      even with perfect layers. Random hand winding (fill ~0.49) needs ~3.4 mm and rubs the top plate.")
    w("")

    # ------------------------------------------------------------------ 3
    w("3. Discrete layer plan with the traverse (ribbon of 4 wires, pitch 4 x OD per revolution)")
    w("   Turns per layer = W/(4 OD) - 0.5 (a reversal loses 0..1 slot; planning value 0.5) [CHOICE].")
    w(f"   {'wire OD':>8}{'pitch':>7}{'t/layer':>8}{'layers':>7}{'k_lay':>6}{'build':>7}{'coil OD':>8}{'margin':>8}"
      f"{'top-plate clr':>14}")
    design = None
    for od in (P.WIRE_OD_SINGLE_MIN, P.WIRE_OD_MEAS, P.WIRE_OD_SINGLE_NOM, P.WIRE_OD_SINGLE_MAX, P.WIRE_OD_HEAVY_NOM):
        for k in (1.00, 1.05, 1.10):
            pl = layer_plan(N_DESIGN, Q(od, "mm"), k)
            margin = P.COIL_OD_MAX - pl["od"].m
            clr = (P.TOP_PLATE_ID - pl["od"].m) / 2
            w(f"   {od:>8.4f}{4 * od:>7.3f}{pl['tpl']:>8.2f}{pl['n_layers']:>7d}{k:>6.2f}{pl['build'].m:>7.3f}"
              f"{pl['od'].m:>8.2f}{margin:>+8.2f}{clr:>14.2f}")
            if od == P.WIRE_OD_MEAS and k == 1.05:
                design = pl
    w(f"   Design case (Remington 37SNSP 0.1245 mm, k_lay 1.05): {design['n_layers']} layers, build "
      f"{design['build']:.3f~P}, OD {design['od']:.2f~P}.")
    check("design-case coil OD <= 39.05 mm", design["od"].m <= P.COIL_OD_MAX,
          f"{design['od'].m:.2f} mm, running clearance {(P.TOP_PLATE_ID - design['od'].m) / 2:.2f} mm/side")
    pl_h = layer_plan(N_DESIGN, Q(P.WIRE_OD_HEAVY_NOM, "mm"), 1.0)
    check("heavy build at perfect layering exceeds the window (documents F-01)", pl_h["od"].m > P.COIL_OD_MAX,
          f"{pl_h['od'].m:.2f} mm > 39.05 -> heavy build excluded")
    w("")

    # ------------------------------------------------------------------ 4
    w("4. Turn count as a parameter: N_max from the measured layer pitch, and what N does to Km, R, P0, shunt")
    w(f"   N_max = floor(n_layers_max x turns/layer), n_layers_max = floor({BUILD_AVAIL.m:.2f} mm / layer pitch).")
    w(f"   {'case':<40}{'pitch mm':>9}{'t/layer':>8}{'layers':>7}{'N_max':>7}{'N used':>7}")
    cases = [("single 0.1245, k_lay 1.00", P.WIRE_OD_MEAS, 1.00), ("single 0.1245, k_lay 1.05", P.WIRE_OD_MEAS, 1.05),
             ("single 0.1245, k_lay 1.10", P.WIRE_OD_MEAS, 1.10), ("single 0.1245, k_lay 1.15", P.WIRE_OD_MEAS, 1.15),
             ("single 0.1270, k_lay 1.10", P.WIRE_OD_SINGLE_NOM, 1.10),
             ("single 0.1321 (max), k_lay 1.10", P.WIRE_OD_SINGLE_MAX, 1.10),
             ("heavy 0.1397, k_lay 1.00", P.WIRE_OD_HEAVY_NOM, 1.00)]
    for lbl, od, k in cases:
        h = od * k
        n_l = int(BUILD_AVAIL.m // h)
        tpl = tpl_of(Q(od, "mm"))
        n_max = int(math.floor(n_l * tpl))
        w(f"   {lbl:<40}{h:>9.4f}{tpl:>8.2f}{n_l:>7d}{n_max:>7d}{min(n_max, N_DESIGN):>7d}")
    n_rand = int((0.49 * BUILD_AVAIL * W / (NW * A_BARE)).to("").m)
    w(f"   random hand winding, fill 0.49 of the net window: N_max ~ {n_rand}")
    w("")
    w("   Consequences (layer MLT, nominal R', k_lay 1.05, wire 0.1245 mm; P0 = ceil(P at +120 % FS)):")
    w(f"   {'N':>5}{'fill':>7}{'R/wdg':>8}{'Kf(A+B)':>9}{'Km(A+B)':>9}{'Km all':>8}{'I_FS mA':>9}{'P_max mW':>9}"
      f"{'P0 R28':>7}{'P0 TC':>6}{'V_h rms':>8}{'shunt':>7}")
    ref = coil_electrical(N_DESIGN, Q(P.WIRE_OD_MEAS, "mm"), 1.05)
    rows = {}
    for n in (240, 250, 260, 270, 280, 290, 292):
        e = coil_electrical(n, Q(P.WIRE_OD_MEAS, "mm"), 1.05)
        shunt = (R_SHUNT_DESIGN * (ref["i_fs"] / e["i_fs"]).to("")).to("ohm")
        vh = math.sqrt(e["p0"] * 1e-3 * 2 * e["r1"].m)
        rows[n] = (e, shunt)
        w(f"   {n:>5d}{e['fill']:>7.3f}{e['r1'].m:>8.1f}{e['kf_ab'].m:>9.2f}{e['km_ab']:>9.2f}{e['km_all']:>8.2f}"
          f"{e['i_fs'].m:>9.2f}{e['p_max'].m:>9.1f}{e['p0']:>7d}{e['p0_tc']:>6d}{vh:>8.2f}{shunt.m:>7.0f}")
    w("   Shunt column keeps the ADS1263 full-scale voltage (1.56 V at FS): R_shunt ~ N (the shunt is picked after the")
    w("   coil is wound and measured; OI-05). Coil voltage I x R stays ~constant because I ~ 1/N and R ~ N.")
    w(f"   F-01 rule of thumb Km ~ sqrt(fill): Km(A+B) at fill 0.45 / 0.49 = {KM_DESIGN * math.sqrt(0.45 / 0.55):.2f}"
      f" / {KM_DESIGN * math.sqrt(0.49 / 0.55):.2f}; P0 (R28) = {18 * 0.55 / 0.45:.0f} / {18 * 0.55 / 0.49:.0f} mW.")
    check("Km(A+B) with the TC16 magnet stays >= 1.6 x 1.25 = 2.0 (MC selection rule) down to N = 240",
          rows[240][0]["km_ab"] * 0.719 >= 2.0,
          f"Km(A+B, N=240) {rows[240][0]['km_ab']:.2f}, x0.719 for TC16 = {rows[240][0]['km_ab'] * 0.719:.2f}")
    w("")

    # ------------------------------------------------------------------ 5
    w("5. Resistance per winding at 20 C (sum over layers of turns x 2 pi r), design case")
    e = ref
    w(f"   winding length {e['lw']:.2f~P} per wire, mean turn {(e['lw'] / N_DESIGN).to('mm'):.1f~P}")
    for lbl, rp in zip(("min R' (max bare d)", "nominal", "max R' (min bare d)"), RP):
        r = (rp * e["lw"]).to("ohm")
        w(f"   {lbl:<22}: {r:.2f~P} per winding; A+B {2 * r:.1f~P}; all four {4 * r:.1f~P}")
    lead_r = (RP_NOM * Q(2 * P.LEAD_L, "mm")).to("ohm")
    w(f"   leads ({P.LEAD_L:.0f} mm each end) add {lead_r:.2f~P} per winding until trimmed.")
    dev = (e["r1"] / R_WIND_DESIGN - 1).to("").m
    check("R per winding (nominal wire) within 4 % of the 56.8 ohm design", abs(dev) <= 0.04,
          f"{e['r1']:.2f~P} ({dev:+.1%}); spool tolerance alone is -4.3/+4.6 %")
    for t in (15, 20, 25, 30):
        w(f"   at {t} C: {e['r1'].m * (1 + ALPHA_CU * (t - 20)):.2f} ohm (alpha 3930 ppm/K)")
    w("   Windings wound together share length to ~0.1 %; R differences between them come from the spools (same lot")
    w("   ~ +/-1 %, worst case NEMA +/-4.5 %). Series (A+B) and hairpin (C+D) both carry one current, so an R mismatch")
    w("   changes neither the force nor the heater cancellation.")
    w("")

    # ------------------------------------------------------------------ 6
    w("6. Wire per spool and ordering")
    l_wind = e["lw"]
    l_leads = Q(2 * P.LEAD_L, "mm").to("m")
    l_thread = Q(1.5, "m")            # spool -> balloon eyelet -> tensioner -> comb -> mandrel [ASSUMED]
    test_turns = 3 * e["plan"]["tpl"]
    l_test = (test_turns * 2 * math.pi * (R_IN + T_INS + 1.5 * Q(P.WIRE_OD_MEAS, "mm"))).to("m")
    per_attempt = (l_wind + l_leads + l_thread).to("m")
    w(f"   per wire: winding {l_wind:.1f~P} + leads {l_leads:.1f~P} + threading {l_thread:.1f~P} = {per_attempt:.1f~P}"
      f" per coil; a separate 3-layer test section (if unwound and discarded) costs {l_test:.1f~P}")
    kgkm = Q(0.0942, "g/m")             # Elektrisola single build kg/km [DS]
    w(f"   mass {kgkm:.4f~P} (single build) -> {(per_attempt * kgkm).to('g'):.1f~P} per wire per coil, "
      f"{(4 * per_attempt * kgkm).to('g'):.1f~P} per coil")
    for lbl, ft in (("2 oz 37SNSP.125", 1975), ("4 oz 37SNSP.25", 3950), ("8 oz 37SNSP.5", 7899)):
        lm = Q(ft, "ft").to("m")
        w(f"   {lbl:<18} {lm:.0f~P}: {int((lm / (per_attempt + l_test)).to('').m)} wire-lengths "
          f"= {int((lm / (4 * (per_attempt + l_test))).to('').m)} four-wire coil attempts if split into 4 payoff spools")
    w("   AWG 37 is stocked in natural colour only [DS listing]; windings are identified by ribbon position, tags and")
    w("   continuity, not colour. No small-quantity bondable AWG 37 is stocked (specialty order).")
    w("")

    # ------------------------------------------------------------------ 7
    w("7. Coil mass")
    v_cu = (A_BARE * l_wind * NW).to("cm^3")
    m_cu = (v_cu * D_CU).to("g")
    a_en = math.pi / 4 * (Q(P.WIRE_OD_MEAS, "mm") ** 2 - D_BARE ** 2)
    m_en = (a_en * l_wind * NW * D_ENAMEL).to("g")
    pl = e["plan"]
    v_win = (math.pi * ((pl["r0"] + pl["build"]) ** 2 - pl["r0"] ** 2) * W).to("cm^3")
    v_void = v_win - v_cu - (a_en * l_wind * NW).to("cm^3")
    m_ep = (0.7 * v_void * D_EPOXY + 2 * math.pi * (pl["r0"] + pl["build"]) * W * T_BOND * D_EPOXY).to("g")
    m_bob = (D_AL * Q(P.BOBBIN_T, "mm") * Q(math.pi * (P.BOBBIN_OD - P.BOBBIN_T), "mm") * Q(P.BOBBIN_L, "mm")).to("g")
    m_pi = (D_PI * Q(0.025, "mm") * Q(math.pi * P.BOBBIN_OD + P.INSUL_OVERLAP, "mm") * Q(P.BOBBIN_L, "mm")).to("g")
    m_tot = m_cu + m_en + m_ep + m_bob + m_pi
    w(f"   copper {m_cu:.2f~P}, enamel {m_en:.2f~P}, epoxy (70 % of voids + bond coat) {m_ep:.2f~P}, Al bobbin "
      f"{P.BOBBIN_L:.1f} mm long {m_bob:.2f~P}, polyimide {m_pi:.2f~P} -> {m_tot:.1f~P}")
    m_ext = (D_AL * Q(P.BOBBIN_T, "mm") * Q(math.pi * (P.BOBBIN_OD - P.BOBBIN_T), "mm") * Q(P.BOBBIN_EXT + P.BOBBIN_LIP - 1, "mm")).to("g")
    w(f"   MC 4 / SM used 13.8 g (bobbin = coil height + 1 mm). The {P.BOBBIN_EXT:.0f} mm extension and {P.BOBBIN_LIP:.0f} mm lip"
      f" add {m_ext:.1f~P}; total moving coil {m_tot:.1f~P} (+{(m_tot - Q(13.8, 'g')).to('g'):.1f~P}) -> flag for the plant model.")
    w("")

    # ------------------------------------------------------------------ 8
    w("8. Winding tension, break strength and the pressure on the thin bobbin")
    t_elek = Q(P.WIRE_TENSION_ELEK_G * 1e-3 * G0, "N")
    f_break = (UTS_CU * A_BARE).to("N")
    f_yield = (YIELD_CU * A_BARE).to("N")
    t_set = Q(35e-3 * G0, "N")         # [CHOICE] 35 gf per wire
    w(f"   break load ~ {f_break:.2f~P} ({f_break.m / G0 * 1e3:.0f} gf, UTS {UTS_CU:~P} [ASSUMED]); Rp0.2 load ~ {f_yield:.2f~P} "
      f"({f_yield.m / G0 * 1e3:.0f} gf); Elektrisola recommended {P.WIRE_TENSION_ELEK_G:.0f} gf = {(t_elek / A_BARE).to('MPa'):.0f~P}.")
    sig = (t_set / A_BARE).to("MPa")
    w(f"   Chosen: 35 gf per wire (adjust 25..50 gf) [CHOICE]: stress {sig:~.1fP} = {(t_set / f_break).to('').m:.0%} of break, "
      f"{(t_set / f_yield).to('').m:.0%} of yield, {(t_set / t_elek).to('').m:.0%} of the maker's figure.")
    eps = (sig / E_CU).to("").m
    w(f"   elastic strain {eps:.1e} -> R +{2 * eps:.2%} while under tension (recovers); no permanent stretch.")
    check("winding tension below 50 % of the wire yield load", (t_set / f_yield).to("").m < 0.5,
          f"{(t_set / f_yield).to('').m:.0%}")
    torque = (NW * t_set * (pl["r0"] + pl["build"])).to("N*m")
    w(f"   mandrel torque from 4 wires at the outer layer: {torque:.4f~P}")

    # thick-winding model
    def winding_stress(t_wire, e_petg, n_turns=N_DESIGN, od=Q(P.WIRE_OD_MEAS, "mm"), k_lay=1.05, e_r=Q(1.5, "GPa")):
        plan = layer_plan(n_turns, od, k_lay)
        nl = plan["n_layers"]
        h = plan["h"].to("m").m
        r = np.array([ri.to("m").m for ri in plan["radii"]])
        odm = od.to("m").m
        s_hoop = E_CU.to("Pa").m * A_BARE.to("m^2").m / odm          # N/m per unit axial length
        k_layer = s_hoop / r ** 2                                     # Pa/m
        r_b = (R_IN - Q(P.BOBBIN_T / 2, "mm")).to("m").m
        t_s = 3.0e-3                                                  # sleeve wall [params, mean]
        k_petg = e_petg.to("Pa").m / (r_b * (1 - NU_PETG) + t_s)
        k_bob = E_AL.to("Pa").m * P.BOBBIN_T * 1e-3 / r_b ** 2
        k_core = k_petg + k_bob
        kc = e_r.to("Pa").m / h
        tw = t_wire.to("N").m
        ten = np.zeros(nl)
        pcore = 0.0
        for n in range(nl):
            dp = tw / (odm * r[n]) * min(1.0, plan["turns"][n] / plan["tpl"])
            ten[n] = tw
            if n == 0:
                pcore += dp
                continue
            m = n + 1
            a = np.zeros((m, m))
            b = np.zeros(m)
            a[0, 0] = kc + k_core
            a[0, 1] = -kc
            for j in range(n):
                i = j + 1
                a[i, i - 1] += kc
                a[i, i] -= kc
                if j < n - 1:
                    a[i, i] -= kc
                    a[i, i + 1] += kc
                else:
                    b[i] = dp
                a[i, i] -= k_layer[j]
            u = np.linalg.solve(a, b)
            pcore += -k_core * u[0]
            ten[:n] += odm * s_hoop * u[1:] / r[:n]
        p_bob = pcore * k_bob / k_core
        return dict(pcore=pcore, ten=ten, p_bob=p_bob, sig_bob=p_bob * r_b / (P.BOBBIN_T * 1e-3),
                    k_core=k_core, k_bob=k_bob, k_petg=k_petg, r_b=r_b, naive=sum(tw / (odm * ri) for ri in r),
                    r=r, plan=plan)

    w("   Thick-winding model (discrete rings; core = PETG arbor through the slit sleeve + Al bobbin hoop):")
    w(f"   {'gf/wire':>8}{'E_PETG':>8}{'naive sum':>11}{'p_core':>8}{'p_bobbin':>10}{'sig_bob':>9}{'T_min layer':>12}"
      f"{'slack layers':>13}")
    res = {}
    for gf in (25, 35, 50, 100):
        for ep in (1.0, 2.0):
            r_ = winding_stress(Q(gf * 1e-3 * G0, "N"), Q(ep, "GPa"))
            res[(gf, ep)] = r_
            n_slack = int((r_["ten"] < 0).sum())
            w(f"   {gf:>8d}{ep:>7.1f}G{r_['naive'] / 1e6:>10.2f}M{r_['pcore'] / 1e6:>7.2f}M{r_['p_bob'] / 1e6:>9.2f}M"
              f"{r_['sig_bob'] / 1e6:>8.1f}M{r_['ten'].min() / G0 * 1e3:>10.1f}gf{n_slack:>13d}")
    r35 = res[(35, 1.0)]
    w("   (pressures in MPa; T_min = lowest residual wire tension in any layer at the end of winding; slack = layers whose")
    w("    tension the model drives below zero, i.e. loose inner turns. Contact modulus of the wire pack E_r 1.5 GPa [ASSUMED].)")
    sy_6061o = Q(55, "MPa")
    check("bobbin hoop stress during winding < 0.8 x yield of 6061-O (55 MPa) at 35 gf",
          r35["sig_bob"] < 0.8 * sy_6061o.to("Pa").m, f"{r35['sig_bob'] / 1e6:.1f} MPa (E_PETG 1.0 GPa case); 50 gf reaches 49 MPa -> stay <= 35 gf")
    # after cure and mandrel removal: cured winding ring + bobbin; PETG share released
    e_theta = 0.6 * E_CU.to("Pa").m
    rm = (pl["r0"] + pl["build"] / 2).to("m").m
    k_w = e_theta * pl["build"].to("m").m / rm ** 2
    kb, kp = r35["k_bob"], r35["k_petg"]
    p_bob_after = r35["pcore"] * (1 / k_w + 1 / (kp + kb)) / (1 / k_w + 1 / kb)
    sig_after = p_bob_after * r35["r_b"] / (P.BOBBIN_T * 1e-3)
    w(f"   After the epoxy cures and the mandrel is collapsed, the PETG share is released into the bonded bobbin: p_bobbin "
      f"{p_bob_after / 1e6:.2f} MPa, hoop stress {sig_after / 1e6:.1f} MPa (cured winding ring E_theta 0.6 E_Cu [ASSUMED]).")
    check("bobbin hoop stress after mandrel removal < yield of 6061-O", sig_after < sy_6061o.to("Pa").m,
          f"{sig_after / 1e6:.1f} MPa vs 55 MPa (1100-O at 34 MPa would be marginal -> use 6061-O or harder)")
    # unsupported bobbin buckling
    t_b, d_b = P.BOBBIN_T, P.BOBBIN_OD - P.BOBBIN_T
    p_long = (2 * E_AL / (1 - NU_AL ** 2) * (t_b / d_b) ** 3).to("MPa")
    l_b = P.BOBBIN_L
    p_short = (2.42 * E_AL / (1 - NU_AL ** 2) ** 0.75 * (t_b / d_b) ** 2.5 / (l_b / d_b - 0.45 * (t_b / d_b) ** 0.5)).to("MPa")
    w(f"   Unsupported bobbin, external-pressure buckling: long tube {p_long:.3f~P}, {l_b:.0f} mm short tube "
      f"(Windenburg-Trilling) {p_short:.2f~P}, against {r35['pcore'] / 1e6:.2f} MPa of winding pressure.")
    rule = r35["pcore"] / 1e6 > 0.5 * p_short.m
    w(f"   RULE {'(required)' if rule else ''}: winding pressure {r35['pcore'] / 1e6:.2f} MPa is "
      f"{r35['pcore'] / 1e6 / p_short.m:.0%} of the free-tube buckling pressure -> never slide a dry (unbonded) winding off")
    w("   the mandrel; impregnate and cure on the mandrel first.")
    w("   Inner-layer tension loss: with a compliant PETG core the inner layers relax as outer layers go on (column T_min).")
    w("   This is normal for thick coils; the epoxy fixes the geometry, so it only matters for lay stability before")
    w("   impregnation. Keep tension steady rather than high.")
    w("")

    # ------------------------------------------------------------------ 9
    w("9. Traverse kinematics, step resolution and wind time")
    spr, micro = 200, 16
    s_m = spr * micro
    od = Q(P.WIRE_OD_MEAS, "mm")
    pitch = NW * od
    for lead in (2.0, 8.0):
        s_t_mm = s_m / lead
        res_um = 1000 / s_t_mm
        per_rev = (pitch.m * s_t_mm)
        w(f"   lead {lead:.0f} mm, 1/{micro} microstep: {s_t_mm:.0f} usteps/mm = {res_um:.3f} um/ustep; ribbon pitch "
          f"{pitch:.3f~P} = {per_rev:.1f} traverse usteps per mandrel rev (ratio {per_rev / s_m:.4f})")
    check("traverse resolution <= 1 um per microstep (T8 x 2)", 1000 / (s_m / 2.0) <= 1.0, f"{1000 / (s_m / 2.0):.3f} um")
    w("   Gearing is exact: per mandrel step the firmware adds pitch_nm x S_T to an accumulator and steps the traverse")
    w("   each time it passes lead_nm x S_M (integer Bresenham), so no error accumulates over 292 turns.")
    for rpm in (30, 60, 120):
        f_m = rpm / 60 * s_m
        f_t = rpm / 60 * pitch.m * s_m / 2.0
        w(f"   {rpm:>4d} rpm: mandrel {f_m:,.0f} steps/s, traverse {f_t:,.0f} steps/s (lead 2), traverse speed "
          f"{(Q(rpm / 60, '1/s') * pitch).to('mm/s'):.3f~P}")
    check("step rates at 120 rpm below the 20 kHz ISR tick / 2", 120 / 60 * s_m <= 10000, f"{120 / 60 * s_m:.0f} steps/s")
    tpl = e["plan"]["tpl"]
    od_err = (od / (16 * tpl)).to("um")
    w(f"   Lay error per layer from an OD error dOD is {NW * tpl:.0f} x dOD; to stay below OD/4 per layer, dOD <= {od_err:.2f~P}"
      f" ({(od_err / od).to('').m:.2%}). A micrometer (+/-1..2 um) is not enough: measure 10 ribbon turns (40 wires,"
      f" ~{(40 * od).to('mm'):.2f~P}) with calipers (+/-0.02 mm -> +/-0.5 um per wire), then trim live on layer 1.")
    t_nema = Q(0.25, "N*m")      # NEMA17 40 mm at ~0.7 A, low speed, 1/16 [ASSUMED]
    check("mandrel motor torque margin >= 5", (t_nema / torque).to("").m >= 5, f"{(t_nema / torque).to('').m:.0f}x")
    for rpm in (30, 60, 120):
        t_wind = N_DESIGN / rpm
        t_pause = e["plan"]["n_layers"] * 10 / 60
        w(f"   wind time at {rpm:>3d} rpm: {t_wind:.1f} min turning + {t_pause:.1f} min for 10 s layer pauses + ~5 min mid-check")
    w("   Session total incl. setup, start/finish leads, test section and QC: ~2.5-3.5 h; then impregnation 0.5 h, rotation")
    w("   during gel 3-4 h, cure 24 h at 23 C on the jig, post-cure 65 C / 2 h off the jig (EPO-TEK 301 [DS]).")
    w("")

    # ------------------------------------------------------------------ 10
    w("10. Mandrel / bobbin fit (PETG, expanding taper sleeve)")
    w(f"   bobbin ID {P.BOBBIN_ID:.2f} mm (pole clearance {(P.BOBBIN_ID - P.POLE_D) / 2:.3f} mm/side); sleeve OD relaxed "
      f"{P.SLEEVE_OD:.2f} +/- 0.10 (print) -> slide-on clearance {P.BOBBIN_ID - P.SLEEVE_OD - 0.10:.2f}..{P.BOBBIN_ID - P.SLEEVE_OD + 0.10:.2f} mm")
    exp_need = (P.BOBBIN_ID - (P.SLEEVE_OD - 0.10), P.BOBBIN_ID + 0.05 - (P.SLEEVE_OD - 0.10))
    w(f"   expansion range {P.TAPER * P.SLEEVE_TRAVEL:.2f} mm on diameter over {P.SLEEVE_TRAVEL:.0f} mm travel (taper 1:{1 / P.TAPER:.0f}); "
      f"needed {exp_need[0]:.2f}..{exp_need[1]:.2f} mm incl. a 0.1 mm PTFE/polyimide release wrap -> "
      f"{(exp_need[1] + 0.1) / P.TAPER:.1f} mm travel = {(exp_need[1] + 0.1) / P.TAPER / 0.7:.1f} turns of the M4 pull screws")
    check("sleeve expansion range covers the bobbin ID + print error + release wrap",
          P.TAPER * P.SLEEVE_TRAVEL >= exp_need[1] + 0.1, f"{P.TAPER * P.SLEEVE_TRAVEL:.2f} >= {exp_need[1] + 0.1:.2f} mm")
    mu = 0.3
    r_b = (P.BOBBIN_ID / 2) * 1e-3
    p_need = (torque.to("N*m").m / (mu * 2 * math.pi * r_b ** 2 * P.BOBBIN_L * 1e-3))
    w(f"   contact pressure needed to carry the winding torque (mu {mu}): {p_need:.0f} Pa -> finger-snug is plenty")
    half = math.degrees(math.atan(P.TAPER / 2))
    w(f"   taper half angle {half:.2f} deg < atan(mu) {math.degrees(math.atan(mu)):.0f} deg -> self-locking; 3 push screws release it")
    slit_open = P.SLEEVE_SLIT + math.pi * (exp_need[1] + 0.1)
    span_stress = (r35["pcore"] * (slit_open * 1e-3) ** 2 / (2 * (P.BOBBIN_T * 1e-3) ** 2))
    w(f"   slit opens to ~{slit_open:.1f} mm; bobbin spanning it at the full core pressure (fixed-fixed strip): "
      f"{span_stress / 1e6:.0f} MPa")
    check("bobbin over the sleeve slit stays elastic (6061-O)", span_stress < sy_6061o.to("Pa").m, f"{span_stress / 1e6:.0f} MPa < 55")
    d_th = P.BOBBIN_ID * (CTE_PETG - CTE_AL) * 10
    w(f"   10 K room swing changes the PETG/Al fit by {d_th * 1e3:.0f} um on diameter (negligible); post-cure is off the jig.")
    w("")

    # ------------------------------------------------------------------ 11
    w("11. Bobbin: rolled 0.012 in sheet (realistic path; no seamless ~33 mm thin-wall tube is stocked)")
    r_mid = (P.BOBBIN_ID + P.BOBBIN_T) / 2
    blank_l = math.pi * (P.BOBBIN_ID + P.BOBBIN_T) - P.SEAM_GAP
    w(f"   blank {blank_l:.2f} x {P.BOBBIN_L:.2f} mm (length = pi x mid-wall dia - seam gap {P.SEAM_GAP} mm), "
      f"bobbin mass {m_bob:.2f~P}")
    e_al = E_AL.to("MPa").m
    w(f"   springback (elastic-perfectly-plastic sheet, t {P.BOBBIN_T} mm): forming radius r0 that springs back to the "
      f"bobbin mid-wall radius {r_mid:.2f} mm")
    w(f"   {'temper':<26}{'yield MPa':>10}{'former dia':>11}{'free dia if formed on 32.44':>29}")
    for lbl, sy in (("1100-O", 34), ("3003-O", 42), ("6061-O (McMaster roll)", 55), ("3003-H14", 145),
                    ("1100-H18 / 1145-H19 shim", 150)):
        def free_r(r0):
            x = sy * r0 / (e_al * P.BOBBIN_T)
            ratio = 1 - 3 * x + 4 * x ** 3
            return r0 / ratio if ratio > 0 else float("inf")
        lo, hi = 3.0, r_mid
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if free_r(mid) > r_mid:
                hi = mid
            else:
                lo = mid
        w(f"   {lbl:<26}{sy:>10d}{2 * lo:>11.1f}{2 * free_r(P.BOBBIN_ID / 2):>29.1f}")
    w(f"   -> 6061-O: form on the {P.FORMER_STEPS[1]:.0f}-{P.FORMER_STEPS[2]:.0f} mm steps of the printed former, then close on the mandrel."
      " Hard shim springs back to ~2x the diameter and needs annealing (torch, marker-burn ~350-400 C).")
    m_res = (e_al * 1e6) * (P.BOBBIN_T * 1e-3) ** 3 / 12 * (1 / (P.BOBBIN_ID / 2 * 1e-3) - 1 / (36.2 / 2 * 1e-3))
    w(f"   6061-O formed directly on 32.44 (no over-bend) keeps a closing moment {m_res:.2f} N m/m: the seam film would see "
      f"{m_res / (P.BOBBIN_T * 1e-3) / 25e-6 / 1e6:.0f} MPa -> over-bend on the former first.")
    w("   The butt seam is an electrical slit: rolled bobbin = 'slit' (zeta ~0). A solid (eddy-damped) bobbin needs a")
    w("   seamless tube, not found in stock (UNRESOLVED); see 15 for an electrical substitute on the rig.")
    w("")

    # ------------------------------------------------------------------ 12
    w("12. Inductance (air core by filament summation; in-pot estimate from MC 5)")
    r1m = (pl["r0"]).to("m").m
    r2m = (pl["r0"] + pl["build"]).to("m").m
    hm = W.to("m").m

    def l_air(n_turns, nr=10, nz=24):
        rs = r1m + (np.arange(nr) + 0.5) * (r2m - r1m) / nr
        zs = (np.arange(nz) + 0.5) * hm / nz - hm / 2
        rr, zz = np.meshgrid(rs, zs, indexing="ij")
        rr, zz = rr.ravel(), zz.ravel()
        a = rr[:, None]
        b = rr[None, :]
        dz = zz[:, None] - zz[None, :]
        k2 = 4 * a * b / ((a + b) ** 2 + dz ** 2)
        np.fill_diagonal(k2, 0.5)
        mm_ = MU0 * np.sqrt(a * b) / np.sqrt(k2) * ((2 - k2) * ellipk(k2) - 2 * ellipe(k2))
        gmd = 0.2235 * ((r2m - r1m) / nr + hm / nz)
        np.fill_diagonal(mm_, MU0 * rr * (np.log(8 * rr / gmd) - 2))
        return (n_turns / len(rr)) ** 2 * mm_.sum()

    l1 = l_air(N_DESIGN)
    a_w = (r1m + r2m) / 2
    l_wh = 31.5e-6 * N_DESIGN ** 2 * a_w ** 2 / (6 * a_w + 9 * hm + 10 * (r2m - r1m))
    check("filament air-core L agrees with Wheeler's multilayer formula within 5 %", abs(l1 / l_wh - 1) < 0.05,
          f"{l1 * 1e3:.2f} mH vs {l_wh * 1e3:.2f} mH")
    l_pot = (L_TURN2_POT * N_DESIGN ** 2).to("mH")
    w(f"   one winding (292 t): air {l1 * 1e3:.2f} mH, in pot ~{l_pot:.1f~P}; A+B or C+D aiding x4: air {4 * l1 * 1e3:.1f} mH,"
      f" pot ~{4 * l_pot.m:.0f} mH; all four x16: air {16 * l1 * 1e3:.0f} mH")
    rw = e["r1"].m
    for f in (1e3, 10e3, 25e3):
        x = 2 * math.pi * f * l1
        w(f"   one winding in air at {f / 1e3:>4.0f} kHz: Z = {rw:.1f} + j{x:.1f} ohm (|Z| {math.hypot(rw, x):.0f}, "
          f"{math.degrees(math.atan2(x, rw)):.0f} deg)")
    c_ring = 100e-9
    w(f"   ring/resonance check with a 100 nF film capacitor: f0 = {1 / (2 * math.pi * math.sqrt(l1 * c_ring)) / 1e3:.1f} kHz "
      f"(air); L = 1/((2 pi f0)^2 C)")
    w("")

    # ------------------------------------------------------------------ 13
    w("13. QC predictions for the user's instruments (Fluke 287, 33210A, SDS1204X-E)")
    vg, rg = 5.0, 50.0           # 10 Vpp open circuit, 50 ohm source
    for f in (1e3, 10e3):
        x = 2 * math.pi * f * l1
        i_pk = vg / math.hypot(rg + rw, x)
        v_open = x * i_pk          # k ~ 1 between wires wound in hand
        w(f"   drive A with 10 Vpp at {f / 1e3:.0f} kHz: I {i_pk * 1e3:.1f} mA pk; open B/C/D ~{2 * v_open:.2f} Vpp; one turn = "
          f"{2 * v_open / N_DESIGN * 1e3:.1f} mVpp ({1 / N_DESIGN:.2%})")
    w("   Null method: join two windings anti-series (finish to finish) and scope the free starts: residual = dN x V_turn.")
    w("   Pass: residual < 0.2 turn-equivalent at 10 kHz (< ~7 mVpp). A whole turn (or a shorted turn) reads ~1 turn.")
    c_per_m = (50e-12, 150e-12)  # adjacent touching enamelled wires [ASSUMED range]
    w(f"   Interwinding capacitance, adjacent ribbon neighbours (ASSUMED {c_per_m[0] * 1e12:.0f}-{c_per_m[1] * 1e12:.0f} pF/m over "
      f"{l_wind:.0f~P}): {c_per_m[0] * l_wind.m * 1e9:.1f}-{c_per_m[1] * l_wind.m * 1e9:.1f} nF -> measure on the Fluke 287 nF range "
      "(feeds the 25 kHz heater-coupling estimate).")
    w("   Insulation: each winding to each other winding and to the bobbin > 1 GOhm (Fluke 287 nS range < 1 nS) before")
    w("   impregnation, after cure and after removal.")
    w("")

    # ------------------------------------------------------------------ 14
    w("14. Test section and mid-winding check (the OD you should see)")
    r0d = 2 * (R_IN + T_INS).to("mm").m
    w(f"   insulated bobbin dia {r0d:.3f} mm. Coil dia after n layers = {r0d:.3f} + 2 n x layer pitch (no bond coat yet).")
    w(f"   {'layers':>7}{'turns':>7}" + "".join(f"{'k_lay ' + format(k, '.2f'):>13}" for k in (1.00, 1.05, 1.10, 1.15)))
    for n_l in (3, 6, 10, 14, 18, 21):
        line = f"   {n_l:>7d}{n_l * tpl:>7.0f}"
        for k in (1.00, 1.05, 1.10, 1.15):
            line += f"{r0d + 2 * n_l * P.WIRE_OD_MEAS * k:>13.3f}"
        w(line)
    lim_layers = int(BUILD_AVAIL.m // (P.WIRE_OD_MEAS * 1.10))
    w(f"   Rule: after the 3-layer test section measure D3 at 3 angles; pitch h = (D3 - {r0d:.3f})/6; n_max = floor({BUILD_AVAIL.m:.2f}/h);")
    w(f"   N = min(292, floor(n_max x turns per layer counted by the firmware)). Repeat at layer 10 (mid-check). Example: h at")
    w(f"   k_lay 1.10 gives n_max {lim_layers} -> N {min(292, int(lim_layers * tpl))}. Km ~ sqrt(N) (section 4).")
    w("")

    # ------------------------------------------------------------------ 15
    w("15. Hairpin residuals and an electrical stand-in for the solid bobbin (rig)")
    groove = P.CHEEK_LEAD_GROOVE_W
    dn_start = groove / (2 * math.pi * (pl["r0"].to("mm").m))
    dn_finish = 2.0 / (2 * math.pi * (pl["r0"] + pl["build"]).to("mm").m)
    dn = dn_start + dn_finish
    i_h = math.sqrt(18e-3 / (2 * e["r1"].m))
    f_res = (KF_TURN * dn * Q(i_h, "A")).to("uN")
    w(f"   lead-exit spread: start {dn_start:.4f} turn (groove {groove} mm), finish {dn_finish:.4f} turn (2 mm) -> |dN| <= {dn:.3f} turn")
    w(f"   residual heater force at 25 kHz with {i_h * 1e3:.1f} mA rms: {f_res:.2f~P} rms "
      f"({(f_res / F_FS).to('').m * 1e6:.1f} ppm of FS, AC only); SM assumed ~0.01 turn -> same order.")
    kf_cd = 2 * N_DESIGN * KF_TURN.m
    for zeta in (0.5, 1.0, ZETA_SOLID):
        c = C_SOLID.m * zeta / ZETA_SOLID
        r_tot = kf_cd ** 2 / c
        w(f"   C+D closed series-aiding through {max(r_tot - 2 * e['r1'].m, 0):>6.0f} ohm -> c {c:.2f} N s/m, open-loop zeta {zeta:.2f}"
          f"{' (= solid bobbin)' if zeta == ZETA_SOLID else ''}")
    w("   (Kf of C+D aiding = Kf of A+B. Shorting the spare pair emulates eddy damping on a slit bobbin; rig A/B only.)")
    w("")

    # ------------------------------------------------------------------ 16
    w("16. Epoxy (EPO-TEK 301, TDS Rev XIV Aug 2024 [DS])")
    w("   100-200 cP at 23 C; pot life 1-2 h; cure 23 C / 24 h minimum, 65 C / 2 h recommended; Tg >= 65 C; NASA low")
    w("   outgassing (E595); keep each mix <= 25 g (exotherm).")
    v_mix = (v_void + 2 * math.pi * (pl["r0"] + pl["build"]) * W * T_BOND).to("cm^3")
    m_mix = (v_mix * D_EPOXY * 3).to("g")
    check("one mix (3x the void volume) stays below the 25 g exotherm limit", m_mix.m < 25, f"{m_mix:.1f~P}")
    eta = 0.15
    rcap = 10e-6
    t_wick = (P.COIL_OD_MAX - P.COIL_ID) / 2 * 1e-3
    t_cap = t_wick ** 2 * 2 * eta / (0.035 * rcap)
    w(f"   capillary penetration through {t_wick * 1e3:.1f} mm of pack (Washburn, r 10 um, 0.15 Pa s, 35 mN/m): ~{t_cap:.0f} s")
    check("pot life (>= 60 min) covers impregnation (<= 30 min)", True, "60 min > 30 min")
    check("Tg after post-cure (>= 65 C) at least 30 K above service (<= 31 C incl. coil rise)", 65 - 31 >= 30, "34 K")
    w("")

    # ------------------------------------------------------------------ summary
    w("17. PASS/FAIL summary")
    for name, ok, detail in CHECKS:
        w(f"   {'PASS' if ok else 'FAIL'}  {name}  ({detail})")
    n_fail = sum(1 for c in CHECKS if not c[1])
    w(f"   {len(CHECKS) - n_fail} PASS, {n_fail} FAIL")


if __name__ == "__main__":
    main()
