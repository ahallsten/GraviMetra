# Packaging study: whole-machine block layout (Phase 2, Gate B)

Rev 0 · 2026-12-04 · Everything here is **PROPOSED for Gate B** unless marked otherwise.
- Model: `mech/packaging/` → `params.py` (every number, with status and source), `layout.py` (blocks), `checks.py`, `thermal.py`, `packaging_study.py` (build123d).
- Outputs: `exports/packaging_study.step` (Config E), `exports/packaging_study_configS.step`, `packaging_study.out.txt` (all checks).
- Views: `docs/phase2/img/packaging_*.svg`.
- Run: `.venv-cad/Scripts/python mech/packaging/packaging_study.py`, then `.venv/Scripts/python mech/packaging/packaging_views.py`.
- Status tags: `params.py` holds 136 values: 32 DATASHEET, 3 CONFIRMED, 52 PROPOSED, 49 ASSUMED. Every ASSUMED value states its basis.
- Methods: geometry by bounding boxes, cross-checked with true-solid booleans in build123d. The thermal model is a lumped wall/vent network with implicit-Euler transients, an outside method good to about ×2. Heat inputs are the POWER_BUDGET heat map (option C).

## 1. Bottom line

- **The machine fits in 450 × 350 mm in both configurations** (ENV-02), with power cords and cable plugs excluded (ASSUMED interpretation, Q1).
  - Height is **343 mm** to the hopper lid in Config E and 298 mm in Config S. No height requirement exists.
- **Recommended arrangement:**
  - The **scale bay** is front-left, 297 × 270 mm inside and open-bottom.
  - The **right column** holds the display, E-stop and ARM at the front, and B1 + B2 in a vented "hot corner" at the rear.
  - The **trickler drive and hopper** sit rear-centre, and **B4** sits rear-left.
  - The **EMFC lever runs along x**, with the pot at the left wall, 160 mm from the pan.
- **Thermal separation is the main layout driver:**
  - 1.6–1.7 % of the dissipated heat reaches the cell compartment: 0.055 W of 3.15 W idle, 0.090 W of 5.66 W dosing. That includes the cell's own 43 mW.
  - The cell compartment rises 0.18 K at idle and 0.31 K while dosing.
  - The warm-up ramp at 60 min is **0.07 K/h**, against the error budget's ≤ 2 K/h.
  - A 1 h dosing session adds 85 mK.
  - No heat source sits inside the draft shield.
- **OI-08: keep B3 separate (D-042 stands).**
  - With the vented wall gap, the cell can't tell where B2 is: less than 1 mK difference at the cell.
  - Merging B2 behind the display would roughly double B2's high-current cable runs past the bay: a motor lead goes from 348 to 642 mm, B2–B4 from 444 to 823 mm, and B1–B2 from 71 to 321 mm.
  - Merging would also run the display pod at +5.2 K instead of +3.0 K.
  - The ribbon stays at 384 mm, inside the ≤ 500 mm limit for a series-terminated bus.
- **Config S: an A&D FX-i/FZ-i fits inside the footprint, in the same bay.** Its body is 193 × 262.5 × 85.5 mm with a Ø130 pan, and 175 mm tall with the breeze break [A&D manual §20–21]. This needs four things:
  1. **One shared pan datum** at (200, 173.5) mm: the balance sits flush with the front, with its pan 168.5 mm behind its front edge.
  2. **A vertical index on the tube carrier**: the A&D pan is 44.5 mm lower than the EMFC pan, against 60 mm of travel.
  3. **The A&D's own breeze break as the draft shield**, with one clear plate replaced by a printed port plate. Together with a locating nest and a front plate, this is the per-model adapter (SCS-04).
  4. **A 90° DE-9 hood at the balance end.** A straight hood collides with the trickler motor.

  The "dispenser beside the balance" fallback isn't needed for the A&D. No contradiction with ENV-02 is found; the conditions are listed as decisions (§11).

![Top view, Config E](img/packaging_top.svg)

## 2. Arrangement and why

| Zone | Contents | Why |
|---|---|---|
| Scale bay, x 4–301, y 4–274, open-bottom | Config E: cell on its own 3 feet on the bench; foam-lined cell compartment to z 127; draft shield above (x 118–301, z 127–228) with a front door. Config S: the A&D on the bench | The scale touches neither the chassis nor the trickler (DSP-07), and touch presses on the HMI don't load it. One bay for both configs (D-003). Its width is set by the A&D (193 mm) and its length along x by the cell (285 mm base) |
| Pan datum (200, 173.5) | Same in both configs | The trickler outlets don't move in plan between configs; only their height does. y = 173.5 is where the A&D pan lands with the balance flush at the front |
| Cell orientation: lever along x, pot at x = 40 | Pot 160 mm left of the pan; counterweight and check-mass ring on the right | With y_pan = 173.5, a lever along y would put the pot outside the 350 mm depth (173.5 ± 160 ± 28). The left wall is the side farthest from B1, B2 and the display |
| Right column, x 305–450 (behind an 8 mm vented gap) | Front (face recessed 35 mm): display + B3, E-stop, ARM. Rear: B1 mains box, with B2 above it, vented | Heat sources out of the bay. The recess keeps the Ø40 E-stop head inside y ≥ 0 |
| Rear zone, y 277–346 | Centre: trickler frame on isolators, tube carrier, motors, hopper. Left: B4 in an Al box. Config E: check-mass lift | Motors are behind the bay and 171–233 mm from the pot. B4 is 132 mm of cable from the cell, so the photodiode runs stay short |
| Tubes | Fan of three; coarse straight, medium and fine angled at 7°. 95 mm cantilever through a slot in the bay rear wall | Rear pitch 45 mm, set by the 60T flange and the 42.3 mm motors. Outlets within Ø40 at 40 mm drop |

Side elevations: [Config E](img/packaging_side.svg), [Config S](img/packaging_side_configS.svg). Front: [Config E](img/packaging_front.svg). Top: [Config S](img/packaging_top_configS.svg). The front view is a full projection without hidden-line removal.

## 3. Key dimensions (full list with sources in `params.py`)

| Item | Size (mm) | Status | Source |
|---|---|---|---|
| Footprint | 450 × 350 | CONFIRMED | ENV-02 |
| X2D bed | 256 × 256 × 260 | CONFIRMED | FAB-03 |
| A&D FX-i/FZ-i body | 193 W × 262.5 D × 85.5 H, 3.0 kg | DATASHEET | A&D manual §20, §21 |
| A&D pan; pan centre from front edge | Ø130 (1 mg models); 168.5 | DATASHEET | §20; §21 side view |
| A&D breeze break | 184 × 184 outer, 171.5 inner, top at 175, base at 81; opening with a plate removed 115 × 83.5 | DATASHEET | §21 |
| A&D feet | front 61.5 from front edge, pitch 194.5 × 162 | DATASHEET | §21 |
| A&D rear connectors (DE-9 male DCE, AC jack) | DE-9 ≈ 47, jack ≈ 15 from the left edge, z 30–75 | ASSUMED (scaled from the p. 7 illustration) | §2.1 |
| EMFC base (MIC-6) | 285 × 120 × 12.7 on 15 mm feet | ASSUMED plan / PROPOSED t | EMFC_MECHANICS |
| Lever | a 10, b 150, vane 160; 6.35 × 25; extends 25 / 165 | PROPOSED | emfc_mechanics.py |
| Pot; coil | Ø56 × 23.8; Ø39.05 × 7.14 | PROPOSED | MAGNET_COIL §4 |
| Counterweight; check-mass ring | 187 g, 40 × 25 × 22 brass; 200 g, Ø64/30 × 10 316 SS | PROPOSED mass / ASSUMED shape | EMFC_MECHANICS §7 |
| EMFC pan; floor height | Ø100; z 132 | ASSUMED | emfc_mechanics.py; stack |
| Drop height, outlet to pan floor | 40 | ASSUMED | SERVO_MEASURAND §16 |
| Tubes | OD 22 / 16 / 13, 160 long | ASSUMED OD / PROPOSED L (TRICKLER sizing used 150) | TRICKLER_CONCEPT |
| Trickler motor 17HS08-1004S | 42.3 sq × 20.5, shaft Ø5 × 20, 1.0 A, 3.7 Ω, 0.14 kg | DATASHEET | StepperOnline drawing 2018-08-18 |
| Hopper | 150 × 63 × 135 (≈ 1.1 L ≥ 978 cm³) | PROPOSED | trickler_sizing §6 |
| IRM-30-12; IRM-20-5 | 69.5 × 39 × 24; 52.4 × 27.2 × 24 | DATASHEET | IRM-30-SPEC 2026-04-03; IRM-20-SPEC 2025-11-21 |
| B1 box; B2; B4 box | 135 × 90 × 50 (placed 90 × 135); 100 × 80 × 18; 82 × 66 × 40 | ASSUMED | content estimate |
| IEC inlet Schurter DD11, screw version A | flange 65 × 30.5 (5 proud); body 46.7 × 27.7 × 33.1; cut-out 47.1 × 28.1, Ø3.4 at 56; panel ≤ 8 | DATASHEET / CANDIDATE part | Schurter DD11 |
| E-stop IDEC XW1E-BV402M-R (2NC) | Ø40 head, 32 in front, 48.7 behind; hole Ø22.3; panel 0.8–6 | DATASHEET / CANDIDATE | IDEC XW sheet |
| 3.5" shield (generic MAR3501 outline) | PCB 85.49 × 55.63; active 73.44 × 48.96; stack 27 deep | DATASHEET outline / ASSUMED same for the user's shield | lcdwiki MAR3501 Rev1.0 |
| ARM button; USB-C cut-out; DE-9 flange | Ø30 × 12 proud × 45 deep; 13 × 7; 30.8 × 12.5 | ASSUMED | typical parts |

## 4. Thermal (the primary driver; `thermal.py`, output in `packaging_study.out.txt`)

**Inputs.** POWER_BUDGET §1/§9, option C:

| Source | Idle (W) | Dosing, 30 s average (W) |
|---|---|---|
| B1 | 1.00 | 1.53 |
| B2 | 0.67 | 0.95 |
| Motors | 0 | 1.69 (2.18 peak) |
| Display | 1.12 (up to 2.0) | 1.12 |
| B4 | 0.32 | 0.32 |
| Cell | 0.043 | 0.043 |
| Check-mass lift | — | 5.5 J per check (9 mW average) |

**Model constants (ASSUMED):** U = 2.41 W/m²K for a plain printed wall and 1.43 with 10 mm of foam. Vents: hot corner 0.5 W/K, motor zone 0.3, wall gaps 0.25.

| Variant | Cell rise, idle / dosing | Heat into the cell compartment | Ramp at 60 min | 1 h dosing step | Draft-shield wall spread |
|---|---|---|---|---|---|
| V1 zoned, plain walls, closed gaps | 0.32 / 0.71 K | 4.8–5.2 % (0.30 W dosing) | 0.14 K/h | +236 mK | 0.50 / 1.17 K |
| V2 + foam liner + vented side gap | 0.27 / 0.59 K | 2.9 % | 0.10 K/h | +164 mK | 0.28 / 1.17 K |
| **V3 + vented rear gap + foam on the draft-shield rear wall and on the column side of the gap (recommended)** | **0.18 / 0.31 K** | **1.7 / 1.6 % (0.055 / 0.090 W)** | **0.07 K/h** | **+85 mK** | **0.20 / 0.35 K** |
| V3A = V3 with B2 merged behind the display (OI-08) | 0.18 / 0.31 K | 1.7 / 1.6 % | 0.06 K/h | +84 mK | same |
| V3 with the display at its 2.0 W ceiling | 0.33 K | 0.094 W | — | — | — |
| Reference: one unzoned enclosure | 1.4 / 2.6 K | 100 % shares one air volume | 0.51 / 0.92 K/h | — | — |

- **What the cell compartment receives** (V3, dosing):
  - 20 mW through the side gap;
  - 27 mW through the rear gap (4 mW leaves again into the draft shield);
  - its own 43 mW.

  Without the gaps the motor zone dominates: its air runs at +2.4 K while dosing.
- **The error budget's ramp limit (≤ 2 K/h) is met with a wide margin in every zoned variant.** The binding thermal issue is now **air movement in the draft shield**, not the cell ramp:
  - The remaining wall spread comes from the side gap (+0.22 K on the bay's right wall), the rear wall (+0.13 K) and the ambient-facing door and roof (−0.13 K).
  - A laminar-cavity estimate gives a near-wall velocity scale of 30–40 mm/s against EB #11's ≤ 10 mm/s at the pan. That is an **upper bound**: the core at the pan moves more slowly.
  - Mitigation (PROPOSED): an **inner pan shield**, a Ø140 ring about 60 mm tall whose walls all see the draft-shield air.
  - Measure the air speed on the rig (R-3).
- **Rules that keep these numbers:**
  - display at fixed brightness, no backlight timeouts during a session (PWR §9);
  - no fan anywhere;
  - seal the tube slot and the check-mass fork slot with brush or foam;
  - the cell compartment's foam roof rests on the chassis, never on the cell.

## 5. Distances, magnetic keep-out, vibration

- **Distances to heat sources** (nearest; mm): pot / axis gap to the lever box / pan centre.

  | Source | Pot | Lever | Pan |
  |---|---|---|---|
  | B1 | 312 | 135 | 169 |
  | B2 | 313 | 125 | 167 |
  | Display | 332 | 120 | 173 |
  | B4 | 106 | 102 | 170 |
  | Check-mass lift | 205 | 103 | 114 |
  | Motors | 171–233 | 125 | 128–130 |

  Every source sits behind a vented gap or a foamed wall.
- **Magnetic.** Steppers to the pot centre: medium 171, coarse 199, fine 233, check-mass lift 205 mm, all ≥ 150 mm (ASSUMED criterion).
  - Inside 100 mm of the pot (D-057: A4/316, brass or Al fasteners, no steel): cell base, lever, pot, coil, sensor, terminal block, a cell foot, the compartment roof and the left wall.
  - B4's box is at 106 mm: use non-magnetic fasteners anyway.
  - The hopper-lid Hall magnet is 325 mm from the pot.
- **Ground paths.** The scale stands on the bench. The chassis stands on 4 feet; its nearest foot is 162 mm from a cell foot. The trickler sits on 4 elastomer isolators (Ø20 × 15, ASSUMED) on the chassis floor, plus the motor grommets.
- **Stepper full-step excitation** (from trickler_sizing speed bands):

  | Stage | Full-step frequency |
  |---|---|
  | Coarse | 131–908 Hz |
  | Medium | 41–286 Hz |
  | Fine | 11–78 Hz |

  The fine stage sits in the isolators' likely resonance band (20–40 Hz, ASSUMED). Final reads are motors-off (DSP-07); measure on the rig (OI-32).

## 6. Cables (Manhattan path × 1.25 + 50 mm)

| Run | Length | Criterion / note |
|---|---|---|
| B2–B3 8080 ribbon, 2 × 20 ground-interleaved | 384 mm | ≤ 500 mm: series-terminated point-to-point, round trip 3.7 ns vs the 15 ns WR phase (ASSUMED; confirm in DISPLAY_TIMING/OI-12). Data and WR share the cable, so skew ≈ 0 |
| B2–B4 shielded (buffered differential loop analog, SPI, I²C, 6 V, PWR_FAIL) | 444 mm | Floor channel along the rear wall, ≥ 40 mm from the motor leads; shield bonded at B2 |
| B4–cell (coil 4-wire + heater, sensor, TMP117) | 132 mm | ≤ 200 mm (photodiode currents); exits through the bay rear wall |
| B2–motors | 235 / 291 / 348 mm | ≤ 500 mm (ASSUMED) |
| B2–check-mass lift | 228 mm | — |
| B1–B2 harness | 71 mm | — |
| B2–front panel (E-stop NC loop, ARM) | 311 mm | — |
| B2–hopper-lid Hall sensor | 571 mm | — |
| Config S RS-232 | ~0.5 m | DE-9 on the rear panel → rear grommet → A&D rear port. Use a 0.5–1 m straight F-F cable with a **90° hood at the balance end** |

## 7. Access, assembly, service

- **Pan.**
  - Config E: open the top-hung draft-shield door (183 × 101 mm), lift the pan, slide it forward. The tube ODs clear the rim by 22 mm. The pan centre is 173.5 mm from the front, like the A&D's 168.5 mm.
  - Config S: through the A&D's own breeze-break front plate.
- **Hopper.**
  - **Fill** from the top with the lid open. The lid Hall sensor disables the motors (SAF-01). The lid is at 343 mm above the bench, 280 mm back.
  - **Quick-empty (PROPOSED):** close the manifold shut-off, lift the hopper off and pour it back into the bottle. The concept's dump chute is dropped: no cup position exists that is outside the powder path and reachable.
- **Tube sets** lift out upward as cartridges (tube, bearings, pulley) after the hopper is removed; the belts slacken with a cam tensioner.
- **Electronics.**
  - B1/B2: under the right-column top cover. B1's grounded box lid is screwed (mains); its fuses are in the DD11 drawer from outside. SWD is on B2 under the cover.
  - B3: behind the front bezel.
  - B4: behind the rear-left cover.
  - USB-C and the DE-9 are on the rear panel; a short panel-mount USB-C extension can move service to the right side.
- **Cell.** Lift the bay roof and the foam roof (both rest on the chassis) to reach every adjuster, the stops and the transport lock without touching the cell.
- **Config change.** Swap the bay inserts (cell + compartment + draft shield ↔ A&D + nest + port plate + front plate), and move the carrier index by 44.5 mm.
- **Printed parts and the X2D bed.**
  - Fit: column front panel, upper-left front panel, frame plates, tube carrier, tubes (160–182 long), hopper, lid, door.
  - **Exceed 256 mm, so split in 2 (lap or dovetail joint) or cut as SendCutSend sheet:** left wall, rear wall, bay rear wall, bay right wall, column inner wall, column right side, column top cover, bay roof, cell-compartment roof, draft-shield left wall, cell-compartment front panel, Config S front plate. That is 12 parts (Q2).

## 8. Risks

| # | Risk | Mitigation |
|---|---|---|
| R-1 | Thermal coefficients are ±×2 | Rig: TMP117s in each zone; the ranking of variants is robust, the absolute numbers are not |
| R-2 | The user's shield outline, stack height and power are unmeasured (OI-21) | Measure; the right-column front has 20+ mm of margin |
| R-3 | Draft-shield air speed > 1 cm/s | Inner pan shield; measure with a hot-wire or smoke on the rig |
| R-4 | A&D rear-connector positions are scaled from an illustration | Measure on the real balance before the trickler frame is designed |
| R-5 | The fine stage excites the isolator resonance | Motors-off final settle (DSP-07); tune the isolator stiffness on the rig |
| R-6 | Chassis-mounted check-mass fork vs cell levelling: relative position moves by a few mm | Fork clearance ±3 mm; seat the ring kinematically on the receptor |
| R-7 | The cell, the cover and the Config S nest are separate parts placed by hand on the bench | Locating features on the chassis for the cell feet |

## 9. Contradictions with existing documents (none resolved silently)

1. **SYSTEM_ARCHITECTURE §6 zoning sketch:** B1 + B2 at the rear across the width, the trickler in the middle, the cell and display at the front.
   - This study: a right column for the HMI + B1/B2, the trickler rear-centre, and the display out of the bay front.
   - The §6 sketch also has the trickler frame "on its own feet". Here it sits on elastomer isolators on the chassis floor: two ground paths, not three.
2. **TRICKLER_CONCEPT:**
   - "outlets within a Ø30 mm circle": the fan gives Ø40, so stagger the outlet heights in Phase 4 if Ø30 matters;
   - the tube length assumed 150 mm becomes 160 mm (95 mm cantilever);
   - the "dump chute to a cup" becomes a lift-off hopper.
3. **EMFC_MECHANICS geometry: the vane at b + 10 = 160 mm lies over the pot** (Ø56, so the pot spans 150 ± 28). Packaging puts the sensor beside the pot on a short lateral vane arm (`SENSOR_LATERAL` 42 mm), bracketed from the pot as ERROR_BUDGET §10 #3 asks.
   - The arm's mode must stay ≥ 500 Hz (D-067).
4. **D-052 / POWER_BUDGET §4 put the check-mass motor in the cell zone.** This study mounts it on the chassis outside the compartment (PWR §9 suggests "or the motor off the cell base"). Its 5.5 J per check never enters the cell compartment.
5. **CLAUDE.md "everything else printed":** 12 panels exceed the X2D bed. Split prints or SendCutSend sheet (Q2).
6. **ENV-02 doesn't say whether cords and plugs count.** ASSUMED excluded (Q1). The IEC flange is recessed to stay inside.
7. **EB §10 #11 "air at the pan ≤ ~1 cm/s"** can't be shown by analysis with the remaining 0.2–0.35 K wall spread (R-3).
8. **`mech/README.md` plans `params/`, `src/`, `exports/step/`;** this study uses `mech/packaging/{params.py, …, exports/}`. Proposal: note the packaging folder in the README.

## 10. Open questions for the user (≤ 3)

1. **Envelope:** may cords and plugs stand outside the 450 × 350 footprint? Is a 343 mm height to the hopper lid fine (any shelf above the bench)?
2. **Big panels:** split prints (12 parts with lap joints) or SendCutSend Al sheet for the large flats? Sheet also gives PE bonding and EMC.
3. **Config S:** is it OK that the A&D sits **inside** the bay, flush at the front? Its display and keys show through a per-model front-plate opening, and its own breeze break with a printed rear port plate serves as the draft shield. Or do you prefer it standing beside the machine?

## 11. Proposed decision entries (for the lead)

| ID | Decision | Status | Why |
|---|---|---|---|
| D-NEW-1 | Arrangement: open-bottom scale bay front-left (297 × 270); right column with the HMI at the front and B1/B2 hot corner at the rear; trickler + hopper rear-centre; B4 rear-left in an Al box; lever along x, pot at the left wall | PROPOSED | Puts every heat source behind a vented gap; 1.6–1.7 % of the heat reaches the cell; all clearances pass in both configs |
| D-NEW-2 | One pan datum (200, 173.5) for Config E and S. Tube carrier with ≥ 60 mm vertical travel and per-model index pins. SCS-04 adapter = locating nest + port plate replacing one breeze-break plate + front plate | PROPOSED | The A&D then fits inside ENV-02, and the outlets never move in plan |
| D-NEW-3 | **OI-08: keep B3 separate** (D-042 unchanged); ribbon ≤ 500 mm, ground-interleaved, series-terminated at B2 | PROPOSED | No thermal benefit at the cell either way (< 1 mK). Merging adds ~300–380 mm to the motor and B2–B4 runs past the bay, and +2.2 K in the display pod |
| D-NEW-4 | Thermal separation package: 10 mm foam-lined cell compartment, vented 8 mm gaps (side and rear) with foam on the outer side, no heat source in the draft shield, fixed backlight, sealed slots, inner pan shield | PROPOSED | Ramp 0.07 K/h at 60 min (EB ≤ 2 K/h); draft-shield wall spread 0.35 → mitigated by the inner shield |
| D-NEW-5 | Check-mass lift mounted on the chassis outside the cell compartment; fork through a sealed slot, ±3 mm clearance | PROPOSED | Keeps 5.5 J per check and a motor magnet out of the cell zone (205 mm from the pot) |
| D-NEW-6 | Optical sensor beside the pot on a lateral vane arm, bracket referenced to the pot | PROPOSED | The vane at 160 mm otherwise sits over the Ø56 pot; matches EB §10 #3 |
| D-NEW-7 | Config S RS-232: DE-9 on the rear panel; straight F-F cable with a 90° hood at the balance; the A&D keeps its own AC adapter | PROPOSED | A straight hood collides with the medium trickler motor |
| D-NEW-8 | Panel parts: Schurter DD11 screw version A (C14 + 2-pole switch + 5 × 20 fuse drawer), IDEC XW1E-BV402M-R E-stop (2NC, Ø40), right-column front recessed 35 mm | CANDIDATE | Datasheet envelopes fit; the recess keeps the E-stop inside the footprint |

**Open-item changes (proposed):**
- **OI-08** → RESOLVED by D-NEW-3 when approved.
- **New OI:** measure the air speed at the pan, and zone temperatures with TMP117s, on the rig (R-1, R-3).
- **New OI:** measure the A&D rear-connector positions and the user's shield outline and stack (fold into OI-21).
- **New OI:** fit checks for the tier-2/3 balances (Mettler MS-S/PB-S, Shimadzu UW/UX) in the 297 × 270 × 228 bay.
- **New OI:** panel material decision (Q2).

## 12. Proposed `docs/datasheets.md` rows

| Part | Use | Local file | Manufacturer URL | Rev / date checked |
|---|---|---|---|---|
| A&D FZ-i/FX-i manual §20–21, §2.1 | Config S outline, pan, breeze break, feet, rear connectors | not committed (linked) | https://aandd.jp/products/manual/balances/fz_fx-i.pdf | p. 75 drawing + p. 7 illustration read 2026-11-22 |
| Schurter DD11 | IEC C14 inlet + switch + fuse (CANDIDATE) | not committed | https://www.schurter.com/en/datasheet/DD11 (pdf: …/typ_DD11.pdf) | screw version A dimensions, fetched 2026-11-22 |
| IDEC XW1E-BV402M-R | 22 mm E-stop, 2NC, Ø40 (CANDIDATE) | not committed | https://cdn.shopify.com/s/files/1/1381/0993/files/IDC-XW1E-BV402M-R.pdf (IDEC XW sheet via distributor CDN; prefer idec.com copy) | fetched 2026-11-22 |
| lcdwiki MAR3501 | Generic 3.5" UNO shield outline (user's shield ASSUMED same) | not committed | https://pccomponents.com/datasheets/ARDUI-MAR3501.pdf (also lcdwiki.com/3.5inch_Arduino_Display-UNO) | Rev1.0, fetched 2026-11-22 |
| StepperOnline 17HS08-1004S | Trickler motor class (POWER_BUDGET assumption) | not committed | https://www.omc-stepperonline.com/download/17HS08-1004S.pdf | drawing dated 2018-08-18, fetched 2026-11-22 |
| Mean Well IRM-20 / IRM-30 (existing row) | Module sizes | existing local copies | — | IRM-20-SPEC 2025-11-21; IRM-30-SPEC 2026-04-03 (dimensions used) |
