"""Packaging study (Phase 2, Gate B): every dimension, position and power figure used by the block model.

Pure Python (no dependencies) so the CAD script (.venv-cad), the views (.venv, matplotlib) and the doc
generator all read the same numbers.

Coordinates (mm): x = left -> right seen from the front, y = front (0) -> rear (350), z = up from the bench (0).

Status tags (CLAUDE.md labels, plus one source tag):
  CONFIRMED  from a CONFIRMED requirement or decision
  PROPOSED   a layout choice made here, or a value from an earlier PROPOSED Phase 2 study (named)
  CANDIDATE  a preferred purchased part (its datasheet gives the DATASHEET values)
  ASSUMED    an estimate; the basis is stated and the value must be replaced by a measurement or a datasheet
  DATASHEET  read from the cited vendor document (a fact about that part, not a design status)

Sources (full rows proposed for docs/datasheets.md in PACKAGING_STUDY.md section 12):
  [AND]   A&D FZ-i/FX-i instruction manual, https://aandd.jp/products/manual/balances/fz_fx-i.pdf,
          section 20 (specifications) and 21 (external dimensions, p. 75), section 2.1 illustration (p. 7);
          fetched 2026-11-22.
  [IRM20] Mean Well IRM-20 spec, file name IRM-20-SPEC 2025-11-21 (local reference/datasheets copy).
  [IRM30] Mean Well IRM-30 spec, file name IRM-30-SPEC 2026-04-03 (local reference/datasheets copy).
  [DD11]  Schurter DD11 power entry module data sheet (screw version A), https://www.schurter.com/en/datasheet/DD11
          (pdf: https://www.schurter.com/en/datasheet/typ_DD11.pdf), fetched 2026-11-22.
  [XW]    IDEC XW 22 mm E-stop data sheet (XW1E-BV402M-R),
          https://cdn.shopify.com/s/files/1/1381/0993/files/IDC-XW1E-BV402M-R.pdf, fetched 2026-11-22.
  [MAR]   lcdwiki MAR3501 "3.5inch Arduino Display-UNO" user manual Rev1.0,
          https://pccomponents.com/datasheets/ARDUI-MAR3501.pdf, fetched 2026-11-22 (generic MCUFRIEND-style
          3.5in UNO shield; the user's RM68140 0x6814 shield is ASSUMED to share the outline -> measure).
  [SO08]  StepperOnline 17HS08-1004S drawing (dated 8.18.2018), https://www.omc-stepperonline.com/download/17HS08-1004S.pdf,
          fetched 2026-11-22: the 17HS08 class that POWER_BUDGET.md ASSUMES for the trickler (1.0 A, 3.7 ohm).
  [EMFC]  docs/phase2/EMFC_MECHANICS.md + analysis/emfc_mechanics.py (PROPOSED, D-050..D-053)
  [MC]    docs/phase2/MAGNET_COIL.md (PROPOSED, D-057)
  [SM]    docs/phase2/SERVO_MEASURAND.md (PROPOSED, D-063..D-068)
  [TRK]   docs/phase2/TRICKLER_CONCEPT.md + analysis/trickler_sizing.out.txt (PROPOSED, D-047)
  [PWR]   docs/phase2/POWER_BUDGET.md s1, s4, s9 heat map, Config E option C (PROPOSED, OI-09)
  [EB]    docs/phase2/ERROR_BUDGET.md s8, s10 #11 (PROPOSED)
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Param:
    value: object
    unit: str
    status: str
    source: str
    note: str = ""


REGISTRY: dict[str, Param] = {}


def P(name: str, value, unit: str, status: str, source: str, note: str = ""):
    """Register a parameter and return its value (so params read like constants)."""
    assert status in {"CONFIRMED", "PROPOSED", "CANDIDATE", "ASSUMED", "DATASHEET"}, status
    REGISTRY[name] = Param(value, unit, status, source, note)
    return value


# =============================================================================================
# 1. Envelope and fabrication limits
# =============================================================================================
FOOT_X = P("FOOT_X", 450.0, "mm", "CONFIRMED", "ENV-02", "footprint width (x)")
FOOT_Y = P("FOOT_Y", 350.0, "mm", "CONFIRMED", "ENV-02", "footprint depth (y)")
BED = P("BED", (256.0, 256.0, 260.0), "mm", "CONFIRMED", "FAB-03", "Bambu X2D build volume")
WALL = P("WALL", 4.0, "mm", "ASSUMED", "3 mm printed PETG/ASA wall + 1 mm fit allowance")
CHASSIS_FOOT_H = P("CHASSIS_FOOT_H", 10.0, "mm", "ASSUMED", "rubber bumper feet O20 x 10")
CHASSIS_FLOOR_T = P("CHASSIS_FLOOR_T", 3.175, "mm", "PROPOSED",
                    "SendCutSend 1/8 in Al 5052 C-shaped floor (right column + rear zone); PE-bonded (SAF-05)")
FLOOR_TOP = CHASSIS_FOOT_H + CHASSIS_FLOOR_T  # 13.2 mm

# =============================================================================================
# 2. Scale bay and pan datum (PROPOSED layout)
# =============================================================================================
# The bay is open-bottom: the EMFC cell (Config E) or the bought balance (Config S) stands on the bench on its
# own feet, so neither the chassis nor the trickler touches it (DSP-07). One pan datum serves both configs.
BAY_X0 = P("BAY_X0", 4.0, "mm", "PROPOSED", "inside of the left wall")
BAY_X1 = P("BAY_X1", 301.0, "mm", "PROPOSED", "inside of the bay/right-column wall; sized by the A&D width 193 + "
           "Config E cell length 285")
BAY_Y0 = P("BAY_Y0", 4.0, "mm", "PROPOSED", "inside of the front door / Config S front plate")
BAY_Y1 = P("BAY_Y1", 274.0, "mm", "PROPOSED", "inside of the bay rear wall; A&D depth 262.5 + 5 front gap + 6.5")
BAY_Z1 = P("BAY_Z1", 228.0, "mm", "PROPOSED", "bay roof underside: Config E draft shield top (pan + 85 + margin)")
RIGHT_COL_X0 = P("RIGHT_COL_X0", 305.0, "mm", "PROPOSED", "right column (HMI front, B1/B2 rear) starts here")
REAR_Y0 = P("REAR_Y0", 277.0, "mm", "PROPOSED", "rear zone (B4, trickler drive) starts behind the bay rear wall")

PAN_X = P("PAN_X", 200.0, "mm", "PROPOSED",
          "pan centre x: keeps the EMFC pot (pan - 160) inside the left wall and the A&D (193 wide) inside the bay")
AND_FRONT_GAP = P("AND_FRONT_GAP", 5.0, "mm", "PROPOSED", "A&D front edge behind the bay front plane")
AND_PAN_FROM_FRONT = P("AND_PAN_FROM_FRONT", 168.5, "mm", "DATASHEET", "[AND] s21 side view: front edge to pan centre")
PAN_Y = P("PAN_Y", AND_FRONT_GAP + AND_PAN_FROM_FRONT, "mm", "PROPOSED",
          "pan datum y = 173.5: the A&D pan lands here with the balance flush at the front; the EMFC pan copies it "
          "so the trickler outlets don't move in plan between configs")
DROP_H = P("DROP_H", 40.0, "mm", "ASSUMED", "[SM] s16 kernel drop height 40 mm (outlet lip above the pan floor)")

# =============================================================================================
# 3. Config S: A&D FX-i / FZ-i (1 mg models FX-120i..500i, FZ-120i..500i)
# =============================================================================================
AND_W = P("AND_W", 193.0, "mm", "DATASHEET", "[AND] s20/s21 external dimensions 193 W")
AND_D = P("AND_D", 262.5, "mm", "DATASHEET", "[AND] s20/s21 262.5 D")
AND_H = P("AND_H", 85.5, "mm", "DATASHEET", "[AND] s20/s21 85.5 H (body incl. pan)")
AND_REAR_H = P("AND_REAR_H", 70.5, "mm", "DATASHEET", "[AND] s21 side view: rear housing height")
AND_PAN_D = P("AND_PAN_D", 130.0, "mm", "DATASHEET", "[AND] s20 weighing pan diameter, 0.001 g models")
AND_PAN_Z = P("AND_PAN_Z", 85.5, "mm", "ASSUMED", "pan top = body height (front view of [AND] s21 shows the pan as the top)")
AND_BB_OUT = P("AND_BB_OUT", 184.0, "mm", "DATASHEET", "[AND] s21 breeze break outer width/depth 184 (square)")
AND_BB_IN = P("AND_BB_IN", 171.5, "mm", "DATASHEET", "[AND] s21 breeze break inside dimension")
AND_BB_Z0 = P("AND_BB_Z0", 81.0, "mm", "DATASHEET", "[AND] s21 breeze break base height")
AND_BB_TOP = P("AND_BB_TOP", 175.0, "mm", "DATASHEET", "[AND] s21 overall height with breeze break")
AND_BB_PAN_TO_CAP = P("AND_BB_PAN_TO_CAP", 85.0, "mm", "DATASHEET", "[AND] s21 pan to cap, inside")
AND_BB_OPENING = P("AND_BB_OPENING", (115.0, 83.5), "mm", "DATASHEET",
                   "[AND] s21 opening W x H when one clear plate is removed (tube entry via a printed plate)")
AND_FOOT_FRONT = P("AND_FOOT_FRONT", 61.5, "mm", "DATASHEET", "[AND] s21 front feet from the front edge")
AND_FOOT_PITCH_Y = P("AND_FOOT_PITCH_Y", 194.5, "mm", "DATASHEET", "[AND] s21 front-to-rear foot pitch")
AND_FOOT_PITCH_X = P("AND_FOOT_PITCH_X", 162.0, "mm", "DATASHEET", "[AND] s21 foot spacing across")
AND_MASS = P("AND_MASS", 3.0, "kg", "DATASHEET", "[AND] s20 net weight approx. 3.0 kg")
AND_POWER = P("AND_POWER", 11.0, "VA", "DATASHEET", "[AND] s20, from its own external AC adapter")
# Rear connectors: [AND] s2.1 illustration shows the RS-232C DE-9 and the AC adapter jack on the rear face, toward the
# balance's left side (seen from the front). No dimensions are given; positions below are scaled from the drawing.
AND_DE9_FROM_LEFT = P("AND_DE9_FROM_LEFT", 47.0, "mm", "ASSUMED", "scaled from the [AND] p.7 rear illustration")
AND_JACK_FROM_LEFT = P("AND_JACK_FROM_LEFT", 15.0, "mm", "ASSUMED", "scaled from the [AND] p.7 rear illustration")
AND_CONN_Z = P("AND_CONN_Z", (30.0, 75.0), "mm", "ASSUMED", "connector band on the 70.5 mm rear face")
AND_CONN_DEPTH_STRAIGHT = P("AND_CONN_DEPTH_STRAIGHT", 45.0, "mm", "ASSUMED",
                            "straight moulded DE-9 hood ~40 mm + cable, behind the rear face")
AND_CONN_DEPTH_RA = P("AND_CONN_DEPTH_RA", 25.0, "mm", "ASSUMED", "right-angle DE-9 hood")
POWDER_PAN_S_H = P("POWDER_PAN_S_H", 2.0, "mm", "ASSUMED",
                   "Config S: the user's conductive powder pan floor sits ~2 mm above the A&D pan")

# =============================================================================================
# 4. Config E: EMFC cell (geometry from [EMFC] analysis/emfc_mechanics.py and [MC])
# =============================================================================================
LOAD_ARM = P("LOAD_ARM", 10.0, "mm", "PROPOSED", "[EMFC] a = 10 mm (D-050)")
COIL_ARM = P("COIL_ARM", 150.0, "mm", "PROPOSED", "[EMFC] b = 150 mm, r = 15 (D-050, D-057)")
VANE_ARM = P("VANE_ARM", 160.0, "mm", "PROPOSED", "[EMFC] vane radius b + 10 (emfc_mechanics.py BS)")
CW_ARM = P("CW_ARM", 40.0, "mm", "PROPOSED", "[EMFC] counterweight 40 mm on the load side (D-051)")
CW_MASS = P("CW_MASS", 187.0, "g", "PROPOSED", "[EMFC] option U counterweight")
CW_BLOCK = P("CW_BLOCK", (40.0, 25.0, 22.0), "mm", "ASSUMED", "brass 8.5 g/cm3 -> 22 cm3 for 187 g")
LEVER_T = P("LEVER_T", 6.35, "mm", "PROPOSED", "[EMFC] lever plate 1/4 in Al")
LEVER_H = P("LEVER_H", 25.0, "mm", "PROPOSED", "[EMFC] lever depth")
LEVER_LOAD_EXT = P("LEVER_LOAD_EXT", 25.0, "mm", "PROPOSED", "[EMFC] L1 = a + 15")
LEVER_COIL_EXT = P("LEVER_COIL_EXT", 165.0, "mm", "PROPOSED", "[EMFC] L2 = vane + 5")
GUIDE_L = P("GUIDE_L", 70.0, "mm", "PROPOSED", "[EMFC] guide link length L_g")
GUIDE_H = P("GUIDE_H", 60.0, "mm", "PROPOSED", "[EMFC] guide vertical separation h_g")
GUIDE_W = P("GUIDE_W", 60.0, "mm", "PROPOSED", "[EMFC] lateral blade spacing w")
POT_D = P("POT_D", 56.0, "mm", "PROPOSED", "[MC] s4 pot OD 56")
POT_H = P("POT_H", 23.8, "mm", "PROPOSED", "[MC] s4 pot height 23.8")
COIL_OD = P("COIL_OD", 39.05, "mm", "PROPOSED", "[MC] s4 coil OD")
COIL_H = P("COIL_H", 7.14, "mm", "PROPOSED", "[MC] s4 coil height")
CHECK_MASS = P("CHECK_MASS", 200.0, "g", "PROPOSED", "[EMFC] s7 check mass (D-052)")
CHECK_RING = P("CHECK_RING", (64.0, 30.0, 10.0), "mm", "ASSUMED",
               "316 SS ring OD x ID x h = 201 g at 8.0 g/cm3, seated around the pan stem on a 3-ball seat")
CM_LIFT = P("CM_LIFT", (30.0, 50.0, 75.0), "mm", "ASSUMED",
            "[PWR] s4 NEMA 8 + gearbox class + fork drive; PROPOSED here: mounted on the chassis behind the bay "
            "rear wall (off the cell base), fork reaches the ring through a sealed slot")
CM_FORK_Z = P("CM_FORK_Z", 113.0, "mm", "ASSUMED", "fork arm height under the ring rim (ring seat 108..118)")
BASE_T = P("BASE_T", 12.7, "mm", "PROPOSED", "[EMFC] MIC-6 0.5 in base plate")
BASE_XY = P("BASE_XY", (285.0, 120.0), "mm", "ASSUMED",
            "plan of the base: lever 25+165, CW block, CM lift, pot, sensor; guide w = 60 + posts")
CELL_FOOT_H = P("CELL_FOOT_H", 15.0, "mm", "ASSUMED", "3 levelling feet (EMFC s3: 3-point feet)")
FULCRUM_Z = P("FULCRUM_Z", 74.0, "mm", "ASSUMED",
              "lever centre height: foot 15 + base 12.7 + pot 23.8 + coil/bracket clearance ~10 + half lever 12.5")
GUIDE_Z_LOW = P("GUIDE_Z_LOW", 40.0, "mm", "ASSUMED", "lower guide link plane (beside the lever)")
RECEPTOR_TOP = P("RECEPTOR_TOP", 108.0, "mm", "ASSUMED", "upper link at 100 (h_g = 60) + clamp")
CELL_COVER_TOP = P("CELL_COVER_TOP", 127.0, "mm", "PROPOSED",
                   "insulated cell-compartment roof (123..127, rests on the chassis, not the cell); the pan stem "
                   "passes through a O20 hole; check-mass ring + 3 mm lift fit under it")
PAN_E_D = P("PAN_E_D", 100.0, "mm", "ASSUMED", "[EMFC] emfc_mechanics.py: 'pan ~100 mm dia'")
PAN_E_Z = P("PAN_E_Z", 132.0, "mm", "ASSUMED", "EMFC pan floor height: roof 127 + pan spider/clearance 5")
PAN_E_RIM = P("PAN_E_RIM", 15.0, "mm", "ASSUMED", "pan rim height")
SENSOR_BLOCK = P("SENSOR_BLOCK", (25.0, 20.0, 30.0), "mm", "ASSUMED", "OPR2100 + TSAL6200 bracket envelope")
SENSOR_LATERAL = P("SENSOR_LATERAL", 42.0, "mm", "PROPOSED",
                   "vane on a short lateral arm so the sensor sits beside the pot (r 28) instead of over it")

# =============================================================================================
# 5. Trickler module ([TRK]; drive data from analysis/trickler_sizing.out.txt s5)
# =============================================================================================
TUBE_BORE = P("TUBE_BORE", {"coarse": 16.0, "medium": 10.0, "fine": 7.0}, "mm", "PROPOSED", "[TRK] D-047 start points")
TUBE_OD = P("TUBE_OD", {"coarse": 22.0, "medium": 16.0, "fine": 13.0}, "mm", "ASSUMED", "bore + 2 x 3 mm printed wall")
TUBE_L = P("TUBE_L", 160.0, "mm", "PROPOSED",
           "outlet to drive end; [TRK] sizing assumed 150 mm. 95 mm must cantilever past the bay rear wall")
TUBE_PULLEY_PD = P("TUBE_PULLEY_PD", {"coarse": 25.5, "medium": 38.2, "fine": 38.2}, "mm", "PROPOSED",
                   "[TRK] 40T / 60T GT2 pitch diameters")
PULLEY_FLANGE_ADD = P("PULLEY_FLANGE_ADD", 6.0, "mm", "ASSUMED", "flange OD = PD + 6")
PULLEY_W = P("PULLEY_W", 10.0, "mm", "ASSUMED", "6 mm belt + flanges")
BELT_C = P("BELT_C", 55.0, "mm", "PROPOSED", "motor axis 55 mm below the tube axis (vertical belts)")
TUBE_REAR_PITCH = P("TUBE_REAR_PITCH", 45.0, "mm", "PROPOSED", "set by 60T flange OD ~44 and motor 42.3")
MOTOR_SQ = P("MOTOR_SQ", 42.3, "mm", "DATASHEET", "[SO08] 42.3 max")
MOTOR_L = P("MOTOR_L", 20.5, "mm", "DATASHEET", "[SO08] body 20.5 +/-1 (17HS08-1004S, the [PWR] motor class)")
MOTOR_SHAFT = P("MOTOR_SHAFT", 20.0, "mm", "DATASHEET", "[SO08] shaft O5 x 20 +/-1, pilot O22 x 2")
MOTOR_R = P("MOTOR_R", 3.7, "ohm", "DATASHEET", "[SO08] 1.0 A/phase, 3.70 ohm, 4.5 mH, 0.16 N.m, 0.14 kg")
HOPPER_V = P("HOPPER_V", 978.0, "cm3", "PROPOSED", "[TRK] >= 850 cm3 usable + 15 % headspace")
HOPPER_BLOCK = P("HOPPER_BLOCK", (120.0, 76.0, 140.0), "mm", "PROPOSED",
                 "120 x 76 x 107 straight + 33 funnel/manifold -> ~1.0 L")
HOPPER_LID = P("HOPPER_LID", 8.0, "mm", "ASSUMED", "lid with the Hall-sensor magnet (SAF-01 lid interlock)")
FRAME_PLATES_X = P("FRAME_PLATES_X", ((96.0, 104.0), (292.0, 300.0)), "mm", "PROPOSED",
                   "trickler frame side plates; left plate clears the A&D rear-connector zone")
CARRIER_TRAVEL = P("CARRIER_TRAVEL", 60.0, "mm", "PROPOSED",
                   "vertical slide of the tube carrier (tubes + hopper + motors) with per-model index pins")
ISOLATOR = P("ISOLATOR", (20.0, 15.0), "mm", "ASSUMED", "4 elastomer mounts O20 x 15, frame to chassis floor")

# =============================================================================================
# 6. Electronics and panel parts
# =============================================================================================
IRM30 = P("IRM30", (69.5, 39.0, 24.0), "mm", "DATASHEET", "[IRM30] PCB style 69.5 x 39 x 24, tol +/-1")
IRM20 = P("IRM20", (52.4, 27.2, 24.0), "mm", "DATASHEET", "[IRM20] 52.4 x 27.2 x 24, tol +/-0.5")
B1_BOARD = P("B1_BOARD", (120.0, 80.0), "mm", "ASSUMED", "two modules + 2 T fuses + PE stud + creepage slot")
B1_BOX = P("B1_BOX", (135.0, 90.0, 50.0), "mm", "PROPOSED", "grounded SendCutSend bent metal box (PWR-01, SAF-05)")
IEC_FLANGE = P("IEC_FLANGE", (65.0, 30.5, 5.0), "mm", "DATASHEET", "[DD11] screw version A front flange W x H x protrusion")
IEC_BODY = P("IEC_BODY", (46.7, 27.7, 33.1), "mm", "DATASHEET", "[DD11] body behind the panel, depth 33.1")
IEC_CUTOUT = P("IEC_CUTOUT", (47.1, 28.1), "mm", "DATASHEET", "[DD11] panel cut-out, holes O3.4 at 56; panel <= 8 mm")
IEC_WIRING = P("IEC_WIRING", 15.0, "mm", "ASSUMED", "4.8 mm QC terminals + wire bend behind the body")
B2_BOARD = P("B2_BOARD", (100.0, 80.0, 18.0), "mm", "ASSUMED",
             "LQFP100 + 3 TMC2209 + eFuse + buck + MAX3232E + USB-C + DE-9 + IDC/JST headers; 18 mm = tallest part")
B3_BOARD = P("B3_BOARD", (75.0, 58.0), "mm", "ASSUMED", "Uno outline 68.6 x 53.3 + IDC header")
SHIELD_PCB = P("SHIELD_PCB", (85.49, 55.63), "mm", "DATASHEET", "[MAR] module PCB size (generic 3.5in UNO shield)")
SHIELD_ACTIVE = P("SHIELD_ACTIVE", (73.44, 48.96), "mm", "DATASHEET", "[MAR] active area")
DISPLAY_STACK = P("DISPLAY_STACK", 27.0, "mm", "ASSUMED",
                  "bezel 2 + panel/touch 5 + shield 1.6 + Uno headers 8.5 + B3 1.6 + IDC on B3 back 8.3")
DISPLAY_TILT = P("DISPLAY_TILT", 15.0, "deg", "PROPOSED", "display face tilted back for a standing user")
B4_BOX = P("B4_BOX", (82.0, 66.0, 40.0), "mm", "ASSUMED", "~78 x 60 4-layer board in an Al box (EMI, non-magnetic)")
ESTOP_HEAD_D = P("ESTOP_HEAD_D", 40.0, "mm", "DATASHEET", "[XW] XW1E-BV402M-R O40 mushroom")
ESTOP_FRONT = P("ESTOP_FRONT", 32.0, "mm", "DATASHEET", "[XW] head projection in front of the panel")
ESTOP_BEHIND = P("ESTOP_BEHIND", 48.7, "mm", "DATASHEET", "[XW] depth behind the panel with terminal cover")
ESTOP_HOLE = P("ESTOP_HOLE", 22.3, "mm", "DATASHEET", "[XW] panel cut-out O22.3 +0.4, panel 0.8-6 mm")
ARM_BTN = P("ARM_BTN", (30.0, 12.0, 45.0), "mm", "ASSUMED",
            "22 mm momentary pushbutton with guard ring: bezel O30, 12 proud, 45 behind (typical industrial)")
USBC_CUTOUT = P("USBC_CUTOUT", (13.0, 7.0), "mm", "ASSUMED", "panel slot for USB-C plug overmoulds; receptacle GCT USB4105 on B2")
DE9_FLANGE = P("DE9_FLANGE", (30.8, 12.5), "mm", "ASSUMED", "D-sub shell size E flange (standard), part not chosen")
FRONT_RECESS = P("FRONT_RECESS", 35.0, "mm", "PROPOSED", "right-column front face set back so the E-stop head stays inside y >= 0")

# =============================================================================================
# 7. Heat by source ([PWR] s9 heat map, Config E option C, typical W) and thermal-model constants
# =============================================================================================
# state -> W.  'idle' = powered, no motion; 'dose_avg' = 30 s dosing-cycle average; 'dose_peak' = coarse running.
HEAT = P("HEAT", {
    "B1":      {"idle": 1.00, "dose_avg": 1.53, "dose_peak": 1.67},   # mains box, follows the motor load
    "B2":      {"idle": 0.67, "dose_avg": 0.95, "dose_peak": 1.02},   # controller incl. TMC2209 #1-#4, 6 V buck
    "MOTORS":  {"idle": 0.00, "dose_avg": 1.69, "dose_peak": 2.18},   # one trickler motor at a time
    "DISPLAY": {"idle": 1.12, "dose_avg": 1.12, "dose_peak": 1.12},   # display + B3, up to 2.0 W (unmeasured shield)
    "B4":      {"idle": 0.32, "dose_avg": 0.32, "dose_peak": 0.32},   # option C (6 V pre-regulator on B2)
    "CELL":    {"idle": 0.043, "dose_avg": 0.043, "dose_peak": 0.043},  # coil+heater 18 mW + LED ~25 mW
}, "W", "PROPOSED", "[PWR] s1 heat-by-zone table and s9 (option C)")
P_DISPLAY_MAX = P("P_DISPLAY_MAX", 2.0, "W", "PROPOSED", "[PWR] s1: display up to 2.0 W until the shield is measured")
E_CM_CHECK = P("E_CM_CHECK", 5.5, "J", "PROPOSED", "[PWR] s4/s9: 1.4 W for 4 s per span check (11.6 J max)")
EB_RAMP_MAX = P("EB_RAMP_MAX", 2.0, "K/h", "PROPOSED", "[EB] s10 #11: cell-compartment ramp <= 2 K/h after 60 min")
EB_AIR_MAX = P("EB_AIR_MAX", 10.0, "mm/s", "PROPOSED", "[EB] s10 #11: air at the pan <= ~1 cm/s")
H_CONV = P("H_CONV", 5.0, "W/m2K", "ASSUMED", "natural-convection film coefficient, each side of a wall")
K_PRINT = P("K_PRINT", 0.20, "W/mK", "ASSUMED", "PETG/ASA")
T_PRINT = P("T_PRINT", 3.0, "mm", "ASSUMED", "printed wall thickness")
K_FOAM = P("K_FOAM", 0.035, "W/mK", "ASSUMED", "closed-cell foam (PE/EPDM class)")
T_FOAM = P("T_FOAM", 10.0, "mm", "PROPOSED", "foam liner on the cell-compartment walls and roof")
G_VENT = P("G_VENT", {"HOT": 0.5, "RCF": 0.2, "TRK": 0.3, "GAP": 0.25, "B4Z": 0.05}, "W/K", "ASSUMED",
           "natural-draft vent conductances m_dot*cp: hot corner chimney 0.5, display pod 0.2, motor zone 0.3, "
           "8 mm wall gap open top/bottom 0.25, B4 box slots 0.05")
CAP = P("CAP", {"CELL": 2400.0, "DS": 400.0, "GAP": 60.0, "RCF": 350.0, "RCM": 300.0, "HOT": 800.0,
                "TRK": 1400.0, "B4Z": 250.0, "RGAP": 60.0}, "J/K", "ASSUMED",
        "zone heat capacities: CELL = MIC-6 base 1.2 kg + pot/magnet 0.35 kg + plates/CW/check mass 0.6 kg + "
        "foam/printed walls 0.5 kg; TRK incl. 3 motors 0.42 kg, frame, hopper + 0.45 kg powder")
U_BENCH = P("U_BENCH", 1.0, "W/m2K", "ASSUMED", "open-bottom bay standing on a wooden bench")
WALL_DT_AIR = P("WALL_DT_AIR", 0.05, "K", "ASSUMED",
                "draft-shield wall-to-wall temperature difference that keeps natural-convection air ~1 cm/s "
                "(laminar cavity estimate v ~ (alpha/H) Ra^0.5, H = 0.1 m)")

# =============================================================================================
# 8. Check criteria (PROPOSED unless marked)
# =============================================================================================
MAG_FASTENER_R = P("MAG_FASTENER_R", 100.0, "mm", "PROPOSED", "[MC] D-057: non-magnetic fasteners within ~100 mm of the pot")
MAG_STEPPER_R = P("MAG_STEPPER_R", 150.0, "mm", "ASSUMED",
                  "stepper body to pot centre; dipole fall-off 1/r^3 from the [MC] s5 stray-field numbers; "
                  "measure the chosen motor's field with the rig gaussmeter")
RIBBON_TPD = P("RIBBON_TPD", 4.8, "ns/m", "ASSUMED", "IDC ribbon velocity factor ~0.7")
WR_PHASE_MIN = P("WR_PHASE_MIN", 15.0, "ns", "ASSUMED",
                 "RM68140-class WR low/high minimum; confirm with docs/phase2/DISPLAY_TIMING.md (OI-12)")
ROUTE_FACTOR = P("ROUTE_FACTOR", 1.25, "-", "ASSUMED", "Manhattan path x 1.25 + 50 mm service loop")
CLEAR_MIN = P("CLEAR_MIN", 2.0, "mm", "PROPOSED", "minimum gap between mechanically separate structures")
TRK_TO_CELL_FEET_MIN = P("TRK_TO_CELL_FEET_MIN", 50.0, "mm", "PROPOSED",
                         "trickler isolators to nearest cell/balance foot, along the bench")


def table_rows():
    """Rows for the dimension table in PACKAGING_STUDY.md."""
    for k, p in REGISTRY.items():
        yield k, p.value, p.unit, p.status, p.source, p.note


if __name__ == "__main__":
    for row in table_rows():
        print(" | ".join(str(c) for c in row))
