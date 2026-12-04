# Environment inputs for the EMFC error budget (Phase 2 research)

**Status:** PROPOSED inputs for `docs/phase2/ERROR_BUDGET.md` (replaces its ASSUMED environment where a source exists). Calculations: `analysis/env_inputs.py` → `analysis/env_inputs.out.txt` (§ numbers below = output sections). Vibration uses the servo study's coupling unchanged (imported `servo_measurand.py`; reproduces its 0.172 / 1.695 mg, PASS).

## 1. Bottom line

- **Vibration: the readout window decides, not the floor level above 5 Hz.** With sinc³ × 0.33 s, 91 % of the 500 g SD comes from < 2 Hz; with 0.9 s, 96 % comes from < 0.5 Hz (microseism band). VC/FTA floor levels (defined 4/8–80 Hz) barely reach the reading.
- **Where a garage slab sits vs the EB limits (5.7× / 9.6× / 11.2×):** quiet slab 0.4×; noisy-seismic day (NHNM) 1.7× / 2.5× / 2.6×; busy (VC-A, 50 µm/s) 6.1× at 0.33 s (**fails**, 1.07 mg) but 2.6–2.8× at 0.66–0.9 s; bad (ISO residential day, 200 µm/s) 23× at 0.33 s, **3.4× at 0.9 s (OK)**. A bench resonance adds ≤ 20 %. → **Make the 0.66–0.9 s high-load window mandatory above ~100 g.**
- **The real 500 g threat is a person walking within ~1 m on the slab** (quasi-static slab deflection at the 1.9 Hz step rate): 0.5–1.4 mg rms at 0.33 s, 0.02–0.08 mg at 0.66–0.9 s. **Tilt** when someone steps up to the bench: 7–13 µrad → 0.08–1.6 mg zero step, set by |K_g| (new finding, §3.3).
- **Temperature:** attached garage diurnal ramp 0.6 K/h nominal, 1.0–1.5 K/h on high-plains / clear dry days (Ecotope field regression: garage swing 0.46 × outdoor, 4 h lag). Detached garage ~2–2.7 K/h (ASSUMED). A 1–4 h enclosure lag barely slows diurnal ramps; it only clips door-opening events (1.2–4.8 K/h briefly). EB's 1 / 2 / 5 K/h is supported.
- **Air:** buoyancy on powder is −6 ppm per +1 % air density (0.06 mg at 10 g; not a balance error). Drafts: EB's 0.05–0.1 mg ↔ ≤ 1 cm/s at the pan. A pan that separates two air volumes turns a door slam into tens of mg.
- **Static:** a printed part at 1 kV, 4 cm from the pan, gives 0.18 mg; at 5 kV 4.4 mg. EB's 0.1 mg holds only if every printed part near the pan is dissipative **and bonded**.

## 2. Input table

Class: **Z** zero (tared each throw) · **S** span · **N** noise per reading · **—** not a balance error.

| Input | Nominal | Bad case | Source | Enters as |
|---|---|---|---|---|
| Floor, < 1 Hz (microseism) | log-mean NLNM/NHNM: 0.1× SM | NHNM (coastal/storm): 4× SM at 0.2 Hz | [S1] | N (dominates 0.66–0.9 s windows) |
| Floor, 4–80 Hz | VC-E 3.1 µm/s per ⅓ oct (≥ FTA background ≤ 50 VdB = 8 µm/s overall) | VC-A 50 µm/s (busy); ISO res. day 200 µm/s (bad) | [S2][S3] | N (sidelobes only) |
| → 500 g SD, multiple of SM spectrum (0.33 / 0.66 / 0.9 s) | 0.4 / 0.2 / 0.2× | VC-A 6.1 / 2.8 / 2.6×; ISO day 23.5 / 5.6 / 3.4×; NHNM 1.7 / 2.5 / 2.6× | §1 | N vs EB 5.7 / 9.6 / 11.2× |
| Bench mode amplification | over a leg (60 Hz, Q 10): +0 % | light bench mid-span (15 Hz, Q 20): +15 % at 0.33 s | ASSUMED f_n, Q; [S4] "over the legs" | N |
| Person walking past, 1.9 Hz | d = 2 m: 0.03 mg rms (0.33 s) | d = 0.5 m: 1.43 mg (0.33 s), 0.08 / 0.04 mg (0.66 / 0.9 s) | Winkler plate, 4 in slab, 200 pci, 800 N [S16, ASSUMED k] | N (low-load window) |
| Tilt, person stepping up (slab only) | 7 µrad | 13 µrad (3.5 in slab, 100 pci) + bench lean (unknown) | same | Z (and S via dz_c) |
| Tilt sensitivity | 0.012 mg/µrad (|K_g| 2 % K_tot) | 0.12 mg/µrad (20 %) + 0.10 mg/µrad at 500 g (coupling 2 mm off) | [MECH] | Z / S |
| Outdoor daily range | 10.4 K (median, 10 US stations) | 17 K mean (Denver); 25 K clear dry day (1.5× ASSUMED) | [S8] | — |
| Cell ramp, diurnal (attached garage) | 0.6 K/h | 1.0–1.5 K/h | [S9] + ASSUMED cell τ 1–4 h | S (MET-06/07), Z |
| Cell ramp, detached garage | ~1 K/h | ~2.7 K/h | ASSUMED 0.8 × outdoor | S, Z |
| Cell ramp, door open in winter | 1.2 K/h, −0.5 K (τ 4 h) | 4.8 K/h, −1.4 K (τ 1 h) | ASSUMED −5 K air step | S (triggers auto-adjust), Z |
| Air density | 1.199 kg/m³ (20 °C) | 15→30 °C −5.4 %; weather ±3 %; Denver 1.00 | CIPM-2007 [S11] | — |
| Buoyancy, powder (1.55–1.66 g/cm³) vs steel adjust | −6.0 ppm per +1 % ρ_a: 0.06 mg at 10 g | ±3 % weather: 0.18 mg at 10 g; 3.1 mg/% at 520 g powder | [S11]; ρ powder ASSUMED [S15] | — (conventional-mass physics, all balances) |
| Steel test mass, no re-adjust, T changes at const. p | +0.55 ppm/K apparent | — | [S11] | — but **correct MET-06 test data** |
| Lever buoyancy (unbalanced volumes) | EB: 1.3 mg per 1 % ρ_a | weather: mg over hours | [EB] | Z |
| Drafts at the pan (C = 1 bound, Ø130) | 1 cm/s → 0.08 mg | 2 cm/s → 0.33 mg; 5 cm/s → 2.0 mg | outside method; [S13] ≤ 5 cm/s room air | N / Z |
| Convection from ΔT inside the shield | ΔT 0.1 K → ≤ 1.8 cm/s | ΔT 0.5 K → ≤ 4 cm/s | outside method | N / Z |
| Pressure difference across pan | 0 (pan in one volume) | door slam 20 Pa/s × 2.4 ms vent lag: 66 mg on Ø130; 0.4 mg on a Ø10 stem | ASSUMED geometry/rates | Z transient (stable flag) |
| Hand-warmed pan | offset tared; decays 12 % per 30 s (τ ≈ 4 min) | offset size UNRESOLVED (0.03 mg per 10 mK linear; sub-linear at K) | [S12] + ASSUMED pan | Z drift (MET-08) |
| Static, printed part near pan | dissipative, bonded, 100 V: 0.007 mg | 1 kV at 4 cm: 0.18 mg; 5 kV: 4.4 mg; sleeve 5 kV at 15 cm: 7.9 mg | image force; [S4][S17] | Z / N |
| Adsorbed water on metal parts | ~0.17 mg total (400 cm²) | fraction moves after an RH step (hours) | [S14] | Z |
| Powder moisture uptake, 60 s | equilibrated in hopper ≥ 1 h: 0.04–0.7 mg/60 s at 10 g | fresh RH step: 0.5–11 mg in 60 s | [S15]; D ASSUMED 1e-13…1e-11 m²/s | — (sample changes); shows as drift |
| Earth field | 50 µT total, 20 µT horizontal | moved steel object: 4–100 µT at 0.3–0.1 m | ASSUMED (WMM maps); dipole | S: 0.06 mg/µT at 520 g [MC] |
| Stepper stray field | 0.1–1.3 µT at 0.2 m | 1–10 µT at 0.1 m | ASSUMED dipole 0.005–0.05 A·m² | S (motors off in settle) |
| Gravity tides | 0.28 ppm p-p, ≤ 0.07 ppm/h | 0.15 mg at 520 g between adjusts | Newtonian, δ 1.16 | S (removed by MET-07) |
| Relocation | +1 m height 0.31 ppm | 1 km north 0.82 ppm; Denver vs sea level ~0.05 % | GRS80, free-air gradient | S (adjust on site) |

## 3. Vibration (b) — output §1, §1b

### 3.1 Sources
- **Seismic background:** Peterson NLNM/NHNM [S1]. NHNM's microseism (0.15–0.3 Hz) reaches 2.2 µm/s per ⅓ octave, **4× the SM spectrum at 0.2 Hz**. Below 1 Hz the SM assumption is optimistic on noisy (coastal, storm) days; at 1–5 Hz it is 5–8× above NHNM (conservative for seismic, not for people nearby).
- **Building/cultural:** FTA: residential background "usually 50 VdB or lower" (8 µm/s overall rms), perception ~65 VdB; most indoor vibration comes from equipment, people and doors [S2 pp. 112–113]. VC-A (66 VdB) is the FTA/VC curve for "microbalances, optical balances"; curves are ⅓-octave rms velocity over 8–80 Hz (FTA Table 6-6) [S2][S3]. Conversion: a = 2πf·v/√(0.2316 f).
- **SM spectrum in those terms:** VC-E/F level at 4–60 Hz (1–2.7 µm/s); SM × 10 ≈ VC-B.
- **Balance makers:** stable bench that does not sag, fixed to floor *or* wall, balance over the legs, room corner; acceptance test = display unchanged when someone leans on the bench or steps up [S4]. A&D logged that people moving and HVAC air are the largest disturbances, then earthquakes; wind shaking a building degrades microbalance repeatability; weather pressure only drifts the zero [S5][S6]. EPA PM weighing: vibration-isolation platform, ≤ 5 cm/s air, grounded balance and shield, static neutralizer [S13].

### 3.2 Sensitivity (mg at 500 g per 1 µm/s in one ⅓-octave band)

| Window | 0.2 Hz | 0.5 | 1 | 2 | 4 | 8 | ≥ 12.5 |
|---|---|---|---|---|---|---|---|
| 0.33 s | 0.064 | 0.143 | 0.186 | 0.053 | 0.012 | 0.004 | ≤ 0.001 |
| 0.9 s | 0.056 | 0.055 | 0.001 | 0.002 | 0.001 | 0 | 0 |

The 0.33 s window is a seismometer at 0.5–2 Hz; the 0.9 s window only below 0.6 Hz. Isolation feet (effective > ~10 Hz) cannot help either window much; the window length does.

### 3.3 Person near the bench (new)
- Point load on a slab on a Winkler foundation (outside method). 800 N, 3.5–4 in slab (IRC minimum 3.5 in [S16]), k = 100–300 pci (ASSUMED): deflection 4–13 µm at 0.3–0.5 m, ~0 beyond 2 m.
- Walking past at 1.9 Hz: see table (1.4 mg rms at 0.5 m with 0.33 s). → MET-03 verification and high-load readings need no walking within 2 m, or the long window.
- Tilt: 7–13 µrad from the operator stepping up. Sensitivity (K_g + W·g·dz_c)/(a·g): 0.012–0.12 mg/µrad plus 0.1 mg/µrad at 500 g with the coupling line 2 mm off. **0.08–1.6 mg zero step during a dosing cycle** if the operator moves. Mitigation: tune |K_g| ≤ ~2 % K_tot and dz_c ≤ 0.2 mm, or tilt-compensate with an accelerometer on the cell base (EMFC_MECHANICS §6.6 already mentions a tilt sensor).

## 4. Garage temperature (a) — output §2
- Outdoor mean daily range (NCEI 1991–2020, 10 stations): 5.5–16.9 K, median 10.4 K [S8]. Diurnal shape: Parton–Logan [S10]; max outdoor ramp 0.17–0.24 × DR per h (sinusoid 0.13 × DR).
- Attached garage: Ecotope's field regression (Pacific NW, hourly data) [S9]: 24 h amplitude **0.46 × outdoor, lag 4.1 h**, steady gain 0.76. → 0.6 / 1.0 / 1.5 K/h for DR 10 / 17 / 25 K (smooth input). The hourly-step model gives up to 2.1 K/h, partly an artefact of its negative "current" coefficient at the sunrise kink.
- Detached garage: no measured model found → ASSUMED 0.8 × outdoor (≤ 2.7 K/h). **UNRESOLVED** until logged.
- Enclosure/draft shield as a first-order lag τ (ASSUMED 1–4 h): diurnal ramps are reduced only to 0.85–0.55×; door events (ASSUMED −5 K air, 30 min recovery) are clipped to −1.4 / −0.85 / −0.5 K peaks and 4.8 / 2.4 / 1.2 K/h at τ = 1 / 2 / 4 h. **Aim for τ_cell ≥ 2 h.**
- Benchmark: A&D microbalance room ≤ 4 K/day and ≤ 0.2 K/30 min [S7]. The garage exceeds that 2–5×, so MET-07 auto-adjust is required, as EB assumes.

## 5. Air (c) — output §3
- CIPM-2007 [S11]: −0.37 %/K, +0.10 %/hPa, −0.009 %/%RH; weather ±30 hPa = ±3 %.
- **Buoyancy (not a balance error):** a balance adjusted with steel reads powder (1.55–1.66 g/cm³ [S15 ASSUMED]) 6 ppm low per +1 % air density: 0.06 mg at 10 g. Charges are dispensed by conventional mass like every balance.
- **MET-06 test caveat:** steel test masses without re-adjust show +0.55 ppm/K apparent span drift (air density follows T at constant p). That is 28 % of the ±2 ppm/K spec. Log p, T, RH and correct test data.
- Check mass 7950 vs E2 8000 kg/m³: 0.19 mg constant offset, 6 µg per 3 % air (negligible).
- **Pressure:** 649 / 1354 mg per Pa across a Ø90 / Ø130 pan. A uniform pressure change gives no force. **Rule: the space under the pan must be the same air volume as above it.** Then only the stem (8 mg/Pa at Ø10) sees the housing's vent lag: ≤ 0.4 mg for a door slam (ASSUMED 20 Pa/s), a transient the stable flag rejects.
- **Drafts:** 1 cm/s → 0.08 mg, 2 cm/s → 0.33 mg (C = 1 bound). EB's 0.05 / 0.1 mg ⇔ ≤ ~1 cm/s, matching EB §10 item 11. A 0.1 K warm surface inside the shield can drive ~1–2 cm/s → no heat sources in the shield.
- **Warm pan (new):** the pan is handled every throw. With τ ≈ 4 min (Al 1 mm or 304 0.6 mm, Ø130), a tared convection offset decays 12 % during a 30 s throw. The offset size is unknown at K-level ΔT (Schreiber et al. linear coefficient gives 0.03 mg per 10 mK, valid only in the mK range [S12]) → rig test.

## 6. Electrostatics (d) — output §4
- Image force F = π ε₀ r² V²/d²: outlet lip at 4 cm, 1 kV → 0.18 mg, 5 kV → 4.4 mg; shield wall patch at 5 cm, 10 kV → 45 mg; charged sleeve at 15 cm, 5 kV → 7.9 mg. Bonded dissipative part (≤ 100 V) → 0.007 mg.
- Dissipative = 10⁴–10¹¹ Ω [S17]. Bonded through 10⁹ Ω, a 10 pF part decays in 10 ms; through 10¹¹ Ω it takes 1 s. A **floating** dissipative part keeps its charge. → Bond every printed part within ~10 cm of the pan (outlet funnel, shield walls) to PE, and measure R to PE (DSP-10).
- Charge in a grounded metal pan is mostly screened (1 nC unshielded at 5 cm ≈ 0.09 mg). Risk rises below 40 % RH [S4]; garages in dry climates or winter reach that.
- Ionizers are used in regulated weighing [S13], but a corona needle is a high-voltage discharge in the powder zone (SAF-06) → user question.

## 7. Humidity (e) — output §5
- Metal parts: ≥ 0.42 µg/cm² adsorbed water [S14] → ~0.17 mg over 400 cm². An RH step moves part of it over hours (Z; A&D saw +5 mg/day on a microbalance after an AC-induced RH step [S6]). Tared each throw.
- Powder: NC equilibrium moisture 1.5–2.0 % at 70 % RH, 30 °C [S15]. 60 s uptake depends on an unknown D (ASSUMED 1e-13…1e-11 m²/s): fresh RH step 0.5–11 mg at 10 g; powder left ≥ 1 h in the hopper 0.04–0.7 mg/60 s. This is a real mass change, not a balance error, but it reads as drift at 85 % RH (MET-12). → Keep hopper powder equilibrated; measure the drift on the rig.

## 8. Magnetic (f) — output §6
- Earth ~50 µT, ~20 µT horizontal (ASSUMED, consistent with MC §5). Dipole estimates (ASSUMED moments): NEMA17 1–10 µT at 0.1 m, 0.1–1.3 µT at 0.2 m; magnetised vise 4 / 12 / 100 µT at 0.3 / 0.2 / 0.1 m.
- With MC §5 (0.12 ppm per µT, 0.06 mg/µT at 520 g): keep moved steel ≥ 0.3 m and motors ≥ 0.2 m from the coil, or re-adjust after changes. Measure the stepper field with a Hall sensor or phone magnetometer on the rig.

## 9. Gravity (g) — output §7
- Tides 0.28 ppm p-p (0.15 mg at 520 g), ≤ 0.07 ppm/h. Height 0.31 ppm/m; 0.82 ppm/km north at 40°.
- Class S. The check mass is weighed in the same g, so MET-07 removes them. Re-adjust after any move (shelf to bench is 0.16 mg).

## 10. Contradictions and changes to log
1. **SM spectrum shape:** optimistic < 0.5 Hz on noisy-seismic days (NHNM 4× at 0.2 Hz). Long windows are then the most exposed (2.6× at 0.9 s, still < 11.2×). Conservative at 1–5 Hz for seismic sources, but optimistic for a person walking within 1 m. Replace "×10 = compressor/footsteps" with the §2 cases.
2. **EB 0.33 s window at 500 g fails for a busy garage** (VC-A: 6.1× > 5.7×; walker at 0.5 m: 1.4 mg). The load-adaptive window (EB §2) should be mandatory above ~100 g, not optional.
3. **Tilt term missing from EB** (MET-08 / dosing): 0.08–1.6 mg zero step from the operator stepping up. It needs a |K_g| ceiling, contradicting EMFC_MECHANICS' use of K_g as a free tuning knob within ±20 %.
4. **MET-06 verification:** a 0.55 ppm/K buoyancy artefact on steel test masses must be corrected.
5. **Warm-pan convection** and **powder moisture uptake** are not in EB. Both are dosing drifts with unknown magnitude → rig.
6. MAGNET_COIL's "garage ramp 2 K/h" is a fair design value for an attached garage (bad day 1.5 K/h diurnal; door events higher at small τ).

## 11. Sources
- [S1] Peterson J., *Observations and Modeling of Seismic Background Noise*, USGS OFR 93-322 (1993). NLNM/NHNM tables as coded in IRISSeismic `noiseModels` (https://github.com/cran/IRISSeismic, R/spectralUtils.R).
- [S2] FTA, *Transit Noise and Vibration Impact Assessment Manual*, FTA Report 0123, Sept 2018: pp. 112–113 (50 VdB background, 65 VdB perception), Table 6-6 p. 131 (ISO/VC curves, 8–80 Hz ⅓ oct). https://rosap.ntl.bts.gov/view/dot/37056
- [S3] Newport/MKS, "Environmental Vibration Criteria" (VC table, ⅓-octave, 23 % bandwidth). https://www.newport.com/t/environmental-vibration-criteria
- [S4] Mettler-Toledo, *Weighing the Right Way* guide (location, bench, drafts, 1–2 ppm/°C, 45–60 % RH, static < 40 % RH, buoyancy, gravity). https://www.mt.com/dam/LabDiv/Campaigns/cosmetics/guides/weighing_guide_en.pdf
- [S5] Izumo, Kanno, Shimizu (A&D), "Control Method for Weighing Instruments Using the Environment Logger AD-1687", 29th SICE Sensing Forum, Sept 2012. https://aandd.jp/support/materials/Sensing%20Forum%2029_AD-1687.pdf
- [S6] Izumo, Fukami, Sato (A&D), "Investigation of the Basic Performance of Analytical Balances", 28th SICE Sensing Forum (2011). https://www.aandd.jp/support/materials/28th_sensing_forum_bm.pdf
- [S7] A&D Development Story 16 (≤ 4 °C/day, ≤ 0.2 °C/30 min, RH ≤ 10 %/day, ≤ 10 hPa). https://aandd.jp/support/dev_stories/story16.html — **seen in the search index only; page returned 404 (UNVERIFIED)**.
- [S8] NOAA NCEI, U.S. Climate Normals 1991–2020, monthly TMAX/TMIN normals (data service `normals-monthly-1991-2020`, stations as listed in the script).
- [S9] Ecotope (for NEEA), *Heat Pump Water Heater Model Validation Study*, Report E15-306, 2 Mar 2015, §4.3 Eq. 6, Table 22. https://ecotopewebstorage.s3.amazonaws.com/2015_001_1_HPWHModelVal.pdf
- [S10] Parton W.J., Logan J.A., *Agric. Meteorol.* 23 (1981) 205–216. Coefficients a = 1.86 h, b = 2.20, c = −0.17 h (**from memory, not re-read**; only the ramp-per-DR factor depends on them).
- [S11] Picard A. et al., "Revised formula for the density of moist air (CIPM-2007)", *Metrologia* 45 (2008) 149.
- [S12] Schreiber M. et al., "Quantification of free convection effects on 1 kg mass standards", *Metrologia* 52 (2015) 835 (−1.1 … −2.6 µg/mK).
- [S13] 40 CFR 1065.190 (b), (f), (g). https://www.law.cornell.edu/cfr/text/40/1065.190
- [S14] Abbott P.J., Jabour Z.J., "Vacuum Technology Considerations for Mass Metrology", *J. Res. NIST* 116 (2011) 689 (> 0.050 mg of water on a 1 kg weight).
- [S15] US Patent 1,854,776, "Nitrocellulose propellent powder" (moisture 2.0 % / 1.5 % at 70 % RH, 30 °C). https://patents.google.com/patent/US1854776A/en. Solid density 1.55–1.66 g/cm³ is ASSUMED (no primary source found; NC ~1.66 commonly cited).
- [S16] IRC R506.1, slab-on-ground ≥ 3.5 in (**from memory**). Subgrade k 100–300 pci is ASSUMED typical practice.
- [S17] ANSI/ESD S541 resistance classes (dissipative 10⁴–10¹¹ Ω) (**from memory**). Check the purchased ESD-PETG data sheet.
