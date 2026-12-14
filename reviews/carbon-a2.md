# CT62 Slot Shuttle — Rev A.2 Verification Review (`carbon-a2.md`)

- **Reviewed commit:** `32c6e29` on branch `ct62-slot-shuttle-plan`
- **Baseline & rulings reviewed:** `reviews/rev-a1-consolidated.md` (`G1`–`G10`), `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md` (`Rev A.2`), `reviews/a2-routing/astra.md`
- **Verdict:** **0 Critical · 1 Important (Gerber export CLI gate — no PCB layout spin needed) · 4 Minor.**
  The Rev A.2 PCB copper and schematic resolve all `G1`–`G10` hardware issues and are ready to advance to Task 8 (BOM/Gerber packaging) as-is; `I1` must be observed when scripting the Task 8 Gerber export so KiCad CLI does not silently drop solder-mask subtraction on silkscreen.

---

## 1. Independent Verification of Claimed Results

All tools were executed independently into an external scratch directory using KiCad `10.0.6` (`kicad-cli.exe` and KiCad's bundled Python):

| Claim | Independent Result | Evidence |
|---|---|---|
| Schematic matches `gen_sch.py` | **VERIFIED** | `ct62-slot-shuttle.kicad_sch` matches `gen_sch.build()` byte-for-byte |
| KiCad 10.0.6 ERC `--severity-all` | **VERIFIED (`0 / 0`)** | `0` errors, `0` warnings |
| KiCad 10.0.6 DRC `--severity-all --schematic-parity` | **VERIFIED (`0 / 0 / 0`)** | `0` DRC violations, `0` unconnected items, `0` footprint/parity errors |
| `check_lib.py`, `check_design.py`, `check_board.py` | **VERIFIED (`ALL PASS`)** | All three exit `0` with `ALL PASS` |
| `make_fit_test.py --check` & dead `HT-CT62` cleanup | **VERIFIED** | Exit `0` (`fit test matches the production board`); `lib/shuttle.pretty/` contains only `CrowPanel_Slot_2x1x7_15.50mm`, `SOT-583-8_Narrow`, and `USB_C_HRO_TYPE-C-31-M-12_Narrow` |
| `test_checks.py` (`59` mutations + A.1 fixture) | **VERIFIED (`ALL PASS`)** | `30` netlist mutations + `23` board mutations + `6` A.1 board tag assertions (`59` total) all caught |
| `tools/fixtures/rev-a1.kicad_pcb` authenticity | **VERIFIED (`104` fails)** | Git blob SHA-1 `5a10d7a56e97d415a6e5775ea7230fde74d847a7` matches `c65141d:hardware/ct62-slot-shuttle.kicad_pcb` byte-for-byte; `check_board.py` exits `1` with `104` failures across every `G` check (`G1`, `G2`, `G3`, `G5`, `G9`, `G10`) plus `F7` |
| BOM / CPL / Paste / Mask Gerbers | **VERIFIED** | `bom.csv` (`--exclude-dnp`): `37` populated parts (`C9`/`C10` added, `R12`/`R13` marked `"180k 1%"`/`"100k 1%"`, `J1`/`JP1-2`/`FID1-3` excluded). `pos.csv`: `37` parts + `FID1-3` (`J1`/`JP1-2` excluded). `F_Paste.gtp`: `0` apertures on `JP1`/`JP2`. `F_Mask.gts`: `153` discrete polygons, `0` merged dams (`0.1300 mm` min dam on `J2`/`U4`, `0.2000 mm` on `U6`/`U7`). |

---

## 2. Specific Questions & Design Rulings Judged

### Q1. `G1` — USB pair coupling, tails, `TPD2E2U06` flow-through, length/skew, and the ground-reference breakout exclusion ruling

1. **End-to-end coupling & tails after autorouting:**
   - **Zero autorouter interference:** `/USB_DP` has `15` segments and `2` vias (`40.51 mm` total copper), and `/USB_DM` has `13` segments and `4` vias (`39.91 mm` total copper) — **100% locked** (`0` unlocked tracks or vias added by Freerouting).
   - **Coupling:** Under `check_board.py`'s `1.4 mm` centerline threshold (sized to include `U2`'s `1.30 mm` `SOT-323` pin pitch), `/USB_DP` is coupled over **`98.8%` (`40.03 / 40.51 mm`)** and `/USB_DM` over **`96.3%` (`38.45 / 39.91 mm`)**. Tightly edge-coupled (`0.20 mm` trace width, `0.25 mm` gap, `0.45 mm` pitch along the `B.Cu` run `x = 0.75 / 0.30, y = 3.05..18.60` and `y = 18.60 / 19.05, x = 0.75..9.95`): **`30.10 mm` (`74.3%`)** of `/USB_DP` and **`30.36 mm` (`76.1%`)** of `/USB_DM` (`~82%` of the active signal path).
   - **Tails:** At the module end, the `B.Cu` pair remains coupled all the way east of `U1`'s pad row to matched vias `(10.45, 18.13)` and `(10.45, 19.40)` (`0.97 mm` and `0.99 mm` from locked `/GND` return via `(11.20, 18.75)`), then runs `1.56 mm` straight west on `F.Cu` into `U1.18` `(8.89, 18.13)` and `U1.17` `(8.89, 19.40)` (`1.27 mm` pitch). At `J2`, the unused reversible contact finger leaves a `2.27–4.05 mm` stub upstream of `U2` — unavoidable on a 2-layer USB-C A/B merge and `< 1/150` of a USB Full-Speed (`12 Mbps`, `t_r ≥ 4 ns`) rising edge.
2. **Flow-through across `U2` (`TPD2E2U06DCK` at `(0.60, -0.50)`, `rot = 90°`):**
   - **True zero-stub flow-through confirmed:** Both A/B merges occur upstream of `U2` (`y = -3.00` on `D+`, `y = -3.55` on `D-`). `/USB_DP` enters the north edge of `U2.1` (`(-0.050, +0.3875)`, `0.925 × 0.450 mm`) along `x = -0.05` and exits the south edge along `x = -0.05`. `/USB_DM` enters the north edge of `U2.2` (`(+1.250, +0.3875)`) along `x = +1.25` and exits the south edge along `x = +1.25`. `U2.3` (`/GND` at `(+0.60, -1.3875)`) connects straight north via a `1.01 mm × 0.30 mm` `F.Cu` stub to locked `/GND` via `(+0.60, -2.40)`.
3. **Length & skew:**
   - Plug orientation A (`J2.A6 → U1.18` vs `J2.A7 → U1.17`): **`36.46 mm` vs `37.50 mm`** (skew **`1.04 mm`**, `~6.5 ps`).
   - Plug orientation B (`J2.B6 → U1.18` vs `J2.B7 → U1.17`): **`38.24 mm` vs `36.17 mm`** (skew **`2.06 mm`**, `~13 ps`).
   - Well inside the `≤ 40.0 mm` / `≤ 3.0 mm` limits. (Note: on `1.6 mm` 2-layer FR-4, `0.20 mm` width / `0.25 mm` gap over an opposite-layer ground plane yields `Z_diff ≈ 155–165 Ω` rather than `90 Ω`, which is physically normal for 2-layer `1.6 mm` boards and electrically transparent over `38 mm` at `12 Mbps` Full-Speed.)
4. **Judgment on the `G1` ground-reference exclusion ruling (`2.0 mm` of `J2` / `U1.17-18` pads, `1.0 mm` of pair vias):**
   - **Agree — physically defensible on 2 layers, with one suggested metric tightening (`M4`).**
   - Raw end-to-end opposite-layer `GND` coverage without exclusions is `71.9%` (`D+`) and `66.7%` (`D-`) because: (a) within `2 mm` of `J2`, the `0.50 mm`-pitch connector pads, the `B.Cu` `D-` A/B crossover at `y = -3.70..-3.55`, and the `B.Cu` `+3V3` crossing at `y = -4.55` displace `B.Cu` ground; (b) within `2 mm` of `U1.17/18` (`x = 7.90..10.45`), `U1`'s own `F.Cu` SMD pads + `0.25 mm` zone clearance cut out `F.Cu` ground above the `B.Cu` exit tails; and (c) each via's own `0.55 mm`-radius clearance antipad removes opposite-layer pour around the barrel. Because dedicated `/GND` return vias sit next to every transition (`0.97–0.99 mm` at `U1`, `1.95–2.04 mm` at the main `F→B` swap, `1.20–1.70 mm` at `J2`), excluding those breakout zones (`~13.7–14.5 mm`) is the only way a `≥ 90%` 2-layer check reflects trunk reference quality (`93.8%` `D+`, `94.9%` `D-` on A.2; `54%` / `46%` on A.1).
   - **Pushback / caveat (`M4`):** Outside the exclusions, the `1.1–1.3 mm` of unreferenced copper on A.2 comes from two narrow perpendicular `F.Cu` crossings (`/C3_RX` `0.20 mm` at `y = 3.55` → `0.70 mm` slot; `/LDO_OUT` `0.40 mm` at `y = 9.70` → `0.90 mm` slot, flanked by `/GND` vias `(-0.44, 5.40)` and `(-0.44, 9.00)`). Two `≤ 0.9 mm` crossings are benign, whereas an aggregate `90%` floor alone would also pass a single contiguous `2.6 mm`-wide slot; adding a max single-gap cap (`≤ 1.2 mm`) closes that loophole.

---

### Q2. `G3` — Supply-path-only width rule (pull-ups exempt), trunk width/length, and bypass loops as routed copper

1. **Is grading supply paths only (exempting pull-ups and `DIR`) the right rule?**
   - **Yes on the physics; pushback on two gaps in `check_board.py`'s implementation (`M1`, `M2`).**
   - Exempting `10 kΩ` pull-ups (`≤ 330 µA`, `< 25 µV` drop over `20 mm × 0.15 mm`) and CMOS `DIR` ties (`< 1 µA`) is completely right: `"85% of all net copper"` let where the router sent microamp pull-up branches dominate the score.
   - **However:**
     1. `check_board.py:245,261` tests `min(dist(start, pad), dist(end, pad)) <= 1.0 mm` rather than `max(...) <= 1.0 mm`, which accidentally exempts *any straight segment of unlimited length* touching a same-net pad (`M1`), and `SUPPLY` (`check_board.py:27-31`) omits `/VBUS` and `/VBUS_F`.
     2. `check_board.py:265-276` (`BYPASS`) measures only the **positive rail half** (`IC.VDD → Cap.+`) and ignores the **`/GND` return half** (`Cap.GND → IC.GND`), which hid a `13.2–14.8 mm` ground-return detour on `U7`'s local caps `C7`/`C8` (`M2`).
2. **Actual Rev A.2 supply trunk & branch copper (all verified clean in hardware):**
   - `U4.7 (VOUT) → U1.12 (VDD)`: **`38.15 mm`**, `2` vias (`0.27 mm` for `2.09 mm` across `U4.2/7`, then **`0.50 mm`** trunk on `B.Cu`/`F.Cu`), DC copper resistance **`40.7 mΩ`** (down **5.4×** from `~220 mΩ` in Rev A.1).
   - `J1.5 → U4.3 (VIN1)`: **`5.09 mm`**, `0` vias (`0.40 mm` → `0.27 mm` neck), **`7.1 mΩ`**. Total shuttle copper resistance `J1.5 → U4 → U1.12` is **`47.8 mΩ`** (`8.1 mV` copper drop at `170 mA` TX; `~22 mV` total including `U4` `80 mΩ` `R_ON`).
   - `U3.5 → U4.6 (/LDO_OUT)`: **`16.84 mm`**, `0` vias (`1.01 mm` at `0.20 mm` neck, `15.83 mm` at `0.40 mm`), **`22.3 mΩ`**.
   - `J2.A4 → F1.1 (/VBUS)`: **`10.08 mm`**, `2` vias (`100%` at `0.40 mm`), **`14.6 mΩ`**; `F1.2 → U3.1 (/VBUS_F)`: **`3.11 mm`**, `0` vias (`0.40 mm`), **`3.9 mΩ`**.
   - Buffer supplies: `U4.7 → U7.6` (`7.19 mm`, `12.5 mΩ`), `U4.7 → U6.1` (`19.48 mm` at `0.35 mm`, `30.1 mΩ`), `J1.5 → U7.1` (`5.28 mm`, `8.8 mΩ`), `J1.5 → U6.6` (`31.05 mm` at `0.35 mm`, `45.6 mΩ`, locally decoupled by `C10`).
3. **2-terminal bypass loops (`VDD` routed copper + 2-layer `/GND` copper geodesic return):**
   - `U4.3 ↔ C6 (1 µF)`: `1.21 mm` (`VDD`) + `1.23 mm` (`F.Cu` `GND`, `0` vias) = **`2.44 mm` loop**.
   - `U1.12 ↔ C2 (100 nF)`: `3.20 mm` (`VDD`) + `3.53 mm` (`F.Cu` `GND` to `U1.13`, `0` vias) = **`6.73 mm` loop** (`C1` `22 µF` bulk: `10.05 + 10.56 = 20.61 mm`).
   - `U6.1 ↔ C9 (100 nF)`: `1.02 mm` (`VDD`) + `3.87 mm` (`F.Cu` `GND` to `U6.2`, `0` vias) = **`4.89 mm` loop**.
   - `U6.6 ↔ C10 (100 nF)`: `1.02 mm` (`VDD`) + `5.47 mm` (`F.Cu` `GND` to `U6.2`, `0` vias) = **`6.49 mm` loop**.
   - `U3.1 ↔ C3 (1 µF)`: `2.01 mm` (`VDD`) + `3.76 mm` (`F.Cu` `GND` to `U3.2`, `0` vias) = **`5.77 mm` loop**.
   - `U3.5 ↔ C4 (1 µF)`: `1.98 mm` (`VDD`) + `6.04 mm` (`F.Cu` `GND` to `U3.2`, `0` vias) = **`8.02 mm` loop**.
   - `U7.1 ↔ C8 (100 nF)` & `U7.6 ↔ C7 (100 nF)`: `1.02 mm` (`VDD`) + **`13.16–14.75 mm` (`GND` detour through `J2.SH` `(-4.32, -6.18)` and `B.Cu` to via `(-5.66, +1.20)`)** = **`14.2–15.8 mm` loop** — see **`M2`**.

---

### Q3. Do the new checks and mutations actually fail on the old geometry?

- **Yes:** `fixtures/rev-a1.kicad_pcb` is the exact, unmodified Rev A.1 board (`c65141d`) and triggers **`104` failures** in `check_board.py`: `G1` (`14`), `G2` (`13`), `G3` (`54`), `G5` (`8`), `G9` (`5`), `G10` (`1`), and `F7` (`1`), plus `G7`/`G8` on the A.1 netlist. Every single `board_mutations()` (`23`) and `netlist_mutations()` (`30`) case in `test_checks.py` fails on its targeted tag.
- The only ways a future broken route could slip past `check_board.py` are the `min(...)` single-endpoint `NECK` bug and missing `/VBUS` in `SUPPLY` (`M1`), the positive-only `BYPASS` metric (`M2`), mid-segment T-junctions not split into vertices in `NetGraph` (`check_board.py:65-70`), and a single `~2.5 mm` reference slot under `USB_REF = 0.90` (`M4`).

---

### Q4. Audit of New Features Introduced in Rev A.2

- **Hand-routed `B.Cu` crossings under `J2` (`y = -8.85` `/PANEL_GPIO9`, `y = -8.20` `/P3V3_PANEL`, `y = -5.50` `/VBUS`, `y = -4.55` `/+3V3`):** Safe mechanically and electrically. `J2`'s steel housing sits on `F.Cu` (now protected by the `USB-C shell keepout`), while `B.Cu` sits `~7.5 mm` above the panel PCB on the mated `J9`/`J11` headers. All `B.Cu` crossings clear `J2`'s `0.65 mm` NPTH pegs `(±2.89, -6.71)`, `J2.SH` PTH pads `(±4.32, -6.18 / -10.36)` (`≥ 0.258 mm`), and `J1` PTH pads (`≥ 0.208 mm`), and all four `J2.SH` tabs retain direct `F.Cu`/`B.Cu` pour continuity (`30.7–43.2 mm` geodesic to `U1.21`). One autorouted `0.15 mm` `/P3V3_PANEL` crossing at `y = -9.23 mm` is redundant (`M3`).
- **`DIR` ties between `U6` and `U7` pad rows (`gen_pcb.py:93-94`, `x = ±3.60, w = 0.20 mm`):** Clean. `SOT-363` inner pad copper edges sit at `|x| = 3.275` and `3.925 mm` (`0.650 mm` gap), leaving **`0.225 mm` (`8.9 mil`) copper-to-copper clearance** and **`0.175 mm` (`6.9 mil`) solder-mask web** to the `0.05 mm`-expanded adjacent pad openings (`GND` and opposite rail). Across the entire board, global minimum foreign-net copper clearance is **`≥ 0.180 mm`** and global minimum pad-mask-opening-to-foreign-copper web is **`≥ 0.120 mm`** (`4.7 mil`).
- **Explicit `GND` stubs & locked return vias:** Clean. Zero dangling track ends across all `379` segments; all `33` locked vias survive `route_io.py import`; Excellon drill output confirms `(+3.60, +7.90)` under `U3` is a normal `0.30 mm` plated via (`X103.6Y-107.9`; it renders dark in `renders/bottom.png` only because `U3`'s black 3D package body sits above the hole on `F.Cu`).
- **Matte Black mask dams & silkscreen over vias:** Plotted `F_Mask.gts` keeps `0.1300 mm` (`5.12 mil`) min dams on `J2` (`12` openings) and `U4` (`8` openings) and `0.2000 mm` (`7.87 mil`) on `U6`/`U7` (`> 0.114 mm` PCBWay Matte Black spec). Zero vias sit within `0.180 mm` of any silkscreen text or graphic (`G5`). However, see **`I1`** on `kicad-cli` silkscreen mask subtraction.

---

## 3. Findings (Ranked by Severity)

### `I1` [Important — Task 8 Gerber Export Gate; no PCB layout change needed] — `kicad-cli pcb export gerbers` ignores `.kicad_pcb` `(subtractmaskfromsilk yes)` unless `--subtract-soldermask` is passed

- **Location:** `hardware/tools/gen_pcb.py:274`, `hardware/ct62-slot-shuttle.kicad_pcb:58,83`, `hardware/tools/check_board.py:161`
- **Failure scenario:** `gen_pcb.py:274` sets `b.GetPlotOptions().SetSubtractMaskFromSilk(True)` and `check_board.py:161` verifies that board flag. When Task 8 packages manufacturing Gerbers using `kicad-cli pcb export gerbers -o <dir> ct62-slot-shuttle.kicad_pcb` (the standard CLI pattern used across `route.sh`), **`kicad-cli` ignores the board file's stored plot parameters by default** (`--subtract-soldermask` defaults to `false`). The exported `F_Silkscreen.gto` contains `0` `%LPC*%` mask-knockout blocks, leaving the rounded `F.SilkS` outlines of `JP1` `(-11.90, -1.60)` and `JP2` `(+11.90, -1.60)` unclipped right up to the bare-copper jumper mask openings where buyers bridge solder for MESHtop flashing.
- **Evidence:** Exporting `32c6e29` via `kicad-cli pcb export gerbers` produced `LPC=0` in `ct62-slot-shuttle-F_Silkscreen.gto` and `B_Silkscreen.gbo`; re-exporting with `--subtract-soldermask` (or `--board-plot-params`) produced `LPC=1` in both files. (Note: `--board-plot-params` also switches file extensions from Protel `.gtl/.gto/.gts` to `.gbr` because `(usegerberextensions no)` at `ct62-slot-shuttle.kicad_pcb:58`, so explicit `--subtract-soldermask` is cleaner for PCBWay.)
- **Fix:** In the Task 8 Gerber export script, pass `--subtract-soldermask` explicitly to `kicad-cli pcb export gerbers` and assert `'%LPC*%'` is present in the plotted silkscreen Gerbers.

---

### `M1` [Minor — Checker Loophole] — `check_board.py` `G3` pad-neck check uses `min(start, end)` instead of `max(start, end)` and omits `/VBUS` / `/VBUS_F` from `SUPPLY`

- **Location:** `hardware/tools/check_board.py:27-31`, `hardware/tools/check_board.py:245`, `hardware/tools/check_board.py:261-263`
- **Failure scenario:** Line 261 computes `near = min(min((t.GetStart() - q).EuclideanNorm(), (t.GetEnd() - q).EuclideanNorm()) for q in npads) <= FM(NECK)`. Because `min` requires only **one** endpoint of a straight track to sit within `1.0 mm` of **any** pad on that net (`npads`, including pull-up pads), a single straight `0.15 mm` track of arbitrary length (e.g., a `3.95 mm` straight `0.15 mm` segment directly from `J1.5` `(-7.75, +2.54)` to `U4.3` `(-4.29, +4.45)`, or a `15 mm` straight `0.15 mm` segment starting at `U3.5` or `U4.7`) evaluates `near = True` (`dist == 0.0 <= 1.0 mm`) and bypasses `POWER_W` completely (line 262 enforces no `NECK_W` minimum at all when `near` is `True`). In addition, `SUPPLY` (`lines 27-31`) omits `/VBUS` (`J2 → F1.1`) and `/VBUS_F` (`F1.2 → U3.1, C3.1`), which carry the same `170 mA` load on USB power. *(Verified: the current `32c6e29` board has no thin supply segments hiding behind either gap.)*
- **Fix:** Change `min((t.GetStart() - q)..., (t.GetEnd() - q)...)` to `max(...)` on lines 245 and 261 so a neck segment must lie **entirely** within `NECK` (`1.0–1.2 mm`) of a pad, enforce `>= 0.20 mm` even on neck segments, add `/VBUS` and `/VBUS_F` (`U3.1`, `C3.1`) to `SUPPLY`, and add a mutation in `test_checks.py` with a single pad-to-pad straight `0.15 mm` supply segment.

---

### `M2` [Minor — Decoupling Return Loop & Checker Metric] — `U7` bypass caps `C8` and `C7` have a `13.2–14.8 mm` `/GND` return detour (`14.2–15.8 mm` full loop), unseen by one-legged `BYPASS`

- **Location:** Board coordinates `C8.2 (-4.44, -1.43)`, `C7.2 (-2.85, -1.43)`, `U7.2 (-4.44, +1.20)`; `hardware/tools/gen_pcb.py:31,109,111`; `hardware/tools/check_board.py:265-276`
- **Failure scenario:** `C8.1` and `C7.1` sit `1.02 mm` from `U7.1`/`U7.6`, passing `BYPASS` (`≤ 3.0 mm`). However, on `F.Cu`, horizontal supply stubs `(-5.45, -0.47) → (-4.44, -0.47)` and `(-2.85, -0.47) → (-2.00, -0.47)` plus `U7`'s `DIR` tie (`x = -3.60`) completely block `F.Cu` `/GND` between `C8.2`/`C7.2` and `U7.2`, while on `B.Cu`, the `/+3V3` branch along `x = -1.75 .. -2.00` walls off via `(-0.75, +2.00)` from `U7.2`'s ground via `(-5.66, +1.20)`. High-frequency switching return current between `C7`/`C8` and `U7.2` must travel north `4.8 mm` to `J2.SH` `(-4.32, -6.18)`, through the PTH shield slot to `B.Cu`, and `7.9 mm` south on `B.Cu` to via `(-5.66, +1.20)` (`14.2–15.8 mm` total 2-terminal loop vs `4.9–6.5 mm` on `U6`), raising `U7`'s local bypass inductance (`~12–15 nH`) and HF edge loop area for Part 15B. At `115.2 kbps` single-bit UART (`C3_RX`), `U7` will still operate reliably without re-spinning Rev A.2.
- **Fix:** On any future layout touch, add one locked `/GND` via at `(-3.65, -1.43)` between `C8.2` and `C7.2` (drops straight into `U7.2`'s `B.Cu` `/GND` peninsula above `(-5.66, +1.20)`, cutting the return path from `~14 mm` to `~4.3 mm`), and extend `BYPASS` in `check_board.py` to check `Cap.GND → IC.GND` geodesic distance as well as `IC.VDD → Cap.+`.

---

### `M3` [Minor — Autorouter Detour] — Freerouting (`-mt 0`) added a redundant `30.9 mm × 0.15 mm` cross-board `/P3V3_PANEL` trace on `B.Cu` at `y = -9.23 mm` under `J2` to feed `R10`

- **Location:** Board `B.Cu` `(10.06, +0.70) → (10.06, -7.41) → (8.24, -9.23) → (-8.28, -9.23) → (-10.89, -6.62)`; `hardware/tools/gen_pcb.py:43,112-113`; `hardware/tools/route.sh:21`
- **Failure scenario:** Although hand-routed `/P3V3_PANEL` (`0.35 mm`) already crosses `B.Cu` to east via `(+5.65, -0.47)` just `7.3 mm` from `R10.1` `(+11.90, -4.09)`, unoptimized Freerouting (`-mt 0`) instead fed `R10.1` all the way from `R9.1` on the west edge via a `30.9 mm`-long `0.15 mm` (`6 mil`) `B.Cu` trace across `y = -9.23 mm`. That trace runs `0.205 mm` parallel to `/PANEL_GPIO9` (`y = -8.85 mm`) for `11 mm` (coupling GPIO9 edges onto `R10`'s `10 kΩ` pull-up node and blocking `route_io.py:widen()`), passes `0.258 mm` from `J2.SH` `(±4.32, -10.36)`, and cuts a third horizontal slot across the `B.Cu` `/GND` pour between `J2`'s front and rear shield tabs. Electrically benign for a `10 kΩ` pull-up (`330 µA`), so not worth re-spinning A.2 on its own.
- **Fix:** On any future routing pass, add a short locked `0.35 mm` tie from `(+5.65, -0.47)` (or `C10.1` at `(+4.44, -0.47)`) toward `R10.1`, or run a single `-mt 1` pass once `-mt 0` finds a DRC-clean seed.

---

### `M4` [Minor — Checker & Fit-Test Polish] — `G1` `90%` reference check allows a single contiguous `2.6 mm` plane slot; `fit-test-1to1.pdf` plots `50 mm` scale bar in pale yellow on white

- **Location:** `hardware/tools/check_board.py:226-231`; `hardware/tools/make_fit_test.py:38-50`, `hardware/fit-test/fit-test-1to1.pdf`
- **Failure scenario:**
  1. `check_board.py:231` checks only aggregate `ref / rtot >= 0.90` (`93.8%` `D+`, `94.9%` `D-` on A.2 across `~26 mm`). While A.2's unreferenced `~1.2 mm` is split across two harmless perpendicular crossings (`0.70 mm` at `y = 3.55` `/C3_RX` and `0.90 mm` at `y = 9.70` `/LDO_OUT`), an aggregate `90%` threshold would equally pass a single `2.6 mm`-wide bus cut under the USB pair with no nearby return via.
  2. `fit-test-1to1.pdf` renders `F.SilkS` (`50 mm` scale bar, `10 mm` ticks, and header text) in pale yellow on a white page, which can dither faintly or disappear on monochrome/office printers during Task 6 1:1 caliper verification.
- **Fix:** Track the maximum contiguous run of unreferenced `0.2 mm` samples outside breakouts in `check_board.py` (`<= 1.2 mm`), and pass `--black-and-white` when exporting `fit-test-1to1.pdf` from `fit-test.kicad_pcb`.
