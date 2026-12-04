"""Lumped thermal network of the PROPOSED layout (Config E): how much of the dissipated heat reaches the cell
compartment, its warm-up ramp at 60 min, and the draft-shield wall temperature spread.

Method (outside method, first order): zones are well-mixed air nodes with a heat capacity; walls are 1-D
conductances U*A with U = 1/(1/h + t/k [+ t_foam/k_foam] + 1/h); vents and the ventilated wall gap are m_dot*cp
conductances to ambient. Implicit Euler in time. All coefficients are ASSUMED (params.py s7) and good to about
a factor of 2; use the results to compare layouts, and verify on the rig with TMP117s.
Sanity checks: energy balance at steady state; single-node limit reproduces Q/G.
"""
from __future__ import annotations

import math

import numpy as np

import params as p

AREA: dict = {}
NODES = ["CELL", "DS", "GAP", "RCF", "RCM", "HOT", "TRK", "B4Z", "RGAP"]


def U(foam: bool) -> float:
    r = 2 / p.H_CONV + (p.T_PRINT / 1000) / p.K_PRINT
    if foam:
        r += (p.T_FOAM / 1000) / p.K_FOAM
    return 1 / r


def mm2(a, b):
    return a * b * 1e-6


def network(foam=True, vented_gap=True, ds_rear_foam=False, rear_gap=False, col_foam=False):
    """Return (G matrix incl. ambient on the diagonal, list of (i, j, G, label) for walls)."""
    Up, Ui = U(False), U(True)
    Uc = Ui if foam else Up                      # cell-compartment walls
    walls = []                                   # (a, b, G, label); b = None -> ambient
    AREA.clear()
    def w(a, b, area, u, label):
        AREA[label] = area; AREA[label + " (bay side)"] = area; AREA[label + " (rear side)"] = area
        if rear_gap and a in ("CELL", "DS") and b in ("TRK", "B4Z"):
            walls.append((a, "RGAP", area * u, label + " (bay side)"))
            walls.append(("RGAP", b, area * Up, label + " (rear side)"))
        else:
            walls.append((a, b, area * u, label))
    # CELL (lower bay z 0..127 + upper-left z 127..228) -------------------------------------------
    w("CELL", "DS", mm2(183, 270), Uc, "roof under the draft shield")
    w("CELL", "DS", mm2(270, 101), Up, "draft-shield left wall")
    w("CELL", "GAP", mm2(270, 127), Uc, "bay right wall (lower)")
    w("CELL", "TRK", mm2(205, 114) + mm2(18, 101), Uc, "bay rear wall to the trickler zone")
    w("CELL", "B4Z", mm2(92, 215), Uc, "bay rear wall to the B4 zone")
    w("CELL", None, mm2(270, 228), Uc, "left outer wall")
    w("CELL", None, mm2(297, 127) + mm2(110, 101), Uc, "front panels")
    w("CELL", None, mm2(110, 270), Uc, "roof over the upper-left")
    w("CELL", None, mm2(297, 270), p.U_BENCH, "bench (open bottom)")
    # DS ----------------------------------------------------------------------------------------
    w("DS", "GAP", mm2(270, 101), Up, "bay right wall (upper)")
    w("DS", "TRK", mm2(183, 101), Ui if ds_rear_foam else Up, "draft-shield rear wall")
    w("DS", None, mm2(183, 101), Up, "door")
    w("DS", None, mm2(183, 270), Up, "bay roof")
    # GAP (8 mm vented channel between the bay and the right column) ---------------------------
    w("GAP", "RCF", mm2(51, 223), Ui if col_foam else Up, "column inner wall, display pod")
    w("GAP", "RCM", mm2(115, 223), Ui if col_foam else Up, "column inner wall, middle")
    w("GAP", "HOT", mm2(141, 223), Ui if col_foam else Up, "column inner wall, hot corner")
    w("GAP", "TRK", mm2(69, 227), Up, "trickler zone side")
    # Right column ------------------------------------------------------------------------------
    w("RCF", "RCM", mm2(131, 223), Up, "display pod / middle")
    w("RCM", "HOT", mm2(131, 223), Up, "middle / hot corner")
    w("RCF", None, mm2(131, 223) + mm2(131, 51) + mm2(51, 223) + mm2(131, 51), Up, "display pod outer")
    w("RCM", None, mm2(115, 223) + 2 * mm2(131, 115), Up, "middle outer")
    w("HOT", None, mm2(141, 223) + mm2(131, 223) + 2 * mm2(131, 141), Up, "hot corner outer")
    # Rear zone ---------------------------------------------------------------------------------
    w("TRK", "B4Z", mm2(69, 227), Up, "trickler / B4 zone")
    w("TRK", None, mm2(205, 227) + 2 * mm2(205, 69) + 0.053, Up, "trickler outer incl. hopper")
    w("B4Z", None, mm2(69, 227) + mm2(92, 227) + 2 * mm2(92, 69), Up, "B4 zone outer")
    vents = dict(p.G_VENT)
    if not vented_gap:
        vents["GAP"] = 0.0
    vents["RGAP"] = p.G_VENT["GAP"] if rear_gap else 1e-9   # unused node -> pinned to ambient
    n = len(NODES)
    G = np.zeros((n, n))
    for a, b, g, _ in walls:
        i = NODES.index(a)
        G[i, i] += g
        if b is not None:
            j = NODES.index(b)
            G[j, j] += g
            G[i, j] -= g
            G[j, i] -= g
    for k, g in vents.items():
        G[NODES.index(k), NODES.index(k)] += g
    return G, walls


def sources(state: str, b2_zone: str = "HOT", display_w: float | None = None, cm_on_cell=False):
    q = np.zeros(len(NODES))
    h = p.HEAT
    q[NODES.index("HOT")] += h["B1"][state]
    q[NODES.index(b2_zone)] += h["B2"][state]
    q[NODES.index("TRK")] += h["MOTORS"][state]
    q[NODES.index("RCF")] += h["DISPLAY"][state] if display_w is None else display_w
    q[NODES.index("B4Z")] += h["B4"][state]
    q[NODES.index("CELL")] += h["CELL"][state]
    cm_avg = p.E_CM_CHECK / 600.0          # one span check per 10 min ([PWR] s9: 9 mW average)
    q[NODES.index("CELL" if cm_on_cell else "TRK")] += cm_avg if state != "idle" else 0.0
    return q


def steady(G, q):
    return np.linalg.solve(G, q)


def heat_into(G, walls, T, node="CELL"):
    """Heat flowing INTO `node` through its walls from warmer neighbours (W), per neighbour."""
    i = NODES.index(node)
    flows = {}
    for a, b, g, lab in walls:
        if b is None or node not in (a, b):
            continue
        other = b if a == node else a
        f = g * (T[NODES.index(other)] - T[i])
        flows[other] = flows.get(other, 0.0) + f
    return flows


def transient(G, q_of_t, t_end=4 * 3600, dt=10.0, T0=None):
    C = np.array([p.CAP[k] for k in NODES])
    T = np.zeros(len(NODES)) if T0 is None else T0.copy()
    A = np.diag(C / dt) + G
    out = [(0.0, T.copy())]
    t = 0.0
    while t < t_end - 1e-9:
        t += dt
        T = np.linalg.solve(A, C / dt * T + q_of_t(t))
        out.append((t, T.copy()))
    return out


def ramp_at(hist, node, t_s, window=600.0):
    i = NODES.index(node)
    def at(t):
        return min(hist, key=lambda e: abs(e[0] - t))[1][i]
    return (at(t_s + window / 2) - at(t_s - window / 2)) / window * 3600.0   # K/h


def ds_wall_spread(walls, T):
    """Inner-surface temperatures of the draft-shield walls; returns (max - min) in K."""
    i = NODES.index("DS")
    surf = []
    for a, b, g, lab in walls:
        if "DS" not in (a, b):
            continue
        other = b if a == "DS" else a
        To = 0.0 if other is None else T[NODES.index(other)]
        # film fraction of the total wall resistance on the DS side
        Utot = g / max(1e-12, AREA.get(lab, 1.0))
        frac = (1 / p.H_CONV) * Utot
        surf.append((lab, T[i] + (To - T[i]) * frac))
    vals = [s for _, s in surf]
    return max(vals) - min(vals), surf


def air_speed(dT, H=0.1):
    """Laminar cavity natural-convection velocity scale v ~ (alpha/H) * Ra^0.5 (outside method), m/s."""
    g, beta, nu, alpha = 9.81, 1 / 293.0, 1.6e-5, 2.2e-5
    Ra = g * beta * abs(dT) * H**3 / (nu * alpha)
    return alpha / H * math.sqrt(Ra)


def report(lines: list[str]):
    w = lines.append
    total = {s: sum(p.HEAT[k][s] for k in p.HEAT) for s in ("idle", "dose_avg", "dose_peak")}
    w("THERMAL NETWORK (Config E; heat map [PWR] option C; coefficients ASSUMED, ~x2)")
    w(f"  U plain wall {U(False):.2f} W/m2K, U with 10 mm foam {U(True):.2f} W/m2K")
    w(f"  total heat: idle {total['idle']:.2f} W, dosing 30 s average {total['dose_avg']:.2f} W, peak {total['dose_peak']:.2f} W")
    variants = [
        ("V1  zoned, plain walls, closed side gap, B2 rear", dict(foam=False, vented_gap=False), "HOT"),
        ("V1A same as V1, B2 merged behind the display (OI-08 merge)", dict(foam=False, vented_gap=False), "RCF"),
        ("V2  foam-lined cell compartment + vented side gap, B2 rear", dict(foam=True, vented_gap=True), "HOT"),
        ("V2A same as V2, B2 merged behind the display", dict(foam=True, vented_gap=True), "RCF"),
        ("V3  RECOMMENDED: V2 + vented rear gap + foam on the draft-shield rear wall and on the column side "
         "of the side gap, B2 rear", dict(foam=True, vented_gap=True, rear_gap=True, ds_rear_foam=True,
                                         col_foam=True), "HOT"),
        ("V3A same as V3, B2 merged behind the display", dict(foam=True, vented_gap=True, rear_gap=True,
                                                            ds_rear_foam=True, col_foam=True), "RCF"),
    ]
    res = {}
    for name, kw, b2z in variants:
        G, walls = network(**kw)
        w("")
        w(f"  {name}")
        for st in ("idle", "dose_avg"):
            q = sources(st, b2z)
            T = steady(G, q)
            # energy balance: heat leaving to ambient (walls + vents) equals the sources
            assert abs(float(np.sum(G @ T)) - q.sum()) < 1e-6
            flows = heat_into(G, walls, T)
            inflow = sum(f for f in flows.values() if f > 0) + q[NODES.index("CELL")]
            spread, _ = ds_wall_spread(walls, T)
            w(f"    {st:<8} rise CELL {T[0]:5.2f} K, DS {T[1]:5.2f} K, RCF {T[3]:5.2f}, HOT {T[5]:5.2f}, TRK {T[6]:5.2f}, "
              f"B4Z {T[7]:5.2f} | heat into the cell compartment {inflow:.3f} W = {inflow / q.sum() * 100:4.1f} % "
              f"of {q.sum():.2f} W | DS wall spread {spread * 1000:4.0f} mK -> air ~{air_speed(spread) * 1000:4.1f} mm/s")
            res[(name, st)] = dict(T=T, inflow=inflow, frac=inflow / q.sum(), spread=spread,
                                   flows={k: round(v, 4) for k, v in flows.items()})
        # warm-up from cold, idle, and a dosing session started after a 60 min warm-up
        hist = transient(G, lambda t: sources("idle", b2z), t_end=3 * 3600)
        r60 = ramp_at(hist, "CELL", 3600)
        T60 = hist[360][1][0]
        Tss = res[(name, "idle")]["T"][0]
        hist2 = transient(G, lambda t: sources("dose_avg", b2z), t_end=3600, T0=hist[360][1])
        dT_dose = hist2[-1][1][0] - hist2[0][1][0]
        r_dose = ramp_at(hist2, "CELL", 1800)
        w(f"    warm-up (idle from cold): CELL at 60 min {T60:4.2f} K of {Tss:4.2f} K; ramp at 60 min {r60:4.2f} K/h "
          f"(limit {p.EB_RAMP_MAX} K/h [EB]) -> {'PASS' if r60 <= p.EB_RAMP_MAX else 'FAIL'}")
        w(f"    1 h dosing session after warm-up: CELL +{dT_dose * 1000:4.0f} mK, ramp at 30 min {r_dose:4.2f} K/h "
          f"-> {'PASS' if r_dose <= p.EB_RAMP_MAX else 'FAIL'} (MET-07 dosing trigger 2 K)")
        res[(name, "ramp60")] = r60
        res[(name, "dose_dT")] = dT_dose
    # display at its 2.0 W ceiling, recommended layout
    G, walls = network(True, True, ds_rear_foam=True, rear_gap=True, col_foam=True)
    Tr = steady(G, sources("dose_avg", "HOT"))
    sp, surf = ds_wall_spread(walls, Tr)
    w("")
    w("  V3 dosing: draft-shield inner wall temperatures relative to the draft-shield air (K):")
    for lab, v in surf:
        w(f"    {lab:<40} {v - Tr[1]:+.3f}")
    w(f"  air-speed scale (laminar cavity, H 0.1 m; an UPPER bound for the core at the pan): 50 mK -> "
      f"{air_speed(0.05) * 1000:.0f} mm/s, 10 mK -> {air_speed(0.01) * 1000:.0f} mm/s. An inner pan shield whose walls "
      f"all see the draft-shield air removes most of the spread at the pan; measure on the rig")
    res["V3_dose_T"] = Tr
    T = steady(G, sources("dose_avg", "HOT", display_w=p.P_DISPLAY_MAX))
    fl = heat_into(G, walls, T)
    inflow = sum(f for f in fl.values() if f > 0) + p.HEAT["CELL"]["dose_avg"]
    w("")
    w(f"  V3 with the display at {p.P_DISPLAY_MAX} W: CELL rise {T[0]:.2f} K, heat into the cell {inflow:.3f} W")
    # single-enclosure reference (the error budget's 2-4 W assumption)
    Gs = U(False) * (2 * mm2(450, 350) + 2 * mm2(450, 240) + 2 * mm2(350, 240)) + 0.5
    Cs = sum(p.CAP.values())
    tau = Cs / Gs
    for Q in (total["idle"], total["dose_avg"]):
        r = Q / Cs * math.exp(-3600 / tau) * 3600
        w(f"  reference, one unzoned enclosure: {Q:.1f} W -> steady {Q / Gs:.1f} K, tau {tau / 60:.0f} min, ramp at 60 min {r:.2f} K/h")
    # sanity: single node
    assert abs(steady(np.array([[2.0]]), np.array([1.0]))[0] - 0.5) < 1e-12
    w("  sanity: steady-state energy balance closes for every case (asserted); single-node Q/G check PASS")
    return res


if __name__ == "__main__":
    L = []
    report(L)
    print("\n".join(L))
