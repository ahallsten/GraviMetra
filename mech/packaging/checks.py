"""Packaging checks on the block layout (pure Python). Prints PASS/FAIL lines; used by packaging_study.py.

AABB (bounding-box) clearances are conservative for cylinders and angled tubes; packaging_study.py
cross-checks the flagged pairs with true build123d solids.
"""
from __future__ import annotations

import math

import layout as L
import params as p

POT = (L.X_COIL, p.PAN_Y, p.CELL_FOOT_H + p.BASE_T + p.POT_H / 2)
PAN_E = (p.PAN_X, p.PAN_Y, p.PAN_E_Z)


def clearance(a, b):
    """Signed AABB clearance (mm): > 0 gap along the best axis, <= 0 overlapping in all axes."""
    (al, ah), (bl, bh) = a.aabb(), b.aabb()
    seps = [max(bl[i] - ah[i], al[i] - bh[i]) for i in range(3)]
    return max(seps)


def point_box_dist(pt, blk):
    lo, hi = blk.aabb()
    d = [max(lo[i] - pt[i], 0, pt[i] - hi[i]) for i in range(3)]
    return math.sqrt(sum(x * x for x in d))


def allowed_contact(a, b):
    """Pairs that touch or pass through each other by design."""
    names = {a.name, b.name}
    tags = a.tags | b.tags
    if "isolator" in tags and any(("floor" in n) or ("frame plate" in n) for n in names):
        return True                                    # trickler frame <-> chassis floor through elastomer
    if "tube" in tags and any("bay rear wall" in n for n in names):
        return True                                    # tubes pass the bay rear wall slot (clearance hole)
    if "tube" in tags and "breeze_break" in tags:
        return True                                    # Config S: tubes enter through the printed port plate
    if "through_slot" in tags and any("bay rear wall" in n for n in names):
        return True                                    # check-mass fork through a sealed slot
    if "through_roof" in tags and "stem_hole" in tags:
        return True                                    # pan stem through the roof hole
    if "inside" in tags:
        return True                                    # A&D feet are inside its body block
    if "panel" in tags and any(k in n for n in names for k in ("panel", "wall", "front plate", "door")):
        return True                                    # panel-mounted parts in their own panel
    if "inside_B1" in tags and any("B1" in n for n in names):
        return True
    return False


def interferences(blocks, min_gap=p.CLEAR_MIN):
    """Pairs of different structures (scale vs anything, trickler vs chassis) closer than min_gap."""
    bad = []
    hw = [b for b in blocks if b.structure != "zone"]
    for i, a in enumerate(hw):
        for b in hw[i + 1:]:
            if a.structure == b.structure:
                continue
            if allowed_contact(a, b):
                continue
            c = clearance(a, b)
            if c < min_gap:
                bad.append((a.name, b.name, round(c, 1)))
    return bad


def chassis_internal(blocks):
    """Electronics / lift blocks against each other and the walls (same structure, must not collide)."""
    keys = ("B1 mains", "B2 ", "B4 ", "display", "E-stop body", "ARM", "check-mass lift", "IEC inlet body")
    parts = [b for b in blocks if b.structure == "chassis" and any(k in b.name for k in keys)]
    others = [b for b in blocks if b.structure == "chassis" and b not in parts and "foot" not in b.tags]
    bad = []
    for i, a in enumerate(parts):
        for b in parts[i + 1:] + others:
            if allowed_contact(a, b) or a is b:
                continue
            if clearance(a, b) < 0:
                bad.append((a.name, b.name, round(clearance(a, b), 1)))
    return bad


def manhattan(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


CABLE_POINTS = {
    # name: (from, to, criterion_mm or None, why)
    "B2-B3 8080 ribbon (2x20, ground-interleaved)": ((390, 255, 84), (377.5, 66, 150), 500,
        "series-terminated point-to-point: round trip <= WR phase/3 at 4.8 ns/m (WR >= 15 ns ASSUMED)"),
    "B1-B2 12 V / 5 V harness": ((395, 255, 63), (395, 260, 75), None, ""),
    "B2-B4 shielded cable (buffered loop analog, SPI, I2C, 6 V, PWR_FAIL)": ((340, 300, 84), (88, 312, 33), None,
        "route along the rear-wall floor channel, >= 40 mm from motor cables"),
    "B4-cell (coil 4-wire + heater, sensor, TMP117)": ((40, 279, 33), (25, 229, 34), 200,
        "photodiode currents to the TIAs: keep short (ASSUMED 200 mm)"),
    "B2-motor medium (left)": ((340, 300, 84), (L.MOTOR_X[0], 312, 125), 500, "TMC2209 motor lead (ASSUMED limit)"),
    "B2-motor coarse": ((340, 300, 84), (L.MOTOR_X[1], 312, 125), 500, ""),
    "B2-motor fine (right)": ((340, 300, 84), (L.MOTOR_X[2], 312, 125), 500, ""),
    "B2-check-mass lift (Config E)": ((340, 300, 84), (230, 305, 57), 500, ""),
    "B2-front panel (E-stop NC loop, ARM)": ((350, 255, 84), (377, 87, 70), None, ""),
    "B2-hopper lid Hall sensor": ((340, 300, 93), (200, 330, 340), None, ""),
}
CABLE_POINTS_MERGED = {
    "OI-08 merged: B2 (behind display)-motor medium": ((377.5, 66, 120), (L.MOTOR_X[0], 312, 125)),
    "OI-08 merged: B2-B4": ((377.5, 66, 120), (88, 312, 33)),
    "OI-08 merged: B1-B2 harness": ((395, 208, 63), (377.5, 66, 120)),
    "OI-08 merged: B2-check-mass lift": ((377.5, 66, 120), (230, 305, 57)),
}


def cable_len(a, b):
    return manhattan(a, b) * p.ROUTE_FACTOR + 50.0


def bed_fit(blocks):
    bed = sorted(p.BED)
    out = []
    seen = set()
    for b in blocks:
        if not b.printed or b.name in seen:
            continue
        seen.add(b.name)
        s = sorted(b.size())
        ok = all(si <= bi for si, bi in zip(s, bed))
        pieces = 1 if ok else math.ceil(max(b.size()) / (bed[1] - 6))
        out.append((b.name, b.size(), ok, pieces))
    return out


def vibration_table():
    rpm = {"coarse": (19.7, 136.2, 2), "medium": (4.1, 28.6, 3), "fine": (1.1, 7.8, 3)}   # trickler_sizing.out.txt s3, s5
    rows = []
    for st, (lo, hi, ratio) in rpm.items():
        f = [r * ratio / 60 * 200 for r in (lo, hi)]
        rows.append((st, lo * ratio, hi * ratio, f[0], f[1]))
    return rows


def run(lines: list[str], hood_ra=True):
    w = lines.append
    allpass = True

    def res(ok, msg):
        nonlocal allpass
        allpass &= bool(ok)
        w(f"  [{'PASS' if ok else 'FAIL'}] {msg}")

    for cfg in ("E", "S"):
        bl = L.blocks(cfg, right_angle_hood=hood_ra)
        hw = [b for b in bl if b.structure != "zone"]
        w(f"CONFIG {cfg} ({len(hw)} hardware blocks)")
        xs = [b.aabb() for b in hw]
        xmin, ymin = min(a[0][0] for a in xs), min(a[0][1] for a in xs)
        xmax, ymax = max(a[1][0] for a in xs), max(a[1][1] for a in xs)
        zmax = max(a[1][2] for a in xs)
        res(xmin >= 0 and ymin >= 0 and xmax <= p.FOOT_X and ymax <= p.FOOT_Y,
            f"footprint {xmax - xmin:.1f} x {ymax - ymin:.1f} mm within {p.FOOT_X:.0f} x {p.FOOT_Y:.0f} (ENV-02; "
            "mains cord and USB/RS-232 cable plugs excluded)")
        top = max(hw, key=lambda b: b.aabb()[1][2])
        w(f"  [INFO] overall height {zmax:.0f} mm ({top.name}); no height requirement exists")
        bad = interferences(bl)
        res(not bad, f"separate structures (scale / trickler / chassis) keep >= {p.CLEAR_MIN} mm: "
            + ("none closer" if not bad else "; ".join(f"{a} <-> {b} ({c} mm)" for a, b, c in bad)))
        bad2 = chassis_internal(bl)
        res(not bad2, "electronics/lift blocks free of walls and each other: "
            + ("OK" if not bad2 else "; ".join(f"{a} <-> {b}" for a, b, c in bad2)))
        tubes = [b for b in bl if "tube" in b.tags]
        pan = next(b for b in bl if b.name.startswith("pan O100") or b.name.startswith("A&D pan"))
        pan_floor = p.PAN_E_Z if cfg == "E" else L.PAN_S_FLOOR
        rim_top = pan.aabb()[1][2]
        out_bot = min(t.lo[2] - t.r for t in tubes)
        # bore bottom of the coarse tube = axis - bore/2
        coarse = next(t for t in tubes if t.name.startswith("coarse"))
        lip = coarse.lo[2] - p.TUBE_BORE["coarse"] / 2
        res(abs(lip - pan_floor - p.DROP_H) < 0.01, f"coarse outlet lip {lip - pan_floor:.1f} mm above the pan floor "
            f"(target {p.DROP_H:.0f}, [SM] s16)")
        res(out_bot - rim_top >= 10, f"tube OD bottoms clear the pan rim by {out_bot - rim_top:.1f} mm "
            "(pan lifts out under the outlets)")
        spread = max(math.hypot(t.lo[0] - p.PAN_X, t.lo[1] - p.PAN_Y) for t in tubes)
        res(spread <= 20, f"outlets within {2 * spread:.0f} mm circle about the pan centre "
            f"([TRK] asks O30: stagger outlet heights in Phase 4 if needed)")
        if cfg == "S":
            bb = next(b for b in bl if "breeze_break" in b.tags)
            cap_under = p.AND_BB_TOP - 5
            ttop = max(t.lo[2] + t.r for t in tubes)
            res(ttop <= cap_under - 10, f"tubes pass under the A&D breeze-break cap with {cap_under - ttop:.1f} mm")
            res(out_bot >= p.AND_BB_Z0 + 5, "tube entry height inside the 83.5 mm plate opening ([AND] s21)")
            res(bb.aabb()[1][1] < 274, f"A&D + breeze break inside the bay (rear at y {bb.aabb()[1][1]:.1f} / body "
                f"{L.AND_Y0 + p.AND_D:.1f} < bay wall 274)")
            for ra in (False, True):
                ko = next(b for b in L.config_s_blocks(ra) if "keepout" in b.tags)
                hits = [b.name for b in L.trickler_blocks(L.DZ_S) if clearance(b, ko) < 0]
                msg = (f"A&D rear-connector keep-out ({'90deg' if ra else 'straight'} DE-9 hood): "
                       + ("clear" if not hits else "collides with " + ", ".join(hits)))
                if ra:
                    res(not hits, msg)
                else:
                    w(f"  [FINDING] {msg} -> requirement: 90deg hood at the balance end")
            res(p.CARRIER_TRAVEL >= abs(L.DZ_S), f"carrier travel {p.CARRIER_TRAVEL:.0f} mm covers the Config S drop "
                f"of {abs(L.DZ_S):.1f} mm (A&D pan {L.PAN_S_FLOOR:.1f} vs EMFC pan {p.PAN_E_Z:.0f})")
        if cfg == "E":
            w("  Magnetic keep-out (pot centre at x %.0f, y %.1f, z %.1f):" % POT)
            for b in bl:
                if "stepper" in b.tags:
                    d = point_box_dist(POT, b)
                    res(d >= p.MAG_STEPPER_R, f"{b.name}: {d:.0f} mm from the pot centre (>= {p.MAG_STEPPER_R:.0f})")
            near = sorted({b.name for b in bl if b.structure != "zone" and point_box_dist(POT, b) <= p.MAG_FASTENER_R})
            w(f"  [INFO] blocks within {p.MAG_FASTENER_R:.0f} mm of the pot -> non-magnetic (A4/316, brass, Al) "
              f"fasteners and no steel: {', '.join(near)}")
            lid = next(b for b in bl if "lid_magnet" in b.tags)
            w(f"  [INFO] hopper-lid Hall magnet {point_box_dist(POT, lid):.0f} mm from the pot")
            w("  Heat sources: nearest distance (mm) to the pot centre / axis gap to the lever box / to the pan centre:")
            lever = next(b for b in bl if "lever" in b.tags)
            for key in ("B1 mains", "B2 ", "display", "B4 ", "check-mass lift"):
                for b in bl:
                    if b.name.startswith(key) or (key.strip() in b.name and b.heat):
                        dl = max(0.0, clearance(b, lever))
                        w(f"    {b.name:<38} pot {point_box_dist(POT, b):5.0f}  lever {dl:5.0f}  pan "
                          f"{point_box_dist(PAN_E, b):5.0f}")
                        break
            for b in bl:
                if "stepper" in b.tags and "motor" in b.name:
                    dl = max(0.0, clearance(b, lever))
                    w(f"    {b.name:<38} pot {point_box_dist(POT, b):5.0f}  lever {dl:5.0f}  pan "
                      f"{point_box_dist(PAN_E, b):5.0f}")
            # ground paths
            cf = [b for b in bl if "foot" in b.tags and b.structure == "scale"]
            hf = [b for b in bl if "foot" in b.tags and b.structure == "chassis"]
            dmin = min(math.hypot(a.lo[0] - c.lo[0], a.lo[1] - c.lo[1]) for a in cf for c in hf)
            res(dmin >= p.TRK_TO_CELL_FEET_MIN, f"chassis feet (carry trickler + electronics) to cell feet on the bench: "
                f"{dmin:.0f} mm (>= {p.TRK_TO_CELL_FEET_MIN:.0f})")
        w("")

    w("CABLES (Manhattan x %.2f + 50 mm)" % p.ROUTE_FACTOR)
    for name, (a, b, crit, why) in CABLE_POINTS.items():
        l = cable_len(a, b)
        if crit:
            res(l <= crit, f"{name}: {l:.0f} mm (<= {crit}) {why}")
        else:
            w(f"  [INFO] {name}: {l:.0f} mm {why}")
    tpd = p.RIBBON_TPD * 1e-3      # ns/mm
    lr = cable_len(*CABLE_POINTS["B2-B3 8080 ribbon (2x20, ground-interleaved)"][:2])
    w(f"  [INFO] ribbon round trip {2 * lr * tpd:.1f} ns vs WR phase {p.WR_PHASE_MIN:.0f} ns (ASSUMED, OI-12)")
    for name, (a, b) in CABLE_POINTS_MERGED.items():
        w(f"  [INFO] {name}: {cable_len(a, b):.0f} mm")
    as_ = (cable_len((370, 350, 84), (150, 350, 40)) + cable_len((150, 350, 40), (150, 267.5, 50)) - 50)
    w(f"  [INFO] Config S: rear-panel DE-9 -> rear grommet -> A&D rear port: ~{as_:.0f} mm -> use a 0.5-1 m straight F-F cable "
      "with a 90deg hood at the balance end")
    w("")

    w(f"PRINTED PARTS vs X2D bed {p.BED} (any orientation)")
    names = set()
    for cfg in ("E", "S"):
        for n, s, ok, k in bed_fit(L.blocks(cfg)):
            if n in names:
                continue
            names.add(n)
            w(f"  [{'fits ' if ok else 'SPLIT'}] {n:<52} {s[0]:6.1f} x {s[1]:6.1f} x {s[2]:6.1f}"
              + ("" if ok else f" -> {k} pieces (lap/dovetail joint, or SendCutSend sheet)"))
    w("")

    w("VIBRATION: stepper full-step excitation (trickler_sizing s3/s5 speed bands)")
    w(f"  {'stage':<7}{'motor rpm':>14}{'full-step Hz':>16}")
    for st, r0, r1, f0, f1 in vibration_table():
        w(f"  {st:<7}{r0:6.0f} -{r1:6.0f}{f0:8.0f} -{f1:6.0f}")
    w("  Servo crossover 25 Hz (D-063); readout sinc2 x 100 ms nulls at 10 Hz multiples, sinc3 x 0.33 s at 3 Hz (D-068).")
    w("  The fine stage (10-80 Hz) sits in the isolators' resonance band (ASSUMED 20-40 Hz): final reads are motors-off")
    w("  (DSP-07); the coarse stage (130-900 Hz) is well isolated. Measure on the rig (OI-32).")
    w("")
    w(f"CHECKS {'ALL PASS' if allpass else 'HAVE FAILURES (see above)'}")
    return allpass


if __name__ == "__main__":
    out = []
    run(out)
    print("\n".join(out))
