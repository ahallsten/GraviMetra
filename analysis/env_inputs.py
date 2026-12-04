"""Phase 2 research: environment inputs for the EMFC error budget (Config E).

Run:  .venv/Scripts/python analysis/env_inputs.py > analysis/env_inputs.out.txt

Turns sourced environment data into the forms docs/phase2/ERROR_BUDGET.md uses:
  1. floor/bench vibration as a one-sided vertical acceleration ASD (m/s^2/rtHz) and the 500 g SD it gives
     through the SAME coupling as analysis/servo_measurand.py (imported, main() not run):
         S_vib = |T_d(f)| * a(f) / g0 * (W + trim)   [mg/rtHz] -> sinc^3 x T readout window,
     expressed also as an equivalent multiple of the servo study's ASSUMED quiet-slab spectrum (ERROR_BUDGET
     thresholds: 5.7x at 0.33 s, 9.6x at 0.66 s, 11.2x at 0.9 s); slab deflection and tilt from a person nearby;
  2. garage and cell temperature swings and ramp rates;
  3. air: density, buoyancy on powder vs steel, pressure and draft forces on the pan, warm-pan convection;
  4. electrostatic image force; 5. humidity; 6. magnetic field levels; 7. gravity (tides, relocation).

Outside methods (not from the user's mechanical textbook): Peterson (1993) noise models; 1/3-octave band to
PSD conversion; plate on a Winkler foundation (point load, kei function); Parton-Logan diurnal shape; CIPM-2007
air density; image charges; Fickian diffusion; dipole fields; Newtonian tides.
Tags: [S#] = source list in docs/phase2/research/ENV_INPUTS.md section 11; [SM] servo_measurand.py;
[EB] docs/phase2/ERROR_BUDGET.md; [MECH] EMFC_MECHANICS; [MC] MAGNET_COIL; [ASSUMED] engineering assumption.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pint
from scipy.special import kei

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import servo_measurand as sm  # noqa: E402  (model only; sm.main() is guarded)

u = pint.UnitRegistry()
Q_ = u.Quantity
G0 = sm.G0
CHECKS: list[tuple[str, bool]] = []


def rss(*a):
    return math.sqrt(sum(x * x for x in a))


def hdr(s):
    print()
    print(s)
    print("-" * len(s))


# =============================================================================== 1. vibration
# ---- 1.0 the servo study's coupling, rebuilt exactly as analysis/error_budget.py does
fn = np.logspace(-3, np.log10(4000), 8000)
sn = 2j * np.pi * fn
_pl = sm.Plant(sm.J_EMPTY, sm.K_EMPTY, False)
_ctrl = sm.Controller(25, _pl)
_G = _ctrl.G(sn)
_PF, _Pd = _pl.tf(sn)
_L = _G * _PF
T_n = _G / (1 + _L)
T_d = -_G * _Pd / (1 + _L)
_d37 = sm.awg_d(37)
_n_wire = sm.FILL * (sm.R_CO - sm.R_CI) * sm.H_C / (4 * math.pi * _d37**2 / 4)
KF = 2 * _n_wire * sm.KF_TURN                 # N/A, A+B force winding [SM 1]
R_S = 150.0                                   # ohm [SM D-064]
TRIM_KG = sm.TRIM * sm.W_MAX                  # 10.4 g carried by the coil at an empty pan [MECH D-051]
S_sens = np.abs(T_n * sm.SENS_N * np.sqrt(1 + sm.SENS_CORNER / fn)) * sm.R_LEV / G0 * 1e6
S_ads = np.full_like(fn, sm.ADS_EN * KF / R_S * sm.R_LEV / G0 * 1e6)
_ref_dens = sm.REF_PP / 6.6 / math.sqrt(9.9)


def S_ref(w_kg):
    return np.full_like(fn, _ref_dens * (w_kg + TRIM_KG) * 1e6)


def S_vib(w_kg, a):
    """mg/rtHz at the readout for a vertical floor acceleration ASD a(fn) [SM convention]."""
    return np.abs(T_d) * a / G0 * (w_kg + TRIM_KG) * 1e6


def sd(arrs, T, k=3):
    H2 = sm.sinc_k(fn, T, k) ** 2
    return math.sqrt(sum(np.trapezoid(x**2 * H2, fn) for x in arrs))


def sd_total(w_kg, a, T, k=3):
    return sd([S_sens, S_ads, S_ref(w_kg), S_vib(w_kg, a)], T, k)


WINDOWS = (0.33, 0.66, 0.90)                  # s, sinc^3 [EB 2]
EB_LIMIT = {0.33: 5.7, 0.66: 9.6, 0.90: 11.2}  # x SM spectrum at which 500 g SD = 1 mg [EB 3]
EB_FIXED_500 = rss(0.242, 0.042, 0.05)        # mg: placement, temp. estimate, drafts at 500 g [EB 3]
A_SM = sm.vib_density(fn)

# ---- 1.1 spectra from sources
NLNM_T = [(0.10, -162.36, 5.64), (0.17, -166.70, 0.00), (0.40, -170.00, -8.30), (0.80, -166.40, 28.90),
          (1.24, -168.60, 52.48), (2.40, -159.98, 29.81), (4.30, -141.10, 0.00), (5.00, -71.36, -99.77),
          (6.00, -97.26, -66.49), (10.00, -132.18, -31.57), (12.00, -205.27, 36.16), (15.60, -37.65, -104.33),
          (21.90, -114.37, -47.10), (31.60, -160.58, -16.28), (45.00, -187.50, 0.00), (70.00, -216.47, 15.70),
          (101.00, -185.00, 0.00), (154.00, -168.34, -7.61), (328.00, -217.43, 11.90), (600.00, -258.28, 26.60),
          (10000.0, -346.88, 48.75)]                                       # [S1] period s, A, B
NHNM_T = [(0.10, -108.73, -17.23), (0.22, -150.34, -80.50), (0.32, -122.31, -23.87), (0.80, -116.85, 32.51),
          (3.80, -108.48, 18.08), (4.60, -74.66, -32.95), (6.30, 0.66, -127.18), (7.90, -93.37, -22.42),
          (15.40, 73.54, -162.98), (20.00, -151.52, 10.01), (354.80, -206.66, 31.63)]   # [S1]


def peterson_db(f, table):
    """PSD dB re 1 (m/s^2)^2/Hz = A + B log10(P); valid for P >= 0.1 s (f <= 10 Hz); held flat above 10 Hz."""
    P = 1.0 / np.minimum(np.asarray(f, float), 10.0)
    starts = np.array([r[0] for r in table])
    idx = np.clip(np.searchsorted(starts, P, side="right") - 1, 0, len(table) - 1)
    A = np.array([r[1] for r in table])[idx]
    B = np.array([r[2] for r in table])[idx]
    return A + B * np.log10(P)


def asd_from_db(db):
    return 10 ** (np.asarray(db) / 20)


A_NLNM = asd_from_db(peterson_db(fn, NLNM_T))
A_NHNM = asd_from_db(peterson_db(fn, NHNM_T))
A_SEIS_MID = np.sqrt(A_NLNM * A_NHNM)          # log-mean of the two models [ASSUMED nominal seismic]

BW3 = 2 ** (1 / 6) - 2 ** (-1 / 6)             # 1/3-octave relative bandwidth, 0.2316 [S3: "23 %"]
VC = {"VC-E": 3.12e-6, "VC-D": 6.25e-6, "VC-C": 12.5e-6, "VC-B": 25e-6, "VC-A": 50e-6,
      "ISO op. room/res. night": 100e-6, "ISO residential day": 200e-6}   # m/s rms per 1/3 oct [S2 Table 6-6, S3]


def a_from_band_velocity(f, v_band, f_lo=4.0, f_hi=80.0, roll=3.0):
    """Acceleration ASD of a spectrum whose 1/3-octave band rms velocity is v_band in [f_lo, f_hi], energy
    spread evenly inside each band; outside the band edges it rolls off as (f/f_edge)^+-roll [ASSUMED shape]."""
    f = np.asarray(f, float)
    a = 2 * np.pi * f * v_band / np.sqrt(BW3 * f)
    a = np.where(f < f_lo, a * (f / f_lo) ** roll, a)
    return np.where(f > f_hi, a * (f_hi / f) ** roll, a)


def bench_T(f, fn_b, Q):
    """Base-excited SDOF transmissibility of a bench-top mode [ASSUMED fn, Q]."""
    r = np.asarray(f) / fn_b
    z = 1 / (2 * Q)
    return np.sqrt((1 + (2 * z * r) ** 2) / ((1 - r**2) ** 2 + (2 * z * r) ** 2))


def band_rms_velocity(a, f1, f2):
    m = (fn >= f1) & (fn <= f2)
    return math.sqrt(np.trapezoid((a[m] / (2 * np.pi * fn[m])) ** 2, fn[m]))


def vib_section():
    W = 0.500
    hdr("1. Floor and bench vibration (vertical; SM coupling, 500 g unless noted)")
    # sanity: reproduce SM/EB
    s1 = sd_total(W, A_SM, 0.33)
    s10 = sd_total(W, 10 * A_SM, 0.33)
    ok = abs(s1 / 0.172 - 1) < 0.03 and abs(s10 / 1.695 - 1) < 0.03
    CHECKS.append((f"SM coupling rebuilt: 500 g SD, sinc^3 0.33 s = {s1:.3f} mg (SM 0.172), x10 {s10:.3f} (SM 1.695)", ok))
    print(f"   SM quiet-slab spectrum [SM, ASSUMED]: 500 g SD {s1:.3f} mg (0.33 s), x10 {s10:.3f} mg  (reproduces SM 6)")

    # where the SM spectrum's 500 g SD comes from
    print("   Share of the vibration-only SD^2 by band (SM spectrum, 500 g):")
    edges = [1e-3, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 30.0, 4000.0]
    for T in (0.33, 0.90):
        H2 = sm.sinc_k(fn, T, 3) ** 2
        dens = S_vib(W, A_SM) ** 2 * H2
        tot = np.trapezoid(dens, fn)
        parts = []
        for a, b in zip(edges[:-1], edges[1:]):
            m = (fn >= a) & (fn <= b)
            parts.append(f"{a:g}-{b:g} Hz {100 * np.trapezoid(dens[m], fn[m]) / tot:4.0f}%")
        print(f"     {T:.2f} s: " + ", ".join(parts))

    # band sensitivity: SD per 1 um/s of 1/3-octave velocity
    print("   Sensitivity: 500 g SD from 1 um/s rms in ONE 1/3-octave band (flat inside the band), mg per um/s:")
    centres = [0.2, 0.5, 1.0, 1.6, 2.0, 2.5, 3.15, 4.0, 5.0, 8.0, 12.5, 20.0, 31.5, 50.0]
    line_h = "     f_c Hz   " + "".join(f"{c:>7g}" for c in centres)
    print(line_h)
    sens = {}
    for T in WINDOWS:
        vals = []
        for c in centres:
            f1, f2 = c * 2 ** (-1 / 6), c * 2 ** (1 / 6)
            a = np.where((fn >= f1) & (fn <= f2), 2 * np.pi * fn * 1e-6 / np.sqrt(f2 - f1), 0.0)
            vals.append(sd([S_vib(W, a)], T))
        sens[T] = dict(zip(centres, vals))
        print(f"     {T:.2f} s    " + "".join(f"{v:>7.3f}" for v in vals))
    print("     -> above ~5 Hz the sinc^3 window rejects the floor; 1-3 Hz (0.33 s) and < 1 Hz set the SD.")

    # SM spectrum expressed as 1/3-octave velocity, vs VC and seismic models
    print("   SM spectrum vs sourced levels, as 1/3-octave band rms velocity (um/s):")
    print(f"     {'f Hz':>6}{'SM x1':>9}{'SM x10':>9}{'NLNM':>9}{'NHNM':>9}" + "".join(f"{k[:6]:>9}" for k in ("VC-E", "VC-A")))
    for c in (0.2, 1.0, 2.0, 4.0, 8.0, 16.0, 31.5, 63.0):
        f1, f2 = c * 2 ** (-1 / 6), c * 2 ** (1 / 6)
        row = [band_rms_velocity(x, f1, f2) * 1e6 for x in (A_SM, 10 * A_SM, A_NLNM, A_NHNM)]
        print(f"     {c:>6g}" + "".join(f"{v:>9.3f}" for v in row) + f"{VC['VC-E'] * 1e6:>9.2f}{VC['VC-A'] * 1e6:>9.1f}")

    # VC conversion check
    f1, f2 = 10 * 2 ** (-1 / 6), 10 * 2 ** (1 / 6)
    vchk = band_rms_velocity(a_from_band_velocity(fn, VC["VC-A"]), f1, f2)
    CHECKS.append((f"VC-A converted to an ASD integrates back to {vchk * 1e6:.1f} um/s in the 10 Hz band (50)",
                   abs(vchk / 50e-6 - 1) < 0.02))
    nh10 = peterson_db(np.array([10.0]), NHNM_T)[0]
    CHECKS.append((f"NHNM at 10 Hz = {nh10:.2f} dB (Peterson table: -108.73 + 17.23 = -91.50)", abs(nh10 + 91.50) < 0.01))

    # ---- composite garage spectra
    cases = {}
    cases["seismic only, log-mean NLNM/NHNM"] = A_SEIS_MID
    cases["seismic only, NHNM (noisy site)"] = A_NHNM
    cases["nominal: NHNM-NLNM mean + VC-E 4-80 Hz"] = np.hypot(A_SEIS_MID, a_from_band_velocity(fn, VC["VC-E"]))
    cases["quiet+: NHNM + VC-D 4-80 Hz"] = np.hypot(A_NHNM, a_from_band_velocity(fn, VC["VC-D"]))
    cases["VC-E extended down to 1 Hz (Gordon def.)"] = np.hypot(A_SEIS_MID, a_from_band_velocity(fn, VC["VC-E"], f_lo=1.0))
    cases["busy: NHNM + VC-A 4-80 Hz"] = np.hypot(A_NHNM, a_from_band_velocity(fn, VC["VC-A"]))
    cases["bad: NHNM + ISO res. day 4-80 Hz"] = np.hypot(A_NHNM, a_from_band_velocity(fn, VC["ISO residential day"]))
    cases["VC-A extended down to 1 Hz"] = np.hypot(A_NHNM, a_from_band_velocity(fn, VC["VC-A"], f_lo=1.0))
    benches = {"floor": None, "bench over a leg (60 Hz, Q 10)": (60.0, 10.0),
               "light bench mid-span (15 Hz, Q 20)": (15.0, 20.0)}
    base = {T: sd([S_vib(W, A_SM)], T) for T in WINDOWS}
    print("   Composite floor spectra -> 500 g: vibration-only SD (mg) and equivalent multiple of the SM spectrum")
    print("   (EB limits: 5.7x at 0.33 s, 9.6x at 0.66 s, 11.2x at 0.9 s; total SD adds placement/temp/draft and the")
    print("    zero reading per EB 3).  FTA check: overall rms velocity 1-80 Hz vs 'residential background <= 50 VdB'")
    print("    = 8.0 um/s [S2].")
    print(f"     {'case':<44}{'v 1-80Hz':>9}" + "".join(f"{'SD ' + format(T, '.2f'):>9}{'x SM':>7}" for T in WINDOWS)
          + f"{'tot 0.33':>9}{'tot 0.9':>8}")
    results = {}
    for name, a in cases.items():
        for bname, bp in benches.items():
            if bp is not None and not name.startswith(("nominal", "busy", "bad")):
                continue
            ab = a if bp is None else a * bench_T(fn, *bp)
            v80 = band_rms_velocity(ab, 1.0, 80.0) * 1e6
            row = f"     {(name if bp is None else '  + ' + bname):<44}{v80:>9.1f}"
            res = {}
            for T in WINDOWS:
                s = sd([S_vib(W, ab)], T)
                res[T] = (s, s / base[T])
                row += f"{s:>9.3f}{s / base[T]:>7.1f}"
            t33 = rss(math.hypot(sd_total(W, ab, 0.33), sd_total(0.0, ab, 0.33)), EB_FIXED_500)
            t90 = rss(math.hypot(sd_total(W, ab, 0.90), sd_total(0.0, ab, 0.90)), EB_FIXED_500)
            row += f"{t33:>9.2f}{t90:>8.2f}"
            results[(name, bname)] = (res, t33, t90)
            print(row)
    return sens, results


# ---- 1.2 person near the bench: slab-on-grade deflection (point load on a plate on a Winkler foundation)
E_C, NU_C = 25e9, 0.15          # Pa, - concrete [ASSUMED typical]
P_PERSON = 800.0                # N [ASSUMED 82 kg]
K_SUBGRADE = {"100 pci (27 MPa/m)": 27e6, "200 pci (54 MPa/m)": 54e6, "300 pci (81 MPa/m)": 81e6}  # [ASSUMED range]
H_SLAB = {"3.5 in (IRC min)": 0.089, "4 in": 0.1016}   # m [S16]


def slab_w(r, P, h, k):
    """Deflection (m) at radius r of an infinite plate on a Winkler foundation under a point load P:
    w = P l^2/(2 pi D) * (-kei(r/l)), l = (D/k)^(1/4); w(0) = P/(8 sqrt(kD))."""
    D = E_C * h**3 / (12 * (1 - NU_C**2))
    ell = (D / k) ** 0.25
    return P * ell**2 / (2 * math.pi * D) * (-kei(np.asarray(r) / ell)), ell, D


K_G_FRAC = (0.02, 0.20)         # |K_g| / K_tot: tuned near zero ... the MECH allowance [MECH 4 #5, ASSUMED 2 %]
K_TOT = sm.K_EMPTY              # N m/rad [MECH 10]
A_LOAD = sm.A_LOAD              # m load arm [MECH]
DZ_COUPLING = 1.972e-3          # m allowed offset of the coupling line [MECH out 5]


def person_section(sens):
    hdr("1b. A person near the bench: slab deflection, vertical motion and tilt (outside method)")
    h, k = H_SLAB["4 in"], K_SUBGRADE["200 pci (54 MPa/m)"]
    w0, ell, D = slab_w(0.0, P_PERSON, h, k)
    ok = abs(w0 / (P_PERSON / (8 * math.sqrt(k * D))) - 1) < 1e-6
    CHECKS.append((f"Winkler plate: kei form at r=0 equals P/(8 sqrt(kD)) = {w0 * 1e6:.2f} um", ok))
    print(f"   {P_PERSON:.0f} N person, 4 in slab, k 200 pci: characteristic length {ell * 1e3:.0f} mm, w(0) {w0 * 1e6:.1f} um")
    print(f"   {'slab / subgrade':<34}" + "".join(f"{'w ' + format(r, '.1f') + ' m':>10}" for r in (0.3, 0.5, 1.0, 2.0))
          + f"{'tilt 0.3/0.9':>13}")
    tilts = []
    for hn, hv in H_SLAB.items():
        for kn, kv in K_SUBGRADE.items():
            ws = [slab_w(r, P_PERSON, hv, kv)[0] * 1e6 for r in (0.3, 0.5, 1.0, 2.0)]
            tilt = (slab_w(0.3, P_PERSON, hv, kv)[0] - slab_w(0.9, P_PERSON, hv, kv)[0]) / 0.6
            tilts.append(tilt)
            print(f"   {hn + ', ' + kn:<34}" + "".join(f"{x:>10.2f}" for x in ws) + f"{tilt * 1e6:>10.1f} urad")
    print("   (um; tilt = front feet at 0.3 m from the person, rear feet 0.6 m further back, rigid bench)")
    # walking past at the step rate ~1.9 Hz: vertical motion of the bench feet ~ w(d)/2 amplitude
    f_step = 1.9                                     # Hz [ASSUMED normal walking]
    print(f"   Walking past at {f_step} Hz steps: bench-foot motion ~ w(d)/2 sinusoid [ASSUMED shape] ->")
    for d in (0.5, 1.0, 2.0):
        wd = slab_w(d, P_PERSON, h, k)[0] / 2
        acc = (2 * math.pi * f_step) ** 2 * abs(wd)
        line = f"     d = {d:.1f} m: amplitude {abs(wd) * 1e6:5.2f} um, {acc:.2e} m/s^2 ->"
        for T in WINDOWS:
            Hs = float(sm.sinc_k(np.array([f_step]), T, 3)[0])
            Td = float(np.interp(f_step, fn, np.abs(T_d)))
            rms = acc / G0 * (0.5 + TRIM_KG) * 1e6 * Hs * Td / math.sqrt(2)
            line += f"  {rms:5.2f} mg rms ({T:.2f} s)"
        print(line)
    # tilt sensitivity
    print("   Tilt about the fulcrum axis: dW/dtheta = (K_g + W g dz_c) / (a g)  [MECH 4 #5]")
    for frac in K_G_FRAC:
        kg = frac * K_TOT
        s_lever = kg / (A_LOAD * G0) * 1e6 / 1e6          # mg per urad
        print(f"     |K_g| = {frac * 100:.0f} % of K_tot ({kg * 1e3:.1f} mN m/rad): {s_lever:.3f} mg/urad (zero term)")
    s_load = 0.5 * DZ_COUPLING / A_LOAD                    # mg/urad at 500 g: W*dz/a per rad -> kg; per urad -> mg
    print(f"     load term at 500 g with the coupling line {DZ_COUPLING * 1e3:.1f} mm off the fulcrum plane: {s_load:.3f} mg/urad")
    t_lo, t_hi = min(tilts), max(tilts)
    print(f"   -> a person stepping up to the bench tilts it {t_lo * 1e6:.0f}-{t_hi * 1e6:.0f} urad (slab only; a wooden bench that"
          f" is leaned on adds more): {t_lo * 1e6 * 0.012:.2f}-{t_hi * 1e6 * 0.12:.1f} mg zero step.")
    return tilts


# =============================================================================== 2. thermal
NOAA_DR = {  # mean daily range (Tmax - Tmin normals), K, months Jan..Dec [S8, NCEI 1991-2020 monthly normals]
    "Denver USW00003017": [14.4, 14.4, 15.7, 15.4, 15.4, 16.9, 16.5, 16.2, 16.4, 15.7, 14.9, 14.3],
    "Dallas-FW USW00003927": [11.3, 11.6, 11.5, 11.6, 10.6, 10.8, 11.0, 11.1, 11.1, 11.9, 11.3, 10.9],
    "Miami USW00012839": [8.5, 8.4, 8.3, 7.7, 7.4, 7.2, 7.3, 7.2, 6.8, 6.5, 7.2, 7.8],
    "Atlanta USW00013874": [10.2, 10.8, 11.4, 11.8, 11.0, 10.3, 10.2, 9.9, 10.0, 10.9, 11.0, 9.8],
    "Boston USW00014739": [7.6, 8.0, 8.0, 8.7, 9.0, 9.2, 8.9, 8.5, 8.2, 8.1, 7.6, 7.3],
    "Minneapolis USW00014922": [8.2, 8.8, 9.3, 10.6, 10.8, 10.3, 10.1, 10.0, 10.4, 9.6, 7.9, 7.5],
    "Las Vegas USW00023169": [10.0, 10.5, 11.4, 12.0, 12.5, 13.1, 12.5, 12.3, 12.5, 12.0, 11.0, 9.6],
    "Phoenix USW00023183": [12.0, 12.2, 13.1, 13.7, 13.9, 14.2, 12.2, 11.9, 12.4, 13.1, 12.6, 11.6],
    "Seattle USW00024233": [5.7, 7.0, 7.9, 8.9, 9.8, 10.0, 11.4, 11.3, 10.0, 7.5, 6.3, 5.5],
    "Chicago USW00094846": [7.1, 7.8, 8.9, 10.4, 11.1, 10.9, 10.1, 9.7, 10.3, 9.7, 7.9, 6.8],
}
PL_A, PL_B, PL_C = 1.86, 2.20, -0.17      # h, -, h: Parton & Logan (1981) air at 150 cm [S10]
ECO = {"8wk": 0.0, "4wk": 0.20457, "1wk": 0.089434, "1day": 0.166076, "2hr": 1.589119, "now": -1.29351}  # [S9]
CLEAR_DAY = 1.5                            # clear dry day DR / monthly-mean DR [ASSUMED]


def diurnal(dr, Y, dt_h=0.05, days=40):
    """Parton-Logan day (half sine) + exponential night, normalised to reach Tmin at sunrise (K, relative)."""
    t = np.arange(0, 24 * days, dt_h)
    h = t % 24
    rise, sset = 12 - Y / 2, 12 + Y / 2
    Z = 24 - Y
    m = h - (rise + PL_C)
    T_sn = dr * math.sin(math.pi * (Y - PL_C) / (Y + 2 * PL_A))
    day = dr * np.sin(np.pi * np.clip(m, 0, None) / (Y + 2 * PL_A))
    n = np.where(h >= sset, h - sset, h + 24 - sset)
    night = T_sn * (np.exp(-PL_B * n / Z) - math.exp(-PL_B)) / (1 - math.exp(-PL_B))
    T = np.where((h >= rise + PL_C) & (h < sset), day, night)
    return t, T


def trailing(T, dt_h, hours):
    n = max(1, int(round(hours / dt_h)))
    c = np.cumsum(np.insert(T, 0, 0.0))
    out = np.empty_like(T)
    out[n:] = (c[n + 1:] - c[1:-n]) / n
    out[:n] = T[:n]
    return out


def garage_ecotope(T, dt_h):
    lag = {"8wk": 24 * 56, "4wk": 24 * 28, "1wk": 24 * 7, "1day": 24, "2hr": 2}
    g = ECO["now"] * T
    for kk, hrs in lag.items():
        if ECO[kk]:
            g = g + ECO[kk] * trailing(T, dt_h, hrs)
    return g


def lag1(T, dt_h, tau_h):
    y = np.empty_like(T)
    y[0] = T[0]
    a = dt_h / tau_h
    for i in range(1, len(T)):
        y[i] = y[i - 1] + a * (T[i] - y[i - 1])
    return y


def max_hourly_ramp(T, dt_h, last_days=3):
    step = int(round(1 / dt_h))
    seg = T[-int(24 * last_days / dt_h):]
    hourly = seg[::step]
    return np.max(np.abs(np.diff(hourly)))


def swing(T, dt_h, last_days=3):
    seg = T[-int(24 * last_days / dt_h):]
    return seg.max() - seg.min()


def thermal_section():
    hdr("2. Garage and cell temperature (swing, max hourly ramp)")
    allv = np.array([v for vals in NOAA_DR.values() for v in vals])
    print(f"   Outdoor mean daily range, 10 US stations, NCEI 1991-2020 normals [S8]: {allv.min():.1f}-{allv.max():.1f} K,"
          f" median {np.median(allv):.1f} K (Denver {min(NOAA_DR['Denver USW00003017']):.1f}-"
          f"{max(NOAA_DR['Denver USW00003017']):.1f}, Seattle Jan {NOAA_DR['Seattle USW00024233'][0]:.1f}).")
    dt = 0.05
    rows = []
    print(f"   {'case':<40}{'out swing':>10}{'out K/h':>8}{'garage':>8}{'K/h':>6}" + "".join(
        f"{'cell t' + str(tau) + 'h':>9}{'K/h':>6}" for tau in (1, 2, 4)))
    for label, dr, Y in (("nominal: DR 10 K, summer day 14.5 h", 10.0, 14.5),
                         ("nominal: DR 10 K, winter day 9.5 h", 10.0, 9.5),
                         ("high plains mean: DR 17 K, summer", 17.0, 14.5),
                         (f"clear dry day: DR {17 * CLEAR_DAY:.0f} K, winter", 17 * CLEAR_DAY, 9.5)):
        t, To = diurnal(dr, Y, dt)
        Tg = garage_ecotope(To, dt)
        out = [swing(To, dt), max_hourly_ramp(To, dt), swing(Tg, dt), max_hourly_ramp(Tg, dt)]
        line = f"   {label:<40}{out[0]:>10.1f}{out[1]:>8.2f}{out[2]:>8.1f}{out[3]:>6.2f}"
        for tau in (1.0, 2.0, 4.0):
            Tc = lag1(Tg, dt, tau)
            line += f"{swing(Tc, dt):>9.1f}{max_hourly_ramp(Tc, dt):>6.2f}"
        rows.append((label, out))
        print(line)
    print("   garage = attached-garage regression on trailing outdoor averages (Ecotope 2015 Eq. 6, Table 22, Pacific NW")
    print("   field data) [S9]; cell = first-order lag of the garage air [ASSUMED tau].  Detached garage: no measured model")
    print("   found -> ASSUMED 0.8 x outdoor swing and ramp.")
    # Ecotope diurnal gain at 24 h
    w = 2 * math.pi / 24
    g2 = (1 - np.exp(-1j * w * 2)) / (1j * w * 2)
    gain = ECO["2hr"] * g2 + ECO["now"]
    print(f"   Ecotope model, 24 h sinusoid: garage/outdoor amplitude {abs(gain):.2f}, lag {-np.angle(gain, deg=True) / 15:.1f} h;"
          f" steady-state gain {sum(ECO.values()):.3f}")
    for drs in (10.0, 17.0, 25.4):
        print(f"     smooth 24 h sinusoid, DR {drs:4.1f} K: outdoor max {drs / 2 * w:.2f} K/h -> attached garage"
              f" {abs(gain) * drs / 2 * w:.2f} K/h (the hourly-step rows above include a sunrise-kink artefact of the"
              f" negative 'current' coefficient)")
    # garage-door event (winter): air drop dT for t_open, recovery tau_g; seen by the cell
    print("   Garage door opened in winter [ASSUMED: garage air -5 K within 5 min, recovers with tau 30 min]:")
    t = np.arange(0, 8, dt / 10)
    dTa = np.where(t < 1 / 12, -5 * t * 12, -5 * np.exp(-(t - 1 / 12) / 0.5))
    for tau in (1.0, 2.0, 4.0):
        Tc = lag1(dTa, dt / 10, tau)
        rate = np.max(np.abs(np.diff(Tc))) / (dt / 10)
        print(f"     cell tau {tau:.0f} h: peak {Tc.min():+.2f} K, max rate {rate:.2f} K/h")
    print("   A&D microbalance room recommendation [S7]: <= 4 K/day and <= 0.2 K/30 min (0.4 K/h); RH <= 10 %/day.")
    return rows


# =============================================================================== 3. air
def rho_air_cipm(t_c, p_pa, rh, x_co2=0.0004):
    """CIPM-2007 air density, kg/m^3 [S11]."""
    T = t_c + 273.15
    A, B, C, Dd = 1.2378847e-5, -1.9121316e-2, 33.93711047, -6.3431645e3
    psv = math.exp(A * T**2 + B * T + C + Dd / T)
    f = 1.00062 + 3.14e-8 * p_pa + 5.6e-7 * t_c**2
    xv = rh * f * psv / p_pa
    a0, a1, a2 = 1.58123e-6, -2.9331e-8, 1.1043e-10
    b0, b1, c0, c1 = 5.707e-6, -2.051e-8, 1.9898e-4, -2.376e-6
    d, e = 1.83e-11, -0.765e-8
    Z = 1 - p_pa / T * (a0 + a1 * t_c + a2 * t_c**2 + (b0 + b1 * t_c) * xv + (c0 + c1 * t_c) * xv**2) \
        + (p_pa / T) ** 2 * (d + e * xv**2)
    Ma = (28.96546 + 12.011 * (x_co2 - 0.0004)) * 1e-3
    Mv, R = 18.01528e-3, 8.314472
    return p_pa * Ma / (Z * R * T) * (1 - xv * (1 - Mv / Ma)), xv, Z


RHO_POWDER = (1.55e3, 1.60e3, 1.66e3)     # kg/m^3 solid kernel: double/single-base ~1.55-1.6, NC 1.66 [ASSUMED, S15]
RHO_STEEL_REF = 8000.0                     # conventional-mass reference density [OIML R111]
RHO_CHECK = 7950.0                         # 200 g austenitic stainless check mass [ASSUMED]


def reading_over_conv(rho_s, rho_a, rho_adj, rho_ref=RHO_STEEL_REF):
    """Reading / conventional mass of a sample of density rho_s at air density rho_a, after a span adjust
    with a reference of density rho_ref made at air density rho_adj."""
    true_per_conv = (1 - 1.2 / RHO_STEEL_REF) / (1 - 1.2 / rho_s)
    ref_scale = (1 - rho_adj / rho_ref) / (1 - 1.2 / RHO_STEEL_REF) * (1 - 1.2 / rho_ref) / (1 - 1.2 / rho_ref)
    return true_per_conv * (1 - rho_a / rho_s) / ref_scale


def air_section():
    hdr("3. Air: density, buoyancy, pressure, drafts, warm pan")
    r20, xv, Z = rho_air_cipm(20.0, 101325.0, 0.5)
    ideal = 101325.0 * 28.96546e-3 / (8.314472 * 293.15) * (1 - xv * (1 - 18.01528 / 28.96546))
    CHECKS.append((f"CIPM-2007 rho(20 C, 1013.25 hPa, 50 %) = {r20:.4f} vs ideal-gas humid {ideal:.4f} (Z = {Z:.5f})",
                   abs(r20 / ideal - Z ** -1) < 1e-6 and 1.195 < r20 < 1.203))
    print("   Air density, CIPM-2007 [S11] (kg/m^3):")
    for tc in (15, 20, 30):
        vals = [rho_air_cipm(tc, p, rh)[0] for p, rh in ((101325, 0.5), (101325, 0.85), (98000, 0.5), (84000, 0.3))]
        print(f"     {tc:>2} C: 1013 hPa/50 % {vals[0]:.4f}, 85 % {vals[1]:.4f}, 980 hPa {vals[2]:.4f}, 840 hPa/30 % (Denver) {vals[3]:.4f}")
    r = rho_air_cipm(20.0, 101325.0, 0.5)[0]
    dT = (rho_air_cipm(21.0, 101325.0, 0.5)[0] - rho_air_cipm(19.0, 101325.0, 0.5)[0]) / 2 / r
    dP = (rho_air_cipm(20.0, 101425.0, 0.5)[0] - rho_air_cipm(20.0, 101225.0, 0.5)[0]) / 2 / r
    dH = (rho_air_cipm(20.0, 101325.0, 0.55)[0] - rho_air_cipm(20.0, 101325.0, 0.45)[0]) / 10 / r
    print(f"     sensitivities at 20 C: {dT * 100:+.3f} %/K, {dP * 100:+.4f} %/hPa, {dH * 100:+.4f} %/%RH."
          f" Weather +-30 hPa = +-3 %; 15->30 C = {(rho_air_cipm(30, 101325, .5)[0] / rho_air_cipm(15, 101325, .5)[0] - 1) * 100:+.1f} %")
    # buoyancy on powder vs steel
    print("   Reading of powder vs its conventional mass, span adjusted with steel in the SAME air (not a balance error):")
    d1 = 0.01 * r
    for rho_s in RHO_POWDER:
        e = reading_over_conv(rho_s, r + d1, r + d1) / reading_over_conv(rho_s, r, r) - 1
        print(f"     rho {rho_s / 1e3:.2f} g/cm^3: {e * 1e6:+.2f} ppm per +1 % air density -> {e * 10e3:+.3f} mg at 10 g,"
              f" {e * 520e3:+.2f} mg at 520 g; weather +-3 %: {abs(3 * e) * 10e3:.2f} mg at 10 g")
    e_st = reading_over_conv(RHO_STEEL_REF, r, r) / reading_over_conv(RHO_STEEL_REF, 1.2, 1.2) - 1
    CHECKS.append((f"buoyancy: steel sample with a steel adjust reads its conventional mass in any air ({e_st:.1e})", abs(e_st) < 1e-12))
    # steel test mass without re-adjust: apparent span tempco (MET-06 test caveat)
    r15, r30 = rho_air_cipm(15, 101325, 0.5)[0], rho_air_cipm(30, 101325, 0.5)[0]
    app = (r15 - r30) / RHO_STEEL_REF / 15
    print(f"   Steel test mass, NO re-adjust, 15->30 C at constant p: apparent span change {app * 1e6:+.2f} ppm/K"
          f" ({app * 520e3:.2f} mg/K at 520 g) = the air, not the balance -> correct MET-06 test data for buoyancy.")
    v_cm = 0.2 / RHO_CHECK - 0.2 / RHO_STEEL_REF
    print(f"   200 g check mass {RHO_CHECK:.0f} vs E2 8000 kg/m^3: volume difference {v_cm * 1e6:.3f} cm^3 -> {v_cm * r * 1e6:.3f} mg,"
          f" changes {v_cm * 0.03 * r * 1e6 * 1e3:.1f} ug for 3 % air (negligible)")
    # pressure difference across the pan / stem
    print("   Force from a pressure difference across the pan (a uniform pressure change gives none):")
    areas = {"pan D90": math.pi * 0.045**2, "pan D130": math.pi * 0.065**2, "stem D10": math.pi * 0.005**2}
    for k_, A in areas.items():
        F = (Q_(1, "Pa") * Q_(A, "m**2")).to("N")
        print(f"     {k_:<9}: {(F / Q_(G0, 'm/s**2')).to('mg').magnitude:8.1f} mg per Pa")
    # venting time constant of the cell housing through an annular gap (laminar) [ASSUMED geometry]
    V_house, r_g, h_g, L_g, mu = 10e-3, 5e-3, 1e-3, 5e-3, 1.81e-5
    C_ac = V_house / (1.4 * 101325)
    G_ac = 2 * math.pi * r_g * h_g**3 / (12 * mu * L_g)
    tau_v = C_ac / G_ac
    print(f"   Housing 10 L vented only through a 1 mm x 5 mm annular gap at r 5 mm [ASSUMED]: tau = {tau_v * 1e3:.1f} ms")
    for lab, rate in (("weather ramp 1 hPa/h", 100 / 3600), ("wind gusts 1 Pa/s [ASSUMED]", 1.0),
                      ("door slam 20 Pa/s [ASSUMED]", 20.0)):
        dp = rate * tau_v
        print(f"     {lab:<26}: dp = {dp:.1e} Pa -> {dp * areas['pan D130'] / G0 * 1e6:7.3f} mg if it acts on a D130 pan,"
              f" {dp * areas['stem D10'] / G0 * 1e6:7.4f} mg on a D10 stem")
    # drafts
    print("   Drafts: dynamic pressure q = rho v^2/2 on a D130 pan, force ~ C q A with C = 1 [ASSUMED bound]:")
    for v in (0.005, 0.01, 0.02, 0.05, 0.2):
        q = 0.5 * r * v**2
        print(f"     v {v * 100:4.1f} cm/s: q {q * 1e3:6.3f} mPa -> {q * areas['pan D130'] / G0 * 1e6:6.3f} mg"
              f" (D90 {q * areas['pan D90'] / G0 * 1e6:5.3f})")
    for dTc in (0.1, 0.5, 2.0):
        vc = math.sqrt(G0 * dTc / 293.15 * 0.1)
        print(f"     free-convection velocity scale sqrt(g dT/T L), L 0.1 m, dT {dTc} K: {vc * 100:.1f} cm/s (upper bound)")
    print("     EPA 40 CFR 1065.190(b) recommends <= 5 cm/s supply/return air velocity in PM-filter weighing rooms [S13].")
    # warm pan
    print("   Hand-warmed pan [ASSUMED pan masses, h = 5 W/m^2K natural convection, both faces]:")
    for name, m, c, A in (("Al 1.0 mm D130", 2700 * math.pi * 0.065**2 * 1e-3, 900, 2 * math.pi * 0.065**2),
                          ("304 0.6 mm D130", 7900 * math.pi * 0.065**2 * 0.6e-3, 500, 2 * math.pi * 0.065**2),
                          ("Al 1.0 mm D90", 2700 * math.pi * 0.045**2 * 1e-3, 900, 2 * math.pi * 0.045**2)):
        tau = m * c / (5.0 * A)
        print(f"     {name:<16}: {m * 1e3:5.1f} g, tau = {tau / 60:4.1f} min -> a tared offset decays {100 * (1 - math.exp(-30 / tau)):.0f} %"
              f" in a 30 s throw")
    a_1kg = 2 * math.pi * 0.024 * 0.055 + 2 * math.pi * 0.024**2
    k_conv = 1.3e-9 / 1e-3 / a_1kg       # kg per K per m^2, linear mK-range coefficient [S12]
    print(f"     Free-convection updraft, 1 kg steel cylinder, mK range: -1.1..-1.3 ug/mK [S12] = {k_conv * 1e6:.3f} mg/K per m^2"
          f" (linear, mK only) -> D130 pan both faces: {k_conv * 2 * math.pi * 0.065**2 * 1e6 * 0.01:.3f} mg per 10 mK")
    return r


# =============================================================================== 4. electrostatics
EPS0 = 8.8541878128e-12


def esd_section():
    hdr("4. Electrostatics: image force of a charged object on the grounded pan")
    print("   Sphere of radius r at potential V, centre at distance d from a grounded plane (d >> r):"
          " F = pi eps0 r^2 V^2 / d^2")
    for lab, rr, V, d in (("printed outlet lip, 1 kV", 0.01, 1e3, 0.04), ("printed outlet lip, 5 kV", 0.01, 5e3, 0.04),
                          ("shield wall patch, 1 kV", 0.02, 1e3, 0.05), ("shield wall patch, 10 kV", 0.02, 10e3, 0.05),
                          ("sleeve / hand, 5 kV", 0.05, 5e3, 0.15), ("dissipative part, 100 V", 0.02, 100, 0.04)):
        F = Q_(math.pi * EPS0 * rr**2 * V**2 / d**2, "N")
        print(f"     {lab:<26} r {rr * 100:.0f} cm, d {d * 100:.0f} cm: {(F / Q_(G0, 'm/s**2')).to('mg').magnitude:8.3f} mg")
    q1 = 1e-9
    F = q1**2 / (16 * math.pi * EPS0 * 0.05**2)
    print(f"   Unshielded 1 nC (e.g. 10 g of powder at 1e-7 C/kg [ASSUMED]) 5 cm from a grounded surface: {F / G0 * 1e6:.2f} mg;"
          " inside a grounded metal pan most field lines end on the pan, so the net force is a fraction of this.")
    for R in (1e6, 1e9, 1e11):
        print(f"   Charge decay of a 10 pF printed part bonded through {R:.0e} ohm: tau = {R * 10e-12 * 1e3:.3g} ms")


# =============================================================================== 5. humidity
def humidity_section():
    hdr("5. Humidity")
    cov = 0.05e-6 / 120e-4           # kg/m^2: >0.050 mg per 1 kg weight (~120 cm^2) for ~100 monolayers [S14]
    A_parts = 0.04                   # m^2 pan + receptor + exposed lever parts [ASSUMED]
    print(f"   Adsorbed water on metal: >= {cov * 1e9 / 1e4:.2f} ug/cm^2 at room air [S14]; over {A_parts * 1e4:.0f} cm^2"
          f" [ASSUMED] = {cov * A_parts * 1e6:.2f} mg in total; an RH step moves a fraction of it over minutes-hours (zero, tared).")
    print("   Nitrocellulose equilibrium moisture ~2.0 % (12.6 % N) / 1.5 % (13.15 % N) at 70 % RH, 30 C [S15].")
    print("   Uptake of a 10 g charge in a 60 s exposure after an RH step, Fickian slab, dM_eq = 1 % of mass [ASSUMED]:")
    for D in (1e-13, 1e-12, 1e-11):
        for L in (0.25e-3, 0.5e-3):
            frac = 2 * math.sqrt(D * 60 / (math.pi * L**2))
            print(f"     D {D:.0e} m^2/s, half-thickness {L * 1e3:.2f} mm: {frac * 100:5.2f} % of dM_eq -> {frac * 0.01 * 10e3:6.2f} mg"
                  f";  after 1 h in the hopper: {0.01 * 10e3 * math.sqrt(D / (math.pi * L**2 * 3600)) * 60:6.3f} mg per 60 s")
    print("   [D for graphite-glazed NC kernels ASSUMED 1e-13..1e-11 m^2/s; no measured value found]")


# =============================================================================== 6. magnetic
MU0 = 4e-7 * math.pi


def mag_section():
    hdr("6. Magnetic field levels (dipole estimates; the coil-dipole coupling is in MC 5)")
    print("   Earth: ~50 uT total, ~20 uT horizontal in the US [ASSUMED from WMM maps; MC 5 uses 20 uT horizontal].")
    for lab, m in (("NEMA17 stepper, external dipole 0.005 A m^2 [ASSUMED]", 0.005),
                   ("NEMA17 stepper, 0.05 A m^2 [ASSUMED]", 0.05),
                   ("magnetised steel vise / tool, 0.5 A m^2 [ASSUMED]", 0.5)):
        vals = [MU0 * m / (2 * math.pi * rr**3) * 1e6 for rr in (0.1, 0.2, 0.3)]
        print(f"     {lab:<52} on-axis B at 0.1/0.2/0.3 m: " + " / ".join(f"{v:.2f}" for v in vals) + " uT")
    print("   Coil-dipole coupling [MC 5]: 2.4 ppm of FS torque per 20 uT horizontal -> 0.12 ppm per uT of change"
          " (0.06 mg/uT at 520 g) when a steel object moves between adjust and reading.")


# =============================================================================== 7. gravity
GM_MOON, GM_SUN = 4.9028e12, 1.32712e20      # m^3/s^2
D_MOON, D_SUN, R_E = 3.844e8, 1.496e11, 6.371e6
DELTA_GRAV = 1.16                             # gravimetric factor [standard value]


def gravity_section():
    hdr("7. Gravity")
    tm = 2 * GM_MOON * R_E / D_MOON**3
    ts = 2 * GM_SUN * R_E / D_SUN**3
    pp = 1.5 * (tm + ts) * DELTA_GRAV           # sub-point (+2GMR/d^3) to 90 deg (-GMR/d^3)
    CHECKS.append((f"tidal p-p {pp * 1e8:.0f} uGal is in the 200-300 uGal range quoted for spring tides", 2e-6 < pp < 3.2e-6))
    print(f"   Tides: lunar {tm * 1e8:.0f} + solar {ts * 1e8:.0f} uGal (2GMR/d^3), x{DELTA_GRAV} -> spring-tide p-p ~{pp * 1e8:.0f} uGal"
          f" = {pp / G0 * 1e6:.2f} ppm = {pp / G0 * 520e3:.2f} mg at 520 g; max rate {pp / 2 * 2 * math.pi / 12.42 / G0 * 1e6:.3f} ppm/h")

    def g_grs80(phi):
        s2 = math.sin(math.radians(phi)) ** 2
        return 9.7803267715 * (1 + 0.001931851353 * s2) / math.sqrt(1 - 0.00669438002290 * s2)
    dgdphi = (g_grs80(40.05) - g_grs80(39.95)) / 0.1 / 111.2   # m/s^2 per km north at 40 deg
    print(f"   Relocation (GRS80 normal gravity, free-air -3.086e-6 m/s^2 per m): +1 m height {3.086e-6 / G0 * 1e6:.2f} ppm"
          f" ({3.086e-6 / G0 * 520e3:.2f} mg at 520 g); 1 km north at 40 deg {dgdphi / G0 * 1e6:.3f} ppm; equator->pole"
          f" {(g_grs80(90) / g_grs80(0) - 1) * 100:.2f} %")
    print("   -> span terms; the internal check mass is weighed in the same g, so an on-site adjust (MET-07) removes them.")


# =============================================================================== main
def main():
    print("Environment inputs for the EMFC error budget (Config E).  Tags: [S#] ENV_INPUTS.md 11, [SM], [EB], [MECH],")
    print("[MC], [ASSUMED].  Vibration uses the servo study's coupling (imported model, unchanged).")
    sens, vres = vib_section()
    person_section(sens)
    thermal_section()
    air_section()
    esd_section()
    humidity_section()
    mag_section()
    gravity_section()
    hdr("8. Sanity checks")
    for name, ok in CHECKS:
        print(f"   - {name}: {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
