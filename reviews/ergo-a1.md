# CT62 Slot Shuttle — Rev A.1 review (`ergo-a1.md`)

**Reviewed revision:** Rev A.1, commit `c65141d` (working tree clean)
**Baseline:** Rev A, commit `9d9faec`
**Spec:** `2026-12-13-ct62-slot-shuttle-design.md` (updated for A.1)
**Dispositions:** `reviews/rev-a-consolidated.md`, `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md`
**Method:** read-only. No design file was changed. KiCad CLI 10.0.6 was run from `hardware/`.

## Verification run

| Check | Result |
|---|---|
| `kicad-cli sch erc --severity-all` | **0 violations** |
| `kicad-cli pcb drc --severity-all --schematic-parity` | **0 violations, 0 unconnected, 0 parity** |
| `tools/check_design.py` on the exported netlist | **ALL PASS** |
| `tools/check_lib.py` | **ALL PASS** |
| `tools/check_board.py` | **ALL PASS** |
| `tools/test_checks.py` | **ALL PASS — real design clean, 25 mutations caught** |
| Netlist vs `gen_sch.py` PARTS table | exact match |
| `gen_sch.py` regenerated in scratch | **byte-identical** to the committed schematic |
| BOM / CPL with `--exclude-dnp` | **J1 absent; JP1/JP2/FID1-3 absent from CPL** |
| PR1 divider math (independent) | 180k/100k 1 % → **2.54–3.06 V** switchover, ~11.8 µA |
| J2 overhang (independent) | **0.46 mm** (F.Fab mouth 86.99, Edge.Cuts 87.45) |
| Cross-footprint SMD gaps | none below 0.30 mm |
| USB D+/D− minimum spacing | 0.50 mm |

**Bottom line:** the rev-A Critical is fixed. The TPS2116 priority mux is correctly wired and explicitly supported by TI's datasheet; the UART is genuinely isolated by two Ioff buffers; J1 is finally out of the assembly outputs; and the checker suite now has real teeth. I found **one Important remaining issue** — the USB pair is still split and has gaps in its return reference — plus four Minors. I would fix the USB routing before treating F6 as closed, but nothing here is a power-path fabrication blocker.

Two candidate findings were checked and **rejected** during this review, and are not counted above: the J2 shell-tab pads do report `ZONE_CONNECTION_FULL` (KiCad enum 2), and the fiducial keepouts do hold F.Cu copper back (2.4 mm square keepout around a 1 mm pad, ~0.7 mm clearance).

---

## Important

### I1. USB D+/D− are still split apart and cross gaps in the reference plane

- **Files:** `hardware/ct62-slot-shuttle.kicad_pcb` (`/USB_DP`, `/USB_DM` routing and GND pours), `hardware/tools/route_io.py` (Freerouting export/import), `hardware/tools/gen_pcb.py:131-146`.
- **Evidence:**
  - The pair is not coupled. On B.Cu, `/USB_DP` runs at x = 103.07 mm and `/USB_DM` at x = 109.60 mm for most of their length — about **6.5 mm apart**. Pointwise, only **5.3 mm of D+** and **5.8 mm of D−** are within 1 mm of the other net on the same layer. Total lengths are **59.0 mm (D+, 4 vias)** and **46.3 mm (D−, 2 vias)**.
  - Both routes also change layers repeatedly and cross gaps in the GND pours. Sampling the filled polygons along the B.Cu routes found multi-millimetre stretches with no opposite-layer (F.Cu) reference: **~5.0 mm** on D+ at (103.07, 101.92→114.87), **~3.75 mm** on D− at (111.59, 112.53→117.86), and the entire **2.57 mm** and **2.25 mm** segments near the U2/connector breakout. The long D− run at x = 109.60 has ~81% opposite-layer coverage but still crosses gaps.
  - Pour fragmentation is not unique to USB — long UART and power tracks also cross gaps — so this is partly a board-wide layout characteristic. It is still a USB signal-integrity issue because the pair is split and changes reference planes, and because `check_board.py` has no USB reference-continuity or coupling check. The green checks therefore do not close F6.
- **Fix:** route D+/D− as a coupled pair on one layer over a continuous GND reference (or provide a stitched GND path immediately beside/under them), keep the existing 0.5 mm spacing for the whole route, and preserve the module/IPEX keepouts. Add a board check that measures DP/DM separation and samples the reference plane under each USB segment, with a negative mutation in `test_checks.py`.

---

## Minor

### M1. `subtractmaskfromsilk` remains off; one footprint silk segment crosses the EN via

- **Files:** `hardware/ct62-slot-shuttle.kicad_pcb` (`subtractmaskfromsilk no`), `SW1` footprint silkscreen.
- **Evidence:** `subtractmaskfromsilk` is still `no`. The new `check_board.py` catches board text over vias, but not footprint graphics; an SW1 footprint silk segment (bbox 86.49, 88.14–92.66) contains the `/EN` via at (86.58, 91.31).
- **Fix:** enable subtract-mask-from-silk for output (or set it in the project/board) and move the SW1 silk/via. Extend the board checker to include footprint graphics, not only board text.

### M2. The 1:1 fit-test artifacts still use the old custom CT62 footprint

- **Files:** `hardware/fit-test/fit-test.kicad_pcb`, `hardware/fit-test/fit-test-1to1.pdf`, `hardware/tools/make_fit_test.py`.
- **Evidence:** the board uses `RF_Module:Heltec_HT-CT62`, but the fit-test project still places the old `shuttle:HT-CT62` custom footprint (pin 1 at 66.21, 43.95, rotation 0). The consolidated F14 disposition explicitly called for regenerating the paper fit test from the stock footprint. As it stands, the physical fit test will not validate the land pattern that will actually be assembled.
- **Fix:** update `make_fit_test.py` to place the stock `RF_Module:Heltec_HT-CT62` footprint (same 90° orientation as the board), regenerate `fit-test.kicad_pcb` and the PDF, and re-run the print/check.

### M3. Assembly/BOM details still need to be carried into Task 8

- **Files:** `hardware/ct62-slot-shuttle.kicad_sch`, `hardware/tools/gen_sch.py:101-118`, `progress.md` (R12/R13 note), exported BOM/CPL.
- **Evidence:** R12/R13 are 1 % parts only in notes; the BOM has no tolerance column. JP1/JP2 are `DNP=False` but excluded from position files (correct electrically), while their footprints remain on the F.Cu assembly drawing; the assembler must be told they are unbridged copper jumpers. J1 is correctly DNP + excluded from pos, but still `ExBOM=False` in the board file (it is excluded from the BOM via `--exclude-dnp`, not by an `Exclude from BOM` flag). None of these is a board defect, but they are exactly the details that caused the rev-A assembly mismatch.
- **Fix:** add explicit 1 % tolerance/MPN fields for R12/R13 to the production BOM, mark J1 excluded-from-BOM as well as DNP, and include a short assembly note for JP1/JP2 (open, do not paste/bridge).

### M4. The new board checker still misses a few of the failure modes it is meant to prevent

- **Files:** `hardware/tools/check_board.py`, `hardware/tools/test_checks.py`.
- **Evidence:** `check_board.py` checks pad gaps only within each footprint (not between different footprints), computes the USB-C overhang from Edge.Cuts bounding boxes rather than the shell/hole datum, and has no USB reference-plane check or footprint-silk/via check. These gaps are why I1–M3 can coexist with `ALL PASS`.
- **Fix:** add cross-footprint pad-gap checks, USB reference-continuity sampling, and footprint-graphic/via overlap checks, each with a negative mutation in `test_checks.py`.

---

## Checked and found correct

- **Critical power fix:** U4 is a TPS2116DRL in priority mode (MODE=VIN1), VIN1=panel, VIN2=LDO, PR1 divider R12 180k/R13 100k, R14 holds the panel rail at 0 V when absent, R15 bleeds VBUS_F. TI's datasheet explicitly supports a resistor divider from VIN1 to PR1 for priority switching; the independent worst-case threshold is 2.54–3.06 V, inside the checker's 2.50–3.10 V window. No LM66100 remains, and the checker rejects any 2-pin bridge between power rails except the fuse.
- **UART isolation:** U6 (C3 TX → panel RX) and U7 (panel TX → C3 RX) are SN74LVC1T45DCK with VCCA/VCCB on the correct rails, DIR tied for A→B, idle pull-ups to each receiver's own rail, and 100 nF decoupling on both rails. TI specifies Ioff partial-power-down and VCC isolation (either VCC at GND → both ports Hi-Z), so the signal-level back-feed paths from rev A are genuinely removed, not just current-limited.
- **USB ESD:** U2 is a TPD2E2U06DCK (IO1=D+, IO2=D−, GND=3), with no VBUS pin; VBUS_F has a 100 k bleed. Pinout matches TI's DCK table.
- **Reset/boot:** JP1/JP2 are normally-open solder jumpers with 10 k gate pull-downs on the MOSFET side, and R2/R4 are now 10 k. The board has no paste on the jumper pads. The spec §6/§9 text is updated to the active-HIGH, ships-disabled scheme.
- **Assembly data:** J1 is DNP + excluded from position files and absent from both BOM and CPL; JP/FID are excluded from CPL and BOM. U1 is the stock `RF_Module:Heltec_HT-CT62` at 90°, and the SOT-583-8_Narrow land pattern matches TI's 8×(0.67×0.30) example. The J2_Narrow pad gaps are ≥0.23 mm.
- **Mechanical:** J2 now measures 0.46 mm shell overhang, within the 0.3–0.8 mm target. Three top fiducials are present. Pin-1 text is gone; pin-1 dots/bars remain. RF keepouts track the rotated stock footprint.
- **Checker quality:** all 25 deliberate netlist/board mutations are caught, and `gen_sch.py` reproduces the committed schematic byte-for-byte.

---

## Declined to judge

- **Physical panel fit/orientation and the CT62 castellation end margin.** Still require the real panel and module; the fit-test artifact issue is M2, but the physical result cannot be established from files.
- **Panel-side GPIO9/10 behaviour on V1.1/V1.2/V1.3/V2.0.** With JP1/JP2 open as shipped, the panel cannot affect boot; this matters only for buyers who bridge them.
- **Panel 3.3 V rail under TX bursts, TPS2116 switchover transients, and inrush.** Require bench measurement (Task 4). The 2.54–3.06 V threshold and 22 µF bulk are reasonable starting points, not proof of brownout margin.
- **USB signal integrity and enumeration.** The reference-plane gaps in I1 are measurable; whether a particular host/cable enumerates reliably needs hardware testing.
- **RF performance, antenna compliance, and FCC.** Not judgeable from layout files; the Task 5 grant issue remains a separate decision.
- **PCBWay DFM acceptance, sourcing, yield, and cost.** The local mask/assembly geometry is verified; the actual quote and DFM review are outstanding.
- **Enclosure/case-wall alignment.** J2's overhang is now correct relative to its own edge, but the case cutout and panel/speaker clearance remain fit-test items (including F23).