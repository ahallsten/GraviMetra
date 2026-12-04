# Phase 2 EMFC analyses: independent technical review (red team)

Rev 0 · 2026-12-04 · Reviewer: Claude (independent agent) · Status of every finding: **PROPOSED** until the lead or the user accepts it.

**Summary:** 1 BLOCKER, 5 MAJOR, 6 MINOR, 4 NIT.
- The architecture holds: Km, r = 15, the digital loop, the margins and the settling times all re-check.
- The faults are in four places:
  - the coil build;
  - the y corner-load mechanism;
  - the crash/stop requirement;
  - two unbudgeted error terms on the critical path: the reluctance force for MET-04, and α curvature for MET-06.

Scope: `EMFC_MECHANICS.md` + `emfc_mechanics.py`, `MAGNET_COIL.md` + `magnet_coil.py`, `SERVO_MEASURAND.md` + `servo_measurand.py`, D-050..D-070, `01_REQUIREMENTS.md`, `03_OPEN_ITEMS.md`.
Independent checks: `analysis/phase2_review_checks.py` → `analysis/phase2_review_checks.out.txt` (§ numbers below refer to that output).

Severity: **BLOCKER** = hardware built on it fails / a requirement is broken outright · **MAJOR** = a number or mechanism that changes a decision or a requirement verdict · **MINOR** = wrong or unsupported number with limited impact · **NIT** = wording, labels, stale text.

## Findings

### F-01 · BLOCKER · The 4 × 292-turn AWG 37 coil does not fit the 3.0 × 7.14 mm window as a hand-wound random coil

**What's wrong.** D-065/D-070 fix the coil at 4 × 292 = 1168 turns of AWG 37 in a 3.0 mm (radial) × 7.14 mm window, on a 0.3 mm Al bobbin, with 0.35 mm running clearance on each side (`MAGNET_COIL.md:59`, `SERVO_MEASURAND.md:59`, `servo_measurand.py:396`). The turn count comes from an ASSUMED copper fill of 0.55 (`magnet_coil.py:83`, "random hand winding"). That fill is above what a random, 4-in-hand, hand-wound coil of AWG 37 can reach.

**Evidence.**
- Copper the spec needs: 1168 × π/4 × d². The script uses the AWG formula, d = 0.1131 mm, so fill = 0.548. With the NEMA MW 1000 nominal bare diameter, d = 0.1143 mm, it is **0.560**.
- Insulated OD of AWG 37, from NEMA MW 1000-2020-derived tables (MWS Wire copper magnet-wire data; Elektrisola NEMA/metric sheet): single build 0.126–0.127 mm nominal (0.132 max); heavy build 0.138–0.140 mm nominal (0.145 max). The copper-to-wire area ratio (d/OD)² is 0.82 for single build and 0.68 for heavy build.
- Achievable copper fill = packing × (d/OD)². Packing is 0.907 for perfect orthocyclic, 0.785 for perfect square layers, ~0.70 for good machine layer winding and ~0.60 for random hand winding.

| Wire | Packing | Copper fill | Radial build for 1168 turns at 7.14 mm | Excess over 3.0 mm |
|---|---|---|---|---|
| Single build, nominal OD | perfect square | 0.64 | 2.62 mm | −0.38 |
| Single build, nominal OD | random | 0.49 | **3.43 mm** | **+0.43** |
| Heavy build, nominal OD | perfect square | 0.535 | 3.14 mm | +0.14 |
| Heavy build, nominal OD | random | 0.41 | **4.11 mm** | **+1.11** |

- Heavy build doesn't fit even with perfect square layering. A random hand-wound single-build coil overruns by ~0.4 mm. That is more than the 0.35 mm outer running clearance, so the coil rubs the top plate.
- No insulation between the winding and the conductive Al bobbin is budgeted in the gap stack (`MAGNET_COIL.md:59`: 0.35 + 0.30 + 3.0 + 0.35). A polyimide layer (~0.05–0.07 mm) and an outer bond coat take another ~2–4 % of the build.

**Impact.**
- D-070's "exact 292-turn count" and D-065's numbers can't be built as specified. The winding jig (`mech/coil_winder/`, D-070) and the wire purchase would be designed around a coil that doesn't fit.
- Km is **not** at risk: Km ∝ √fill, so the decision Km ≫ 1.6 and r = 15 survive.
- To keep a 3.0 mm build at a realistic fill of 0.41–0.49, the count drops to ~214–255 turns per wire. Then:
  - Km(A+B) 2.70–2.95 instead of 3.13; Kf 24–29 N/A;
  - I_FS 11.9–14.2 mA and I_max 14.3–17.1 mA;
  - P0 ≈ 20–24 mW with Recoma 28 and 38–46 mW with TC16 min Br, instead of 18/35.
- The 150 Ω shunt then no longer fits the 5 V compliance at I_max: 17.1 mA × 150 Ω = 2.56 V, plus 1.39 V across the coil, plus the 1.0 V node = 4.95 V. The shunt value (OI-05) and the driver headroom (D-066) follow the turn count.

**Fix.**
1. Specify **single-build** AWG 37, polyurethane solderable (MW 79-C class).
2. Wind a short 4-in-hand test section on the jig, measure the achieved fill, and set N from it. Expect ~240–255 turns per wire.
3. Budget bobbin insulation and an outer bond in the 4.0 mm gap. Alternatively, open the gap to ~4.4 mm: −4 % Km, from the sweep's 4.5 mm rows.
4. Make the turn count calibration-agnostic: Kf, R and Km are measured anyway.
5. Re-derive the shunt value and P0 from the final N.
6. OI-35 already lists "radial build vs the 3.0 mm window" as a rig check. This finding says it fails on paper, so fix it before the jig is designed.

### F-02 · MAJOR · The y corner-load mechanism is wrong, so the y adjuster adjusts the wrong thing

**What's wrong.** `EMFC_MECHANICS.md:78` (§4 item 3), `emfc_mechanics.py:15-17, 177-194, 259` and D-053 all rest on one model. The guide carries the roll moment by S-bending of the lateral blade pairs (K_roll = 2·k_S·(w/2)² = 1093 N·m/rad). A blade-stiffness asymmetry y* then turns that moment into a vertical force at the coupling, ΔW/W = 2·e_y·Δy/w². That model gives:
- Δy ≤ 0.41 µm for MET-09;
- a "y adjuster = coupling lateral position, ±5 mm range";
- guide blades kept at 0.075–0.10 mm "for roll".

Two things are wrong with it:
- The links are pitch-free pin-pin members, so a hinge cannot pass a net vertical force to the coupling. It only passes one through the guide's tiny pitch stiffness.
- The roll moment does not go through S-bending at all. It is carried as a lateral (y) force couple between the upper and lower links. That path is set by the blades' in-plane and axial stiffness, and it is ~50× stiffer.

The real y mechanism is **guide twist**, the y analogue of Δh. When the upper link's hinge axes are rolled by ρ = δ/w relative to the lower link's, the receptor rolls as it moves vertically. That gives **ΔW/W = e_y·δ/(w·h_g)**.

**Evidence** (`phase2_review_checks.out.txt` §3c). 3-D Timoshenko frame model of the guide: rigid links and receptor, 8 guide blades, the two-blade coupling, the servo-held lever as ground.

| Case (175 g, e = 25 mm) | Frame model | Doc formula |
|---|---|---|
| x, Δh = 10 µm | +60.6 ppm | 59.5 ppm (doc x model **confirmed**) |
| y, blade t ±5 % between the +y and −y blades (y* ≈ 4.5 mm) | **−0.37 ppm** | 62 000 ppm |
| y, twist δ = 10 µm across w | **+68.1 ppm** | e·δ/(w·h) = 69.4 ppm |
| Roll stiffness | **55 900 N·m/rad** | 1093 N·m/rad |

**Impact.**
- D-053's y adjuster (coupling lateral position) has no effect on the real error. MET-09 needs a **twist adjuster with ≤ 0.84 µm resolution**, the same class as the x one.
- The dosing case that D-055 makes the Gate C rig exit also needs a twist within ≤ 22 µm (0.3 mg at 10 g, e = 5 mm). Cut tolerance alone can leave δ of order 0.1–0.25 mm, which is 1.4–3.5 mg at 10 g and e = 5 mm. `EMFC_MECHANICS.md:63` lists only the x coarse adjust (≤ 25 µm).
- The roll at 520 g × 25 mm is 2.3 µrad, not 0.12–0.28 mrad. So the guide blades don't need to be thick for roll. Going from 0.10 to 0.05 mm cuts the guide's share of K_tot about 8×, which is a free improvement in the zero error per 100 nm of null drift (§2b of the mechanics output). The buckling margin stays above 300×.

**Fix.**
1. Replace item 3 in `EMFC_MECHANICS.md` §4 and the D-053 "y corner" adjuster with a twist adjuster: tilt one hinge clamp in roll, or raise one blade of a pair through the same 50:1 reducer. Resolution ≤ 0.8 µm; range ≥ ±0.3 mm to cover cut tolerance.
2. Add twist ≤ 22 µm to the Gate C dosing exit, next to x ≤ 25 µm.
3. Revisit the guide blade thickness (0.05 mm) in the error budget.
4. Drop the "±5 mm y range" and the y* discussion.

### F-03 · MAJOR · Mains loss is a hard coil cut, and the stop-stiffness formula drops the static load

**What's wrong.**
1. D-070 and D-067 rely on a ~0.5 s RC soft-off "on SAFE (… brown-out)". But a mains loss or unplugging collapses the 5 V analog rail within the PSU hold-up time: 8 ms for the IRM-20 and 12 ms for the IRM-30 at 115 Vac full load [DS]. The ramp can't complete, so switching the unit off with a load on the pan is a **hard cut**. It is the most common fault, and it isn't analysed.
2. The stop requirement k ≤ (F_allow/v)²/m (`servo_measurand.py:588`, `SERVO_MEASURAND.md:140`, D-067) treats the peak as v·√(km). It leaves out the 0.53 kg-equivalent static load that stays on the stop once the coil is off, and the dynamic factor on that load.

**Evidence** (§9). Own ODE, lever at the coil radius, static load kept on the stop.

| Case | Arrival at the coil | Peak on the stiff stop | Doc |
|---|---|---|---|
| Freeze + 10 g, hard cut | 61.2 mm/s | 8.8 kg-eq | 58.7 mm/s, 8.5 (checked) |
| Freeze + 10 g, 0.5 s soft-off | 15.2 mm/s | 2.15 kg-eq | 14.7 mm/s, 2.1 (checked) |
| **Mains loss at 520 g (from null)** | **72.3 mm/s** | **10.4 kg-eq** | not analysed |

- With the doc's hard-cut stop (2083 N/m) the peak is **1.24–1.48 kg-eq** for ζ 0.3–0.1, not ≤ 1.
- The doc's soft-off value (33 kN/m) does pass: 0.87–0.95 kg-eq.
- Corrected requirement for a mains-loss hard cut: **k_stop ≤ 180 / 670 / 890 N/m** at ζ 0.1 / 0.3 / 0.5.
- At those stiffnesses the static load alone compresses the stop by ~0.4–1.9 mm at the coil. That runs into the receptor stops, set "20 µm beyond" the lever stops, which is 0.3 mm at the coil.
- The soft-off helps only as τ^(−1/3): 31 / 15 / 10 mm/s for τ = 0.05 / 0.5 / 5 s. The ~2.6 N/m lever reaches its stop after ~1 mN of imbalance.

**Impact.** MET-11, and D-067's stop spec, fail on every power-off with a load on the pan. D-070 (CONFIRMED by the user) is sound for watchdog and E-stop events, but not for brown-out from mains loss.

**Fix.** Choose one:
- (a) Give the coil driver and SAFE ramp ≥ 0.6 s of hold-up: ~20–40 mW × 0.6 s ≈ 25 mJ, i.e. a few mF on a dedicated LDO input.
- (b) Size soft (≤ ~0.7 kN/m) well-damped stops, and coordinate them with the receptor stops.

Also correct the formula to the static-plus-dynamic form and re-derive D-067's numbers.

### F-04 · MAJOR · MET-04's dominant term is the reluctance force, not the ADC INL, and the stated fallback does not touch it

**What's wrong.** `SERVO_MEASURAND.md:34` and D-064 name ADC INL as "the open risk" for MET-04, at 9.6 / 38 ppm of span. They name the PWM-DAC duty measurand (M3) as the fallback. But `MAGNET_COIL.md:79,157` already found a reluctance force ½I²·dL/dz of 144 ppm of FS that grows with load², and the servo study keeps linear current drive.

**Evidence** (§11). A+B winding: N = 584, I_FS = 10.42 mA, dL/dz = −0.923 H/m, which gives −50 µN = 144 ppm FS (checked). A pure quadratic has an end-point bow of ¼ of that: **36 ppm FS = 18.7 mg at 260 g**. That is 9× the whole ±2 mg MET-04 tolerance. Even at 30 % of the inductance estimate it is 5.6 mg.
- The ADC INL, converted honestly to the 0–FS sub-range (§6), is ~1 ppm typ for a bow-shaped INL and ~3 ppm for an S-shaped one. The 9.6 ppm is an upper bound.
- Constant power doesn't change the reluctance term, because the heater hairpin has zero net turns.
- M3 only linearises the measurand, not the force. Only the rejected ±I0 PWM (M2) removes this term.

**Impact.**
- MET-04 depends entirely on the ≥ 3-point linearity adjustment (OI-34), whatever ADC or measurand is used. The M3 "fallback" is not a MET-04 fallback.
- The quadratic coefficient must stay stable to ~2.7 % (≤ 0.5 mg residual) against null height, coil position and steel temperature. That is a new error-budget line.

**Fix.**
1. Carry the reluctance term into the error budget as the main MET-04 item.
2. Rig-measure dL/dz (LCR meter at 3 coil heights) and its temperature dependence.
3. Re-word D-064's fallback.
4. Specify the CAL-03 linearity adjustment to fit the quadratic: 4–5 points, not 3.

### F-05 · MAJOR · In-situ α learning assumes α is constant over 15–30 °C; nothing supports that

**What's wrong.** D-062 and `MAGNET_COIL.md:185` claim α of the finished cell to 0.14 % from two check-mass adjustments 5 K apart, "better than the 0.6 % needed". The only vendor value is a **20–150 °C secant** (Recoma 28, −0.035 %/K). The local tangent at 15–30 °C and its curvature are unknown, and that is not labelled ASSUMED.

**Evidence** (§10).
- With auto-adjust every 0.5 K (MET-07), the error between adjusts is |α_true(T) − α_learned| × 0.5 K. To stay within 0.6 % (2 ppm/K) across ±7.5 K from where α was learned, the curvature must satisfy |dα/dT| ≤ **0.27 ppm/K²**.
- At an illustrative 2 ppm/K² (a 10 % change of α over ~15 K), the error is 7.5 ppm, or 3.9 mg at 520 g, per 0.5 K interval. The MET-06 budget per interval is ~1 ppm.
- The 0.14 % figure itself is fine for repeatability. It is even slightly pessimistic, because the check-mass value u_cm cancels in a difference (0.13 %).

**Impact.** OI-02 is the top risk, and D-062's choice of an off-the-shelf Sm2Co17 over a TC grade rests on this number. A TC grade (+4 ppm/K net) is ~80× less sensitive to curvature.

**Fix.**
1. Label constant α as ASSUMED.
2. Plan α(T) as a learned table (or quadratic) over the seasonal range, with enough adjust points per 2–3 K band.
3. Ask the vendor for the Br(T) curve, or measure it on the rig in a 15–30 °C sweep.
4. Keep the TC grade (OI-27) alive until that data exists.

### F-06 · MAJOR · The sensor-lag figure leaves out bond lines and assumes a heat path; the TMP117 is at the needed resolution

**What's wrong.** `MAGNET_COIL.md:19,111,117` gives 19 s and 3.5 ppm at 2 K/h as the limit after compensation. That uses the slowest-mode time constant of a bare magnet heated through one face.

**Evidence** (§10):
- Mean-temperature lag, one face heated: 15.6 s.
- Heat entering through both faces: 3.9 s.
- One face plus one 50 µm epoxy bond (0.32 K/W into 29 J/K): **24.8 s → 4.6 ppm**.

If heat enters from the top (air, the coil's constant 18–35 mW) rather than through the base, the base sensor can **lead** the magnet instead of lag it. One base sensor can't tell which. The TMP117's LSB is 7.8 mK, with ±2 LSB cycling hysteresis [DS], against the ~6 mK tracking the doc needs.

**Impact.** OI-02 / MET-06 sits at 0.7–4.6 ppm on this term alone. Its sign depends on the mounting.

**Fix.**
- Put the TMP117 in a pocket in the pole piece or wall ring at magnet mid-height, not on the base.
- Budget the bond lines.
- Measure the lag on the rig with a step in ambient (already in MAGNET_COIL §11).

### F-07 · MINOR · The "no in-flight correction" finding hides an equal-size filter-lag correction and a non-monotonic stop transient

`SERVO_MEASURAND.md:132`, D-068. The raw-force claim is correct (§8: raw lag 0.000 mg in steady flow, by momentum flux). But:
- **The filtered reading lags.** With the dispensing filter it lags the released mass by flow × 0.102 s: 80.5 mg for the coarse stage (the in-flight mass is 71 mg), 4.0 mg for the medium stage and 0.26 mg for the fine stage.
- **The raw reading overshoots after a stop.** It over-reads by the in-flight mass (+71 mg coarse) for t_f = 90 ms, then drops. After filtering, the peak is +26.6 mg above the final value, and the reading is back within 0.5 mg after 0.30 s.

A "stop when the reading ≥ target" rule therefore sees a lag going in and an overshoot coming out. **Fix:** state both in D-068, and give the planner the filter group delay (0.102 s) as the latency term.

### F-08 · MINOR · The ADC INL is converted to ppm of span as if the whole-FSR INL sat inside the 31 % sub-range

`servo_measurand.py:660-665`, `SERVO_MEASURAND.md:34,172`. The span runs 0–1.56 V of a ±2.5 V FSR. A smooth INL of 3 ppm FSR (15 µV) deviates from the 0–FS chord by 0.9 ppm of span if it is bow-shaped, or 2.3 ppm if it is S-shaped (§6). The doc's figure is 9.6 ppm typ. The max (12 ppm FSR) gives ~3.6–9 ppm. The conclusion "linearity adjustment needed" stands because of F-04, but the risk ranking inverts. **Fix:** quote both numbers, and get the shape from Fig. 7-21 or the rig (OI-34).

### F-09 · MINOR · Electronics span tempco mixes typ and max

`SERVO_MEASURAND.md:172`, `servo_measurand.py:666-668`. The quoted 2.5 ppm/K is the ADC typ (0.5) plus the reference max (2) plus the shunt typ (0.05). All-max is **6.2 ppm/K**.
- The in-situ learning of "magnet α and electronics α" (`SERVO_MEASURAND.md:225`) is collinear in a garage, because both temperatures follow ambient. The two coefficients can't be separated, only their sum. Their prediction breaks during warm-up, when the board heats faster than the pot.
- The LS8 package figures (30 ppm hysteresis, 20 ppm/kHr) are used, but the package isn't specified. MS8 is 60 ppm/kHr.

**Fix:** state typ and max; specify LTC6655**LS8**; learn one combined coefficient per temperature pair, or force decorrelation (for example, a B4 heater during characterization).

### F-10 · MINOR · 25 kHz heater drive couples into the force winding

Not analysed (`SERVO_MEASURAND.md:183-185`).
- Four wires in hand put ~33 m of each heater wire alongside force wires. At ~100–200 pF/m, that is **nF-level** heater-to-force capacitance (reviewer estimate).
- A 3-level H-bridge moves the heater's common-mode potential by V/2 on every entry to and exit from the zero state: ~25 nC per edge, mA-level spikes into the ppm current loop and shunt.
- DC cancels, but op-amp rectification at ppm level is a known failure mode.

**Fix:** use a CM-quiet drive (2-level ±V with amplitude control, or an LC-filtered sine), and make it an explicit OI-35 rig test.

### F-11 · MINOR · Counterweight option U zero drift is 3.5–4.2 mg/K, not "~0"

`EMFC_MECHANICS.md:112`, `emfc_mechanics.py:363`, D-051. The +2 % FS trim (10.4 g) rides on the coil, so the zero drift is 10.4 g × α = **3.5 mg/K** at 336 ppm/K (4.2 mg/K at 400 ppm/K), §13. That is 0.12 mg per 60 s at 2 K/h, so MET-08 and the decision for U both hold (B is 104 mg/K). **Fix:** correct the wording; carry 3.5 mg/K into the zero-drift budget.

### F-12 · MINOR · The loop is conditionally stable; the margins table hides it

The phase stays below −180° from 1.07 Hz to 4.27 Hz with |L| ≫ 1 (§4). The gain may drop by only **22 dB** (at 4.27 Hz) before instability; slit bobbin, empty and full alike. The doc's table lists only the upper GM (14.7 dB). The doc's saturation cases (acquisition, 520 g drop) did recover in simulation. Saturation or a large Kf/sensor-slope error at commissioning shrinks this margin. **Fix:** report the lower margin; make the ACQUIRE mode's ramp-limited setpoint a requirement; check describing-function behaviour on the rig.

### NITs
- **N-1.** `MAGNET_COIL.md:77` / `magnet_coil.py:518-523`: the Kf(x) curvature comes from a ±0.05 mm finite difference (−0.088 /mm²) that is in interpolation noise. The doc's own ±0.2/±0.45 mm points give −0.061 /mm², so the null-drift term is 0.29 ppm, not 0.41. Harmless.
- **N-2.** Stale numbers after D-065:
  - `00_STATE.md:22` says "Km 4.4 … 6 mW at FS";
  - `EMFC_MECHANICS.md:145` says "Kf 5 N/A, 68 mA";
  - `MAGNET_COIL.md:9-12` headlines 6 mW.
  
  The operating point is now Km 3.13 and P0 18/35 mW (20–24/38–47 mW after F-01). D-058's 80/20 split is superseded by D-065's 50/50 split without saying so (CLAUDE.md: show contradictions).
- **N-3.** `servo_measurand.py:106` uses the AWG formula diameter (0.1131 mm). NEMA nominal is 0.1143 mm, so R is 2 % low and Km 1 % high. Harmless, but cite NEMA.
- **N-4.** ADS1263 ADC1 with the PGA bypassed has up to 150 nA input current [DS EC table]: up to ~100 ppm of linear loading on 150 Ω, calibrated but with an unknown tempco. The PGA at gain 1 fits the 0.69–2.87 V absolute input. State the PGA mode.

## Checks that came out correct

- K = √(EIP)·coth(kL) for a tensioned blade: own chain model agrees to 0.01–0.03 % (§3).
- K_tot 59.0/66.1 mN·m/rad, J 13 407/13 927 g·cm², f_n 1.06/1.10 Hz, M_tot 59.6 g, 2-DOF modes 1.07 Hz and 915 Hz (§3).
- Zero error per 100 nm of null drift 0.42 mg; SendCutSend 1075 ~350× too stiff (from the same formulae).
- x corner model ΔW/W = e·Δh/(L·h): frame model 60.6 ppm vs formula 59.5 ppm at Δh = 10 µm, so Δh ≤ 0.96 µm (§3c).
- Lever first bending mode ~1.3 kHz, coil and vane in phase (nearly collocated) (§3d).
- Overload factor 60 at 1 kg; check mass span u 1.75 ppm (0.91 mg at Max).
- Km(A+B) 3.13–3.16, all-series 4.42–4.47, Kf 33.3 N/A, I_FS 10.4 mA, P0 18/34–35 mW, heater 1.41–1.43 V (§2). The arithmetic is right; the fill is the problem (F-01).
- Kp 335 N/m; f_c 25.0 Hz; PM 46.1° (empty, slit), 46.2° (full), 58.9° (solid); upper GM 14.7 dB; |S|max 1.51; bracket mode −44.2 dB; analog-vs-digital delay cost 1.3°. Closed loop stable with a Padé-6 delay (§4).
- Settling times reproduced exactly by an independent FFT/exact-delay method: 0.53/0.59/0.84/1.14/1.57/1.36 s. Latencies 0.10 s and 0.495 s, ENBWs (§5, §7).
- For MET-05, the 520 g settling time (0.2 s hand ramp, from landing) is **1.34 s** with the settling profile. Still inside the 1.5 s goal, with less margin than the 10 g case suggests.
- Loop ramp lag 0.46 ms (negligible); ADS noise 0.10 µV/√Hz, white down to the 2.5 SPS bandwidth, = 0.034 mg/√Hz (§6).
- ADC1 INL 3/12 ppm FSR, gain drift 0.5/4 ppm/K, ADC2 noise 7.34/0.28 µV (10 SPS); LTC6655B 2 ppm/K, 0.25 ppm p-p, LS8 30 ppm hysteresis / 20 ppm/kHr: all match SBAS661C and the LTC6655 sheet.
- Steady falling stream: raw reading = mass released (momentum flux q·v = in-flight weight), §8.
- Crash arrival speeds and stiff-stop peaks for the doc's two cases (§9).
- Magnet τ = 4h²/(π²a) = 19.0 s and the 3.5 ppm arithmetic; in-situ α repeatability 0.13 % (doc 0.14 %) (§10).
- Reluctance force 144 ppm FS; coil dipole 2.39 ppm FS torque, an unshielded upper bound (§11, §12).
- Shunt PCR 0.47 ppm; driver swing 0.45–4.29 V; slew 0.56 ms; coil-resistance resolution 1.6/3.0 mK.
- r = 15 vs 20 with today's coil: P0 17.7 vs 9.9 mW, and zero error 0.42 vs 0.33 mg. Both favour r = 20 if the lever fits. Leave it to the error budget, as the docs say.

## Not checked

- The FV magnetostatic solver itself (Km, B_gap, L, dL/dz). Only arithmetic downstream of its outputs was checked; dL/dz (frozen secant μ) is the least certain input to F-04.
- Eddy damping ζ 2.6, the stray-field values, and the electromagnet and trim-winding alternatives.
- Nonlinear features of the time-domain sim: sigma-delta residue (0.009 mg), acquisition, coarse/fine handover. The linear reproduction matches the doc's linear-regime numbers.
- Floor-vibration SD (0.17 mg at 500 g). It depends on an ASSUMED spectrum. The "quiet slab" 5–50 Hz level (1e-4 m/s²/√Hz) corresponds to ~3 µm/s per 1/3 octave (VC-E class). The "10×" case is therefore not a pessimistic garage bound. OI-32 must settle it.
- Thermal values (R_pot, gap conduction), the PWM-DAC (M3) bow formula, the pin budget, and SmCo vendor data (no curvature data found; see F-05).
