# CT62 Slot Shuttle rev A — design review

**Verdict: Hold fabrication.** I found one critical power-path defect, four important issues and four minor findings. The power-path defect is sufficient on its own to warrant another revision before ordering.

Reviewed the files at commit `9d9faec`, including the Task 7 dispositions. I used manufacturer documentation to verify component behaviour and pin assignments. No design files were modified.

### Verification results

| Check | Result |
|---|---|
| KiCad 10.0.6 ERC | 0 errors, 0 warnings |
| DRC, including zone refill | 0 errors, 2 warnings |
| Unconnected pads | 0 |
| Schematic/PCB parity | 0 discrepancies |
| `check_design.py` | PASS |
| `check_lib.py` | PASS |

Both DRC warnings are footprint-library mismatches, J1 and J2. Their graphical changes are explained by `gen_pcb.py`. Task 7 records only the J2 warning.

## Critical

### C1. Both ideal diodes are wired for the wrong operating mode

**Files:** `tools/gen_sch.py` lines 61–66, `ct62-slot-shuttle.kicad_pcb` lines 1021–1026 and 2263–2268.

**Evidence:** U4 and U5 are LM66100 devices. Both have pin 3, active-low CE, permanently connected to GND. R8 joins their outputs through 0 Ω.

TI explicitly distinguishes grounded CE, which provides always-on reverse-polarity protection, from reverse-current blocking, which requires the comparator to sense the appropriate supply voltage. See [LM66100 datasheet §§8.3.1–8.3.2 and 9.2.1–9.2.2](https://www.ti.com/lit/ds/symlink/lm66100.pdf).

With both supplies present, both MOSFETs are enabled. The panel regulator and AP2112 can drive one another through their low-resistance channels. Neither device senses an output voltage exceeding its input.

This invalidates Task 7's power-isolation decision and the schematic's explicit no-back-feed claim. F1 does not correct it.

**Fix:** Implement TI's reverse-current-blocking connection with each CE sensing its own VOUT, or use a validated dual-source power multiplexer. Account for the nearly equal nominal input voltages when selecting the architecture. Verify source insertion, removal and simultaneous operation in both directions.

Add an explicit regression check for the chosen CE connections.

## Important

### I1. Panel GPIOs can still prevent normal boot

**Files:** `tools/gen_sch.py` lines 84–95 and 109, `progress.md` line 59.

**Evidence:** The revised MOSFET circuit works as an active-high control interface.

| Panel GPIO9 | Panel GPIO10 | Result |
|---|---|---|
| Low / floating | Low / floating | Normal boot |
| High | Either | C3 held in reset |
| Low / floating | High | Download mode when reset is released |

The 100 kΩ gate pull-downs establish the floating state. They cannot override a driven high. R1 and R3 cannot override conducting MOSFETs.

The previous review fixed the active-low failure mode while leaving the opposite polarity capable of preventing boot. Spec §6 explicitly requires normal boot regardless of panel pin state.

**Fix:** Add a default-disabled flashing enable, such as a jumper or independently qualified control circuit. Alternatively, formally narrow the requirement to documented panel startup states and verify those states across revisions.

### I2. USB-powered C3 can still feed the unpowered panel through UART

**Files:** `tools/gen_sch.py` lines 96–100, `progress.md` line 60.

**Evidence:** With USB powering the shuttle and the panel off, the following path exists independently of the ideal diodes.

`U1.20 → R11 (2.2 kΩ) → PANEL_RX → R10 (10 kΩ) → P3V3_PANEL`

At 3.3 V and a panel rail held at zero, this path alone supplies approximately **270 µA**. The panel's input protection could provide an additional path, depending on its implementation.

R11 limits injection current. The categorical claim that the panel cannot be back-fed remains false.

**Fix:** Use a UART buffer with specified partial-power-down isolation (`Ioff`), powered from the appropriate receiving domain. Alternatively, establish an acceptable injection-current budget and revise the isolation requirement accordingly.

### I3. The USB protection device provides another potential back-feed path

**Files:** `tools/gen_sch.py` lines 75–83, U2 and J2.

**Evidence:** USBLC6-2SC6 pin 5 connects directly to connector VBUS. Its upper steering diodes connect the data pins to that rail. The C3 can remain powered from the panel with its native USB D+ pull-up active while VBUS is absent.

This permits weak current injection into the otherwise unpowered VBUS net, bypassing the intended supply isolation. See the [ST protection-device circuit](https://www.st.com/resource/en/datasheet/usblc6-2.pdf) and [Espressif USB pin behaviour](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html).

**Fix:** Select a low-capacitance, ground-referenced USB ESD protector without a VBUS steering connection. Review USB attach behaviour when operating from panel power alone.

### I4. J1 is supposed to ship loose, but the manufacturing data says to populate it on top

**Files:** `tools/gen_sch.py` lines 124–126, `tools/gen_pcb.py` lines 22 and 114–119, `progress.md` line 58.

**Evidence:** J1 has its graphics moved to the bottom, but the footprint remains on `F.Cu` and its schematic DNP flag is false.

I exported both manufacturing files using `--exclude-dnp`. J1 appeared in both.

- BOM — J1, quantity 1, DNP blank.
- Placement — J1, rotation 0°, **top**.

The bottom silkscreen correctly says `HEADERS GO ON THIS SIDE`. The machine-readable assembly instructions contradict it.

**Fix:** Mark J1 DNP in both schematic and PCB generation, exclude it from placement exports, and list two loose 1×7 headers as kit contents. Verify the final PCBWay exports.

## Minor

### M1. USB routing lacks a continuous reference and consistent pairing

**Files:** `ct62-slot-shuttle.kicad_pcb` lines 6639–6664, 7783–7800 and 9321 onward, `tools/gen_pcb.py` lines 125–141.

**Evidence:** D+ and D− separate by approximately 3.58 mm over part of their route. Both traverse the bottom layer underneath the large top-copper keepout. Each connector-to-module path changes layers twice.

The concern extends beyond Task 7's accepted length mismatch. The reference-plane interruption also departs from [Espressif's USB layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html).

**Fix:** Hand-route the pair together over continuous ground where practical, preserve the actual antenna keepouts and provide nearby return vias. Reserve optional series-resistor footprints near U1.

I would not predict USB failure from this routing alone.

### M2. The pin-1 text is positioned at the pin-7 end

**Files:** `tools/gen_pcb.py` lines 148–163, `renders/rev-a-top.png`.

**Evidence:** The pin-1 dots and square pads are correct. However, both `PIN 1` legends are at Y = +9.3 mm, beyond the pin-7 row at +7.62 mm. Actual pin 1 is at −7.62 mm.

The triangle points in the correct direction, but the text creates an avoidable ambiguity on an unkeyed power connector.

**Fix:** Move the legends adjacent to the square pads or replace them with an unambiguous directional label.

### M3. The automated design checker gives excessive assurance

**Files:** `tools/check_design.py` lines 22–42.

**Evidence:** The checker does not validate the LM66100 enable connections. It also fails to establish that the required gate pull-downs and UART series resistance actually exist.

I tested temporary copies of the exported netlist.

| Deliberate fault | Checker result |
|---|---|
| R11 changed to 0 Ω | PASS |
| R11 and both gate pull-downs disconnected | PASS |

The C1 assertion checks package size alone, which cannot establish effective capacitance under DC bias.

**Fix:** Assert exact pin membership, resistor values, supply isolation topology and required component presence. Add deliberately broken netlists as negative tests.

### M4. The generated schematic has overlapping labels and component values

**Files:** `tools/gen_sch.py` lines 124–146, `ct62-slot-shuttle.kicad_sch`.

**Evidence:** KiCad's plotted schematic has overlapping text around U4/U5, J1, R8 and the reset circuitry. Several component values obscure pin names. The exported netlist remains readable and electrically consistent.

**Fix:** Position reference and value fields outside symbol bodies, increase spacing and inspect the plotted schematic during generation.

## Checks that passed

I specifically checked the following items and found no corresponding defect.

| Item | Evidence |
|---|---|
| UART direction | J9-1 → U1.19 GPIO20 RX. U1.20 GPIO21 TX → R11 → J11-1. |
| USB polarity | A6/B6 → U1.18 GPIO19 D+. A7/B7 → U1.17 GPIO18 D−. |
| USB-C configuration | Independent 5.1 kΩ CC pull-downs, grounded shell, fused VBUS into the LDO. |
| CT62 numbering | All 22 pads agree with [Heltec Rev 1.1, pp. 5–7](https://resource.heltec.cn/download/HT-CT62/HT-CT62%28Rev1.1%29.pdf). Pin 1 is bottom left and pin 12 bottom right. |
| ESP32-C3 straps | GPIO2 and GPIO9 have 10 kΩ pull-ups. GPIO8 has a 10 kΩ pull-up inside the module, shown as R1 on [Heltec's module schematic](https://resource.heltec.cn/download/HT-CT62/HT-CT62_Schematic_Diagram.pdf). Leaving carrier pad 16 unconnected is appropriate. |
| Slot geometry | Two 1×7 rows, 15.50 mm apart, 2.54 mm pitch, matching pin-1 ends and 1.0 mm drills. |
| Basic fabrication geometry | Minimum routed width 0.1874 mm, minimum via drill 0.30 mm, minimum via annular ring 0.15 mm. J2 plated slots are 0.60 mm wide. No obvious standard-process blocker against [PCBWay's published capabilities](https://www.pcbway.com/capabilities.html). |

One documentation correction: the actual board outline is **28 × 41.5 mm**, versus the 27 × 41.5 mm recorded in Task 7.

## Declined to judge

- **Physical panel fit and orientation.** The independent panel board files and completed fit-test evidence were not supplied. The slot geometry agrees with the spec.
- **Exact CT62 castellation alignment.** The pitch and numbering agree with Heltec. The centred row assumption remains subject to the acknowledged physical fit test.
- **Enclosure clearance.** USB plug overmould, button accessibility, header mating depth, pigtail bend radius and neighbouring panel components require mechanical evidence.
- **Power transient performance.** TX brownout margin, regulator temperatures, inrush, effective capacitor values and actual reverse currents require selected parts and measurements.
- **Actual panel startup GPIO states.** The circuit's response is established above. Whether particular panel revisions produce those states is unverified.
- **USB signal integrity, enumeration and recovery reliability.** These require hardware testing.
- **RF performance and regulatory compliance.** Neither can be established from these layout files.
- **PCBWay procurement, assembly yield and landed cost.** The production BOM, selected header dimensions and supplier quotation are outstanding.
- **Firmware and production-test behaviour.** Outside this PCB review.
