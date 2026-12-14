# CT62 Slot Shuttle — Rev A.1 PCB Verification Review (`carbon-findings.md`)

- **Reviewed commit:** `c65141d` (Rev A.1)
- **Reviewed against:**
  - Spec: `2026-12-13-ct62-slot-shuttle-design.md`
  - Ledger: `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md`
  - Consolidated Rev A baseline: `reviews/rev-a-consolidated.md` (`F1`–`F23`)
  - Datasheets: Heltec `HT-CT62` V1.1, Espressif `ESP32-C3` Family Datasheet, TI `TPS2116` (`SLVSFG1A`), TI `SN74LVC1T45` (`SCES515`), TI `TPD2E2U06` (`SLVSAC0`), Diodes Inc. `AP2112`, Hroparts `TYPE-C-31-M-12`, PCBWay Standard & Matte Black Solder-Mask Capabilities
- **Independent tool verification executed (KiCad 10.0.6 CLI + Python API, read-only into scratch):**
  - `gen_sch.py` parity: `ct62-slot-shuttle.kicad_sch` matches `gen_sch.build()` byte-for-byte
  - `kicad-cli sch erc --severity-all`: **0 errors, 0 warnings**
  - `kicad-cli pcb drc --severity-all --schematic-parity`: **0 errors, 0 warnings, 0 unconnected items, 0 schematic-parity issues**
  - `check_lib.py`, `check_design.py`, `check_board.py`: **ALL PASS**
  - `test_checks.py`: **ALL PASS** (real design clean; all 25 negative mutations caught)
  - Manufacturing exports audited directly: `bom.csv` (`--exclude-dnp`), `pos.csv` (`--exclude-dnp`), and plotted Gerbers (`F_Cu.gtl`, `B_Cu.gbl`, `F_Mask.gts`, `B_Mask.gbs`, `F_Paste.gtp`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `Edge_Cuts.gm1`)

---

## Executive Summary

Rev A.1 (`c65141d`) resolves **every Critical electrical, back-feed, strap/reset, BOM/CPL, via-in-pad, thermal-relief, Matte Black mask-dam, and module-footprint blocker** from Rev A (`9d9faec`).

- **Critical Findings:** **0**
- **Important Findings:** **3**
  - **`I1`:** `F.Cu` signal traces (`/CC2`, `/USB_DP`) and untented-ring vias (`(1.96, -9.87)` on `/USB_DP`, `(1.25, -6.64)` on `/CC1`) are routed directly underneath `J2`'s grounded stainless-steel USB-C shell (`y = -11.50 .. -5.80 mm`), separated from stamped steel under cable-insertion leverage by only LPI solder mask.
  - **`I2`:** Power rails `/+3V3` (**77%**, `77.78 / 101.22 mm`), `/P3V3_PANEL` (**62%**, `45.63 / 74.07 mm`), and `/LDO_OUT` (**48%**, `7.60 / 15.87 mm`) autorouted at **`0.150 mm` (`6 mil`)** instead of the `0.400 mm` `Power` netclass width because `U4`'s `0.270 mm` pads on `0.500 mm` pitch triggered a whole-net width fallback to `m_TrackMinWidth = 0.15 mm`, adding `~200–250 mΩ` of unnecessary copper resistance on the `170 mA` TX path.
  - **`I3`:** `make_fit_test.py`, `fit-test/fit-test.kicad_pcb`, and `renders/fit-test-1to1.pdf` still place the retired custom `shuttle:HT-CT62` footprint (`1.8 × 0.8 mm` pads, unrotated) instead of stock `RF_Module:Heltec_HT-CT62` (`1.0 × 1.5 mm` pads, rotated `90°`), leaving the Task 6 1:1 paper fit test out of sync with the board (`F14` partial).
- **Minor Findings:** **5**
  - **`M1`:** `/USB_DP` (`58.97 mm`, 4 vias) and `/USB_DM` (`46.34 mm`, 2 vias) still tee off to `U2` via `2.6–3.8 mm` stubs and split across the board (`12.63 mm` skew, `> 120 mm²` loop area; functional at 12 Mbps Full-Speed, `F6` partial).
  - **`M2`:** `(subtractmaskfromsilk no)` remains off in `.kicad_pcb` (`0` mask knockouts in `F_Silkscreen.gto`), and graphical silkscreen shapes (`PCB_SHAPE_T` Pin-1 triangle/dots and `U2`/`SW1`/`SW2`/`J1` outlines) hit **7 open `0.30 mm` via holes** (`F13` partial).
  - **`M3`:** Tight `0.68–0.69 mm` edge-to-edge clearance between buyer-soldered `J1` pads 5/6/7 and top-side `0402` parts `C6` and `R14`.
  - **`M4`:** Top fiducials `FID1–FID3` are clustered in the bottom 23% of the board (`y = +18.5 .. +28.0 mm`, `9.5 mm` Y-span), `23.8 mm` away from `0.50 mm`-pitch `J2`.
  - **`M5`:** `R12` (`180k`) and `R13` (`100k`) export to `bom.csv` without `"1%"` in their value field (5% substitution pushes worst-case `TPS2116` rising threshold to `3.23 V`), plus two minor checker blind spots (`check_board.py` skips same-net pad gaps; `check_design.py` does not assert `F1` fuse or decoupling caps).

### Focus-Area Summary

| Focus Area | Status | Rev A.1 Verification Notes |
|---|---|---|
| **1. Power paths & back-feed (`TPS2116DRL`)** | **PASS (layout: `I2`, BOM: `M5`)** | `U4` (`TPS2116DRL`) pinout, priority mode (`MODE = VIN1 = P3V3_PANEL`), `PR1` `180k/100k` 1% divider (`2.54–3.06 V` worst-case), `R14 = 100k` panel pull-down, and `R15 = 100k` `VBUS_F` bleed verified across all states (panel-only, USB-only, dual-powered, brownout/ramp). Reverse current blocked on both channels. Fix `0.15 mm` power trace width (`I2`) and tag `R12`/`R13` `1%` (`M5`). |
| **2. Reset / boot vs panel `GPIO9/10`** | **PASS** | `JP1` (`RESET`) and `JP2` (`BOOT`) ship normally open with zero `F.Paste` openings, `ExBOM=True`, `ExPos=True`. `R2/R4 = 10 kΩ` on MOSFET side keep `V_GS ≤ 0.83 V` (`< V_GS(th) min = 1.0 V`) against ESP32-P4 weak pull-ups (`≥ 30 kΩ`) if bridged. |
| **3. UART direction & domain isolation** | **PASS** | `2× SN74LVC1T45DCK` (`U6`: `C3_TX → PANEL_RX`; `U7`: `PANEL_TX → C3_RX`), `DIR` tied to `VCCA` on each driver side, `R14 = 100k` defines `0 V` on unplugged `P3V3_PANEL` for `I_off` Hi-Z (`≤ 10 µA` max over temp), `10 kΩ` idle-high pull-ups (`R9–R11`, `R16`) on each side's own rail, `C7/C8 = 100 nF` local decoupling. |
| **4. USB `D+/D-` & USB-C** | **NEEDS FIX (`I1`, `M1`)** | `J2` `A6/B6 (D+) → IO19` and `A7/B7 (D-) → IO18`, dual `5.1 kΩ` `CC1/CC2` `Rd` (`R5/R6`), `U2` (`TPD2E2U06DCK`, no `VBUS` pin), and `~0.50 mm` shell overhang verified. Remove `F.Cu` `/CC2` & `/USB_DP` copper/vias from beneath `J2`'s grounded steel shell (`I1`); clean up `U2` stubs/split loop if re-routing (`M1`). |
| **5. ESP32-C3 strap pins** | **PASS** | `EN` (`10 kΩ + 1 µF`), `GPIO9` (`10 kΩ` pull-up), `GPIO2` (`10 kΩ` pull-up), and `GPIO8` (NC externally; internal `10 kΩ` on module `LoRa_NSS`, bench-checked in Task 4) all verified. |
| **6. Footprints vs datasheets** | **PASS (`fit-test`: `I3`)** | `U1` (`RF_Module:Heltec_HT-CT62` at `90°`), `U4` (`shuttle:SOT-583-8_Narrow`), `U6/U7` (`SOT-363_SC-70-6`), `U2` (`SOT-323_SC-70`), `J2` (`USB_C_HRO_TYPE-C-31-M-12_Narrow`), and `J1` (`CrowPanel_Slot_2x1x7_15.50mm`) all match datasheet pin maps and CCW/slot numbering. Update `fit-test` (`I3`). |
| **7. PCBWay Matte Black DFM & buyer fit** | **PASS (`M2`, `M3`, `M4`)** | Exported `F_Mask.gts` preserves **12 discrete openings on `J2`** (`0.1300 mm` / `5.12 mil` min dam) and **8 discrete openings on `U4`** (`0.1300 mm` / `5.12 mil` dam), clearing PCBWay's `4.5 mil` (`0.114 mm`) Matte Black bridge minimum. All vias clear SMD pads by `≥ 0.25 mm`; thermal reliefs active; `J1` excluded from `bom.csv` & `pos.csv`. Minor silk/iron-clearance/fiducial-spread polish in `M2`–`M4`. |

---

## Gerber & Manufacturing Export Verification (Task 8 Open Items)

To verify the open items recorded in `progress.md` line 94 directly against KiCad 10.0.6 output files:

1. **Matte Black solder-mask dams in `ct62-slot-shuttle-F_Mask.gts` (`pad_to_mask_clearance = 0.05 mm`, `solder_mask_min_width = 0.10 mm`):**
   - **`J2` (`shuttle:USB_C_HRO_TYPE-C-31-M-12_Narrow`):** Plots as **12 discrete `G36/G37` mask openings** (zero merged/ganged openings):
     - Signal openings (`A5, B7, A6, A7, B6, A8, B8, B5`): `0.3700 × 1.5500 mm` on `0.5000 mm` pitch → **`0.1300 mm` (`5.12 mil`) mask dam** between every signal pair.
     - VBUS-to-signal transition (`B9↔A5` and `B5↔A9`): **`0.1850 mm` (`7.28 mil`) mask dam**.
     - Outer GND-to-VBUS pairs (`A1/B12↔A4/B9` and `B4/A9↔B1/A12`): `0.6600 × 1.5500 mm` openings on `0.8000 mm` pitch → **`0.1400 mm` (`5.51 mil`) mask dam**.
   - **`U4` (`shuttle:SOT-583-8_Narrow`):** Plots as **8 discrete `G36/G37` mask openings** (`0.7700 × 0.3700 mm` on `0.5000 mm` pitch) → **`0.1300 mm` (`5.12 mil`) mask dam** between every adjacent pin (`1↔2`, `2↔3`, `3↔4`, `5↔6`, `6↔7`, `7↔8`).
   - All fine-pitch mask dams exceed PCBWay's Matte Black `4.5 mil` (`0.1143 mm`) minimum bridge specification.
2. **Paste Gerber (`ct62-slot-shuttle-F_Paste.gtp`):** `128` SMD paste flashes total; **0 flashes** on `JP1`, `JP2`, `J1`, or `FID1–FID3`.
3. **BOM (`sch export bom --exclude-dnp`) & Position (`pcb export pos --exclude-dnp`):**
   - `bom.csv`: 35 populated line items (`J1`, `JP1`, `JP2`, `FID1–FID3` all excluded).
   - `pos.csv`: 38 top-side entries (35 populated SMD parts + `FID1–FID3`; `J1`, `JP1`, `JP2` excluded).

---

## Rev A Consolidated Findings (`F1`–`F23`) Closeout Matrix

| Rev A # | Topic | Rev A.1 Status | Verification Evidence |
|---|---|---|---|
| **F1** | `LM66100` `~CE` grounded / rail back-feed | **RESOLVED** | Replaced by `U4` (`TPS2116DRL`): `1=GND`, `2/7=+3V3`, `3=P3V3_PANEL`, `4=PR1` (`R12=180k` / `R13=100k`), `5=P3V3_PANEL`, `6=LDO_OUT`, `8=NC`. Verified priority mode (`VIN1` > `2.54–3.06 V`), auto-switchover to `VIN2` (`LDO_OUT`) when `P3V3_PANEL = 0 V` (`MODE ≤ 0.35 V`, `PR1 < VREF`), and zero Hi-Z dropout during `0.35–1.6 V` panel ramp (`PR1 ≤ 0.57 V < 0.92 V`). |
| **F2** | Panel `GPIO9/10` holding `EN`/`IO9` active | **RESOLVED** | `JP1` (`RESET`) and `JP2` (`BOOT`) (`SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm`) isolate `J1-12/13` from `RST_GATE`/`BOOT_GATE` by default; no `F.Paste`, excluded from BOM/CPL. |
| **F3** | `100 kΩ` gate pull-downs vs P4 pull-ups | **RESOLVED** | `R2` and `R4` changed to `10 kΩ` on MOSFET gate nets (`RST_GATE`, `BOOT_GATE`); `10 / (30 + 10) × 3.3 V = 0.825 V < 1.0 V` (`2N7002` `V_GS(th) min`). |
| **F4** | UART unpowered-domain leakage & floating RX | **RESOLVED** | `U6` and `U7` (`SN74LVC1T45DCK`) isolate both UART directions via `I_off` (`R14 = 100k` grounds unplugged `P3V3_PANEL`), with `10 kΩ` pull-ups (`R9, R10` to `P3V3_PANEL`; `R11, R16` to `+3V3`) and `C7, C8` (`100 nF`) decoupling. |
| **F5** | `USBLC6` `VBUS` pin back-feed + `VBUS` bleed | **RESOLVED** | Replaced by `U2` (`TPD2E2U06DCK`, 3-pin `SOT-323_SC-70`: `1=USB_DP, 2=USB_DM, 3=GND`, no `VBUS` pin) + `R15 = 100k` bleed on `VBUS_F`. |
| **F6** | USB pair inline flow-through & coupled routing | **PARTIAL (`M1`)** | Top `GND` pour restored under `U1` and `U2` placed inline at `(0, -2.6)`, but Freerouting still branched `2.6–3.8 mm` stubs to `U2` and split `/USB_DP` (`58.97 mm`, 4 vias, wraps in front of `J2`!) from `/USB_DM` (`46.34 mm`, 2 vias). |
| **F7** | `J1` in BOM and top-side CPL | **RESOLVED** | `J1` has `dnp=True` and `exclude_from_pos_files=True`; confirmed absent from `--exclude-dnp` `bom.csv` and `pos.csv`. |
| **F8** | Vias touching/overlapping SMD pads | **RESOLVED** | Enforced by `.kicad_dru` (`physical_hole_clearance ≥ 0.25 mm` via-to-SMD), export keepouts, and `check_board.py`. Measured minimum via-drill-to-SMD-pad gap across entire PCB is `> 0.28 mm` (`0.265 mm` to `J2` THT shield slot). |
| **F9** | Solid `/GND` pours impeding soldering / reflow | **RESOLVED** | Both `/GND` pours use thermal reliefs (`0.25 mm` gap, `0.35 mm` spokes, `ISLAND_REMOVAL_MODE_ALWAYS`), with local solid connection override only on `J2` `SH` mechanical slots. |
| **F10** | Matte Black mask dams on `0.5 mm`-pitch parts | **RESOLVED** | `USB_C_HRO_TYPE-C-31-M-12_Narrow` (`0.23/0.24 mm` copper gaps) + `SOT-583-8_Narrow` (`0.23 mm` copper gap) + `0.05 mm` expansion / `0.10 mm` min web yield `0.130 mm` (`5.12 mil`) dams in `F_Mask.gts`. |
| **F11** | USB-C shell overhang at board edge | **RESOLVED** | `J2` moved to `(0.00, -9.31)` with `Y0 = -12.50 mm` → `0.51 mm` shell overhang past `Edge.Cuts`, matching Hroparts `5.79 mm` locating-hole-to-edge datum (`check_board.py` verified). |
| **F12** | Misleading `"PIN 1"` silkscreen near Pin 7 | **RESOLVED** | `"PIN 1"` text removed; Pin 1 indicated by filled dots beside `J9-1`/`J11-1` (`F.SilkS`), bars (`B.SilkS`), square pads, and panel-matching triangle mark. |
| **F13** | Silkscreen over via holes; `subtract-mask` off | **PARTIAL (`M2`)** | Text items (`PCB_TEXT_T`) now exclude vias, but `(subtractmaskfromsilk no)` is still off and graphical silkscreen shapes (`PCB_SHAPE_T`) hit 7 via holes. |
| **F14** | Switch `U1` to stock `RF_Module:Heltec_HT-CT62` + fit test | **PARTIAL (`I3`)** | Board and schematic use stock `RF_Module:Heltec_HT-CT62` at `90°` with matching body & IPEX keepouts, but `make_fit_test.py` / `fit-test-1to1.pdf` still use retired `shuttle:HT-CT62`. |
| **F15** | Add 3 top-side fiducials | **RESOLVED (`M4`)** | `FID1–FID3` (`Fiducial_1mm_Mask2mm` with `2.4 × 2.4 mm` `F.Cu` keepouts) added on top side (`9.5 mm` Y-spread noted in `M4`). |
| **F16** | `IO8` strap pull-up | **DECLINED (OK)** | Covered by internal `10 kΩ` `R1` on `LoRa_NSS` inside `HT-CT62`; Task 4 bench test confirms download mode. |
| **F17** | Strengthen `check_design.py` + negative tests | **RESOLVED (`M5`)** | `check_design.py`, `check_board.py`, and `test_checks.py` (25 mutations caught) added and passing (minor additions suggested in `M5`). |
| **F18** | Schematic text overlaps / readability | **RESOLVED** | `gen_sch.py` layout and `renders/schematic.pdf` verified clean and legible. |
| **F19** | Spec §6 / §9 outdated active-low reset text | **RESOLVED** | `2026-12-13-ct62-slot-shuttle-design.md` §6 and §9 updated to `TPS2116`, `2× SN74LVC1T45`, active-high `2N7002` + open `JP1/JP2`. |
| **F20** | Board dimensions (`28 × 41.5 mm`) & `--severity-all` DRC | **RESOLVED** | `progress.md` corrected; `renders/drc-severity-all.rpt` committed with 0 errors and 0 warnings. |
| **F21** | `J1` `lib_footprint_mismatch` DRC warning | **RESOLVED** | `gen_lib.py` places `J1` graphics natively on `B.*` layers; 0 `lib_footprint_mismatch` warnings in `--severity-all` DRC. |
| **F22** | `170 mA` 22 dBm TX panel rail droop | **DEFERRED (Task 4)** | Bench measurement item (note `I2`: widening `0.15 mm` power traces recovers `~35–42 mV` of margin). |
| **F23** | `20 × 30 mm` panel speaker outline overlap (`1.5 mm`) | **DEFERRED (Task 6/10)** | Physical fit-test and quick-start assembly-order item (`progress.md` line 70). |

---

## Critical Findings

*None.*

---

## Important Findings

### `I1` — `F.Cu` `/CC2` and `/USB_DP` traces and vias routed directly underneath `J2`'s grounded stainless-steel USB-C shell

- **File(s):** `hardware/ct62-slot-shuttle.kicad_pcb`, `hardware/tools/gen_pcb.py` (lines 24, 136–146), `hardware/renders/top.png`
- **Evidence:**
  - `J2` (`shuttle:USB_C_HRO_TYPE-C-31-M-12_Narrow` at `(0.00, -9.31)`, `rot = 180°`) has its SMD signal/power pad row centered at `y = -5.27 mm` (`y ∈ [-6.04, -4.49] mm`), while its grounded stainless-steel receptacle shell rests directly on the top (`F.Cu` / `F.Mask`) PCB surface across `x ∈ [-4.47, +4.47] mm`, `y ∈ [-12.50, -5.80] mm`.
  - Because there is no `F.Cu` track/via keepout under `J2`'s metal body (unlike `U1`'s `"under-module top keepout"`), Freerouting routed non-ground top-layer copper and vias directly under the steel housing:
    - **`/CC2` on `F.Cu` (`w = 0.25 mm`):** `(-1.75, -5.27) → (-1.75, -7.15) → (2.60, -11.50) → (4.68, -11.50)` — running diagonally across the middle of the connector floor and along `y = -11.50 mm` (`1.00 mm` inboard of the front PCB edge, directly under the front lip of the USB-C shell where cable insertion/prying force concentrates).
    - **`/USB_DP` on `F.Cu` (`w = 0.25 mm`) + via:** `(0.20, -6.36) → (0.20, -8.11) → (1.96, -9.87)` terminating at via `(1.96, -9.87)` right between the two NPTH locating holes under the steel shell.
    - **`/CC1` via:** `(1.25, -6.64)` on `F.Cu`/`B.Cu` under the rear of the shell.
  - Only a single coat (`~15–25 µm`) of LPI solder mask insulates these `F.Cu` features from `J2`'s grounded stamped-steel shell and bottom seam. Assembly clamping or repeated USB-C cable side-loading can abrade the mask against the front shell lip, shorting `/CC2` to `GND` (presenting `0 Ω` instead of `Rd = 5.1 kΩ` so USB-C/PD hosts refuse `VBUS` on that flip) or shorting `/USB_DP` to `GND` (breaking USB enumeration/flashing).
- **Fix:**
  - In `gen_pcb.py`, add an `F.Cu` rule area (`DoNotAllowTracks=True, DoNotAllowVias=True, fills=True`) covering `J2`'s metal floor forward of the SMD pads (`x ∈ [-4.10, +4.10] mm, y ∈ [-12.50, -6.15] mm`, keeping clear of the SMD pad exits at `y = -6.04 mm` and the `SH` slots at `x = ±4.32 mm`) so Freerouting exits `J2` rearward (`+y`) or drops vias behind `J2` before crossing on `B.Cu`.
  - Add a corresponding check in `check_board.py` asserting no non-`/GND` `F.Cu` track or via intersects `J2`'s forward shell footprint.

### `I2` — Power rails `/+3V3` (77%), `/P3V3_PANEL` (62%), and `/LDO_OUT` (48%) autorouted at `0.150 mm` (`6 mil`) instead of the `0.400 mm` `Power` netclass width

- **File(s):** `hardware/ct62-slot-shuttle.kicad_pcb`, `hardware/tools/route_io.py` (lines 7–19, 98–136), `hardware/tools/gen_pcb.py` (line 100), `hardware/renders/top.png`, `hardware/renders/bottom.png`
- **Evidence:**
  - `route_io.py` defines netclass `Power` with `0.400 mm` track width (`0.200 mm` clearance) for `/+3V3`, `/P3V3_PANEL`, `/LDO_OUT`, `/VBUS`, `/VBUS_F`, and `/GND`.
  - However, `/+3V3`, `/P3V3_PANEL`, `/LDO_OUT`, and `/GND` all terminate on `U4` (`shuttle:SOT-583-8_Narrow`), whose pads are `0.270 mm` wide on a `0.500 mm` pitch (`0.230 mm` pad-to-pad gap). Because a `0.400 mm` trace cannot connect to a `0.270 mm` pad on `0.500 mm` pitch while satisfying `0.200 mm` clearance (`0.200 + 0.135 + 0.200 = 0.535 mm > 0.500 mm`), the Specctra DSN/Freerouting pipeline fell back to `ds.m_TrackMinWidth = 0.150 mm` (`6 mil`) across the board rather than necking down locally at `U4`:
    - **`/+3V3`:** `77.78 mm` of `101.22 mm` (**77%**, 28 segments across `F.Cu` and `B.Cu`) is `0.150 mm` wide — including the primary feed down the board to `U1` pin 12 (`VDD`) and bulk/HF decoupling `C1`/`C2`.
    - **`/P3V3_PANEL`:** `45.63 mm` of `74.07 mm` (**62%**, 30 segments) is `0.150 mm` wide.
    - **`/LDO_OUT`:** `7.60 mm` of `15.87 mm` (**48%**, all 7 segments from `C4` into `U4` pin 6) is `0.150 mm` wide.
    - (`Default` net `/C3_RX` also routed 100% — `31.44 mm` — at `0.150 mm` instead of `0.250 mm`, whereas `/VBUS` and `/VBUS_F`, which do not touch `U4`, routed 100% at `0.400 mm`.)
  - On 1 oz (`35 µm`) copper (`~3.33 mΩ/mm` at `0.150 mm` vs `~1.25 mΩ/mm` at `0.400 mm`), `~60–75 mm` of series `0.150 mm` routing between `J1-5`, `U4`, and `U1-12` adds `~200–250 mΩ` of copper resistance (`2.5–3×` `TPS2116`'s `80 mΩ` typical `R_ON`), costing an unnecessary `~35–42 mV` IR drop during `170 mA` 22 dBm TX bursts plus added trace inductance to `C1`. While `0.150 mm` easily handles `170 mA` thermally (`< 1 °C` rise), the extra voltage drop eats directly into the tight margin between `P3V3_PANEL` (`~3.3 V`) and `U4`'s `3.06 V` worst-case switchover ceiling / `ESP32-C3`'s `3.0 V` minimum `VDD` highlighted in spec §9.
- **Fix:**
  - In `route_io.py` (`import` stage, before `stitch()` and `ZONE_FILLER`), run a post-route widening pass on `Power` (`0.15 → 0.40 mm`, fallback `0.30 mm`) and `Default` (`0.15 → 0.25 mm`) segments: for each thin segment, test `SHAPE_SEGMENT(start, end, target_w)` against foreign-net effective shapes at `0.20 mm` clearance (`0.15 mm` near `U4`) and promote its width whenever clear. Only the `~0.5–1.0 mm` fanout stubs entering `U4`'s `0.50 mm`-pitch pads will remain `0.15–0.20 mm`.
  - Add an assertion in `check_board.py` that at least `85%` of `/+3V3`, `/P3V3_PANEL`, and `/LDO_OUT` track length has width `≥ 0.35 mm`.

### `I3` — `F14` incomplete on fit-test artifacts: `make_fit_test.py` and `fit-test-1to1.pdf` still print the retired custom `shuttle:HT-CT62` footprint

- **File(s):** `hardware/tools/make_fit_test.py` (lines 5, 8–11, 23), `hardware/fit-test/fit-test.kicad_pcb`, `hardware/renders/fit-test-1to1.pdf`, `hardware/tools/gen_lib.py` (lines 16–53), `hardware/tools/check_lib.py`
- **Evidence:**
  - Consolidated Rev A finding `F14` (`reviews/rev-a-consolidated.md` line 40) required switching `U1` to KiCad's stock `RF_Module:Heltec_HT-CT62` footprint **and regenerating the 1:1 paper fit test from it**.
  - `make_fit_test.py` line 11 still loads `shuttle.pretty/HT-CT62.kicad_mod` (`1.8 × 0.8 mm` horizontal pads at `0°` rotation, extending `1.0 mm` deeper under the module body) rather than `RF_Module:Heltec_HT-CT62` (`1.0 × 1.5 mm` pads rotated `90°` CCW on `ct62-slot-shuttle.kicad_pcb`). `fit-test/fit-test.kicad_pcb` and `renders/fit-test-1to1.pdf` were not regenerated for Rev A.1, and `gen_lib.py` / `check_lib.py` still generate and validate the dead `shuttle:HT-CT62` footprint.
  - Using `renders/fit-test-1to1.pdf` for Task 6 would verify a land pattern that is no longer used on the PCB, and does not check the actual `28.0 × 41.5 mm` shuttle outline, `J2`'s `~0.50 mm` USB-C overhang, or the `20 × 30 mm` panel speaker clearance (`F23`).
- **Fix:**
  - Update `make_fit_test.py` to load stock `RF_Module:Heltec_HT-CT62` rotated `90°` (or plot the actual `ct62-slot-shuttle.kicad_pcb` `Edge.Cuts` + `J1` + `J2` + `U1` at 1:1 with the `50 mm` calibration bar), regenerate `fit-test/fit-test.kicad_pcb` and `renders/fit-test-1to1.pdf`, and delete unused `HT-CT62` generation from `gen_lib.py` and `lib/shuttle.pretty/HT-CT62.kicad_mod`.

---

## Minor Findings

### `M1` — `F6` partial: `/USB_DP` (`58.97 mm`, 4 vias) and `/USB_DM` (`46.34 mm`, 2 vias) still tee-branch to `U2` and separate across the board

- **File(s):** `hardware/ct62-slot-shuttle.kicad_pcb`, `hardware/tools/gen_pcb.py` (line 27), `hardware/tools/route_io.py`
- **Evidence:**
  - `U2` (`TPD2E2U06DCK`) is well-placed at `(0.00, -2.60)` between `J2` and `U1`, and the top `GND` pour under `U1` was restored. However, Freerouting routed `/USB_DP` and `/USB_DM` independently with T-stubs to `U2`:
    - `/USB_DP` (`58.97 mm`, 4 vias) branches at `(0.20, -6.36)` with a `3.8 mm` dead-end stub down to `U2-1` `(-0.89, -3.25)`, while the main trunk goes forward under `J2` (`I1`), wraps around the front of `J2` on `B.Cu` at `y = -11.53 mm`, and runs down `B.Cu` along `x = +6.57 → +3.07 mm` (`12.95 mm` under `U1`) to `U1-18`.
    - `/USB_DM` (`46.34 mm`, 2 vias) branches at `(-0.05, -4.21)` with a `2.6 mm` stub to `U2-2` `(-0.89, -1.95)`, while its trunk goes right on `F.Cu` to via `(9.60, -4.13)` and down `B.Cu` along `x = +9.60 .. +11.59 mm` (`6.5–8.5 mm` east of `/USB_DP`), creating `12.63 mm` length skew and a `> 120 mm²` loop.
  - At USB Full-Speed (`12 Mbps`), signal integrity remains adequate, but `3.8 mm` stub inductance reduces `U2`'s fast-transient ESD clamping effectiveness and the wide loop increases Part 15B unintentional radiation.
- **Fix:**
  - Pre-route the short `J2 → U2` segments flow-through on `F.Cu` in `gen_pcb.py` (`J2 A6/B6 → U2-1`, `J2 A7/B7 → U2-2`) before `ExportSpecctraDSN` (which automatically eliminates the forward wrap under `J2` as well), and optionally add a narrow routing channel/guide so Freerouting carries both lines down the right corridor together.

### `M2` — `F13` partial: `(subtractmaskfromsilk no)` remains disabled and graphical silkscreen shapes overlap 7 open via holes

- **File(s):** `hardware/ct62-slot-shuttle.kicad_pcb` (line 83), `hardware/tools/gen_pcb.py` (lines 156–169, 182–193), `hardware/tools/check_board.py` (lines 69–77)
- **Evidence:**
  - `ct62-slot-shuttle.kicad_pcb` line 83 still has `(subtractmaskfromsilk no)`, and exported `ct62-slot-shuttle-F_Silkscreen.gto` contains `0` `%LPC*%` solder-mask knockouts.
  - `gen_pcb.py` lines 183–193 (`no vias under text`) and `check_board.py` lines 73–77 only check `PCB_TEXT_T` items, ignoring `PCB_SHAPE_T` board and footprint silkscreen graphics. As visible in `renders/top.png` and `renders/bottom.png`, silkscreen strokes cross **7 open `0.30 mm` via holes**:
    - `F.SilkS` board Pin-1 triangle/box hits `/GND` via `(-2.55, +9.45)`;
    - `F.SilkS` board Pin-1 filled dots `(±9.55, -7.62)` hit `/GND` via `(-9.91, -7.77)` and `/USB_DP` via `(+9.87, -7.78)`;
    - `F.SilkS` footprint outlines hit vias on `U2` `(0.89, -1.52)`, `SW1` `(-13.42, -8.69)`, and `SW2` `(10.24, -10.08)`;
    - `B.SilkS` `J1` header outline hits `/P3V3_PANEL` via `(-6.31, -1.21)`.
- **Fix:**
  - Call `b.GetPlotOptions().SetSubtractMaskFromSilk(True)` in `gen_pcb.py` (and pass `--subtract-soldermask` in any `kicad-cli pcb export gerbers` release script), and extend `gen_pcb.py`'s via-keepout generation (or `route_io.py`'s `stitch()` filter) to include `F.SilkS`/`B.SilkS` `PCB_SHAPE_T` graphics.

### `M3` — Tight `0.68–0.69 mm` buyer hand-soldering clearance from `J1` pins 5/6/7 to `0402` parts `C6` and `R14`

- **File(s):** `hardware/tools/gen_pcb.py` (lines 33–34), `hardware/ct62-slot-shuttle.kicad_pcb`, `hardware/renders/top.png`
- **Evidence:**
  - The two loose 1×7 male headers (`J1`) insert from the bottom and are hand-soldered by the kit buyer on the **top** (`F.Cu`) `1.75 mm` pads along `x = ±7.75 mm`.
  - All `J1` pads have `≥ 0.97–2.00 mm` edge-to-edge clearance to neighboring SMD pads *except* `J1` pads 5, 6, and 7 (`(-7.75, +2.54 / +5.08 / +7.62)`), which sit **`0.69 mm` from `C6`** (`0402` at `(-5.90, +3.70)`) and **`0.68 mm` from `R14`** (`0402` at `(-5.90, +6.60)`). Thermal relief on `J1-6` (`GND`) keeps dwell time short, so it is buildable with a fine tip, but a wide chisel tip can brush `C6` or `R14`.
- **Fix:**
  - Shift `C6` and `R14` `~0.4–0.5 mm` east (or place `R14` below `U4` around `(-3.7, +6.6)`) to provide `≥ 1.1 mm` iron clearance around every `J1` pad.

### `M4` — Top fiducials `FID1–FID3` span only `9.5 mm` in Y (`23%` of board height), clustered away from `0.50 mm`-pitch `J2` and `U4`

- **File(s):** `hardware/tools/gen_pcb.py` (lines 45, 128), `hardware/ct62-slot-shuttle.kicad_pcb`, `hardware/renders/top.png`
- **Evidence:**
  - `FID1` `(-12.40, +27.40)`, `FID2` `(+12.40, +18.50)`, and `FID3` `(+12.40, +28.00)` sit entirely in the bottom quarter of the `41.5 mm`-tall PCB (`y ∈ [+18.5, +28.0] mm`).
  - The `0.50 mm`-pitch parts that depend most on vision angular registration — `J2` (`y = -5.27 mm`, `23.8 mm` outside the fiducial triangle) and `U4` (`y = +3.90 mm`) — sit well north of `FID2`, amplifying any Y-baseline angular measurement error by `~2.5×` at `J2` (relevant mainly for single-board prototyping; panelized 50-unit PCBA runs will normally add 3–4 panel-rail fiducials). Also note `gen_pcb.py` line 128 leaves `FID1–FID3` `ExPos=False`, so they appear in `pos.csv`.
- **Fix:**
  - Move `FID2` north into the open side strip (e.g., `(+11.9, +6.8)` between `R4` and `Q2`) so the local board fiducials span `> 21 mm` in Y and bracket `U4`, and set `ExPos=True` on `FID*` (matching KiCad's stock `Fiducial` footprint attribute).

### `M5` — `R12`/`R13` BOM tolerance omission (`1%` required by `TPS2116` window) and two minor checker blind spots

- **File(s):** `hardware/tools/gen_sch.py` (lines 72–73), `hardware/tools/check_design.py` (lines 9–11, 21–25, 59–63), `hardware/tools/check_board.py` (lines 44–52)
- **Evidence:**
  1. `TPS2116` priority switchover math (`2.54–3.06 V` in `check_design.py` with `RTOL = 0.01`) depends on **1%** resistors at `R12` (`180k`) and `R13` (`100k`). In `bom.csv`, `C1` embeds its dielectric/voltage spec directly in `Value` (`"22uF 10V X5R"`), whereas `R12` and `R13` export simply as `"180k"` and `"100k"`. If 5% house parts are substituted during quoting (`progress.md` lines 80, 92 defer this to Task 8), worst-case rising threshold reaches `1.08 × (189 + 95) / 95 = 3.23 V`, overlapping a `3.3 V - 2.5%` (`3.22 V`) or TX-loaded panel rail.
  2. Two minor gaps in the automated checker suite:
     - `check_board.py` line 49 (`if a.GetNetCode() == c.GetNetCode(): continue`) skips adjacent SMD pads sharing the same net when enforcing the `0.22 mm` Matte Black copper gap, even though `(allow_soldermask_bridges_in_footprints no)` requires a mask dam between same-net pads too (`if a.GetPosition() == c.GetPosition(): continue` is the safer guard).
     - `check_design.py` does not explicitly assert the `VBUS → F1 (polyfuse) → VBUS_F → U3 (AP2112K-3.3) → LDO_OUT` chain or rail decoupling capacitors (`C2–C4`, `C6–C8`).
- **Fix:**
  - Change `R12` and `R13` values in `gen_sch.py` to `"180k 1%"` and `"100k 1%"` (`check_design.py`'s `ohms()` regex `r"^\s*([\d.]+)\s*([RkKM]?)"` already parses trailing `" 1%"` without change), replace `a.GetNetCode() == c.GetNetCode()` with `a.GetPosition() == c.GetPosition()` in `check_board.py`, and add a short `F1` + `U3` + decoupling check to `check_design.py`.

---

## Declined to Judge

The following items cannot be verified from the repository files and datasheets alone, and remain gated on physical hardware, external panel CAD, or Tasks 8–10 deliverables:

1. **CrowPanel V1.1–V2.0 physical & EAGLE `.brd` mechanical envelope (`F23` / Task 6):** External Elecrow EAGLE files (`p4sch/`) are not in the repository. Specifically unjudged from repo files: nearby panel component heights under the `28.0 × 41.5 mm` shuttle footprint, actual mated `J9`/`J11` standoff height vs the `20 × 30 mm` `J6 VOR` speaker + tape thickness (`1.5 mm` overlap under `U1` end noted in `progress.md` line 70), and physical multimeter verification of `J9-5 = 3.3 V` / `J9-6 = GND` on a live panel.
2. **Physical Hroparts `TYPE-C-31-M-12` caliper check & laser-cut enclosure wall alignment (Task 6):** `J2` at `y = -9.31 mm` produces the datasheet's `~0.51 mm` shell overhang past `Y0 = -12.50 mm` (and extends the shuttle PCB `~0.50 mm` past the panel PCB edge), but final USB-C plug shoulder clearance against the uncut acrylic case wall depends on physical connector measurement and enclosure CAD.
3. **Bench 3.3 V rail droop & `TPS2116` switchover stability at `22 dBm` (`120–170 mA`) LoRa TX (`F22` / Task 4):** Whether Elecrow's `MT3406`-class 3.3 V buck + `0 Ω` jumper + header contact resistance + shuttle trace resistance keeps `P3V3_PANEL` cleanly above `U4`'s `PR1` threshold during full-power TX with the 7" backlight at 100%, and bench confirmation of `HT-CT62`'s internal `10 kΩ` pull-up on `IO8` (`LoRa_NSS`) across cold boot and USB download mode (`F16`).
4. **Panel `GPIO9` / `GPIO10` cold-boot states across Elecrow firmware revisions:** Safe as shipped (`JP1`/`JP2` open), but must be measured on hardware before documenting the optional solder-jumper bridge for MESHtop `esp-serial-flasher` updates.
5. **Downstream Tasks 8–10 commercial release artifacts (not yet in `c65141d`):** Orderable BOM with exact MPNs/LCSC numbers (including `1%` MPNs for `R12`/`R13`), PCBWay `HT-CT62` sourcing quote and surface finish choice (ENIG vs lead-free HASL), FCC Grant `2A2GJ-HT-CT62` host conditions / approved antenna gain check and Part 15B SDoC compliance review, one-command production flash/RF test script, and buyer quick-start documentation.
