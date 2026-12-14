# CT62 Slot Shuttle · Rev A fabrication review · Astra

**Hold the PCBWay upload as a released assembly package.** Resolve the RESET/BOOT part selection and J2 slot allowance first. Issue explicit shell-soldering and J1 instructions with the corrected package. I would retain the routing. I found no reason to change the outline or abandon matte black if CAM confirms the dams.

Reviewed 2026-12-13 from a `git archive` of `17f3f9d92757a88b21da7fa170bc4ea844cdb494` on `ct62-slot-shuttle-plan`. Compared with `4edafcb` including `0a045dc` and the Astra and Ergo A.2 confirmation reviews. The production PCB is unchanged across this range. All experiments used scratch copies. No upload or order.

Paths below use `tools/` under `hardware/`. Package files are in `hardware/fab/revA/`. Gerber and drill names omit `gerbers/ct62-slot-shuttle-`. Coordinates are absolute mm, top view, Y up, USB at the top. Only the checker discussion uses the generator's relative XY (KiCad XY minus 100, Y down).

## Critical

None demonstrated. The issues below warrant action before release, but the files do not establish a guaranteed electrical short or an impossible assembly.

## Important

### I1 · Both switch choices have the wrong termination option and an unqualified contact load

**Evidence.** `bom.csv:13–14` and `tools/export_fab.py:27–30` specify KMR221GLFS or KMR211GLFS. Both are **G**, with a fifth ground terminal. `F_Cu.gtl:190–197,261–268` and `F_Paste.gtp:80–83,116–119` each show just four lands per switch, on a 4.10 × 1.60 mm pattern. The four corners cover the two switch contacts. There is no land or paste for terminal 5. See the [C&K layout showing the fifth land, p. 2](https://download.mikroe.com/documents/datasheets/kmr2.pdf#page=2) and [Littelfuse KMR2 specifications and ordering table, pp. 1, 3–4](https://www.littelfuse.com/assetdocs/littelfuse-c-k-tactile-kmr2-series-datasheet?assetguid=f782bfc7-b600-4ab5-8c8d-a2a094a642e3).

The standard variants specify 1 mA minimum. R1 and R3 each supply only 3.3 V / 10 kΩ = **0.33 mA** with the button held (`tools/gen_sch.py:109–111,117–118`). C5 can give RESET an initial discharge pulse. BOOT has no equivalent specified wetting pulse. The 211 alternate also changes nominal force from 2.0 to 1.2 N.

**Failure scenario.** The assembler gets a spare metal terminal over mask and either raises a parts query or leaves the tab unsoldered. Even if the four contacts solder correctly, a low-current closure can become unreliable and prevent manual boot entry. The file evidence does not prove a short or that every press will fail.

**Fix.** Quote the four-terminal, low-current **KMR221NG ULC LFS, Y78B22124FP** first. It preserves 2 N and the ULC rating covers this load. Verify availability, mechanical drawing and stencil before approving it. For 1.2 N the corresponding option is Y78B21124FP. Update the MPN, distributor code and alternate together. Simply changing G to NG resolves only the extra terminal. If retaining G, provide the fifth grounded land and qualify the load separately.

### I2 · J2's two front shell slots are 0.20 mm shorter than the specified part's recommended cutouts

**Evidence.** `bom.csv:6` identifies [C165948](https://www.lcsc.com/product-detail/C165948.html). I checked the [HRO TYPE-C-31-M-12 drawing linked to that part, 2020-12-08](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf) and [a second copy, p. 2](https://www.hestore.hu/prod_getfile.php?id=21618#page=2). The component-side pattern specifies **0.60 × 1.40** front slots and **0.60 × 1.70** rear slots, with ±0.05 layout tolerance. `PTH.drl:12,98–106` uses a Ø0.60 cutter and only 0.60 travel at (95.68, −89.64) and (104.32, −89.64), giving **0.60 × 1.20**. The 1.10 travel at Y = −93.82 gives the correct 1.70 rear length. This is a board-to-drawing difference. The drills reproduce the board correctly.

The peg pitch is 5.78 as drawn, holes Ø0.65 versus Ø0.60 recommended. Shell X pitch is 8.64 versus 8.65. Outer GND and VBUS land spans are 6.50 and 4.90 versus 6.40 and 4.80. Each outer land shifts 0.05 outward. `tools/gen_lib.py:119–123` narrows the stock contact widths from 0.30/0.60 to 0.27/0.56. The data pin order and 0.50 pitch agree.

**Failure scenario.** With both pegs and rear tabs locating the part, a front tab at the tolerance limit can bind in a finished plated slot. A tilted connector can lift the fine contacts during reflow. Nominal tabs may still fit. The shorter opening is outside the drawing allowance.

**Fix.** Match the front cutouts to the supplier drawing and preserve the required annular ring by enlarging the outer lands as needed, or obtain a documented tolerance acceptance for the exact lot and finished slots. Check outer contact overlap and actual seating on a sample. Preserve the mask budget when deciding on pad widths. Regenerate the fit test, drills, plots and checks after any change.

### I3 · The shell process and DNP drawing leave conflicting instructions

**Evidence.** `quote.md:11,18` and `bom.csv:6` offer pin-in-paste or hand assembly. `F_Paste.gtp:137–156` prints J2 contacts only. The four G85 positions above have **no stencil deposit**. In `assembly-top.pdf` p. 1 the single J1 DNP cross spans from J9 to J11, intersects U2 and runs through U4 and F1. The mirrored bottom drawing says “HEADERS GO ON THIS SIDE” without a clear factory DNP instruction. See `tools/export_fab.py:82–85` and `tools/gen_lib.py:30–41`.

**Failure scenario.** A reflow-only quote leaves the connector held by signal joints with unsoldered anchors. A manual operator could read the X as a DNP mark on U2, or fit the headers before shipment.

**Fix.** Specify top SMT plus **hand-solder and inspect all four plated J2 tabs** for this stencil. Require a separately approved stencil/process for pin-in-paste. Mark the two J1 rows individually on both drawings. State “J1 DNP. Supply two loose 1×7, 2.54 mm strips, 15.50 mm row spacing. JP1 and JP2 open, no paste.” A standard double-row 2×7 header will not fit. Keep the 38 fitted refs including U2.

### I4 · The release check can approve a broken upload, wrong part or reversed module

**Evidence.** The seven supplied negatives worked. I then applied each of the following changes separately to fresh package copies and called `check_fab.check` with the archived board. **All ten returned an empty failure list.** These are checker escapes. The committed package itself passed my independent comparisons below.

| Scratch changes that passed | Cause and failure scenario | Fix |
|---|---|---|
| Replace ZIP with three invalid bytes, remove loose NPTH, or delete all four loose G85 lines | `tools/check_fab.py:56–59` counts ZIPs and looks for a PTH filename. Bad upload or absent J2 holes can reach CAM. | Check CRC, unique expected members, exact bytes against loose files and both drill classes against board hole/slot geometry. |
| Reduce F.Paste to M02 or F.Mask to format header plus M02 | `:40–55` checks filenames and inspects only regions found. An empty stencil or wholly covered pads can pass. | Compare regenerated layers after timestamp normalization. Check paste coverage/exclusions, union mask polygons, require expected openings, whitelist exact shared groups and measure webs. Compare actual silk clearance polygons with masks. |
| Change U1 from 90° to 270°, duplicate its row, or remove the top assembly PDF | `:80–96` ignores rotation, collapses duplicate keys and accepts either PDF alone. A reversed module or missing assembly reference can escape. | Require one row per ref, finite coordinates and angles, rotation modulo 360 against the footprint, and both named readable drawings. |
| Change R12 MPN from 1803 to 1003 leaving the description intact, or change its tolerance text to 11% | `:67–75` accepts any nonempty MPN and a substring. The wrong 100 kΩ part changes PR1 from 0.357 to 0.500 of panel voltage, moving handoff. | Compare manufacturer, MPN, package, supplier ID and alternate against approved value/footprint records per ref. Use a whole tolerance token. Add independent critical-part assertions so a bad source table cannot certify itself. |

Require each negative to trip its intended diagnostic. `tools/check_fab.py:101–104` currently accepts any failure. When testing individual CAM defects, update the ZIP to match as well, so archive mismatch alone cannot satisfy the test.

## Minor

### M1 · The 1 mm USB exception is actually a sample count

**Evidence.** I accept the design spec line 114 ruling for a short tail at the pair's own layer change, outside the exclusions, with a nearby return. Keep grading through-gaps by the actual detour. `tools/check_board.py:335–369` samples each segment with `max(1, int(L / 0.2))` and reports `0.2 × count`. It grants the same exception at a pad. The spec restricts it to the pair's layer change.

On the shipped board I intersected D+ centrelines with opposite-layer ground polygons and subtracted the circular exclusions. The exposed tails measure **0.513 mm** on F.Cu from (−0.05, 2.050) around the bend to (0.113, 2.40), and **0.197 mm** on B.Cu at X = 0.75, Y = 3.704–3.901. Both are correctly below 1 mm. G11 prints 0.6 and 0.2 for each orientation. The longer two-sided LDO crossing has ground on both sides and belongs to the detour rule.

**Failure scenario.** Splitting just Y = 2.00–2.40 of the vertical F.Cu segment at X = −0.05 into eight 0.05 mm segments changed the first result from a 0.6 mm note to a **1.8 mm failure** in both orientations with identical copper. Longer steps can undercount instead.

**Fix.** Accumulate clipped path length, or at least weight by actual interval length with boundary refinement. Verify the endpoint is a USB via changing layers. Test split/merged equivalents, 0.99 and 1.01 mm, and a pad-only ending.

### M2 · Local USB width and tail checks are still partial

**Evidence and failure scenario.** I repeated the earlier negative on a refilled copy. Setting the 15.55 mm D+ segment at X = 0.75 to 0.15 mm and moving its U1 endpoint to (8.89, 17.74) still passed `run(gnd=True)`. A reroute can spread the endpoints to 1.66 mm while the aggregate proximity score stays green. `tools/gen_pcb.py:58–59` and `tools/check_board.py:224–252`. Deleting the GND stitch at (−0.75, 2.00) now **fails** the D− detour check in both orientations.

**Fix.** Assert allowed USB widths and local end spacing independently. Check traversal of the clamp lands on opposite sides if that remains a release requirement. The current routed traces traverse the lands. Likewise `tools/check_board.py:24,267` still enforces 0.40 mm on the mux trunk where spec line 104 describes 0.50 mm. Align the floor with the target or document the accepted production margin.

### M3 · Job metadata disagrees with the order instructions

**Evidence and failure scenario.** `ct62-slot-shuttle-job.gbrjob:10–23` reports `rev?`, 28.1 × 41.6 and finish `None`. `quote.md:15–17` requests 28.0 × 41.5 and ENIG. The extra 0.10 is consistent with the outline stroke extent. A prefilled quote or CAM operator could use the wrong size or finish.

**Fix.** Make the job metadata agree, or leave this optional file out of the upload and adjust the manifest. Link the Rev A package to the A.2 board revision. Require CAM confirmation of **28.0 × 41.5, FR-4, 1.6 mm, two layers, 1 oz, ENIG, matte black, white silk**. Keep the existing contour.

### M4 · The estimate counts one extra resistor

`quote.md:25–31` counts 16 resistors and 27 passives. `bom.csv:8–12` totals 9 + 2 + 1 + 1 + 2 = **15** resistors. A kit or cost roll-up would count 38 placements before U1. Use 26 passives and 37 placements excluding U1, 38 including it. Derive counts from the CSV. The approximate dollar total can still round to $3.30.

## Independent file checks

### Reproduction and CAM

- KiCad 10.0.6 ERC clean. Refilled DRC with all severities and schematic parity **0 violations / 0 unconnected / 0 parity issues**. Project ignores remain in effect, including the footprint type versus pad type check. `check_design`, `check_lib`, `check_board` and `check_fab --selftest` passed. Reproduced **7 fab** and **38 netlist + 31 board + 2 fit-test** negatives and all six A.1 fixture groups. SWIG cleanup warnings appeared after successful checks.
- Fresh export to a separate directory reproduced BOM and CPL byte for byte. Gerber, job and drill content matched after removing generation timestamps. ZIP CRCs passed. All 12 members matched their loose copies byte for byte. Nine layers cover both sides of copper, mask, paste and silk plus the profile. Drill maps stay outside the ZIP.
- Gerbers are absolute metric 4.6 with a common origin. `Edge_Cuts.gm1:14,18–25` gives one closed 0.10 mm stroke with centreline X = 86…114 and Y = −129…−87.5. Both Excellons use metric absolute decimal coordinates. `PTH.drl:9–106` contains 64 Ø0.30 vias, 14 Ø1.00 J1 holes and four plated slots. `NPTH.drl:10,15–16` contains just two Ø0.65 J2 pegs at (97.11, −93.29) and (102.89, −93.29). All board drill centres matched to within 0.001 mm.
- Copper flash centres and multiplicities matched the board, 223 front and 82 rear. Front paste has 134 flashes at 130 distinct sites because J2 stacks four pairs. Rear paste is empty. No J1, JP1 or JP2 paste. Neither jumper is a placement.
- Both silks contain `%LPC*%`. Their subtraction polygons matched their respective mask unions with zero symmetric-difference area. I found 155 front and 20 rear openings, no missing pad centres. Only JP1, JP2 and J2 A1/B12, A12/B1, A4/B9, A9/B4 share openings. No rear sharing.
- Minimum plotted web is **0.130 mm** at both J2 and U4, e.g. J2.A5–B7 and U4.1–2. Rear minimum is 0.508 mm. [PCBWay's mask bridge rule](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html) specifies **pad spacing** of 0.22 mm for matte black at 1 oz. The 0.23 mm pad gap leaves 0.01 mm margin against that rule. The mask expands by 0.05 mm per edge. Accept the quote's CAM confirmation and green fallback. Require approval before ganging fine-pitch openings.

### Placement and orientation

All 38 fitted references occur exactly once in each list after expanding the 18 BOM rows. Top side, absolute XY and angles modulo 360 match the board. J1 and both jumpers are correctly omitted. R8 and U5 are unused reference numbers. Use these top-view landmarks for the placement proof.

| Ref and CPL line | X, Y, angle | Gerber landmark |
|---|---|---|
| U1, 34 | 100, −119.40, 90° | `F_Cu.gtl:484–486` pin 1 at (91.11, −125.75), lower left on the bevel, 2.4 GHz antenna. Pin 11 upper left, 12 VDD lower right, 22 LoRa upper right. Matches [Heltec's pin map](https://resource.heltec.cn/download/HT-CT62/HT-CT62_Reference_Design.pdf). |
| U4, 37 | 96.45, −104.20, 0° | `F_Cu.gtl:442–444` pin 1 GND at (95.71, −103.45), upper left. DRL-8, 0.50 pitch. |
| U2, 35 | 100.60, −99.50, 90° | `F_Cu.gtl:473–475` pin 1 D+ at (99.95, −100.3875), lower left, single GND pin above. |
| J2, 14 | 100, −90.69, 180° | `F_Cu.gtl:304–363` A1 on the right at (103.25, −94.735). Mouth toward +Y beyond the short edge. Check registration against both pegs and all slots. |

[PCBWay's centroid guide](https://www.pcbway.com/helpcenter/design_instruction/How_to_create_a_Centroid_File_from_Eagle__Altium_Sprint_Layout_and_ORCAD_.html) describes lower-left origin and top-view 0–360° angles. `quote.md:10` correctly declares this export's common absolute origin. Give CAM the transform **(X − 86, Y + 129)** to lower-left and normalize −90° to 270° for C11, R5, R6 and R13. Avoid an unexplained shift of the CPL alone. Require the assembler's placement overlay against the landmarks above. Matching KiCad angles cannot establish feeder-library zero.

### BOM and sourcing

All 15 distinct LCSC codes resolved to the listed primary MPNs. The public product pages returned zero for [C72443](https://www.lcsc.com/product-detail/C72443.html) and [C1855726](https://www.lcsc.com/product-detail/C1855726.html) and positive inventory above a 50-board build for the other 13 codes at review time. Requote for 5 and 50 with attrition, especially the revised switches. [DigiKey primary clamp](https://www.digikey.com/en/products/detail/texas-instruments/TPD2E2U06DCKR/11502208) and [Q1 alternate](https://www.digikey.com/en/products/detail/texas-instruments/TPD2E2U06QDCKRQ1/6026260) are sourcing leads. None of these checks reserves inventory.

| `bom.csv` | Assessment |
|---|---|
| 2–4 | Samsung [CL31A226KPHNNNE](https://www.lcsc.com/product-detail/C5672.html) 22 µF 10 V X5R 1206, [CL05B104KO5NNNC](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/609/CL05B104KO5NNNC.pdf) 100 nF 16 V X7R and [CL05A105KO5NNNC](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL05A105KO5NNNC.pdf) 1 µF 16 V X5R, both 0402. Nominals and voltage ratings fit, including C3 at USB 5 V. |
| 5–7 | [MF-NSMF050-2](https://www.digikey.com/en/products/detail/bourns-inc/MF-NSMF050-2/662808) 1206, 13.2 V, 500 mA hold, 1 A trip. Treat as a thermal PTC, with no precise 500 mA cutoff. J2 see I2. [2N7002,215](https://assets.nexperia.com/documents/data-sheet/2N7002.pdf) SOT-23 gate/source/drain 1/2/3 matches Q1/Q2. |
| 8–12 | UNI-ROYAL 0402 1% [1002](https://www.lcsc.com/product-detail/C25744.html) 10 kΩ, [5101](https://www.lcsc.com/product-detail/C25905.html) 5.1 kΩ CC, [1803](https://www.lcsc.com/product-detail/C25760.html) 180 kΩ R12 high side, [1003](https://www.lcsc.com/product-detail/C25741.html) 100 kΩ R13 low side and R14/R15. Divider matches `tools/gen_sch.py:66–67`. |
| 13–15 | SW1/2 see I1. U1 buy-for-me or consignment is explicit. Keep the [Heltec 902–928 MHz selection](https://heltec.org/project/ht-ct62/) on the purchase line. HF alone is ambiguous. Agree sourcing route and spares before kitting. |
| 16 | [TPD2E2U06DCKR](https://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf#page=3) and [TPD2E2U06QDCKRQ1](https://www.ti.com/lit/ds/symlink/tpd2e2u06-q1.pdf#page=3) both provide DCK SC-70-3, pins 1/2 I/O and 3 GND. Accept this exact alternate. Do not substitute a different package suffix. |
| 17–19 | [AP2112K-3.3TRG1](https://jlcpcb.com/partdetail/DiodesIncorporated-AP2112K_33TRG1/C51118) 3.3 V 600 mA SOT-25, [TPS2116DRLR](https://www.ti.com/lit/ds/symlink/tps2116.pdf) DRL SOT-583-8 and [SN74LVC1T45DCKR](https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf) SC-70-6 agree with circuit and package selections. |

## A.2 confirmation follow-up

| Earlier finding | Status at `17f3f9d` |
|---|---|
| Astra I1 | Closed. `2026-12-13-ct62-slot-shuttle-design.md:104` now states the 10/12/15 mm classes. C11 at 10.5 mm fits the 12 mm category. |
| Astra I2 / Ergo M2 | C3_RX crossing closed. `tools/test_checks.py:129,171` now drops the (−0.44, 5.40) stitch and G11 catches it. Transition exception only partly implemented, see M1. |
| Astra I3 | Closed. `tools/check_board.py:275–290` groups coincident contacts and evaluates each distinct VBUS land. Both 0.15 and 0.25 mm far-bridge negatives were caught at `tools/test_checks.py:172–173`. |
| Astra M1 | Partial. Transition stitch removal now caught. Width and endpoint changes still pass, see M2. |
| Astra M2 / M3 | Closed for the reported cases. `tools/check_board.py:307–308` separates the flag from pours. `tools/test_checks.py:219–233` tests the flag, absent pour and altered J2 corner. Fit geometry includes drill shape and corner/chamfer data. |
| Astra M4 | Original substitutions closed. `tools/check_design.py:153,175–177` checks 500 mA and C4/C11 individually within 0.9–1.1 µF. The 750 mA, 4.7 µF and 22 µF negatives were caught. BOM substitution coverage remains separate, see I4. |
| Ergo M1 | Closed on this export. `tools/export_fab.py:47–48` requests subtraction and both actual plots contain the full clearance geometry. A polarity token alone remains weak regression evidence. |

Independent planar D+/D− lengths were 36.460/37.497 mm for A and 38.238/36.174 mm for B. Both meet the declared 40 mm and 3 mm skew limits. No change to the earlier routing disposition.

## Declined to judge

- PCBWay's final CAM compensation, finished-slot tolerances, stencil process and feeder zero without their proof and the selected lot.
- Actual connector seating, case clearance, panel fit, switch reliability, effective biased capacitance, handoff transients, USB signal integrity and RF performance without samples or measurements.
- Guaranteed supply, substitution approval, landed price or the $20 target before a firm quote. No inference of approval to order.
