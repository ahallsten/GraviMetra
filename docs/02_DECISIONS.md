# 02 — Decision log (ADR-lite)

Format: ID · date · decision · status · alternatives considered · evidence.

## User decisions before Phase 0 (from the conversation and master prompt v2)

- **D-001** 2026-11-21 · Metrology spec = Torbal AD520 class (520 g, 1 mg, SD 1 mg, ±2 mg). The 0.01 gr / ±0.5 mg target is SUPERSEDED · CONFIRMED · alt: 0.01 gr (≈4× harder linearity) · user.
- **D-002** 2026-11-21 · SmCo magnets plus magnet temperature measurement · CONFIRMED · alt: NdFeB (≈3× worse tempco) · user; Sm-Co Br tempco −0.03 to −0.05 %/K.
- **D-003** 2026-11-21 · Two configurations: **S** (bought scale over RS-232) and **E** (DIY EMFC), sharing the dispenser, controller, firmware and enclosure · CONFIRMED · user.
- **D-004** 2026-11-21 · No printed parts in the scale cell or its supports; flat SendCutSend metal; no CNC (CNC only as an OPTIONAL with a non-CNC alternative) · CONFIRMED · user.
- **D-005** 2026-11-21 · Internal mains: IEC C14 fused, switched inlet + PCB-mount Mean Well modules on a dedicated board and compartment. External brick rejected · CONFIRMED · user (brick clutters the bench).
- **D-006** 2026-11-21 · HMI chosen from the user's displays (Nextion no longer CONFIRMED) · CONFIRMED · user.
- **D-007** 2026-11-21 · Toolchain KiCad 10 + build123d + ngspice; Claude Code with Opus 5.5 xhigh, max for hard studies · CONFIRMED · user.
- **D-008** 2026-11-14 · Three trickler channels, one motor at a time, bare TMC2209 (candidate) · CONFIRMED · handoff §7.

## Phase 0 answers (2026-11-21, user answered all 15)

- **D-010** Q1 · "kind of wait" = counterweight for pan/tray · CONFIRMED.
- **D-011** Q2 · Rebuild in KiCad, using Altium only as a spec (no import) · CONFIRMED · evidence: `phase0/PHASE0_AUDIT.md` (almost nothing wired; duplicate net; mismatched names).
- **D-012** Q3 · A&D FX-i/FZ-i/GF first, then Mettler MT-SICS, then Shimadzu; build Config S dispenser first, EMFC rig in parallel · CONFIRMED · evidence: `SCALE_SUPPORT_research.md` (AD520 frame lacks stable flag).
- **D-013** Q4 · All powder forms, 5–150 gr, ≤ 30 s/charge · CONFIRMED.
- **D-014** Q5 · One hopper, ≤ 1 lb, quick-empty · CONFIRMED.
- **D-015** Q6 · Removable conductive pan, presence detect, auto-tare · CONFIRMED.
- **D-016** Q7 · User owns Mean Well IRM-30-12 + IRM-20-5; grounded metal mains compartment from SendCutSend · CONFIRMED.
- **D-017** Q8 · No battery on Rev A; connector/footprint kept for Rev B. Resolves the conflict with handoff §9 ("battery CONFIRMED desired") for Rev A · CONFIRMED.
- **D-018** Q9 · 1–2 units; report cost per configuration and per prototype round · CONFIRMED.
- **D-019** Q10 · PETG/ASA plus ESD-safe for powder contact; tools: drill press, taps, heat-set tool, calipers · CONFIRMED.
- **D-020** Q11 · JLC places all SMT; user hand-solders THT and connectors · CONFIRMED.
- **D-021** Q12 · Test gear: Siglent SDS1204X-E (+ AWG, 16-ch logic probe), Keysight 33210A, Fluke 287, soldering iron. No masses, no bench supply listed · CONFIRMED (inventory).
- **D-022** Q13 · Display = Adafruit 3.5" TFT (HX8357D family; exact variant TBD) · CONFIRMED (family) / variant UNRESOLVED.
- **D-023** Q14 · CMake + CubeMX HAL/LL, ST-Link V3, original non-GPL firmware, CAN/RS-485 not populated · CONFIRMED.
- **D-024** Q15 · Garage 15–30 °C, footprint ≤ 450 × 350 mm, deliver STEP + STL + PDF · CONFIRMED.

## Gate A (2026-11-21 21:45, user approved)

- **D-030** Masses: defer the E2 purchase. Buy F1 20/50/100 g for the EMFC rig; buy certified E2 200 g + 500 g before Config E full-range verification · **CONFIRMED** · evidence: OIML R111 (F1 200 g = ±1.0 mg, 500 g = ±2.5 mg; E2 500 g = ±0.75 mg).
- **D-031** Charge acceptance +0.02 gr / −0, user-settable; overthrow → dump · **CONFIRMED**.
- **D-032** Metrology additions beyond AD520: stabilization goal ≤ 1.5 s, span drift ≤ ±2 ppm/K, auto internal adjust at ΔT ≥ 0.5 K, eccentric ±2 mg at 1/3 Max, warm-up ≤ 60 min, overload ≥ 1 kg static, ≥ 10 Hz output · **CONFIRMED** (requirements A0 approved as written).
- **D-033** Current-limited bench supply: user already owns one · **CONFIRMED** (no purchase).
- **D-034** HMI display = the user's MCUFRIEND-style 3.5" Arduino-shield TFT (sold as "Microyum"), 320 × 480, `readID()` 0x6814 (RM68140 per MCUFRIEND_kbv; verify), 8-bit parallel, 4-wire resistive touch; used successfully in Kaboom-Konveyor. SUPERSEDES the Adafruit HX8357D candidate · **CONFIRMED** · evidence: Kaboom-Konveyor `src/main.cpp`.

## Repo (2026-11-21 22:00, user approved)

- **D-036** Home repo = `github.com/ahallsten/GraviMetra`; working copy outside OneDrive; restructure on branch `v2-restructure` per `GRAVIMETRA_REPO_REVIEW.md`; Claude prepares the branch in the cloud and opens the PR · **CONFIRMED**.
- **D-037** Firmware toolchain = keep GraviMetra's PlatformIO (`native` Unity tests + `gravimetra_g491` STM32Cube target + GitHub Actions CI). SUPERSEDES FW-01's "CMake" default (ST-Link V3 and HAL/LL unchanged) · **CONFIRMED** · evidence: existing CI and 67 tests; user already uses PlatformIO.

## Phase 2 (started 2026-11-21)

- **D-038** 2026-11-21 · Phase 2 work goes on branch `phase2-architecture`, cut from `v2-restructure` (that PR is still unmerged, OI-19), so the restructure PR stays reviewable on its own · CONFIRMED (process) · Claude.
- **D-039** 2026-11-21 · Analysis environment = repo-local `.venv` (gitignored) pinned by `analysis/requirements.txt`; run scripts with `.venv/Scripts/python` · CONFIRMED (process) · Claude.
- **D-040** 2026-11-21 · MCU package → **LQFP100 (STM32G491VET6)** · **CONFIRMED by user 2026-11-21**, replacing RET6 (LQFP64). LQFP64 is −11 pins short for Config S+E; LQFP100 leaves +16 after every Rev-B net. Same die and firmware. Alternatives considered: LQFP80 (+3, no room for Rev-B nets), LQFP64 + I²C expander (puts safety lines behind a bus; conflicts with SAF-03). G474VET6 stays open for OI-03 · **PROPOSED (Gate B)** · evidence: `analysis/pin_budget.out.txt`, `docs/phase2/CONTROLLER_IO.md`. Stock UNVERIFIED.
- **D-041** 2026-11-21 · Stepper EN through a 2-to-4 decoder gated by the hardware safety chain gives hardware one-motor-at-a-time (SAF-04) at the same pin cost as three EN lines. Shared DIR, per-channel STEP timers, one TMC2209 UART bus addressed by MS1/MS2, DIAGs OR-ed · **PROPOSED (Gate B)** · evidence: TMC2209 DS Rev 1.08 pin table and §4.
- **D-042** 2026-11-21 · Board partition: B1 mains (2-layer, in the metal compartment), B2 controller (4-layer), B3 display carrier (2-layer, passive plus an optional level translator), B4 EMFC precision module (4-layer, Config E only). Alternative: merge B3 into B2 behind the display (decide after the enclosure sketch) · **PROPOSED (Gate B)** · evidence: `docs/phase2/SYSTEM_ARCHITECTURE.md` §2; IRM DS (Class B without extra parts; 20/25 A inrush → T fuses).
- **D-043** 2026-11-21 · Safety chain: E-stop NC + Hall lid sensor + external windowed watchdog → SR latch set only by the ARM button. The latch output enables the 12 V motor eFuse, the stepper decoder, the coil driver and the check-mass actuator. The MCU only monitors · **PROPOSED (Gate B)** · evidence: SAF-01..04, §5.
- **D-044** 2026-11-21 · USB VBUS can power logic alone through a 5 V power mux; motors and coil need 12 V and SAFE, so service mode can't move anything · **PROPOSED (Gate B)**.
- **D-045** 2026-11-21 · SELV 0 V bonded to PE at one point on B2 (0 Ω with an RC option, chosen at bring-up) · **PROPOSED (Gate B)** · why: the scale RS-232 SG and the PC USB ground make loops otherwise.
- **D-046** 2026-11-21 · Scale driver layer: `Uart` → protocol `ScaleDriver` → common `ScaleSource` (integer µg, stability unknown/stable/unstable, stale flag, tare confirmed by read-back). The A&D FX-i/FZ-i is the tier-1 driver at 19200 8N1, A&D standard format, `erCd 1`, 20/s. Grams only. RS-232 on B2 is DE-9 male, DTE, straight F-F cable, MAX3232E, 2↔3 / 7↔8 swap jumpers. US Solid DBS is not supported (≤ 2/s) · **PROPOSED (Gate B)** · evidence: A&D manual §10.6–10.7, §14, §16, function table; `docs/firmware/SCALE_DRIVER_SPEC.md`.
- **D-047** 2026-11-21 · Trickler concept: three swappable printed rotating tubes with internal helix (start points: coarse Ø16/p10, medium Ø10/p6, fine Ø7/p5 mm). Each has a ≥ 14 mm feed throat from one hopper (≥ 850 cm³), GT2 belts (2:1 coarse, 3:1 medium/fine), NEMA 17s on grommets, an isolated trickler frame, ESD-safe parts bonded through metal bearings, and no shutter gate on Rev A. Three stages, not OpenTrickler's two, because the turndown is ~180:1 · **PROPOSED (Gate B)** · evidence: `analysis/trickler_sizing.out.txt`, `docs/phase2/TRICKLER_CONCEPT.md`; OpenTrickler (GPL-3.0, ideas only); US 10982939.
- **D-048** 2026-11-21 · Resolves OI-22. Charge tolerance is per powder profile; the HMI warns when tol < 1.1 × measured mean kernel mass; the DSP-05 overthrow goal applies only when tol ≥ 1.1 × kernel mass. Alternatives: keep +0.02 gr and accept 20–50 % dumps for long kernels; relax "never under" (D-031) · **CONFIRMED** · user 2026-11-21 · evidence: `analysis/trickler_sizing.out.txt` §1.
- **D-049** 2026-11-21 · Git: the user installed `gh` and approved pushing `phase2-architecture`. Claude opens the `v2-restructure` → `main` PR per D-036; the merge stays with the user · **CONFIRMED** · user.
- **D-050** 2026-11-21 · EMFC cell = single-lever Roberval built up from flat SendCutSend Al 6061 plates (MIC-6 base) and **purchased thin shim blades** (1095 or 301 full-hard; pivots 0.04–0.05 mm, guide 0.075–0.10 mm), bolted + bonded clamps. Load arm 10 mm, **r = 15**, conditional on Km ≥ 1.6 N/√W (r = 20 if Km < 1.2). Rejected: SendCutSend 1075 0.381 mm as hinges (~350× too stiff, 107 mg per 100 nm), knife edges, printed. Purchased monoblock = fallback/benchmark; machined monoblock = OPTIONAL (CNC) · **PROPOSED (Gate B)** · evidence: `analysis/emfc_mechanics.out.txt` §1–2, `docs/phase2/EMFC_MECHANICS.md`.
- **D-051** 2026-11-21 · Counterweight option U: trims the tare to +2 % FS coil force at an empty pan; no W/2 preload. A tared reading is W·(1−αΔT) for any preload, and preload adds W_pre·α·ΔT of zero drift (~104 mg/K). Resolves OI-15 · **PROPOSED (Gate B)** · evidence: §7 of the study. Supersedes the preload bullet in the requirements' top-risk note.
- **D-052** 2026-11-21 · Internal check mass 200 g, non-magnetic, on a 3-ball kinematic seat on the load receptor; geared-stepper fork lift (TMC2209 #4, CM_STEP/DIR/HOME), de-energized while weighing, SAFE-interlocked. Span u ≈ 1.7 ppm. Resolves OI-07 · **PROPOSED (Gate B)**.
- **D-053** 2026-11-21 · Designed-in adjusters: x and y corner load (50:1 flexure reducers, ~0.1 µm resolution), optical-null height, counterweight mass and height (sets K_g), coil centring, stops, 3-point level. Roll-released coupling (two blades at 90°). Constant-power coil drive recommended to the servo/measurand study · **PROPOSED (Gate B)**.

## Phase 2, 2026-11-22 (user answers + magnet/coil study)

- **D-054** 2026-11-22 · Hinge blades from purchased 1095 blue-tempered shim stock; the user buys it. Confirms the shim-blade part of D-050. Suggested buy: Precision Brand 3 in × 50 in rolls in 0.0015, 0.002, 0.003 and 0.004 in (pivots 0.04–0.05 mm, guide 0.075–0.10 mm), about $26–35 per roll at Zoro (one seller lists $77). Each roll makes hundreds of ~10 × 20 mm blades. Cut with a sharp shear, not snips · **CONFIRMED** · user · evidence: distributor listings in `docs/datasheets.md`.
- **D-055** 2026-11-22 · Resolves OI-16. MET-09 (±2 mg at 1/3 Max, e = 25 mm) stays the full-range goal, verified in Phase 7. The Gate C rig exit uses the dosing case (e ≤ 5 mm, ≤ 25 µm adjust) plus measured adjuster stability (OI-25) · **CONFIRMED** · user.
- **D-056** 2026-11-22 · LCD D0–D7 move to **PE8–PE15**, all 5 V-tolerant (FT/FT_a). New solver rule A11. Why: if the shield's 74HC245s run at 5 V, a bus read can't damage the MCU, so the OI-21 DMM check no longer blocks Gate B; it moves to before B3 layout (Phase 4). Rev A still has 16 spare pins · **PROPOSED (Gate B)** · evidence: DS13122 Table 12 I/O structure column, `analysis/pin_budget.out.txt`.
- **D-057** 2026-11-22 · Resolves OI-24. EMFC motor = fixed SmCo pot with a moving coil.
  - Magnet Ø31.75 × 12.7 mm Sm2Co17, axially magnetised (fallback Ø25.4 × 12.7).
  - Laser-cut low-carbon steel: 4.76 mm pole piece and top plate, two 6.35 mm wall rings, 6.35 mm base. Gap 4.0 mm radial.
  - Coil 3.0 × 7.14 mm on a 0.3 mm Al bobbin, AWG 34 (~585 turns, 57 Ω), centred at the Kf maximum.
  - Km 4.4 N/√W (Recoma 28) / 3.2 (TC16 at min Br) vs 1.6 needed → 6 mW at full scale. **r = 15 kept.**
  - Non-magnetic fasteners within ~100 mm of the pot.

  Why: the pot is fixed, so its size is free; Km sets every thermal error · **PROPOSED (Gate B)** · evidence: `analysis/magnet_coil.out.txt`, `docs/phase2/MAGNET_COIL.md`.
- **D-058** 2026-11-22 · Constant coil power is required for full-range weighing. With linear drive, the magnet temperature follows load: 6.7 mg at 520 g with Recoma 28. The implementation goes to the servo/measurand study: ±I0 bipolar PWM (Km unchanged, reluctance term constant, measurand = duty) or an 80/20 split winding with a bifilar heater (Km −11 %, linear measurand kept). Dosing loads don't need it · **PROPOSED (Gate B)**.
- **D-059** 2026-11-22 · Magnet grade path.
  - The Rev A rig uses an off-the-shelf 28–30 MGOe Sm2Co17 disc with magnet-temperature compensation.
  - The pot is sized so a temperature-compensated Sm2Co17 (Arnold Recoma 2:17 Stab "0" or EEC 2:17-TC16) is a drop-in.
  - Quotes are optional (OI-27); decide after rig tempco data. Demoted to fallback by D-062.

  Why: standard Sm2Co17 needs α to 0.6 % and has ~3.5 ppm sensor lag at 2 K/h; TC needs ~50 % · **PROPOSED (Gate C)**.
- **D-060** 2026-11-22 · Coil temperature is measured through winding resistance (+3930 ppm/K) by the coil drive, not by a sensor on the moving coil. Magnet and ambient keep TMP117s. This changes the method of the CONFIRMED "coil temperature sensing" · **CONFIRMED** · user 2026-11-22.
- **D-061** 2026-11-22 · PRs merged into `main` with merge commits, so the branch histories stay intact. PR #1 (`v2-restructure`) was merged by Claude on the user's approval at 18:36:34 UTC. PR #2 (`phase2-architecture` up to 9bfb2cf) shows as merged from the user's GitHub account 14 s later; Claude did not issue that merge, and its title was corrected afterwards to describe the Phase 2 work. Later Phase 2 commits (from abb7f28) go in a new PR. Closes OI-19 · **CONFIRMED** · user.
- **D-062** 2026-11-22 · Magnet drift strategy, answering the user's questions.
  - Baseline: an off-the-shelf standard Sm2Co17 disc, with α of the finished cell **learned in situ** from check-mass adjustments at different temperatures (0.14 % of α at 5 K spacing). Plus lag-compensated magnet temperature, constant coil power (D-058) and auto-adjust.
  - CANDIDATE: a passive Carpenter Temperature Compensator 30 shunt, tested on the rig (OI-30).
  - Custom TC magnet (D-059) becomes the fallback.
  - REJECTED: electromagnet (22–180 W in the cell vs a 6 mW coil budget); magnet + trim winding (≤ 104 mW and still needs the temperature); a second coil to cancel drift (both coils share B).

  · **PROPOSED (Gate B)** · evidence: `analysis/magnet_coil.out.txt` §12, `docs/phase2/MAGNET_COIL.md` §13.

## Phase 2, 2026-11-22 (servo and measurand study, `docs/phase2/SERVO_MEASURAND.md`)

- **D-063** 2026-11-22 · EMFC position loop is **digital in the STM32G491**.
  - 10 kHz, TIM-triggered ADC1+ADC2 simultaneous on the optical sensor halves (ratiometric).
  - PID + lead + low-pass + notch slot. 25 Hz crossover, PM 46°, GM 15 dB, coil-bracket mode −44 dB.
  - Output: DAC1 with 2nd-order sigma-delta at 50 kHz by DMA, into the V-I driver.
  - Built analog, the same law gains only 1.3° of phase. Digital wins on retune and notch, acquisition, anti-windup and host testing. Matches the stated preference in the Nov-2026 handoff (§5).
  - The precision path stays on B4; the loop's position and command signals cross to B2 as buffered analog.
  - Rejected: analog PID with firmware supervision (the Aug-2026 candidate); hybrid analog PD + digital I.

  · **PROPOSED (Gate B)** · evidence: `analysis/servo_measurand.out.txt` §3, §9.
- **D-064** 2026-11-22 · Measurand = **ADS1263** ADC1 at 1200 SPS across a **~150 Ω foil shunt**, with an LTC6655B-2.5 reference. ADC2 measures the coil voltage in the background. The ADS1263 is pin-compatible with the ADS1262 [DS SBAS661C].
  - Noise 0.034 mg/√Hz, negligible.
  - INL 3 ppm FSR typ / 12 max = 9.6 / 38 ppm of span against MET-04's 3.85 ppm, so a ≥ 3-point linearity adjustment is required (OI-34).
  - Rejected: ±I0 PWM through the coil (±0.42 N square-wave force; audible; 27 mH reversal; a 20 kHz version needs a ~21-turn, 350 mA coil).
  - Rig fallback: precision PWM-DAC duty (inherently linear).
  - Supersedes the VCS1625ZP 1.5 Ω shunt candidate.

  · **PROPOSED (Gate B)** · evidence: §7.
- **D-065** 2026-11-22 · Coil wound **4 × AWG 37 in hand** (~292 turns each). A+B in series form the force winding: 114 Ω, Kf 33.3 N/A, Km 3.13. C+D form a non-inductive hairpin heater, driven bipolar at ≥ 25 kHz.
  - Constant total power P0 = 18 mW (Recoma 28) / 35 mW (TC16).
  - All four in series (Km 4.42) stays available for rig A/B tests.
  - Implements D-058 and supersedes D-057's single AWG 34 winding.

  · **PROPOSED (Gate B)** · evidence: §1.
- **D-066** 2026-11-22 · Coil driver = a zero-drift op-amp (OPA2388 class) driving the coil directly over −20 … +120 % FS (−2.1 … +12.5 mA), on a single 5 V analog rail with a ~1.0 V return node.
  - Pan removal keeps the null; a negative reading means pan absent.
  - Hardware current limit; COIL_EN gated by SAFE.
  - **On SAFE the command ramps to zero over ~0.5 s (RC soft-off) instead of an instant cut.** A hard cut at full load hits the stop at 3.9 mm/s (8.5 kg-equivalent on a stiff stop); soft-off gives 1.0 mm/s.
  - Closes OI-04: no OPA593.
  - The soft-off changes how SAF-02/03 "coil disabled" is met, so it needs the user's confirmation (OI-33). → **Soft-off CONFIRMED by D-070.**

  · **PROPOSED (Gate B)** · evidence: §4, §8.
- **D-067** 2026-11-22 · Interface requirements from the servo study.
  - Optical sensor: fine channel ≥ ±50 µm linear at ≤ 1 nm/√Hz; coarse monotonic channel over the full stop range (±0.6 mm at the vane); bandwidth ≥ 5 kHz. OPR2100 outer cells are the candidate for the coarse channel.
  - Mechanics: non-collocated modes (coil bracket, vane mount) ≥ 500 Hz with Q ≤ 50. Elastomer-faced lever stops, ≤ 33 kN/m at the coil radius with soft-off (≤ 2 kN/m without), so the peak stays ≤ 1 kg-equivalent (MET-11).

  · **PROPOSED (Gate B)** · evidence: §4.
- **D-068** 2026-11-22 · Readout and servo behaviour.
  - Dispensing profile: sinc² × 100 ms (0.1 s latency, SD 0.24 mg at 10 g, 20 Hz output).
  - Settling profile: sinc³ × 0.33 s (settles 1.14 s; SD 0.03 mg at 10 g, 0.17 mg at 500 g in the assumed environment).
  - Stable flag: |slope| < 0.5 d/s and 1 s SD < 0.5 d.
  - Servo modes: OFF / ACQUIRE (coarse channel, ramped setpoint; null in 0.25–0.61 s) / TRACK (coarse takeover beyond ±75 µm) / FAULT.
  - Controller parameters are computed from measured plant data. They stay invalid until measured, and the servo refuses to start without them.
  - Finding: a steady falling stream reads the mass already released (impact force = weight in flight), so dosing needs no in-flight correction.

  · **PROPOSED (Gate B)** · evidence: §4, §6.
- **D-069** 2026-11-22 · No HRTIM needed: the measurand is DC (D-064), and the PWM-DAC fallback reaches sub-ppm with sigma-delta on a standard 170 MHz timer. **STM32G491VET6 stays.** Closes the HRTIM part of OI-03; the stock check remains · **PROPOSED (Gate B)**.

- **D-070** 2026-11-22 · User answers on the servo study.
  - **Coil soft-off on SAFE plus elastomer-faced lever stops: CONFIRMED.** This is how SAF-02/03 "coil disabled on fault" is met:
    - the hardware current limit stays;
    - on SAFE (E-stop, lid, watchdog, brown-out), a hardware RC ramps the coil command to zero over ~0.5 s, independent of the MCU, and COIL_EN then opens;
    - motors still lose power instantly.

    Why: at ~20 mW the coil is no hazard to people, but an instant cut at full load drops the lever onto its stop at ~8.5 kg-equivalent, against the 1 kg MET-11 rating. OI-33 keeps only the rig impact test.
  - **Coil hand-wound 4 × AWG 37 in hand on a printed winding jig: CONFIRMED.** The jig is tooling, not part of the cell, so D-004 doesn't apply to it. It is designed in Phase 2 (`mech/coil_winder/`); winding and coil tests run on the Phase 3 rig (OI-35). Why: four wires wound together guarantee equal turns in all four windings, which the non-inductive heater needs, and a jig with a turn counter makes the 292-turn count exact.

  · **CONFIRMED** · user 2026-11-22.
- **D-071** 2026-11-22 · Error/noise budget result (`docs/phase2/ERROR_BUDGET.md`).
  - Config E meets the AD520-class numbers on paper in the assumed environment, under the conditions in its §10.
  - **OI-02 closed by analysis for the operating spec, with the standard Sm2Co17 magnet:** span error at 520 g in use is 0.93 mg (k = 2) with auto-adjust at ΔT ≥ 0.5 K. The TC magnet stays the fallback.
  - MET-06 as written (static, no recalibration) holds only after the in-situ model has ≥ 10 K of history, a B4 heat test and the coil set ±20 µm from the Kf maximum (1.3 ppm/K, k = 2). Wording question for Gate B (OI-38).
  - **r = 15 stays** and the light hinge set becomes the baseline (pivots 0.04 × 8 mm, guide 0.075 mm, truss lever): MET-08 0.46 mg (k = 2), vs 0.70 mg at r = 20 with baseline hinges. Why: it gets more zero stability than r = 20 without a longer cell, a heavier counterweight or lower lever modes.
  - Dosing 3σ of a 10 g charge: 0.93 mg (0.014 gr), set by null drift and static, not by span.

  · **PROPOSED (Gate B)** · evidence: `analysis/error_budget.out.txt` §4–13.
- **D-072** 2026-11-22 · Calibration and auto-adjust scheme.
  - **9-point linearity adjustment** (0, 70, 120, 170, 250, 320, 370, 500, 520 g, D-030 masses only, degree-5 fit) as the commissioning baseline. It holds MET-04 to ≤ 0.87 mg (p95) even for a rough INL at the datasheet maximum; 3 points suffice only for a typical, smooth INL. Supersedes D-064's "≥ 3-point".
  - **Auto-adjust (MET-07) enabled as an explicit policy.** Triggers:
    - precision profile: ΔT_magnet ≥ 0.5 K;
    - dosing profile: ≥ 2 K;
    - ΔT_B4 ≥ 1 K;
    - 4 h elapsed;
    - after an overload or pan-absent event;
    - at power-up after warm-up.

    Learning uses only adjusts made while |dT/dt| < 0.5 K/h. Bounds and an audit log as `CALIBRATION.md` requires.
  - In-situ span model S0·(1 + α1ΔT + α2ΔT²) + α_e·ΔT_B4. α_e comes from a B4-only heat test at commissioning.
  - B4 burn-in ≥ 100 h before commissioning.

  Why: one check-mass adjust is 0.15 ppm, not 1.7 ppm, so in-situ learning reaches α to 0.02 %. What doesn't track the sensor is the error, not the coefficient. Conflicts with `CALIBRATION.md`'s "verification by default", so this needs the user at Gate B (OI-37) · **PROPOSED (Gate B)** · evidence: §6–8.
- **D-073** 2026-11-22 · Sensing and readout from the budget.
  - Magnet temperature: TMP117 bonded to the pot base directly under the magnet, or on the magnet face through a Ø3–4 mm laser-cut hole. Continuous conversion, 8× averaging, 8 Hz, then a 120 s ramp-fit estimator with lag compensation: 0.25 mK. An NTC on ADS1263 ADC2 is the upgrade path.
  - Readout: load-adaptive settling window, 0.33 s below ~100 g and up to 0.9 s above (~2.7 s settling at 500 g, MET-05 allows 3 s). The 500 g SD then tolerates 11× the assumed floor instead of 5.7×. Refines D-068.

  · **PROPOSED (Gate B)** · evidence: §2–4.
- **D-074** 2026-11-22 · Requirements on the mechanics from the budget (Phase 4 inputs, rig checks).
  - Optical-null drift ≤ 100 nm per 60 s and a null-to-vane thermal path ≤ 0.5 µm/K.
  - Coil on the Kf maximum within ±20 µm, found by spans measured at ±0.3 mm offsets.
  - Reference the optical sensor to the pot, or match the sensor post's expansion to the pot's.
  - The y corner adjuster is set even for dosing: unadjusted it gives 125 mg at 10 g.
  - The fine corner adjust is needed for MET-03 at 500 g, not only for MET-09.
  - Cell compartment ramp ≤ 2 K/h after 60 min, and no heat sources inside the draft shield.

  · **PROPOSED (Gate B)** · evidence: §3, §5, §6, §9, §10.
- **D-075** 2026-11-22 · Gate B sourcing results (`docs/phase2/research/GATE_B_SOURCING.md`).
  - **MCU:** keep the STM32G491VET6 and reserve 4 at JLC now (17 in stock there; 0 at Digi-Key with a 52-week lead time). Fallback G474VET6 after a CubeMX pin re-map.
  - **TMC2209-LA-T** (C2150710, ~24k at JLC) closes OI-06.
  - **LTC6655BHMS8-2.5:** buy at Digi-Key and consign to JLC (0 at JLC).
  - **Shunt: VPG Z201 150 Ω ±0.01 %** (Y1453150R000T9L), through-hole; FRSM1206 as the SMD alternative; VSMP/VFCP are end-of-life. D-064's "TCR ≤ 0.2 ppm/K" is read as typical (worst case ±0.6 ppm/K), which the B4 heat test and auto-adjust cover (D-072).
  - **Pot steel:** SendCutSend A36/A1018 HRP&O, the only low-carbon grade cut at 3/16 and 1/4 in. The ASSUMED B-H curve is conservative, and Km is only ~0.25 % sensitive to it.
  - **Rig magnet:** First4Magnets Ø30 × 10 mm, the only stocked large SmCo disc (sweep Km 3.98 vs 4.42), pending the seller's written grade. Production Ø31.75 × 12.7 by RFQ (OI-27/29).
  - **OPR2100** stays the detector: Active, Digi-Key 770. Its fine split is a gap between separate chips, so the drift test is on the rig.

  Why: these are the parts in stock today. The two magnet sizes we specified aren't stocked anywhere we checked · **PROPOSED (Gate B)**; the MCU reservation is a user action.
- **D-076** 2026-11-22 · Power budget (`docs/phase2/POWER_BUDGET.md`, closes OI-09).
  - **PWR-04 met:** IRM-30-12 has a 45 % margin (1.34 A worst against 2.50 A), IRM-20-5 86 % (0.51 A against 3.81 A derated). This is at 45 °C module ambient and 108 VAC. The local IRM datasheets are identical to meanwell.com's current revisions.
  - **Fuses:** 5×20 mm time-lag ceramic, 1500 A breaking: inlet T2.5A, IRM-30-12 T1.25A, IRM-20-5 T1A. Glass fuses (35 A breaking) are rejected for a US branch circuit.
  - **eFuses (TPS25947):**
    - motor branch: R_ILM 2.49 kΩ (1.34 A), latch-off, FLT to the SAFE latch reset;
    - B4 branch: R_ILM 6.65 kΩ, its own undervoltage enable.
  - **B4 supply option C:** a 6.0 V buck on B2 feeds B4, replacing the drawn 12 V LDO feed. Heat beside the cell falls from 0.76 to 0.32 W, and its load-dependent part from 91 to 46 mW.
  - **Check-mass TMC2209 moves to B2,** on the SAFE motor eFuse, as decoder code 3. This amends D-041, where code 3 selected no driver. Check-mass motion becomes hardware-exclusive with dosing.
  - **Power-domain rules:**
    - the display is fed ahead of the USB mux, so it is dark in USB-only mode;
    - the shield gets its own 3.3 V regulator, never the MCU rail;
    - no buzzer before USB enumeration;
    - the B4 interface is power-off protected.
  - **Trickler run current:** start at 0.5 A rms (2.2 W while running) and set the lowest reliable value on the rig.
  - **USB-only service mode** draws 53 mA typical, 113 mA max.

  Why: these are measured margins on the modules the user already owns, and the changes take heat and chopper current away from the cell · **PROPOSED (Gate B)** · evidence: `analysis/power_budget.out.txt` (62 checks pass).
- **D-077** 2026-11-22 · **Gap found in D-070: mains loss.** After a mains dropout the IRM-30-12 holds 12 V for only 0.29–0.39 s, but the coil soft-off needs ~1.5 s, so a mains loss is currently a hard coil cut (8.5 kg-equivalent on a stiff stop). Two options:
  - (a) a PWR_FAIL comparator on B2 starts the soft-off in hardware and sheds the LED, ADS1263 and TIAs, with a 6.8 mF / 16 V hold-up capacitor on the B4 branch;
  - (b) elastomer stops ≤ 2 kN/m at the coil radius, so a hard cut is survivable.

  Recommendation: (a), keeping the stops as soft as the layout allows. Why: the parts cost a few dollars, and it protects the flexures in the one case the safety chain doesn't control · **UNRESOLVED, user decision at Gate B (OI-40)**.
- **D-078** 2026-11-22 · Display bus and LVGL memory (`docs/phase2/DISPLAY_TIMING.md`, OI-12).
  - **The LCD bus is bit-banged by the CPU in the main loop**, at the lowest priority and never masking interrupts. Each byte is one STRB to GPIOE ODR[15:8], with WR driven by BSRR. The G491 has no FMC, and no free timer gives an exact-N DMA burst.
  - **Byte period is a calibration value:** 200 ns guaranteed (61 ms per full frame) through the 74HC245; ~88 ns expected (27 ms) after a write/read-back sweep at bring-up.
  - **Load:** the servo ISR is unaffected (≤ 2 cycles of extra latency). The weight readout costs ≤ 10 % CPU with per-digit objects; a full screen change blocks the main loop for ≤ 67 ms.
  - **LVGL v9 partial mode:** one 1/20-screen draw buffer (15 KiB) and LV_MEM_SIZE 32 KiB leave 17 % of the 112 KB SRAM free (the firmware's other needs are ASSUMED at 46.5 KiB).
  - **Scheduling rule:** measurement, dispense stop, safety and the health supervisor run in interrupts above the main loop. The watchdog tolerates a main-loop period ≥ 100 ms.
  - **Re-pin, zero pin cost:** LCD_WR PB13 → PD12 (TIM4_CH1, ADC3_IN9) and LCD_RS PC5 → PD13 (ADC3_IN10). All touch reads move to ADC3, and no LCD strobe sits next to POS_A or POS_B. New pin-solver rules:
    - A13: touch-capable strobes go on ADC3 only;
    - A14: no LCD line on an LQFP100 neighbour of a servo analog pin.

    Applied to CONTROLLER_IO.md at the CubeMX pass (OI-18).

  · **PROPOSED (Gate B)** · evidence: `analysis/display_timing.out.txt` (27 checks pass).
- **D-079** 2026-11-22 · Environment inputs (`docs/phase2/research/ENV_INPUTS.md`, sources S1–S17) applied to the error budget.
  - **The load-adaptive high-load window (0.66–0.9 s above ~100 g, D-073) is mandatory, not optional.** Sourced floors put the 500 g SD at:
    - 0.4× the servo spectrum on a quiet slab;
    - 6.1× in a busy garage (VC-A), which fails with the 0.33 s window;
    - 23.5× on an ISO residential-day floor.

    With the 0.9 s window the worst of these is ≤ 3.4×, against a limit of 11×. The dominant 500 g threat is a person walking within 1 m: 0.5–1.4 mg rms at 0.33 s, ≤ 0.08 mg at 0.66–0.9 s.
  - **New term: tilt.** An operator stepping up to the bench tilts it 7–13 µrad, which gives a 0.08–1.6 mg zero step through K_g and the coupling offset. Keep |K_g| ≤ ~2 % of K_tot, not the ±20 % tuning range in EMFC_MECHANICS §4, and keep the coupling line within ~0.2 mm of the fulcrum plane, or add tilt compensation. Rig test OI-43.
  - **Design rules:**
    - the pan sits in one air volume (a pressure difference across it gives mg-level transients);
    - every printed part within ~10 cm of the pan is dissipative and bonded to PE, because a floating dissipative part keeps its charge.
  - **Temperature:** an attached garage ramps 0.6–1.5 K/h (0.46× the outdoor daily swing, lagged 4 h). The budget's 1 / 2 / 5 K/h cases stand. Aim for a cell thermal lag ≥ 2 h to clip door-opening spikes.
  - **MET-06 verification:** air buoyancy on steel test masses causes an apparent +0.55 ppm/K span drift, so test data needs a correction from logged pressure, temperature and humidity.
  - **Not balance errors:** buoyancy on powder (−6 ppm per +1 % air density) and powder moisture uptake (0.04–0.7 mg per 60 s at 10 g after equilibration; up to 11 mg after a fresh humidity step) are real effects on the charge, not on the balance.

  · **PROPOSED (Gate B)** · evidence: `analysis/env_inputs.out.txt` (7 checks pass).
- **D-080** 2026-11-22 · Packaging study (`docs/phase2/PACKAGING_STUDY.md`, `mech/packaging/`).
  - **Both configurations fit 450 × 350 mm**, with cords and plugs outside the footprint (ASSUMED). Height to the hopper lid is 343 mm (Config E).
  - **Layout:**
    - open-bottom scale bay at the front-left, with the cell standing on the bench on its own feet;
    - right column: display, E-stop and ARM at the front, B1 and B2 in a vented hot corner at the rear;
    - trickler drive and hopper at the rear centre, on elastomer isolators;
    - B4 in an aluminium box at the rear left;
    - lever along x, with the pot at the left wall, 160 mm from the pan.
  - **Thermal separation package:** foam-lined cell compartment, vented side and rear gaps, nothing that dissipates inside the draft shield, a fixed display backlight, sealed slots and an inner pan shield.
    - 1.6 % of the heat reaches the cell compartment (0.09 W of 5.7 W while dosing).
    - Its warm-up ramp at 60 min is 0.07 K/h, against the ≤ 2 K/h the error budget needs.
    - The coefficients are rough (±×2).
  - **OI-08: keep B3 separate (D-042 stands).** Merging B2 behind the display adds 300–380 mm of motor and B2–B4 cable past the bay and +2.2 K in the display compartment, with no benefit at the cell. The ribbon is 384 mm, ground-interleaved and series-terminated.
  - **Config S: the A&D FX-i/FZ-i fits in the same bay,** flush at the front, with one shared pan position at (200, 173.5) mm.
    - The tube carrier needs ≥ 60 mm of vertical travel and index pins for each balance model.
    - The A&D breeze break serves as the draft shield, with a printed port plate for the tubes.
    - The RS-232 cable needs a 90° DE-9 hood at the balance end.
  - **Check-mass lift** goes on the chassis outside the cell compartment; its fork passes through a sealed slot.
  - **Optical sensor** sits beside the pot on a lateral vane arm, with its bracket referenced to the pot (matches ERROR_BUDGET §10 #3).
  - **Panel parts (CANDIDATE):** Schurter DD11 inlet, IDEC XW1E Ø40 E-stop, right-column front recessed 35 mm.
  - **12 panels exceed the X2D bed:** split prints or sheet metal is a user choice.

  · **PROPOSED (Gate B)** · evidence: `mech/packaging/packaging_study.out.txt`; views in `docs/phase2/img/packaging_*.svg`.
- **D-081** 2026-11-22 · Disposition of the independent Phase 2 review (`docs/phase2/research/PHASE2_REVIEW.md`: 1 blocker, 5 major, 6 minor, 4 nits). The architecture, Km at r = 15, loop margins and settling times re-check.
  - **F-01 (blocker), coil fit: accepted.**
    - Specify single-build AWG 37 polyurethane wire; layer winding with a synchronized traverse is mandatory.
    - Wind a 4-in-hand test section, measure the fill, then set N (expect ~213–255 turns per wire; Km 2.7–2.95; P0 20–24 mW).
    - Budget bobbin insulation in the gap stack.
    - The shunt value and driver headroom follow N: 150 Ω runs out of 5 V compliance at ~17 mA, so expect ~100–120 Ω.
    - Supersedes D-065's fixed 292 turns. The error budget holds (1.01 mg at 520 g with P0 30 mW).
  - **F-02 (major), y corner-load mechanism: accepted.**
    - A 3-D frame model shows the y error comes from **guide twist**, ΔW/W = e·δ/(w·h), not from blade-stiffness asymmetry. The coupling-lateral y adjuster in EMFC_MECHANICS §6 does nothing.
    - Replace it with a **twist adjuster**: ≤ 0.84 µm for MET-09, ≤ 22 µm for dosing. ERROR_BUDGET's conclusion (y must be adjusted even for dosing) stands, but its 125 mg figure came from the wrong model.
    - Guide blades may go from 0.10 to 0.05 mm: the zero error per 100 nm falls from 0.42 to 0.31 mg.
  - **F-03 (major), mains-off with a load on the pan: accepted, merged into OI-40/D-077.**
    - The IRM-20 holds up only 8 ms at full load (12 ms for the IRM-30).
    - The stop-stiffness formula left out the static load on the stop. Corrected hard-cut requirement: ≤ 180 / 670 / 890 N/m at ζ 0.1 / 0.3 / 0.5. Stops that soft conflict with the receptor stops set 20 µm beyond them.
    - This strengthens option (a): ≥ 0.6 s of hold-up (~25 mJ) for the coil drive and soft-off ramp.
  - **F-04 (major), reluctance bow: accepted.**
    - A 36 ppm FS bow (18.8 mg at 260 g) dominates linearity before adjustment. The 9-point adjust removes it (in the error-budget Monte Carlo).
    - Its coefficient must stay stable to ≤ 2.7 % between linearity adjustments; the budget assumes 0.6 % over ±7.5 K.
    - The PWM-DAC fallback does not fix it.
    - New rig check: the quadratic coefficient against temperature and over time.
  - **F-05 (major), α curvature: accepted.** It is already covered by the quadratic in-situ model and local slope learning (D-072), and α(T) is measured on the rig (OI-02). TC magnet stays the fallback.
  - **F-06 (major), sensor lag depends on the heat path: accepted.** The lag runs 3.9–24.8 s depending on the bond line. The budget carries 9 s and 19 s cases, and τ is measured on the rig.
  - **Minor findings:**
    - **F-07:** the dosing planner must model the dispensing filter's lag. Flow × 0.10 s ≈ 80 mg for the coarse stage, plus a +27 mg filtered transient after a stop that settles in 0.3 s. This refines D-068.
    - **F-08:** the ADC INL in ppm of span was over-converted. The error budget's Monte Carlo works on the full-range shape, so its numbers stand.
    - **F-09:** the board and magnet coefficients are collinear in a garage. This is handled by the B4 heat test (D-072); the LTC6655 package is MS8 (D-075).
    - **F-10:** the 25 kHz heater drive couples capacitively into the force winding → OI-47.
    - **F-11:** option U zero drift is 3.5–4.2 mg/K before compensation. Tared each throw; D-051 stands.
    - **F-12:** the loop is conditionally stable (22 dB gain-reduction margin at 4.27 Hz). Commissioning must not start the loop at reduced gain; ramp the gain up in ACQUIRE, or add the low-frequency margin to the tuning rules.
  - **Nits** (Kf curvature −0.061 vs −0.088 /mm², stale numbers after D-065, NEMA wire diameter, ADS1263 PGA mode) are fixed when the documents are next revised. Using −0.061 /mm² *reduces* the coil-position tempco in the error budget, so its figures are conservative.

  · **PROPOSED (Gate B)**.
- **D-082** 2026-11-22 · Coil build plan and winding jig (`docs/phase2/COIL_WINDING.md`, `mech/coil_winder/`; implements D-070 and F-01).
  - **Wire:** AWG 37 single-build solderable polyurethane (MW 79-C, e.g. Remington 37SNSP); heavy build excluded. Windings are identified by ribbon position (A-C-B-D, force and heater alternating) plus tags and continuity.
  - **Layer winding with a synchronized traverse is mandatory:** ~13.8 turns per layer, 22 layers, OD 38.94 mm at N = 292 (0.11 mm margin).
  - **N is a build parameter (245–292).** Wind a 3-layer test section, measure the OD, set N, and re-check at layer 10. The shunt follows (R_s ≈ 150 Ω × N/292).
  - **Bobbin:** rolled 0.012 in 6061-O with a butt seam (slit), 25 mm extension and 3 mm lip as placeholders. Insulation is 25 µm polyimide film bonded with the impregnating epoxy.
  - **Process:**
    - wind dry at 35 gf per wire;
    - run QC while the coil can still be rewound;
    - capillary-impregnate with EPO-TEK 301 on the jig and rotate through gel;
    - cure 24 h at 23 °C on the jig, then post-cure 65 °C / 2 h off it.
  - **Jig:**
    - NEMA17 direct-drive mandrel on 608 bearings, with a PETG taper-lock expanding sleeve;
    - split cheek rings set by a 7.14 mm gauge;
    - NEMA17 + T8×2 traverse with exact integer gearing;
    - 5-pin hardened comb and felt-pad tensioners;
    - Uno + CNC Shield V3 + TMC2209;
    - all parts fit the X2D bed (~0.85 kg PETG). The sketch compiles for the Uno but hasn't run on hardware.
  - **BOM ≈ $370:** coil materials ~$205, jig ~$165 (mostly estimates).
  - **Consequences carried forward:**
    - coil mass is 16.0 g, not 13.8 g;
    - 4 flex leads instead of 2;
    - R is 55.3 Ω per winding at N = 292 (NEMA bare diameter);
    - hairpin imbalance up to 2.8 % of a turn (AC only, 58 ppm FS rms at 25 kHz).
  - Rig option (CANDIDATE): closing C+D series-aiding through ~435 Ω stands in for the solid bobbin's damping (ζ 2.57), so one slit coil serves both tests.

  · **PROPOSED (Gate B)** · evidence: `analysis/coil_winding.out.txt` (17 checks pass).
