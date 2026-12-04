"""Packaging study (Phase 2, Gate B): build123d block model of the whole machine, STEP export, solid
interference cross-check, and the packaging/thermal checks.

Run (CAD venv, Python 3.14, build123d 0.13.0):
    .venv-cad/Scripts/python mech/packaging/packaging_study.py
Writes:
    mech/packaging/exports/packaging_study.step          Config E (EMFC cell) - the Gate B layout
    mech/packaging/exports/packaging_study_configS.step  Config S (A&D FX-i/FZ-i in the same bay)
    mech/packaging/packaging_study.out.txt               all PASS/FAIL checks + thermal network
Views: .venv/Scripts/python mech/packaging/packaging_views.py  (matplotlib, labelled SVGs in docs/phase2/img/)
Doc:   docs/phase2/PACKAGING_STUDY.md
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build123d import (Axis, Box, Color, Compound, Cylinder, Location, Pos, Vector, export_step)  # noqa: E402

import checks  # noqa: E402
import layout as L  # noqa: E402
import params as p  # noqa: E402
import thermal  # noqa: E402

EXPORTS = HERE / "exports"


def hex_to_color(h):
    h = h.lstrip("#")
    return Color(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)


def solid(b: L.Block):
    if b.kind == "box":
        (x0, y0, z0), (x1, y1, z1) = b.lo, b.hi
        s = Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
    elif b.kind == "cylz":
        cx, cy, z0 = b.lo
        z1 = b.hi[2]
        s = Pos(cx, cy, (z0 + z1) / 2) * Cylinder(b.r, z1 - z0)
    elif b.kind == "cyly":
        cx, y0, cz = b.lo
        y1 = b.hi[1]
        s = Location((cx, (y0 + y1) / 2, cz), (90, 0, 0)) * Cylinder(b.r, y1 - y0)
    elif b.kind == "tube":
        a, c = Vector(*b.lo), Vector(*b.hi)
        d = c - a
        length = d.length
        cyl = Cylinder(b.r, length)                        # along +z, centred
        # rotate +z onto d
        z = Vector(0, 0, 1)
        axis = z.cross(d.normalized())
        ang = math.degrees(math.acos(max(-1.0, min(1.0, z.dot(d.normalized())))))
        if axis.length > 1e-9:
            cyl = cyl.rotate(Axis((0, 0, 0), axis.normalized()), ang)
        mid = a + d * 0.5
        s = Pos(mid.X, mid.Y, mid.Z) * cyl
    else:
        raise ValueError(b.kind)
    s.label = b.name
    s.color = hex_to_color(b.color)
    return s


def build(cfg):
    bl = L.blocks(cfg)
    solids = {b.name + f"#{i}": (b, solid(b)) for i, b in enumerate(bl)}
    groups = {}
    for key, (b, s) in solids.items():
        groups.setdefault(b.structure, []).append(s)
    children = []
    for g, ss in groups.items():
        c = Compound(children=ss)
        c.label = {"chassis": "chassis (own feet)", "trickler": "trickler (isolators)",
                   "scale": "scale (own feet, bench)", "zone": "keep-out zones"}[g]
        children.append(c)
    asm = Compound(children=children)
    asm.label = f"GraviMetra packaging study Config {cfg}"
    return bl, solids, asm


def solid_cross_check(bl, solids, lines):
    """True-solid intersection volumes for pairs that touch by design or are AABB-close."""
    w = lines.append
    items = list(solids.values())
    n_checked = 0
    issues = []
    for i, (a, sa) in enumerate(items):
        for b, sb in items[i + 1:]:
            if a.structure == b.structure or "zone" in (a.structure, b.structure):
                continue
            if checks.clearance(a, b) > 5:
                continue
            n_checked += 1
            v = (sa & sb).volume if checks.clearance(a, b) < 0.5 else 0.0
            if v > 1e-3:
                tag = "by design (slot/hole/isolator)" if checks.allowed_contact(a, b) else "INTERFERENCE"
                issues.append((a.name, b.name, v, tag))
    w(f"  solid cross-check: {n_checked} close pairs examined with build123d booleans")
    for a, b, v, tag in issues:
        w(f"    {a} <-> {b}: {v:.0f} mm3 overlap -> {tag}")
    bad = [x for x in issues if x[3] == "INTERFERENCE"]
    w(f"  [{'PASS' if not bad else 'FAIL'}] no unintended solid interference between separate structures")
    return not bad


def main():
    EXPORTS.mkdir(exist_ok=True)
    lines = ["PACKAGING STUDY - block model checks (mech/packaging/packaging_study.py)",
             f"pan datum x {p.PAN_X} y {p.PAN_Y}; Config S carrier shift {L.DZ_S:.1f} mm; params: "
             f"{len(p.REGISTRY)} entries ({sum(1 for v in p.REGISTRY.values() if v.status == 'ASSUMED')} ASSUMED)", ""]
    ok = checks.run(lines)
    lines.append("")
    for cfg, fname in (("E", "packaging_study.step"), ("S", "packaging_study_configS.step")):
        bl, solids, asm = build(cfg)
        lines.append(f"CAD Config {cfg}: {len(solids)} solids")
        ok &= solid_cross_check(bl, solids, lines)
        export_step(asm, str(EXPORTS / fname))
        lines.append(f"  exported exports/{fname}")
    lines.append("")
    thermal.report(lines)
    lines.append("")
    lines.append(f"OVERALL: {'ALL CHECKS PASS' if ok else 'FAILURES PRESENT'}")
    txt = "\n".join(lines)
    (HERE / "packaging_study.out.txt").write_text(txt + "\n", encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
