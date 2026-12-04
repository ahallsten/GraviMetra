# Display bus timing and LVGL RAM budget (Phase 2, OI-12)

Rev 0 · 2026-12-04 · Numbers: `analysis/display_timing.py` → `analysis/display_timing.out.txt` (§ numbers match). All PROPOSED; every number not from a datasheet is ASSUMED.

## Bottom line (PROPOSED for Gate B)

| Item | Result |
|---|---|
| Approach | **CPU bit-bang in the main loop (lowest priority), never masking interrupts.** Data byte = one `STRB` to `GPIOE->ODR` byte 1 (PE8–PE15); WR by BSRR. No DMA, no FMC (the G491 has none). Why: it is LCD-limited, not CPU-limited, and the weight readout costs ≤ 10 % CPU even at the guaranteed timing |
| Byte period | **200 ns guaranteed** (datasheet-only 74HC245 skew) → full frame **61 ms**; **88 ns expected** (ASSUMED 15 ns path spread, set after a bring-up sweep) → **27 ms** |
| Servo ISR (10 kHz) | **Unaffected.** The ISR preempts the flush; added latency ≤ 2 cycles (12 ns). An interrupted write only stretches one WR pulse; 8080 has no maximum pulse width |
| CPU load | Weight digits (2 changed digits, 20 Hz, per-digit objects): **9.5 % (G) / 5.0 % (E)**. Redrawing a whole 400 × 90 label at 20 Hz: 34 % / 18 % → use per-digit objects. Screen switch blocks the main loop **67 ms (G) / 33 ms (E)** |
| RAM | **1/20-screen single draw buffer (15 KiB) + LV_MEM_SIZE 32 KiB → 93.5 of 112 KiB, 18.5 KiB (17 %) free.** 1/10 single or 1/20 double leave 3 % and overflow SRAM1 |
| Re-pin | **LCD_WR PB13 → PD12, LCD_RS PC5 → PD13** (both spare). Why: PB13 is next to POS_A and PC5 next to POS_B; RS on PC5 forces touch reads onto ADC2 (a servo ADC) in every shield variant. Cost: zero pins |
| Touch | All analog touch lines on **ADC3** after the re-pin. One read ≈ 49 µs (0.15 % at the 33 ms LVGL period); runs in the same context as the flush, so it can't collide with it |

## 1. Inputs

| Quantity | Value | Source |
|---|---|---|
| RM68140 8080 write | twc 50, twrl 15, twrh 15, tdst 10, tdht 10, tcs 15, tast/taht 0 ns (min) | RM68140 Data Sheet Rev 0.3 (2012-06-05) §9.6.1 |
| RM68140 read | ID: trc 160, trdl 45, trdh 90, trat ≤ 60 ns. Frame memory: trcfm 450, trdlfm 355, tratfm ≤ 340 ns | same |
| RM68140 levels | Inputs 30/70 % IOVCC; IOVCC 1.65–3.6 V; VIN ≤ IOVCC + 0.3 V (abs max) | same §9.1, §9.6 |
| 74HC245 tpd max | 3.0 V: 55 ns (25 °C) / 70 ns (85 °C); 4.5 V: 15 / 19 ns. **No minimum anywhere** | onsemi MC74HC245A Rev 18; TI SN74HC245 SCLS131F |
| 74HC245 DIR/OE → out | 110 ns (3.0 V, 85 °C) | onsemi |
| 74HC245 VIH / VIL | 2.1 / 0.9 V at 3.0 V, 3.15 / 1.35 V at 4.5 V → 2.31 / 0.99 V at 3.3 V (interpolated) | onsemi |
| G491 GPIO | Byte/half-word/word register access; "fast toggle … every two clock cycles"; VOL ≤ 0.4 V @ 8 mA, ≤ 1.3 V @ 20 mA | RM0440 Rev 9 §9.2–9.4; DS13122 Rev 4 Table 54 |
| G491 memory | SRAM1 80 KB (parity on first 32 KB) + SRAM2 16 KB (retained in Standby) + CCM 16 KB (0x1000 0000, DMA-visible alias 0x2001 8000) | DS13122 §3.5 |
| G491 FMC | **None** ("FSMC: No" for G491/G4A1, all packages) | RM0440 Table 2 |
| DMA | 2 × 8 channels + DMAMUX; DMA reaches AHB2 (GPIO). Latency 6 cycles (AN2548), 11 first / 8 repeated measured on a G4 at 170 MHz; keep ≤ 2/3 bus use | RM0440 §2.1; ST community thread quoting AN2548 |
| LVGL v9.6.0 | LV_MEM_SIZE default 64 KiB; simple layer 24 KiB (style_opa < 255 or blend modes); stack > 8 kB recommended; buffer ≥ 1/10 screen recommended; README: "typical UI ~100 kB RAM"; `lv_draw_rgb565_swap()` for 8-bit buses | lv_conf_template.h, requirements.mdx, README (tag v9.6.0, 2026-09-16) |

**Shield supply (OI-21).** The RM68140 can't take inputs above IOVCC + 0.3 V and runs IOVCC ≤ 3.6 V, so a 245 driving the panel almost certainly runs at ~3.3 V. That makes the 5 V-read concern behind D-056 unlikely; it's an inference until the DMM check. If the shield has no regulator and takes 3.3 V from the header pin, the 245s sit on our 3V3 rail and thresholds track the MCU exactly. If it has its own LDO, they track that LDO (tens of mV apart, negligible). Backlight return current through the header GND gives mV of offset, negligible for bus levels and touch.

## 2. Bit-bang write timing (output §2)

Model: 3 GPIO writes per byte (WR↓, data, WR↑), ≥ 2 cycles apart (RM0440). Corners add the 245 path spread to setup, hold and both WR pulse widths, plus 0.25 × the 245 transition time for the 30/70 % thresholds and 2 ns MCU pin skew. A brute-force schedule search, re-checked by enumerating every delay corner per edge (§7 PASS).

| Corner | Spread | Cycles/byte | ns/byte | MB/s | Full frame | 1/20 flush |
|---|---|---|---|---|---|---|
| **G** guaranteed, 245 @ 3.3 V | 70 ns (tpd max, no min) | 34 | 200 | 5.0 | **61 ms** | 3.1 ms |
| **E** expected, 245 @ 3.3 V | 15 ns ASSUMED | 15 | 88 | 11.3 | **27 ms** | 1.4 ms |
| 245 @ 5 V (levels fail, see §5) | 19 ns | 15 | 88 | 11.3 | 27 ms | 1.4 ms |
| No buffer (reference) | 0 | 9 | 53 | 18.9 | 16 ms | 0.8 ms |

- The byte period is a **calibration value**: default G; switch to E only after bring-up check B4 passes with ≥ 2 extra cycles of margin. Why: HC datasheets give no minimum delay, so G is the only guaranteed bound, and the project rule is fail safe rather than invented defaults.
- The CPU floor is 8 cycles/byte (47 ns), below twc (50 ns). The bus is LCD-limited.
- Byte order: the flush sends the high byte first, so LVGL renders plain RGB565 with no swap pass.
- Reads (bring-up only): RD low ≥ 250 ns for the ID read and ≥ 530 ns for GRAM read-back, including 245 DIR turnaround. This only works if the data 245's DIR follows RD (OI-21).

## 3. DMA and other options (output §3)

| Option | ns/byte (E) | Frame (E) | Verdict | Why |
|---|---|---|---|---|
| C1: WR = timer PWM output + 1 DMA byte/period into `ODR` byte 1 | 147 | 45 ms | **Not feasible on the current timer plan** | N bytes must give exactly N WR pulses. That needs a repetition counter (TIM1/8/20/15/16/17) or a gating slave timer. All are used, and the TIM16/17 pins are taken. A TC-interrupt stop races the next pulse |
| C2: 3 DMA channels (WR↓, data, WR↑) paced by TIM4 CC1–3, WR on any pin | 341 | 105 ms | **Fallback only** | Exact N by DMA counters, 0.41 bus use, CPU-free. But it's slower than bit-bang wall-clock, and needs 3 DMA channels plus an RGB565 swap pass. Use only if measured CPU load demands it |
| C3: QUADSPI dual-flash quad as an 8-bit bus (WR = CLK PE10, CS = NCS PE11) | 82 | 25 ms | **Rejected for Rev A** | Dual-flash splits even/odd bytes between banks (RM0440 §20.3.4), so every pixel needs a CPU nibble shuffle. D0–D3 must move to PD4–PD7 (the USART2 scale port and ADC_START). No reference design found: UNVERIFIED |
| FMC 8080 | — | — | **Impossible on the G491** | No FSMC on G491 (RM0440 Table 2). The G474VET6 has one but on different pins, and D-069 keeps the G491 |

## 4. CPU load and servo impact (output §4)

Render cost is ASSUMED (text 12, mixed 6 cycles/px; 2000 cycles per flush chunk); measure with `LV_USE_PERF_MONITOR`.

| Scenario | Bit-bang G | Bit-bang E | DMA C2 (E) |
|---|---|---|---|
| Weight, 2 digits change (2 × 56 × 90 px), 20 Hz | 9.5 % | 5.0 % | 1.6 % |
| Weight label 400 × 90 redrawn whole, 20 Hz | 34 % | 18 % | 5.6 % |
| Same at 10 Hz | 17 % | 9 % | 2.8 % |
| Status + progress bar 400 × 24, 10 Hz | 4.2 % | 2.1 % | 0.4 % |
| Screen switch 480 × 320 (main-loop block / wall time) | 67 ms | 33 ms | 105 ms wall |
| Continuous full-screen redraw | 15 fps | 30 fps | 9.5 fps |

- **Servo ISR:** ~400 cycles, 2.4 % CPU. Bit-bang adds ≤ 2 cycles of entry latency. The C2 DMA path adds ≤ 20 cycles (0.12 µs) of bus stalls per ISR if servo code and data are in CCM. Hardware-triggered ADC/DAC keep any jitter off the plant (SERVO_MEASURAND §12).
- **Scheduling rule (bare metal, no RTOS in Rev A).** The main loop holds LVGL, USB CDC, logs and persistence. Anything time-critical (measurement, dispense stop decision, safety, health supervisor) runs in interrupts ranked above the main loop: servo > DRDY > policy (software IRQ). Why: one screen switch blocks the main loop for up to 67 ms. The watchdog/health supervisor must tolerate a main-loop period ≥ 100 ms.
- **UI rule:** per-digit label objects for the weight (fixed-width digits), so a reading change invalidates only the changed digits.

## 5. Touch (output §5)

| Variant (source) | Analog YP / XM | Digital XP / YM | ADC, current map | ADC, proposed map |
|---|---|---|---|---|
| V1 (MCUFRIEND_kbv calibration sketch, "most common") | WR / RS | D6 / D7 | ADC3_IN5 / **ADC2_IN11** | ADC3_IN9 / ADC3_IN10 |
| V2 (same sketch, "next common") | RS / WR | D7 / D6 | **ADC2_IN11** / ADC3_IN5 | ADC3_IN10 / ADC3_IN9 |
| V3 (forum, 0x9341 shield) | CS / RS | D0 / D1 | ADC3_IN7 / **ADC2_IN11** | ADC3_IN7 / ADC3_IN10 |
| V4 (forum, ILI9486 shield) | RS / CS | D1 / D0 | **ADC2_IN11** / ADC3_IN7 | ADC3_IN10 / ADC3_IN7 |

- **RS is a touch line in every variant**, so it must be on a non-servo ADC. ADC1/ADC2 run POS_A/POS_B dual-simultaneous at 10 kHz.
- **The plates load the bus permanently.** X (~300 Ω) joins D6↔RS and Y (~500 Ω) joins WR↔D7 in V1, pressed or not. That's 7.7 / 5.2 mA when the lines differ, giving VOH ≥ 2.80 V and VOL ≤ 0.50 V. This passes HC245 @ 3.3 V with 0.49 V margin. **With the 245 at 5 V, VIH 3.5 V fails even unloaded** (OI-21).
- **Read sequence.** Drive one plate, settle 10 µs (12-bit settling needs 5.7 µs at an ASSUMED 1 nF panel), then sample on ADC3 at 92.5 cycles. That is 1.75 µs per conversion, with the RAIN limit 3.9 kΩ ≥ 2 × the ASSUMED 1.5 kΩ source. 2 Z + 4 X + 4 Y = **49 µs per read**.
- **Interleaving.** LVGL calls the indev read between refreshes in the main loop, so a read can't overlap a bit-bang flush.
  - During the read, hold RD high, plus CS high (V1/V2) or WR high (V3/V4), so the 245 never passes a strobe.
  - Restore the pin modes before the next flush.
  - Sample ADC3 housekeeping (V12_SENSE PE7, VM_SENSE PD11; both next to bus lines) in the same context, between flushes.
- **Reference.** The touch reading is ratiometric only if VREF+ = VDDA = the GPIO supply. If the servo design puts VREF+ on VREFBUF/external (< 3.3 V), the top of the plate range clips. Then use a two-point calibration.

## 6. RAM budget (output §6)

| Item | KiB | Region |
|---|---|---|
| LVGL draw buffer, 1/20 screen single (480 × 16 rows × 2 B) | 15.0 | SRAM1 |
| LV_MEM_SIZE (LVGL heap) | 32.0 | SRAM1 |
| LVGL static | 2.0 | SRAM1 |
| Main stack (LVGL render + app) + ISR nesting | 10.0 | CCM |
| Servo state + DMA buffers; servo ISR code in CCM (optional) | 1.0 + 4.0 | CCM |
| ADS1263 ring 2, readout filters (CIC) 4, span/cal model 1 | 7.0 | SRAM1 |
| Scale driver 1, USB CDC 4, motion 2, HMI queues 2, touch/ADC3 0.5, HAL/CRT 3 | 12.5 | SRAM1 |
| Fault history + event log 6, config store copy 4 | 10.0 | SRAM2 |
| **Total / free** | **93.5 / 18.5 (17 %)** | SRAM1 68.5/80, SRAM2 10/16, CCM 15/16 |

Firmware sizes are ASSUMED from ARCHITECTURE.md modules (46.5 KiB excluding LVGL heap and buffers).

| Option | Total | Free | Verdict |
|---|---|---|---|
| **R1: 1/20 single + 32 KiB heap** | 93.5 | **18.5 KiB (17 %)** | **Recommended.** Why: double buffering buys nothing with a CPU flush; 1/20 costs only more flush calls (2.3 µs overhead each) |
| R2: 1/10 single + 32 KiB | 108.5 | 3.5 (3 %) | SRAM1 overflow |
| R3: 1/20 double + 32 KiB (DMA path) | 108.5 | 3.5 (3 %) | SRAM1 overflow; the C2 fallback must trim USB/filters first |
| R5: 1/20 single + 48 KiB heap | 109.5 | 2.5 | No |
| R6: LVGL defaults (1/10 + 64 KiB) | 140.5 | −28.5 | Does not fit |

`lv_conf.h` rules:
- LV_MEM_SIZE 32 KiB.
- No `style_opa` < 255 or blend modes (each opens a 24 KiB layer).
- Cap layers with LV_DRAW_LAYER_MAX_MEMORY.
- LV_CACHE_DEF_SIZE 0; bitmap fonts in flash; no image decoders.
- Keep the 1/20 buffer 4-byte aligned in SRAM1.
- Check the heap with `lv_mem_monitor()` after each new screen. Why: LVGL's own "typical UI ~100 kB" is nearly our whole SRAM, so the UI must stay lean.

## 7. Risks

1. **74HC245 skew unknown.** The guaranteed timing is 2.3× slower than expected. Bring-up sets it (B4).
2. **RAM.** The 46.5 KiB firmware estimate is ASSUMED, and LVGL heap use depends on widget count. Margin is 17 %. Measure the map file at the first target build.
3. **245 VCC = 5 V** (OI-21). Bus VIH fails, and plate loading makes it worse. Then B3 needs an HCT/LVC translator (already planned).
4. **Shield variant unknown.** The re-pin covers all four; confirm with the calibration test (B6).
5. **Main-loop blocking up to 67 ms.** Acceptable only if the scheduling rule in §4 holds.
6. **Render costs ASSUMED.** If the measured CPU load is > 30 %, fall back to C2 DMA (needs RAM, see R3).

## 8. Bring-up checks

| # | Check | Pass |
|---|---|---|
| B1 | DMM: 245 pin 20 VCC, pins 1 (DIR) and 19 (OE); does DIR follow RD? (OI-21) | VCC ≈ 3.3 V; DIR = RD |
| B2 | ID read: 0xBF at the slow read timing | Bytes contain 68 14 (MCUFRIEND_kbv notes `xx FF 68 14 00`) |
| B3 | Init at corner G: COLMOD 3Ah = 55h (16 bit), MADCTL 36h landscape, colour-bar pattern | Correct colours and orientation |
| B4 | Timing sweep: write a pseudo-random GRAM pattern, read it back with RAMRD 2Eh, step the byte period from G downward; scope WR vs D0 at the panel side of the 245 | Choose the fastest error-free period + 2 cycles; record it as calibration; repeat at 15 and 30 °C |
| B5 | Servo ISR timing with a continuous full-screen redraw (GPIO toggle in ISR, scope) | ISR period jitter unchanged vs display idle |
| B6 | Touch: identify the variant (drive each A-line, read with D-lines low: ~300/500 Ω plates); sweep the settle delay | Stable X/Y within 2 LSB at 10 µs settle |
| B7 | POS_A/POS_B noise spectrum with the display redrawing vs idle | No added line at the bus or refresh frequency |
| B8 | `lv_mem_monitor()` on the busiest screen | Heap peak ≤ 75 % of 32 KiB |

## 9. Contradictions with existing docs

1. **CONTROLLER_IO.md design rule** "LCD WR, RS and CS on ADC pins" is met, but RS lands on ADC2 (servo) and WR/RS are next to POS_A/POS_B. **Proposed fix:** the re-pin, plus solver rules "touch strobes on ADC3 only" and "no LCD line adjacent (LQFP100 ±1) to a servo analog input".
2. **CONTROLLER_IO.md "One BSRR write per byte"** works, but needs a set+reset mask per byte. A byte `STRB` to `ODR[15:8]` does the same with no shifting (RM0440 allows byte access). Not a conflict; it refines the rationale.
3. **OI-21 / D-056 premise** (245s may run at 5 V and drive 5 V into the MCU on reads). RM68140 VIN ≤ IOVCC + 0.3 V makes a 5 V 245 unlikely. Keep the DMM check; FT data pins stay as cheap insurance.
4. **SYSTEM_ARCHITECTURE.md** says the shield has "its own 3.3 V regulator, per OI-21". Newer MCUFRIEND boards may take 3.3 V from the header (POWER_BUDGET note). The bus is fine either way (§1).
5. **IF-02 / D-034 "LVGL with partial buffers"** holds, but at 1/20 screen, below LVGL's recommended 1/10, because of RAM.
6. **docs/reference CubeMX guide** still shows PB13 = FDCAN2_TX and PC5 = CAL_HOME (old LQFP64 map). It's reference-only, but it disagrees with both the current and proposed maps.
