# CT62 Slot Shuttle A.2 verification — Astra

**Commit** `32c6e293d93b0b0aaeab0f53fdeb668400922f43` on `ct62-slot-shuttle-plan` · 2026-12-13

**Recommendation — hold G1 and G3 open before releasing the five-board order.** The committed board reproduces the clean KiCad results. The main concerns are local return paths and a missing mux-input bypass. I proposed the central routing and missed these in the partial-board handoff. I would keep the placement and make the local changes below.

Coordinates are in mm relative to the board origin. Add (100, 100) for KiCad. Paths below are relative to `hardware/` unless identified otherwise. “Spec” refers to `2026-12-13-ct62-slot-shuttle-design.md`. All experiments used disposable copies.

## Critical

None established from the files. I found no short, open, swapped USB contact or reason to predict certain startup failure.

## Important

### I1 · G3 omits U4 VIN2, whose nearest capacitor is 18.82 mm away

**Evidence.** Spec lines 99 and 104 require a cap within 3 mm of each IC supply pin apart from U1.12. The exported netlist identifies U4.6 as VIN2. At (−2.81, 4.45) that pin runs around U3 to C4.1 at (3.72, 5.25). C4 is the only LDO_OUT cap. `tools/gen_sch.py:68–69,82`, `tools/gen_pcb.py:95–96`, `tools/check_board.py:27–33,264–275`. The width table includes U4.6. The bypass table checks U4.3 alone at the mux. Adding just U4.6 with a 3 mm limit to the scratch checker produces an 18.8 mm failure. U3.1 also has a coded 4 mm limit against the written 3 mm, though its actual 2.01 mm passes either.

**Failure scenario.** During panel-to-USB handoff or a load step on USB, the input current at the mux has to come through that long LDO route. A transient dip can appear locally at VIN2 even if C4 holds the regulator output steady. This deserves a separate check from the agreed PR1 threshold test.

**Fix.** Keep C4 at U3. Add a local VIN2-to-GND capacitor and check U4.6 explicitly. A scratch **placement trial** with a 1 µF 0402 at (−2.05, 6.50), 270°, gave **2.76 mm** of supply copper. Use a 0.35 mm branch from (−1.65, 4.68) via (−1.65, 4.85) and (−2.05, 5.25) to (−2.05, 6.02). Route its ground at 0.30 mm from (−2.05, 6.98) via (−2.05, 7.40) to a ground via at (−2.52, 7.87). With the I2/I3 trial this gave zero layout violations and zero opens. The sole parity issue was the extra trial footprint. Add it to the schematic, BOM, placement and checks together, verify the effective capacitance and rerun the complete flow.

### I2 · G1 sees ground over the pair but misses a long return detour

**Evidence.** `tools/gen_pcb.py:58,63,96,106,141` and `tools/check_board.py:209–231`. Between C3_RX at y = 3.55 and LDO_OUT at y = 9.70, both B.Cu data lines sit under a separate F.Cu ground region of about 11.6 mm². Its only stitches are (−0.44, 5.40) and (−0.44, 9.00), both on the same side of the LDO crossing. Beyond the crossing, the pair runs under a different F.Cu region. The ground at (0.75, 7.50) is only 2.85 mm from (0.75, 10.35) in plan, yet my two-layer copper search found a path of about **42 mm** between them. Both points earn full G1 reference credit.

**Failure scenario.** Common-mode or imbalanced edge current has a long detour around the slot. That can increase emission or susceptibility during USB traffic. Differential current can also return in the other trace. The 42 mm figure is a geometric warning. The model cannot predict current distribution or enumeration failure.

**Fix tested on the routed board.** Keep 0.40 mm LDO_OUT and replace the section from (−1.25, 5.08) to (5.45, 9.70) with the following points in order.

```text
(-1.25,5.08) -> (-1.25,8.40) -> (-0.85,8.80) -> (0.40,8.80)
             -> (1.30,9.70) -> (5.45,9.70)
```

Move the GND via **and its stub endpoint** from (−0.44, 9.00) to (−0.44, 8.00). Add a GND via at (−0.44, 9.68). This puts stitches on opposite sides of the slot and reduces the same path to **about 7.8 mm**. Check filled-region continuity and nearby transitions on both sides of each crossing. A single reference percentage cannot do this.

### I3 · G3 measures only the supply leg of a bypass loop

**Evidence.** `tools/gen_pcb.py:75–78,139–141`, `tools/check_board.py:264–275`. U7.1→C8.1 and U7.6→C7.1 are excellent at 1.02 mm each. U7.2 sits on a separate F.Cu ground patch with one via at (−5.66, 1.20). The short ground paths I found back to C8.2 and C7.2 go through the J2 shell tab at (−4.32, −6.18), roughly **17.2 and 17.7 mm** respectively. The cap pads look close in the render. The return loop is much larger.

**Failure scenario.** A UART edge can move the translator's local ground relative to the bypass capacitors and reduce its noise margin. At U2, the short 1.01 mm pad-to-via ground stub also hides a detour. U2.3 to the nearer J2 ground contact A12 is about 18.4 mm through the copper model. Fast clamp current can raise the local reference during a cable discharge.

**Fix tested.** Add GND stitches at **(−3.65, −1.43)** between the two cap grounds and **(−1.06, −0.68)** near the clamp. My estimates become about 8.7 mm at both U7 caps and 13.1 mm to J2.A12. Prefer a shorter direct return if later placement changes permit it. Check the ground side of every local bypass, including the cap value and its intended IC, and add a regression that cuts only the return.

The I2 and I3 changes **together**, using the existing 0.60/0.30 mm via geometry, passed local refilled DRC **0/0/0** and `check_board.py` on the completed board. Test the new locked vias through export/import as well. I did not rerun the remote autorouter.

### I4 · G1 length and skew depend on an unstated zero-length via convention

**Evidence.** Spec line 114, `ct62-slot-shuttle.kicad_pcb:6`, `tools/gen_pcb.py:56–64,83–85`, `tools/check_board.py:60,194–208`. I traced each active plug orientation separately. A7 alone traverses the extra D− bridge at (−0.50, −3.70) and (0.95, −3.55). The graph assigns zero length to layer changes.

| J2 contacts | D+ / D− planar mm | Skew mm | D+ / D− transitions | D+ / D− with nominal 1.6 mm per transition | Skew mm |
|---|---:|---:|---:|---:|---:|
| A6 / A7 | 36.46 / 37.50 | 1.04 | 2 / 4 | 39.66 / 43.90 | 4.24 |
| B6 / B7 | 38.24 / 36.17 | 2.06 | 2 / 2 | 41.44 / 39.37 | 2.06 |

**Failure scenario.** A layout can be declared within the project's 40 mm / 3 mm budgets while one orientation exceeds both if vertical copper is counted. The nominal barrel estimate is a sensitivity check. It is not a timing model or a USB compliance limit.

**Fix.** Publish both measurements and make the convention explicit. If the limits apply to physical routing, shorten the joint and remove or balance the extra traversal. If they are planar routing targets, record the asymmetric transition count and test both orientations on the first article. Avoid adding a compensating stub just to make a length number match.

### I5 · G3 exempts entire segments and omits the USB supply feed

**Evidence.** `tools/check_board.py:23–33,243–263`. I agree with grading source-to-load routes and excluding the pull-up, divider, DIR and logic-enable branches. Length-weighting every branch rewards unrelated wide copper. But the current test grants a whole segment a neck exemption if **either endpoint** is near **any** pad of that net. The following independent mutations each passed the board checker and refilled DRC with parity.

| Alteration to 0.15 mm | Why it escapes |
|---|---|
| P3V3_PANEL B.Cu (−7.75, 1.83) → (−5.45, −0.47), length 3.25 mm | Start is 0.71 mm from J1.5. The exemption propagates far outside 1 mm. |
| VBUS B.Cu (2.92, −4.03) → (4.855, −2.095), length 2.74 mm | Neither VBUS nor VBUS_F is in SUPPLY. |

**Failure scenario.** A future routing pass can narrow a load-bearing feed and increase drop during a transmit burst while retaining the same green report. These were deliberate regressions. The committed VBUS feed and U3 VIN path are wide.

**Fix.** Clip each narrow segment to the union of the permitted pad escape areas and reject any uncovered length. Check both USB VBUS lands → F1.1 and F1.2 → C3.1/U3.1. Keep the separate trunk gate. Its floor is currently 0.40 mm against the 0.50 mm design target. Document the allowed neck exception in spec line 104, which currently states an unconditional 0.35 mm for supply paths. The actual short 0.20 mm U4.6 escape ends 0.94 mm from its pad centre and fits the stated review ruling.

## Minor

### M1 · A whole-net USB score can hide tail and transition regressions

**Evidence and scenario.** `tools/check_board.py:17–21,202–231`. In separate copies I changed the D+ tail endpoint from (8.89, 18.13) to (8.89, 17.74), narrowed just the 15.55 mm D+ vertical run to 0.15 mm, or removed the locked return via (−0.75, 2.00). Each still passed refilled DRC, parity and the board checker. The first puts the endpoints 1.66 mm apart. A global proximity threshold tolerates a locally divergent tail. The import comparison in `tools/route_io.py:146–166` protects vias present at export, so a via omitted at generation time can escape both stages.

**Fix.** Assert expected via locations and ground attachment, grade each tail separately and test pair widths. Require the selected paths to cross the intended U2 pads from opposite sides. The present overlap check can also accept a grazing trace. Keep the existing branch negative test.

### M2 · Some wrong purchasing values still pass

**Evidence and scenario.** `tools/check_design.py:129–132,148–150,164–169` and `tools/check_board.py:265–275`. Independent single changes to F1 = `10A` or `0A`, R12 = `180k 11%`, or C2 = `1pF` produced no design-check failures. A wrong fuse rating can reach the BOM, the tolerance substring accepts 11%, and C7/C9 already satisfy the +3V3 capacitor count even if the module loses its local 100 nF. The actual files specify 500 mA, 1% and 100 nF correctly.

**Fix.** Normalize the fuse rating to the specified 500 mA, parse the tolerance as a complete token, and check the designated decouplers by value, rail and role. Add each case separately.

### M3 · G4 can miss a changed drill or land

**Evidence and scenario.** `tools/make_fit_test.py:15–25,52–60` compares footprint IDs, placements and pad numbers/centres. Changing the J1.1 drill from 1.00 to 0.70 mm left its comparison result identical. A stale sheet could approve a fit after a hole or pad edit.

**Fix.** Compare actual pad shapes, dimensions, rotations, layers and drill geometry. Include a drill-only negative. Regenerate or verify the PDF when the fit board changes. The current sheet itself agrees with production.

### M4 · The suite reports 59 mutations but runs 53

**Evidence and scenario.** `tools/test_checks.py:157–181` adds six fixture assertions to 30 netlist and 23 board mutations. All 53 were caught. Counting the six old-board tags as edits overstates mutation coverage. Group-prefix matches can also reward a different failure from the one being tested, including G10 for G1.

**Fix.** Print the counts separately and assert the specific failure reason. For example, moving C7 breaks connectivity as well as the bypass limit. Test an electrically connected long bypass independently.

## Verification record

- **Reproduction.** KiCad CLI 10.0.6, original project settings and rules, all severities plus schematic parity. Both the saved board and a fresh zone refill reported 0 violations / 0 unconnected / 0 parity errors. ERC returned 0. Fresh schematic netlist export, `check_design.py`, `check_lib.py`, `check_board.py`, `make_fit_test.py --check` and `test_checks.py` all passed as shipped. I inspected the top and bottom renders, schematic and fit PDF. Measurements come from the board copper.
- **Old geometry.** The fixture and `c65141d:hardware/ct62-slot-shuttle.kicad_pcb` are the identical Git blob `5a10d7a56e97d415a6e5775ea7230fde74d847a7`. Direct checker counts were G1 14, G2 13, G3 54, G5 16, G9 5 and G10 1, plus F7. Old pair proximity was 16% / 23%, reference 54% / 46%, trunk 59.4 mm and U6.6→C8 30.9 mm. All six asserted **layout** groups genuinely fail. G4 uses a separate comparison, G6 is a bench decision, and G7/G8 use netlist tests.
- **G1 on the final board.** U2.1 at (−0.05, 0.39) and U2.2 at (1.25, 0.39) have straight through-routes across both pad edges for both plug orientations. The central pair is 0.20 mm wide on 0.45 mm centres, 0.25 mm gap. It spreads to 1.30 mm centres at U2 and 1.27 mm on the two 1.56 mm module tails. All 33 locked vias match the generator by net and position. All 205 locked segments match within 1 nm. The connector joint, crossover and tails do **not** have continuous tight coupling or ground reference. Neither F.Cu tail has B.Cu ground directly beneath it. On B.Cu the last continuous F.Cu reference ends around x = 7.94 for D+ and 7.90 for D− before the x = 10.45 transitions. The (11.20, 18.75) stitch lands on the F.Cu region shared with C1.2/Q2.2, separate from the main region above the pair.
- **G1 ruling.** Keep the 2 mm endpoint and 1 mm via exclusions as a secondary metric for the constrained breakouts. They exclude the entire module tails and roughly a third of total USB trace length. The shipped samples give 98.63% / 96.35% proximity within 1.4 mm and 93.50% / 95.32% eligible GND coverage. Independent centreline intersections with filled polygons give about 94.0% / 94.5% eligible and **72.1% / 67.2% overall** including both connector branches. The differences reflect sampling. Report both, bound the longest gaps, and check return connectivity separately. Do not describe the entire route as solidly referenced.
- **G3 on the final board.** U4.7→U1.12 is 38.15 mm planar, about 41.35 mm including two nominal barrels. It starts with 0.61 mm of 0.27 mm copper and continues at 0.50 mm. The two 0.15 mm +3V3 segments go to bias circuitry. Supply-side paths in mm are U4.3→C6 1.21, U7→C7/C8 1.02 each, U6→C9/C10 1.02 each, U3.1→C3 2.01, U3.5→C4 1.98, U1.12→C2 3.20 and U1.12→C1 bulk 10.05 plus two barrels. Estimated ground-side paths are U4.1→C6 1.24, U6.2→C9/C10 3.8/5.5, U3.2→C3/C4 3.8/6.0 and U1.13→C2/C1 3.3/12.5. See I1 and I3 for the exceptions.
- **G2, DIR and supply crossings.** No non-ground top copper or via was found under the forward shell. The B.Cu crossings at y = −4.55, −5.50 and −8.20 clear the shell pads. They consume connector-side reference area, especially near the joint. Both 0.20 mm DIR ties use their own VCCA at x = ±3.60, with 0.225 mm nominal clearance in the straight channels. The C3_RX via at (1.36, 3.55) clears D+ by 0.210 mm and F1.2 by 0.215 mm. Keep the F1 offset.
- **G4/G5/G7/G9/G10 and DFM.** All 58 retained pad records matched in my independent shape, location and drill comparison. The PDF vectors measure 28 × 41.5 mm and the bar measures 50.0 mm. Minimum distinct SMD land gap is 0.230 mm, leaving 0.130 mm nominal mask web with 0.05 mm expansion each side. Coincident A/B lands count once. The project minimum web is 0.10 mm. Minimum via drill edge to SMD copper is about 0.285 mm and to visible silk about 0.325 mm. Mask subtraction is enabled. F1.1 to J1.12 is tight at about 1.008 mm but passes. Fiducials span 25.0 × 21.4 mm. R12/R13 carry 1% in their values, J1 is excluded and the two no-paste jumpers are marked to ship open.

## Method and declined to judge

Ground distances are **approximate geometric paths**, using the union of filled GND polygons, tracks, pads and via lands on each layer. I searched an eight-neighbour grid at roughly 0.03–0.05 mm pitch, allowing changes only at GND vias and plated ground pads with 1.6 mm nominal transition cost. The model uses land centres, does not solve current density, and excludes unmodelled internal module and connector paths. The separate copper regions and stitch locations are the stronger evidence.

- **G6.** Keep the agreed 180k/100k 1% option A for the first article. The files cannot establish brownout recovery or VIN2-absent behaviour. Retain the bidirectional panel sweep with USB present/absent, idle/TX, watching U1.12 and EN. Include VIN2 at U4 during handoff.
- I decline to certify differential impedance, eye margin, ESD immunity, RF performance, transient droop or reliable USB operation from geometry. Likewise, actual matte-black mask retention, assembly yield, header solderability and case fit depend on the fabricator and physical samples. The scratch changes demonstrate local feasibility only.
