# CT62 Slot Shuttle A.2 fix confirmation — Astra

**Reviewed** `4edafcb522733ca7809a157a2996a75acd4a6ab0` on `ct62-slot-shuttle-plan`, including `11652b7`, against `32c6e29`. 2026-12-13.

**Decision.** Keep the revised copper. The long return detours are materially shorter and the local VIN2 capacitor is present. I found no reason to repeat placement or general routing. **Before declaring full conformance, reconcile C11’s written limit and close the two checker gaps below.** The latter are reproducible false passes on deliberately changed copies. The committed board has the correct VBUS width and the necessary stitch.

I used a Git archive of the requested commit and the commit-to-commit diff. `.gitignore:1` excludes `.superpowers/`. The archive contains the three reviews but no progress log. I used the rulings in the request and did not consult the working tree. File references below are relative to the project, with `tools/` under `hardware/`. “Spec” means `2026-12-13-ct62-slot-shuttle-design.md`. Coordinates are board-relative mm, with (100, 100) added in KiCad.

## Critical

None established from the files.

## Important

### I1 · The board passes the agreed 12 mm power-cap limit but fails the published 10 mm requirement

**Evidence.** Spec line 104 says ≤10 mm from each IC ground to its caps, except the 15 mm bulk and clamp cases. `tools/check_board.py:40–43` allows **12 mm** for both U4 and U3. U4.1 → C11.2 measures **10.53 mm** in G11 and **10.45 mm** independently. Its ground changes layers at (−5.10, 2.64) and (−2.52, 7.87). This difference from 10 mm exceeds the raster uncertainty I observed.

**Failure scenario.** A board can clear release checks while violating the published bypass requirement. During a USB handoff a supply disturbance at the mux could be missed if measured only at C4. The extra half millimetre alone does not establish an electrical failure.

**Fix.** I accept 10/12/15 mm as explicit project regression limits for logic, power-path and bulk/clamp respectively. Put those categories in spec line 104 and retain C11’s actual result as the baseline. If 10 mm is intentional for all local caps, keep this open and shorten the U4 ground escape. For the first article, observe U4 VIN2 relative to U4 ground during handoff and load steps. These geometric limits cannot establish transient performance.

### I2 · The C3_RX crossing falls between G1’s exclusions and G11’s gap detector

**Evidence.** `tools/check_board.py:231–248,318–346`, `tools/gen_pcb.py:99,106`. C3_RX crosses on F.Cu at y = 3.55. D− at x = 0.30 has a reference gap from about y = 3.20 to 3.90. Its leading edge falls in the D+ via exclusion. The detector inserts `None` for excluded points and requires valid neighbours on both sides of each gap. Instrumenting the unchanged decision logic showed only the LDO crossing being measured for each orientation. Spec line 114 promises a local return at every gap.

**Reproduction.** I removed only the locked GND via at **(−0.44, 5.40)** and refilled. DRC, connectivity, schematic parity and the board checker with G11 enabled all passed. On F.Cu between (0.30, 3.00) and (0.30, 4.10), the independent return went from **9.23 to 14.43 mm**, using the (−0.44, 8.00) via instead. For those endpoints the gap-plus-10 allowance is 11.10 mm. The existing negative at `tools/test_checks.py:125,163` removes the *other* crossing’s stitch at y = 9.68.

**Failure scenario.** Losing the upstream stitch in a future generator edit increases the local high-frequency return detour while a green report hides the change. The import lock comparison only protects items already included at export.

**Fix.** Carry gap state across the edge of an exclusion, find reference copper on both sides of the same-layer crossing and explicitly grade the transition if no endpoint can be found. Preserve the exclusion for percentage scoring. Add this via-only negative with refill and require a G11 failure near y = 3.55. Keep both existing LDO stitches.

### I3 · G3 checks only the nearer of the two VBUS lands

**Evidence.** `tools/check_board.py:33–34,266–283` chooses a single shortest source-to-load path. The two physical VBUS lands at x = ±2.45 are both source candidates. The right-hand land wins for F1.1. I narrowed only the B.Cu bridge **(−2.55, −5.50) → (2.52, −5.50)** from 0.40 to 0.15 mm in a copy. The refilled board passed DRC, connectivity, parity and the checker. See `tools/gen_pcb.py:128` and `tools/test_checks.py:117,161`.

**Failure scenario.** If the nearer connector contact makes poor contact, the other land could carry the load through a 5.07 mm section below even the 0.20 mm absolute floor.

**Fix.** Group physically coincident contact identifiers, then check **each distinct land** to F1.1, including the inter-land bridge. Add a left-bridge-only negative at 0.15 mm and a separate 0.25 mm test for the 1 mm escape limit. Keep the load-path rule and the exemptions for logic and resistor branches.

## Minor

### M1 · Width and local tail regressions can hide in the overall USB score

**Evidence and scenario.** `tools/check_board.py:212–248` grades proximity across all traces and accepts any on-path U2 pad overlap. On a scratch board, narrowing the 15.55 mm D+ run at x = 0.75 to 0.15 mm and changing its U1 endpoint to (8.89, 17.74) still passed DRC, parity and the complete checker. That puts the tail endpoints 1.66 mm apart. Separately, removing the USB return via (−0.75, 2.00) also passed. A future edit can change pair symmetry or remove a transition stitch without failing the score.

**Fix.** Assert expected pair widths, grade the short tails separately, and verify return-via presence and attachment at transitions. Keep the branch test and require a genuine passage through opposite U2 pad edges. The committed traces pass through the pads correctly.

### M2 · The G11 enable flag is overwritten

**Evidence and scenario.** `tools/check_board.py:109,208,297` reuses the parameter `gnd` for the list of GND zones. Consequently `run(b, gnd=False)` still executes G11 on the normal board. I also got ten G11 messages from the A.1 fixture with the default call. Conversely, removing both GND zones makes the list empty and suppresses G11 even when explicitly requested. Other checks may still fail. This also explains the cost of running G11 on unrelated mutations at `tools/test_checks.py:205`.

**Fix.** Use separate names for the Boolean and the zone list. Require a specific missing-reference failure when enabled with no usable ground and test both flag states.

### M3 · Geometry comparison still misses changed pad corners

**Evidence and scenario.** `tools/make_fit_test.py:15–27` now sees drill, size, orientation, layer set and shape type. Changing J2.A6’s round-rectangle radius ratio from 0.25 to 0.46 left the comparison identical. A changed land can therefore leave an obsolete drawing approved.

**Fix.** Include corner radii, chamfers and drill shape, or compare canonical pad contours and drill geometry. The old drill-only failure is closed. All 58 retained pad records in this release matched independently.

### M4 · Aggregate capacitor checks allow wrong parts at the intended locations

**Evidence and scenario.** `tools/check_design.py:152–174` rejects my old 10 A fuse, 11% and 1.1% divider, 1 pF C2 and 1 pF C11 cases. But the two “1 µF” LDO_OUT caps can each be 0.9–22 µF. C11 = 22 µF passed. A substitution can change input charging behaviour while the checker continues to report the specified local 1 µF. The fuse rule likewise accepts a range around the 500 mA nominal in spec line 99.

**Fix.** Define approved substitutions explicitly. If a particular nominal is required, check each named part’s value and rail. If alternatives are allowed, label the limits as such. The committed C4/C11 are both 1 µF and F1 is 500 mA.

## Disposition of the nine earlier Astra findings

| A.2 ID | Confirmation at 4edafcb |
|---|---|
| I1 · VIN2 | **Copper and supply-side check closed.** C11 at (−2.05, 6.50), 270°, is 2.761 mm of copper from U4.6. Both U4 inputs and the 3 mm U3.1 limit are now checked. Ground limit conflict above. |
| I2 · LDO crossing | **Original crossing closed.** The locked stitches at (−0.44, 8.00) and (−0.44, 9.68) straddle the slot. The earlier (0.75, 7.50) → (0.75, 10.35) ground path fell from about 42 mm to 7.37 mm using the finer annular model. General crossing coverage is partial, see I2 above. |
| I3 · return loops | **Closed for the flagged paths.** Both U7 caps and the clamp now use the intended local stitches. G11 checks the ground legs. |
| I4 · length/skew | **Closed by explicit ruling.** Both planar orientations meet the declared limits and the asymmetric A7 bridge is documented. |
| I5 · widths | **Partial.** The old whole-segment shortcut is fixed to sampling accuracy. VBUS_F and the nearer VBUS path are checked. The other VBUS land escapes. The trunk-specific floor is still 0.40 mm against a 0.50 mm target. |
| M1 · USB local coverage | **Partial.** The new detour check improves coverage. Tail, width and transition negatives still escape. |
| M2 · values | **Original negatives closed.** Broader substitution limits remain as described above. |
| M3 · fit | **Original drill problem closed.** Comparison still falls short of full pad geometry. |
| M4 · test accounting | **Closed.** Counts are separate, and matching requires the tag plus its delimiter. A group match still cannot identify the exact failure within a group. |

## G11 validation and rulings

I exported filled polygons and actual pads, tracks and via geometry from the saved PCB, independently unioned the copper by layer, subtracted drill voids including the shell slots and allowed layer changes along plated walls. I ran a multi-source eight-neighbour Dijkstra search at **0.025 mm** with a shifted grid, 1.6 mm per change and starts/ends anywhere on the corresponding pads. These are geometric distances. The earlier A.2 centre-to-centre numbers have a different endpoint convention.

| GND path | Shipped G11 mm | Independent mm | Coded limit mm |
|---|---:|---:|---:|
| U7.2 → C7.2 / C8.2 | 7.43 / 7.30 | 7.39 / 7.29 | 10 |
| U6.2 → C9.2 / C10.2 | 3.05 / 4.75 | 2.91 / 4.59 | 10 |
| U4.1 → C6.2 / C11.2 | 0.60 / 10.53 | 0.58 / 10.45 | 12 |
| U3.2 → C3.2 / C4.2 | 2.79 / 5.12 | 2.66 / 4.96 | 12 |
| U1.13 → C2.2 / C1.2 | 2.21 / 4.19 | 2.13 / 4.09 | 10 / 15 |
| U2.3 → nearest grounded J2 land | 11.13 | 10.96 | 15 |

**Raster verdict.** Sound as a regression screen for this board. The vector geometry and the shipped raster both have six F.Cu ground components and one B.Cu component. I matched each raster component to its polygon. Switching from eight to four neighbours produced the same components. No false island bridge or break was apparent on this revision.

**Limits of the model.** `tools/gnd_paths.py:35–58,61–82,119–137` treats drilled lands as solid, models plated transitions with discs using the X drill dimension, and allows diagonal hops without examining the connecting segment. Two synthetic checks against the shipped raster demonstrated the boundary. Squares ending at (0.28, 0.28) and starting at (0.32, 0.32) connected by a 0.141 mm diagonal across empty space. A continuous 0.08 mm strip between sampling rows vanished. These are stress cases below the normal design dimensions. A later narrow slot could hide a detour or a thin connection could raise a false alarm. For close decisions, rerun at finer pitch with a shifted origin and validate suspect hops against polygons. Model slot walls if a shell tab becomes decisive.

**USB gaps.** I accept omitting a separate maximum-gap rule **conditionally**. Keep aggregate coverage, check every local detour including those abutting exclusions, and report the longest gap. A detour limit alone can allow a large opening with a short path around one end. The present LDO crossing has actual centreline voids of about 1.27 mm D+ and 0.99 mm D−. G11’s sampled endpoint distances are 1.62 and 1.21 mm, with return paths 6.91 and 6.02 mm. My corresponding paths were 7.03 and 6.00 mm. Both pass comfortably. The y = 3.55 crossing needs the guard in I2. Eligible GND coverage reads 92.76% / 94.54% in G1 and about 92.61% / 94.20% by direct polygon intersection. The module tails still lie inside the exclusions.

**Planar convention.** I accept it as a routing target. My independent D+ / D− lengths are 36.46 / 37.50 mm for A and 38.24 / 36.17 mm for B, skew 1.04 and 2.06 mm. Including nominal barrels gives 39.66 / 43.90 and 41.44 / 39.37 mm. Keep the orientation data in spec line 114. These numbers alone cannot certify waveform quality.

## Reproduction and DFM

- KiCad **10.0.6** gave **0 violations / 0 opens / 0 parity issues** at all severities, both as saved and after refill. ERC returned zero. Freshly exported netlist, `check_design`, `check_lib`, `check_board` and `make_fit_test.py --check` passed.
- The complete suite returned **35 netlist + 28 board + 1 fit-test** mutations caught. The fixture is the same Git blob as the A.1 PCB at `c65141d`. Direct failure counts for the six asserted groups were G1 14, G2 13, G3 104, G5 16, G9 5, G10 1.
- All **37 locked vias** match the generator by net and position. The C3.2–C4.2 ground tie is locked at 0.15 mm via (3.28, 4.65) and (4.08, 4.65), `tools/gen_pcb.py:173`. U4.7→U1.12 remains 38.15 mm planar with a 0.50 mm main trunk. The old long cross-board R10 feed is absent. The new right-side branch is about 19.1 mm at 0.40 mm.
- C11’s nearest other SMD land is R13.1 at 0.420 mm. Its nearest via drill edge is about 0.518 mm away. Board-wide minimum distinct SMD gap is 0.230 mm, giving a nominal **0.130 mm mask dam** at 0.05 mm expansion per side. Minimum drill edge to SMD copper is 0.285 mm. Minimum via drill edge to visible silk is about 0.315 mm at the new clamp stitch. J1.12–F1.1 still clears the 1.0 mm rule narrowly at about 1.008 mm.
- The rendered fit sheet is black on white. PDF vectors measure 28.0 × 41.5 mm with a 50.0 mm black scale bar. `tools/route.sh:35` explicitly exports black and white.
- **Gerber release gate remains.** The board setting alone still does not enforce CLI subtraction. My scratch KiCad exports had no clear-polarity mask pass on either silk by default and one per side with `--subtract-soldermask`. If an operator relies on the saved setting, an unclipped legend can reach CAM. Require that option in the production export and check the resulting silk layers. The snapshot contains no production export proving this step. I found no present silk-over-via violation.

## Declined to judge

Actual matte-black mask retention, assembly yield, USB timing or ESD immunity, scope behaviour during G6 handoff, and physical panel fit need fabrication or bench evidence. I did not infer the unavailable progress-log dispositions, rerun the remote autorouter or change the project design.
