"""Coil-winding jig for the EMFC coil (4 x AWG 37 in hand), build123d 0.13.

Run (CAD venv):  .venv-cad/Scripts/python mech/coil_winder/coil_winder.py
Writes mech/coil_winder/exports/: one STL per printed part (in print orientation), coil_winder_asm.step
(assembly: printed parts + simple stand-ins for bought parts), coil_winder_parts.3mf (all printed parts,
one object each, if the Mesher works) and parts_report.txt (bounding boxes, bed-fit check).

All dimensions come from params.py.  Every part is modelled in its print orientation (flat face on Z = 0);
ASM gives the transform into the assembly frame (X = mandrel axis, Y = back, Z = up, x = 0 at the headstock
front face, base top at Z = 0).  Status: PROPOSED tooling design (D-070), not part of the weighing cell.
"""
import math
import pathlib
import sys

from build123d import (Align, Box, Compound, Cone, Cylinder, Location, Mesher, Part, Pos, Rot,
                       export_step, export_stl)

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import params as P  # noqa: E402

EXP = HERE / "exports"
EXP.mkdir(exist_ok=True)
MIN = (Align.CENTER, Align.CENTER, Align.MIN)
CMIN = (Align.MIN, Align.MIN, Align.MIN)
H = P.HOLE_ALLOW


def cyl(r, h, x=0, y=0, z=0):
    return Pos(x, y, z) * Cylinder(r, h, align=MIN)


def box(lx, ly, lz, x=0, y=0, z=0, align=MIN):
    return Pos(x, y, z) * Box(lx, ly, lz, align=align)


def hole(d, h, x=0, y=0, z=-0.1):
    return cyl((d + H) / 2, h + 0.2, x, y, z)


def xcyl(r, l, x, y, z):
    """Cylinder along +X starting at x."""
    return Pos(x, y, z) * (Rot(0, 90, 0) * Cylinder(r, l, align=MIN))


def ycyl(r, l, x, y, z):
    """Cylinder along +Y starting at y."""
    return Pos(x, y, z) * (Rot(-90, 0, 0) * Cylinder(r, l, align=MIN))


# ===================================================================== mandrel
def arbor():
    """Hub/handwheel + 1:10 taper + tailstock socket stub. Printed hub-down, axis = Z."""
    hub = cyl(P.HUB_D / 2, P.HUB_T)
    for i in range(24):                                   # grip flutes on the handwheel rim
        a = 2 * math.pi * i / 24
        hub -= cyl(2.0, P.HUB_T + 0.2, (P.HUB_D / 2 + 0.6) * math.cos(a), (P.HUB_D / 2 + 0.6) * math.sin(a), -0.1)
    d_end = P.ARBOR_D0 - P.TAPER * P.ARBOR_TAPER_L
    taper = Pos(0, 0, P.HUB_T) * Cone(P.ARBOR_D0 / 2, d_end / 2, P.ARBOR_TAPER_L, align=MIN)
    stub = cyl(P.ARBOR_STUB_D / 2, P.ARBOR_STUB_L, z=P.HUB_T + P.ARBOR_TAPER_L)
    part = hub + taper + stub
    z_end = P.HUB_T + P.ARBOR_TAPER_L + P.ARBOR_STUB_L
    part -= cyl((P.ARBOR_SOCKET_D + H) / 2, P.ARBOR_SOCKET_L + 0.1, z=z_end - P.ARBOR_SOCKET_L)
    for i in range(4):                                    # flange coupling: 4 x M3 inserts on PCD 16
        a = math.pi / 4 + i * math.pi / 2
        part -= hole(P.INS_M3_D, P.INS_M3_L, P.FLANGE_CPL_PCD / 2 * math.cos(a), P.FLANGE_CPL_PCD / 2 * math.sin(a))
    for i in range(3):                                    # sleeve pull screws: M4 inserts, face side
        a = math.radians(90 + 120 * i)
        part -= hole(P.INS_M4_D, P.INS_M4_L, P.SLEEVE_SCREW_PCD / 2 * math.cos(a),
                     P.SLEEVE_SCREW_PCD / 2 * math.sin(a), P.HUB_T - P.INS_M4_L)
    part -= cyl(1.6, 4, 0, 0, -0.1)                       # centring mark for the flange coupling
    return part


def sleeve():
    """Expanding C-ring sleeve with flange; internal 1:10 taper matching the arbor. Flange down."""
    d_b0 = P.SLEEVE_OD - 2 * P.SLEEVE_WALL_MIN           # bore at the flange end
    d_b1 = d_b0 - P.TAPER * P.SLEEVE_L
    body = cyl(P.SLEEVE_FLANGE_D / 2, P.SLEEVE_FLANGE_T) + cyl(P.SLEEVE_OD / 2, P.SLEEVE_L)
    body -= Pos(0, 0, -0.01) * Cone((d_b0 + 0.3) / 2, (d_b1 + 0.3) / 2, P.SLEEVE_L + 0.02, align=MIN)
    body -= box(P.SLEEVE_SLIT, P.SLEEVE_FLANGE_D, P.SLEEVE_L + 1, 0, P.SLEEVE_FLANGE_D / 2, -0.5)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        body -= hole(P.M4_CLR, P.SLEEVE_FLANGE_T, P.SLEEVE_SCREW_PCD / 2 * math.cos(a), P.SLEEVE_SCREW_PCD / 2 * math.sin(a))
        a2 = a + math.radians(60)
        body -= hole(P.INS_M4_D, P.SLEEVE_FLANGE_T, P.SLEEVE_SCREW_PCD / 2 * math.cos(a2), P.SLEEVE_SCREW_PCD / 2 * math.sin(a2))
    body -= hole(P.INS_M3_D, P.INS_M3_L - 2.0, P.LEAD_POST_R, -6.0, P.SLEEVE_FLANGE_T - (P.INS_M3_L - 2.0))  # lead anchor
    return body


def cheek_half():
    """Half of a split cheek ring (print 4: two per cheek). Winding face on the bed. Lead groove in the bore."""
    r_o, r_i = P.CHEEK_OD / 2, P.CHEEK_BORE / 2
    ring = cyl(r_o, P.CHEEK_T) - cyl(r_i, P.CHEEK_T + 0.2, z=-0.1)
    half = ring & box(P.CHEEK_OD + 2, r_o + 1, P.CHEEK_T + 1, 0, P.CHEEK_SPLIT_GAP / 2, -0.5, align=(Align.CENTER, Align.MIN, Align.MIN))
    xs = (r_i + r_o) / 2
    for sx in (-1, 1):                                      # clamp screws across the split (M3 x 16 + nut)
        half -= ycyl((P.M3_CLR + H) / 2, r_o, sx * xs, -1, P.CHEEK_T / 2)
        half -= Pos(sx * xs, 7.0, P.CHEEK_T / 2) * Box(P.M3_NUT_AF + 0.3, 3.0, P.CHEEK_T + 1, align=(Align.CENTER, Align.MIN, Align.CENTER))
    half -= box(P.CHEEK_LEAD_GROOVE_W, 2 * P.CHEEK_LEAD_GROOVE_D, P.CHEEK_T + 1, 0, r_i, -0.5,
                align=(Align.CENTER, Align.CENTER, Align.MIN))          # axial lead groove at 12 o'clock
    half -= Pos(0, r_o, P.CHEEK_T) * (Rot(0, 0, 45) * Box(2.0, 2.0, 2.0))    # rim notch = lead angle mark
    return half


def cheek_gauge():
    """C-shaped spacer, thickness = coil height, sets the cheek spacing."""
    g = cyl(22.0, P.COIL_H) - cyl((P.BOBBIN_OD + 0.3) / 2, P.COIL_H + 0.2, z=-0.1)
    g -= box(P.BOBBIN_OD + 0.4, 30, P.COIL_H + 1, 0, 0, -0.5, align=(Align.CENTER, Align.MIN, Align.MIN))
    return g


def brg_spacer():
    return cyl(5.75, P.SPACER_T) - cyl((P.ROD_D + 0.25) / 2, P.SPACER_T + 0.2, z=-0.1)


# ===================================================================== headstock / tailstock / base
def headstock():
    """Motor plate + coupling cavity + two 608 seats. Printed standing on its base face. Assembly frame directly."""
    x0, ax = P.HS_X0, P.AXIS_H
    hs = box(-x0, P.HS_W, ax + 24, x0, 0, 0, align=(Align.MIN, Align.CENTER, Align.MIN))
    # coupling + collar cavity, open on top for set-screw access
    hs -= box(P.HS_CAV_L, 30, ax + 30, x0 + P.HS_PLATE_T, 0, ax - 16, align=(Align.MIN, Align.CENTER, Align.MIN))
    hs -= xcyl(P.NEMA17_BOSS_D / 2 + 0.6, P.HS_PLATE_T + 1, x0 - 0.5, 0, ax)
    for sy in (-1, 1):
        for sz in (-1, 1):
            hs -= xcyl((P.M3_CLR + H) / 2, P.HS_PLATE_T + 1, x0 - 0.5, sy * P.NEMA17_HOLE_PITCH / 2, ax + sz * P.NEMA17_HOLE_PITCH / 2)
    xb0 = x0 + P.HS_PLATE_T + P.HS_CAV_L
    hs -= xcyl((P.ROD_D + 1.5) / 2, -xb0 + 1, xb0 - 0.5, 0, ax)                 # shaft clearance
    hs -= xcyl(P.B608_SEAT / 2, P.B608_W + 0.1, xb0 - 0.1, 0, ax)               # rear 608
    hs -= xcyl(P.B608_SEAT / 2, P.B608_W + 0.1, -P.B608_W, 0, ax)               # front 608
    hs -= box(-xb0 - 2 * P.B608_W - 6, 26, 30, xb0 + P.B608_W + 3, 0, ax - 15 + 4,
              align=(Align.MIN, Align.CENTER, Align.MIN))                      # lightening window between seats
    for xx in (x0 + 8, -8):                                                    # 4 x M4 to the base (inserts in base)
        for sy in (-1, 1):
            hs -= Pos(xx, sy * (P.HS_W / 2 - 6), -0.1) * Cylinder((P.M4_CLR + H) / 2, 12, align=MIN)
            hs -= Pos(xx, sy * (P.HS_W / 2 - 6), 10) * Cylinder(P.M4_HEAD_D / 2 + 0.4, ax, align=MIN)
    return hs


def tailstock():
    """608 live-centre block on a slotted foot. Assembly frame: placed at its engaged position by ASM."""
    ax = P.AXIS_H
    t = box(P.TS_L, P.TS_W, 6, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    t += box(14, 34, ax + 16, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    t -= xcyl(P.B608_SEAT / 2, P.B608_W + 0.1, -7.05, 0, ax)                     # 608 seat (open to the arbor side)
    t -= xcyl(6.0, 20, -10, 0, ax)                                               # pin clearance through
    # slotted tongue toward -X: when engaged the base screws sit near the slot's +X end, so the block retracts TS_SLOT_L
    t += box(P.TS_SLOT_L + 40, 20, 6, -(P.TS_SLOT_L + 40) / 2 + 4, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    t -= box(P.TS_SLOT_L + 36, P.M5_CLR + H, 8, -(P.TS_SLOT_L + 36) / 2 + 3, 0, -1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return t


def base():
    """Base plate with heat-set insert holes. Ribs underneath. Assembly frame (top at Z = 0)."""
    lx, ly = P.BASE_X1 - P.BASE_X0, P.BASE_Y1 - P.BASE_Y0
    cx, cy = (P.BASE_X1 + P.BASE_X0) / 2, (P.BASE_Y1 + P.BASE_Y0) / 2
    b = box(lx, ly, P.BASE_T, cx, cy, -P.BASE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for yy in (P.BASE_Y0 + 4, -10, 30, P.BASE_Y1 - 4):                          # ribs along X
        b += box(lx - 8, 4, P.BASE_RIB_H, cx, yy, -P.BASE_T - P.BASE_RIB_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for xx in (P.BASE_X0 + 4, 0, 80, P.BASE_X1 - 4):                            # ribs along Y
        b += box(4, ly - 8, P.BASE_RIB_H, xx, cy, -P.BASE_T - P.BASE_RIB_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    ins = []
    for xx in (P.HS_X0 + 8, -8):                                                # headstock
        for sy in (-1, 1):
            ins.append((xx, sy * (P.HS_W / 2 - 6), "M4"))
    x_ts = P.X_ARBOR_END + 2 + P.TS_L / 2                                       # tailstock slot screws
    for dx in (-3.0, -33.0):
        ins.append((x_ts + dx, 0, "M5"))
    for xx in (P.TRAV_X_MOTOR_FACE - 3, P.TRAV_X_IDLER + 4):                    # traverse end blocks
        for dy in (-12, 12):
            ins.append((xx, P.TRAV_Y + dy, "M4"))
    for (xx, yy, k) in ins:
        d, l = {"M4": (P.INS_M4_D, P.INS_M4_L), "M5": (P.INS_M5_D, P.INS_M5_L)}[k]
        b -= hole(d, l, xx, yy, -l)
    for xx in (P.BASE_X0 + 10, P.BASE_X1 - 10):                                 # rear clip for the tension bar
        b -= hole(P.INS_M4_D, P.INS_M4_L, xx, P.BASE_Y1 - 6, -P.INS_M4_L)
    return b


# ===================================================================== traverse
def trav_end(motor):
    """Traverse end block: rods at Z_SCREW -/+ DZ, lead screw / motor at Z_SCREW. Assembly frame, face at x = 0 local."""
    zs, dz = P.TRAV_Z_SCREW, P.TRAV_ROD_DZ
    t = 8.0
    e = box(t, 48, zs + 24, 0, 0, 0, align=(Align.MIN, Align.CENTER, Align.MIN))
    e += box(14, 48, 6, -3, 0, 0, align=(Align.MIN, Align.CENTER, Align.MIN))   # foot
    for sz in (-1, 1):
        e -= xcyl((P.ROD_D - 0.05) / 2, t - 2, 2.0, 0, zs + sz * dz)             # rod sockets (press, blind)
    if motor:
        e -= xcyl(P.NEMA17_BOSS_D / 2 + 0.6, t + 1, -0.5, 0, zs)
        for sy in (-1, 1):
            for sz in (-1, 1):
                e -= xcyl((P.M3_CLR + H) / 2, t + 1, -0.5, sy * P.NEMA17_HOLE_PITCH / 2, zs + sz * P.NEMA17_HOLE_PITCH / 2)
    else:
        e -= xcyl(4.6, t + 1, -0.5, 0, zs)                                       # loose guide for the screw end
    for dy in (-12, 12):
        e -= Pos(4, dy, -0.1) * Cylinder((P.M4_CLR + H) / 2, 8, align=MIN)
    return e


def carriage():
    """Two LM8UU on the stacked rods, T8 flange nut between. Assembly frame (x centred at 0 local)."""
    zs, dz, L = P.TRAV_Z_SCREW, P.TRAV_ROD_DZ, P.TRAV_CARR_L
    c = box(L, 24, 2 * dz + 22, 0, 0, zs - dz - 11, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for sz in (-1, 1):
        c -= xcyl((P.LM8UU_D + 0.2) / 2, L + 1, -L / 2 - 0.5, 0, zs + sz * dz)
        c -= box(L + 1, 2.0, 2 * 4, 0, -12, zs + sz * dz, align=(Align.CENTER, Align.CENTER, Align.CENTER))  # zip-tie relief
    c -= xcyl((P.T8_NUT_BODY_D + 0.6) / 2, L + 1, -L / 2 - 0.5, 0, zs)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        c -= xcyl((P.INS_M3_D + H) / 2, P.INS_M3_L, L / 2 - P.INS_M3_L + 0.1, P.T8_NUT_PCD / 2 * math.cos(a),
                  zs + P.T8_NUT_PCD / 2 * math.sin(a))
    ztop = zs + dz + 11
    for dx in (-9, 9):                                                            # guide-head mount (inserts)
        c -= hole(P.INS_M3_D, P.INS_M3_L, dx, -6, ztop - P.INS_M3_L)
    return c


def guide_head():
    """Arm from the carriage top to the comb (5 pins) and lay bar at (GUIDE_Y, AXIS_H + GUIDE_DZ).
    Printed lying on its side (local frame = assembly frame relative to the carriage)."""
    ztop = P.TRAV_Z_SCREW + P.TRAV_ROD_DZ + 11
    y_c = -6.0                                   # carriage-local Y of the mount screws
    zc = P.AXIS_H + P.GUIDE_DZ                    # comb height
    dy = P.GUIDE_Y - P.TRAV_Y                     # comb Y relative to the carriage (negative = toward the coil)
    g = box(28, 14, 5, 0, y_c, ztop, align=(Align.CENTER, Align.CENTER, Align.MIN))           # foot
    for dx in (-9, 9):                                                            # slots for height trim
        g -= box(P.M3_CLR + H, 3.5, 7, dx, y_c, ztop - 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    g += box(12, 5, zc - ztop + 6, 0, y_c, ztop, align=(Align.CENTER, Align.CENTER, Align.MIN))    # upright
    g += box(12, abs(dy + 6) + 6, 6, 0, (y_c + dy) / 2, zc - 3, align=(Align.CENTER, Align.CENTER, Align.MIN))  # beam
    g += box(14, 8, 10, 0, dy, zc - 5, align=(Align.CENTER, Align.CENTER, Align.MIN))         # comb block
    g -= box(8, 3.0, 4, 0, dy, zc - 2, align=(Align.CENTER, Align.CENTER, Align.MIN))          # wire window
    for i in range(5):                                                            # comb pin holes (vertical)
        x = (i - 2) * P.COMB_PIN_PITCH
        g -= Pos(x, dy + 1.5, zc - 6) * Cylinder((P.COMB_PIN_D - 0.05) / 2, 12, align=MIN)
    g -= xcyl((P.LAY_BAR_D - 0.05) / 2, 16, -8, dy - 2.5, zc - 0.6)              # lay bar (along X), wires pass under
    return g


# ===================================================================== wire supply
def tensioner_body():
    """Felt-pad tensioner; wire runs along Y at Z = 14. Printed upright."""
    zw = 14.0
    b = box(26, 40, 34, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    b -= box(20, 24, 40, 0, 0, zw - P.FELT_T - 2, align=(Align.CENTER, Align.CENTER, Align.MIN))    # pad pocket
    b += box(20, 24, zw - P.FELT_T, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))        # lower-pad platform
    b += box(26, 40, 4, 0, 0, 30, align=(Align.CENTER, Align.CENTER, Align.MIN))                # top bridge
    b -= hole(P.INS_M4_D, 4, 0, 0, 30)                                                          # knob screw insert
    for y0 in (11.5, -20.5):                                                                    # eyelet seats, both ends
        b -= ycyl(P.EYELET_SEAT_D / 2, 9, 0, y0, zw)
    b -= box(4, 41, 3, 0, 0, zw - 1.5, align=(Align.CENTER, Align.CENTER, Align.MIN))           # wire channel
    for sx in (-8, 8):
        b -= hole(P.M3_CLR, 6, sx, 0, -0.1)                                                     # to the tension bar
    return b


def tensioner_presser():
    p = box(19.4, 23.4, 8, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    p -= hole(6.6, 6, 0, 0, 2.1)                                                                # spring seat (dia 6)
    return p


def tensioner_knob():
    k = cyl(9, 8)
    for i in range(10):                                                                         # 10 index flutes
        a = 2 * math.pi * i / 10
        k -= cyl(1.2 if i else 1.8, 8.2, 9 * math.cos(a), 9 * math.sin(a), -0.1)
    k -= hole(P.M4_HEAD_D, 4, 0, 0, 4.1)                                                         # M4 head pressed in
    k -= hole(P.M4_CLR, 8.2)
    return k


def tension_bar():
    """Stand with 4 tensioner seats; foot bolts to the base rear edge. Printed on its back (Y), assembly frame local."""
    lx = 4 * P.TENS_PITCH + 24
    zt = P.TENS_Z - 14.0
    t = box(lx, 6, zt, 0, 0, 0, align=(Align.CENTER, Align.MIN, Align.MIN))
    t += box(lx, 30, 6, 0, 0, zt - 6, align=(Align.CENTER, Align.MIN, Align.MIN))               # shelf
    t += box(lx, 60, 6, 0, 0, 0, align=(Align.CENTER, Align.MIN, Align.MIN))                    # foot
    for i in range(4):
        x = (i - 1.5) * P.TENS_PITCH
        for sx in (-8, 8):
            t -= hole(P.INS_M3_D, P.INS_M3_L, x + sx, 15, zt - P.INS_M3_L)
    t -= box(lx - 30, 7, zt - 30, 0, -0.5, 15, align=(Align.CENTER, Align.MIN, Align.MIN))       # lightening
    return t


def spool_stand():
    s = box(90, 90, 5, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    s += cyl((P.PAYOFF_BORE - 0.25) / 2, 10, z=5) + cyl((P.SPOOL_PEG_D - 0.3) / 2, 45, z=15)
    s += box(10, 8, 165, 0, 40, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))               # upright
    s += box(10, 44, 8, 0, 22, 157, align=(Align.CENTER, Align.CENTER, Align.MIN))              # arm over the peg
    s -= hole(P.EYELET_SEAT_D, 8, 0, 0, 157)                                                    # balloon eyelet
    return s


def payoff_spool():
    sp = cyl(P.PAYOFF_FLANGE_D / 2, 3) + cyl(P.PAYOFF_BARREL_D / 2, P.PAYOFF_W, z=3) + cyl(P.PAYOFF_FLANGE_D / 2, 3, z=3 + P.PAYOFF_W)
    sp -= hole(P.PAYOFF_BORE, P.PAYOFF_W + 6)
    sp -= hole(2.0, 3, P.PAYOFF_BARREL_D / 2 + 3, 0)                                            # wire tie-off hole
    return sp


def bobbin_former():
    f = cyl(10, 40)                                                                             # handle
    z = 40.0
    for d in reversed(P.FORMER_STEPS):
        f += cyl(d / 2, P.FORMER_STEP_L, z=z)
        z += P.FORMER_STEP_L
    return f


def controller_tray():
    """Tray for Uno + CNC Shield V3 with a 3-button front panel."""
    t = box(110, 80, 3, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    t += box(110, 80, 32, 0, 0, 0, align=(Align.CENTER, Align.CENTER, Align.MIN)) - box(106, 76, 33, 0, 0, 3, align=(Align.CENTER, Align.CENTER, Align.MIN))
    uno = [(13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56)]                       # Uno R3 holes [STD]
    ox, oy = -45, -30
    for (x, y) in uno:
        t += cyl(3.0, 8, ox + x, oy + y, 3)
        t -= hole(2.6, 8, ox + x, oy + y, 3.5)                                                  # self-tap M3 / #4
    for i, x in enumerate((-30, 0, 30)):                                                        # START / PAUSE / STOP
        t -= Pos(x, -38.5, 18) * (Rot(90, 0, 0) * Cylinder(6.2, 6, align=(Align.CENTER, Align.CENTER, Align.CENTER)))
    t -= Pos(55, 10, 18) * (Rot(0, 90, 0) * Cylinder(8, 6, align=(Align.CENTER, Align.CENTER, Align.CENTER)))  # USB / power side
    t -= box(6, 30, 14, 55, -15, 12, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return t


# ===================================================================== bought-part stand-ins (assembly only)
def standins():
    ax = P.AXIS_H
    s = {}
    s["motor_mandrel"] = Pos(P.HS_X0 - P.NEMA17_L, 0, ax) * Box(P.NEMA17_L, P.NEMA17_W, P.NEMA17_W, align=(Align.MIN, Align.CENTER, Align.CENTER))
    s["shaft_8mm"] = xcyl(P.ROD_D / 2, P.SHAFT_L, P.X_FLANGE_FRONT - P.SHAFT_L + 2, 0, ax)
    s["flange_coupling"] = xcyl(P.FLANGE_CPL_D / 2, P.FLANGE_CPL_T, P.X_FLANGE_FRONT - P.FLANGE_CPL_T, 0, ax) + \
        xcyl(P.FLANGE_CPL_HUB_D / 2, P.FLANGE_CPL_L - P.FLANGE_CPL_T, P.SPACER_T, 0, ax)
    s["coupler_5x8"] = xcyl(P.COUPLER_D / 2, P.COUPLER_L, P.HS_X0 + P.HS_PLATE_T + 1, 0, ax)
    s["bobbin"] = xcyl(P.BOBBIN_OD / 2, P.BOBBIN_L, P.X_BOBBIN0, 0, ax) - xcyl(P.BOBBIN_ID / 2, P.BOBBIN_L + 1, P.X_BOBBIN0 - 0.5, 0, ax)
    r_c = 38.94 / 2
    s["coil"] = xcyl(r_c, P.COIL_H, P.X_COIL0, 0, ax) - xcyl(P.BOBBIN_OD / 2 + 0.01, P.COIL_H + 1, P.X_COIL0 - 0.5, 0, ax)
    zs, dz = P.TRAV_Z_SCREW, P.TRAV_ROD_DZ
    xr0, xr1 = P.TRAV_X_MOTOR_FACE + 2, P.TRAV_X_IDLER + 6
    for sz in (-1, 1):
        s[f"rod_{'lo' if sz < 0 else 'hi'}"] = xcyl(P.ROD_D / 2, xr1 - xr0, xr0, P.TRAV_Y, zs + sz * dz)
    s["lead_screw"] = xcyl(4, P.T8_SCREW_L, P.TRAV_X_MOTOR_FACE + 12, P.TRAV_Y, zs)
    s["motor_traverse"] = Pos(P.TRAV_X_MOTOR_FACE - P.NEMA17_L, P.TRAV_Y, zs) * Box(P.NEMA17_L, P.NEMA17_W, P.NEMA17_W, align=(Align.MIN, Align.CENTER, Align.CENTER))
    return s


# ===================================================================== registry: (factory, copies, print notes, assembly locations)
def asm_locations():
    ax = P.AXIS_H
    to_x = Rot(0, 90, 0)                                   # part Z axis -> assembly +X
    x_carr = P.X_COIL_C
    loc = {
        "base": [Location()],
        "headstock": [Location()],
        "brg_spacer": [Pos(0, 0, ax) * to_x, Pos(P.HS_X0 + P.HS_PLATE_T + P.HS_CAV_L - P.SPACER_T - P.COLLAR_W, 0, ax) * to_x],
        "arbor": [Pos(P.X_HUB0, 0, ax) * to_x],
        "sleeve": [Pos(P.X_SLEEVE0, 0, ax) * to_x],
        "cheek_half": [Pos(P.X_COIL0, 0, ax) * Rot(0, -90, 0) * Rot(0, 0, 0), Pos(P.X_COIL0, 0, ax) * Rot(0, -90, 0) * Rot(0, 0, 180),
                       Pos(P.X_COIL1, 0, ax) * to_x, Pos(P.X_COIL1, 0, ax) * to_x * Rot(0, 0, 180)],
        "cheek_gauge": [],
        "tailstock": [Pos(P.X_ARBOR_END + 2 + P.TS_L / 2, 0, 0)],
        "trav_motor_end": [Pos(P.TRAV_X_MOTOR_FACE, P.TRAV_Y, 0)],
        "trav_idler_end": [Pos(P.TRAV_X_IDLER, P.TRAV_Y, 0)],
        "carriage": [Pos(x_carr, P.TRAV_Y, 0)],
        "guide_head": [Pos(x_carr, P.TRAV_Y, 0)],
        "tension_bar": [Pos(P.X_COIL_C, P.BASE_Y1 + 2, 0)],
        "tensioner_body": [Pos(P.X_COIL_C + (i - 1.5) * P.TENS_PITCH, P.BASE_Y1 + 2 + 15, P.TENS_Z - 14.0) for i in range(4)],
        "tensioner_presser": [], "tensioner_knob": [], "spool_stand": [Pos(P.X_COIL_C + (i - 1.5) * 95, P.BASE_Y1 + 140, 0) for i in range(4)],
        "payoff_spool": [Pos(P.X_COIL_C + (i - 1.5) * 95, P.BASE_Y1 + 140, 5) for i in range(4)],
        "bobbin_former": [], "controller_tray": [Pos(P.BASE_X0 - 70, -10, 0)],
    }
    return loc


PARTS = {
    # name: (factory, copies, print orientation in the STL, material/settings)
    "base": (base, 1, "as exported, ribs up (flip in the slicer so the top face is on the bed)", "PETG, 0.2 mm, 4 walls, 25 % gyroid, no supports"),
    "headstock": (headstock, 1, "standing on its base face", "PETG, 0.2 mm, 5 walls, 40 % gyroid, supports for the 608 seats' top only (tree, build-plate only)"),
    "brg_spacer": (brg_spacer, 2, "flat", "PETG, 0.12 mm, 100 %"),
    "arbor": (arbor, 1, "hub down, axis vertical", "PETG, 0.12 mm, 6 walls, 100 % infill (stiff taper), no supports"),
    "sleeve": (sleeve, 1, "flange down, axis vertical", "PETG, 0.12 mm, 6 walls, 100 % infill, no supports; slit straight in Z"),
    "cheek_half": (cheek_half, 4, "winding face down on the smooth plate", "PETG, 0.12 mm, 5 walls, 60 %, no supports"),
    "cheek_gauge": (cheek_gauge, 1, "flat", "PETG, 0.08-0.12 mm, 100 %; mic it and sand to 7.14 +/- 0.02"),
    "tailstock": (tailstock, 1, "foot down", "PETG, 0.2 mm, 5 walls, 40 %, supports for the seat top only"),
    "trav_motor_end": (lambda: trav_end(True), 1, "foot down", "PETG, 0.2 mm, 5 walls, 40 %"),
    "trav_idler_end": (lambda: trav_end(False), 1, "foot down", "PETG, 0.2 mm, 5 walls, 40 %"),
    "carriage": (carriage, 1, "as modelled (bores along X): lay on its -Y face", "PETG, 0.16 mm, 5 walls, 50 %, supports off (bores bridge)"),
    "guide_head": (guide_head, 1, "lay on its side (+X face down)", "PETG, 0.12 mm, 5 walls, 60 %; ream comb holes 1.0 mm"),
    "tension_bar": (tension_bar, 1, "lay on its back (Y face down)", "PETG, 0.2 mm, 4 walls, 25 %"),
    "tensioner_body": (tensioner_body, 4, "upright", "PETG, 0.16 mm, 4 walls, 40 %, supports for the top bridge (or print bridge)"),
    "tensioner_presser": (tensioner_presser, 4, "flat", "PETG, 0.16 mm, 100 %"),
    "tensioner_knob": (tensioner_knob, 4, "flat", "PETG, 0.16 mm, 100 %"),
    "spool_stand": (spool_stand, 4, "base down", "PETG, 0.2 mm, 4 walls, 20 %, supports under the arm"),
    "payoff_spool": (payoff_spool, 4, "flange down", "PETG (ESD-safe not needed), 0.2 mm, 3 walls, 20 %; flange lips smooth"),
    "bobbin_former": (bobbin_former, 1, "handle down", "PETG, 0.12 mm, 4 walls, 40 %"),
    "controller_tray": (controller_tray, 1, "floor down", "PETG or ASA, 0.2 mm, 3 walls, 15 %"),
}


def main():
    report = []
    bed_ok = True
    solids = {}
    for name, (fn, n, orient, mat) in PARTS.items():
        part = fn()
        if isinstance(part, Part) and part.volume <= 0:
            raise RuntimeError(f"{name}: empty part")
        bb = part.bounding_box()
        sx, sy, sz = bb.size.X, bb.size.Y, bb.size.Z
        dims = sorted([sx, sy])
        fits = dims[1] <= P.BED_X - 2 * P.BED_MARGIN and dims[0] <= P.BED_Y - 2 * P.BED_MARGIN and sz <= P.BED_Z
        if name in ("headstock", "carriage", "guide_head", "tension_bar", "base"):
            fits = sorted([sx, sy, sz])[2] <= P.BED_X - 2 * P.BED_MARGIN and sorted([sx, sy, sz])[1] <= P.BED_Y - 2 * P.BED_MARGIN
        bed_ok &= fits
        export_stl(part, str(EXP / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.15)
        solids[name] = part
        report.append(f"{name:<20} x{n}  {sx:7.1f} x {sy:7.1f} x {sz:7.1f} mm  vol {part.volume / 1000:7.1f} cm3  "
                      f"{'fits' if fits else 'DOES NOT FIT'} bed | {orient} | {mat}")
    # assembly
    locs = asm_locations()
    children = []
    for name, part in solids.items():
        for i, L in enumerate(locs.get(name, [])):
            c = L * part
            c.label = f"{name}_{i + 1}"
            children.append(c)
    for name, sp in standins().items():
        sp.label = f"BOUGHT_{name}"
        children.append(sp)
    asm = Compound(label="coil_winder_asm", children=children)
    export_step(asm, str(EXP / "coil_winder_asm.step"))
    export_stl(asm, str(EXP / "coil_winder_asm_preview.stl"), tolerance=0.05, angular_tolerance=0.3)
    m3 = "3MF: "
    try:
        mesher = Mesher()
        for name, part in solids.items():
            mesher.add_shape(part, linear_deflection=0.02, angular_deflection=0.15)
        mesher.write(str(EXP / "coil_winder_parts.3mf"))
        m3 += "written (coil_winder_parts.3mf, one object per part, unarranged)"
    except Exception as ex:  # noqa: BLE001
        m3 += f"failed: {ex!r}"
    report.append(m3)
    report.append(f"bed fit (X2D {P.BED_X:.0f} x {P.BED_Y:.0f} x {P.BED_Z:.0f}): {'PASS' if bed_ok else 'FAIL'}")
    # interference sanity: bobbin ID vs sleeve OD, cheek bore vs insulated bobbin, coil vs cheek OD
    report.append(f"check sleeve OD {P.SLEEVE_OD} < bobbin ID {P.BOBBIN_ID:.2f}: {'PASS' if P.SLEEVE_OD < P.BOBBIN_ID else 'FAIL'}")
    report.append(f"check cheek OD {P.CHEEK_OD} > coil OD limit {P.COIL_OD_MAX} + 4: {'PASS' if P.CHEEK_OD >= P.COIL_OD_MAX + 4 else 'FAIL'}")
    r_guide = math.hypot(P.GUIDE_Y, P.GUIDE_DZ)
    report.append(f"check comb exit radius {r_guide:.1f} mm > cheek radius {P.CHEEK_OD / 2:.1f} + 2: {'PASS' if r_guide > P.CHEEK_OD / 2 + 2 else 'FAIL'}")
    sleeve_end = P.X_SLEEVE0 + P.SLEEVE_L - 0.5 / P.TAPER
    report.append(f"check sleeve covers the bobbin after 5 mm pull-up: sleeve end {sleeve_end - 5 + 0.5 / P.TAPER:.1f} >= bobbin end "
                  f"{P.X_BOBBIN0 - 5 + P.BOBBIN_L:.1f}: {'PASS' if P.X_SLEEVE0 + P.SLEEVE_L >= P.X_BOBBIN0 + P.BOBBIN_L else 'FAIL'}")
    report.append(f"coil centre x = {P.X_COIL_C:.2f} mm; tailstock engaged at x = {P.X_ARBOR_END + 2:.1f}; base x {P.BASE_X0}..{P.BASE_X1}")
    txt = "\n".join(report)
    (EXP / "parts_report.txt").write_text(txt + "\n", encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
