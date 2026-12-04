# Gate B: end of Phase 2 (architecture)

Rev 0 · 2026-12-04 · Decisions D-038..D-082 are in `docs/02_DECISIONS.md`. This page is the one-screen summary for the gate.

## Where Phase 2 landed

| Area | Result | Doc |
|---|---|---|
| Controller | STM32G491VET6 (LQFP100), 11 spare pins; 4 boards with B3 kept separate | CONTROLLER_IO, SYSTEM_ARCHITECTURE, PACKAGING_STUDY |
| EMFC cell | Single-lever Roberval at r = 15, purchased 1095 shim blades, light hinge set; corner adjusters with a guide-twist y adjuster | EMFC_MECHANICS, ERROR_BUDGET, research/PHASE2_REVIEW |
| Magnet and coil | Fixed SmCo pot with a moving coil. Km 2.7–3.1 (needs 1.6). Coil wound 4 × AWG 37 in hand, N set from a test section | MAGNET_COIL, COIL_WINDING |
| Loop and measurand | Digital loop at 10 kHz (25 Hz crossover, phase margin 46°). ADS1263 across a Z201 foil shunt. Constant coil power from a built-in heater winding | SERVO_MEASURAND |
| Error budget | Repeatability 0.31 mg at 500 g; linearity ≤ 0.87 mg with a 9-point adjust; span 0.94 mg at 520 g in use (k = 2); zero 0.46 mg per 60 s; dosing 3σ 0.93 mg at 10 g. **OI-02 is closed on paper with a standard magnet** | ERROR_BUDGET, research/ENV_INPUTS |
| Power | IRM margins 45 % / 86 %. Fuses and eFuses set. B4 fed by a 6 V buck | POWER_BUDGET |
| Display | CPU bit-bang, 27–61 ms per full frame; 17 % RAM free; WR/RS re-pinned | DISPLAY_TIMING |
| Packaging | Fits 450 × 350 mm; 1.6 % of the heat reaches the cell; the A&D FX-i fits in the same bay | PACKAGING_STUDY |
| Sourcing | MCU scarce (17 at JLC). Exact SmCo sizes unstocked, so the rig uses Ø30 × 10. VSMP shunt is end-of-life, replaced by the Z201 | research/GATE_B_SOURCING |
| Coil jig | Printable jig plus Uno firmware, ~$370 including coil materials | COIL_WINDING, mech/coil_winder |

**Open risks carried into Phase 3 (all rig measurements):**
- optical-null drift (OI-31);
- floor and walking vibration (OI-32);
- ADC INL shape (OI-34);
- α(T) curvature and sensor lag (OI-02);
- coil fill (OI-35);
- adjuster lock-in (OI-25);
- static charge (OI-39);
- tilt (OI-43).

## Decisions for the user (≤ 5)

1. **Approve the Phase 2 baseline** (D-038..D-082 as PROPOSED → CONFIRMED for Phase 3/4), including these CLAUDE.md invariant updates:
   - MCU STM32G491VET6 (LQFP100);
   - the EMFC loop is digital (D-063);
   - Config E measurand: ADS1263 across a ~100–150 Ω Z201 foil shunt, read as typical 0.2 ppm/K;
   - B3 stays separate;
   - a 30–60 ms UI pause on full-screen changes is acceptable.
2. **Calibration policy (OI-37, OI-38):**
   - enable internal span auto-adjust as an explicit firmware policy, with bounds, an audit log and in-situ learning of the temperature model. Today `CALIBRATION.md` says "verification only";
   - keep MET-06 as written, met once the model has ≥ 10 K of history (a +10 K soak at commissioning).

   *Recommended: yes to both.*
3. **Coil on mains loss (OI-40):**
   - (a) a power-fail signal plus a 6.8 mF hold-up capacitor, so the soft-off still runs;
   - or (b) very soft stops (≤ 180–890 N/m), which conflict with the receptor stops.

   *Recommended: (a).*
4. **Enclosure (OI-45):**
   - 12 panels exceed the X2D bed: split prints with lap joints, or SendCutSend aluminium sheet?
   - May cords and plugs sit outside 450 × 350, and is a 343 mm height OK?
5. **Phase 3 kickoff purchases:**
   - reserve 4 × STM32G491VET6 at JLC (~$30);
   - 2 × Ø30 × 10 SmCo for the rig ($36; seller's grade first);
   - jig and coil materials (~$370, of which EPO-TEK 301 is ~$100/lb);
   - a SendCutSend quote for the pot plates (needs your upload).

## Information wanted (not decisions)

- The display shield: current into its 5 V and 3.3 V pins, whether it has a 3.3 V regulator, whether the 245's DIR follows RD, and the touch variant (OI-21).
- Garage: attached or detached, slab thickness, and whether you stay at the bench during a dose (OI-43).
- Whether a corona ionizer near the powder is acceptable (static control).
