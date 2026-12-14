# CT62 Slot Shuttle | Rev A.1 hardware review

**Commit** `c65141dd7fc0ffcd1570978f54dbf6b4f91788ab` · **Reviewed** 13 December 2026 · **KiCad** 10.0.6

**Recommendation — revise before ordering the five prototypes.** The critical rev A power-path defect is fixed. I would hand-route the USB pair and the power distribution, decide what should happen during a slow source transition, and regenerate the fit-test sheet before ordering. I found no demonstrated critical defect in A.1.

The review used an archive of the specified commit. I recorded the findings before reading the A.1 dispositions. Paths below are relative to `hardware/` unless stated otherwise. PCB line numbers refer to the committed file. Measurements follow routed track centrelines between pad centres, exclude via barrel length and count vias separately. They are layout measurements, not signal-integrity or thermal simulations.

## Critical

None established. The TPS2116 replaces the two permanently enabled LM66100 switches. U4 pins 3 and 5 are on panel 3V3, pin 6 is on the USB regulator output, pins 2 and 7 supply the load, and pin 4 senses the panel divider. That is the [TI priority configuration, §§5 and 7.6.1](https://www.ti.com/lit/ds/symlink/tps2116.pdf). The two regulators no longer have rev A's permanent low-resistance connection.

## Important

### I1. The handoff can keep the radio on an undervoltage supply while USB is available

**Files** — `tools/gen_sch.py:62–70,125–126`, `tools/check_design.py:9–11,52–58`, project spec §6, `progress.md:85`.

**Evidence** — The divider calculation is correct for reference and resistor tolerances. R12 = 180 kΩ, R13 = 100 kΩ and 1% parts give 2.543–3.063 V using the 0.92–1.08 V PR1 limits. Nominal is 2.80 V. The checker accepts a lower bound of 2.50 V. With valid USB power and a slowly falling panel supply, a low-threshold unit can keep VIN1 selected at 2.60 V. A rising panel can likewise take priority too early. This can last for the duration of a slow ramp. There is also a break-before-make interval. At 170 mA, 6.2 µs and an ideal 22 µF, the illustrative additional drop is 48 mV. The 6.2 µs figure is typical at TI's test conditions. Actual effective capacitance, handoff time and load are unknown.

[Heltec table 3.2.1](https://resource.heltec.cn/download/HT-CT62/HT-CT62%28Rev1.1%29.pdf#page=8) gives a 2.7 V module minimum. [Espressif's recommended operating conditions](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf#page=55) start at 3.0 V. The [TPS2116 data sheet, §§6.5–6.6 and 7.6.1](https://www.ti.com/lit/ds/symlink/tps2116.pdf) also specifies PR1 leakage and the switching gap. The ledger acknowledges possible brownout. The spec does not require uninterrupted hot switching, so this is a recovery and reliability risk.

**Fix** — If USB must keep the radio running, use an accurate power-good signal or a supervisor with hysteresis to control source selection. The PR1 reference tolerance alone makes it impossible for a fixed divider to ensure both a 3.0 V lower trip limit and selection by 3.2 V. If a reset is acceptable, qualify EN with a supervisor or otherwise verify clean reset and recovery. Record that behaviour in the spec and checker. Sweep panel voltage both ways with USB attached, at idle and under load, and scope U1.12 and EN. Confirm that R12/R13 are ordered as 1% parts.

### I2. The primary USB flashing path is routed as two independent signals

**Files** — `ct62-slot-shuttle.kicad_pcb:11632–12016`, `tools/gen_pcb.py:24–27`, `tools/route_io.py:7–19`.

**Evidence** — Polarity is right for either plug orientation. In the routed board, D+ first goes toward the connector mouth, crosses the board end, then returns past J11. D− leaves by a different route. At Y = 105 mm, their back-layer centrelines are 6.54 mm apart. Both protection pins are reached by branches. From the D+ junction at (100.2013, 93.6437) to U2.1 the track is about 4.0 mm. The D− branch from (99.9523, 95.7868) to U2.2 is about 2.6 mm.

| Connector to module | Routed length | Layer changes |
|---|---:|---:|
| J2.A6 → U1.18 D+ | 55.01 mm | 4 |
| J2.A7 → U1.17 D− | 42.74 mm | 2 |
| J2.B6 → U1.18 D+ | 55.79 mm | 4 |
| J2.B7 → U1.17 D− | 41.88 mm | 2 |

The main concerns are separation, return paths and ESD branching. I cannot infer that full-speed USB will fail. [Espressif's USB layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html) recommends parallel routing with a continuous reference. [TI's TPD2E2U06 layout guidance](https://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf#page=11) favours short, direct protection paths.

**Fix** — Route J2 to U2 first, continuing each signal from its respective clamp pad. The DCK package has one pad per channel. Route the pair together over continuous ground with nearby return vias at transitions. Move U2 or adjacent passives if needed. Lock the routes before autorouting other nets and verify the final imported copper. Test cold enumeration, recovery and repeated flashing with both cable orientations.

### I3. The module supply and bypass routes take long detours

**Files** — `ct62-slot-shuttle.kicad_pcb:10343–10471,10663–11055,12447`, `tools/route_io.py:7–18`, `tools/gen_pcb.py:29–36,43`.

**Evidence** — The power net class requests 0.40 mm. From U4 VOUT to U1.12 the routed path is about 60.38 mm, including 52.70 mm at 0.15 mm width. It travels down the left and across the bottom of the module. C1 and C2 are close to U1. However, C6.1 and U4.3 are just 1.46 mm apart geometrically and connected by about 10.66 mm of trace. C8.1 reaches U6.6 through about 31.36 mm of trace and four vias. These detours add impedance to supply and bypass paths. The evidence does not show a trace-current overload. [TI, TPS2116 §9](https://www.ti.com/lit/ds/symlink/tps2116.pdf#page=17) recommends short, wide connections and close bypassing.

**Fix** — Hand-route U4 supply paths and local bypass loops before the general routing pass. Use wider copper outside short pin escapes. Give each translator supply a short route to its bypass capacitor, adding local capacitors where sharing creates a long loop. Preserve U1's local bulk and high-frequency capacitors. Measure at the module as well as the mux.

![USB and supply paths extracted from the committed PCB](ct62-a1-routes.png)

### I4. The physical fit test still exercises rev A's custom module lands

**Files** — `tools/make_fit_test.py:5–11`, `fit-test/fit-test.kicad_pcb:90,237`, `tools/check_lib.py:12–23`, `tools/gen_pcb.py:23`, `ct62-slot-shuttle.kicad_pcb:2008–2011`.

**Evidence** — The fixture and library test load the custom 1.8 × 0.8 mm lands at ±8.79 mm. Production now uses the stock Heltec footprint rotated +90°, giving 1.5 × 1.0 mm lands at ±8.89 mm. Pitch and numbering agree. The old sheet still checks pitch and approximate orientation, but it cannot validate the production lands.

**Fix** — Copy the actual U1 and J1 footprints and rotations from the production board into the test generator. Regenerate the 1:1 PDF and update the pin-1 instructions. Check all 22 transformed pad positions and dimensions against the production PCB.

## Minor

### M1. Additional design faults pass the regression checker

**Files** — `tools/check_design.py:40–66,71–102,104–132`, `tools/test_checks.py`.

**Evidence** — All 25 supplied mutations were caught. I then made 12 independent changes to fresh in-memory copies of the exported netlist model. Each returned an empty failure list from `run_model()`. These are checker gaps. They are absent from the reviewed board.

| Group | Additional mutations that passed |
|---|---|
| USB | Swap U1.17/18, swap J2.B6 and J2.A5, swap U2.2 and U2.3, change R5 to 51 kΩ |
| Power | Remove F1, change F1 to 0 Ω, move U3.5 to VBUS_F, move U1.12 to VBUS_F |
| Bias and capacitors | Change R2 or R11 to 0 Ω, C1 to 100 nF or C5 to 1 pF |

**Fix** — Assert endpoint membership and pin assignments from connector to load, fuse presence and value, both CC resistors, correct clamp ground and explicit allowed bias and capacitor values. Use lower as well as upper resistance bounds. Add these cases to the negative suite. The component package alone cannot establish effective capacitance.

### M2. Three orientation graphics still intersect via drills

**Files** — `tools/gen_pcb.py:155–168,181–192`, `tools/check_board.py:68–77`, `ct62-slot-shuttle.kicad_pcb:8578–8623,9759,9815,11879`.

**Evidence** — The two pin-1 dots contain drill centres at (90.088, 92.2314) and (109.8695, 92.2159). The triangle contains a third at (97.45, 109.45). The exclusion code only handles text. Both sides are tented and the dots remain identifiable, so this is a marking-quality issue.

**Fix** — Include filled silkscreen shapes in the via exclusions, or move the affected vias while rerouting. Keep the square pin-1 pads and J9/J11 labels.

## Verified fixes and manufacturing checks

- KiCad 10.0.6 returned zero ERC messages, zero all-severity DRC violations after refill, zero unconnected pads and zero parity issues. The library test passed, subject to I4.
- UART is crossed correctly through U6/U7. Each DIR is tied to its VCCA, and each signal pull-up returns to its own domain. [TI specifies high impedance with either supply grounded](https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf#page=14). The 100 kΩ bleed and divider provide a discharge path. They do not prove exactly zero volts at every leakage and ramp condition.
- JP1/JP2 are open, without paste, with 10 kΩ pull-downs on the gate side. The panel cannot assert reset or boot through these nets as shipped. Bridging restores active-high control. GPIO2 and GPIO9 have pull-ups. [Heltec shows the GPIO8/NSS pull-up inside the module](https://resource.heltec.cn/download/HT-CT62/HT-CT62_Schematic_Diagram.pdf).
- U1 is correctly rotated. J2's locating holes are 5.79 mm from the edge, consistent with the [HRO drawing](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948). The new U2 has no VBUS connection.
- Fresh top-mask Gerbers show 12 distinct J2 contact openings and 8 U4 openings, with a minimum nominal web of 0.130 mm at each. The narrowed lands meet the published [PCBWay black-mask spacing requirement](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html) for the assumed 1 oz process. This confirms the generated geometry only.
- With DNP exclusions, the BOM contains 35 components. The position file contains those 35 plus three fiducials. J1 and both solder jumpers are absent. No jumper paste was exported. R12/R13 tolerance still needs to reach the purchasing BOM as recorded in the ledger.
- KiCad shape clearance over 64 vias and 135 SMD pads gave a smallest drill-edge to pad clearance of approximately 0.439 mm, above the 0.25 mm rule. The board is 28 × 41.5 mm.

## Declined to judge

- Actual handoff waveform, reverse leakage, reset behaviour during rail ramps, thermal margins and loaded panel voltage. These require measurements with the selected parts.
- USB enumeration, repeated flashing, ESD immunity and controlled impedance. Layout measurements alone do not establish those results.
- Physical slot orientation across panel versions, USB cable and enclosure clearance, speaker clearance, module seating and pigtail access. The independent panel sources and physical fit evidence were outside the reviewed archive.
- PCBWay acceptance of the narrowed lands, stencil and component sourcing, assembly yield, and cost. No production quote or assembly approval was assumed.
- Firmware operation, RF performance and regulatory compliance.
