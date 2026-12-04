"""Independent red-team checks of the Phase 2 EMFC analyses (Config E).

Run:  .venv/Scripts/python analysis/phase2_review_checks.py   (writes analysis/phase2_review_checks.out.txt)
Doc:  docs/phase2/research/PHASE2_REVIEW.md

Written from the reviewed docs' stated inputs. It does NOT import or re-run the reviewed scripts
(emfc_mechanics.py, magnet_coil.py, servo_measurand.py), so every number here comes from a separate
code path. Methods are outside methods (no textbook index in the repo):
  [WIRE]   copper fill = packing x (d_bare/OD)^2. AWG 37 sizes are from NEMA MW 1000-2020-derived tables:
           MWS Wire "Copper Magnet Wire Data" and the Elektrisola NEMA/metric sheet, both read 2026-11-22.
  [CHAIN]  discrete chain of rigid links and rotational springs for a tensioned blade, used to check
           K = sqrt(EIP) coth(kL) without using that formula.
  [FRAME]  3-D Timoshenko frame model of the Roberval guide: rigid bodies plus blade beam elements,
           diagonally scaled solve with iterative refinement; numerical noise is shown by the
           nominal-geometry eccentric case. Used for the corner-load mechanisms and the roll stiffness.
  [LOOP]   exact frequency responses, root-found crossovers, closed-loop poles with a Pade delay.
  [SIM]    linear closed-loop step and ramp responses (scipy lsim), then an ADS126x sinc4 model and the
           profile filters.
  [IMPACT] lever-at-the-coil ODE (solve_ivp) for the crash cases, with a static load on the stop.
  [HEAT]   1-D conduction lags.
  [MOM]    momentum-flux model of a falling powder stream.
Tags: [DOC] input taken from a reviewed doc or script; [DS] datasheet; [ASSUMED] reviewer assumption.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pint
from scipy import optimize, signal
from scipy.integrate import solve_ivp

ROOT = Path(__file__).resolve().parents[1]
ureg = pint.UnitRegistry()
Q_ = ureg.Quantity
G0 = 9.80665
OUT: list[str] = []


def w(s: str = "") -> None:
    OUT.append(s)
    print(s, flush=True)


# =====================================================================================================
# Shared inputs [DOC] (file:line given in the review)
# =====================================================================================================
W_MAX = 0.520                 # kg, MET-01
R_LEV, A_LOAD, B_COIL, S_VANE = 15, 0.010, 0.150, 0.160
TRIM = 0.02                   # D-051 option U
F_FS = W_MAX * (1 + TRIM) * G0 / R_LEV          # N at the coil
F_MAX, F_MIN = 1.2 * F_FS, -0.2 * F_FS
KF_TURN = 0.0570              # N/A per turn, Recoma 28 nominal, non-linear steel [DOC MC out:59]
DL_DZ_TURN2 = -2.706e-6       # H/m per turn^2 [DOC MC out:72]
R_CI, R_CO, H_C = 16.53e-3, 19.52e-3, 7.14e-3
MLT = math.pi * (R_CI + R_CO)
RHO_CU = 1.724e-8
R_SHUNT = 150.0

# =====================================================================================================
w("PHASE 2 EMFC REVIEW: independent checks")
w("")

# =====================================================================================================
# 1. Coil window fit
# =====================================================================================================
w("1. Coil window fit [WIRE]: 4 x 292 turns AWG 37 in 3.0 x 7.14 mm (D-065, D-070)")
N_TOT = 4 * 292
A_WIN = 3.0e-3 * H_C
d_formula = 0.127e-3 * 92 ** ((36 - 37) / 39)   # what servo_measurand.py:106 uses
d_nema = 0.1143e-3                              # NEMA MW 1000 nominal bare, 0.0045 in
for lab, d in (("AWG formula (script)", d_formula), ("NEMA nominal bare", d_nema)):
    acu = N_TOT * math.pi / 4 * d**2
    w(f"   {lab:<22} d {d * 1e3:.4f} mm: copper {acu * 1e6:5.2f} mm^2 in a {A_WIN * 1e6:5.2f} mm^2 window "
      f"-> required copper fill {acu / A_WIN:.3f}")
OD = {"single build nom": 0.1265e-3, "single build max": 0.132e-3,
      "heavy build nom": 0.1385e-3, "heavy build max": 0.145e-3}
PACK = {"orthocyclic (ideal)": math.pi / (2 * math.sqrt(3)), "square layers (ideal)": math.pi / 4,
        "good layer winding [ASSUMED]": 0.70, "random hand winding [ASSUMED]": 0.60}
w("   AWG 37 OD [DS]: single 0.126-0.127 nom / 0.132 max mm; heavy 0.138-0.140 nom / 0.145 max mm")
w(f"   {'wire':<18}{'packing':<32}{'Cu fill':>8}{'build mm':>10}{'excess mm':>11}  (3.0 mm window, 0.35 mm outer clearance)")
acu_n = N_TOT * math.pi / 4 * d_nema**2
fit_rows = {}
for lab, od in OD.items():
    for pl, pk in PACK.items():
        fill = pk * (d_nema / od) ** 2
        build = acu_n / fill / H_C
        fit_rows[(lab, pl)] = (fill, build)
        flag = "  RUBS" if build - 3.0e-3 > 0.35e-3 else ("  tight" if build > 3.0e-3 else "")
        w(f"   {lab:<18}{pl:<32}{fill:>8.3f}{build * 1e3:>10.2f}{(build - 3.0e-3) * 1e3:>+11.2f}{flag}")
w("   -> heavy build cannot fit even with perfect square layers; random hand winding overruns the outer")
w("      clearance with either build. No bobbin insulation or bond coat is in the 4.0 mm gap stack yet.")
R_PER_M = 10.371 / (0.0045e3**2) / 0.3048     # ohm/m: 10.371 ohm*cmil/ft / 20.25 cmil [DS NEMA basis]
w(f"   NEMA nominal AWG 37 resistance {R_PER_M:.3f} ohm/m (script's d gives {RHO_CU / (math.pi / 4 * d_formula**2):.3f})")
w("   Turns that fit 3.0 mm at a realistic fill, and what changes (A+B force winding, C+D heater):")
w(f"   {'fill':>6}{'turns/wire':>11}{'Kf N/A':>8}{'R_AB ohm':>9}{'Km':>6}{'I_FS mA':>8}{'I_max mA':>9}{'P0 mW':>7}"
  f"{'P0 TC mW':>9}{'V @150 ohm':>11}")
for fill in (0.55, 0.49, 0.45, 0.41):
    n = math.floor(fill * A_WIN / (math.pi / 4 * d_nema**2) / 4)
    kf = 2 * n * KF_TURN
    r_ab = 2 * n * R_PER_M * MLT
    km = kf / math.sqrt(r_ab)
    i_fs, i_max = F_FS / kf, F_MAX / kf
    p_max = i_max**2 * r_ab
    p0, p0_tc = math.ceil(p_max * 1e3), math.ceil(p_max / 0.719**2 * 1e3)
    v_top = 1.0 + i_max * (R_SHUNT + r_ab)
    w(f"   {fill:>6.2f}{n:>11d}{kf:>8.1f}{r_ab:>9.1f}{km:>6.2f}{i_fs * 1e3:>8.2f}{i_max * 1e3:>9.2f}{p0:>7d}{p0_tc:>9d}"
      f"{v_top:>9.2f} V")
w("   (V @150 ohm = 1.0 V return node + I_max x (shunt + coil); the 5 V rail and the op-amp swing limit it)")
w("")

# =====================================================================================================
# 2. Winding electrical numbers (pint)
# =====================================================================================================
w("2. Winding electrical numbers, recomputed with units (pint)")
n_w = 292
R_w = (Q_(R_PER_M, "ohm/m") * n_w * Q_(MLT, "m")).to("ohm")
Kf_ab = Q_(2 * n_w * KF_TURN, "N/A")
R_ab = 2 * R_w
Km_ab = (Kf_ab / R_ab**0.5).to("N/W**0.5")
Km_all = (Q_(4 * n_w * KF_TURN, "N/A") / (4 * R_w) ** 0.5).to("N/W**0.5")
I_fs = (Q_(F_FS, "N") / Kf_ab).to("mA")
I_mx = (Q_(F_MAX, "N") / Kf_ab).to("mA")
P_mx = (I_mx**2 * R_ab).to("mW")
w(f"   per wire R {R_w:.2f~P} (doc 56.8 ohm with the formula diameter); A+B: Kf {Kf_ab:.2f~P}, R {R_ab:.1f~P}, "
  f"Km {Km_ab:.2f~P} (doc 3.13); all-series Km {Km_all:.2f~P} (doc 4.42)")
w(f"   I_FS {I_fs:.2f~P} (doc 10.41), I_max {I_mx:.2f~P}, P_max {P_mx:.1f~P} -> P0 {math.ceil(P_mx.m):.0f} mW (doc 18); "
  f"TC16 min Br P0 {math.ceil(P_mx.m / 0.719**2):.0f} mW (doc 35)")
w(f"   heater rms voltage at P0 across R_h = R_AB: {math.sqrt(18e-3 * R_ab.m):.2f} V (doc 1.43)")
w("   -> arithmetic correct; the diameter difference only moves R by ~2 %. The open issue is the fit (section 1).")
w("")

# =====================================================================================================
# 3. Mechanics
# =====================================================================================================
w("3. Mechanics")
E_ST, G_ST = 205e9, 205e9 / 2.6


def chain_K(E, b, t, L, P, n=1200):
    """[CHAIN] tip rotation of a clamped blade under tip moment M and tip tension P (free to translate)."""
    EI = E * b * t**3 / 12
    h = L / n
    kr = EI / h
    # unknowns: joint rotation increments dth_0..dth_{n-1}; segment k angle = sum_{j<=k} dth_j
    # w_k (joint k height) = h * sum_{i<k} theta_i ; moment at joint k: M - P (w_n - w_k)
    # dth_k * kr = M - P * h * sum_{i=k}^{n-1} theta_i
    Ltri = np.tril(np.ones((n, n)))           # theta = Ltri @ dth
    S = np.triu(np.ones((n, n)))              # sum_{i>=k} theta_i = S @ theta
    A = kr * np.eye(n) + P * h * S @ Ltri
    M = 1e-6
    dth = np.linalg.solve(A, np.full(n, M))
    return M / dth.sum()


EI_p = E_ST * 0.010 * 0.05e-3**3 / 12
for P in (0.0, 1.842, 6.0):
    kc = chain_K(E_ST, 0.010, 0.05e-3, 2e-3, P)
    if P > 0:
        k_ = math.sqrt(P / EI_p)
        ka = math.sqrt(EI_p * P) / math.tanh(k_ * 2e-3)
    else:
        ka = EI_p / 2e-3
    w(f"   [CHAIN] 1095 blade 10 x 0.05 x 2 mm, tension {P:5.3f} N: chain K {kc * 1e3:.4f} mN*m/rad vs "
      f"sqrt(EIP)coth(kL) {ka * 1e3:.4f} ({(kc / ka - 1) * 100:+.2f} %)")

# 3b. K_tot, J, f_n from the stated geometry (EMFC_MECHANICS section 3, script inputs)
rho_al = 2700.0
lin = rho_al * 6.35e-3 * 25e-3
L1, L2 = A_LOAD + 0.015, B_COIL + 0.010 + 0.005
m_lev = lin * (L1 + L2)
mom = 0.015 * B_COIL + 0.002 * (B_COIL + 0.010) + lin * (L2**2 - L1**2) / 2
m_cw = (mom - 0.090 * A_LOAD + TRIM * W_MAX * A_LOAD) / 0.040
J0 = lin * (L1**3 + L2**3) / 3 + 0.015 * B_COIL**2 + 0.002 * 0.160**2 + 0.090 * A_LOAD**2 + m_cw * 0.040**2
J1 = J0 + W_MAX * A_LOAD**2
m_static = m_lev + 0.015 + 0.002 + m_cw


def Kblade(t, b, L, P):
    EI = E_ST * b * t**3 / 12
    if P <= 0:
        return EI / L
    k = math.sqrt(P / EI)
    return math.sqrt(EI * P) / math.tanh(k * L)


def Ktot(W):
    Fc = (W + TRIM * W_MAX) * G0 / R_LEV
    Pc = (W + 0.090) * G0
    Pf = Pc + m_static * G0 + Fc
    kf = 2 * Kblade(0.05e-3, 0.010, 2e-3, Pf / 2)
    kc = Kblade(0.05e-3, 0.010, 2e-3, Pc)
    kg = 8 * Kblade(0.10e-3, 0.010, 1.5e-3, 0) * (A_LOAD / 0.070) ** 2
    return (kf + kc + kg) * 1.10


K0, K1 = Ktot(0.0), Ktot(W_MAX)
f0, f1 = math.sqrt(K0 / J0) / 2 / math.pi, math.sqrt(K1 / J1) / 2 / math.pi
w(f"   lever plate {m_lev * 1e3:.1f} g, counterweight {m_cw * 1e3:.0f} g, J {J0 * 1e7:.0f} / {J1 * 1e7:.0f} g*cm^2, "
  f"K_tot {K0 * 1e3:.1f} / {K1 * 1e3:.1f} mN*m/rad, f_n {f0:.3f} / {f1:.3f} Hz (doc 13407/13927, 59.0/66.1, 1.06/1.10)")
M_tot = J0 / B_COIL**2
m_c = 0.0138
M_L = M_tot - 0.015
K_L = K0 / B_COIL**2
k_b = m_c * (2 * math.pi * 800) ** 2
Mm = np.diag([m_c, M_L])
Kk = np.array([[k_b, -k_b], [-k_b, k_b + K_L]])
ev = np.sort(np.linalg.eigvals(np.linalg.solve(Mm, Kk)).real)
w(f"   2-DOF: M_tot {M_tot * 1e3:.1f} g at the coil, K_L {K_L:.3f} N/m, modes {math.sqrt(ev[0]) / 2 / math.pi:.3f} Hz "
  f"and {math.sqrt(ev[1]) / 2 / math.pi:.0f} Hz (doc 59.6 g, 2.62 N/m, 1.07, 915)")
dF100 = K1 * (100e-9 / 0.160) / A_LOAD
sens_um = 25 / (70 * 60) * 1e-3           # dW/W per um of dh at e = 25 mm
w(f"   zero error per 100 nm of null drift at full load: {dF100 / G0 * 1e6:.2f} mg (doc 0.42); "
  f"x sensitivity e*dh/(L h): {sens_um * 1e6:.2f} ppm per um at e = 25 mm -> dh <= "
  f"{(1e-6 / 0.175) / sens_um:.2f} um for 1 mg at 175 g (doc 0.96)")
w("")


# ---------------------------------------------------------------------------------------------------
# 3c. [FRAME] 3-D Roberval guide model
# ---------------------------------------------------------------------------------------------------
def skew(r):
    return np.array([[0.0, -r[2], r[1]], [r[2], 0.0, -r[0]], [-r[1], r[0], 0.0]])


def node_T(p, O):
    T = np.eye(6)
    T[0:3, 3:6] = -skew(np.asarray(p, float) - np.asarray(O, float))
    return T


def timo_local(E, G, A, Iy, Iz, J, L, ks=5 / 6):
    py = 12 * E * Iz / (ks * G * A * L**2)
    pz = 12 * E * Iy / (ks * G * A * L**2)
    K = np.zeros((12, 12))
    ea, gj = E * A / L, G * J / L
    K[0, 0] = K[6, 6] = ea
    K[0, 6] = K[6, 0] = -ea
    K[3, 3] = K[9, 9] = gj
    K[3, 9] = K[9, 3] = -gj
    a = E * Iz / (L**3 * (1 + py))
    K[1, 1] = K[7, 7] = 12 * a
    K[1, 7] = K[7, 1] = -12 * a
    K[1, 5] = K[5, 1] = K[1, 11] = K[11, 1] = 6 * a * L
    K[5, 7] = K[7, 5] = K[7, 11] = K[11, 7] = -6 * a * L
    K[5, 5] = K[11, 11] = (4 + py) * a * L**2
    K[5, 11] = K[11, 5] = (2 - py) * a * L**2
    b = E * Iy / (L**3 * (1 + pz))
    K[2, 2] = K[8, 8] = 12 * b
    K[2, 8] = K[8, 2] = -12 * b
    K[2, 4] = K[4, 2] = K[2, 10] = K[10, 2] = -6 * b * L
    K[4, 8] = K[8, 4] = K[8, 10] = K[10, 8] = 6 * b * L
    K[4, 4] = K[10, 10] = (4 + pz) * b * L**2
    K[4, 10] = K[10, 4] = (2 - pz) * b * L**2
    return K


class Frame:
    """Rigid bodies joined by thin-blade beam elements. Body None = ground (post or servo-held lever)."""

    def __init__(self, bodies):
        self.bodies = bodies                     # name -> reference point; free bodies only
        self.idx = {n: i for i, n in enumerate(bodies)}
        self.els = []

    def blade(self, A, pA, B, pB, normal, b, t, E=E_ST, G=G_ST):
        pA, pB = np.asarray(pA, float), np.asarray(pB, float)
        L = np.linalg.norm(pB - pA)
        ex = (pB - pA) / L
        ez = np.asarray(normal, float)
        ez = ez - ex * (ez @ ex)
        ez /= np.linalg.norm(ez)
        ey = np.cross(ez, ex)
        Lam = np.vstack([ex, ey, ez])
        Lam12 = np.kron(np.eye(4), Lam)
        Kl = timo_local(E, G, b * t, b * t**3 / 12, t * b**3 / 12, b * t**3 / 3, L)
        self.els.append(dict(A=A, pA=pA, B=B, pB=pB, Kg=Lam12.T @ Kl @ Lam12))

    def _T(self, body, p):
        n = len(self.bodies)
        T = np.zeros((6, 6 * n))
        if body is not None:
            i = self.idx[body]
            T[:, 6 * i:6 * i + 6] = node_T(p, self.bodies[body])
        return T

    def solve(self, loads):
        """loads: list of (body, point, force(3), moment(3)). Returns body DOFs and element end forces."""
        n = 6 * len(self.bodies)
        K = np.zeros((n, n))
        for e in self.els:
            T = np.vstack([self._T(e["A"], e["pA"]), self._T(e["B"], e["pB"])])
            K += T.T @ e["Kg"] @ T
        f = np.zeros(n)
        for body, p, F, M in loads:
            i = self.idx[body]
            r = np.asarray(p, float) - np.asarray(self.bodies[body], float)
            f[6 * i:6 * i + 3] += F
            f[6 * i + 3:6 * i + 6] += np.cross(r, F) + np.asarray(M, float)
        s = 1 / np.sqrt(np.abs(np.diag(K)))             # symmetric diagonal scaling
        Ks = K * s[:, None] * s[None, :]
        q = s * np.linalg.solve(Ks, s * f)
        for _ in range(3):                               # iterative refinement
            q += s * np.linalg.solve(Ks, s * (f - K @ q))
        res = []
        for e in self.els:
            T = np.vstack([self._T(e["A"], e["pA"]), self._T(e["B"], e["pB"])])
            res.append(e["Kg"] @ (T @ q))
        return q, res


LG, HG, WG = 0.070, 0.060, 0.060
LAMG, LAMC = 1.5e-3, 2.0e-3
XC, ZC = LG + 0.020, HG / 2


def roberval(dh=0.0, twist=0.0, t_plus=0.10e-3, t_minus=0.10e-3):
    """Guide: upper link at z = HG (moving-side hinge raised by dh; link rolled by `twist` rad),
    lower link at z = 0, blade pairs at y = +/-WG/2, pivots at x = 0 and x = LG. Coupling: pitch blade +
    90-deg roll blade in series from the receptor up to the servo-held lever (ground)."""
    fr = Frame({"U": (LG / 2, 0, HG), "D": (LG / 2, 0, 0), "R": (XC, 0, ZC), "C": (XC, 0, ZC + LAMC)})
    for link, z0, dz, rho in (("U", HG, dh, twist), ("D", 0.0, 0.0, 0.0)):
        ax = np.array([LG, 0.0, dz]) / math.hypot(LG, dz)
        nrm0 = np.array([-dz, 0.0, LG]) / math.hypot(LG, dz)
        nrm = np.array([nrm0[0], -math.sin(rho) * nrm0[2], math.cos(rho) * nrm0[2]])
        for y, t in ((WG / 2, t_plus), (-WG / 2, t_minus)):
            for x_piv, A, B in ((0.0, None, link), (LG, link, "R")):
                zc = z0 + dz * x_piv / LG + math.sin(rho) * y
                pc = np.array([x_piv, y * math.cos(rho), zc])
                fr.blade(A, pc - ax * LAMG / 2, B, pc + ax * LAMG / 2, nrm, 0.010, t)
    # coupling: pitch blade (thickness along x), then roll blade (thickness along y)
    fr.blade("R", (XC, 0, ZC), "C", (XC, 0, ZC + LAMC), (1, 0, 0), 0.010, 0.05e-3)
    fr.blade("C", (XC, 0, ZC + LAMC), None, (XC, 0, ZC + 2 * LAMC), (0, 1, 0), 0.010, 0.05e-3)
    return fr


def coupling_force(fr, W, ex, ey):
    q, res = fr.solve([("R", (XC + ex, ey, ZC + 0.03), np.array([0, 0, -W * G0]), np.zeros(3))])
    return -res[-1][8]                     # force applied on the element at the lever end, z


W_ECC = 0.175
base = roberval()
Fc0 = coupling_force(base, W_ECC, 0.0, 0.0)
w("3c. [FRAME] Roberval guide: 175 g, rigid links, blades as Timoshenko beams; coupling force = measurand")
w(f"   centred load, nominal geometry: coupling carries {abs(Fc0) / (W_ECC * G0):.9f} of W (guide shunts the rest)")
for ex, ey in ((0.025, 0), (0, 0.025)):
    d = coupling_force(base, W_ECC, ex, ey) / Fc0 - 1
    w(f"   nominal geometry, eccentric ({ex * 1e3:.0f}, {ey * 1e3:.0f}) mm: change {d * 1e6:+.4f} ppm")
dh = 10e-6
fr = roberval(dh=dh)
d = coupling_force(fr, W_ECC, 0.025, 0) / coupling_force(fr, W_ECC, 0, 0) - 1
w(f"   x: hinge-spacing mismatch dh = {dh * 1e6:.0f} um, e_x = 25 mm: {d * 1e6:+.2f} ppm vs doc formula e*dh/(L*h) "
  f"{0.025 * dh / (LG * HG) * 1e6:.2f} ppm  -> doc x model CONFIRMED")
fr = roberval(t_plus=0.105e-3, t_minus=0.095e-3)
d = coupling_force(fr, W_ECC, 0, 0.025) / coupling_force(fr, W_ECC, 0, 0) - 1
ystar = 0.149 * WG / 2
w(f"   y (doc mechanism): blade thickness +/-5 % between the +y and -y blades (roll-stiffness centre ~{ystar * 1e3:.1f} mm),"
  f" e_y = 25 mm: {d * 1e6:+.4f} ppm; doc formula 2*e*y*/w^2 predicts {2 * 0.025 * ystar / WG**2 * 1e6:,.0f} ppm")
delta = 10e-6
fr = roberval(twist=delta / WG)
d = coupling_force(fr, W_ECC, 0, 0.025) / coupling_force(fr, W_ECC, 0, 0) - 1
w(f"   y (guide twist): upper link rolled so its blades differ in height by {delta * 1e6:.0f} um over w, e_y = 25 mm: "
  f"{d * 1e6:+.2f} ppm vs e*delta/(w*h) {0.025 * delta / (WG * HG) * 1e6:.2f} ppm")
twist_ppm_per_um = abs(d) * 1e6 / (delta * 1e6)
w(f"   -> MET-09 (5.7 ppm at e = 25 mm) needs twist <= {5.71 / twist_ppm_per_um:.2f} um; dosing (0.3 mg at 10 g, e = 5 mm) "
  f"<= {30 / (twist_ppm_per_um / 5):.0f} um")
q, _ = base.solve([("R", (XC, 0, ZC), np.zeros(3), np.array([1.0, 0, 0]))])
roll = q[6 * 2 + 3]
w(f"   roll stiffness of the guide (pure M_x on the receptor): {1 / roll:,.0f} N*m/rad vs doc 1093 (S-bending only); "
  f"roll at 520 g x 25 mm {W_MAX * G0 * 0.025 * roll * 1e6:.1f} urad (doc 120)")
w("")

# 3d. lever first bending mode (Euler-Bernoulli FE, pinned at the fulcrum, point masses)
w("3d. Lever first bending mode (Al 6.35 x 25 mm plate, -25..+165 mm, pinned at the fulcrum)")
E_AL = 68.9e9
nel = 76
xs = np.linspace(-0.025, 0.165, nel + 1)
ndof = 2 * (nel + 1)
Kb = np.zeros((ndof, ndof))
Mb = np.zeros((ndof, ndof))
EIl = E_AL * 6.35e-3 * 0.025**3 / 12
for e_ in range(nel):
    le = xs[e_ + 1] - xs[e_]
    ke = EIl / le**3 * np.array([[12, 6 * le, -12, 6 * le], [6 * le, 4 * le**2, -6 * le, 2 * le**2],
                                 [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le**2, -6 * le, 4 * le**2]])
    me = lin * le / 420 * np.array([[156, 22 * le, 54, -13 * le], [22 * le, 4 * le**2, 13 * le, -3 * le**2],
                                    [54, 13 * le, 156, -22 * le], [-13 * le, -3 * le**2, -22 * le, 4 * le**2]])
    ii = slice(2 * e_, 2 * e_ + 4)
    Kb[ii, ii] += ke
    Mb[ii, ii] += me


def nidx(x):
    return 2 * int(np.argmin(np.abs(xs - x)))


for x, m in ((0.150, 0.0138 + 0.005), (0.160, 0.002), (-0.040 if -0.040 >= xs[0] else xs[0], m_cw),
             (-A_LOAD, 0.090 + W_MAX)):
    Mb[nidx(x), nidx(x)] += m
free = [i for i in range(ndof) if i != nidx(0.0)]
ev_, vec = np.linalg.eig(np.linalg.solve(Mb[np.ix_(free, free)], Kb[np.ix_(free, free)]))
order = np.argsort(ev_.real)
fl = np.sqrt(np.abs(ev_.real[order])) / 2 / math.pi
mode = np.zeros(ndof)
mode[free] = vec[:, order[1]].real
w(f"   (the plate stops at -25 mm, so the counterweight is lumped at the load-side end; coil + 5 g bracket ASSUMED)")
w(f"   modes: rigid {fl[0]:.1f} Hz, first bending {fl[1]:.0f} Hz, second {fl[2]:.0f} Hz; first-bending shape at "
  f"coil/vane {mode[nidx(0.150)] / mode[nidx(0.160)]:.3f} (same sign = nearly collocated)")
w("")
fr05 = roberval(t_plus=0.05e-3, t_minus=0.05e-3)
q05, _ = fr05.solve([("R", (XC, 0, ZC), np.zeros(3), np.array([1.0, 0, 0]))])
k_guide_05 = 8 * Kblade(0.05e-3, 0.010, 1.5e-3, 0) * (A_LOAD / 0.070) ** 2
k_guide_10 = 8 * Kblade(0.10e-3, 0.010, 1.5e-3, 0) * (A_LOAD / 0.070) ** 2
K1_05 = K1 - (k_guide_10 - k_guide_05) * 1.10
w(f"   guide blades 0.05 mm instead of 0.10: roll stiffness still {1 / q05[6 * 2 + 3]:,.0f} N*m/rad; K_tot full "
  f"{K1 * 1e3:.1f} -> {K1_05 * 1e3:.1f} mN*m/rad; zero error per 100 nm {dF100 / G0 * 1e6:.2f} -> "
  f"{K1_05 * (100e-9 / 0.160) / A_LOAD / G0 * 1e6:.2f} mg")
w("")


# =====================================================================================================
# 4. Servo loop [LOOP]
# =====================================================================================================
w("4. Servo loop [LOOP]: own frequency-domain code from the stated plant (2-DOF) and controller")
GV = S_VANE / B_COIL
ZETA_AIR, F_BR, Z_BR, C_SOLID = 0.005, 800.0, 0.02, 2.03
TAU_D = 1.5e-4                       # 1.5 samples at 10 kHz [DOC]
WT, WD, WV = 2 * math.pi * 5000, 2 * math.pi * 1500, 2 * math.pi * 3000


def plant_polys(J, K, solid=False):
    """Polynomials in s (descending): coil force -> vane (num_F/det), lever force -> vane (num_d/det)."""
    Mt = J / B_COIL**2
    ML = Mt - 0.015
    KL = K / B_COIL**2
    cL = 2 * ZETA_AIR * math.sqrt(KL * Mt)
    kb = m_c * (2 * math.pi * F_BR) ** 2
    cb = 2 * Z_BR * math.sqrt(kb * m_c)
    cc = C_SOLID if solid else 0.0
    a11 = np.array([m_c, cb + cc, kb])
    a12 = np.array([cb, kb])
    a22 = np.array([ML, cL + cb, KL + kb])
    det = np.polysub(np.polymul(a11, a22), np.polymul(a12, a12))
    return GV * a12, GV * a11, det


def ctrl_polys(fc, Kp=1.0):
    wc = 2 * math.pi * fc
    wz, wp, wi, wf = wc / 4, wc * 4, wc / 10, wc * 12
    num = Kp * wf**2 * np.polymul([1, wi], [1 / wz, 1])
    den = np.polymul(np.polymul([1, 0], [1 / wp, 1]), [1, 2 * 0.7 * wf, wf**2])
    return num, den


def elec_polys():
    num = np.array([WD**2])
    den = np.polymul(np.polymul([1 / WT, 1], [1, 2 * 0.7 * WD, WD**2]), [1 / WV, 1])
    return num, den


def peval(p, s):
    return np.polyval(p, s)


def loop_fr(f, J, K, fc, Kp=None, solid=False, digital=True):
    s = 2j * math.pi * np.asarray(f, float)
    nF, nd, det = plant_polys(J, K, solid)
    cn, cd = ctrl_polys(fc)
    en, ed = elec_polys()
    L = peval(cn, s) / peval(cd, s) * peval(en, s) / peval(ed, s) * peval(nF, s) / peval(det, s)
    if digital:
        L = L * np.exp(-s * TAU_D)
    if Kp is None:
        Kp = 1 / abs(loop_fr([fc], J, K, fc, Kp=1.0, solid=solid, digital=digital)[0])
    return Kp * L, Kp


def margins_indep(J, K, fc, Kp, solid=False, digital=True):
    lg = lambda f: math.log(abs(loop_fr([f], J, K, fc, Kp, solid, digital)[0][0]))
    fcx = optimize.brentq(lg, 3, 300)
    Lc = loop_fr([fcx], J, K, fc, Kp, solid, digital)[0][0]
    pm = 180 + math.degrees(np.angle(Lc))
    f = np.logspace(-2, np.log10(20000), 200000)
    L, _ = loop_fr(f, J, K, fc, Kp, solid, digital)
    ph = np.degrees(np.unwrap(np.angle(L)))
    k = np.floor((ph + 180) / 360)
    idx = np.where(np.diff(k) != 0)[0]
    gm_up, gm_low = [], []
    for i in idx:
        mag = abs(L[i])
        (gm_low if mag > 1 else gm_up).append((f[i], 20 * math.log10(mag)))
    smax = np.max(np.abs(1 / (1 + L)))
    return fcx, pm, gm_up, gm_low, smax


J_FULL, K_FULL = J1, K1
Kp25 = 1 / abs(loop_fr([25.0], J0, K0, 25.0, Kp=1.0)[0][0])
w(f"   f_c target 25 Hz -> Kp {Kp25:.0f} N/m at the vane (doc 335)")
for lab, J, K, solid in (("empty/slit", J0, K0, False), ("full/slit", J_FULL, K_FULL, False), ("empty/solid", J0, K0, True)):
    fcx, pm, gu, glo, smax = margins_indep(J, K, 25.0, Kp25, solid)
    gu_s = ", ".join(f"{-g:.1f} dB @ {fq:.0f} Hz" for fq, g in gu[:2])
    gl_s = ", ".join(f"{g:.1f} dB @ {fq:.2f} Hz" for fq, g in glo)
    w(f"   {lab:<12} f_c {fcx:5.1f} Hz, PM {pm:5.1f} deg, upper GM {gu_s}; |S|max {smax:.2f}")
    w(f"   {'':<12} -180 deg crossings with |L| > 1 (conditional stability; gain may DROP by): {gl_s or 'none'}")
_, pm_an, _, _, _ = margins_indep(J0, K0, 25.0, Kp25, False, digital=False)
fcx, pm_dg, _, _, _ = margins_indep(J0, K0, 25.0, Kp25, False, digital=True)
w(f"   analog vs digital PM {pm_an:.1f} / {pm_dg:.1f} deg -> delay cost {pm_an - pm_dg:.1f} deg (doc 1.3); "
  f"pure-delay check 360*f_c*tau = {360 * 25 * TAU_D:.2f} deg")
fb_ = np.linspace(850, 1000, 3001)
Lb, _ = loop_fr(fb_, J0, K0, 25.0, Kp25)
w(f"   loop gain peak near the coil-bracket mode {20 * math.log10(np.max(np.abs(Lb))):.1f} dB (doc -44)")


def pade_delay(tau, n=6):
    import warnings
    from scipy.interpolate import pade
    an = [(-1) ** k / math.factorial(k) for k in range(2 * n + 1)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        p, q = pade(an, n)
    pn = np.array([c * tau ** (len(p.coeffs) - 1 - i) for i, c in enumerate(p.coeffs)])
    qn = np.array([c * tau ** (len(q.coeffs) - 1 - i) for i, c in enumerate(q.coeffs)])
    return pn, qn


def scale_poly(p, w0):
    n = len(p) - 1
    return np.array([c * w0 ** (n - i) for i, c in enumerate(p)])


def closed_loop_poles(J, K, Kp, solid=False):
    w0 = 2 * math.pi * 100
    nF, nd, det = plant_polys(J, K, solid)
    cn, cd = ctrl_polys(25.0, Kp)
    en, ed = elec_polys()
    pn, pq = pade_delay(TAU_D)
    num = np.array([1.0])
    den = np.array([1.0])
    for a, b in ((nF, det), (cn, cd), (en, ed), (pn, pq)):
        num = np.polymul(num, scale_poly(a, w0))
        den = np.polymul(den, scale_poly(b, w0))
    num = num / den[0]
    den = den / den[0]
    char = np.polyadd(den, num)
    return np.roots(char) * w0


poles = closed_loop_poles(J0, K0, Kp25)
re_max = np.max(poles.real)
slow = sorted(poles, key=lambda p: abs(p))[:4]
w(f"   closed-loop poles (Pade-6 delay): max real part {re_max:.2f} 1/s -> {'STABLE' if re_max < 0 else 'UNSTABLE'}; "
  f"slowest: " + ", ".join(f"{abs(p) / 2 / math.pi:.2f} Hz (zeta {-p.real / abs(p):.2f})" for p in slow[::2]))
w("")

# =====================================================================================================
# 5. Step and ramp responses [SIM] via FFT of the exact transfer functions (no Pade, exact delay)
# =====================================================================================================
w("5. Readout settling [SIM]: linear loop T_d = F_coil/F_load (exact delay) x ADS sinc4 @1200 SPS x profile")
DT = 2e-5
NFFT = 2**19
fq = np.fft.rfftfreq(NFFT, DT)
sF = 2j * math.pi * fq[1:]


def Td_fr(J, K, Kp, solid=False):
    nF, nd, det = plant_polys(J, K, solid)
    cn, cd = ctrl_polys(25.0, Kp)
    en, ed = elec_polys()
    H = peval(cn, sF) / peval(cd, sF) * peval(en, sF) / peval(ed, sF) * np.exp(-sF * TAU_D)
    T = H * peval(nd, sF) / (peval(det, sF) + H * peval(nF, sF))
    return np.concatenate([[1.0 + 0j], T])


def H_ma(T, k):
    x = fq * T
    return (np.sinc(x) * np.exp(-1j * math.pi * x)) ** k


H_ADS = H_ma(1 / 1200, 4)
TD_E = Td_fr(J0, K0, Kp25)
TD_F = Td_fr(J_FULL, K_FULL, Kp25)
t_ax = np.arange(NFFT) * DT


def respond(u, H):
    return np.fft.irfft(np.fft.rfft(u) * H, n=NFFT)


def settle(t, y, final, tol, t0, t_win=5.0):
    bad = np.where((t >= t0) & (t < t_win) & (np.abs(y - final) > tol))[0]
    return 0.0 if len(bad) == 0 else t[bad[-1] + 1] - t0


u_step = ((t_ax >= 0.2) & (t_ax < 5.2)).astype(float)
u_ramp = np.clip((t_ax - 0.2) / 0.2, 0, 1) * (t_ax < 5.2)
doc_settle = {(2, 0.05): 0.53, (2, 0.10): 0.59, (3, 0.20): 0.84, (3, 0.33): 1.14, (3, 0.50): 1.57, (4, 0.33): 1.36}
w(f"   {'filter':<16}{'latency s':>10}{'10 g step s':>12}{'doc s':>7}{'520 g, 0.2 s ramp, from landing s':>36}")
for (k_, T_), ds in doc_settle.items():
    Htot = H_ADS * H_ma(T_, k_)
    y10 = respond(u_step * 10000.0, TD_E * Htot)            # mg
    st10 = settle(t_ax, y10, 10000.0, 0.5, 0.2)
    y520 = respond(u_ramp * 520000.0, TD_F * Htot)
    st520 = settle(t_ax, y520, 520000.0, 0.5, 0.4)
    w(f"   sinc^{k_} {T_ * 1e3:4.0f} ms{k_ * T_ / 2:>10.3f}{st10:>12.2f}{ds:>7.2f}{st520:>36.2f}")
f_lo = 0.02
for lab, (k_, T_) in (("dispensing sinc^2 100 ms", (2, 0.10)), ("settling sinc^3 330 ms", (3, 0.33))):
    Hl = np.interp(f_lo, fq, (TD_E * H_ADS * H_ma(T_, k_)).real) + 1j * np.interp(f_lo, fq, (TD_E * H_ADS * H_ma(T_, k_)).imag)
    tau_g = -np.angle(Hl) / (2 * math.pi * f_lo)
    w(f"   ramp lag (low-frequency group delay) of loop + ADS + {lab}: {tau_g * 1e3:.1f} ms")
Hl = np.interp(f_lo, fq, TD_E.real) + 1j * np.interp(f_lo, fq, TD_E.imag)
w(f"   ... of which the loop itself: {-np.angle(Hl) / (2 * math.pi * f_lo) * 1e3:.2f} ms")
w("")

# =====================================================================================================
# 6. ADS1263, reference, shunt [DS SBAS661C, LTC6655 sheet]
# =====================================================================================================
w("6. Measurand electronics [DS]")
ENBW = {1: 0.5, 2: 1 / 3, 3: 11 / 40, 4: 151 / 630}         # one-sided ENBW of sinc^k / data rate
for dr, v in ((2.5, 0.080), (20, 0.229), (400, 0.995), (1200, 1.743)):
    w(f"   ADC1 gain 1 sinc4 {dr:>6} SPS: {v:.3f} uVrms (Table 8-1) / sqrt({ENBW[4] * dr:.2f} Hz) = "
      f"{v / math.sqrt(ENBW[4] * dr):.4f} uV/rtHz")
en = Q_(0.10, "uV/Hz**0.5")
mg_dens = (en / Q_(R_SHUNT, "ohm") * Q_(33.31, "N/A") * R_LEV / Q_(G0, "m/s**2")).to("mg/Hz**0.5")
w(f"   -> white 0.10 uV/rtHz down to the 2.5 SPS bandwidth; at the coil with Kf 33.31 N/A: {mg_dens:.4f~P} (doc 0.034)")
inl_abs = 3e-6 * 5.0
span = 1.5615
vv = np.linspace(0, span, 2001)
bow = inl_abs * (1 - (vv / 2.5) ** 2)
s_shape = inl_abs * (3 * math.sqrt(3) / 2) * (vv / 2.5) * (1 - (vv / 2.5) ** 2)
for lab, prof in (("bow (even)", bow), ("S (odd)", s_shape)):
    chord = prof[0] + (prof[-1] - prof[0]) * vv / span
    w(f"   INL 3 ppm FSR typ ({inl_abs * 1e6:.0f} uV) shaped as a {lab:<10} over +/-2.5 V: worst deviation from the 0..FS chord "
      f"{np.max(np.abs(prof - chord)) * 1e6:.1f} uV = {np.max(np.abs(prof - chord)) / span * 1e6:.1f} ppm of span (doc 9.6)")
w("   -> the doc's 9.6 / 38 ppm (typ / max) treats the whole FSR INL as if it sat inside the 31 % sub-range; it is an")
w("      upper bound. The real figure depends on the INL shape (Fig. 7-21); rig-measure it (OI-34).")
w("   gain drift ADC1 0.5 typ / 4 max ppm/K (EC table); LTC6655B 2 ppm/K max; LS8: 30 ppm hysteresis (-40..85 C),")
w("   20 ppm/kHr; MS8: 60 ppm/kHr. Electronics span TC: 0.5 + 2 + 0.05 = 2.55 ppm/K (doc's mix of typ ADC and max ref);")
w(f"   all-max {4 + 2 + 0.2:.1f} ppm/K. IRM-20 hold-up 8 ms at 115 Vac full load, IRM-30 12 ms [DS].")
w("")

# =====================================================================================================
# 7. Readout filter arithmetic
# =====================================================================================================
w("7. Filter arithmetic (cascaded moving averages, window T, order k)")
for k_, T_ in ((2, 0.10), (3, 0.33)):
    xx = np.linspace(1e-6, 400, 400001)
    enbw = np.trapezoid(np.sinc(xx * T_) ** (2 * k_), xx)
    w(f"   sinc^{k_} x {T_ * 1e3:.0f} ms: group delay kT/2 = {k_ * T_ / 2:.3f} s, full settling kT = {k_ * T_:.2f} s, "
      f"ENBW {enbw:.3f} Hz (closed form {ENBW[k_] / T_:.3f}); ADS noise alone {0.0340 * math.sqrt(enbw):.4f} mg")
w("")

# =====================================================================================================
# 8. Falling powder stream [MOM]
# =====================================================================================================
w("8. Falling stream [MOM]: reading = pan mass + impact momentum flux / g; dispensing filter + loop applied")
H_FALL = 0.040
t_f = math.sqrt(2 * H_FALL / G0)
H_disp = TD_E * H_ADS * H_ma(0.10, 2)
for lab, q in (("coarse", 788.4), ("medium", 38.9), ("fine", 2.5)):     # mg/s [DOC trickler_sizing.out:12-14]
    t_on, t_off = 0.5, 3.0
    rel = q * np.clip(t_ax - t_on, 0, t_off - t_on) * (t_ax < 6.0)
    pan = q * np.clip(t_ax - t_on - t_f, 0, t_off - t_on) * (t_ax < 6.0)
    imp = q * t_f * ((t_ax >= t_on + t_f) & (t_ax < t_off + t_f))
    raw = pan + imp
    filt = respond(raw, H_disp)
    final = q * (t_off - t_on)
    mid = (t_ax > 2.0) & (t_ax < 2.9)
    lag_raw = np.mean(rel[mid] - raw[mid])
    lag_f = np.mean(rel[mid] - filt[mid])
    after = (t_ax >= t_off) & (t_ax < 4.5)
    over_raw = np.max(raw[after]) - final
    over_f = np.max(filt[after]) - final
    st = settle(t_ax, filt, final, 0.5, t_off)
    w(f"   {lab:<7} {q:6.1f} mg/s, fall {t_f * 1e3:.0f} ms, in flight {q * t_f:6.2f} mg | steady flow: raw lag {lag_raw:+.3f} mg, "
      f"filtered lag {lag_f:+.2f} mg | after stop: raw over-read +{over_raw:.2f} mg for {t_f * 1e3:.0f} ms, filtered peak "
      f"{over_f:+.2f} mg, within 0.5 mg after {st:.2f} s")
w("   -> steady-state claim holds for the raw force; the filtered reading lags by flow x ~0.10 s (same size as the")
w("      in-flight mass for coarse), and after a stop the raw reading over-reads by the in-flight mass for t_f.")
w("")

# =====================================================================================================
# 9. Crash and stop impact [IMPACT]
# =====================================================================================================
w("9. Crash / stop [IMPACT]: lever at the coil radius (M_tot, K_L), stop at 0.45 mm, static load stays on the stop")
X_STOP = 0.45e-3
F_ALLOW = 1.0 * G0 / R_LEV
F_LOAD = (W_MAX + TRIM * W_MAX) * G0 / R_LEV


def crash(tau_off=None, k_stop=None, zeta_stop=0.3, add10=True, t_end=0.9):
    m = M_tot
    c = 2 * 0.005 * math.sqrt(K_L * m)
    k_stop = m * (2 * math.pi * 300) ** 2 if k_stop is None else k_stop
    cs = 2 * zeta_stop * math.sqrt(k_stop * m)
    F_add = 0.010 * G0 / R_LEV if add10 else 0.0

    def Fc(t):
        if t < 0.30:
            return F_LOAD
        return F_LOAD * math.exp(-(t - 0.30) / (tau_off if tau_off else 50e-6))

    def stopf(x, v):
        return max(0.0, k_stop * (x - X_STOP) + cs * v) if x > X_STOP else 0.0

    def rhs(t, y):
        x, v = y
        f = F_LOAD + (F_add if t >= 0.25 else 0.0) - Fc(t) - K_L * x - c * v - stopf(x, v)
        return [v, f / m]

    sol = solve_ivp(rhs, (0.2, t_end), [0.0, 0.0], max_step=2e-5, rtol=1e-9, atol=1e-12, dense_output=False)
    x, v = sol.y
    i = np.argmax(x > X_STOP) if np.any(x > X_STOP) else None
    v_arr = v[i] if i else float("nan")
    fs = np.array([stopf(a, b) for a, b in zip(x, v)])
    return v_arr, fs.max()


for lab, tau, add in (("firmware freeze + 10 g, hard cut", None, True), ("firmware freeze + 10 g, RC soft-off 0.5 s", 0.5, True),
                      ("mains loss at full load (rail collapses ~8 ms: hard cut)", None, False)):
    v_a, fpk = crash(tau, add10=add)
    w(f"   {lab:<58}: arrival {v_a * 1e3:5.1f} mm/s at the coil ({v_a * 1e3 / R_LEV:.2f} mm/s pan); stiff-stop peak "
      f"{fpk * R_LEV / G0:5.2f} kg-eq")
w("   doc requirement k <= (F_allow/v)^2/m ignores the static load (0.53 kg-eq) that stays on the stop:")
for lab, k_doc, tau, add in (("hard cut", 2083.0, None, True), ("soft-off", 33240.0, 0.5, True)):
    for z in (0.1, 0.3):
        _, fpk = crash(tau, k_stop=k_doc, zeta_stop=z, add10=add, t_end=1.2)
        w(f"   {lab:<9} with the doc's k_stop {k_doc:7.0f} N/m, zeta {z}: peak {fpk * R_LEV / G0:.2f} kg-eq (target <= 1.00)")
for lab, tau, add in (("power-loss hard cut", None, False), ("soft-off 0.5 s", 0.5, True)):
    for z in (0.1, 0.3, 0.5):
        f_pk = lambda lk: crash(tau, k_stop=10**lk, zeta_stop=z, add10=add, t_end=1.2)[1] - F_ALLOW
        try:
            lk = optimize.brentq(f_pk, 1.0, 6.0, xtol=0.01)
            w(f"   corrected requirement, {lab:<20} zeta {z}: k_stop <= {10**lk:8.0f} N/m for <= 1 kg-eq")
        except ValueError:
            w(f"   corrected requirement, {lab:<20} zeta {z}: no linear stop reaches 1 kg-eq (static 0.53 kg-eq x dynamic factor)")
for tau in (0.05, 0.5, 5.0):
    v_a, _ = crash(tau, add10=True, t_end=3.0)
    w(f"   soft-off time constant {tau:5.2f} s -> arrival {v_a * 1e3:5.1f} mm/s at the coil (v ~ tau^-1/3)")
w("")

# =====================================================================================================
# 10. Magnet temperature lag and in-situ alpha [HEAT]
# =====================================================================================================
w("10. Magnet temperature [HEAT]")
k_sm, rho_sm, c_sm = 10.0, 8300.0, 350.0
a_sm = k_sm / (rho_sm * c_sm)
h_m, A_m = 12.7e-3, math.pi * 0.015875**2
alpha_net = 336e-6
ramp = 2.0 / 3600
taus = {"slowest mode 4h^2/(pi^2 a), one face": 4 * h_m**2 / (math.pi**2 * a_sm),
        "mean-temperature lag h^2/(3a), one face": h_m**2 / (3 * a_sm),
        "mean lag, heat through both faces h^2/(12a)": h_m**2 / (12 * a_sm)}
C_m = rho_sm * c_sm * A_m * h_m
R_bond = 50e-6 / (0.2 * A_m)
taus["one face + 50 um epoxy bond line"] = h_m**2 / (3 * a_sm) + C_m * R_bond
for lab, tau in taus.items():
    w(f"   {lab:<46} {tau:5.1f} s -> lag error {alpha_net * tau * ramp * 1e6:4.1f} ppm at 2 K/h (doc 19 s, 3.5 ppm)")
w(f"   magnet heat capacity {C_m:.0f} J/K; bond line {R_bond:.2f} K/W. TMP117: LSB 7.8 mK, repeatability +/-1 LSB,")
w("   cycling +/-2 LSB [DS] vs the ~6 mK tracking the doc needs.")
u_rep = (1.0 / math.sqrt(10)) / 200e3
w(f"   in-situ alpha, 2 adjustments 5 K apart: repeatability only (check-mass value cancels in the difference) "
  f"u = sqrt2 x {u_rep * 1e6:.2f} ppm / 5 K = {math.sqrt(2) * u_rep / 5 * 1e6:.2f} ppm/K = "
  f"{math.sqrt(2) * u_rep / 5 / alpha_net * 100:.2f} % (doc 0.14 %)")
beta_max = 0.006 * alpha_net / 7.5
w(f"   alpha curvature: a single learned alpha stays within 0.6 % across +/-7.5 K only if |d alpha/dT| <= "
  f"{beta_max * 1e6:.2f} ppm/K^2. The vendor gives one 20-150 C secant (-350 ppm/K); curvature unknown.")
for beta in (0.5e-6, 2e-6):
    err = beta * 7.5 * 0.5
    w(f"   if |d alpha/dT| = {beta * 1e6:.1f} ppm/K^2: local alpha off by {beta * 7.5 * 1e6:.1f} ppm/K at the range ends -> "
      f"{err * 1e6:.1f} ppm ({err * W_MAX * 1e6:.1f} mg at 520 g) per 0.5 K auto-adjust interval (MET-06 budget 1 ppm)")
w("")

# =====================================================================================================
# 11. Reluctance force and the MET-04 linearity budget
# =====================================================================================================
w("11. Reluctance force 1/2 I^2 dL/dz (force winding A+B, linear drive) vs MET-04")
N_ab = 584
I_fs_ = F_FS / (N_ab * KF_TURN)
f_rel = 0.5 * I_fs_**2 * N_ab**2 * DL_DZ_TURN2
rel = abs(f_rel) / F_FS
bow_mid = rel / 4
w(f"   I_FS {I_fs_ * 1e3:.2f} mA, dL/dz {N_ab**2 * DL_DZ_TURN2:.3f} H/m -> {f_rel * 1e6:+.1f} uN = {rel * 1e6:.0f} ppm of FS "
  f"(doc 144); quadratic -> end-point bow {bow_mid * 1e6:.0f} ppm FS = {bow_mid * W_MAX * 1e6:.1f} mg at 260 g")
w(f"   MET-04 allows +/-2 mg (3.85 ppm FS): the bow is {bow_mid * W_MAX * 1e6 / 2:.0f}x the whole tolerance; even at 30 % of the"
  f" inductance estimate it is {0.3 * bow_mid * W_MAX * 1e6:.1f} mg.")
w(f"   constant power (heater hairpin, zero net turns) does not change it; the M3 PWM-DAC fallback only linearises the")
w(f"   measurand, not the force. To leave <= 0.5 mg after a 3-point adjustment the coefficient must be stable to "
  f"{0.5 / (bow_mid * W_MAX * 1e6) * 100:.1f} % (null height, temperature).")
th_bow = 0.36
w(f"   other MET-04 terms from the docs: theta0 0.36 mg at 0.5 mrad, lever bending 0.08 mg, ADC INL ~0.9-2.3 ppm "
  f"typ (section 6) -> the reluctance term dominates by ~10x.")
w("")

# =====================================================================================================
# 12. Coil dipole in the Earth's field
# =====================================================================================================
w("12. Coil dipole")
ni = F_FS / KF_TURN
r_m = (R_CI + R_CO) / 2
m_dip = ni * math.pi * r_m**2
tq = m_dip * 20e-6
w(f"   N*I at FS {ni:.2f} A-turn, m {m_dip * 1e3:.2f} mA*m^2, torque in 20 uT {tq * 1e9:.0f} nN*m = "
  f"{tq / (F_FS * B_COIL) * 1e6:.2f} ppm of the FS torque (doc 2.39); vertical field gives no torque; a uniform")
w("   horizontal field adds no net axial force (cos(phi) term integrates to zero) -> doc bound is right, and it is an")
w("   unshielded upper bound.")
w("")

# =====================================================================================================
# 13. Trade checks: r = 15 vs 20 with today's coil, counterweight zero drift, check mass, overload
# =====================================================================================================
w("13. Trades and smaller items")
for r in (15, 20):
    Fm = 1.2 * W_MAX * 1.02 * G0 / r
    for km, lab in ((3.13, "Km 3.13 (A+B)"), (2.83, "Km 2.83 (fill 0.45)")):
        w(f"   r = {r}: F_max {Fm:.3f} N, {lab}: constant power P0 ~ {(Fm / km) ** 2 * 1e3:4.1f} mW "
          f"(TC16 min Br {(Fm / km) ** 2 / 0.719**2 * 1e3:4.1f} mW)")
w("   (doc zero error per 100 nm: 0.42 mg at r = 15, 0.33 mg at r = 20; both favour r = 20 if the lever fits)")
for alpha in (336e-6, 400e-6):
    w(f"   option U zero drift: 2 % FS trim x {alpha * 1e6:.0f} ppm/K = {TRIM * W_MAX * alpha * 1e6:.2f} mg/K "
      f"(doc: '~0 for U'); 60 s at 2 K/h -> {TRIM * W_MAX * alpha * 1e6 * 2 / 60:.3f} mg")
u_span = math.sqrt((1.0 / math.sqrt(10)) ** 2 + 0.15**2) / 200e3
w(f"   check mass 200 g: span u {u_span * 1e6:.2f} ppm -> {u_span * W_MAX * 1e6:.2f} mg at Max (doc 1.7 ppm, 0.91 mg)")
sig_b = E_ST * 0.05e-3 * 3e-3 / (2 * 2e-3) / 1e6
Pf1kg = (1.0 + 0.090) * G0 + m_static * G0 + (1.0 + TRIM * W_MAX) * G0 / R_LEV
w(f"   overload 1 kg on the stop: fulcrum blade bending {sig_b:.1f} MPa + axial {Pf1kg / (2 * 0.010 * 0.05e-3) / 1e6:.1f} MPa "
  f"vs 1300 MPa -> factor {1300 / (sig_b + Pf1kg / (2 * 0.010 * 0.05e-3) / 1e6):.0f} (doc 60)")
kfx = {0.20: 0.99878, 0.45: 0.99375, 0.05: 0.99990}
for z_, v_ in kfx.items():
    w(f"   Kf(x) curvature from the doc's table at +/-{z_:.2f} mm: {2 * (v_ - 1) / z_**2:+.4f} /mm^2 (doc uses -0.0877 from"
      f" a +/-0.05 mm finite difference)")
w("")

# =====================================================================================================
w("Sanity checks")
assert abs(F_FS - 0.34676) < 1e-4
w(f"   - F_FS = 520 g x 1.02 x g / 15 = {F_FS:.5f} N. PASS")
kc0 = chain_K(E_ST, 0.010, 0.05e-3, 2e-3, 0.0)
assert abs(kc0 / (EI_p / 2e-3) - 1) < 1e-3
w("   - Chain model reproduces E*I/L at zero tension. PASS")
assert abs(fit_rows[("single build nom", "square layers (ideal)")][0] - math.pi / 4 * (0.1143 / 0.1265) ** 2) < 1e-12
w("   - Square-packing fill = pi/4 (d/OD)^2 by construction. PASS")
assert re_max < 0
w("   - Closed loop stable with the stated controller (all poles in the left half plane). PASS")
y_chk = respond(u_step, TD_E)
assert abs(y_chk[int(4.0 / DT)] - 1) < 1e-6
w(f"   - FFT step response of T_d reaches 1 (integral action): {y_chk[int(4.0 / DT)]:.8f}. PASS")
q_eq, res_eq = base.solve([("R", (XC, 0, ZC + 0.03), np.array([0, 0, -1.0]), np.zeros(3))])
fz_ground = sum(-r[8] for r, e in zip(res_eq, base.els) if e["B"] is None) + \
    sum(-r[2] for r, e in zip(res_eq, base.els) if e["A"] is None)
assert abs(abs(fz_ground) - 1.0) < 1e-6
w(f"   - Frame model vertical equilibrium: ground reactions sum to {abs(fz_ground):.9f} N for a 1 N load. PASS")

(ROOT / "analysis/phase2_review_checks.out.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")
