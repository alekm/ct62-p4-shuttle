# CT62 Slot Shuttle — Rev A review (`ergo-findings.md`)

**Reviewed revision:** Rev A, commit `9d9faec` (design files frozen)
**Spec:** `2026-12-13-ct62-slot-shuttle-design.md`
**Prior dispositions:** `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` (Task 7)
**Method:** read-only. Judged only the files in the project plus the manufacturer documents cited. No design file was changed. KiCad CLI 10.0.6 was run from `hardware/`.

## Verification run

| Check | Result |
|---|---|
| `kicad-cli sch erc --severity-all` | **0 violations** |
| `kicad-cli pcb drc --severity-all --schematic-parity` | **0 errors, 0 unconnected, 0 parity; 2 `lib_footprint_mismatch` warnings (J1 and J2)** |
| `tools/check_design.py` on the exported netlist | **ALL PASS** |
| `tools/check_lib.py` | **ALL PASS** |
| Netlist vs `gen_sch.py` PARTS table | exact match, no extra nodes |
| Gerber + Excellon export | completed |
| BOM / CPL with `--exclude-dnp` | **J1 is still present in both; CPL says `top`** |
| `check_design.py` negative tests | R11→0 Ω, R11 removed, R2+R4 removed, and U4 CE→VOUT mutations all still **PASS** |

**Bottom line:** ERC, DRC, parity and the project's own checker are all green, but they do not cover the defects below. The power OR-ing is not an OR: it ties the panel rail and the USB LDO together through two fully-on MOSFETs. That is a **Critical** violation of spec §6 and should block fabrication.

---

## Critical

### C1. U4 and U5 are wired as always-on switches, not ideal-diode OR-ing — the two supplies are shorted together

- **Files:** `hardware/tools/gen_sch.py:62-66` (U4/U5), `hardware/tools/gen_sch.py:107` (the "never back-feeds" note), `hardware/tools/check_design.py:22-42` (no assertion on U4/U5).
- **Evidence:**
  - Both LM66100s have pin 3 (`~{CE}`) tied to `GND`; their outputs are joined by R8 (0 Ω). Exported netlist confirms `/P3V3_PANEL = {J1.5, C6.1, R9.1, R10.1, U4.1}`, `/GND` includes `U4.3` and `U5.3`, and `/+3V3` includes `U4.6, U5.6, R8.2`.
  - TI's LM66100 datasheet is explicit: "The chip enable works by comparing the CE pin voltage to the input voltage. When the CE pin voltage is higher than VIN by 80 mV, the device is disabled… When the CE pin voltage is lower than VIN by 250 mV, the MOSFET is on." Grounding CE is the **RPP, always-on** connection (§8.3.1, Fig. 12). Reverse-current blocking requires **CE tied to VOUT** (§8.3.2, Fig. 13); the dual-supply OR-ing circuit cross-connects each CE to the other source (§9.2.1: "This circuit ties the CE of each device to the opposite power source").
  - With CE = 0 V, each FET is on whenever its input is above ~0.25 V. The PMOS channel is bidirectional, so:
    - **Panel + USB both present:** U4 and U5 are both hard on (`RON` 105–141 mΩ each per the datasheet), tying `P3V3_PANEL` to `LDO_OUT`. Two independently regulated 3.3 V rails are paralleled through ~0.21–0.28 Ω; the higher one drives current into the lower regulator.
    - **Panel off, USB on:** U4 keeps conducting as long as `P3V3_PANEL` stays above ~0.25 V, so the USB LDO powers the panel's entire 3.3 V rail through U4. F1 (500 mA) and U3 (600 mA) are the only limits.
    - **USB unplugged, panel on:** U5 stays on and drives `+3V3` back into `LDO_OUT`. The AP2112K has no reverse-blocking stage; current can reach VBUS through F1.
  - The schematic note and `progress.md:44` claim "Neither source can back-feed the other." That claim is false for the as-built netlist, and `check_design.py` was never extended to check this disposition.
- **Fix:** replace U4/U5 with an actual dual-input OR-ing stage that blocks reverse current in both directions. Options: a purpose-built dual-input ideal-diode/power mux (e.g. LM66200 or TPS2116-class part) rated for two near-equal 3.3 V inputs, or the LM66100 dual-diode OR-ing topology from TI §9.2.1 (each CE senses the other input) after checking its behaviour at equal input voltages. Do **not** simply tie both CEs to their own VOUT and assume it works with two nominally identical rails — that needs a bench check of switchover/chatter. Add a `check_design.py` assertion that U4/U5 enable pins are not grounded and that no DC path exists between `P3V3_PANEL` and `LDO_OUT`/`VBUS`.

---

## Important

### I1. Panel GPIO9/GPIO10 driven HIGH defeats the boot/reset design and violates "boots normally whatever the panel pins are doing"

- **Files:** `hardware/tools/gen_sch.py:84-94` (Q1/Q2, R2/R4 = 100 k), `hardware/tools/gen_sch.py:109` (note), `firmware/meshtop-patches/0002-p4-Serial-slot-radio-link-with-pin-pair-auto-detect.patch` (`src/device/slot_radio.cpp`).
- **Evidence:** Q1/Q2 are open-drain, active-HIGH controls. `PANEL_GPIO9=HIGH` holds `EN` at 0 V (permanent reset); `PANEL_GPIO10=HIGH` holds `IO9` at 0 V (ROM download mode at every reset). Neither R1/R3 (10 k) nor the C3 can override a conducting 2N7002. Spec §6 line 109 requires normal boot "whatever the panel pins are doing". The MESHtop patch configures only the UART pins and never drives GPIO9/GPIO10 low; a buyer's panel may run stock Elecrow firmware. The Task 7 fix removed the active-low failure mode but left the active-high one.
- **Fix:** make the panel-driven path default-disabled, e.g. series 0 Ω/DNP jumpers between J1-12/13 and the Q1/Q2 gates (fit only when the flasher exists), or an explicit enable. Alternatively, AC-couple each control so a stuck HIGH produces only a pulse, and document/verify the panel's cold-boot states. Also update spec §6 and the §9 strap-risk row to the active-HIGH as-built scheme and the MESHtop flasher note.

### I2. The 100 k gate pull-downs can be overpowered by a panel's internal pull-up, causing the same reset/boot lockout

- **Files:** `hardware/tools/gen_sch.py:89,93` (R2/R4 = 100 k).
- **Evidence:** if the P4 enables its internal weak pull-up on GPIO9 or GPIO10 (typical ~45 kΩ; roughly 30–80 kΩ), the gate divider is 3.3 V × 100/(100+45) = **2.28 V** (2.54 V at 30 k; 1.83 V at 80 k). The 2N7002's `VGS(th)` is specified over 1.0–2.5 V, so Q1/Q2 can partially or fully turn on with no deliberate drive. That is enough to hold EN or IO9 low through the 10 k pull-ups. This defeats the exact "floating = normal boot" property that the Task 7 I1 fix was intended to guarantee.
- **Fix:** reduce R2/R4 to 10 kΩ (gate ≤ 0.83 V even against a 30 kΩ pull-up) or 4.7 kΩ (≤ 0.45 V). The panel only has to source 0.3–0.7 mA when it deliberately drives HIGH. This is a two-line change in `gen_sch.py`; regenerate and re-route. Bench-test cold-boot pin states as spec §9 already requires.

### I3. USB ESD is not connected as a flow-through protector, and its VBUS pin creates a third back-feed path

- **Files:** `hardware/tools/gen_sch.py:76-82` (J2/U2), `hardware/ct62-slot-shuttle.kicad_pcb` (`/USB_DP`, `/USB_DM` routing).
- **Evidence:**
  - Netlist: `USB_DP = {J2.A6, J2.B6, U1.18, U2.1, U2.6}`, `USB_DM = {J2.A7, J2.B7, U1.17, U2.3, U2.4}`, `VBUS = {J2.A4, J2.A9, J2.B4, J2.B9, U2.5, F1.1}`.
  - U2 pin 5 connects to raw VBUS **upstream of F1**, so the VBUS clamp is not protected by the polyfuse, and the USBLC6's internal steering diodes reference the data lines to VBUS. When the shuttle is panel-powered with no USB attached, the C3's native-USB D+ pull-up can inject current into VBUS through U2 (order of 1–2 mA into the 1.5 kΩ pull-up, less whatever U2 clamps), bypassing the intended supply isolation.
  - On the PCB the connector-to-module routes are not flow-through across U2: D+ drops to B.Cu immediately at J2 A6 and runs ~42.8 mm with 3 vias; D− runs ~38.1 mm with 2 vias. The pair separates by several millimetres and changes reference planes, which is contrary to Espressif's USB layout guidance and reduces ESD effectiveness.
- **Fix:** choose a ground-referenced low-capacitance USB ESD device without a VBUS steering rail (or move U2 pin 5 to `VBUS_F` and add a defined VBUS discharge path if the VBUS clamp is required); route J2 → U2 → U1 as a flow-through, tightly coupled pair over continuous ground with return vias. Treat this as important for a sellable dev kit, but it is not by itself a functional blocker for a bench spin.

### I4. J1's assembly data contradicts the loose-header kit decision

- **Files:** `hardware/tools/gen_sch.py:126` (`dnp no`), `hardware/tools/gen_pcb.py:22,114-119` (J1 on F.Cu, graphics moved to B layers), `hardware/ct62-slot-shuttle.kicad_pcb` (`J1` `DNP=False`, `ExPos=False`, `F.Cu`), `progress.md:56,58`.
- **Evidence:** `kicad-cli sch export bom --exclude-dnp` still lists J1, and `kicad-cli pcb export pos --exclude-dnp` emits `J1,...,top`. Only the silkscreen says `HEADERS GO ON THIS SIDE`. The prior Critical C1 disposition depends on this part being unambiguously excluded from PCBWay SMT/THT assembly.
- **Fix:** set J1 DNP in `gen_sch.py` and set the footprint's DNP/exclude-from-position attribute in `gen_pcb.py`; re-export BOM/CPL and verify J1 is absent. Add the two loose 1×7 headers as kit contents in the BOM/quick-start.

### I5. Open vias intersect/touch SMD pads, and the buyer-soldered header ground pad is fully flooded

- **Files:** `hardware/tools/gen_pcb.py:82` (`ZONE_CONNECTION_FULL`), `hardware/tools/route_io.py` (via/zone import and stitching), `hardware/ct62-slot-shuttle.kicad_pcb` (tenting enabled, no via plugging/filling).
- **Evidence:**
  - Computed from the board: the `/USB_3V3` via at (98.087, 107.839) has **−0.068 mm** copper gap to R8 pad 1; the `/VBUS` via at (102.936, 100.564) has **−0.033 mm** to F1 pad 1; another 11 vias have only 0.003–0.08 mm gap to SMD pads on U1, U2, U3, U4/U5, C4, R3, SW2 and J2. These are open, tented-only vias; their annular rings merge into the adjacent solder-mask openings, allowing paste to wick down the 0.30–0.35 mm holes during reflow (solder-starved joints/tombstoning).
  - `ZONE_CONNECTION_FULL` solid-connects every GND pad on both pours, including the 0402 passives and J1's through-hole pads. J1-6 (the pad a buyer hand-solders) is a 1.0 mm THT barrel tied solidly to both planes; the nearest U4 pad is ~2.8 mm away and U4 body ~3.2 mm, which is a difficult hand-solder joint right next to the power-ORing IC. The thermal settings in the project file (`thermal_relief_gap 0.5`, `thermal_relief_spoke_width 0.5`) are not applied because the zone uses full connections.
- **Fix:** switch GND zones to thermal reliefs (at minimum for THT and 0402 pads), move vias so there is at least a 0.25 mm drill-edge-to-pad-edge keepout and a real solder-mask dam between via and SMD pad, or specify via plugging/filling (VIPPO). Re-run DRC plus an assembly check, not just connectivity DRC.

### I6. The matte-black USB-C pads have no solder-mask dam, and the project does not constrain it

- **Files:** `hardware/ct62-slot-shuttle.kicad_pcb` (J2 pads), `hardware/ct62-slot-shuttle.kicad_pro` (`solder_mask_to_copper_clearance: 0.0`).
- **Evidence:** J2's 0.30 mm signal pads on 0.50 mm pitch have **0.20 mm** copper gaps; the 0.60 mm VBUS/GND pads also leave 0.20 mm gaps. PCBWay's published rule for black/matte-black mask is that IC pad spacing below **0.22 mm** gets no solder-mask bridge; green is ~0.19–0.20 mm. DRC reports no mask-bridge error because the project sets zero mask-to-copper clearance and no minimum mask web. Matte black is the recorded preference, so this will either trigger an EQ/DFM hold or ship with open mask between fine-pitch VBUS/GND/D+/D−/CC pads, increasing bridge risk at PCBA.
- **Fix:** configure realistic mask clearance/minimum web and a local J2 footprint with narrower pads to achieve ≥0.22 mm gaps, or explicitly approve gang-mask openings and require paste/AOI controls at PCBWay. Decide before ordering the matte-black finish.

### I7. USB-C placement/edge relationship is not buildable as an enclosure-accessible port

- **Files:** `hardware/tools/gen_pcb.py:16,24` (`Y0 = -12.5`, `J2` at `(0, -8.85)` rot 180), `hardware/ct62-slot-shuttle.kicad_pcb`.
- **Evidence:** measured on the board, J2's F.Fab front face is y = −12.55 mm and Edge.Cuts is y = −12.50 mm — the connector does not overhang the board edge at all. Its courtyard extends to y = −13.025 mm and crosses the outline. HRO's recommended layout references the PCB edge 5.79 mm forward of the rear shield-slot datum (rear shield slot at −5.72 mm), i.e. board edge at about **−11.51 mm**; the design is ~0.99 mm off that datum. The shuttle outline is also only 0.5 mm past the panel PCB edge (panel edge is at −13.0 mm per the generator comment), so a normal USB-C plug/overmold cannot reach through a flush enclosure wall.
- **Fix:** move/extend the board outline so J2's shell overhangs the edge per the HRO recommended layout, and dimension it against the actual case/panel geometry; if the shuttle stays recessed, define the required cutout and plug clearance in the buyer docs. Verify with the real connector and a plug before freezing the case cutout.

---

## Minor

### M1. `PIN 1` silkscreen is at the pin-7 end, and several silk features cross via holes

- **Files:** `hardware/tools/gen_pcb.py:148-163`, `hardware/ct62-slot-shuttle.kicad_pcb`.
- **Evidence:** J1 pin 1 is at y = −7.62 mm (square pads and dots are correct), but the words `PIN 1` are printed at y = +9.3 mm, just beyond pin 7 at +7.62 mm. Additionally, computed overlaps: `PIN 1` text intersects the GND via at (97.45, 109.45), `BOOT` intersects the `/IO9` via at (111.10, 93.23), and the bottom `US [ ] EU [ ] S/N _______` and `CT62 SLOT SHUTTLE rev A` strings cross GND stitching vias at (89.95, 124.48) and (89.95, 127.45). Silkscreen printed over open holes is broken/illegible, and the pin-1 wording undermines the reverse-insertion protection the spec allows.
- **Fix:** put `1` labels next to the square pin-1 pads and make the far-end legend directional (e.g. `PANEL EDGE ▲`), nudge stitching vias away from text, and enable subtract-mask-from-silk for export.

### M2. The custom CT62 footprint is electrically correct but mechanically/assembly-risky compared with the stock land pattern

- **Files:** `hardware/tools/gen_lib.py:19-50`, `hardware/lib/shuttle.pretty/HT-CT62.kicad_mod`, `hardware/tools/gen_pcb.py:113,132-141`.
- **Evidence:** all 22 pad numbers/net names match Heltec Rev 1.1 Table 2.2 and KiCad's stock `RF_Module:Heltec_HT-CT62`; the custom footprint is a 90°-rotated version of that stock footprint, not a mirrored one. However: the custom pads are 1.8 × 0.8 mm with **1.0 mm of paste-bearing land under the module body** (stock is 1.0 × 1.5 mm with 0.75 mm under body), all references are hidden and the board has no fiducials, so a 90° CPL rotation error would be easy to miss; the under-module top keepout is only ±7.3 × ±8.4 mm while the body is ±8.89 mm, and F.Cu GND fill is present at all four tested body corners. The stock footprint also marks the IPEX keepout rectangles at x = −8.255…−4.445 and +4.445…+8.255, while the custom 2.4G keepout stops at x = −7.3.
- **Fix:** add fiducials and an unambiguous U1 pin-1/assembly note; reduce paste under the body; expand the under-module/IPEX copper keepouts to the module body and stock IPEX rectangles (subject to the fit test and pad routability). These are DFM improvements, not a reason to change the verified pin map.

### M3. `check_design.py` gives false assurance for the exact failure modes it was written to prevent

- **Files:** `hardware/tools/check_design.py:1-48`.
- **Evidence:** the checker only asserts structural properties that survive broken parts. I mutated a copy of the exported netlist: changing R11 to 0 Ω, deleting R11, deleting R2+R4, and changing U4 CE to VOUT all still printed `ALL PASS`. It does not check resistor values, required pull-down presence, or the LM66100 CE wiring. The C1 assertion checks the `1206` substring, which cannot establish effective capacitance at DC bias. The documented second argument (`board.kicad_pcb-check-json-or-skip`) is never read.
- **Fix:** assert exact pin membership and values for the boot/UART/power circuits, including U4/U5 CE and no direct `P3V3_PANEL`–`LDO_OUT`/`VBUS` path; add negative fixture netlists and a board-geometry check, or remove the unused argument.

### M4. Record/documentation mismatches

- **Files:** `progress.md:54-55,67`, `hardware/tools/gen_pcb.py:16`, `hardware/tools/check_design.py:2`.
- **Evidence:** the outline is **28.0 × 41.5 mm** (`X = −14…+14`), not the recorded "27 x 41.5 mm"; current DRC emits **two** `lib_footprint_mismatch` warnings (J1 and J2), while Task 7 records one (the final logged command used `--severity-error`, which hid warnings); `check_design.py`'s board-JSON argument is a no-op.
- **Fix:** correct the ledger and disposition notes, and keep a full `--severity-all` report as the release artefact.

### M5. Bench-power UART behaviour is undefined and should be documented/fixed in firmware

- **Files:** `hardware/tools/gen_sch.py:97-100` (R9/R10/R11), `firmware/meshcore-patches/0001-heltec_ct62-add-slot-companion-UART0-build-targets.patch`.
- **Evidence:** R9/R10 pull the UART lines to `P3V3_PANEL`. With the shuttle USB-powered and the panel unplugged, `P3V3_PANEL` floats; with the panel fitted but unpowered, `P3V3_PANEL` is at 0 V and R9 pulls the C3's RXD (GPIO20) low through 10 kΩ. Neither state gives a defined idle-high RX. Separately, C3 TX reaches the panel only through R11 (2.2 kΩ) and R10 (10 kΩ), so there is still a ~270 µA path into an unpowered panel rail; the categorical "never back-fed" claim remains untrue at signal level even after C1 is fixed.
- **Fix:** no change to the R9/R10 rail (the back-feed reasoning is right). Enable the C3's internal pull-up on GPIO20 in the slot firmware, add symmetric series resistance on the RX line if desired, and state an acceptable panel-off injection budget in the design record/quick-start rather than claiming zero back-feed.

---

## Declined to judge

- **Panel slot pin table and mechanical geometry** (J9/J11 net assignments, pin-1 end, 15.50 mm row spacing, panel-edge distance): taken from spec §4. The Elecrow EAGLE sources are not in this repo, so I could not independently verify them. The board geometry is internally consistent with the spec and with `check_lib.py`.
- **Exact HT-CT62 castellation end offset:** the datasheet gives `N = 10 × 1.27` but the end margin is not machine-readable. The design already marks the centred-row assumption TO BE CONFIRMED and gates it on the open physical 1:1 fit test. Pin numbering, names and chirality were verified against Heltec Rev 1.1 and KiCad's stock footprint.
- **Panel-side GPIO9/GPIO10 hardware behaviour** on V1.1/V1.2/V1.3/V2.0 (pulls, boot states, shared nets, interaction with the ESP32-C6): requires the panel schematics and/or hardware. The circuit's response to LOW/HIGH/floating is established in I1/I2.
- **Panel 3.3 V rail headroom under a 21–22 dBm TX burst**, inrush, regulator thermal behaviour, and effective capacitance of selected parts: bench/measurement items, with Task 4 explicitly still blocked. The datasheet's 470 MHz TX figures (up to 170 mA at 22 dBm) suggest the spec's ~120 mA estimate should be revisited before that test.
- **RF performance, antenna/keepout sufficiency, and FCC compliance:** cannot be established from layout files. Task 5's grant-vs-MeshCore mismatch and the dev-kit sale decision are already recorded; they are outside this electrical review.
- **Mechanical fit in the CrowPanel/case:** header mating depth, component height, U.FL pigtail bend radius, enclosure wall/cutout location, and whether the shuttle clears neighbouring panel parts. The USB-C edge issue (I7) is measurable from the files; the rest needs the case/panel CAD and physical fit check.
- **PCBWay procurement/assembly/cost:** exact MPNs, HT-CT62-HF sourcing, fiducials/CPL acceptance, yield and the $20/50-unit target. The local DFM violations (I5–I7) are established from the files and PCBWay's published rules; a formal quote/DFM review is not.
- **USB signal integrity, enumeration and recovery reliability:** the routing defects are measurable (I3), but whether a particular cable/host enumerates reliably requires hardware testing.
- **Firmware and production-test behaviour beyond pin-use review:** the patches are consistent with the UART/USB/LED wiring and active-HIGH control note, but were not built or exercised in this review.

---

## Checked and found correct

- **HT-CT62 pin numbering and names:** all 22 pads match Heltec Rev 1.1 Table 2.2 and KiCad's stock `RF_Module:Heltec_HT-CT62` (custom footprint is a 90° rotation, not mirrored). The LoRa/2.4G IPEX locations match the stock keepout rectangles' corners.
- **UART direction:** J9-1 (J1-1) `PANEL_TX` → U1 pin 19 GPIO20/RXD; U1 pin 20 GPIO21/TXD → R11 2.2 kΩ → J11-1 (J1-8) `PANEL_RX`. The MeshCore patch uses `SERIAL_RX=20`, `SERIAL_TX=21`, 115200, and the MESHtop patch uses the matching `{53,54}`/`{27,28}` pairs.
- **USB data polarity:** J2 A6/B6 → U1 pin 18 GPIO19/USB_D+; J2 A7/B7 → U1 pin 17 GPIO18/USB_D−. CC1/CC2 each have their own 5.1 kΩ pull-down, so C-to-C cables are supported.
- **ESP32-C3 straps:** GPIO2 has R7 10 kΩ pull-up; GPIO9 has R3 10 kΩ pull-up; EN has R1/C5. GPIO8/NSS need no carrier pull-up because Heltec's module schematic shows R1 10 kΩ from `LoRa_NSS` to `VDD_3V3` inside the module (so the Carbon I2 concern is not a defect). The firmware patch removes `P_LORA_TX_LED=18`, avoiding the USB D− conflict.
- **Slot connector:** 2 × 1×7, 2.54 mm pitch, rows 15.50 mm apart, pin-1 ends together, 1.0 mm drills/1.7 mm pads; SPI/I2C/5V pins NC per spec. Header graphics are on B layers with pads unmirrored; the loose-header physical concept is consistent with the kit decision (subject to I4's assembly-data fix).
- **Basic fabrication geometry:** 2-layer, 28 × 41.5 mm, minimum track 0.1874 mm, minimum via drill 0.30 mm, minimum annular ring 0.15 mm, 0.25 mm copper edge clearance; no unconnected pads or schematic-parity errors.