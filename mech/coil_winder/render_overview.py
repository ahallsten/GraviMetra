"""Overview render of the coil-winder assembly from exports/coil_winder_asm_preview.stl.

Run (main venv, needs matplotlib):  .venv/Scripts/python mech/coil_winder/render_overview.py
Writes exports/coil_winder_overview.png (isometric shaded view + top view).
"""
import pathlib
import struct

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

EXP = pathlib.Path(__file__).resolve().parent / "exports"


def read_stl(path):
    data = path.read_bytes()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        tris = []
        cur = []
        for line in data.decode("ascii", "ignore").splitlines():
            t = line.strip().split()
            if t and t[0] == "vertex":
                cur.append([float(v) for v in t[1:4]])
                if len(cur) == 3:
                    tris.append(cur)
                    cur = []
        return np.array(tris)
    n = struct.unpack("<I", data[80:84])[0]
    arr = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return arr["v"].astype(float)


def shade(tris, light=(0.4, -0.6, 0.7)):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    l_ = np.array(light) / np.linalg.norm(light)
    k = 0.35 + 0.65 * np.abs(n @ l_)
    base = np.array([0.45, 0.58, 0.72])
    return np.clip(k[:, None] * base, 0, 1)


def main():
    tris = read_stl(EXP / "coil_winder_asm_preview.stl")
    fig = plt.figure(figsize=(14, 7), dpi=110)
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    pc = Poly3DCollection(tris, facecolors=shade(tris), edgecolors="none", linewidths=0)
    ax.add_collection3d(pc)
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    c = (lo + hi) / 2
    r = (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(c[2] - r / 2, c[2] + 1.5 * r)
    ax.view_init(elev=24, azim=-58)
    ax.set_box_aspect((1, 1, 1))
    ax.set_xlabel("X (mandrel axis) mm")
    ax.set_ylabel("Y mm")
    ax.set_zlabel("Z mm")
    ax.set_title("Coil winder, isometric (printed parts + bought-part stand-ins)")
    ax2 = fig.add_subplot(1, 2, 2)
    order = np.argsort(tris[:, :, 2].mean(1))
    for t, col in zip(tris[order], shade(tris[order], (0, 0, 1))):
        ax2.fill(t[:, 0], t[:, 1], color=col, linewidth=0)
    ax2.set_aspect("equal")
    ax2.set_xlabel("X mm")
    ax2.set_ylabel("Y mm (operator at -Y, wire supply at +Y)")
    ax2.set_title("Top view")
    fig.tight_layout()
    out = EXP / "coil_winder_overview.png"
    fig.savefig(out)
    print("wrote", out, len(tris), "triangles")


if __name__ == "__main__":
    main()
