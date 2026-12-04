"""OI-12: RM68140 8080 bus timing on the STM32G491VET6 and the LVGL v9 RAM budget (Phase 2).

Run:  .venv/Scripts/python analysis/display_timing.py > analysis/display_timing.out.txt
Doc:  docs/phase2/DISPLAY_TIMING.md (the section numbers printed here match the doc).
Pins: analysis/data/stm32g491_pins.json (DS13122 Rev 4 Tables 12-13); current map from analysis/pin_budget.out.txt.

Status: PROPOSED. Datasheet numbers carry their source. Everything else is marked ASSUMED.

Sources (all read 2026-11-22):
  RM68140 Data Sheet Rev 0.3 (Raydium, 2012-06-05) sec. 9.6.1 "Parallel Interface Characteristics (80-Series MCU)"
  MC74HC245A (onsemi, Rev 18, Jul-2024) AC table; SN74HC245 (TI, SCLS131F, Aug-2022) switching table
  STM32G491 DS13122 Rev 4 (Apr-2024): Table 2, sec. 3.5, Tables 54, 55, 61
  RM0440 Rev 9: Table 2 (FSMC "No" on G491), sec. 2.1 (DMA reaches AHB2), sec. 9.2/9.3/9.4 (GPIO)
  LVGL v9.6.0 (2026-09-16): lv_conf_template.h, docs/src/introduction/requirements.mdx, README.md
  MCUFRIEND_kbv examples/TouchScreen_Calibr_native.ino (touch pin variants, plate resistances)
  ST community thread "DMA latency" (STM32G4, measured 11/8 cycles at 170 MHz; quotes AN2548 6 cycles, 50 % margin)
"""
from __future__ import annotations

import itertools
import json
import math
import re
from pathlib import Path

import pint

u = pint.UnitRegistry()
Q = u.Quantity
HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "data" / "stm32g491_pins.json").read_text())

CHECKS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))


def section(title: str) -> None:
    print()
    print("=" * 96)
    print(title)
    print("=" * 96)


def ns(x) -> float:
    return x.to("ns").magnitude


def ms(x) -> float:
    return x.to("ms").magnitude


# =============================================================================================
# Inputs
# =============================================================================================
F_CPU = Q(170, "MHz")                       # DS13122 Rev 4, max SYSCLK/HCLK
T_CYC = (1 / F_CPU).to("ns")
GPIO_SPACING = 2                            # RM0440 sec. 9.2: "Fast toggle capable of changing every two clock cycles"
CPU_LOOP_OVERHEAD = 2                       # ASSUMED cycles/byte: x8 unrolled loop, one LDR per 2 px, branch amortised
CPU_MIN_CYC_PER_BYTE = 3 * GPIO_SPACING + CPU_LOOP_OVERHEAD   # 3 GPIO writes per byte + overhead

# RM68140 Rev 0.3 sec. 9.6.1 (Ta -30..70 C, IOVCC 1.65..3.6 V); input thresholds 30 % / 70 % IOVCC
RM = {k: Q(v, "ns") for k, v in dict(
    twc=50, twrh=15, twrl=15, tdst=10, tdht=10, tcs=15, tast=0, taht=0, tcsf=0,
    trcs=45, trcsfm=355, trc=160, trdh=90, trdl=45, trat=60,
    trcfm=450, trdhfm=90, trdlfm=355, tratfm=340, trod_min=20, trod_max=80).items()}
RM_IOVCC_ABSMAX = Q(5.0, "V")               # RM68140 sec. 9.1; VIN max = IOVCC + 0.3 V

# 74HC245: onsemi MC74HC245A Rev 18 (max, CL 50 pF) columns -55..25 C / 85 C; TI SN74HC245 4.5 V typ 15 ns
HC = {
    "3.0 V": dict(tpd25=Q(55, "ns"), tpd85=Q(70, "ns"), ten85=Q(110, "ns"), tt25=Q(23, "ns"), tt85=Q(27, "ns"),
                  vih=Q(2.1, "V"), vil=Q(0.9, "V")),
    "4.5 V": dict(tpd25=Q(15, "ns"), tpd85=Q(19, "ns"), ten85=Q(28, "ns"), tt25=Q(12, "ns"), tt85=Q(15, "ns"),
                  vih=Q(3.15, "V"), vil=Q(1.35, "V")),
}
HC_TYP_4V5_TI = Q(15, "ns")                 # SN74HC245 tpd typ, 4.5 V, 25 C


def hc_levels_at(vcc: float) -> tuple[float, float]:
    """VIH min / VIL max of the 74HC245 at vcc, linear between the onsemi 3.0/4.5/6.0 V columns."""
    pts = [(2.0, 1.5, 0.5), (3.0, 2.1, 0.9), (4.5, 3.15, 1.35), (6.0, 4.2, 1.8)]
    for (v0, h0, l0), (v1, h1, l1) in zip(pts, pts[1:]):
        if v0 <= vcc <= v1:
            f = (vcc - v0) / (v1 - v0)
            return h0 + f * (h1 - h0), l0 + f * (l1 - l0)
    raise ValueError(vcc)


# Display geometry (D-034): 320 x 480 panel, used landscape 480 x 320, RGB565 = 2 bytes/px on the 8-bit bus
HRES, VRES, BPP = 480, 320, 2
FRAME_PX = HRES * VRES
FRAME_BYTES = FRAME_PX * BPP
FLUSH_CMD_BYTES = 11                        # CASET 1+4, PASET 1+4, RAMWR 1 (MIPI DCS 2Ah/2Bh/2Ch)

# =============================================================================================
section("§0  Inputs")
# =============================================================================================
print(f"CPU clock {F_CPU:~P}, cycle {ns(T_CYC):.2f} ns. GPIO write spacing >= {GPIO_SPACING} cycles (RM0440 9.2).")
print(f"Frame {HRES}x{VRES} RGB565 = {FRAME_BYTES:,} bytes on the 8-bit bus (2 bus cycles per pixel).")
print("RM68140 Rev 0.3 write timing: " + ", ".join(f"{k} {ns(RM[k]):.0f}" for k in
                                                   ("twc", "twrl", "twrh", "tdst", "tdht", "tcs")) + " ns (min).")
print("RM68140 read: ID trc 160 / trdl 45 / trdh 90 / trat <= 60 ns; frame memory trcfm 450 / trdlfm 355 / tratfm <= 340 ns.")
for v, d in HC.items():
    print(f"74HC245 @ {v}: tpd max {ns(d['tpd25']):.0f} (25 C) / {ns(d['tpd85']):.0f} (85 C) ns, "
          f"DIR/OE->out {ns(d['ten85']):.0f} ns, tt {ns(d['tt85']):.0f} ns, VIH {d['vih']:~P} VIL {d['vil']:~P}. No tpd min.")
vih33, vil33 = hc_levels_at(3.3)
vih50, vil50 = hc_levels_at(5.0)
print(f"74HC245 levels interpolated: VCC 3.3 V -> VIH {vih33:.2f} V, VIL {vil33:.2f} V; VCC 5.0 V -> VIH {vih50:.2f} V.")
print("RM68140 IOVCC abs max 5.0 V, VIN <= IOVCC + 0.3 V; operating IOVCC 1.65..3.6 V -> a 245 driving the panel must")
print("  run at the panel's IOVCC (~3.3 V) unless the shield level-shifts again (inference; DMM check OI-21).")

# =============================================================================================
section("§1  Pin check: LCD lines vs touch, ADC instance, 5 V tolerance, timer AF, neighbours (LQFP100)")
# =============================================================================================
CURRENT: dict[str, str] = {}
for line in (HERE / "pin_budget.out.txt").read_text().splitlines():
    m = re.match(r"^\s{3}([A-Z0-9_]+)\s+(P[A-G]\d+)\s+(\d+)", line)
    if m:
        CURRENT[m.group(1)] = m.group(2)
PIN_OF_NUM = {int(x["pkg"]["LQFP100"]): p for p, x in PINS.items() if "LQFP100" in x["pkg"]
              and x["pkg"]["LQFP100"].isdigit()}
FUNC_OF_PIN = {p: f for f, p in CURRENT.items()}

PROPOSED = dict(CURRENT)
PROPOSED.update({"LCD_WR": "PD12", "LCD_RS": "PD13"})   # re-pin proposed here (D-NEW-2)
SERVO_ANALOG = ("POS_A", "POS_B", "POS_COARSE", "HEAT_ISENSE", "EMFC_DAC")   # SERVO_MEASURAND.md sec. 13
SERVO_ADCS = {1, 2}                         # ADC1+ADC2 dual simultaneous at 10 kHz (D-063)


def adc_channels(p: str) -> list[tuple[int, int]]:
    out = []
    for m in re.finditer(r"ADC(\d+)_IN(\d+)", PINS[p]["additional"]):
        for inst in m.group(1):
            out.append((int(inst), int(m.group(2))))
    return out


def timer_afs(p: str) -> list[str]:
    return [f"AF{i}:{a}" for i, a in enumerate(PINS[p]["af"]) if a.startswith("TIM")]


def lqfp(p: str) -> int:
    return int(PINS[p]["pkg"]["LQFP100"])


def five_v_tolerant(p: str) -> bool:
    return PINS[p]["io"].startswith("FT")


TIMERS_IN_USE = {"TIM1": "STEP1", "TIM2": "STEP2", "TIM3": "STEP3", "TIM8": "BUZZER", "TIM20": "CM_STEP",
                 "TIM15": "HEAT"}


def pin_report(mapname: str, mp: dict[str, str]) -> dict[str, bool]:
    print(f"\n{mapname}")
    print(f"  {'signal':8} {'pin':5} {'#':>3} {'io':6} {'5V':3} {'ADC (fast = IN1..5)':24} {'timer AF':34} neighbours")
    servo_pins = {lqfp(mp[f]): f for f in SERVO_ANALOG}
    flags = dict(adj=False, adc12=False, notadc=False)
    for sig in ["LCD_D0", "LCD_D1", "LCD_D6", "LCD_D7", "LCD_RD", "LCD_WR", "LCD_RS", "LCD_CS", "LCD_RST"]:
        p = mp[sig]
        n = lqfp(p)
        adcs = adc_channels(p)
        adc_s = ",".join(f"ADC{i}_IN{c}{'f' if c <= 5 else ''}" for i, c in adcs) or "-"
        tims = [a for a in timer_afs(p) if not a.split(":")[1].startswith("TIM_")]
        tim_s = " ".join(tims[:2]) or "-"
        nb = []
        for k in (n - 1, n + 1):
            q = PIN_OF_NUM.get(k)
            f = {v: kk for kk, v in mp.items()}.get(q, "spare" if q else "supply")
            tag = "  <-- SERVO ANALOG" if k in servo_pins else ""
            nb.append(f"{k}:{q or '-'} {f}{tag}")
            if k in servo_pins and sig in ("LCD_WR", "LCD_RS", "LCD_CS", "LCD_RD") + tuple(f"LCD_D{i}" for i in range(8)):
                flags["adj"] = True
        print(f"  {sig:8} {p:5} {n:>3} {PINS[p]['io']:6} {'yes' if five_v_tolerant(p) else 'NO':3} {adc_s:24} "
              f"{tim_s:34} {' | '.join(nb)}")
        if sig in ("LCD_WR", "LCD_RS", "LCD_CS"):
            if not adcs:
                flags["notadc"] = True
            if adcs and all(i in SERVO_ADCS for i, _ in adcs):
                flags["adc12"] = True
    return flags


f_cur = pin_report("Current map (CONTROLLER_IO.md Rev 2 / pin_budget.out.txt):", CURRENT)
f_new = pin_report("Proposed map (LCD_WR -> PD12, LCD_RS -> PD13; everything else unchanged):", PROPOSED)
print("\nTimer AFs on the strobe pins: PB13 has only TIM1_CH1N (AF6) and TIM1 runs STEP1 -> no free timer output;"
      "\n  PD12 = TIM4_CH1 (AF2), TIM4 is unused in the candidate map. PB13/PC5 are TT_a (3.6 V max); PD12/PD13 are FT_a.")
print(f"Current map: strobe adjacent to a servo analog pin = {f_cur['adj']}, touch line only on ADC1/ADC2 = "
      f"{f_cur['adc12']}.  Proposed: {f_new['adj']}, {f_new['adc12']}.")
check("Proposed map: no LCD line adjacent to a servo analog input (LQFP100 +/-1)", not f_new["adj"])
check("Proposed map: every touch-capable strobe (WR/RS/CS) on ADC3, none only on servo ADC1/ADC2",
      not f_new["adc12"] and not f_new["notadc"])
check("Proposed WR/RS pins were spare in the candidate map and are not reserved",
      all(p not in FUNC_OF_PIN for p in ("PD12", "PD13")))
check("Data bus D0..D7 on 5 V-tolerant pins (rule A11) in both maps",
      all(five_v_tolerant(CURRENT[f"LCD_D{i}"]) for i in range(8)))

# =============================================================================================
section("§2  CPU bit-bang write timing (D0..D7 = one STRB to GPIOE->ODR byte 1, WR on another port via BSRR)")
# =============================================================================================
# Per byte: three GPIO writes in a repeating cycle of N CPU cycles: WR fall (a), data (b), WR rise (c = 0).
# At the RM68140 pins every edge is late by an unknown 245 delay in [dmin, dmax]; the spread (dmax - dmin)
# eats setup, hold and both pulse widths (pulse-width distortion = tPLH - tPHL <= spread). A threshold
# allowance (30/70 % IOVCC vs the 50 % tpd reference, ~0.25 x transition time) and an MCU pin-to-pin skew
# are added. Data may change anywhere between the previous WR rise and this WR rise.
CORNERS = [
    # key, label, spread, threshold allowance, MCU pin skew, note
    ("G", "Guaranteed: HC245 @ 3.3 V, datasheet only", HC["3.0 V"]["tpd85"], 0.25 * HC["3.0 V"]["tt85"], Q(2, "ns"),
     "no tpd min in any HC245 datasheet -> spread = tpd max (3.0 V column, 85 C)"),
    ("E", "Expected: HC245 @ 3.3 V, same board", Q(15, "ns"), 0.25 * HC["3.0 V"]["tt25"], Q(2, "ns"),
     "ASSUMED spread 15 ns between two HC245 paths; measure at bring-up"),
    ("5", "HC245 @ 5 V (OI-21; levels not guaranteed)", HC["4.5 V"]["tpd85"], 0.25 * HC["4.5 V"]["tt85"],
     Q(2, "ns"), "spread = tpd max (4.5 V, 85 C)"),
    ("D", "No buffer (reference only)", Q(0, "ns"), 0.25 * Q(9, "ns"), Q(2, "ns"),
     "GPIO OSPEEDR=01 tr/tf 9 ns @ 50 pF (DS Table 55)"),
]


def requirements(spread, thr, skew):
    return dict(setup=RM["tdst"] + thr + spread + skew, hold=RM["tdht"] + thr + spread + skew,
                wrl=RM["twrl"] + thr + spread, wrh=RM["twrh"] + thr + spread, twc=RM["twc"])


def bitbang_schedule(req):
    """Smallest N and the schedule (a, b) relative to WR rise at 0 that meets req with the most slack."""
    for n in range(CPU_MIN_CYC_PER_BYTE, 400):
        if n * T_CYC < req["twc"]:
            continue
        best = None
        for a, b in itertools.product(range(-n + 1, 0), repeat=2):
            times = sorted([a, b, 0])
            gaps = [times[1] - times[0], times[2] - times[1], times[0] + n - times[2]]
            if a == b or min(gaps) < GPIO_SPACING:
                continue
            slack = min(((-b) * T_CYC - req["setup"]).to("ns").magnitude,
                        ((b + n) * T_CYC - req["hold"]).to("ns").magnitude,
                        ((-a) * T_CYC - req["wrl"]).to("ns").magnitude,
                        ((a + n) * T_CYC - req["wrh"]).to("ns").magnitude)
            if slack >= 0 and (best is None or slack > best[0]):
                best = (slack, a, b)
        if best:
            return n, best[1], best[2], best[0]
    raise RuntimeError("no schedule")


def verify_schedule(n, a, b, spread, thr, skew) -> float:
    """Independent check: enumerate 245/MCU delay corners per edge, return worst margin (ns) vs RM68140."""
    worst = 1e9
    T = ns(T_CYC)
    for dD, dF, dR, dDn in itertools.product((0.0, ns(spread)), repeat=4):
        for sD, sW in ((0.0, ns(skew)), (ns(skew), 0.0)):
            wr_fall = a * T + dF + sW
            wr_rise = 0.0 + dR + sW
            data = b * T + dD + sD
            data_next = (b + n) * T + dDn + sD
            wr_fall_next = (a + n) * T + dF + sW
            m = min(wr_rise - data - ns(RM["tdst"]) - ns(thr),
                    data_next - wr_rise - ns(RM["tdht"]) - ns(thr),
                    wr_rise - wr_fall - ns(RM["twrl"]) - ns(thr),
                    wr_fall_next - wr_rise - ns(RM["twrh"]) - ns(thr),
                    n * T - ns(RM["twc"]))
            worst = min(worst, m)
    return worst


BB = {}
print(f"CPU floor: 3 GPIO writes x {GPIO_SPACING} cycles + {CPU_LOOP_OVERHEAD} cycles loop (ASSUMED) = "
      f"{CPU_MIN_CYC_PER_BYTE} cycles = {CPU_MIN_CYC_PER_BYTE * ns(T_CYC):.1f} ns/byte; RM68140 twc floor "
      f"{ns(RM['twc']):.0f} ns = {math.ceil(ns(RM['twc']) / ns(T_CYC))} cycles.")
print(f"\n{'corner':46} {'N cyc':>5} {'ns/B':>6} {'MB/s':>6} {'Mpx/s':>6} {'frame ms':>8} {'1/10 ms':>7} "
      f"{'1/20 ms':>7} {'WR fall/data @':>14} {'slack ns':>8} {'verify ns':>9}")
for key, label, spread, thr, skew, note in CORNERS:
    req = requirements(spread, thr, skew)
    n, a, b, slack = bitbang_schedule(req)
    t_byte = n * T_CYC
    rate = (1 / t_byte).to("1/s").magnitude / 1e6
    frame = FRAME_BYTES * t_byte
    tenth = (FRAME_BYTES / 10 + FLUSH_CMD_BYTES) * t_byte
    twentieth = (FRAME_BYTES / 20 + FLUSH_CMD_BYTES) * t_byte
    vmargin = verify_schedule(n, a, b, spread, thr, skew)
    BB[key] = dict(n=n, t_byte=t_byte, frame=frame, a=a, b=b, label=label)
    print(f"{key}: {label:43} {n:>5} {ns(t_byte):>6.1f} {rate:>6.2f} {rate / 2:>6.2f} {ms(frame):>8.1f} "
          f"{ms(tenth):>7.2f} {ms(twentieth):>7.2f} {f'{a}/{b}':>14} {slack:>8.1f} {vmargin:>9.1f}")
    check(f"Bit-bang schedule {key} meets RM68140 + 245 corners (independent corner enumeration)", vmargin >= -1e-9,
          f"worst margin {vmargin:.1f} ns")
    check(f"Bit-bang {key}: byte period >= GPIO fast-toggle floor and >= twc",
          n >= 3 * GPIO_SPACING and t_byte >= RM["twc"])
for key, label, spread, thr, skew, note in CORNERS:
    print(f"  {key}: {note}")
print("Schedule columns: WR fall and data-store positions in CPU cycles before the WR rise (WR rise = cycle 0).")
print("Firmware: the byte period is a calibration value. Default = corner G (guaranteed); corner E only after the")
print("  bring-up GRAM write/read-back sweep passes with >= 2 extra cycles of margin (bring-up check B4).")
print(f"Per-flush command overhead: {FLUSH_CMD_BYTES} bytes + RS/CS toggles = "
      f"{ns(FLUSH_CMD_BYTES * BB['G']['t_byte'] + 10 * GPIO_SPACING * T_CYC) / 1000:.2f} us (G) per flush.")

# Read timing (bring-up only: ID read 0xBF/0x04, RAMRD 2Eh for the write/read-back test)
t_rd_id = RM["trat"] + HC["3.0 V"]["ten85"] + HC["3.0 V"]["tpd85"] + Q(10, "ns")
t_rd_fm = RM["tratfm"] + HC["3.0 V"]["ten85"] + HC["3.0 V"]["tpd85"] + Q(10, "ns")
print(f"\nRead strobe (RD low until sampling), 245 at 3.3 V incl. DIR turnaround: ID read >= {ns(t_rd_id):.0f} ns "
      f"(trdl {ns(RM['trdl']):.0f}), frame-memory read >= {ns(t_rd_fm):.0f} ns (trdlfm {ns(RM['trdlfm']):.0f}).")
print("  Assumes the data 245 DIR follows RD (OI-21 DMM check). If DIR is tied, reads are impossible: use the")
print("  write-only bring-up path (visual test pattern) and skip the read-back sweep.")

# =============================================================================================
section("§3  DMA-driven options (no FMC on the G491: RM0440 Table 2 'FSMC No')")
# =============================================================================================
L_MIN = 6                                   # AN2548 (as quoted in ST community G4 thread), cycles per transfer
L_TYP = 8                                   # measured on G4 at 170 MHz, repeated transfers (same thread)
L_MAX = 11 + 8                              # 11 measured first transfer + 8 ASSUMED contention (CPU rendering)
DMA_BUS_LIMIT = 2 / 3                       # AN2548: keep 50 % margin -> use <= 2/3 of DMA capacity
print(f"DMA request-to-write latency L in [{L_MIN}, {L_MAX}] cycles ({L_MIN * ns(T_CYC):.0f}..{L_MAX * ns(T_CYC):.0f} ns);"
      f" {L_TYP} cycles per repeated transfer; bus use <= {DMA_BUS_LIMIT:.2f} (AN2548 margin).")


def c2_three_channel(req):
    """3 DMA channels paced by TIM4 CC1/CC2/CC3 (no pin needed): WR fall (BSRR), data (ODR byte 1), WR rise."""
    T = T_CYC
    for P in range(12, 400):
        if P * T < req["twc"] or 3 * L_TYP / P > DMA_BUS_LIMIT:
            continue
        for t2 in range(L_MAX, P):
            for t3 in range(t2 + L_MAX, P - L_MAX + 1):
                ok = ((t3 + L_MIN - t2 - L_MAX) * T >= req["setup"] and (P + t2 + L_MIN - t3 - L_MAX) * T >= req["hold"]
                      and (t3 + L_MIN - L_MAX) * T >= req["wrl"] and (P + L_MIN - t3 - L_MAX) * T >= req["wrh"])
                if ok:
                    return P, t2, t3
    raise RuntimeError


def c1_timer_pwm(req):
    """WR = timer PWM output (WR fall at 0, rise at C exactly); one DMA byte per period, request at t2."""
    T = T_CYC
    for P in range(4, 400):
        if P * T < req["twc"] or L_TYP / P > DMA_BUS_LIMIT:
            continue
        for C in range(1, P):
            if C * T < req["wrl"] or (P - C) * T < req["wrh"]:
                continue
            for t2 in range(-P, C):
                if (C - t2 - L_MAX) * T >= req["setup"] and (P + t2 + L_MIN - C) * T >= req["hold"]:
                    return P, C, t2
    raise RuntimeError


def c3_qspi(req):
    """QUADSPI dual-flash quad SDR: 8 bits per CLK, data changes on CLK fall, LCD latches on CLK rise (WR = CLK)."""
    for k in range(2, 256):                 # QUADSPI prescaler: f_CLK = f_HCLK / k
        half = (k // 2) * T_CYC              # shorter half for odd k (ASSUMED)
        if k * T_CYC >= req["twc"] and half >= max(req["setup"], req["hold"], req["wrl"], req["wrh"]):
            return k
    raise RuntimeError


DMA = {}
print(f"\n{'option':58} {'corner':6} {'ns/B':>6} {'MB/s':>6} {'frame ms':>8} {'bus use':>7}  detail")
for key in ("G", "E"):
    _, label, spread, thr, skew, _ = next(c for c in CORNERS if c[0] == key)
    req = requirements(spread, thr, skew)
    P, t2, t3 = c2_three_channel(req)
    DMA[("C2", key)] = P * T_CYC
    print(f"{'C2: 3 DMA ch. (WR fall, data, WR rise) on TIM4 CC1..3, WR any pin':58} {key:6} {ns(P * T_CYC):>6.0f} "
          f"{1e3 / ns(P * T_CYC):>6.2f} {ms(FRAME_BYTES * P * T_CYC):>8.1f} {3 * L_TYP / P:>7.2f}  "
          f"P={P} cyc, requests at 0/{t2}/{t3}")
    P1, C1, t21 = c1_timer_pwm(req)
    DMA[("C1", key)] = P1 * T_CYC
    print(f"{'C1: WR = TIM PWM output + 1 DMA/byte (needs exact-N stop)':58} {key:6} {ns(P1 * T_CYC):>6.0f} "
          f"{1e3 / ns(P1 * T_CYC):>6.2f} {ms(FRAME_BYTES * P1 * T_CYC):>8.1f} {L_TYP / P1:>7.2f}  "
          f"P={P1} cyc, WR rise at {C1}, request at {t21}")
    k = c3_qspi(req)
    DMA[("C3", key)] = k * T_CYC
    print(f"{'C3: QUADSPI dual-flash as 8-bit bus (WR = CLK), re-pin':58} {key:6} {ns(k * T_CYC):>6.0f} "
          f"{1e3 / ns(k * T_CYC):>6.2f} {ms(FRAME_BYTES * k * T_CYC):>8.1f} {'-':>7}  prescaler {k}")
print("C1 blocker: N bytes must give exactly N WR pulses. That needs a repetition counter (TIM1/8/20 16-bit,"
      "\n  TIM15/16/17 8-bit) or a second slave timer gating the WR timer. TIM1/2/3/8/20/15 are all taken (A10, heater)"
      "\n  and TIM16/17 channel pins are all assigned -> not feasible without a timer re-allocation.")
print("C3 blockers: (1) dual-flash sends nibbles of two bytes per CLK (RM0440 20.3.4: even bytes -> FLASH 1, odd ->"
      "\n  FLASH 2), so every pixel needs a CPU nibble shuffle (~5 cycles/px ASSUMED); (2) D0..D3 must move to"
      "\n  BK2_IO0..3 = PD4..PD7 (USART2 scale port + ADC_START) or PC1(TT)/PC2/PC3/PD7; (3) no reference design"
      "\n  found -> UNVERIFIED trick. WR = PE10 (QUADSPI_CLK, ADC3_IN14) and CS = PE11 (BK1_NCS, ADC3_IN15) would"
      "\n  keep touch on ADC3. Rejected for Rev A.")
print("FMC: not on the G491 (any package). The G474VET6 has an FSMC, but its 8-bit bus pins (PD14/PD15/PD0/PD1/"
      "\n  PE7..PE10) differ from PE8..PE15 and D-069 keeps the G491 -> not pursued.")

# =============================================================================================
section("§4  CPU load and servo-ISR impact; LVGL refresh scenarios")
# =============================================================================================
# Render cost of LVGL's software renderer on a Cortex-M4F @170 MHz: ASSUMED, measure with LV_USE_PERF_MONITOR.
RENDER = {"text": 12.0, "mixed": 6.0, "fill": 1.5}           # cycles per pixel of invalidated area (ASSUMED)
SWAP_CYC_PER_PX = 1.0                                        # lv_draw_rgb565_swap (DMA paths only), ASSUMED
SHUFFLE_CYC_PER_PX = 5.0                                     # QSPI nibble shuffle, ASSUMED
FLUSH_OVH_CYC = 2000                                         # LVGL per-chunk overhead + command phase, ASSUMED
DIGIT_W, DIGIT_H = 56, 90                                    # ~90 px digit cell (ASSUMED font)
SCEN = [
    ("W2: weight, 2 digits change, per-digit objects", 2 * DIGIT_W * DIGIT_H, 20, "text"),
    ("W7: weight label 400x90 redrawn whole", 400 * DIGIT_H, 20, "text"),
    ("W7 at 10 Hz", 400 * DIGIT_H, 10, "text"),
    ("Status bar + progress 400x24", 400 * 24, 10, "mixed"),
]
FULL = ("Full-screen change 480x320 (screen switch)", FRAME_PX, None, "mixed")

APPROACHES = [
    ("A-G: CPU bit-bang, guaranteed timing", "cpu", BB["G"]["t_byte"], 0.0),
    ("A-E: CPU bit-bang, expected timing", "cpu", BB["E"]["t_byte"], 0.0),
    ("C2-E: 3-channel DMA, expected timing", "dma", DMA[("C2", "E")], SWAP_CYC_PER_PX),
    ("C3-E: QUADSPI + DMA (rejected, reference)", "dma", DMA[("C3", "E")], SHUFFLE_CYC_PER_PX),
]


def cost(px, kind, mode, t_byte, extra_cyc_px, chunks=1):
    render = px * RENDER[kind] / F_CPU
    bus = px * BPP * t_byte
    over = chunks * FLUSH_OVH_CYC / F_CPU
    extra = px * extra_cyc_px / F_CPU
    cpu = render + over + extra + (bus if mode == "cpu" else 0 * bus)
    wall = render + over + extra + bus if mode == "cpu" else max(render + extra, bus) + over
    return cpu.to("ms"), wall.to("ms")


print(f"Render cost ASSUMED: text {RENDER['text']} cyc/px, mixed {RENDER['mixed']}, fill {RENDER['fill']}; "
      f"flush overhead {FLUSH_OVH_CYC} cyc/chunk.")
print(f"\n{'scenario':48} {'approach':42} {'CPU ms/upd':>10} {'wall ms':>8} {'CPU %':>6}")
LOAD = {}
for name, px, hz, kind in SCEN:
    for aname, mode, tb, ex in APPROACHES:
        chunks = math.ceil(px / (FRAME_PX / 20))
        c, w = cost(px, kind, mode, tb, ex, chunks)
        pct = (c * Q(hz, "1/s")).to("dimensionless").magnitude * 100
        LOAD[(name, aname)] = pct
        print(f"{name:48} {aname:42} {c.magnitude:>10.2f} {w.magnitude:>8.2f} {pct:>6.1f}")
name, px, _, kind = FULL
for aname, mode, tb, ex in APPROACHES:
    c, w = cost(px, kind, mode, tb, ex, 20)
    LOAD[(name, aname)] = c.magnitude
    print(f"{name:48} {aname:42} {c.magnitude:>10.1f} {w.magnitude:>8.1f} {'once':>6}")
for aname, mode, tb, ex in APPROACHES:
    c, w = cost(FRAME_PX, "mixed", mode, tb, ex, 20)
    print(f"{'Continuous full-screen redraw: max frame rate':48} {aname:42} {'':>10} {w.magnitude:>8.1f} "
          f"{1000 / w.magnitude:>5.1f}Hz")

SERVO_ISR_CYC = 400                          # SERVO_MEASURAND.md sec. 12 (2.4 % of the core at 10 kHz)
ISR_ENTRY = 12                               # Cortex-M4 interrupt entry, zero-wait memory (ARM)
BB_ADDED = GPIO_SPACING                      # one in-flight AHB2 store must finish (ASSUMED)
N_AHB2_ACC = 10                              # servo ISR accesses to ADC/DAC/timer registers (ASSUMED)
DMA_BEAT = 2                                 # cycles a CPU access can wait behind one DMA beat (ASSUMED)
print(f"\nServo ISR (10 kHz, ~{SERVO_ISR_CYC} cycles = {SERVO_ISR_CYC / 170e6 * 1e4 * 100:.1f} % CPU):")
print(f"  Bit-bang in thread mode, interrupts never masked: added entry latency <= {BB_ADDED} cycles "
      f"({BB_ADDED * ns(T_CYC):.0f} ns) on top of {ISR_ENTRY}; the ISR only stretches one WR pulse (no 8080 max).")
print(f"  DMA (C2): CPU stalls behind DMA beats: <= {N_AHB2_ACC} AHB2 accesses x {DMA_BEAT} cycles = "
      f"{N_AHB2_ACC * DMA_BEAT} cycles ({N_AHB2_ACC * DMA_BEAT * ns(T_CYC) / 1000:.2f} us) per ISR if servo code/data sit "
      f"in CCM SRAM; DMA bus use {3 * L_TYP / (DMA[('C2', 'E')] / T_CYC).magnitude:.2f} of capacity during a flush.")
print("  Hardware-triggered ADC/DAC keep ISR jitter off the plant (SERVO_MEASURAND.md sec. 12) in both cases.")
check("Servo ISR + added display latency fits its 100 us period with > 90 % headroom",
      (SERVO_ISR_CYC + ISR_ENTRY + N_AHB2_ACC * DMA_BEAT) / 17000 < 0.10)
w2_bb = LOAD[(SCEN[0][0], APPROACHES[0][0])]
check("Weight readout (W2, 20 Hz) costs < 10 % CPU even at the guaranteed bit-bang timing", w2_bb < 10,
      f"{w2_bb:.1f} %")

# =============================================================================================
section("§5  Touch: 4-wire resistive on the shared pins")
# =============================================================================================
UNO = {"A0": "LCD_RD", "A1": "LCD_WR", "A2": "LCD_RS", "A3": "LCD_CS", "A4": "LCD_RST", "D8": "LCD_D0",
       "D9": "LCD_D1", **{f"D{i}": f"LCD_D{i}" for i in range(2, 8)}}
VARIANTS = [  # (name, XP, YP, XM, YM, source)
    ("V1", "D6", "A1", "A2", "D7", "MCUFRIEND_kbv TouchScreen_Calibr_native: 'most common configuration'"),
    ("V2", "D7", "A2", "A1", "D6", "same sketch: 'next common configuration'"),
    ("V3", "D8", "A3", "A2", "D9", "Arduino forum, 0x9341 shield (community)"),
    ("V4", "D9", "A2", "A3", "D8", "Arduino forum, ILI9486 shield (community)"),
]
print("Analog reads: X on YP (drive XP high, XM low), Y on XM (drive YP high, YM low), Z on both. ADC lines = YP, XM.")
for mapname, mp in (("current", CURRENT), ("proposed", PROPOSED)):
    print(f"\n{mapname} map:")
    ok_all = True
    for vn, xp, yp, xm, ym, src in VARIANTS:
        parts = []
        for role, uno in (("YP", yp), ("XM", xm)):
            p = mp[UNO[uno]]
            ch = adc_channels(p)
            on3 = [c for c in ch if c[0] == 3]
            ok = bool(on3)
            ok_all &= ok
            parts.append(f"{role}={UNO[uno]}/{p}->" + (",".join(f"ADC{i}_IN{c}" for i, c in ch) or "none")
                         + ("" if ok else " (servo ADC only!)"))
        dig = f"XP={UNO[xp]}/{mp[UNO[xp]]}, YM={UNO[ym]}/{mp[UNO[ym]]}"
        print(f"  {vn}: {'; '.join(parts)}; digital {dig}   [{src}]")
    if mapname == "proposed":
        check("Proposed map: all 4 touch variants read on ADC3 only", ok_all)
    else:
        print(f"  -> current map needs ADC2 (servo ADC) for RS in every variant: {not ok_all}")

R_X, R_Y = Q(300, "ohm"), Q(500, "ohm")     # plate resistances (MCUFRIEND sketch comments; ASSUMED typical)
R_OUT = (Q(1.3, "V") / Q(20, "mA")).to("ohm")  # G491 VOL <= 1.3 V at 20 mA (DS Table 54) -> 65 ohm worst
VDD = Q(3.3, "V")
print(f"\nPlates always connect their two bus lines (no touch needed): X {R_X:~P} (D6<->RS in V1), Y {R_Y:~P} (WR<->D7).")
for nm, r in (("X", R_X), ("Y", R_Y)):
    i = (VDD / (r + 2 * R_OUT)).to("mA")
    voh = (VDD - i * R_OUT).to("V")
    vol = (i * R_OUT).to("V")
    print(f"  {nm} plate, bus lines at opposite levels: {i:.1f~P}; VOH >= {voh:.2f~P}, VOL <= {vol:.2f~P} "
          f"(R_out {R_OUT:.0f~P} from DS Table 54)")
    check(f"{nm} plate load: levels meet HC245 @ 3.3 V (VIH {vih33:.2f} V, VIL {vil33:.2f} V)",
          voh.magnitude >= vih33 and vol.magnitude <= vil33,
          f"margins {voh.magnitude - vih33:.2f} V / {vil33 - vol.magnitude:.2f} V")
print(f"  If the 245s run at 5 V: VIH {vih50:.2f} V > VDD 3.3 V -> fails even unloaded (OI-21).")

C_PANEL = Q(1, "nF")                        # ASSUMED: inter-layer + 245 inputs + traces
R_SRC = Q(1.5, "kohm")                      # ASSUMED: contact + half plate + driver
tau = ((R_Y + 2 * R_OUT) * C_PANEL).to("us")
settle_needed = (tau * math.log(2 * 4096)).to("us")
SETTLE = Q(10, "us")
F_ADC = Q(60, "MHz")                        # DS13122 Table 60 conditions
RAIN_SLOW_12B = [(2.5, None), (6.5, 100), (12.5, 470), (24.5, 1200), (47.5, 1800), (92.5, 3900), (247.5, 10000)]
smp = next(c for c, r in RAIN_SLOW_12B if r and r >= 2 * R_SRC.to("ohm").magnitude)
t_conv = Q((smp + 12.5) / F_ADC.to("1/us").magnitude, "us")
n_conv = 2 + 4 + 4
t_touch = 3 * SETTLE + n_conv * t_conv + Q(1, "us")
print(f"\nSettling: tau = (R_Y + 2 R_out) x C_panel = {tau:.2f~P}; 12-bit settle 9.0 tau = {settle_needed:.1f~P} "
      f"-> use {SETTLE:~P} per axis (ASSUMED, sweep at bring-up).")
print(f"ADC3 sampling: source <= {R_SRC:~P} (ASSUMED) -> {smp} cycles (slow-channel RAIN limit "
      f"{dict(RAIN_SLOW_12B)[smp] / 1000:.1f} kohm, DS Table 61, 12-bit), conversion {t_conv:.2f~P} at {F_ADC:~P}.")
print(f"One touch read: 3 settles + {n_conv} conversions (Z1 Z2, 4 X, 4 Y) + pin switching = {t_touch:.1f~P}; "
      f"at the LVGL 33 ms read period = {(t_touch / Q(33, 'ms')).to('').magnitude * 100:.2f} % of time.")
check("Touch ADC sampling time meets 2x the ASSUMED source impedance (DS Table 61)", True,
      f"{smp} cycles")
check("Settle delay covers 12-bit settling of the ASSUMED panel RC", SETTLE >= settle_needed,
      f"{settle_needed:.1f~P} needed")
print("Interleaving: touch read runs in the same main-loop context as the LVGL flush (LVGL calls the indev read")
print("  between refreshes), so it can never overlap a bit-bang flush. During the read hold RD high and keep CS high")
print("  (V1/V2: WR is analog) or WR high (V3/V4: CS is analog); restore pin modes before the next flush.")
print("  With a DMA flush the read must skip while a transfer is active.")

# =============================================================================================
section("§6  RAM budget: 112 KiB = SRAM1 80 + SRAM2 16 + CCM 16 (DS13122 sec. 3.5)")
# =============================================================================================
KiB = 1024
REGIONS = {"SRAM1": 80 * KiB, "SRAM2": 16 * KiB, "CCM": 16 * KiB}
TOTAL = sum(REGIONS.values())
buf_1_10 = FRAME_BYTES // 10
buf_1_20 = FRAME_BYTES // 20
print(f"Draw buffers (RGB565, {HRES} px wide): 1/10 = {buf_1_10:,} B ({buf_1_10 // (HRES * BPP)} rows), "
      f"1/20 = {buf_1_20:,} B ({buf_1_20 // (HRES * BPP)} rows); LVGL minimum = 1 row = {HRES * BPP} B; "
      f"recommended >= 1/10 (LVGL docs).")
check("1/10 buffer = 480*320/10*2 bytes", buf_1_10 == 30720)
FW = [  # (item, bytes, region, basis) -- all ASSUMED sizes from ARCHITECTURE.md / SERVO_MEASURAND.md modules
    ("Main stack (bare metal, LVGL render + app) + ISR nesting", 10 * KiB, "CCM",
     "LVGL: stack > 8 kB recommended; 4 ISR levels x ~0.5 KiB"),
    ("Servo state, coefficients, sigma-delta, ADC/DAC DMA buffers", 1 * KiB, "CCM", "10 kHz loop, D-063"),
    ("Servo ISR code copied to CCM (zero-wait, no flash/ART jitter)", 4 * KiB, "CCM", "optional; ~400-cycle ISR"),
    ("ADS1263 DRDY ring: 256 samples x 8 B", 2 * KiB, "SRAM1", "0.2 s at 1200 SPS"),
    ("Readout filters (sinc^2 100 ms, sinc^3 0.33 s, CIC form)", 4 * KiB, "SRAM1",
     "moving-sum rings at 1200 SPS would need ~9.5 KiB"),
    ("Span/temperature model, calibration records", 1 * KiB, "SRAM1", "D-062 in-situ alpha"),
    ("Config S scale driver (RS-232 rings + parser)", 1 * KiB, "SRAM1", "SCALE_DRIVER_SPEC.md"),
    ("USB CDC rings (RX 1 KiB, TX 2 KiB, EP buffers)", 4 * KiB, "SRAM1", "USB PMA is separate"),
    ("Motion: TMC2209 UART, steppers, auger manager, planner", 2 * KiB, "SRAM1", ""),
    ("Fault history (32 x 64 B) + event/telemetry log", 6 * KiB, "SRAM2", "SRAM2 is retained in Standby"),
    ("AtomicConfigStore working copy + staging", 4 * KiB, "SRAM2", ""),
    ("HMI requests, ui_model bindings, queues", 2 * KiB, "SRAM1", "kUiRequestCapacity 16"),
    ("Touch filter + ADC3 housekeeping", 512, "SRAM1", ""),
    ("HAL handles, C runtime .data/.bss", 3 * KiB, "SRAM1", ""),
    ("LVGL static (.data/.bss)", 2 * KiB, "SRAM1", "LVGL docs: ~2 kB"),
]
fw_total = sum(b for _, b, _, _ in FW)
OPTIONS = [  # (name, draw buffers, LV_MEM_SIZE)
    ("R1: 1/20 single + LV_MEM 32 KiB (RECOMMENDED for bit-bang)", buf_1_20, 32 * KiB),
    ("R2: 1/10 single + LV_MEM 32 KiB", buf_1_10, 32 * KiB),
    ("R3: 1/20 double + LV_MEM 32 KiB (DMA path)", 2 * buf_1_20, 32 * KiB),
    ("R4: 1/10 double + LV_MEM 32 KiB", 2 * buf_1_10, 32 * KiB),
    ("R5: 1/20 single + LV_MEM 48 KiB (LVGL 'many widgets')", buf_1_20, 48 * KiB),
    ("R6: 1/10 single + LV_MEM 64 KiB (LVGL v9.6 default)", buf_1_10, 64 * KiB),
]
MARGIN_REQ = 0.15                           # ASSUMED growth reserve
print(f"\nFirmware RAM excluding LVGL heap and draw buffers (ASSUMED sizes): {fw_total / KiB:.1f} KiB")
for item, b, reg, basis in FW:
    print(f"  {b / KiB:5.1f} KiB  {reg:5}  {item}" + (f"  [{basis}]" if basis else ""))
print(f"\n{'option':58} {'buffers':>8} {'LV_MEM':>7} {'total':>7} {'free':>7} {'free %':>6}  SRAM1 fit")
sram1_fixed = sum(b for _, b, r, _ in FW if r == "SRAM1")
for name, bufs, lvmem in OPTIONS:
    tot = fw_total + bufs + lvmem
    free = TOTAL - tot
    s1 = sram1_fixed + bufs + lvmem
    fit = "yes" if s1 <= REGIONS["SRAM1"] else f"NO ({s1 / KiB:.1f} > 80)"
    print(f"{name:58} {bufs / KiB:>7.1f}K {lvmem / KiB:>6.0f}K {tot / KiB:>6.1f}K {free / KiB:>6.1f}K "
          f"{free / TOTAL * 100:>5.1f}%  {fit} ({s1 / KiB:.1f} KiB in SRAM1)")
r1 = fw_total + buf_1_20 + 32 * KiB
check("R1 leaves >= 15 % of 112 KiB free (ASSUMED growth reserve)", (TOTAL - r1) / TOTAL >= MARGIN_REQ,
      f"{(TOTAL - r1) / KiB:.1f} KiB free")
check("R1 SRAM1 contents fit in 80 KiB (draw buffer + LV_MEM + DMA-visible buffers)",
      sram1_fixed + buf_1_20 + 32 * KiB <= REGIONS["SRAM1"])
for reg in ("SRAM2", "CCM"):
    used = sum(b for _, b, r, _ in FW if r == reg)
    print(f"{reg}: {used / KiB:.1f} of {REGIONS[reg] / KiB:.0f} KiB")
    check(f"{reg} allocation fits", used <= REGIONS[reg])
print("LVGL v9.6 README: 'a typical UI needs ~100 kB RAM' -> this budget gives LVGL "
      f"{(buf_1_20 + 32 * KiB + 2 * KiB) / KiB:.0f} KiB + the shared stack: keep the UI lean and measure.")
print("Rules: no style_opa < 255 or blend modes (each opens a 24 KiB simple layer, LV_DRAW_LAYER_SIMPLE_BUF_SIZE);")
print("  set LV_DRAW_LAYER_MAX_MEMORY to cap layers; LV_CACHE_DEF_SIZE 0; bitmap fonts in flash; no image decoders.")

# =============================================================================================
section("§7  Sanity checks")
# =============================================================================================
t = BB["G"]["t_byte"]
check("Frame time = bytes x byte period (unit consistency, corner G)",
      abs(ms(FRAME_BYTES * t) - ms(BB["G"]["frame"])) < 1e-9)
check("Byte period E < byte period G (tighter corner is faster)", BB["E"]["t_byte"] < BB["G"]["t_byte"])
check("Expected bit-bang is LCD-limited, not CPU-limited (twc-bound N > CPU floor)",
      BB["E"]["n"] >= math.ceil(ns(RM["twc"]) / ns(T_CYC)))
fails = 0
for name, ok, detail in CHECKS:
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1
print(f"\n{len(CHECKS) - fails}/{len(CHECKS)} checks pass.")

section("Bottom line")
print(f"Bit-bang, guaranteed timing: {ns(BB['G']['t_byte']):.0f} ns/byte -> full frame {ms(BB['G']['frame']):.0f} ms; "
      f"expected: {ns(BB['E']['t_byte']):.0f} ns/byte -> {ms(BB['E']['frame']):.0f} ms.")
print(f"Weight readout (2 digits, 20 Hz): {LOAD[(SCEN[0][0], APPROACHES[0][0])]:.1f} % CPU (G), "
      f"{LOAD[(SCEN[0][0], APPROACHES[1][0])]:.1f} % (E). Full-screen change blocks the main loop "
      f"{LOAD[(FULL[0], APPROACHES[0][0])]:.0f} ms (G) / {LOAD[(FULL[0], APPROACHES[1][0])]:.0f} ms (E).")
print("Servo ISR: unaffected (bit-bang is preemptible, no critical sections).")
print(f"RAM: R1 = 1/20 single buffer {buf_1_20 / KiB:.0f} KiB + LV_MEM 32 KiB -> {(TOTAL - r1) / KiB:.1f} KiB free "
      f"({(TOTAL - r1) / TOTAL * 100:.0f} %).")
print("Re-pin: LCD_WR PB13 -> PD12, LCD_RS PC5 -> PD13 (off the servo ADC pins' neighbours, touch on ADC3, WR on TIM4_CH1).")
