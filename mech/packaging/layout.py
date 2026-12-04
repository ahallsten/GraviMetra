"""Block layout for the packaging study (PROPOSED arrangement). Pure Python; reads params.py.

Every block is an axis-aligned box, a cylinder along z or y, or a tube (cylinder between two points).
`structure` says which mechanically separate structure carries the block:
  chassis  = enclosure, panels, electronics, draft shield, cell-compartment roof, check-mass lift (own feet)
  trickler = trickler frame + carrier (on elastomer isolators on the chassis floor)
  scale    = EMFC cell (Config E) or the bought balance (Config S), standing on the bench on its own feet
  zone     = keep-out volumes (not hardware)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import params as p


@dataclass
class Block:
    name: str
    kind: str                      # box | cylz | cyly | tube
    lo: tuple = (0, 0, 0)          # box min / tube start point
    hi: tuple = (0, 0, 0)          # box max / tube end point
    r: float = 0.0                 # cylinder / tube radius
    structure: str = "chassis"
    cfg: str = "both"              # E | S | both
    color: str = "#999999"
    printed: bool = False
    label: str = ""
    heat: str = ""                 # key into params.HEAT
    tags: set = field(default_factory=set)

    def aabb(self):
        if self.kind == "box":
            return self.lo, self.hi
        if self.kind == "cylz":    # lo = (cx, cy, z0), hi = (cx, cy, z1)
            cx, cy, z0 = self.lo
            z1 = self.hi[2]
            return (cx - self.r, cy - self.r, z0), (cx + self.r, cy + self.r, z1)
        if self.kind == "cyly":    # lo = (cx, y0, cz), hi = (cx, y1, cz)
            cx, y0, cz = self.lo
            y1 = self.hi[1]
            return (cx - self.r, y0, cz - self.r), (cx + self.r, y1, cz + self.r)
        if self.kind == "tube":
            (x0, y0, z0), (x1, y1, z1) = self.lo, self.hi
            return ((min(x0, x1) - self.r, min(y0, y1) - self.r, min(z0, z1) - self.r),
                    (max(x0, x1) + self.r, max(y0, y1) + self.r, max(z0, z1) + self.r))
        raise ValueError(self.kind)

    def size(self):
        lo, hi = self.aabb()
        return tuple(round(h - l, 2) for l, h in zip(lo, hi))

    def centre(self):
        lo, hi = self.aabb()
        return tuple((l + h) / 2 for l, h in zip(lo, hi))


def box(name, x0, y0, z0, x1, y1, z1, **kw):
    return Block(name, "box", (x0, y0, z0), (x1, y1, z1), **kw)


def cylz(name, cx, cy, z0, z1, r, **kw):
    return Block(name, "cylz", (cx, cy, z0), (cx, cy, z1), r, **kw)


def cyly(name, cx, cz, y0, y1, r, **kw):
    return Block(name, "cyly", (cx, y0, cz), (cx, y1, cz), r, **kw)


C_CHASSIS, C_PANEL, C_CELL, C_PAN, C_TRK, C_MOT, C_HOP = "#b0b7c3", "#d9dde3", "#4f7cac", "#c9a227", "#6aa36f", "#2f5d34", "#9fd3a3"
C_B1, C_B2, C_B3, C_B4, C_HMI, C_AND, C_KEEP = "#c0392b", "#e67e22", "#f1c40f", "#8e44ad", "#d35400", "#7f8c8d", "#e74c3c"

# Derived layout numbers --------------------------------------------------------------------------
XF = p.PAN_X - p.LOAD_ARM                     # fulcrum x (coil side is -x)
X_COIL = XF - p.COIL_ARM                      # 40
Z_TUBE_E = p.PAN_E_Z + p.DROP_H + p.TUBE_BORE["coarse"] / 2          # tube axis at the outlet, Config E
PAN_S_FLOOR = p.AND_PAN_Z + p.POWDER_PAN_S_H
DZ_S = (PAN_S_FLOOR + p.DROP_H) - (p.PAN_E_Z + p.DROP_H)            # carrier shift for Config S (negative)
Y_TUBE_REAR = 333.0                                                  # tube drive ends (pulley plane 333..343)
MOTOR_X = (p.PAN_X - p.TUBE_REAR_PITCH, p.PAN_X, p.PAN_X + p.TUBE_REAR_PITCH)
AND_X0 = p.PAN_X - p.AND_W / 2
AND_Y0 = p.AND_FRONT_GAP


def chassis_blocks():
    b = [
        box("floor (C-shape, right column)", 305, 35, p.CHASSIS_FOOT_H, 450, 350, p.FLOOR_TOP, color=C_CHASSIS),
        box("floor (C-shape, rear zone)", 0, 277, p.CHASSIS_FOOT_H, 305, 350, p.FLOOR_TOP, color=C_CHASSIS),
        box("left wall", 0, 0, p.CHASSIS_FOOT_H, 4, 350, 232, color=C_PANEL, printed=True),
        box("rear wall", 0, 346, p.FLOOR_TOP, 450, 350, 240, color=C_PANEL, printed=True),
        box("bay rear wall (tube slot)", 4, 274, p.CHASSIS_FOOT_H, 301, 277, 228, color=C_PANEL, printed=True,
            tags={"slot"}),
        box("bay right wall", 301, 0, p.CHASSIS_FOOT_H, 304, 277, 232, color=C_PANEL, printed=True),
        box("column inner wall (8 mm vented gap)", 312, 35, p.FLOOR_TOP, 315, 346, 236, color=C_PANEL, printed=True),
        box("column front panel", 305, 35, p.FLOOR_TOP, 450, 39, 236, color=C_PANEL, printed=True, tags={"panel"}),
        box("column right side", 446, 39, p.FLOOR_TOP, 450, 346, 236, color=C_PANEL, printed=True),
        box("column top cover", 305, 35, 236, 450, 350, 240, color=C_PANEL, printed=True),
        box("bay roof", 0, 0, 228, 305, 277, 232, color=C_PANEL, printed=True),
    ]
    for i, (x, y) in enumerate(((12, 12), (12, 338), (438, 338), (438, 47))):
        b.append(cylz(f"chassis foot {i + 1}", x, y, 0, p.CHASSIS_FOOT_H, 10, color="#333333", tags={"foot"}))
    # --- electronics and panel parts
    b += [
        box("B1 mains box (IRM-30-12 + IRM-20-5)", 350, 208, p.FLOOR_TOP, 440, 343, p.FLOOR_TOP + p.B1_BOX[2],
            color=C_B1, heat="B1", label="B1"),
        box("IEC C14 inlet flange (DD11)", 362.5, 345, 24.75, 427.5, 350, 55.25, color="#222222", tags={"panel"}),
        box("IEC inlet body", 371.65, 345 - p.IEC_BODY[2] - p.IEC_WIRING, 26.15, 418.35, 345, 53.85,
            color="#444444", tags={"inside_B1"}),
        box("B2 controller", 340, 255, 75, 440, 335, 75 + p.B2_BOARD[2], color=C_B2, heat="B2", label="B2"),
        box("DE-9 (B2, rear panel)", 355, 346, 78, 386, 350, 90.5, color="#222222", tags={"panel"}),
        box("USB-C (B2, rear panel)", 420, 346, 80, 433, 350, 87, color="#222222", tags={"panel"}),
        box("display + B3 stack", 377.5 - p.SHIELD_PCB[0] / 2, 39, 147, 377.5 + p.SHIELD_PCB[0] / 2,
            39 + p.DISPLAY_STACK, 147 + p.SHIELD_PCB[1], color=C_B3, heat="DISPLAY", label="B3+LCD", tags={"panel"}),
        cyly("E-stop head (XW1E O40)", 345, 70, 35 - p.ESTOP_FRONT, 35, p.ESTOP_HEAD_D / 2, color="#e60000",
             tags={"panel"}),
        cyly("E-stop body", 345, 70, 39, 39 + p.ESTOP_BEHIND, 16, color="#880000", tags={"panel"}),
        cyly("ARM button", 410, 70, 35 - p.ARM_BTN[1], 39 + p.ARM_BTN[2], p.ARM_BTN[0] / 2, color="#1e90ff",
             tags={"panel"}),
    ]
    return b


def config_e_blocks():
    zr = p.CELL_COVER_TOP
    b = [
        # chassis-carried inserts that make the cell compartment and the draft shield
        box("cell-compartment roof (foam sandwich)", 4, 4, zr - 4, 301, 274, zr, color="#cfd8e3", printed=True,
            tags={"stem_hole"}),
        box("draft-shield left wall", 114, 4, zr, 118, 274, 228, color=C_PANEL, printed=True),
        box("draft-shield door (dissipative PC)", 118, 0, zr, 301, 3, 228, color="#a9cce3", tags={"panel"}),
        box("cell-compartment front panel", 4, 0, p.CHASSIS_FOOT_H, 301, 3, zr, color=C_PANEL, printed=True),
        box("upper-left front panel", 4, 0, zr, 114, 3, 228, color=C_PANEL, printed=True),
        box("B4 EMFC module (Al box)", 6, 279, p.FLOOR_TOP, 6 + p.B4_BOX[0], 345, p.FLOOR_TOP + p.B4_BOX[2], color=C_B4,
            heat="B4", label="B4"),
        box("check-mass lift (chassis-mounted)", 215, 280, 20, 245, 330, 95, color="#5d6d7e", tags={"stepper"}),
        box("check-mass fork arm", 222, 209, p.CM_FORK_Z - 2, 238, 280, p.CM_FORK_Z + 2, color="#5d6d7e",
            tags={"through_slot"}),
        # --- EMFC cell (structure = scale)
        box("cell base (MIC-6)", 7, p.PAN_Y - 60, p.CELL_FOOT_H, 292, p.PAN_Y + 60, p.CELL_FOOT_H + p.BASE_T,
            structure="scale", color=C_CELL, label="cell base"),
        cylz("magnet pot", X_COIL, p.PAN_Y, p.CELL_FOOT_H + p.BASE_T, p.CELL_FOOT_H + p.BASE_T + p.POT_H,
             p.POT_D / 2, structure="scale", color="#34495e", tags={"pot"}),
        cylz("coil", X_COIL, p.PAN_Y, 46, 46 + p.COIL_H, p.COIL_OD / 2, structure="scale", color="#b9770e",
             tags={"coil"}),
        box("lever (r = 15)", XF - p.LEVER_COIL_EXT, p.PAN_Y - p.LEVER_T / 2, p.FULCRUM_Z - p.LEVER_H / 2,
            XF + p.LEVER_LOAD_EXT, p.PAN_Y + p.LEVER_T / 2, p.FULCRUM_Z + p.LEVER_H / 2, structure="scale",
            color="#1f618d", tags={"lever"}),
        box("receptor + Roberval guide + posts", 185, p.PAN_Y - 35, p.CELL_FOOT_H + p.BASE_T, 278, p.PAN_Y + 35,
            p.RECEPTOR_TOP, structure="scale", color="#5dade2"),
        box("counterweight", XF + p.CW_ARM - 20, p.PAN_Y - 12.5, 36, XF + p.CW_ARM + 20, p.PAN_Y + 12.5, 58,
            structure="scale", color="#7d6608"),
        cylz("check-mass ring 200 g", p.PAN_X, p.PAN_Y, p.RECEPTOR_TOP, p.RECEPTOR_TOP + p.CHECK_RING[2],
             p.CHECK_RING[0] / 2, structure="scale", color="#aab7b8"),
        cylz("pan stem", p.PAN_X, p.PAN_Y, p.RECEPTOR_TOP, p.PAN_E_Z, 6, structure="scale", color="#7f8c8d",
             tags={"through_roof"}),
        cylz("pan O100 (conductive)", p.PAN_X, p.PAN_Y, p.PAN_E_Z - 2, p.PAN_E_Z + p.PAN_E_RIM, p.PAN_E_D / 2,
             structure="scale", color=C_PAN, label="pan"),
        box("optical sensor (beside pot)", X_COIL - 22.5, p.PAN_Y + p.SENSOR_LATERAL - 10, 59, X_COIL + 2.5,
            p.PAN_Y + p.SENSOR_LATERAL + 10, 89, structure="scale", color="#17a589", tags={"sensor"}),
        box("cell terminal block", 10, 225, p.CELL_FOOT_H + p.BASE_T, 40, 233, 40, structure="scale",
            color="#566573"),
    ]
    for i, (x, y) in enumerate(((20, p.PAN_Y), (275, p.PAN_Y - 35), (275, p.PAN_Y + 35))):
        b.append(cylz(f"cell foot {i + 1}", x, y, 0, p.CELL_FOOT_H, 8, structure="scale", color="#333333",
                      tags={"foot"}))
    return b


def config_s_blocks(right_angle_hood: bool):
    ko_depth = p.AND_CONN_DEPTH_RA if right_angle_hood else p.AND_CONN_DEPTH_STRAIGHT
    by0 = p.PAN_Y - p.AND_BB_OUT / 2
    b = [
        box("Config S front plate (A&D display opening)", 4, 0, p.CHASSIS_FOOT_H, 301, 3, 228, color=C_PANEL,
            printed=True, tags={"panel"}),
        box("A&D FX-i/FZ-i body", AND_X0, AND_Y0, 0, AND_X0 + p.AND_W, AND_Y0 + p.AND_D, p.AND_H,
            structure="scale", color=C_AND, label="A&D FX-i"),
        box("A&D breeze break (rear plate -> printed port plate)", p.PAN_X - p.AND_BB_OUT / 2, by0, p.AND_BB_Z0,
            p.PAN_X + p.AND_BB_OUT / 2, by0 + p.AND_BB_OUT, p.AND_BB_TOP, structure="scale", color="#d5dbdb",
            tags={"breeze_break"}),
        cylz("A&D pan O130 + powder pan", p.PAN_X, p.PAN_Y, p.AND_H - 1.5, PAN_S_FLOOR + 15, p.AND_PAN_D / 2,
             structure="scale", color=C_PAN, label="pan"),
        box("A&D rear connectors keep-out" + (" (90deg hood)" if right_angle_hood else " (straight hood)"),
            AND_X0 + 5, AND_Y0 + p.AND_D, p.AND_CONN_Z[0], AND_X0 + 67, AND_Y0 + p.AND_D + ko_depth,
            p.AND_CONN_Z[1], structure="zone", color=C_KEEP, tags={"keepout"}),
    ]
    fx = p.AND_FOOT_PITCH_X / 2
    for i, (x, y) in enumerate(((p.PAN_X - fx, AND_Y0 + p.AND_FOOT_FRONT), (p.PAN_X + fx, AND_Y0 + p.AND_FOOT_FRONT),
                                (p.PAN_X - fx, AND_Y0 + p.AND_FOOT_FRONT + p.AND_FOOT_PITCH_Y),
                                (p.PAN_X + fx, AND_Y0 + p.AND_FOOT_FRONT + p.AND_FOOT_PITCH_Y))):
        b.append(cylz(f"A&D foot {i + 1}", x, y, 0, 3, 8, structure="scale", color="#333333", tags={"foot", "inside"}))
    return b


def trickler_blocks(dz: float):
    zt = Z_TUBE_E + dz
    zm = zt - p.BELT_C
    b = []
    for x in (p.FRAME_PLATES_X[0], p.FRAME_PLATES_X[1]):
        b.append(box("trickler frame plate", x[0], 280, p.FLOOR_TOP + p.ISOLATOR[1], x[1], 343, 240,
                     structure="trickler", color=C_TRK, printed=True))
    for i, (x, y) in enumerate(((100, 290), (100, 333), (296, 290), (296, 333))):
        b.append(cylz(f"isolator {i + 1}", x, y, p.FLOOR_TOP, p.FLOOR_TOP + p.ISOLATOR[1], p.ISOLATOR[0] / 2,
                      structure="trickler", color="#111111", tags={"isolator"}))
    b.append(box("tube carrier (bearings + throats)", 135, 280, zt - 20, 265, Y_TUBE_REAR, zt + 20,
                 structure="trickler", color=C_TRK, printed=True))
    outlets = {"coarse": (p.PAN_X, p.PAN_Y), "medium": (p.PAN_X - 19, p.PAN_Y + 6), "fine": (p.PAN_X + 19, p.PAN_Y + 6)}
    rears = {"medium": MOTOR_X[0], "coarse": MOTOR_X[1], "fine": MOTOR_X[2]}
    for st in ("medium", "coarse", "fine"):
        ox, oy = outlets[st]
        b.append(Block(f"{st} tube O{p.TUBE_OD[st]:.0f}", "tube", (ox, oy, zt), (rears[st], Y_TUBE_REAR, zt),
                       p.TUBE_OD[st] / 2, structure="trickler", color="#27ae60", printed=True, tags={"tube"}))
        r_pul = (p.TUBE_PULLEY_PD[st] + p.PULLEY_FLANGE_ADD) / 2
        b.append(cyly(f"{st} tube pulley", rears[st], zt, Y_TUBE_REAR, Y_TUBE_REAR + p.PULLEY_W, r_pul,
                      structure="trickler", color="#196f3d"))
        b.append(box(f"{st} belt", rears[st] - 3, Y_TUBE_REAR + 2, zm, rears[st] + 3, Y_TUBE_REAR + 8, zt,
                     structure="trickler", color="#0b5345"))
        y_face = Y_TUBE_REAR - 11.0          # shaft 20 mm: pulley on the outer half
        b.append(box(f"{st} motor (17HS08)", rears[st] - p.MOTOR_SQ / 2, y_face - p.MOTOR_L, zm - p.MOTOR_SQ / 2,
                     rears[st] + p.MOTOR_SQ / 2, y_face, zm + p.MOTOR_SQ / 2, structure="trickler", color=C_MOT,
                     heat="MOTORS", tags={"stepper"}))
    hb = zt + 20
    b.append(box("hopper (>= 978 cm3, lift-off)", 125, 280, hb, 275, 343, hb + 135, structure="trickler",
                 color=C_HOP, printed=True, label="hopper"))
    b.append(box("hopper lid (Hall magnet)", 125, 280, hb + 135, 275, 343, hb + 135 + p.HOPPER_LID,
                 structure="trickler", color="#7dcea0", printed=True, tags={"lid_magnet"}))
    return b


def blocks(cfg: str, right_angle_hood: bool = True):
    """All blocks of one configuration ('E' or 'S')."""
    b = chassis_blocks()
    if cfg == "E":
        b += config_e_blocks() + trickler_blocks(0.0)
    else:
        b += config_s_blocks(right_angle_hood) + trickler_blocks(DZ_S)
    for blk in b:
        blk.cfg = cfg if blk.cfg == "both" else blk.cfg
    return b


# Thermal zones (air volumes) for the lumped model, Config E ------------------------------------------
ZONES = {
    "CELL": [(4, 4, 0, 301, 274, p.CELL_COVER_TOP), (4, 4, p.CELL_COVER_TOP, 114, 274, 228)],
    "DS": [(118, 4, p.CELL_COVER_TOP, 301, 274, 228)],
    "GAP": [(301, 0, p.CHASSIS_FOOT_H, 315, 346, 240)],
    "RCF": [(315, 39, p.FLOOR_TOP, 446, 90, 236)],
    "RCM": [(315, 90, p.FLOOR_TOP, 446, 205, 236)],
    "HOT": [(315, 205, p.FLOOR_TOP, 446, 346, 236)],
    "TRK": [(96, 277, p.FLOOR_TOP, 301, 346, 240)],
    "B4Z": [(4, 277, p.FLOOR_TOP, 96, 346, 240)],
}

if __name__ == "__main__":
    for c in ("E", "S"):
        bl = blocks(c)
        print(c, len(bl), "blocks; DZ_S =", round(DZ_S, 1), "Z_TUBE_E =", Z_TUBE_E)
