# CT62 Slot Shuttle — Rev A PCB Design Review (`carbon-findings.md`)

**Reviewed revision:** Rev A (frozen at commit `9d9faec`)  
**Spec:** `2026-12-13-ct62-slot-shuttle-design.md`  
**Decisions / prior dispositions:** `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` (Task 6 & Task 7 entries)  
**Tool verification run (KiCad 10.0.6 CLI, read-only into scratch):**
- `kicad-cli sch erc --severity-all`: **0 errors, 0 warnings** (`ct62-slot-shuttle.kicad_sch` matches `tools/gen_sch.py` byte-for-byte).
- `kicad-cli pcb drc --severity-all --schematic-parity`: **0 errors, 0 unconnected items, 0 schematic-parity issues, 2 warnings** (`lib_footprint_mismatch` on `J2` and `J1`).

---

## Summary by Focus Area

| Focus Area | Verdict | Key Finding(s) |
|---|---|---|
| Power paths & back-feed (panel 3V3 vs USB) | **FAIL (Critical)** | `U4`/`U5` (`LM66100DCK`) tie `~{CE}` (pin 3) to `GND`, disabling Reverse Current Blocking; both rails short together and back-feed an unpowered panel or unplugged USB-C `VBUS` (`[C1]`, `[M1]`). |
| Reset/boot whatever panel `GPIO9/10` do | **FAIL (Important)** | `Q1`/`Q2` (`2N7002`) fix LOW/unpowered panel states, but a HIGH level on panel `GPIO9`/`GPIO10` holds `EN` permanently in reset or traps C3 in Download Boot (`[I1]`). |
| ESP32-C3 strap pins (`GPIO2, GPIO8, GPIO9`) | **ISSUE (Important)** | `IO2` and `IO9` have `10 kΩ` pull-ups, but strapping pin `IO8` (`U1-16`, required HIGH for Joint Download Boot when `IO9=0`) is left `NC` (`[I2]`). |
| USB `D+/D-`, ESD, & USB-C connector | **ISSUES (Important / Minor)** | `D+/D-` polarity (`GPIO19/18`) and `5.1 kΩ` `CC1/CC2` Rd are correct, but `J2` has `0.00 mm` PCB overhang and sits `0.5 mm` inboard of the panel edge (`[I3]`), violates PCBWay Matte Black mask dam rules (`0.20 mm < 0.22 mm`, `[I4]`), and bypasses `U2` flow-through ESD routing with a `>100 mm²` diff-pair loop (`[M1]`). |
| Footprint pin numbering vs HT-CT62 datasheet | **PASS w/ DFM notes** | All 22 pin numbers/names and non-mirrored chirality match Heltec HT-CT62 Rev 1.1 and KiCad 10's stock `RF_Module:Heltec_HT-CT62`, rotated 90° CCW; flagged 90° CPL rotation/fiducial risk, under-body paste, and corner keepouts (`[M2]`). |
| UART direction (`J9-1` / `J11-1` <-> C3) | **PASS w/ minor note** | Crossover is correct (`J9-1` panel TX -> `U1-19` `GPIO20/RXD`; `U1-20` `GPIO21/TXD` -> `R11 2.2k` -> `J11-1` panel RX); noted `R9` acting as pull-down when panel is off (`[M4]`). |
| PCBWay buildability & buyer fit/assembly | **ISSUES (Important / Minor)** | `J1` not set `DNP` in schematic/PCB (`[I6]`), 13 open vias overlap/touch SMD paste pads + `ZONE_CONNECTION_FULL` solid ground flood impedes buyer soldering `J1-6` (`1.17 mm` from `U4`) and risks `0402` tombstoning (`[I5]`), ambiguous `"PIN 1"` silkscreen next to Pin 7 + silk over via holes (`[M3]`). |

---

## Critical

### [C1] `U4` and `U5` (`LM66100DCK`) tie `~{CE}` (pin 3) to `GND`, disabling Reverse Current Blocking and causing direct back-feed between USB and Panel 3.3 V

- **File(s):**
  - `hardware/tools/gen_sch.py` lines 61–68, 107
  - `hardware/ct62-slot-shuttle.kicad_sch` (`U4`, `U5`, `U3`, `R8`)
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`U4` pad `3` at `(-5.237, 3.850)` on `/GND`; `U5` pad `3` at `(-1.638, 5.050)` on `/GND`)
  - `hardware/tools/check_design.py` (no check on `U4`/`U5` wiring)
- **Evidence:**
  - `gen_sch.py` wires `U4` (`VIN = P3V3_PANEL`, `VOUT = +3V3`) and `U5` (`VIN = LDO_OUT`, `VOUT = USB_3V3 -> R8 0R -> +3V3`) with pin `3` (`~{CE}`) tied to `GND`:
    ```python
    "U4": ("Power_Management", "LM66100DCK", ..., {"1": "P3V3_PANEL", "2": "GND", "3": "GND", "4": NC, "5": NC, "6": "+3V3"}),
    "U5": ("Power_Management", "LM66100DCK", ..., {"1": "LDO_OUT", "2": "GND", "3": "GND", "4": NC, "5": NC, "6": "USB_3V3"}),
    ```
  - Per Texas Instruments' `LM66100` datasheet (`SLVSEO2` / `SLVSEZ8`, §8.2 Functional Block Diagram & §8.3 Feature Description), the `LM66100` does **not** have an autonomous `VOUT > VIN` reverse-current comparator when `CE` is grounded. Its internal comparator monitors `V_CE` relative to `V_IN` (`V_CE < V_IN` turns the internal P-channel MOSFET ON; `V_CE > V_IN` turns it OFF). Grounding `CE` (`0 V`) configures the device solely for **Always-ON / Reverse Polarity Protection** mode with **Reverse Current Blocking (RCB) disabled**; once on, the PMOS conducts bidirectionally.
  - This breaks all three multi-source operating states against Spec §6 (*"USB 5 V is not connected to the module's 3.3 V... the shuttle never back-feeds the panel or USB"*) and `progress.md` line 44:
    1. **Both Panel and PC USB powered (in-case flashing/debugging, Spec §2 Goal 6):** Both `U4` (`V_IN ≈ 3.3 V > V_CE = 0 V`) and `U5` (`V_IN ≈ 3.3 V > V_CE = 0 V`) turn hard ON simultaneously (`R_ON ≈ 105–141 mΩ` each), directly shorting the panel's 3.3 V buck rail (`P3V3_PANEL`) to `U3` (`AP2112K-3.3`) `LDO_OUT` through `~0.21–0.28 Ω`. Normal ±2%/±3% voltage tolerance difference (`e.g. 100 mV`) drives hundreds of milliamps from the higher supply into the lower regulator.
    2. **Panel turned off / unpowered while USB-C is connected:** When the panel powers down, `P3V3_PANEL` begins to droop below `+3V3` (`3.3 V`), but because `V_IN` on `U4` remains `> V_CE (0 V)` and above `1.5 V`, `U4` **never turns off**. `U3 -> U5 -> R8 -> U4` back-feeds the entire unpowered 7" CrowPanel 3.3 V rail (ESP32-P4, ESP32-C6, display logic), driving `U3` (`600 mA` limit) or `F1` (`500 mA` polyfuse) into current limit/foldback. Even from a cold bench start with `J1` unplugged, `C3_TX` (`3.3 V` UART idle) charges `P3V3_PANEL` (`C6 = 1 µF`) via `R11 (2.2 kΩ) + R10 (10 kΩ)` past `1.5 V` in `~12 ms`, turning `U4` ON and energizing exposed pin `J1-5` at low impedance.
    3. **USB-C unplugged while Panel remains powered:** When USB is unplugged from a running panel, `U5` (`V_IN = LDO_OUT ≈ 3.3 V > V_CE = 0 V`) stays latched ON, back-feeding `+3V3` into `LDO_OUT` and forward-biasing `U3` (`AP2112K-3.3`)'s intrinsic PMOS pass-FET body diode (`VOUT -> VIN`) through `F1` onto exposed `J2` USB-C `VBUS` pins (`A4, A9, B4, B9`) at `~2.7–2.8 V` at low impedance, violating USB Type-C cold-socket rules.
- **Fix:**
  - Replace `U4` and `U5` with a single purpose-built dual-input ideal-diode ORing IC rated for equal-voltage 3.3 V rails, such as **TI `LM66200DRLR`** (`SOT-583-8`, `1.6–5.5 V`, `40 mΩ` `R_ON`, true autonomous highest-rail selection, fast `VOUT > VINx` reverse-current blocking on both channels, plus a controlled `~1.3 ms` slew rate that also resolves `C1` hot-plug inrush) or **TI `TPS2116DRLR`**. *(Note: merely re-tying `LM66100` `CE` to `VOUT` or cross-wiring `CE1 <-> VIN2` is advised against by TI applications engineers when ORing two nominally equal `3.3 V` rails, because `LM66100`'s `~250 mV` turn-on / `35–80 mV` turn-off `CE` hysteresis either causes `~250 mV` droop or cross-conduction/chattering.)*
  - Add an assertion in `hardware/tools/check_design.py` verifying the power-ORing IC enable/control pins cannot be tied to `GND` in Always-ON mode.

---

## Important

### [I1] Active-HIGH MOSFETs `Q1`/`Q2` lock the radio in reset or Download Boot if panel `GPIO9`/`GPIO10` go HIGH

- **File(s):**
  - `hardware/tools/gen_sch.py` lines 84–94, 109 (`Q1`, `Q2`, `R1–R4`, `C5`)
  - `hardware/ct62-slot-shuttle.kicad_sch` (`Q1`, `Q2`)
  - `firmware/meshtop-patches/0002-p4-Serial-slot-radio-link-with-pin-pair-auto-detect.patch` (`src/device/slot_radio.cpp`)
  - `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` line 59
- **Evidence:**
  - Spec §6 line 109 states: *"Panel-driven: GPIO9 → C3 EN and GPIO10 → C3 GPIO9 (boot)... so the radio boots normally whatever the panel pins are doing. This lets a future MESHtop update reflash the radio over UART (esp-serial-flasher). These pins are wired in v1 even though the software comes later."*
  - Task 7 (`progress.md` line 59) inserted open-drain `2N7002` inverters `Q1` (gate = `PANEL_GPIO9`, drain = `EN`) and `Q2` (gate = `PANEL_GPIO10`, drain = `IO9`) with `100 kΩ` pull-downs `R2`/`R4`. This safely isolates unpowered (`0 V`), Hi-Z (ESP32-P4 reset default), and LOW panel states, but reverses the lockout when either panel pin is HIGH:
    - If `PANEL_GPIO9` is driven or pulled HIGH (`> Vgs(th)`), `Q1` holds `EN = 0 V` continuously, keeping the ESP32-C3 dead in reset (blocking even PC USB-C flashing/recovery).
    - If `PANEL_GPIO10` is driven or pulled HIGH, `Q2` holds `IO9 = 0 V` continuously, trapping the ESP32-C3 in ROM Joint Download Boot on every power-up or reset.
  - MESHtop's `slot_radio.cpp` does not configure `GPIO9` or `GPIO10` LOW, and buyers fitting the dev kit onto panels running stock Elecrow demos or other P4 builds have no guarantee those GPIOs stay LOW.
  - Additionally, `2N7002` specifies `Vgs(th) = 1.0–2.5 V` (rising toward `~2.7 V` cold), which is adequate for `0.33 mA` (`10 kΩ` pull-up) at `3.3 V` but marginal for fast discharge of `C5` (`1 µF`) compared to a 2.5V-rated logic FET.
- **Fix:**
  - Add two **DNP `0 Ω` 0402 resistor (or open solder-jumper) footprints** in series between `J1-12`/`J1-13` and `Q1`/`Q2` gates. Leaving them unpopulated in rev A guarantees the radio boots normally under *every* possible panel `GPIO9`/`GPIO10` state (HIGH, LOW, toggling, floating, unpowered) while preserving no-respin support once MESHtop implements `esp-serial-flasher`.
  - Better still, AC-couple `PANEL_GPIO9` into `Q1`'s gate (`100 nF` series cap + `100 kΩ` `R2` to `GND`) so even a stuck-HIGH `GPIO9` when bridged only generates a `~10 ms` reset pulse instead of holding `EN` permanently low, and substitute `BSS138` or `DMN2075U` (`Vgs(th) <= 1.5 V`) for `2N7002`.

### [I2] ESP32-C3 strapping pin `GPIO8` (`U1` pin 16 `IO8`) is left `NC`, risking unreliable Joint Download Boot entry

- **File(s):**
  - `hardware/tools/gen_sch.py` line 59 (`"16": NC`)
  - `hardware/ct62-slot-shuttle.kicad_sch` (`U1` pin `16` no-connect)
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`U1` pad `16` at `(8.790, 20.670)` unconnected)
- **Evidence:**
  - ESP32-C3 has three strapping pins sampled on `EN` release: `GPIO2`, `GPIO8`, and `GPIO9`. Per the Espressif *ESP32-C3 Series Datasheet* (§3.3) and *Hardware Design Guidelines*, normal SPI Flash boot (`GPIO9 = 1`) ignores `GPIO8`, **but Joint Download Boot (`GPIO9 = 0`, used whenever `SW2` BOOT or `Q2` asserts download mode for USB-C recovery/initial flash or UART flashing) strictly requires `GPIO8 = 1` (HIGH)** (`GPIO8 = 0, GPIO9 = 0` is an invalid boot mode).
  - Unlike `GPIO9`, ESP32-C3 `GPIO8` has **no internal pull-up during reset**. Inside `HT-CT62`, `GPIO8` drives `Semtech SX1262` `NSS` (SPI chip select), which per the `SX1262` datasheet is also a high-impedance CMOS input (`±1 µA` leakage, no internal pull-up). Unless Heltec populates an undocumented pull-up resistor inside the `HT-CT62` shield can (not verifiable from the repo files), `IO8` floats at reset, risking intermittent download-boot failure and leaving `SX1262` `NSS` floating while C3 is in reset.
- **Fix:**
  - Add a `10 kΩ` 0402 pull-up resistor from `U1` pin `16` (`IO8`) to `+3V3` (matching `R7` on `IO2`). Holding active-low `SX1262` `NSS` high during reset/bootloader is standard SPI practice and remains completely harmless (`~5 kΩ` effective, `<0.7 mA`) even if an internal `10 kΩ` pull-up exists inside the module.

### [I3] `J2` (USB-C) has zero PCB-edge overhang and sits `0.5 mm` *inboard* of the CrowPanel PCB edge, impeding USB-C plug insertion in an enclosure

- **File(s):**
  - `hardware/tools/gen_pcb.py` lines 6, 16, 24 (`Y0 = -12.5`, `"J2": (0.0, -8.85, 180, "F")`)
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`J2` at `(0.000, -8.850)` relative, `Edge.Cuts` top edge at `y = -12.500`)
- **Evidence:**
  - **Missing connector lip overhang:** With `J2` (`Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12`) at `(0, -8.85)` rotated `180°`, its rear shield slots sit at `y = -5.720 mm`, front shield slots at `y = -9.900 mm`, and `F.Fab` front mouth at `y = -12.500 mm` — `0.00 mm` flush with `Edge.Cuts` (`Y0 = -12.50 mm`). HRO's `TYPE-C-31-M-12` mechanical drawing (`1-1P320120243.pdf`) places the PCB edge `5.79 mm` ahead of the rear shield-slot centerline (`y = -5.720 - 5.790 = -11.510 mm`), so the front `~0.99 mm` of the USB-C shell overhangs the PCB edge. Without that overhang, any enclosure wall or thick USB-C cable overmold face seated against the board edge can prevent full plug engagement.
  - **Recessed behind panel & case perimeter:** `gen_pcb.py` line 6 states the CrowPanel PCB edge is `13 mm` past slot center (`y = -13.0 mm`), and the 7" display bezel + acrylic case wall sit even further in `-y`. Placing `J2`'s mating face at `y = -12.5 mm` (`0.5 mm` *inside* the panel PCB edge) means a standard USB-C plug (`6.65 mm` tongue ahead of an `~11–12 mm × 6.5 mm` plastic boot) cannot reach `J2` through a normal USB-C case cutout (Spec §2 Goal 6 & §6a line 130) unless the case has an oversized recessed aperture large enough to admit the entire cable overmold.
- **Fix:**
  - Recess `Edge.Cuts` behind `J2`'s mouth by `~1.0 mm` (`5.79 mm` ahead of `J2`'s rear shield slots) so the receptacle shell overhangs the PCB edge per HRO's datasheet.
  - Check the 7" CrowPanel + acrylic case wall X/Y position: because the shuttle rides `~7.5 mm` above the panel back PCB on the socket+header stack, either extend a top neck carrying `J2` outward in `-y` so `J2`'s mouth meets the enclosure wall, or document the required oversized cable-boot cutout depth/width for enclosure builders.

### [I4] `J2` USB-C `0.200 mm` pad spacing violates PCBWay's `0.22 mm` minimum for Matte Black solder mask dams

- **File(s):**
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`J2` SMD pads `A1..B12` at `y = -4.805`; `(pad_to_mask_clearance 0)`)
  - `hardware/ct62-slot-shuttle.kicad_pro` line 159 (`"solder_mask_to_copper_clearance": 0.0`)
  - `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` line 42 (*"matte black soldermask, white silk"*)
- **Evidence:**
  - `J2`'s 12 top-row SMD pads have **`0.200 mm`** copper-to-copper gaps (`0.300 mm` pads on `0.500 mm` pitch across `B8/A5/B7/A6/A7/B6/A8/B5`, and `0.600 mm` `VBUS`/`GND` pads at `±2.450 mm` and `±3.250 mm`).
  - KiCad DRC reported 0 solder-mask bridge errors only because `solder_mask_to_copper_clearance` is `0.0` with no `min_solder_mask_bridge` constraint configured.
  - PCBWay's DFM rules for **Black and Matte Black solder mask** require **`>= 0.22 mm` pad-to-pad spacing** to hold a solder mask bridge (vs `~0.19–0.20 mm` for standard Green). Submitting rev A in Matte Black will trigger a PCBWay DFM engineering hold (EQ) and remove the solder-mask dams between adjacent `VBUS`, `GND`, `D+`, `D-`, and `CC` pins, elevating reflow solder-bridging defects during PCBA.
- **Fix:**
  - Configure KiCad solder-mask rules (`0.04–0.05 mm` mask clearance, `0.10–0.13 mm` min web) and either trim `J2` pad widths slightly in a project-local footprint copy (`0.27–0.28 mm` signal pads, `0.56 mm` power pads -> `0.22–0.23 mm` gap) to preserve dams in Matte Black, switch to Green solder mask, or explicitly note gang-mask approval + PCBA AOI/X-ray inspection on `J2` in the fabrication notes.

### [I5] Open vias overlap/touch SMD paste pads (`cu_gap` down to `-0.068 mm`) and `ZONE_CONNECTION_FULL` solidly floods `/GND` into buyer-soldered `J1-6` and `0402` passives

- **File(s):**
  - `hardware/tools/gen_pcb.py` line 82 (`z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)`)
  - `hardware/tools/route_io.py`
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`(tenting (front yes) (back yes))`, `(plugging (front no) (back no))`, `(filling no)`)
- **Evidence:**
  - **Unplugged vias intersecting/tangent to SMD pads:** Freerouting placed 13 vias with `<= 0.043 mm` copper separation from SMD pads without via plugging/filling (VIPPO):
    - Via `(-1.913, 7.839)` (`/USB_3V3`, `0.35 mm` drill / `0.70 mm` pad) **overlaps `R8` pad 1 copper by `-0.068 mm`** (drill hole edge `0.107 mm` from SMD pad);
    - Via `(2.936, 0.564)` (`/VBUS`, `0.35 mm` drill) **overlaps `F1` pad 1 copper by `-0.033 mm`** (hole `0.142 mm` from pad);
    - Vias tangent (`0.003–0.037 mm` copper gap, `0.153–0.212 mm` hole-to-pad) to `U1` pads `2, 17, 18, 19`, `U5` pads `1, 6` (`SC-70-6`), `U2` pad `1`, `C4` pad `1` (`0402`), `R3` pad `1` (`0402`), `SW2` pad `1`, and `J2` pad `B5` (`0.30 mm` USB-C pad).
    Standard LPI tenting does not seal vias whose annular ring merges with an adjacent SMD solder-mask opening; molten solder paste wicks into the open `0.30–0.35 mm` hole during reflow, risking solder-starved joints and `0402`/`SC-70` tombstoning.
  - **Zero thermal relief on buyer-soldered THT `J1-6` and `0402` passives:** `ZONE_CONNECTION_FULL` floods both `F.Cu` and `B.Cu` `/GND` pours `360°` solidly into:
    1. **`J1` pad 6 (`(-7.75, 5.08)`, `/GND` 1.0 mm THT)**, which the buyer hand-solders from the top side (`progress.md` line 56) just **`1.17 mm`** from `U4` (`LM66100DCK` SC-70-6; `J1` pad 5 is `1.15 mm` from `U4`). Heating a dual-plane solid-flooded barrel requires prolonged high iron heat right next to `U4`, risking cold THT joints, melted header plastic, or damaged `U4`.
    2. One pad of nine `0402` components (`C2–C6, R2, R4, R5, R6`) whose opposite pad connects only to a narrow trace, creating asymmetric reflow wetting forces (tombstoning).
- **Fix:**
  - Change `/GND` zone pad connections in `gen_pcb.py` line 82 to `pcbnew.ZONE_CONNECTION_THERMAL` (or at minimum enable thermal reliefs on THT pads and 2-terminal `0402` footprints).
  - Pull all open vias at least `0.25 mm` (drill-edge to pad-edge, with `>= 0.10–0.15 mm` intact solder-mask dam) clear of SMD pads.

### [I6] `J1` is not marked `DNP` or `Exclude from Position Files` in the schematic or PCB files

- **File(s):**
  - `hardware/tools/gen_sch.py` line 126 (`[Sym("dnp"), Sym("no")]`)
  - `hardware/ct62-slot-shuttle.kicad_sch` (`J1`: `(in_bom yes) (on_board yes) (dnp no)`)
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`J1`: `DNP=False`, `ExBOM=False`, `ExPos=False`, `Layer=F.Cu`)
  - `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` lines 56, 58
- **Evidence:**
  - Task 7 Critical `C1` (*"J1 fitted on wrong side by assembler"*) was disposed in `progress.md` lines 56 & 58 by shipping the `1×7` male headers loose and restricting PCBWay to top-side SMT (`J1` DNP).
  - However, in both `ct62-slot-shuttle.kicad_sch` and `ct62-slot-shuttle.kicad_pcb`, `J1` still carries `dnp = no`, `in_bom = yes`, `ExPos = False`, and sits on `F.Cu`. Any standard KiCad BOM/CPL export (`--exclude-dnp`) includes `J1` on the top side unless manually stripped in Task 8.
- **Fix:**
  - Set `dnp = yes` (and `exclude_from_pos_files = yes`) for `J1` directly in `gen_sch.py` and `gen_pcb.py` so generated fabrication/assembly outputs match the loose-headers decision automatically.

---

## Minor

### [M1] `USB_DP`/`USB_DM` bypass `U2` flow-through ESD routing, form a `>100 mm²` loop on `B.Cu`, and bias `U2` pin 5 upstream of `F1`

- **File(s):**
  - `hardware/tools/gen_sch.py` lines 80–81 (`U2`)
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`/USB_DP` `42.78 mm` / 3 vias; `/USB_DM` `38.11 mm` / 2 vias)
- **Evidence:**
  - `J2` pad `A6` (`/USB_DP`) drops through via `(0.377, -3.438)` straight to `B.Cu` and down to `U1` pad `18`, leaving `U2` (`USBLC6-2SC6`) pad `6` on a side stub rather than ST's flow-through layout (`J2 -> U2 pins 1,3 -> across package -> U2 pins 6,4 -> U1`).
  - On `B.Cu`, `/USB_DP` swings out to `x = +8.93 mm` while `/USB_DM` runs down `x = -0.30 mm` (`3.6–9.2 mm` separation, `4.67 mm` skew, crossing split `B.Cu` ground paths, plus a `0.187 mm` stub segment on `F.Cu`). While acceptable functionally for 12 Mbps Full-Speed USB, the `>100 mm²` differential loop beside a +21 dBm 915 MHz radio degrades ESD clamping and Part 15B unintentional radiator margin (Spec §6a line 128).
  - `U2` pin `5` connects to raw `VBUS` upstream of `F1` (`500 mA` polyfuse), leaving `U2`'s internal VBUS Zener unprotected by `F1` during sustained VBUS overvoltage. Also, when USB is unattached while panel-powered, C3's internal `1.5 kΩ` `D+` pull-up (`GPIO19`) conducts through `U2`'s upper steering diode onto `VBUS` (`~2.6 V` open-circuit, `<1.8 mA`).
- **Fix:**
  - Route `USB_DP`/`USB_DM` as a tightly coupled pair (`0.25 mm` trace / `0.20 mm` space over unbroken ground) strictly flow-through across `U2`; move `U2` pin `5` to `VBUS_F` (after `F1`); optionally add a `47–100 kΩ` bleed resistor from `VBUS_F` to `GND` so unattached `VBUS` stays `<0.1 V`.

### [M2] Custom `shuttle:HT-CT62` 90°-CCW zero-rotation convention, hidden refdes, zero fiducials, `1.0 mm` under-body paste, and corner/2.4G IPEX keepouts

- **File(s):**
  - `hardware/tools/gen_lib.py` lines 19–50; `hardware/lib/shuttle.pretty/HT-CT62.kicad_mod`
  - `hardware/tools/gen_pcb.py` lines 113, 132–141; `hardware/ct62-slot-shuttle.kicad_pcb`
- **Evidence:**
  - All 22 pin numbers/signals and 2D non-mirrored chirality of `shuttle:HT-CT62` match the Heltec HT-CT62 Rev 1.1 datasheet and KiCad 10's stock `RF_Module:Heltec_HT-CT62`, **except** `shuttle:HT-CT62` at `0°` places Pin 1 at **bottom-left** `(-8.79, +6.35)` (90° CCW from IPC / KiCad stock top-left `(-6.35, -8.89)`). Because all silkscreen reference designators are hidden (`gen_pcb.py` line 113) and the board has **zero fiducials**, PCBWay's CPL intake could mis-rotate `U1` by 90° unless caught at DFM preview.
  - `shuttle:HT-CT62` lands (`1.8 × 0.8 mm` at `x = ±8.79 mm`) extend `1.00 mm` under the module body with full `F.Paste` aperture (vs KiCad stock `1.5 × 1.0 mm` centered on `±8.89 mm`, `0.75 mm` under body), increasing risk of reflow solder beads under the module soldermask.
  - `under-module top keepout` (`±7.3 × ±8.4 mm`) is smaller than the `17.78 × 17.78 mm` (`±8.89 mm`) module body, letting `F.Cu` `/GND` copper fill under all four corners of `U1`, and `2.4G IPEX keepout` (`x = -7.3..-3.6`) stops short of the 2.4G IPEX outline (`x = -8.255..-4.445`, leaving `B.Cu` ground under its outer edge).
- **Fix:**
  - Expand `under-module top keepout` (zone fills) to `±8.89 mm` and IPEX keepouts to `|x| = 8.26 mm`; pull back `F.Paste` under the module body; add three `1.0 mm` top-side SMT fiducials; and highlight `U1` Pin-1 bottom-left orientation on the assembly drawing / PCBWay CPL notes.

### [M3] Top silkscreen prints `"PIN 1"` directly adjacent to Pin 7 of `J9`/`J11`, and 15 silkscreen features overlap open via holes

- **File(s):**
  - `hardware/tools/gen_pcb.py` lines 144–163
  - `hardware/ct62-slot-shuttle.kicad_pcb` (`F.SilkS`, `B.SilkS`, `(subtractmaskfromsilk no)`)
- **Evidence:**
  - `J9`/`J11` Pin 1 is at `y = -7.62 mm` (top, beside `J2`), while Pin 7 is at `y = +7.62 mm` (bottom, above `U1`). `gen_pcb.py` line 158 prints `PIN 1 [▲] PIN 1` at `y = +9.3 mm` — placing the literal text `"PIN 1"` right underneath **Pin 7** (`1.68 mm` away) while the actual Pin-1 dots at `(-9.55, -7.62)` and `(+9.55, -7.62)` have no `"1"` label. (A 180° reverse insertion is non-destructive because panel `3V3`/`GND` hit shuttle `NC` pins `J1-10`/`J1-9`, though shuttle `P3V3_PANEL`/`GND` load panel `I2C1 SDA/SCL`.)
  - Fifteen silkscreen items hit open via drill holes, including `B.SilkS` `"US [ ] EU [ ] S/N _______"` at `(-10.05, 24.48)`, `"CT62 SLOT SHUTTLE rev A"` at `(-10.05, 27.45)`, `F.SilkS` `"PIN 1"` at `(-2.55, 9.45)`, `"BOOT"` at `(11.10, -6.77)`, and `U2/U3/U5/R8/F1` outlines; `subtractmaskfromsilk` is also set to `no`.
- **Fix:**
  - Add `"1"` labels directly beside the square Pin-1 pads at `y = -7.62 mm` and reword `y = +9.3 mm` to `"▲ PIN 1 / PANEL EDGE"`; nudge stitching vias clear of silkscreen text; set `subtractmaskfromsilk yes` for Gerber export.

### [M4] `R9` (`10 kΩ` to `P3V3_PANEL`) pulls `ESP32-C3` `U0RXD` (`GPIO20`) LOW when USB-powered inside an unpowered panel

- **File(s):**
  - `hardware/tools/gen_sch.py` lines 96–100 (`R9`, `R10`, `R11`)
- **Evidence:**
  - Once `[C1]` is fixed so USB no longer back-feeds `P3V3_PANEL`, running the shuttle from USB-C while plugged into an unpowered panel leaves `P3V3_PANEL = 0 V`. `R9` (`10 kΩ` to `P3V3_PANEL`, parallel with the unpowered panel's TX pin via `22 Ω`) then acts as a pull-down on `U1` pin `19` (`GPIO20` / `U0RXD`), holding `UART0/1 RX` near `0 V` (break state) against C3's `~45 kΩ` internal weak pull-up. Any ground/rail bounce on the unpowered panel around the CMOS threshold during USB-C flashing or bench debug can inject stray bytes into ROM Joint Download Boot's UART0 listener or `UART1`.
  - Conversely, when unplugged from the panel (`P3V3_PANEL` floating), `C3_TX` (`3.3 V`) biases the shared `P3V3_PANEL` node up to `3.3 V` via `R11 (2.2 kΩ) + R10 (10 kΩ)` (filtered at `fc ≈ 16 Hz` by `C6 = 1 µF`), energizing exposed header pin `J1-5` through `12.2 kΩ` (`0.27 mA` max short-circuit current — safe, but worth noting).
- **Fix:**
  - Acceptable if documented ("flash over USB-C with panel powered or shuttle unplugged, or ensure unpowered panel rail is quiet"); optionally add a `2.2 kΩ` series resistor between `J1-1` (`PANEL_TX`) and `U1-19` (`RXD`) for symmetric pin fault protection.

### [M5] Unrecorded second DRC warning (`J1` `lib_footprint_mismatch`), `28.0 mm` vs `27 mm` width record, and no-op CLI arg in `check_design.py`

- **File(s):**
  - `hardware/ct62-slot-shuttle.kicad_pcb`
  - `hardware/tools/gen_pcb.py` lines 16, 114–120
  - `hardware/tools/check_design.py` line 2
  - `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` lines 54–55, 67
- **Evidence:**
  - `kicad-cli pcb drc --severity-all --schematic-parity` emits **2** `lib_footprint_mismatch` warnings (`J2` *and* `J1`, because `gen_pcb.py` mutates `J1`'s layers in-place after loading `shuttle:CrowPanel_Slot_2x1x7_15.50mm`), whereas `progress.md` lines 54–55 record only 1 warning (`--severity-error` in line 67 suppressed warnings).
  - `gen_pcb.py` line 16 defines `X0, X1 = -14.0, 14.0` (`28.0 × 41.5 mm` outline), whereas `progress.md` line 55 logs `27 x 41.5 mm`.
  - `check_design.py` line 2 advertises `<board.kicad_pcb-check-json-or-skip>`, which `main` never reads.
- **Fix:**
  - Emit `CrowPanel_Slot_2x1x7_15.50mm` graphics directly on `B.SilkS`/`B.CrtYd`/`B.Fab` in `gen_lib.py` so `J1` matches its library footprint without mutation; correct the `28.0 × 41.5 mm` dimension note; and either implement PCB checks in `check_design.py` or remove the unused argument from its docstring.

---

## Verified Pass Items (Checked Against Spec & Datasheets)

- **Panel slot 3D mating & pitch (`J1`):** Two `1×7` `2.54 mm` rows spaced `15.50 mm` apart (`x = -7.75, +7.75`, `y = -7.62 .. +7.62`), `1.0 mm` drills / `1.7 mm` pads. With male headers mounted on the shuttle underside (`B.Cu`) and components facing up (`F.Cu`), top view matches Elecrow's EAGLE top view (`J9` left, `J11` right, Pin 1 at `-y` toward panel edge) with **no mirroring error**. Unused SPI (`J9-2..4`), I2C (`J11-2..3`), and `5V_W` (`J9-7`) pins are left unconnected per Spec §4.
- **HT-CT62 pin map (`U1`):** All 22 pin numbers and assignments (`1: 2.4G_ANT`, `2: GND`, `3..7: IO7..IO3`, `8: IO2`, `9..10: IO1..IO0`, `11: EN`, `12: VDD`, `13: GND`, `14: IO10`, `15: IO9`, `16: IO8`, `17: IO18`, `18: IO19`, `19: RXD`, `20: TXD`, `21: GND`, `22: LORA_ANT`), `17.78 × 17.78 mm` outline, `1.27 mm` pitch, and 2D pad chirality match Heltec's HT-CT62 Rev 1.1 pin table and KiCad 10's stock `RF_Module:Heltec_HT-CT62`.
- **UART crossover & Firmware match:** Panel TX (`J9-1` = `J1-1`) routes to `U1-19` (`GPIO20` / `RXD`); `U1-20` (`GPIO21` / `TXD`) routes through `R11` (`2.2 kΩ`) to Panel RX (`J11-1` = `J1-8`), matching `SERIAL_RX=20` / `SERIAL_TX=21` in `0001-heltec_ct62-add-slot-companion-UART0-build-targets.patch` and `{tx:53, rx:54}` / `{tx:27, rx:28}` in `0002-p4-Serial-slot-radio-link-with-pin-pair-auto-detect.patch`.
- **USB polarity & Type-C CC termination:** `J2` `A6/B6` (`D+`) -> `U1-18` (`IO19` / `USB_D+`), `J2` `A7/B7` (`D-`) -> `U1-17` (`IO18` / `USB_D-`), `P_LORA_TX_LED=18` unflagged in firmware patch, and independent `5.1 kΩ` pull-downs `R5`/`R6` on `CC1`/`CC2` ensure USB-C-to-C cable VBUS enablement.
- **Bulk decoupling package (`C1`):** `1206` `22 µF 10 V X5R` placed `~3.6 mm` from `U1` pin `12` (`VDD`) alongside `C2` (`100 nF 0402`).

---

## Declined to Judge

Judging strictly from the files present in the repository, the following items cannot be verified without external files, physical hardware, or live vendor quotes:

1. **CrowPanel 7" (`V1.1, V1.2, V1.3, V2.0`) EAGLE `.sch`/`.brd` mechanical keepouts and panel-side `GPIO9/10` wiring:** Elecrow's EAGLE design files (referenced in Spec §4 line 56 as living in an external scratchpad `p4sch/`) are not in the repo. Cannot verify whether any tall panel component within `x = ±14.0 mm, y = -12.5..+29.0 mm` interferes under the `~7.5 mm` mated header height (Spec §6a line 132, §10 line 188), whether panel `GPIO9`/`GPIO10` share nets/pulls with the onboard ESP32-C6 co-processor on any revision, or physical multimeter confirmation of `J9-5` (`3.3 V`) / `J9-6` (`GND`) on real hardware (Spec §9 line 173).
2. **HT-CT62 physical castellation end-margin (`2.54 mm` centered assumption) and internal module schematic:** Neither `HT-CT62(Rev1.1).pdf` nor `HT-CT62_Schematic_Diagram.pdf` is committed in the repo, and the 1:1 physical paper fit test (`hardware/fit-test/`, `progress.md` lines 27, 39) remains unexecuted pending hardware delivery. Cannot confirm physical pad registration on a real `HT-CT62` can or whether an internal pull-up exists on `GPIO8`/`NSS` inside the module.
3. **Panel 3.3 V rail (`MT3406`-class buck) transient droop under `+21–22 dBm` (`~120 mA`) LoRa TX bursts:** Bench Task 4 (`progress.md` lines 9, 27; Spec §8 step 1, §9 line 172) has not been performed; adequacy of `22 µF + 100 nF` without panel brownout at full LCD brightness requires oscilloscope testing on hardware.
4. **Enclosure Z-stack height, U.FL pigtail bend-radius clearance, and USB-C wall alignment:** No acrylic case CAD/DXF exists in the repo (Spec §2 Goal 6: *"The acrylic case isn't cut yet"*). Total stack height (`~5.0 mm` panel socket + `~2.5 mm` header insulator + `1.6 mm` PCB + `2.8 mm` `HT-CT62` + mated IPEX/U.FL connector bend radius) against the case backplate cannot be judged.
5. **Deferred Tasks 8–10 production/commercial artifacts:** Exact component MPNs and ratings (e.g., `F1` `500 mA` polyfuse `I_hold`/`I_trip`/`R_max` and `0402` capacitor voltage ratings), PCBWay `HT-CT62-HF` sourcing availability and `<= $20` @ 50-unit landed BOM cost target (Spec §6a line 135), FCC Part 15B unintentional-emitter SDoC verification (Spec §6a line 128), production `flash_and_test.py` script (Spec §6a lines 138–140), and buyer quick-start documentation (Spec §6a line 141) are not yet in the frozen rev A files.
