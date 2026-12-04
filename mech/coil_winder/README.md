# Coil winder: printed jig for the EMFC coil (4 × AWG 37 in hand)

Status: **PROPOSED** (D-070: hand-wound coil on a printed winding jig, CONFIRMED). This is tooling, not part of the weighing cell, so printed parts are allowed (D-004 covers the cell only). The coil's bobbin is never printed.

The engineering behind the numbers is in [`docs/phase2/COIL_WINDING.md`](../../docs/phase2/COIL_WINDING.md) and [`analysis/coil_winding.out.txt`](../../analysis/coil_winding.out.txt).

![overview](exports/coil_winder_overview.png)

## What it is
- **Mandrel.** A NEMA17 drives an Ø8 mm shaft directly through a 5×8 coupling. The shaft runs in two 608 bearings in the headstock.
  - A printed **arbor** bolts to an 8 mm rigid flange coupling. Its hub doubles as a **handwheel**, the hand-crank fallback.
  - A printed **C-ring sleeve** sits on the arbor's 1:10 taper. Three M4 pull screws draw it up the taper and expand it into the bobbin bore. Three push screws release it (taper-lock principle), so the bobbin is supported over its full length and the mandrel collapses for removal.
  - A **tailstock** 608 live centre supports the free end. It slides 45 mm back for loading.
- **Cheeks.** Two identical split rings clamp the insulated bobbin and set the 7.14 mm winding width; a printed gauge sets the spacing. The near (bracket-side) cheek's bore groove lets the four start leads out onto the bobbin extension, so they never run under the winding. A rim notch marks the lead angle.
- **Traverse.** A NEMA17 with a T8×2 lead screw and anti-backlash nut drives a carriage on two stacked Ø8 rods (2 × LM8UU). The carriage carries the **guide head**: a comb of five Ø1 mm hardened pins keeps the four wires in A-C-B-D order, and a Ø3 mm lay bar flattens them into a ribbon about 28 mm from the lay point.
- **Wire supply.**
  - Four spool stands pay off over the end (the spool doesn't turn, so nothing overruns on a stop).
  - Each wire passes a balloon eyelet, then a **felt-pad tensioner** set by a spring and an indexed knob.
  - The stepped peg takes commercial spools (5/8 in bore) or the printed payoff spools, which you can fill from one bulk spool using the jig itself.
- **Controller.** An Arduino Uno with a CNC Shield V3 and two TMC2209 drivers (A4988/DRV8825 also work), on 12 V from the bench supply.
  - Three panel buttons: START, PAUSE and STOP.
  - Serial UI and status at 115200 baud.

## Files
| File | What |
|---|---|
| `params.py` | All dimensions (coil, wire, bobbin, jig, standard parts). Shared with `analysis/coil_winding.py` |
| `coil_winder.py` | build123d model. Run: `.venv-cad/Scripts/python mech/coil_winder/coil_winder.py` |
| `render_overview.py` | Overview PNG. Run: `.venv/Scripts/python mech/coil_winder/render_overview.py` |
| `exports/*.stl` | One STL per printed part, in print orientation |
| `exports/coil_winder_parts.3mf` | All printed parts, one object each, unarranged (arrange in Bambu Studio) |
| `exports/coil_winder_asm.step` | Assembly: printed parts plus stand-ins for motors, rods, shaft, couplings, bobbin and coil |
| `exports/parts_report.txt` | Bounding boxes, bed-fit and clearance checks |
| `fw/coil_winder_fw/coil_winder_fw.ino` | Arduino sketch (original code) |

## Printed parts (Bambu X2D, all fit 256 × 256 × 260 mm)
Use PETG throughout; the controller tray can also be ASA. ESD-safe filament isn't needed because no powder is involved. Use a smooth PEI plate for the cheeks so their winding faces come out flat and glossy.

| Part | Qty | Orientation | Layer / walls / infill | Notes |
|---|---|---|---|---|
| base | 1 | flip in the slicer: top face on the bed, ribs up | 0.2 / 4 / 25 % gyroid | 242 × 125 mm. M4/M5 heat-set inserts from below |
| headstock | 1 | standing on its base face | 0.2 / 5 / 40 % | 608 seats: tree supports, build-plate only. Press the bearings in square |
| brg_spacer | 2 | flat | 0.12 / 100 % | Inner-race spacers |
| arbor | 1 | hub down, axis vertical | 0.12 / 6 / **100 %** | Stiff taper, no supports. Ream the tailstock socket to 8.0 mm |
| sleeve | 1 | flange down | 0.12 / 6 / **100 %** | No supports. Clean the slit faces |
| cheek_half | 4 | winding face down, smooth plate | 0.12 / 5 / 60 % | Two per cheek; M3 × 16 + nut each side |
| cheek_gauge | 1 | flat | 0.08–0.12 / 100 % | Micrometer it and sand to 7.14 ± 0.02 mm |
| tailstock | 1 | foot down | 0.2 / 5 / 40 % | Seat-top supports only |
| trav_motor_end, trav_idler_end | 1 + 1 | foot down | 0.2 / 5 / 40 % | Rods press into blind sockets |
| carriage | 1 | lay on its −Y face | 0.16 / 5 / 50 % | LM8UU bores bridge; zip-tie the bearings. M3 inserts for the T8 nut |
| guide_head | 1 | on its side | 0.12 / 5 / 60 % | Ream the comb holes 1.0 mm and the lay-bar hole 3.0 mm |
| tension_bar | 1 | on its back | 0.2 / 4 / 25 % | Bolts to the base's rear inserts |
| tensioner_body / presser / knob | 4 each | upright / flat / flat | 0.16 / 4 / 40 %; presser and knob 100 % | Eyelet seats take 4 mm PTFE tube or 4 mm-shank ceramic eyelets |
| spool_stand | 4 | base down | 0.2 / 4 / 20 % | Supports under the balloon arm |
| payoff_spool | 4 (optional) | flange down | 0.2 / 3 / 20 % | Only if you re-spool from one bulk spool. Smooth the flange lips |
| bobbin_former | 1 | handle down | 0.12 / 4 / 40 % | Steps Ø32/31/30/29 for forming the rolled bobbin |
| controller_tray | 1 | floor down | 0.2 / 3 / 15 % | Uno R3 hole pattern; three 12 mm buttons in front |

About 0.85 kg of PETG in total.

## BOM
Prices are USD. Items marked [DS] were checked on a distributor page on 2026-11-22. Everything else is a typical hobby-market price [ASSUMED]; check it before buying.

| Item | Qty | Source / part | Price |
|---|---|---|---|
| **Coil materials** | | | |
| AWG 37 magnet wire, single build, solderable polyurethane MW 79-C, 155 °C | 1 × 8 oz (2408 m) or 4 × 2 oz | Remington Industries **37SNSP.5** (Zoro $25.59) or 37SNSP.125 (from $12.84) [DS]. Natural colour only | 26 |
| Low-viscosity RT-cure epoxy, NASA low outgassing | 1 lb kit | **EPO-TEK 301** (TestEquity 301-1LB, $99–110 listed; ask for a smaller kit) [DS] | 105 |
| Al sheet 0.012 in (0.30 mm), **6061-O** (annealed) | 1 roll | McMaster-Carr aluminium rolls, 6061-O, 6 in wide [DS listing, price not retrieved] | ~40 |
| Polyimide film, 25 µm (1 mil), **no adhesive** | 1 sheet | Any Kapton HN 1 mil sheet | ~12 |
| Polyimide tape, 1 mil, silicone adhesive (cheek release faces, temporary holds) | 1 roll | 3M 5413 or equivalent | ~10 |
| PTFE thread-seal tape; paste wax or PVA mould release; isopropanol; lint-free wipes | — | hardware store | ~12 |
| **Jig hardware** | | | |
| NEMA17 stepper, 40 mm, 1.5–1.7 A (17HS4401 class) | 2 | StepperOnline or similar | 25 |
| T8 lead screw 150 mm, **lead 2 mm** (single start), with POM anti-backlash flange nut | 1 | 3D-printer suppliers | 10 |
| Ø8 mm h6 linear rod, 200 mm (two traverse rods; mandrel shaft 80 mm and tailstock pin 25 mm cut from the third) | 3 | | 12 |
| LM8UU linear bearing | 2 | | 3 |
| 608-2RS bearing | 4 | | 5 |
| Flexible coupling 5 × 8 mm | 2 | | 6 |
| Rigid flange coupling, 8 mm bore (Ø22 flange, 4 × M3 on PCD 16) | 1 | | 4 |
| Shaft collar, 8 mm | 2 | | 4 |
| Arduino Uno R3 | 1 | the user's | 0 |
| CNC Shield V3 | 1 | | 8 |
| TMC2209 step-stick (standalone mode) | 2 | BTT or FYSETC | 14 |
| Momentary push buttons, 12 mm panel | 3 | | 5 |
| Heat-set inserts M3 × 5.7 (~20), M4 × 8.1 (~16), M5 × 9.5 (2) | — | Ruthex-type assortment | 10 |
| Screws/nuts: M3 × 8/12/16, M4 × 12/20, M5 × 16, washers | — | assortment | 10 |
| Wire guides: ceramic eyelets, 4 mm shank (12), **or** offcuts of the Bambu 4 mm PTFE tube | 12 | | 8 / 0 |
| Comb pins: Ø1.0 × 12 mm hardened steel dowel pins (5); lay bar Ø3 × 20 mm dowel pin (1) | 6 | | 5 |
| Adhesive felt pads, 3 mm | 1 sheet | furniture pads | 5 |
| Compression springs, Ø6 × 0.4–0.5 wire × 15–20 mm | 4 | assortment | 8 |
| 100 nF film capacitor (inductance check), 1 MΩ resistor (insulation check) | 1 + 1 | | 1 |
| PETG filament | ~0.85 kg | | 17 |
| **Total** | | coil materials ~205, jig ~165 | **~370** |

The epoxy is the largest single cost. A cheaper low-viscosity RT epoxy with Tg ≥ 60 °C and published outgassing data is acceptable if the user prefers (see COIL_WINDING.md §4).

## Assembly (short)
1. **Base.** Melt the heat-set inserts into the base from below, at the marked holes. Bolt down the headstock (4 × M4), the traverse end blocks (4 × M4) and the tailstock (2 × M5 through its slot).
2. **Headstock.**
   - Press both 608s in. Slide the 80 mm shaft through: rear collar, spacer, bearing, bearing, spacer, then the flange coupling, with its hub against the front spacer.
   - Tighten the collar so the shaft has no end play.
   - Fit the NEMA17 to the rear plate (4 × M3) with the 5 × 8 coupling.
3. **Arbor.** Bolt it to the flange coupling (4 × M3 into its inserts). Check the runout of the taper with a dial indicator or calipers against a fixed block; aim for ≤ 0.05 mm.
4. **Sleeve.**
   - Fit the sleeve over the taper and thread 3 × M4 × 20 pull screws through the flange into the hub. Put 3 × M4 × 12 push screws in the flange inserts.
   - Wrap the sleeve with **one layer of PTFE tape**: it is the release layer and bridges the slit.
5. **Traverse.**
   - Press the rods into the end blocks with the carriage (LM8UU, zip-tied) on them.
   - Fit the T8 screw to the motor with the 5 × 8 coupling, and the nut to the carriage (4 × M3).
   - Fit the guide head on the carriage (2 × M3 in slots) and set the comb height to the coil mid-build height, AXIS_H + 18 mm.
   - Press the 5 comb pins and the lay bar in.
6. **Tailstock.** Press the 25 mm Ø8 pin into the 608. Slide the tailstock until the pin enters the arbor socket, then tighten.
7. **Supply.**
   - Bolt the tension bar to the base's rear edge and the four tensioners to the bar. Fit the eyelets or PTFE stubs, stick felt pads on the platform and the presser, then fit the spring and the knob screw (M4 × 25, head pressed into the knob).
   - Put the spool stands behind the bar, about 150 mm away, in the order A C B D from left to right as seen by the operator.
8. **Electronics.**
   - Mount the Uno and CNC Shield in the tray. Mandrel motor on X, traverse on Y.
   - Microstep jumpers for 1/16:
     - A4988: MS1 + MS2 + MS3 on.
     - TMC2209: MS1 + MS2 on, MS3 off (that position lands on PDN/UART on most modules).
     - DRV8825: set `MICROSTEPS_M/T 32` and fit all three jumpers.
   - Buttons to A2 (START), A1 (PAUSE), A0 (STOP) and GND.
   - 12 V from the bench supply into the shield's screw terminal, current limit 1.5 A.
   - Set the driver current to about 0.7 A. For a BTT TMC2209, Vref ≈ 1.0 V (check your module's formula).

## Firmware upload
- **Arduino IDE.** Open `fw/coil_winder_fw/coil_winder_fw.ino`, select board *Arduino Uno*, and upload.
- **PlatformIO.** Copy the .ino into `src/main.cpp` of a project with `platform = atmelavr`, `board = uno`, `framework = arduino`.

It compiled cleanly in that setup: 13.2 kB flash, 601 B RAM, no warnings at `-Wall -Wextra`. It has not yet been run on hardware.

Edit the parameters at the top or set them over serial. Opening the serial monitor resets the Uno, so open it **before** you start. The sketch saves a CRC-checked checkpoint at every pause, stop and layer reversal; after an unexpected reset, `c` restores it.

## Operation (summary; the full procedure is in COIL_WINDING.md §5)
1. **First power-up.** `?` prints status. Check the directions with jogs:
   - `j 90` must move the coil top toward you, with the traverse following toward the far cheek.
   - Otherwise set `INVERT_M_DIR` / `INVERT_T_DIR` in the sketch.
2. **Measure the wire OD.** Wind 10 ribbon turns tightly on a scrap rod and measure the length L: OD = L / 40. Enter it with `d <mm>`.
3. **Load the bobbin.** Mount the insulated bobbin, set the cheeks with the gauge, thread the four wires (comb order A C B D), anchor the start leads, and set the tension to 35 gf (§5).
4. **Zero.** Jog the traverse (`T ±um`) until wire A touches the near cheek, then `z`. Set `n 292`, `v 30` for the first layer, then press START.
5. **Test section and mid-check.**
   - The firmware pauses after layer 3 (test section): measure the OD and set N per COIL_WINDING.md §5.
   - It pauses again after layer 10 (mid-check).
   - Use `+`/`-` to trim the pitch live if gaps or overlaps appear; `v 60` once the lay is stable.
6. **Finish.** At the target the firmware stops exactly at N turns. Secure the finish leads before you release anything.
7. **Gel.** `R 3` rotates at 3 rpm while the epoxy gels; `x` stops it.
8. **Hand crank.** `e` disables the motors so you can turn the handwheel by hand, e.g. for lead handling. An optional slot sensor on D11 counts hand turns.

**E-stop:** switch off the bench-supply output. The STOP button is a controlled, ramped stop.
