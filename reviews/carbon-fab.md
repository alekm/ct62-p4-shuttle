# Carbon Rev A Fabrication Package Review (`17f3f9d`)

**Reviewer:** Carbon  
**Target Commit:** `17f3f9d` on branch `ct62-slot-shuttle-plan` (including `0a045dc` A.2-fix confirmation updates; compared against `4edafcb` and `32c6e29`), reviewed strictly from an immutable `git archive` snapshot.  
**Gate Verdict:** **HOLD UPLOAD FOR ONE BOM/EXPORT FIX — ZERO PCB COPPER OR GERBER CHANGES REQUIRED.**  
The copper, drills, solder mask dams, clipped silkscreen Gerbers, and schematic/board checkers are clean and ready to fabricate. However, **Critical Finding C1 (`SW1`/`SW2` BOM MPN `KMR221GLFS` vs 4-pad No-Ground-Pin footprint `SW_Push_1P1T_NO_CK_KMR2`)** must be fixed in `hardware/tools/export_fab.py` (`KMR221GLFS` → `KMR221NGLFS`, `C269272`) before uploading `bom.csv` to PCBWay, and **`FID1`–`FID3` were silently stripped from `cpl.csv`** contrary to the earlier project ruling (**I1**).

---

## 1. Independent Verification of Claimed Results (`17f3f9d` Snapshot)

All tools were executed independently against the unpacked `git archive` snapshot of `17f3f9d` using KiCad `10.0.6` (`kicad-cli.exe` + KiCad Python `pcbnew`):

| Claim | Independent Result | Notes |
|---|---|---|
| `check_fab.py --selftest fab\revA ct62-slot-shuttle.kicad_pcb` | **VERIFIED (`ALL PASS`, `7/7` fab mutations caught)** | Caught: unclipped silk, blanked MPN, dropped `U4` CPL row, shifted `U4` CPL X (`+0.5 mm`), stripped `1%` on `R12`, deleted `F_Paste`, merged `U4` `F_Mask` opening |
| `kicad-cli sch erc --severity-all` | **VERIFIED (`0` errors, `0` warnings, `rc=0`)** | Clean |
| `kicad-cli pcb drc --severity-all --schematic-parity` | **VERIFIED (`0` violations, `0` unconnected, `0` parity, `rc=0`)** | Clean |
| `check_design.py`, `check_lib.py`, `check_board.py` (`gnd=True`) | **VERIFIED (`ALL PASS`)** | Prints 4 expected `NOTE G11` lines (`0.6 mm` near `(-0.05, 2.00)` and `0.2 mm` near `(0.75, 3.86)` on `/USB_DP` `J2.A6`/`B6`) |
| `make_fit_test.py --check` | **VERIFIED (`PASS`)** | Includes pad shape, drill, size, orientation, and roundrect corner radius |
| `test_checks.py` | **VERIFIED (`ALL PASS`: `38` netlist + `31` board + `2` fit-test mutations caught; A.1 fixture flagged on `6` groups)** | Exact tag matching verified |
| Both silkscreen Gerbers contain `%LPC*%` | **VERIFIED** | `F_Silkscreen.gto` has `%LPC*%` followed by `155` `G36` polygons (`4744` `D01` strokes); `B_Silkscreen.gbo` has `%LPC*%` followed by `20` `G36` polygons (`584` `D01` strokes) |
| Only `JP1`/`JP2` and `J2`'s stacked same-net contact pairs share mask openings | **VERIFIED** | `F_Mask.gts` (`155` `G36` openings): only `6` multi-pad openings — `(JP1.1, JP1.2)`, `(JP2.1, JP2.2)`, `(J2.A12, J2.B1=/GND)`, `(J2.A9, J2.B4=/VBUS)`, `(J2.A4, J2.B9=/VBUS)`, `(J2.A1, J2.B12=/GND)`. `B_Mask.gbs` (`20` openings): `0` multi-pad openings |
| `.zip` vs `fab/revA/gerbers/` parity | **VERIFIED** | `ct62-slot-shuttle-revA-gerbers.zip` contains all `12` non-PDF files (`9` Gerbers, `PTH.drl`, `NPTH.drl`, `.gbrjob`), matching `gerbers/` byte-for-byte |

---

## 2. Ranked Findings

### Critical (Blocks PCBWay PCBA Upload — BOM/Export Fix Only)

#### C1. `SW1` and `SW2` BOM MPN `KMR221GLFS` (`C72443`) and alternate `KMR211GLFS` are 5-pin Ground-Terminal (`G`) switches, but the PCB uses the 4-pad No-Ground-Pin (`NG`) footprint — dropping the 5th metal ground tab directly onto `SW2`'s `/IO9` (`BOOT`) via
- **Files & Coordinates:**
  - `hardware/tools/export_fab.py:27-30`
  - `hardware/fab/revA/bom.csv:13-14`
  - `hardware/fab/revA/quote.md:29,35`
  - Board / Gerber coordinates:
    - `SW2` (`BOOT`) at Gerber `(111.9000, -90.4000)` / board-relative `(11.90, -9.60)`, `Rot = 90°`: 5th ground tab lands at **Gerber `(110.475, -90.400)` / board `(10.475, -9.600)`** (`1.70 × 0.55 mm` footprint pad bbox `x ∈ [10.20, 10.75], y ∈ [-10.45, -8.75]`).
    - `SW1` (`RESET`) at Gerber `(88.1000, -90.4000)` / board-relative `(-11.90, -9.60)`, `Rot = 90°`: 5th ground tab lands at **Gerber `(86.675, -90.400)` / board `(-13.325, -9.600)`** (`bbox x ∈ [-13.60, -13.05], y ∈ [-10.45, -8.75]`).
- **Evidence:**  
  In C&K's KMR2 part-numbering table (`KMR2 [Force: 1/2/3/4] [Contact: 1/3] [Ground: G vs NG] [LFS]`):
  - **`G` (`KMR221GLFS` / `KMR211GLFS`) = Ground Terminal included** (5 leads: 4 switch gull-wings + 1 center metal ground strap folded down from the stainless-steel top cover, coplanar with the solder leads; matches KiCad's 5-pad footprint `Button_Switch_SMD:SW_Push_1P1T-SH_NO_CK_KMR2xxG`, which places pad `SH` of size `1.70 × 0.55 mm` at local `(0, -1.425)` and splits the `F.SilkS` outline around it).
  - **`NG` (`KMR221NGLFS` / `KMR211NGLFS`) = No Ground Terminal** (4 leads; matches the PCB's actual 4-pad footprint `Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2`, which draws an unbroken `F.SilkS` line across local `(0, -1.425)` and has no `SH` pad or keepout).
  
  Mapping `SW_Push_1P1T-SH_NO_CK_KMR2xxG`'s 5th `SH` tab onto the routed board at `Rot = 90°` (`cpl.csv:32-33`) shows:
  1. Under **`SW2` (`BOOT`)**, the `SH` ground tab lands directly on top of the **tented `/IO9` (`ESP32-C3` `GPIO9` boot-strap) via**, the `/GND` top pour, and `SW2`'s unbroken `0.12 mm` `F.SilkS` body line. (Even if placed `180°` rotated at `Rot = 270°`, it lands at board `(13.325, -9.600)` on a `/GND` via and the opposite `F.SilkS` line.)
  2. Under **`SW1` (`RESET`)**, the `SH` tab lands directly on `SW1`'s unbroken `F.SilkS` line adjacent to the `/EN` via.
- **Concrete Failure Scenario:**  
  1. **Order halt at CAM/DFM:** PCBWay's PCBA audit flags a 5-pin component (`KMR221GLFS`) mapped to a 4-pad footprint with no paste/mask opening for pin 5 and puts the order on engineering hold.
  2. **Mechanical tilt + `/IO9` strap short / ESD injection if assembled:** The unsoldered coplanar 5th metal foot rides on silkscreen + LPI solder mask above copper, tilting the `4.2 × 2.8 mm` switch during reflow (risking open gull-wing joints on pads `1`/`2`). Worse, every `2.0 N` (`200 gf`) finger press on `SW2` drives the sharp stamped edge of that floating metal cover tab down onto the thin tented mask over the `/IO9` via — eventuallyabrading through the mask to either couple finger ESD from the switch cover straight into `ESP32-C3` `GPIO9` or bridge `/IO9` to the adjacent `/GND` pour, locking the shuttle permanently in ROM download mode.
- **Fix (zero board/Gerber changes):**  
  Change `KMR221GLFS` (`C72443`) and alternate `KMR211GLFS` in `hardware/tools/export_fab.py:27-30` (and `hardware/fab/revA/quote.md:29,35`) to the 4-pad **No-Ground-Pin** MPNs **`KMR221NGLFS`** (LCSC **`C269272`**, `2.0 N` / `200 gf`) and alternate **`KMR211NGLFS`** (LCSC **`C221676`**, `1.2 N`) or **`KMR231NGLFS`** (LCSC **`C231652`**, `3.0 N`), then re-run `export_fab.py`. *(Bonus: check LCSC stock on `C269272` / `C221676` — the `NG` variants are often stocked even when `C72443` is at `0`.)*

---

### Important

#### I1. `export_fab.py` strips `FID1`–`FID3` out of `cpl.csv` (reversing the explicit Rev A.1 project ruling), and `quote.md` lacks a general Pin-1 verification note for non-EIA-481 KiCad rotations (`U2`, `U3`, `U6`, `U7`, `Q1`, `Q2`)
- **Files & Lines:**
  - `hardware/tools/export_fab.py:61,68,78-81`
  - `hardware/tools/check_fab.py:33-35,82-84`
  - `hardware/fab/revA/cpl.csv:1-39`
  - `hardware/tools/gen_pcb.py:256`
  - `hardware/fab/revA/quote.md:10-19`
- **Evidence:**
  1. **Fiducials silently dropped from `cpl.csv`:** After Rev A.1, you explicitly ruled: *"Carbon wanted the fiducials taken out of the pick-and-place file. Assemblers use those coordinates, so they stay in."* Accordingly, `gen_pcb.py:256` leaves `FID1`–`FID3` with `ExPos=False` (`ExBOM=True`), and `kicad-cli pcb export pos` (`export_fab.py:61`) exports all three fiducials (`FID1` at `(87.6000, -127.4000)`, `FID2` at `(112.6000, -106.6000)`, `FID3` at `(112.4000, -128.0000)`). However, `export_fab.py:80` filters `pos.csv` by `if r["Ref"] in refs:` — where `refs` only accumulates non-`EXCLUDE_FROM_BOM` parts from `bom.csv`! `check_fab.py:33-35,83` repeats the same `not fp.IsExcludedFromBOM()` filter (`assembled(b)`), cementing the omission.
  2. **KiCad library `0°` vs EIA-481 tape-and-reel `0°`:** As detailed in Section 3.2 below, `cpl.csv` uses raw KiCad IPC-7351B angles (`U3`, `U6`, `U7` at `0°` = Pin 1 top-left; `U2`, `Q1`, `Q2` at `90°` = Pin 1 bottom-left; `J2` at `180°` with `Mid Y = -90.6900 mm` at the footprint datum rather than the `-94.735 mm` SMD pad centroid), whereas EIA-481 carrier tape feeds `SOT-23-5` (`U3`) and `SC-70-6` (`U6`/`U7`) with Pin 1 at bottom-left (`90°` offset) and `SOT-23-3`/`SC-70-3` (`Q1`/`Q2`/`U2`) with single pin up at `0°`. `bom.csv:15` tells PCBWay to check Pin 1 on `U1` against the assembly drawing, while `quote.md` says nothing about `U2`–`U7` or `Q1`/`Q2`.
- **Concrete Failure Scenario:**  
  1. Excluding `FID1`–`FID3` from `cpl.csv` forces the PnP programmer to manually teach fiducial centers from `F_Cu.gtl` instead of importing them from the centroid file as intended.
  2. Unlike automated feeders that assume EIA-481 angles blindly, PCBWay's CAM engineers manually reconcile `cpl.csv` rotations against `assembly-top.pdf` and `F_Silkscreen.gto`. Because `assembly-top.pdf` clearly plots pad pin numbers (`1..22`, `1..8`, `1..6`, `1..5`, `1..3`) and Pin-1 bevels/dots, PCBWay *has* everything needed to align every IC — **provided** `quote.md` explicitly designates `assembly-top.pdf` as the authoritative Pin-1 orientation reference for **all** ICs and transistors (`U1`–`U4`, `U6`–`U7`, `Q1`–`Q2`), not just `U1`.
- **Fix:**
  1. If your A.1 fiducial ruling still stands, filter `cpl.csv` in `export_fab.py:80` and `check_fab.py:83` against `{fp.GetReference() for fp in b.GetFootprints() if not fp.IsExcludedFromPosFiles() and not fp.IsDNP()}` so `FID1`–`FID3` stay in `cpl.csv` (`41` rows: `38` BOM parts + `3` fiducials) while remaining excluded from `bom.csv`.
  2. Add one line to `quote.md` under *Assembly*: *"Verify all polarized/multi-pin orientations (`U1`–`U4`, `U6`, `U7`, `Q1`, `Q2`, `J2`) against the numbered pad outlines and Pin-1 markers in `assembly-top.pdf` (`cpl.csv` uses raw KiCad 10 footprint origin and rotation)."*

#### I2. `check_fab.py` has 6 blind spots — most notably, it never opens `ct62-slot-shuttle-revA-gerbers.zip`, never checks `NPTH.drl`, and ignores CPL `Rotation`
- **File & Lines:** `hardware/tools/check_fab.py:42-59,85-96`
- **Evidence & Concrete Failure Scenarios (answering Question 6):**
  1. **The uploaded `.zip` archive is never opened (`check_fab.py:58-59`):** Only `len(zips) == 1` is tested. An empty `.zip`, a stale `.zip` left behind from an earlier run while `gerbers/` was updated, or a `.zip` missing `.drl` files passes `check_fab.py` and gets uploaded directly to PCBWay. *(I verified `17f3f9d`'s `.zip` independently — it is byte-identical to `gerbers/` — so this is a checker gap, not a package defect.)*
  2. **Non-plated drill file `NPTH.drl` is unchecked (`check_fab.py:56-57`):** `check_fab.py` checks only `"PTH" in f and "NPTH" not in f`. If `ct62-slot-shuttle-NPTH.drl` (`2 × 0.650 mm` holes at `(97.11, -93.29)` and `(102.89, -93.29)`) is missing or empty, `J2`'s two underside plastic locating bosses hit solid FR-4, holding all 12 of `J2`'s `0.5 mm`-pitch SMD tails `~1 mm` up in the air off the solder paste.
  3. **CPL `Rotation` column is unchecked (`check_fab.py:85-95`):** `Mid X`, `Mid Y`, and `Layer` are compared against `pcbnew`, but `r["Rotation"]` is never compared against `fp.GetOrientationDegrees() % 360`. A `90°` or `180°` rotation corruption in `cpl.csv` passes silently.
  4. **Paste-layer hygiene (`F_Paste.gtp` / `B_Paste.gbp`) is unchecked (`check_fab.py:40-41`):** `check_fab.py` checks that `F_Paste` and `B_Paste` files *exist*, not that `JP1`, `JP2`, and `J1` have **zero** paste flashes in `F_Paste.gtp` (if a footprint regression puts paste on `JP1`/`JP2`, reflow bridges `RESET`/`BOOT` closed!) and that `B_Paste.gbp` has **zero** flashes (`D03=0, G36=0`). *(Verified clean on `17f3f9d`: `F_Paste.gtp` has `134` flashes, `0` on `JP1`/`JP2`/`J1`/`FID*`; `B_Paste.gbp` has `0`.)*
  5. **Sub-spec Matte Black mask dams (`0.01–0.113 mm`) and empty `%LPC*%` blocks pass (`check_fab.py:44,47-55`):**
     - `mask_regions()` checks only whether a single merged `G36` polygon contains two nets (`0 mm` dam). If `m_SolderMaskMinWidth` is lowered to `0.00 mm`, two openings separated by `0.06 mm` remain distinct `G36` polygons (passing `check_fab.py`) while violating PCBWay Matte Black's `0.1143 mm` (`4.5 mil`) minimum dam. Checking pairwise polygon distance `>= 0.114 mm` across non-identical openings closes this.
     - Checking `"%LPC*%" in text` (`line 44`) would pass an empty `%LPC*%` section; asserting at least one `D01*` / `G36*` aperture stroke *after* `%LPC*%` proves mask subtraction actually emitted geometry.
  6. **Board outline dimensions (`28.000 × 41.500 mm` in `Edge_Cuts.gm1`) and BOM MPN-vs-footprint sanity (such as `KMR2..G` vs `KMR2..NG`) are unchecked.**
- **Fix:** Add assertions in `check_fab.py` for: (a) `.zip` member list and SHA-256 parity with `gerbers/`; (b) `NPTH.drl` presence + `>= 2` holes; (c) CPL `Rotation` mod `360 == fp.GetOrientationDegrees() % 360`; (d) zero `F_Paste` openings inside `JP1`/`JP2`/`J1` and zero openings in `B_Paste`; (e) `>= 1` dark-or-clear stroke after `%LPC*%`; and (f) `Edge_Cuts.gm1` bounding box `28.00 ± 0.02 × 41.50 ± 0.02 mm`.

---

### Minor

#### M1. `U1` BOM `Mfg Part #` is written as a descriptive phrase `"HT-CT62 (902-928 MHz, HF)"` instead of Heltec's orderable SKU `HT-CT62-HF`
- **Files & Lines:** `hardware/tools/export_fab.py:31-32`, `hardware/fab/revA/bom.csv:15`, `hardware/fab/revA/quote.md:19`
- **Evidence & Failure Scenario:**  
  Heltec's orderable catalog MPN for the `863–928 MHz` SX1262 variant is **`HT-CT62-HF`** (or `HT-CT62(HF)` on inner reel labels, contrasted with `HT-CT62-LF` for `433/470–510 MHz`). Putting parenthetical band prose inside the `Mfg Part #` column can cause automated BOM parsers at distributors/PCBWay "buy-for-me" to fail exact SKU lookup and query back. Also note that `HT-CT62-HF` covers `863–928 MHz` in hardware (both the `US [ ]` and `EU [ ]` silkscreen checkboxes on the back of the board!).
- **Fix:** Set `Mfg Part #` to `HT-CT62-HF` in `export_fab.py:31`, and keep `"863-928 MHz (US 902-928 MHz) HF variant — do NOT substitute HT-CT62-LF (433/470 MHz). Buy-for-me from Heltec or consigned; check Pin-1 orientation in assembly-top.pdf"` in `Notes`.

#### M2. `.gbrjob` inside the Gerber zip says `"Finish": "None"` and `"Revision": "rev?"`, and `quote.md` should state via tenting + no gang-mask relief explicitly
- **Files & Lines:** `hardware/fab/revA/gerbers/ct62-slot-shuttle-job.gbrjob:14,17-18,22`, `hardware/fab/revA/quote.md:15-18`
- **Evidence & Failure Scenario:**  
  1. `ct62-slot-shuttle-job.gbrjob` (bundled inside `ct62-slot-shuttle-revA-gerbers.zip`) records `"Revision": "rev?"`, `"Finish": "None"`, and `"Size": {"X": 28.1, "Y": 41.6}` (outer stroke bbox of the `0.10 mm` `Edge.Cuts` line rather than the `28.0 × 41.5 mm` centerline). PCBWay's order-form selections override `.gbrjob`, so this will not break fabrication unless a CAM operator cross-checks `.gbrjob`'s `"Finish": "None"` against the ENIG order form and raises a clarification question.
  2. In Matte Black orders, some fab CAM operators silently convert fine-pitch `0.5 mm` pads (`J2`, `U4`) to gang solder-mask openings rather than holding `0.13 mm` dams unless told not to. `quote.md:17` asks PCBWay to confirm `0.13 mm` dams (good!), and adding *"Via covering: Tented both sides per `F_Mask`/`B_Mask` Gerbers; do not gang-open `J2` or `U4` mask dams without approval"* makes the CAM instruction watertight.
- **Fix:** Set board revision `"revA"` and finish `"ENIG"` in KiCad board setup (`gen_pcb.py`) if convenient (or exclude `.gbrjob` / leave as-is), and add explicit via-tenting + no-gang-relief wording to `quote.md:17`.

---

## 3. Detailed Answers to the 6 Review Prompts

### 3.1 Gerbers and Drill (`ct62-slot-shuttle-revA-gerbers.zip` & `gerbers/`)
- **Layers & Units:** All `9` Gerber layers (`F_Cu.gtl`, `B_Cu.gbl`, `F_Paste.gtp`, `B_Paste.gbp`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `F_Mask.gts`, `B_Mask.gbs`, `Edge_Cuts.gm1`) and both Excellon drill files (`PTH.drl`, `NPTH.drl`) use **metric (`MM`, `%MOMM*%` / `METRIC`, `FSLAX46Y46`)** and the same KiCad absolute coordinate origin (`+X` right, `+Y` up).
- **Board Outline (`Edge_Cuts.gm1`):** Exact closed rectangle `X ∈ [86.0000, 114.0000] mm`, `Y ∈ [-129.0000, -87.5000] mm` → **`28.0000 × 41.5000 mm`** centerline (`0.0000 mm` error). `J2`'s front `F.Fab` mouth reaches `Y = -86.99 mm` (`0.51 mm` overhang past the `Y = -87.50 mm` north board edge).
- **PTH / NPTH Split:**
  - `ct62-slot-shuttle-PTH.drl`:
    - `T1` (`0.300 mm` plated): **`64` round vias** (matches board via count).
    - `T2` (`0.600 mm` plated): **`4` `G85` routed slots** for `J2`'s 4 through-hole shield legs:
      - Front pair (`0.60 × 1.20 mm` finished slot): `X95.68 Y-89.94 G85 X95.68 Y-89.34` and `X104.32 Y-89.94 G85 X104.32 Y-89.34` (`0.60 mm` travel + `0.60 mm` tool = `1.20 mm`).
      - Rear pair (`0.60 × 1.70 mm` finished slot): `X95.68 Y-94.37 G85 X95.68 Y-93.27` and `X104.32 Y-94.37 G85 X104.32 Y-93.27` (`1.10 mm` travel + `0.60 mm` tool = `1.70 mm`).
    - `T3` (`1.000 mm` plated): **`14` round holes** for `J1` (`2 × 1×7` CrowPanel slot headers at `X = 92.25` and `X = 107.75`, `2.54 mm` Y pitch).
  - `ct62-slot-shuttle-NPTH.drl`:
    - `T1` (`0.650 mm` non-plated): **`2` round holes** at `(97.11, -93.29)` and `(102.89, -93.29)` (`±2.89 mm` in X, `1.445 mm` north of the `Y = -94.735 mm` SMD contact centers), matching Hroparts `TYPE-C-31-M-12` locating pegs.
- **Mask Openings & Matte-Black Dams:**
  - `F_Mask.gts` has `155` `G36` polygons; `B_Mask.gbs` has `20` `G36` polygons (`14` `J1` PTH pads + `4` `J2` PTH shield slots + `2` `J2` NPTH clearances; all `64` vias are tented on both `F_Mask` and `B_Mask`).
  - **Minimum Gerber mask dam (polygon-to-polygon across the entire board): `0.1300 mm` (`5.12 mil`)**, occurring across the `15` fine-pitch gaps on `U4` (`SOT-583-8_Narrow`, `0.50 mm` pitch, `0.27 mm` pad + `2 × 0.05 mm` mask expansion → `0.1300 mm` dam) and `J2`'s central `0.50 mm`-pitch signal pins (`0.27 mm` pad → `0.1300 mm` dam; outer `J2` power/ground contacts have `0.1400–0.1850 mm` dams; `U6`/`U7` `SC-70-6` have `0.2000 mm` dams).
  - `0.1300 mm` (`5.12 mil`) exceeds PCBWay's Matte Black `4.5 mil` (`0.1143 mm`) minimum solder-mask bridge with `0.62 mil` margin.

### 3.2 CPL Against Gerbers (`cpl.csv` & `assembly-top.pdf`)
- **Coordinate System & Origin:** Identical to the Gerbers (`mm`, KiCad sheet origin `(0, 0)` top-left, `+X` right, `+Y` up; every `Mid X` / `Mid Y` in `cpl.csv` matches `pcbnew` `(ToMM(x), -ToMM(y))` to `< 0.0001 mm`). All `38` assembled BOM parts are present (`Layer = Top`); `J1`, `JP1`, and `JP2` are properly excluded; **`FID1`–`FID3` are missing (see Finding I1)**.
- **Critical Part Orientations & Pin-1 Audit:**

| Ref | Footprint | CPL `(Mid X, Mid Y)` | CPL `Rot` | Physical Pin-1 / Keying Position in Gerbers | Verification vs `assembly-top.pdf` & PCBWay |
|---|---|---|---|---|---|
| **`U1`** | `Heltec_HT-CT62` | `(100.0000, -119.4000)` | `90` | **Pin 1 (`GND`) at bottom-left `(91.110, -125.750)`**; Pin 12 (`VDD_3V3`) at bottom-right `(108.890, -125.750)`; Pin 22 at top-right `(108.890, -113.050)`; RF end faces south (`-Y`) | Matches `assembly-top.pdf` (`"1"` inside pad 1 + silkscreen Pin-1 triangle at bottom-left) |
| **`U4`** | `SOT-583-8_Narrow` | `(96.4500, -104.2000)` | `0` | **Pin 1 (`GND`) at top-left `(95.710, -103.450)`**; pins `1..4` down left, `5..8` up right | Matches TI `TPS2116DRLR` Quadrant-1 tape (`0°` = Pin 1 top-left) and `assembly-top.pdf` bevel + `"1"` |
| **`J2`** | `USB_C_HRO_TYPE-C-31-M-12_Narrow` | `(100.0000, -90.6900)` | `180` | Mouth faces **north (`+Y`, overhanging `Y = -87.50 mm` board edge)**; `A1/B12` at east `(103.25, -94.735)`, `A12/B1` at west `(96.75, -94.735)` | Note: `Mid Y = -90.69` is the KiCad library datum (`1.445 mm` north of pegs); mechanically keyed by `2` NPTH pegs + `4` slots (impossible to mount `180°` reversed) |
| **`U3`** | `SOT-23-5` (`AP2112K-3.3`) | `(103.6000, -107.9000)` | `0` | **Pin 1 (`VIN`) at top-left `(102.463, -106.950)`**; Pin 2 left-mid, Pin 3 bottom-left, Pin 5 top-right | Standard KiCad IPC-7351B `0°` (`90°` from EIA-481 tape); unambiguous on `assembly-top.pdf` + `F_Silkscreen` triangle |
| **`U6`, `U7`** | `SOT-363_SC-70-6` (`SN74LVC1T45`) | `(103.60, -101.20)`, `(96.40, -101.20)` | `0` | **Pin 1 (`VCCA`) at top-left** (`(-0.838, +0.650)` from center) | Standard KiCad IPC-7351B `0°`; unambiguous on `assembly-top.pdf` + `F_Silkscreen` triangle |
| **`U2`** | `SOT-323_SC-70` (`TPD2E2U06`) | `(100.6000, -99.5000)` | `90` | **Pin 1 (`IO1` = `USB_DP`) at bottom-left `(99.950, -100.388)`**; Pin 2 (`IO2` = `USB_DM`) bottom-right; Pin 3 (`GND`) top-center | Unambiguous 3-pin layout + Pin-1 triangle on `F_Silkscreen` and `assembly-top.pdf` |
| **`Q1`, `Q2`** | `SOT-23` (`2N7002,215`) | `(88.10, -110.60)`, `(111.90, -110.60)` | `90` | **Pin 1 (`G`) at bottom-left**; Pin 2 (`S`) bottom-right; Pin 3 (`D`) top-center | Unambiguous 3-pin layout + Pin-1 triangle on `F_Silkscreen` and `assembly-top.pdf` |
| **`C1`–`C11`, `R1`–`R16`, `F1`** | `0402` / `1206` | All verified | `0 / ±90 / 180` | Non-polarized 2-terminal passives; KiCad `0°` = horizontal pads, `±90°` = vertical pads | Matches Gerber pad axes 100% |

### 3.3 BOM MPN-by-MPN Audit (`bom.csv` & `export_fab.py`)

| Item | Designators | MPN (`LCSC #`) | Verdict & Technical Verification |
|---|---|---|---|
| `1` | `C1` | `CL31A226KPHNNNE` (`C5672`) | **PASS** — Samsung `22 µF 10 V X5R 10% 1206`; sits on `+3V3` (`3.3 V`, `3×` voltage margin, strong DC-bias capacitance retention in `1206`). |
| `2` | `C2,C7,C8,C9,C10` | `CL05B104KO5NNNC` (`C1525`) | **PASS** — Samsung `100 nF 16 V X7R 10% 0402`; all on `3.3 V` rails (`+3V3`, `P3V3_PANEL`). |
| `3` | `C3,C4,C5,C6,C11` | `CL05A105KO5NNNC` (`C29266`) | **PASS** — Samsung `1 µF 16 V X5R 10% 0402`; `16 V` rating gives `3.2×` margin on `5 V` `VBUS_F` (`C3`) and `4.8×` on `3.3 V` (`C4–C6, C11`). |
| `4` | `F1` | `MF-NSMF050-2` (`C75464`) | **PASS** — Bourns `1206` PTC `500 mA` `I_hold`, `1.0 A` `I_trip`, `13.2 V` max (`> 5 V` USB). Even derated at `60 °C` enclosure ambient (`~350 mA` hold), margin above `~170 mA` LoRa TX peak is `> 2×`. |
| `5` | `J2` | `TYPE-C-31-M-12` (`C165948`) | **PASS** — Korean Hroparts 16P top-mount USB-C; exact match for `USB_C_HRO_TYPE-C-31-M-12_Narrow` (`12` SMD lands + `4` PTH shield legs + `2 × 0.65 mm` NPTH pegs). |
| `6` | `Q1,Q2` | `2N7002,215` (`C65189`) | **PASS** — Nexperia `SOT-23` (`TO-236AB`), `60 V`, `300 mA`, `V_GS(th) = 1.0–2.5 V` (cleanly driven by `3.3 V` panel GPIO). |
| `7` | `R1–R4,R7,R9–R11,R16` | `0402WGF1002TCE` (`C25744`) | **PASS** — UNI-ROYAL `10 kΩ 1% 1/16 W 0402`. |
| `8` | `R5,R6` | `0402WGF5101TCE` (`C25905`) | **PASS** — UNI-ROYAL `5.1 kΩ 1% 1/16 W 0402` (`1%` satisfies USB Type-C `Rd` tolerance with room to spare). |
| `9` | `R12` | `0402WGF1803TCE` (`C25760`) | **PASS** — UNI-ROYAL `180 kΩ 1% 1/16 W 0402` (`TPS2116` `PR1` top divider). |
| `10–11` | `R13` / `R14,R15` | `0402WGF1003TCE` (`C25741`) | **PASS** — UNI-ROYAL `100 kΩ 1% 1/16 W 0402` (`R13` `1%` bottom divider; using the same `1%` reel on `R14`/`R15` avoids an extra feeder). |
| `12–13` | `SW1`, `SW2` | `KMR221GLFS` (`C72443`), alt `KMR211GLFS` | **FAIL (Finding C1)** — `G` = 5-pin switch with center ground tab; board uses 4-pad `NG` footprint (`SW_Push_1P1T_NO_CK_KMR2`). **Must change to `KMR221NGLFS` (`C269272`) / alt `KMR211NGLFS` (`C221676`).** |
| `14` | `U1` | `"HT-CT62 (902-928 MHz, HF)"` | **MINOR (Finding M1)** — Buy-for-me / consigned note is clear; clean `Mfg Part #` to `HT-CT62-HF`. |
| `15` | `U2` | `TPD2E2U06DCKR` (`C1855726`), alt `TPD2E2U06QDCKRQ1` | **PASS** — Both commercial `DCKR` and automotive `-Q1` (`QDCKRQ1`) are `3-pin SC-70 (DCK)` with identical pinout (`1=IO1, 2=IO2, 3=GND`) and `~0.6 pF` IO capacitance (`USB 2.0` safe). True drop-in alternate when `C1855726` is OOS at LCSC. |
| `16` | `U3` | `AP2112K-3.3TRG1` (`C51118`) | **PASS** — Diodes Inc `SOT-23-5` (`1=VIN, 2=GND, 3=EN, 4=NC, 5=VOUT`), `3.3 V`, `600 mA`. |
| `17` | `U4` | `TPS2116DRLR` (`C3235557`) | **PASS** — TI `SOT-583 (DRL)` 8-pin priority power mux (`1.6–5.5 V`, `2.5 A`). |
| `18` | `U6,U7` | `SN74LVC1T45DCKR` (`C9382`) | **PASS** — TI `SC-70-6 (DCK)` dual-supply transceiver with `I_off` partial-power-down isolation. |

### 3.4 Assembly Instructions in `quote.md`
- **`J1` not assembled (ships loose):** Clearly stated in `quote.md:11,18`, crossed out on `assembly-top.pdf`, and excluded from `bom.csv`, `cpl.csv`, and `F_Paste.gtp` (`0` paste openings).
- **`JP1`/`JP2` no paste, leave open:** Clearly stated in `quote.md:18` and verified in `F_Paste.gtp` (`0` paste openings).
- **`J2` shell legs:** Clearly stated in `quote.md:18` and `bom.csv:6` (*"pin-in-paste or hand-solder"*), matching the `4` plated `G85` slots in `PTH.drl` (with no stencil paste aperture over the slots by default, so PCBWay will wave/selective/hand-solder them unless they add pin-in-paste apertures).
- **ENIG + Matte Black + `0.13 mm` dam check (fallback green):** Clearly stated in `quote.md:16-17`. Add the two one-line CAM notes from **I1** (authoritative Pin-1 check on `assembly-top.pdf` for all ICs) and **M2** (tented vias + no gang-opening `J2`/`U4` mask dams without approval).

### 3.5 Do `0a045dc` and `17f3f9d` Close the A.2 / A.2-Fix Findings?
**Yes — every prior layout and checker finding (`Carbon I1, M1–M4`, `Astra I1–I3, M2–M4`, `Ergo M1–M2`) is genuinely closed:**
1. **`Carbon I1` / `Ergo M1` (`--subtract-soldermask` & `%LPC*%` verification):** Closed in `export_fab.py:48`, `check_fab.py:42-45`, and `route.sh:39-40`, and verified in the actual `F_Silkscreen.gto` / `B_Silkscreen.gbo` Gerbers.
2. **`Carbon M1` / `Astra I3` (supply-width rule + far USB-C `/VBUS` land):** Closed in `check_board.py:27-35,44,102-108,269-293`. `bare_len()` now grades track copper sample-by-sample beyond `1.0 mm` of same-net pads (never `< 0.20 mm`), includes `/VBUS` and `/VBUS_F`, and `SUPPLY_EACH = {"/VBUS"}` groups coincident `A4/B9` and `B4/A9` pads by physical `(x, y)` land so **both** left and right USB-C `VBUS` pads must reach `F1.1` at `≥ 0.35 mm` (`vbus_bridge(0.15)` and `vbus_bridge(0.25)` mutations both caught).
3. **`Carbon M2` / `Astra I1–I2` / `Ergo M2` (`G11` 2-layer ground return + spec sync + cross-breakout gap grading):**
   - `2026-12-13-ct62-slot-shuttle-design.md:104,114` now explicitly specifies the three `G11` return classes (`10 mm` logic decoupling, `12 mm` power-path caps, `15 mm` bulk & ESD clamp) and the `10 mm` reference-slot detour rule.
   - `check_board.py:211,307-308` fixed the `gnd` variable-shadowing bug (`gzones` renamed, so missing pours fail `G11` instead of silently skipping it).
   - `check_board.py:344-370` now grades any unreferenced run that has *at least one* `0.2 mm` sample outside `breakout(p)`, tracing outward to the nearest referenced copper even when one end of the gap lies inside the `1.0 mm` via exclusion zone (`c3rx_stitch` mutation caught).
4. **Judgment on the `TAIL_MAX = 1.0 mm` layer-change `NOTE` ruling (`check_board.py:46,364-369`):**  
   **Defensible and accepted.** When one trace of the differential pair transitions layers at a via while its partner transitions adjacent to it, the via barrel's antipad and the partner trace's short approach on the opposite layer interrupt same-layer ground on one side of the sample run (`0.6 mm` near `(-0.05, 2.00)` and `0.2 mm` near `(0.75, 3.86)` on `/USB_DP`), meaning there is no far-side opposite-layer ground patch on that same layer to pass to `g.between()` — the return current instead transitions layers through the adjacent `(-0.75, 2.00)` `/GND` stitch via (`0.70 mm` away). Reporting runs `≤ 1.0 mm` outside breakouts as visible `NOTE G11` lines and hard-failing `> 1.0 mm` prevents silent hiding while avoiding a false failure on a `< 1 mm` transition (`< 0.2 %` of a `4 ns` USB Full-Speed `12 Mbps` edge).
5. **`Astra M3` (`make_fit_test.py` pad corner radius) & `Astra M4` (`check_design.py:153,175-177` exact `500 mA` fuse and named `1 µF ±10%` check on both `C4` and `C11`):** Both closed and backed by passing self-test mutations.

### 3.6 Additional `check_fab.py` Coverage Needed
Covered in full under **Finding I2** above (inspect `.zip` contents & byte-parity with `gerbers/`, check `NPTH.drl`, check CPL `Rotation`, check zero paste on `JP1`/`JP2`/`J1` and `B_Paste`, check non-empty strokes after `%LPC*%`, and check `Edge_Cuts.gm1` `28.0 × 41.5 mm` dimensions).
