# CT62 Slot Shuttle — Rev A.2 fix-pass confirmation (Ergo)

**Reviewed:** `4edafcb` (fix `11652b7`, merge `4edafcb`) on `ct62-slot-shuttle-plan`, from an
immutable `git archive` snapshot. Compared with `32c6e29`. No live-working-tree files were used
as evidence. No project design files were edited.

**Verdict:** no Critical and no Important board-layout finding. The fixes close the A.2 copper
problems I raised: C11 is local to VIN2, the LDO_OUT crossing now has GND stitches on both sides,
the U7 and clamp returns are short, and the G3 neck/VBUS/value checks catch the mutations I used
before. Two items remain only partly closed: the Task 8 Gerber export gate (explicitly deferred)
and some of the G1 checker hardening I requested beyond the new G11 detour check. G11 itself is a
useful topology check, but its 10/12/15 mm limits are regression bars, not demonstrated transient
margin.

## Claims independently reproduced

| Claim | Result |
|---|---|
| ERC, all severities | **0 errors / 0 warnings** |
| DRC, all severities + schematic parity | **0 violations / 0 unconnected / 0 parity** |
| `check_design.py`, `check_lib.py`, `check_board.py` | **ALL PASS** |
| `make_fit_test.py --check` | **matches production board** |
| `test_checks.py` | **ALL PASS: 35 netlist + 28 board + 1 fit-test mutation; A.1 flagged on 6 layout groups** |
| A.1 fixture | **164 failures**: G1 14, G2 13, G3 104, G5 16, G9 5, G10 1, G11 10, F7 1 |

One process note: an early parallel invocation of `check_design.py` raced the netlist export and
failed with `FileNotFoundError`. Re-running it after the export completed gave **ALL PASS**; this
was not a design failure.

## Closure of my A.2 findings

### I1 — VIN2 local bypass: **closed**

C11 is 1 µF at relative `(-2.05,6.50)`, with pads C11.1 `(97.95,106.02)` and C11.2
`(97.95,106.98)`. U4.6 is `(97.19,104.45)`. My routed measurement from U4.6 to C11.1 is
**2.761 mm** (was 18.818 mm to C4), and the G11 ground return U4.1→C11.2 is **10.525 mm**.
`check_board.py:32-37` now includes U4.6 in `BYPASS` at 3 mm, `check_design.py` requires two
1 µF LDO_OUT caps, and the netlist mutation “mux VIN2 lost its input cap” is caught.

The 12 mm ground limit for C11 is a separate ruling, discussed below; it is not a reason to
reopen the missing-local-cap finding.

### I2 — split return at the LDO_OUT crossing: **closed for the physical defect; partly closed for checker hardening**

The LDO_OUT route now runs through `(98.75,108.80)` and `(100.40,108.80)` before crossing the
pair at `x=101.30` (`hardware/tools/gen_pcb.py:96`). The old via at relative `(-0.44,9.00)` is
moved to `(-0.44,8.00)`, and a new via is added at `(-0.44,9.68)`, so there are stitches on both
sides of the crossing. The pair geometry itself is unchanged: D+ 40.508 mm / 2 vias, D- 39.906 mm
/ 4 vias, planar skew 1.04/2.06 mm, and flow-through copper on U2.1/U2.2.

G11 adds a return-detour check across reference gaps, and the `pair_stitch` and `pair_slot`
mutations are caught. However, the implementation has a coverage hole (M2 below), and the
following requested hardening remains deferred: report raw plus eligible reference coverage,
grade the module tails separately, require opposite-edge U2 pad crossings, and assert expected
return-via locations at generation time. I therefore accept the physical fix, but not every
part of the original checker recommendation as closed.

### I3 — Gerber mask subtraction: **partly closed; Task 8 gate remains**

The board still has `subtractmaskfromsilk`, and `route.sh` now exports the fit-test PDF in black
and white. The actual manufacturing Gerber gate is explicitly deferred in `progress.md:122,131`,
and `route.sh` still does not export Gerbers or assert `%LPC*%`. My independent export of the
fix snapshot again produced **0 LPC commands** with the ordinary CLI and **LPC=1** with
`--subtract-soldermask`. This is not a board copper defect, but the Task 8 gate remains mandatory
before release.

### M1 — G3 neck/VBUS/value checks: **closed**

`check_board.py:99-104,262-283` now excuses only the portion of a segment beyond 1 mm from a pad,
enforces a 0.20 mm neck floor, and grades VBUS and VBUS_F. I independently re-applied the two
mutations that escaped A.2: P3V3_PANEL B.Cu `(92.25,101.83)→(94.55,99.53)` and VBUS B.Cu
`(102.92,95.97)→(104.855,97.905)`, both to 0.15 mm. Both are now caught by G3.

The value checks also catch the cases that escaped before: fuse hold outside 0.35–0.75 A,
`180k 11%`, and C2 changed from 100 nF to 1 pF. Actual fixed-board supply copper remains sound:
U4→U1.12 is 38.148 mm at 0.50 mm apart from the allowed U4 neck, VBUS→F1.1 is 10.079 mm at
0.40 mm, VBUS_F→U3.1 is 3.11 mm at 0.40 mm, and U4.6→C11 is 2.761 mm.

### M2 — U7 capacitor ground returns: **closed**

G11 measures U7.2→C7.2 at **7.428 mm** and U7.2→C8.2 at **7.304 mm**, both below 10 mm. The
new locked via at `(96.35,98.57)` is present and connects both pours. The `u7_return` mutation
that removes it is caught.

### M3 — planar USB length/skew convention: **closed as a documented convention**

Spec line 114 now states that these are planar routing targets, vias count as zero, and gives the
1.6 mm-per-transition sensitivity figures: A 39.7/43.9 mm (4.2 mm skew), B 41.4/39.4 mm. At
12 Mbps the timing consequence is negligible. I accept the ruling for this full-speed design;
the numbers must not be reused as a high-speed compliance budget.

### M4 — fit-test geometry/PDF: **substantially closed**

`make_fit_test.py:15-27` now compares shape, size, orientation, drill, attribute and layers, and
the drill-only mutation is caught. `route.sh` regenerates `fit-test-1to1.pdf` with
`--black-and-white` on every run. The only residual from my original suggestion is a PDF hash
comparison; because the PDF is regenerated in the same gated pipeline, I do not consider that a
release-blocking gap.

### M5 — mutation counts/exact tags: **closed**

`test_checks.py:196,205,209` matches `tag + ":"`, so G1 no longer matches G10/G11. The report
now prints netlist, board, fit-test and fixture counts separately: 35, 28, 1, and six A.1 layout
groups respectively.

### M6 — redundant P3V3_PANEL pull-up feed: **closed on this route**

The old 30.9 mm × 0.15 mm cross-board feed is gone. The remaining unlocked P3V3_PANEL segments
are 0.40 mm, including the 9.121 mm run at x = 105.416 mm and the branches around the east side.
The routing is different from the suggested locked tie, but the specific thin cross-board feed
I flagged is no longer present. The deferred-minor note should therefore be read as “recheck on
the next routing pass,” not as an open A.2 geometry defect.

## G11 soundness and independent cross-check

`gnd_paths.py` rasterizes real filled zones, tracks, pads and vias; layer changes are allowed only
at GND vias/PTH pads and cost 1.6 mm; paths use an 8-neighbour grid. This is a reasonable
topology check for slots and one-sided stitching. It is not a current-density or impedance model.

I independently ran the same seven return paths at the shipped 0.1 mm grid and at 0.05 mm:

| Return | 0.10 mm | 0.05 mm | Limit |
|---|---:|---:|---:|
| U7.2→C7 | 7.428 | 7.358 | 10 |
| U7.2→C8 | 7.304 | 7.254 | 10 |
| U6.2→C9 | 3.049 | 2.916 | 10 |
| U6.2→C10 | 4.749 | 4.616 | 10 |
| U1.13→C2 | 2.207 | 2.145 | 10 |
| U4.1→C6 | 0.600 | 0.650 | 12 |
| U4.1→C11 | 10.525 | 10.346 | 12 |
| U3.2→C3 | 2.790 | 2.740 | 12 |
| U3.2→C4 | 5.121 | 5.042 | 12 |
| U1.13→C1 | 4.187 | 4.146 | 15 |
| U2.3→J2 | 11.125 | 10.963 | 15 |

The claimed figures are therefore reproducible; the grid-resolution sensitivity is at most about
0.18 mm on these paths. I also tested synthetic copper islands separated by 0.05–0.25 mm gaps at
0.1/0.05/0.025 mm grids and several sub-cell offsets: the scanline raster did **not** falsely
bridge any of them. The 0.1 mm grid can coarsen a narrow neck, but I did not find evidence that
the reported A.2 fix results are a rasterization artifact.

## Rulings

### G11 limits 10 / 12 / 15 mm

I accept these as **project quality bars and regression ratchets**, not as standard-derived limits.
The ledger correctly says the layout was already known when the bars were set. The 12 mm class
for C11 is defensible because its supply side is now local (2.761 mm) and its ground return is
10.35–10.53 mm, far better than the old 18.8 mm supply-side route. But 10.5 mm is only 1.5 mm
inside the limit, and the limit was relaxed to accommodate this case; it is not evidence of
transient margin. I would keep the first-article VIN2/handoff scope test. If a future revision
makes C11’s return longer, the check will catch it only after the 12 mm threshold.

### No separate max-gap rule under the pair

Accept with a caveat. The 90% aggregate plus G11’s physical-detour check is a better criterion
than a universal gap cap, and the 2.6 mm `pair_slot` mutation is caught. But the detour code is
only evaluated for a run of unreferenced samples that has valid samples on **both** sides
(`check_board.py:339`). A gap touching a breakout boundary or a track-endpoint/layer-change
sentinel is skipped. That is a checker-coverage gap, not proof that a defect exists on this board.

### Planar length/skew

Accepted for this full-speed design, as above. It is now documented rather than implicit.

## Findings

### Minor

#### M1 — The required Gerber mask-subtraction gate is still not in the reproducible pipeline

**Evidence.** `progress.md:122,131` defers the gate to Task 8; `route.sh:31-38` contains no
Gerber export or `%LPC*%` assertion. Ordinary `kicad-cli pcb export gerbers` on `4edafcb`
produces no `LPC` in F.Silkscreen/B.Silkscreen; adding `--subtract-soldermask` produces `LPC=1`.

**Failure scenario.** Task 8 packages with the usual CLI command and ships silkscreen that was
not clipped by mask openings, including around the hand-soldered jumpers, despite the correct
board-file setting.

**Fix.** Add the Gerber export to the release script with `--subtract-soldermask`, and fail the
release unless both silkscreen Gerbers contain the expected `%LPC*%` block. Keep this as a hard
Task 8 gate.

#### M2 — G11 skips reference gaps that touch a breakout or a path discontinuity

**Evidence.** `check_board.py:325-345` appends `None` for layer changes, equal endpoints and
breakout samples. The outer `while` advances past every `None`, and a detour is measured only
when the sample immediately before and after an unreferenced run are both valid and on the same
opposite layer (`:339`). A run that starts at a breakout boundary or ends at a track endpoint
therefore gets no `g.between()` check. No separate max-gap rule was added to cover those cases.

**Failure scenario.** A future route leaves a long unreferenced tail or a slot that begins at
the module/connector breakout. The aggregate 90% score can still pass while the return detour at
that exact discontinuity is never measured, which is the failure mode G11 was intended to catch.

**Fix.** Treat each unreferenced run at a discontinuity explicitly: use the nearest valid copper
point on each side, and if one side is genuinely absent, report the tail for review rather than
silently skipping it. Add mutations for a gap touching the 2 mm breakout and a gap ending at a
track endpoint/layer change. Also grade module tails separately and assert expected return-via
locations at generation time.

## New geometry and DFM

- **C11:** placement at relative `(-2.05,6.50)` does not collide with U4, R12/R13 or the VIN2
  feed; DRC is clean. C11.1→U4.6 is 2.761 mm and C11.2→U4.1 is 10.525 mm.
- **LDO_OUT:** the new route is 16.312 mm to U4.6, 0.40 mm except the permitted 0.20 mm U4-pad
  escape, with no vias and 0.40 mm to C4. The crossing has stitches on both sides.
- **New GND vias:** `(-3.65,-1.43)`, `(-1.06,-0.68)`, `(-2.52,7.87)` and `(-0.44,9.68)` are
  present and locked; all 37 locked vias match the generator, and the locked GND vias connect
  both pours.
- **C3–C4 ground:** the formerly autorouter-dependent tie is now locked at 0.15 mm
  (`gen_pcb.py:169`). U3.2→C4 is 5.121 mm and U3.2→C3 is 2.790 mm.
- **USB-shell region, DIR ties, mask dams, silk:** I found no new non-GND F.Cu under the shell,
  no DIR-tie clearance regression, no new via-under-silk failure, and DRC is clean. The existing
  0.230 mm distinct-land gap and nominal 0.130 mm dam are unchanged; the matte-black export
  still depends on the Task 8 flag in M1.

## Declined to judge

- **G6 brownout/switchover behavior**, including TPS2116 VIN2-absent behavior and whether C11's
  10.5 mm ground return is adequate during a real handoff: retain option A and the first-article
  panel sweep, USB on/off, idle/TX, scoping U1.12, EN and U4 VIN2.
- **USB eye/jitter, differential impedance, ESD immunity, EMI margin and RF/FCC compliance.**
  G1/G11 are geometric topology checks, not field or current-density solutions.
- **Physical fit, solderability, mask yield and assembly yield.** These need the fit-test print,
  case/panel fit, and fabricated samples. The user-confirmed 5.79 mm HRO datum and G6 option A
  are unchanged.
