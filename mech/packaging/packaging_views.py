"""Labelled top / front / side views of the packaging block model (matplotlib, analysis venv).

Run:  .venv/Scripts/python mech/packaging/packaging_views.py
Writes docs/phase2/img/packaging_{top,front,side}.svg (Config E) and packaging_{top,side}_configS.svg.
Projections are of the block bounding boxes / cylinders in layout.py (no hidden-line removal); structures are
drawn back to front so the nearer block's outline sits on top.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout as L  # noqa: E402
import params as p  # noqa: E402

IMG = HERE.parents[1] / "docs" / "phase2" / "img"
INK, MUTED = "#1f2328", "#6e7781"
plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans", "svg.fonttype": "none"})

# which blocks get a direct label in each view (keyword -> short text)
OFFSET = {  # (view, label) -> (dx, dy) in mm, to keep crowded labels apart
    ("top", "EMFC cell base"): (-60, -48), ("top", "lever r=15"): (-75, 10), ("top", "receptor + guide"): (40, -40),
    ("top", "CW"): (35, 22), ("top", "pan O100"): (0, -28), ("top", "tube carrier"): (0, -14), ("top", "hopper"): (0, 12),
    ("top", "CM lift"): (12, -4), ("top", "B2"): (0, 20), ("top", "B1 mains box"): (0, -45),
    ("side", "lever r=15"): (-45, 8), ("side", "receptor + guide"): (25, -10), ("side", "CW"): (0, 0),
    ("side", "pot O56"): (-62, 0), ("side", "sensor"): (40, 0), ("side", "EMFC cell base"): (0, -2),
    ("side", "CM lift"): (0, 10), ("side", "B4 (Al box)"): (0, -8), ("side", "pan O100"): (0, 10),
    ("side", "motors"): (0, 0), ("side", "tube carrier"): (0, 12), ("side", "tubes"): (-60, 6),
    ("front", "lever r=15"): (-40, 8), ("front", "receptor + guide"): (40, -12), ("front", "pot O56"): (0, -14),
    ("front", "CW"): (15, -25), ("front", "sensor"): (-12, 20), ("front", "B4 (Al box)"): (0, 0),
    ("front", "motors"): (0, 0), ("front", "tube carrier"): (0, 8), ("front", "CM lift"): (25, -28),
    ("front", "pan O100"): (-30, 8), ("front", "EMFC cell base"): (0, -3), ("front", "B2"): (0, 4),
}
LABELS = {
    "cell base": "EMFC cell base", "magnet pot": "pot O56", "lever": "lever r=15", "pan O100": "pan O100",
    "receptor": "receptor + guide", "optical sensor": "sensor", "counterweight": "CW",
    "B1 mains": "B1 mains box", "B2 controller": "B2", "display + B3": "LCD + B3", "B4 EMFC": "B4 (Al box)",
    "E-stop head": "E-stop", "ARM button": "ARM", "hopper (": "hopper", "check-mass lift": "CM lift",
    "coarse motor": "motors", "tube carrier": "tube carrier", "A&D FX-i/FZ-i body": "A&D FX-i/FZ-i",
    "A&D breeze break": "breeze break", "keep-out": "A&D conn. keep-out", "IEC C14": "IEC C14",
    "draft-shield door": "draft-shield door", "coarse tube": "tubes",
}


def label_for(b):
    for k, v in LABELS.items():
        if b.name.startswith(k) or k in b.name:
            return v
    return None


def proj(b, view):
    """Return a matplotlib patch for block b in view 'top' (x,y), 'front' (x,z), 'side' (y,z)."""
    ax_i = {"top": (0, 1), "front": (0, 2), "side": (1, 2)}[view]
    alpha = 0.35 if b.structure != "zone" else 0.15
    kw = dict(facecolor=b.color, edgecolor=INK if b.structure != "zone" else "#e74c3c", lw=0.5, alpha=1.0)
    kw["facecolor"] = matplotlib.colors.to_rgba(b.color, alpha)
    if b.structure == "zone":
        kw["linestyle"] = "--"
    if b.kind == "cylz" and view == "top":
        return Circle((b.lo[0], b.lo[1]), b.r, **kw)
    if b.kind == "cyly" and view == "front":
        return Circle((b.lo[0], b.lo[2]), b.r, **kw)
    if b.kind == "tube":
        (x0, y0, z0), (x1, y1, z1) = b.lo, b.hi
        i, j = ax_i
        a, c = (b.lo[i], b.lo[j]), (b.hi[i], b.hi[j])
        dx, dy = c[0] - a[0], c[1] - a[1]
        n = (dx * dx + dy * dy) ** 0.5
        if n < 1e-6:
            return Circle(a, b.r, **kw)
        nx, ny = -dy / n * b.r, dx / n * b.r
        return Polygon([(a[0] + nx, a[1] + ny), (c[0] + nx, c[1] + ny), (c[0] - nx, c[1] - ny),
                        (a[0] - nx, a[1] - ny)], closed=True, **kw)
    lo, hi = b.aabb()
    i, j = ax_i
    return Rectangle((lo[i], lo[j]), hi[i] - lo[i], hi[j] - lo[j], **kw)


def depth_key(b, view):
    lo, hi = b.aabb()
    # draw far blocks first: top view -> low z first; front -> large y first; side -> small x first (seen from the right)
    return {"top": lo[2], "front": -hi[1], "side": lo[0]}[view]


def dim(ax, a, b, off, text, vertical=False):
    if vertical:
        ax.annotate("", (off, a), (off, b), arrowprops=dict(arrowstyle="<->", lw=0.6, color=MUTED))
        ax.text(off - 4, (a + b) / 2, text, rotation=90, ha="right", va="center", color=MUTED)
    else:
        ax.annotate("", (a, off), (b, off), arrowprops=dict(arrowstyle="<->", lw=0.6, color=MUTED))
        ax.text((a + b) / 2, off - 4, text, ha="center", va="top", color=MUTED)


def draw(cfg, view, fname, title):
    bl = [b for b in L.blocks(cfg) if not ({"foot"} & b.tags and view != "top")]
    skip = ("floor", "column top cover", "bay roof", "rear wall") if view == "top" else ()
    if view == "side":
        skip = ("column right side", "left wall")
    if view == "front":
        skip = ("column front panel", "Config S front plate", "cell-compartment front panel", "upper-left front panel",
                "draft-shield door", "rear wall")
    bl = [b for b in bl if not any(b.name.startswith(s) for s in skip)]
    depth_ax, plane = {"top": (2, (0, 1)), "front": (1, (0, 2)), "side": (0, (1, 2))}[view]
    def facing_panel(b):
        sz = b.size()
        return sz[depth_ax] <= 10 and all(sz[k] > 60 for k in plane)
    bl = [b for b in bl if not facing_panel(b)]
    if view == "side":
        bl = [b for b in bl if b.aabb()[1][0] <= 305 or b.structure == "zone"]
    W = {"top": (p.FOOT_X, p.FOOT_Y), "front": (p.FOOT_X, 360), "side": (p.FOOT_Y, 360)}[view]
    fig, ax = plt.subplots(figsize=(W[0] / 55 + 1.6, W[1] / 55 + 1.4))
    for b in sorted(bl, key=lambda b: depth_key(b, view)):
        ax.add_patch(proj(b, view))
    # labels
    done = set()
    for b in bl:
        t = label_for(b)
        if not t or t in done:
            continue
        done.add(t)
        lo, hi = b.aabb()
        i, j = {"top": (0, 1), "front": (0, 2), "side": (1, 2)}[view]
        dx, dy = OFFSET.get((view, t), (0, 0))
        ax.text((lo[i] + hi[i]) / 2 + dx, (lo[j] + hi[j]) / 2 + dy, t, ha="center", va="center", color=INK, fontsize=6.5,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))
    # footprint and key dimensions
    if view == "top":
        ax.add_patch(Rectangle((0, 0), p.FOOT_X, p.FOOT_Y, fill=False, ec=INK, lw=1.0, ls="-"))
        dim(ax, 0, p.FOOT_X, -14, f"{p.FOOT_X:.0f} (ENV-02)")
        dim(ax, 0, p.FOOT_Y, -14, f"{p.FOOT_Y:.0f}", vertical=True)
        ax.plot([p.PAN_X], [p.PAN_Y], "+", color=INK, ms=8)
        ax.text(p.PAN_X + 3, p.PAN_Y - 9, f"pan datum ({p.PAN_X:.0f}, {p.PAN_Y:.1f})", color=INK, fontsize=6)
        if cfg == "E":
            for name, (zx0, zy0, _, zx1, zy1, _) in ((k, v[0]) for k, v in L.ZONES.items()):
                ax.add_patch(Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, fill=False, ec="#8250df", lw=0.6, ls=":"))
            ax.text(306, 3, "vented 8 mm gap", color="#8250df", fontsize=5.5, rotation=90, va="bottom")
            dim(ax, L.X_COIL, p.PAN_X, 140, f"{p.PAN_X - L.X_COIL:.0f} pot-pan")
        ax.text(p.FOOT_X / 2, -40, "FRONT", ha="center", color=MUTED, fontsize=7)
        ax.set_xlim(-30, p.FOOT_X + 10)
        ax.set_ylim(-50, p.FOOT_Y + 10)
    elif view == "front":
        ax.axhline(0, color=INK, lw=1.0)
        dim(ax, 0, p.FOOT_X, -12, f"{p.FOOT_X:.0f}")
        zt = max(b.aabb()[1][2] for b in bl)
        dim(ax, 0, zt, -14, f"{zt:.0f}", vertical=True)
        pz = p.PAN_E_Z if cfg == "E" else L.PAN_S_FLOOR
        ax.annotate("", (p.PAN_X + 60, pz), (p.PAN_X + 60, pz + p.DROP_H),
                    arrowprops=dict(arrowstyle="<->", lw=0.6, color=MUTED))
        ax.text(p.PAN_X + 63, pz + p.DROP_H / 2, f"drop {p.DROP_H:.0f}", color=MUTED, va="center")
        ax.set_xlim(-30, p.FOOT_X + 10)
        ax.set_ylim(-25, 360)
    else:
        ax.axhline(0, color=INK, lw=1.0)
        dim(ax, 0, p.FOOT_Y, -12, f"{p.FOOT_Y:.0f}")
        zt = max(b.aabb()[1][2] for b in bl)
        dim(ax, 0, zt, -14, f"{zt:.0f}", vertical=True)
        ax.text(0, -22, "FRONT", color=MUTED)
        ax.set_xlim(-30, p.FOOT_Y + 10)
        ax.set_ylim(-28, 360)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=8, color=INK, loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=5.5, length=2)
    ax.grid(color="#eaeef2", lw=0.4)
    ax.set_axisbelow(True)
    fig.tight_layout()
    IMG.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG / fname)
    plt.close(fig)
    print("wrote", IMG / fname)


if __name__ == "__main__":
    draw("E", "top", "packaging_top.svg",
         "Config E, top view (mm). Dotted: thermal zones. Cell lever along x, pot left; HMI + B1/B2 in the right column")
    draw("E", "front", "packaging_front.svg", "Config E, front view (panels removed)")
    draw("E", "side", "packaging_side.svg", "Config E, side elevation of the bay and rear zone (x < 305; right column not shown)")
    draw("S", "top", "packaging_top_configS.svg", "Config S, top view: A&D FX-i/FZ-i in the same bay, pan on the datum")
    draw("S", "side", "packaging_side_configS.svg", "Config S, side elevation (x < 305): carrier lowered 44.5 mm; dashed = A&D connector keep-out")
