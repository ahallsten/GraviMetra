"""Coil-winding jig: single source of truth for the CAD (coil_winder.py), the analysis
(analysis/coil_winding.py) and the firmware defaults (fw/coil_winder_fw/coil_winder_fw.ino).

Status: PROPOSED (jig design for D-070; tooling, not part of the weighing cell, so D-004 does not apply).
Units: mm, unless the name says otherwise. Plain Python, no imports, so both venvs can load it.

Tags: [MC] docs/phase2/MAGNET_COIL.md, [SM] docs/phase2/SERVO_MEASURAND.md, [DS] vendor datasheet
(see docs/phase2/COIL_WINDING.md, datasheet table), [STD] standard part dimension, [ASSUMED] to be
replaced by a measurement, [CHOICE] design choice explained in COIL_WINDING.md.

Coordinate frame of the assembly: X = mandrel axis (headstock at -X, tailstock at +X), Y = toward the
back (wire supply), Z = up. Base top surface at Z = 0, x = 0 at the headstock front face.
"""

# =============================================================================== coil (the product)
COIL_ID = 33.05            # winding-window ID = bobbin OD [MC 4]
COIL_OD_MAX = 39.05        # window OD limit = top-plate ID 39.75 - 2 x 0.35 running clearance [MC 4]
COIL_H = 7.14              # winding height, cheek face to cheek face [MC 4]
POLE_D = 31.75             # pole-piece diameter [MC 4]
TOP_PLATE_ID = 39.75       # [MC 4]
CLEARANCE = 0.35           # radial running clearance per side [MC, ASSUMED there]
N_TURNS = 292              # turns per wire [SM 2]
N_WIRES = 4                # wires in hand [SM 2, D-065]
RIBBON_ORDER = "ACBD"      # [CHOICE] force (A,B) and heater (C,D) wires alternate in the ribbon

# AWG 37 magnet wire, NEMA MW 1000-2020 via the MWS copper magnet-wire table [DS]
# (cross-check: Elektrisola NEMA/metric sheet: bare 0.112/0.114/0.117, single 0.119/0.126/0.132,
#  heavy 0.132/0.138/0.145 mm)
WIRE_D_BARE_MIN, WIRE_D_BARE_NOM, WIRE_D_BARE_MAX = 0.1118, 0.1143, 0.1168      # 0.0044/45/46 in
WIRE_OD_SINGLE_MIN, WIRE_OD_SINGLE_NOM, WIRE_OD_SINGLE_MAX = 0.1219, 0.1270, 0.1321  # 0.0048/50/52 in
WIRE_OD_HEAVY_MIN, WIRE_OD_HEAVY_NOM, WIRE_OD_HEAVY_MAX = 0.1295, 0.1397, 0.1448     # 0.0051/55/57 in
WIRE_R_PER_M = (1.608, 1.680, 1.758)   # ohm/m at 20 C, min/nom/max (490.1/512.1/535.7 ohm/kft) [DS]
WIRE_TENSION_ELEK_G = 100.0            # Elektrisola "recommended winding tension", AWG 37 (grams) [DS]
WIRE_ELONGATION = 0.32                 # Elektrisola typical elongation [DS]
# Measured overall diameter of the wire actually bought (ribbon-turn method, COIL_WINDING.md).
# Until measured: Remington 37SNSP listing, 0.0049 in single build [DS listing, ASSUMED until measured].
WIRE_OD_MEAS = 0.1245
OUTER_BOND_T = 0.030       # epoxy left on the outer surface after impregnation [ASSUMED]
LEAD_L = 150.0             # lead length left on each wire end [CHOICE]

# =============================================================================== bobbin + insulation
BOBBIN_T = 0.305           # 0.012 in Al shim or tube wall [MC assumed 0.30]
BOBBIN_OD = COIL_ID
BOBBIN_ID = BOBBIN_OD - 2 * BOBBIN_T      # 32.44; pole clearance (32.44 - 31.75)/2 = 0.345
BOBBIN_EXT = 25.0          # extension from the coil's top face to the lever bracket; Phase 4 fixes it
BOBBIN_LIP = 3.0           # bobbin beyond the coil's bottom face, carries the far cheek [CHOICE]
BOBBIN_L = BOBBIN_EXT + COIL_H + BOBBIN_LIP
SEAM_GAP = 0.10            # rolled bobbin: butt-seam gap (= the electrical slit) [CHOICE]
INSUL_T = 0.040            # polyimide film 25 um + epoxy bond line ~15 um [ASSUMED]
INSUL_OVERLAP = 5.0        # film overlap, placed opposite the seam

# =============================================================================== printer / fits
BED_X, BED_Y, BED_Z = 256.0, 256.0, 260.0   # Bambu X2D build volume
BED_MARGIN = 3.0
HOLE_ALLOW = 0.15          # printed holes come out ~0.1-0.2 mm small on diameter [ASSUMED, X2D PETG]
SLIDE = 0.25               # extra diametral clearance for a sliding fit (printed on printed / steel)

# =============================================================================== standard parts [STD]
B608_OD, B608_ID, B608_W = 22.0, 8.0, 7.0
B608_SEAT = B608_OD + 0.05                   # light press fit in PETG after HOLE_ALLOW
NEMA17_W = 42.3
NEMA17_BOSS_D = 22.0
NEMA17_BOSS_H = 2.0
NEMA17_HOLE_PITCH = 31.0
NEMA17_L = 40.0            # body length, e.g. 17HS4401 class
NEMA17_SHAFT_D, NEMA17_SHAFT_L = 5.0, 24.0
LM8UU_D, LM8UU_L = 15.0, 24.0
ROD_D = 8.0                # linear rods and mandrel shaft (h6 ground rod)
T8_NUT_FLANGE_D, T8_NUT_FLANGE_T = 22.0, 3.5   # brass flange nut / anti-backlash nut
T8_NUT_BODY_D = 10.2
T8_NUT_PCD, T8_NUT_HOLE = 16.0, 3.5
T8_LEAD = 2.0              # [CHOICE] T8 x 2 single start (8 mm lead also supported by the firmware)
T8_SCREW_L = 150.0
COUPLER_D, COUPLER_L = 19.0, 25.0    # 5 x 8 mm flexible (jaw or helical) coupling
FLANGE_CPL_D = 22.0        # 8 mm rigid flange coupling: flange dia
FLANGE_CPL_T = 4.5         # flange thickness
FLANGE_CPL_L = 18.0        # overall length (hub + flange)
FLANGE_CPL_HUB_D = 14.0
FLANGE_CPL_PCD = 16.0      # 4 x M3 clearance holes
COLLAR_D, COLLAR_W = 16.0, 9.0       # 8 mm set-screw shaft collar
M3_CLR, M4_CLR, M5_CLR = 3.4, 4.5, 5.5
M3_HEAD_D, M4_HEAD_D, M5_HEAD_D = 5.8, 7.2, 8.8
M3_NUT_AF, M4_NUT_AF = 5.5, 7.0
INS_M3_D, INS_M3_L = 4.0, 5.7      # heat-set insert holes (Ruthex-type)
INS_M4_D, INS_M4_L = 5.6, 8.1
INS_M5_D, INS_M5_L = 6.4, 9.5
EYELET_SEAT_D = 4.1        # seats take 4 mm OD PTFE tube stubs (Bambu spare) or 4 mm-shank ceramic eyelets
COMB_PIN_D = 1.0           # comb pins: 1.0 mm hardened steel (dowel pins or needle shanks)
COMB_PIN_PITCH = 1.8       # 4 slots of 0.8 mm; printable 0.8 mm webs
LAY_BAR_D = 3.0            # lay bar: 3 mm steel dowel pin, 20 mm long
FELT_T = 3.0               # adhesive felt pad thickness

# =============================================================================== jig layout
AXIS_H = 48.0              # mandrel axis above the base top
BASE_T = 6.0
BASE_RIB_H = 8.0
BASE_X0, BASE_X1 = -82.0, 160.0
BASE_Y0, BASE_Y1 = -45.0, 80.0

# headstock (x <= 0): motor plate | coupling + collar cavity | two 608 seats
HS_PLATE_T = 6.0
HS_CAV_L = COUPLER_L + COLLAR_W + 4.0
HS_BRG_L = 34.0            # bearing block length; seats at both ends
HS_W = 52.0                # width (Y)
HS_X0 = -(HS_PLATE_T + HS_CAV_L + HS_BRG_L)
SHAFT_L = 80.0             # 8 mm mandrel shaft, cut from rod

# mandrel (arbor + expanding sleeve), x measured on the shaft axis
SPACER_T = 1.5             # printed inner-race spacer between bearing and flange coupling
X_FLANGE_FRONT = SPACER_T + FLANGE_CPL_L
HUB_D = 64.0               # arbor hub = handwheel (hand-crank fallback)
HUB_T = 10.0
TAPER = 0.10               # 1:10 on diameter (half angle 2.86 deg, self-locking in PETG)
SLEEVE_OD = 32.20          # relaxed sleeve OD; bobbin ID 32.44 slides on
SLEEVE_WALL_MIN = 2.0
SLEEVE_FLANGE_D = 56.0
SLEEVE_FLANGE_T = 4.0
SLEEVE_BODY_L = BOBBIN_L + 2.0
SLEEVE_L = SLEEVE_FLANGE_T + SLEEVE_BODY_L
SLEEVE_TRAVEL = 8.0        # pull-up travel available -> +0.8 mm on diameter
SLEEVE_SLIT = 1.2          # printed slit width (C-ring)
SLEEVE_SCREW_PCD = 46.0    # 3 pull screws (M4 into hub inserts) + 3 push screws (M4 inserts in flange)
ARBOR_D0 = SLEEVE_OD - 2 * SLEEVE_WALL_MIN + TAPER * SLEEVE_TRAVEL   # taper dia at the hub face
ARBOR_TAPER_L = SLEEVE_TRAVEL + SLEEVE_L
ARBOR_STUB_D, ARBOR_STUB_L = 20.0, 10.0
ARBOR_SOCKET_D, ARBOR_SOCKET_L = ROD_D + 0.15, 9.0    # tailstock centre-pin socket
LEAD_POST_R = 21.0         # start-lead anchor screw on the sleeve flange (M3 insert)

# cheeks (two identical split rings clamp the insulated bobbin; the near one carries the leads)
CHEEK_OD = 46.0
CHEEK_T = 6.0              # axial thickness
CHEEK_BORE = BOBBIN_OD + 2 * INSUL_T + 0.05
CHEEK_SPLIT_GAP = 0.30     # total gap at the split faces -> the screws close the bore onto the bobbin
CHEEK_LEAD_GROOVE_W, CHEEK_LEAD_GROOVE_D = 1.2, 0.4

# tailstock
TS_W = 46.0
TS_L = 24.0
TS_SLOT_L = 45.0           # retract travel for loading the bobbin over the free end

# traverse (behind the mandrel): two stacked rods, lead screw between them
TRAV_Y = 54.0
TRAV_Z_SCREW = 28.0
TRAV_ROD_DZ = 14.0         # rods at Z_SCREW -/+ DZ
TRAV_X_MOTOR_FACE = -40.0  # traverse motor face (body toward -X)
TRAV_X_IDLER = 140.0
TRAV_CARR_L = 34.0
GUIDE_Y = 28.0             # comb exit, behind the axis (outside the cheek radius)
GUIDE_DZ = 18.0            # comb height above the axis (mid-build tangent)

# wire supply
TENS_PITCH = 32.0          # tensioner spacing on the tension bar
TENS_Z = 110.0             # wire path height at the tensioners
SPOOL_PEG_D = 15.0         # fits 5/8 in spool bores; stepped base fits the printed payoff spool
PAYOFF_BORE = BOBBIN_ID + 0.1
PAYOFF_BARREL_D = 40.0
PAYOFF_FLANGE_D = 70.0
PAYOFF_W = 25.0

# bobbin former for the rolled-shim bobbin: steps bracket the springback of the sheet's temper
FORMER_STEPS = (29.0, 30.0, 31.0, 32.0)
FORMER_STEP_L = 30.0

# =============================================================================== derived (for checks)
X_HUB0 = X_FLANGE_FRONT
X_TAPER0 = X_HUB0 + HUB_T
X_SLEEVE0 = X_TAPER0 + SLEEVE_TRAVEL           # sleeve flange back face, relaxed
X_BOBBIN0 = X_SLEEVE0 + SLEEVE_FLANGE_T        # bobbin extension end (bobbin stop), relaxed
X_COIL0 = X_BOBBIN0 + BOBBIN_EXT               # near cheek face
X_COIL1 = X_COIL0 + COIL_H                     # far cheek face
X_COIL_C = 0.5 * (X_COIL0 + X_COIL1)
X_ARBOR_END = X_TAPER0 + ARBOR_TAPER_L + ARBOR_STUB_L

if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.isupper():
            print(f"{k:22s} {v}")
