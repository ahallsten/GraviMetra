# EMFC coil build: winding plan, jig, procedure and QC (Phase 2, OI-35)

Rev 0 · 2026-12-04 · Status **PROPOSED**. It implements D-065 (4 wires in hand) and D-070 (hand-wound on a printed jig, CONFIRMED), and takes in review finding F-01 (fill).
- **Numbers:** `analysis/coil_winding.py` → `analysis/coil_winding.out.txt`; the § numbers below are the output's sections.
- **Jig:** `mech/coil_winder/` (README, params, CAD, exports, sketch).
- **Methods:** outside methods, standard references, not from the user's textbook:
  - layer counting;
  - a discrete thick-winding ring model, Hakiel-style;
  - Windenburg–Trilling and ring buckling;
  - elastic–perfectly-plastic springback;
  - Maxwell filament inductance, checked against Wheeler's formula;
  - Washburn capillary flow.
- **Results:** 17 PASS / 0 FAIL in the script.

## 1. Bottom line
- **Wire.** AWG 37 **single build**, solderable polyurethane (MW 79-C), e.g. Remington 37SNSP. NEMA OD is 0.122–0.132 mm; Remington lists 0.1245 mm.
  - **Heavy build is excluded**: even perfect square layers give OD 39.90 mm against the 39.05 mm limit (§2, §3).
  - It comes in natural colour only, and no small-quantity bondable AWG 37 is stocked. Windings are identified by ribbon position, tags and continuity.
- **Layer winding with a synchronized traverse is mandatory (F-01).**
  - 4 × 292 turns needs copper fill **0.56 of the gross 3.0 × 7.14 mm window, 0.57 of the net window**.
  - Random hand winding reaches about 0.49 → 3.3–3.5 mm build → **rubs the top plate**.
  - Plan (Remington wire, layer pitch 1.05 × OD [ASSUMED lay quality]):
    - ribbon pitch 0.498 mm/rev;
    - ~13.8 turns per layer;
    - **22 layers, build 2.88 mm, coil OD 38.94 mm**: 0.11 mm margin, 0.40 mm running clearance per side.
  - The margin is small, so **N is a build parameter (245–292)**. It is fixed from a 3-layer test section and checked again at layer 10 (§5.4).
- **Electrical** (design case, N = 292, 20 °C):
  - R = **55.3 Ω per winding** (−2.6 % vs 56.8 Ω; NEMA nominal bare 0.1143 mm vs the 0.1131 mm the SM study used; spool tolerance −4.3/+4.6 %).
  - A+B 110.6 Ω, Kf 33.3 N/A, **Km 3.16**.
  - Air-core L 4.21 mH per winding, ~6.7 mH in the pot (§12).
  - If the test section forces N down, Km scales as √N. At N = 250: Km(A+B) 2.94, P0 20 mW (Recoma 28) / 39 mW (TC16), and the **shunt follows N** (R_s ≈ 150 Ω × N/292, about 128 Ω at N = 250). Table in §4.
- **Tension: 35 gf (0.34 N) per wire, adjustable 25–50 gf.**
  - That is 33.5 MPa in the wire: 15 % of the break load, 48 % of an assumed 70 MPa yield, 35 % of the maker's 100 g figure [DS].
  - The winding presses about **1.3–1.5 MPa** on the core. The 0.30 mm 6061-O bobbin sees 27–34 MPa hoop stress while winding and ~38 MPa after the mandrel is collapsed, against 55 MPa yield.
  - **Rule:** a dry winding is never slid off the mandrel. Free-tube buckling is 1.48 MPa (§8).
- **Bobbin.**
  - No seamless thin-wall Al tube near 33 mm is stocked (K&S and McMaster 0.014 in-wall tube stops around 5/8 in OD).
  - **Rolled 0.012 in 6061-O sheet** (McMaster roll, already annealed): blank 102.8 × 35.1 mm, butt seam 0.1 mm. That makes it a **slit bobbin** (ζ ≈ 0).
  - Over-bend it on the printed former's Ø29–30 mm steps, then close it on the mandrel.
  - Insulation: **25 µm polyimide film bonded with the impregnating epoxy**, not PSA tape, so there is no viscoelastic layer in the force path.
- **Bonding: dry wind → QC → capillary impregnation with EPO-TEK 301 on the jig → 23 °C / 24 h on the jig → 65 °C / 2 h post-cure off the jig.**
  - EPO-TEK 301: 100–200 cP, pot life 1–2 h, Tg ≥ 65 °C, NASA low outgassing [DS].
  - Why: the coil can be unwound until it passes QC; wicking through 3 mm of pack takes seconds; the PETG never sees 65 °C; the result is a rigid, creep-free composite near the optical sensor.
- **Time.** About 5 min of turning at 60 rpm. The winding session with test section and QC takes about 3 h, then impregnation plus 3–4 h of slow rotation during gel, then the cure.
- **Mass: 16.0 g** coil assembly. That is **+2.2 g over the 13.8 g** in MC/SM: the 25 mm extension and 3 mm lip (§7). This goes to the plant model.

## 2. Coil build plan
| Item | Value | Why |
|---|---|---|
| Wire | AWG 37, single build, solderable PU (MW 79-C, 155 °C) | Fits the window. Solderable ends can be tinned at ~380 °C with no stripping |
| Wires in hand / order | 4, ribbon order **A C B D** (force and heater alternate) | Each force wire sits between C and D. With a balanced heater drive, C and D are at equal and opposite potential at the same turn index, so the 25 kHz capacitive injection into A and B cancels to first order. The residual mutual inductance is symmetric too |
| Turns | N = 292 target; set by the test section (245–292) | F-01 |
| Ribbon pitch | 4 × measured OD per revolution (0.498 mm at OD 0.1245) | Turns lie side by side in each layer |
| Layers / build / OD | 22 / 2.88 mm / 38.94 mm at layer pitch 1.05 × OD | §3 |
| Window budget (radial 3.00 mm) | insulation 0.040 + wire 2.88 + outer bond 0.030 [ASSUMED] | F-01: the insulation now comes out of the copper build, not the 4.0 mm gap |
| Bobbin | 6061-O, 0.305 mm, ID 32.44 / OD 33.05; length = 25 mm extension + 7.14 coil + 3 mm lip = 35.1 mm | The extension is a parameter; Phase 4 fixes it. The 3 mm lip carries the far cheek and protects the bottom edge |
| Tension | 35 gf per wire, matched within ±10 % | Elastic wire; core pressure kept low (§8) |
| Leads | 150 mm per end, all 8 out on the bracket side | All-series option for the rig |
| Impregnation | EPO-TEK 301, capillary, rotated during gel | §4 |

## 3. Jig design (summary; details in `mech/coil_winder/README.md`)
| Function | Solution | Why |
|---|---|---|
| Mandrel drive | NEMA17 direct to an Ø8 shaft in 2 × 608; 3200 µsteps/rev | Turn count is exact by steps; torque margin 9× (§9) |
| Bobbin holding | PETG arbor, 1:10 taper, slit C-ring sleeve; 3 pull + 3 push M4 screws (taper-lock) | Supports the whole thin bobbin, clamps gently (1.5 kPa is enough), collapses for removal. 0.8 mm of diameter range covers the print error and the release wrap (§10) |
| Width / cheeks | Two split rings clamped on the insulated bobbin, set with a 7.14 mm gauge; release tape on the faces | No gap for a wire to slip under. The near cheek's bore groove brings the start leads out onto the extension, never under the winding |
| Traverse | NEMA17 + T8×2 + anti-backlash nut; 0.625 µm per µstep; exact integer gearing (Bresenham) | Ribbon placement to ≪ OD; no drift over 292 turns |
| Wire guide | Comb of 5 hardened Ø1 mm pins (A C B D) + Ø3 mm lay bar, 28 mm from the lay point | Keeps the order; short free length means a small lag at reversals. Hard polished steel doesn't abrade enamel |
| Supply | Over-end payoff from stationary spools; felt-pad spring tensioners (indexed knob); ceramic or PTFE eyelets | Nothing overruns on a stop; tension doesn't depend on spool radius; felt wipes the wire |
| Hand-crank fallback | The arbor hub is a handwheel; `e` disables the drivers; optional D11 slot sensor counts hand turns | Costs nothing |
| Re-spooling | Printed payoff spools fit the sleeve: fill 4 spools from one 8 oz spool | One lot for all four wires; cheapest wire |
| Bobbin forming | Printed stepped former Ø32/31/30/29 | Over-bend for springback (§11) |

All printed parts fit the X2D bed (`exports/parts_report.txt`). Print settings are in the README.

## 4. Bonding / impregnation: options and choice
| Option | Rigidity / creep | Outgassing near the optics | Fits a PETG jig | Verdict |
|---|---|---|---|---|
| **Dry wind, then capillary impregnation with a low-viscosity RT epoxy (EPO-TEK 301)** | Thermoset, Tg ≥ 65 °C after post-cure, Shore D 85 | NASA low outgassing (E595) [DS] | RT cure on the jig; 65 °C post-cure off it | **PROPOSED**. The coil stays rewindable until QC passes |
| Wet winding (brush epoxy on each layer) | Same | Same | Yes | Fallback. It disturbs the lay, adds to the build (risky with 0.11 mm margin), can't be undone, and the pot life (1–2 h) covers the whole session only barely |
| Self-bonding wire (heat or solvent activated) | PVB/polyamide bond coats are thermoplastic: creep-prone near 50–70 °C | Solvent residues | The heat bond (≥ 150 °C) would melt the PETG; needs a metal mandrel | Rejected: no small-quantity AWG 37 stock, thermoplastic creep |
| Cyanoacrylate wicking | Brittle, hygroscopic | **Blooms on optics** | Yes | Rejected |
| Wax / varnish | Wax creeps; solvent varnish needs a bake and shrinks | Varnish outgasses | Bake no | Rejected |

Why rigidity matters:
- The coil must act as one rigid body for the coil-bracket mode ≥ 500 Hz (D-067).
- Kf changes about 3 ppm per µm of axial winding shift at the 0.05 mm set tolerance (MC §5), so the winding-to-bobbin joint must not creep.
- A silicone-PSA polyimide tape under the winding would put a viscoelastic layer of about 0.24 µm/0.42 N into the force path (≈ 0.7 ppm of span, partly creeping). Hence the epoxy-bonded film.

Alternatives to EPO-TEK 301 (~$100/lb) are acceptable if they meet all of: RT cure, ≤ 500 cP, Tg ≥ 60 °C after a ≤ 65 °C post-cure, and published low outgassing. Examples: Loctite Stycast 1266 class (values not checked here, confirm on its TDS).

## 5. Winding procedure (step by step)
### 5.1 Preparation (day 1)
1. **Wire OD.** Wind 10 turns of the 4-wire ribbon tightly on a smooth Ø6 rod and measure the length with calipers: OD = L/40, ±0.5 µm. Measure 2 m of each spool on the Fluke 287 (Ω, relative mode for the leads): R' ≈ 1.68 Ω/m. Record both.
2. **Wire spools.** Optional: fill 4 printed payoff spools with ~45 m each from the bulk spool. Set the mandrel to the payoff spool and use `w 25`, `d 0.3`, `k 1`, `n 400`. Label the spools A, B, C, D.
3. **Bobbin (rolled).**
   - Cut the 6061-O blank to 102.77 × 35.14 mm, square and deburred. File the length to make the seam gap.
   - Pre-bend both ends over the former, then roll the blank on the Ø30 step (Ø29 if it springs open more than Ø33).
   - Expand the jig sleeve (over its PTFE wrap) to **OD 32.44 ± 0.02**; check with a micrometer at 3 places.
   - Close the bobbin on it, with the seam opposite the sleeve slit, the extension end against the sleeve flange, and a butt gap ≤ 0.1 mm. Hold it with two turns of PTFE thread tape.
4. **Insulation.**
   - Abrade the bobbin OD (Scotch-Brite), wipe with IPA, and lightly abrade the polyimide film.
   - Brush a thin coat of mixed EPO-TEK 301 on the bobbin. Wrap the film (35 mm wide, full circumference + 5 mm overlap, overlap opposite the seam) and squeegee it.
   - Over-wrap with stretched PTFE thread tape. Cure 24 h at 23 °C on the jig. Remove the PTFE tape and trim the film flush with the bobbin ends.
   - The seam is now closed mechanically and open electrically (slit).
5. **Cheeks.**
   - Put polyimide tape plus a wax film on both cheek faces.
   - Clamp the far cheek on the 3 mm lip, flush with the bobbin's free end.
   - Clamp the near cheek with the 7.14 gauge between the faces, lead groove at 12 o'clock. Check the spacing with the caliper depth rod at 3 places: 7.14 ± 0.03.

### 5.2 Set-up and start leads (day 2)
1. Thread A, C, B, D from the stands → balloon eyelets → tensioners → comb slots (left to right as seen by the operator, A nearest the near cheek) → under the lay bar.
2. **Tension.** For each wire, hang the free end over a smooth rod onto a 100 g mass sitting on a scale, and turn the handwheel slowly so the wire pulls through. Set the knob so the scale drops by 35 ± 3 g. Check again after 10 minutes of running.
3. **Start leads.** Lay the four ends flat, side by side, in the near cheek's bore groove. Run them 150 mm along the extension and hold them with polyimide tape on the extension. Wrap them around the lead anchor screw on the sleeve flange and clamp.
4. Jog the traverse until wire A sits against the near-cheek face. Then `z`, `n 292`, `v 30`, `t 3`, `m 10`.

### 5.3 Winding
1. START. Watch the first layer through a loupe. If gaps appear, press `-` (pitch −0.2 %); if turns climb, press `+`. Adjust the dwell (`r`) if the reversals pile up or leave a gap.
2. After layer 1 is clean, `v 60`. Keep watching each reversal. With `L`, the firmware pauses at every layer for inspection.
3. A turn that has jumped or crossed: pause, jog back with `J -<deg>` (traverse decoupled), lift the turn with a wooden pick, and re-lay it. Never let the tension go slack.

### 5.4 Test section and mid-check (sets N, F-01)
1. **After layer 3 (automatic pause):**
   - Measure the coil diameter D3 at 3 angles, mid-width, with a micrometer (light touch).
   - Layer pitch h = (D3 − 33.130)/6. Expected values: 33.88 / 33.91 / 33.95 at layer pitch 1.00 / 1.05 / 1.10 × OD.
   - n_max = floor(2.93 / h).
   - Read the turns per layer from the status line (turns / layers).
   - **N = min(292, floor(n_max × turns per layer))**, set with `n`. If N < 270, stop and fix the lay (pitch, dwell, tension) before going on; unwinding a dry coil is allowed.
2. **After layer 10:** expected D10 = 35.62 / 35.74 / 35.87. Recompute n_max with the new h and confirm N.
3. Record N, h and both diameters. Km ∝ √N, R ∝ N; the shunt value follows N (§4 of the output).

### 5.5 Finish leads
- The firmware stops exactly at N; the motors hold.
- Keeping all four wires under tension, cut each about 200 mm from the coil. Rotate the handwheel to bring the finish point to the cheek's rim-notch angle (a fraction of a turn: record it).
- Lay the four finish leads together over the near cheek's rim at the notch. That puts their exit angle within 2 mm of the start leads (|ΔN| ≤ 0.03 turn, §15).
- Tape them to the extension next to the start leads, then tag every end: A_s, A_f, C_s, …

### 5.6 QC before impregnation (gate)
Run the tests in §7 that need no epoxy: R, insulation, turn-ratio null, hairpin null. **If any fails, unwind and rewind.** The dry coil is the last reversible state.

### 5.7 Impregnation and cure
1. Mix ≤ 5 g of EPO-TEK 301 (20:5 by weight). Keep each batch ≤ 25 g because of the exotherm [DS]. Rest it for 5 min to degas.
2. Rotate at `R 3`. Drip the epoxy onto the top of the coil with a syringe and blunt needle until the surface stays wet; capillary penetration takes about 10 s per drip (§16). Keep it off the cheek faces.
3. Wipe off the surplus with a lint-free tissue while it rotates, leaving ≤ 0.03 mm (the window budget). Keep rotating 3–4 h until gel. **Do not release the mandrel.**
4. Cure 24 h at 23 °C on the jig.
5. Remove the cheeks (unscrew the halves), push the sleeve back with the push screws, and slide the coil off.
6. Post-cure at 65 °C for 2 h **off the jig**, coil standing on its lip on a clean Al plate, in a lab or kitchen oven verified with a thermometer.

### 5.8 Final
Repeat §7 tests 1, 2, 3 and 6. Measure the OD at 3 angles × 2 heights against ≤ 39.05. Bag the coil with a desiccant.

## 6. Connections and lead dress
| Configuration | Joints | Terminals | Use |
|---|---|---|---|
| **Force** A+B series aiding | A_f–B_s | F+ = A_s, F− = B_f | Product (D-065) |
| **Heater** C+D hairpin (anti-series) | C_f–D_f | H1 = C_s, H2 = D_s | Product; driven bipolar at ≥ 25 kHz |
| All four series aiding | A_f–B_s, B_f–C_s, C_f–D_s | A_s, D_f | Rig A/B (Km 4.48 at N = 292) |
| Damping stand-in (rig) | C+D aiding through R_ext | — | 435 Ω ≈ solid-bobbin ζ 2.57; 1.3 kΩ ≈ ζ 1 (§15) |

- All joints go on a small 8-pad terminal board on the lever bracket, **not on the coil**. Then A and B can always be measured separately, and the configuration is changed with links.
- The leads run up the extension as one flat 8-wire band, bonded with a thin line of the same epoxy. None crosses the winding OD.
- Before soldering, tin the ends at about 380 °C (the polyurethane strips in the solder).
- The moving-coil flex leads become **4** (F+, F−, H1, H2) instead of the 2 in MC §8 (contradiction 4).

## 7. QC tests (Fluke 287, Keysight 33210A, Siglent SDS1204X-E, bench supply)
| # | Test | Method | Pass |
|---|---|---|---|
| 1 | R per winding | Fluke 287 Ω, relative mode for the leads; note the room temperature; correct with +3930 ppm/K | Each winding within ±1.5 % of R' (measured) × winding length (output §5: 32.9 m, 55.3 Ω nominal at 20 °C). A vs B vs C vs D within ±1.5 % (same lot) |
| 2 | Insulation | Fluke 287 nS range, each pair of windings (6) and each winding to the bobbin (4). Then 30 V from the bench supply through 1 MΩ: the DMM across the 1 MΩ must read ≈ 0 | > 1 GΩ (< 1 nS); no measurable leakage at 30 V. Repeat after cure and after removal |
| 3 | Turn-ratio null | 33210A on A: 10 Vpp, 10 kHz. Join B_f–C_f and scope B_s with C_s grounded (1× probe, averaging 16). Repeat C–D and B–D, then drive B and check A–C | Open-circuit V ≈ 9.3 Vpp; 1 turn = 32 mVpp (0.34 %). Residual < 7 mVpp (< 0.2 turn). A missing or extra turn, or a shorted turn, reads ≈ 1 turn |
| 4 | Hairpin cancellation | Join C_f–D_f, drive C_s–D_s at 25 kHz, 10 Vpp. Scope A open. Reference: drive C alone | V_A(hairpin)/V_A(C alone) < −40 dB; expected about −80 dB from |ΔN| ≤ 0.03 turn. Capacitive feed-through appears as a component in quadrature; note it |
| 5 | Interwinding capacitance | Fluke 287 nF range, A–C, A–D, A–B | Record. Estimate 1.6–4.9 nF for ribbon neighbours. Feeds the heater-coupling check |
| 6 | Inductance | 33210A through 100 Ω into one winding; scope across both. L = Im(Z)/ω at 1 and 10 kHz. Or resonate with 100 nF | Air 4.2 mH ± 10 % (f0 ≈ 7.8 kHz with 100 nF). In the pot ~6.7 mH (estimate) |
| 7 | OD | Micrometer at 3 angles × 2 heights | ≤ 39.05 mm |

The DMM ranges are from the Fluke 287 as commonly specified (nS range, nF range); confirm on its manual.

## 8. Risks and rig checks
| Risk | Mitigation / check |
|---|---|
| OD margin only 0.11 mm at 22 layers with N = 292 | Test-section rule (§5.4); N drops to 290 at layer pitch 1.10 × OD and to 276 at 1.15 × OD |
| Inner layers relax under the outer ones (the model drives 3–4 inner layers' tension below zero) | Normal for thick coils on a compliant core. Impregnate the same day; don't knock the coil; tension steady, not high |
| Bobbin stress (38 MPa after removal against 55 MPa for 6061-O) | Use 6061-O, not 1100-O (34 MPa). Stay ≤ 35 gf. Never remove before cure |
| Bobbin over the 2.7 mm sleeve slit (51 MPa against 55) | PTFE wrap bridges the slit; seam placed 180° from the slit; tension ≤ 35 gf |
| PETG creep or softening | All curing on the jig is at RT; the post-cure is off the jig |
| Wire abrasion | Contact surfaces are only felt, ceramic/PTFE and hardened polished pins. Insulation test before impregnation |
| Uno reset mid-coil | CRC checkpoint at every layer and pause; `c` restores it |
| Slit vs solid bobbin (open) | Rolled bobbin = slit. On the rig, emulate eddy damping with C+D aiding through a resistor (§6); a seamless tube is UNRESOLVED |

Rig checks, added to MC §11 and SM §15:
- R, L and the turn null in the pot.
- Hairpin residual force and coupling at 25 kHz, with the measured capacitance.
- Coil OD against the top-plate ID (feeler gauge at 4 points).
- Damping with and without the C+D shunt.
- Coil-bracket mode with the real 16 g coil.

## 9. Contradictions with existing documents (none resolved here)
1. **Coil mass.** MC §4 / SM (M_COIL) use 13.8 g, with a bobbin only 1 mm longer than the coil. With the 25 mm extension and 3 mm lip, the coil assembly is **16.0 g (+2.2 g)**. The plant model, the counterweight and the bracket mode need updating.
2. **Wire diameter.** SM §2 used the exact-AWG 0.1131 mm; NEMA nominal is 0.1143 mm. R per winding is 55.3 Ω, not 56.8 (−2.6 %), and the fill is 0.56, not 0.55.
3. **Window budget (F-01).** MC §4's 4.0 mm gap stack has no insulation or bond coat. They now come out of the 3.0 mm copper build (0.07 mm), so the gap stack is unchanged.
4. **Flex leads.** MC §8 assumes 2 flexible leads across the fulcrum. The 4-wire coil needs 4 (F+, F−, H1, H2), which roughly doubles the lead stiffness term (~0.05 % of K_tot).
5. **Bobbin type.** MC §9 offers "thin-wall Al tube or rolled sheet". No tube is stocked, so the rolled (slit) bobbin is the realistic path. A solid bobbin would need a seamless tube (UNRESOLVED). SM's slit/solid A/B test still works electrically (§6).
6. **Hairpin imbalance.** SM §8 assumes about 1 % of a turn. The lead geometry gives ≤ 2.8 % (still AC only, 58 ppm FS rms at 25 kHz).
7. **Fixed turn count.** SM fixes 292 turns. N is now a build parameter (245–292), with Km, P0 and the shunt following (§4 output). The shunt part choice (OI-05) waits for the wound coil.
8. **Bobbin lip.** The 3 mm lip below the coil is new geometry. It sits beside the pole/magnet with the same 0.345 mm radial clearance; MC's eddy model used +1 mm.

## 10. Sources
- MWS copper magnet-wire data (NEMA MW 1000-2020 dimensions, R') · Elektrisola EnCuWire NEMA/metric datasheet (cross-check, winding tension 100 g, elongation 32 %).
- Remington Industries 37 AWG page (37SNSP, MW 79-C, natural only); Zoro listing 37SNSP.5 $25.59.
- EPO-TEK 301 TDS Rev XIV (Aug 2024); TestEquity 301-1LB listing.
- McMaster-Carr aluminium rolls (6061-O 0.012 in); K&S / Online Metals 0.014 in-wall tube listings (≤ 5/8 in OD).

URLs are in the proposed `docs/datasheets.md` rows (final report). No PDFs are committed.
