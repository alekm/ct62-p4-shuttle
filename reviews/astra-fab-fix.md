# CT62 Slot Shuttle · Rev A fabrication fix confirmation · Astra

**J2 accepted.** The connector land pattern, routes, board and actual upload ZIP agree with the 2020 drawing, allowing for the two intentional width reductions and rounded SMD corners. **I2 is closed.** Keep the J2-specific clearance rule. No J2 reroute or drill change requested.

**Hold the assembly release.** Resolve the low-current switch selection and remove the contradictory shell-soldering instruction. The checker gaps could let a future export pass with incorrect manufacturing data. I independently verified the present CAM files.

Reviewed a `git archive` of `b7702c76e26b098d909fc16bdd02d6b8b69cd4cd` on `ct62-slot-shuttle-plan` against `17f3f9d` and `reviews/astra-fab.md`. Tests used disposable copies. Paths below are under `hardware/`, with package names relative to `fab/revA/` and plot names shortened by removing `gerbers/ct62-slot-shuttle-`. Dimensions in mm. CAM coordinates are absolute, Y up.

## J2 confirmation · I2 closed

I used the [HRO TYPE-C-31-M-12 drawing for LCSC C165948](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf), dated 2020-12-08, component side ([second copy, p. 2](https://www.hestore.hu/prod_getfile.php?id=21618#page=2)). To avoid reversing the two pairs of slots, I use **contact-side** for the long pair and **board-edge** for the short pair. The latter are the ones called “front” in my original review.

| Feature | Drawing reconstruction and measured result |
|---|---|
| Datum | `ct62-slot-shuttle.kicad_pcb:6906–6912` and `cpl.csv:17` put J2 at (100, −90.69), 180°, opening toward +Y. Peg centreline Y = −93.29 is 5.79 from the edge Y = −87.50. |
| Contacts | The 1.64 and 0.50 offsets from the peg line give 1.14 length and 1.07 centre offset. Local Y = −3.67, CAM Y = −94.36. Eight signal centres at ±0.25, ±0.75, ±1.25, ±1.75. VBUS ±2.40, GND ±3.20. Widths 0.27 / 0.56 versus drawing 0.30 / 0.60. Copper and paste agree. |
| Pegs | `NPTH.drl:10–16` has two Ø0.60 holes at X = 97.11 / 102.89, pitch 5.78. No plated peg holes. |
| Contact-side tabs | X = 95.675 / 104.325, Y = −93.79. Local Y = −3.10. Both layers 0.90 × 2.00. Ø0.60 G85 travel 1.10 gives **0.60 × 1.70**. |
| Board-edge tabs | Same X, Y = −89.61. Local Y = +1.08. Both layers 0.90 × 1.70. Ø0.60 G85 travel 0.80 gives **0.60 × 1.40**. Row spacing 4.18, transverse pitch 8.65, nominal ring 0.15 throughout. |

**Traceability.** `tools/gen_lib.py:60–76,79–95,138–141` regenerated `lib/shuttle.pretty/USB_C_HRO_TYPE-C-31-M-12_Narrow.kicad_mod` byte for byte. I inverse-transformed the board placement and matched all 22 pad records to the library, including shape, size, corner ratio, layers, drill shape and size. See `F_Cu.gtl:87–96,518–577`, `B_Cu.gbl:15–18,48–54`, `F_Paste.gtp:45–46,235–255` and `PTH.drl:12,98–106`.

**Routes.** `tools/gen_pcb.py:56–65,126–128,136–137,142` and `F_Cu.gtl:845–846,887–888,903–904,998–999,1267,1364–1400,1454–1459,1492` agree. A6/B6 go to D+, A7/B7 to D−, A5/B5 to CC1/CC2. A8/B8 are open. The VBUS feeds follow the new ±2.40 centres at 0.40 width. The 0.35 ground links reach the long plated tabs. All four tabs connect to ground. The locked track ends remain at Y = −94.730/−94.735, inside the new pads by 0.200/0.195 at the exit edge. Their offset from centre causes no open or stub outside the land.

**Clearance.** `ct62-slot-shuttle.kicad_dru:8–12` requires a J2 mechanical NPTH and a second member of J2. Removing the rule or raising it to 0.23 each produced exactly four errors, A1/B12 and A12/B1, at **0.2222**. The gap follows from the actual rounded land, `hypot(0.31 − 0.14, 0.50 + 0.14) − 0.14 − 0.30`. HRO specifies the geometry. The 0.2222 result depends on this implementation. Ground fill stays about 0.2505 from the holes on both layers. I accept the local 0.20 floor given [PCBWay’s NPTH spacing guidance](https://www.pcbway.com/helpcenter/Engineering_Questions/the_spacing_from_hole_to_trace.html) and [plated-slot capabilities](https://www.pcbway.com/capabilities.html). Preserve the separate via-to-SMD rule.

**Mask.** Minimum signal-to-signal web remains 0.130, with 0.230 pad spacing. The narrowest front web overall is now **0.1268** between each peg opening and the adjacent GND opening. This distinction matters for CAM. Only JP1, JP2 and the four stacked J2 same-net pairs share openings. Both silks' clear polygons match their respective mask unions. Keep the matte-black confirmation in `quote.md:17,23` and ask CAM to preserve the peg webs too. [PCBWay's matte-black criterion](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html) addresses IC pad spacing.

## Critical

None established.

## Important

### I1 · Partial — four-terminal choice fixed, contact current still unqualified

`bom.csv:13–14`, `quote.md:26` and `tools/export_fab.py:27–30` now select KMR221NGLFS or KMR211NGLFS. Both fit the four-contact pattern. Both standard versions still specify a 1 mA minimum. The 10 kΩ pull-ups provide 0.33 mA (`tools/gen_sch.py:109–111,117–118`). BOOT could become intermittent at low current. The [KMR2 data sheet, pp. 1 and 4](https://www.littelfuse.com/assetdocs/littelfuse-c-k-tactile-kmr2-series-datasheet?assetguid=f782bfc7-b600-4ab5-8c8d-a2a094a642e3) lists the four-terminal 2 N ULC part as **Y78B22124FP**. `tools/check_fab.py:16,152–154` rejected both that code and `KMR221NGULCLFS` in scratch BOMs despite the quote's preference.

**Fix.** Request and qualify Y78B22124FP, or get explicit low-load acceptance for the supplied part. Update the supplier code and checker allowlist together. Retain a negative for ground-tab parts. The 1.2 N ULC option Y78B21124FP changes button feel.

### I3 · Partial — quote and top drawing fixed, assembler still receives two processes

`quote.md:18–23` now requires hand-soldering and inspecting all four tabs, two loose 1×7 strips and open jumpers. The X through U2 is gone from `assembly-top.pdf`. However, `bom.csv:6` still authorizes pin-in-paste through `tools/export_fab.py:19–20`. There is no shell paste. A shop quoting from the BOM could leave the anchors dry. `assembly-bottom.pdf` p. 1 also retains “HEADERS GO ON THIS SIDE” without a factory DNP callout.

**Fix.** Put “Hand-solder and inspect all four plated shell tabs after SMT” in the generated J2 line. Add a drawing-only J1 DNP / ship loose note keyed to J9 and J11. Keep the buyer-facing silk.

### I4 · Partial — drill centres are checked, but the old short slot still passes

I repeated the earlier negatives, rebuilding the ZIP after every loose CAM mutation. The invalid ZIP, absent NPTH, missing slots, reversed or duplicate U1, missing top PDF, wrong R12 MPN and 11% text were caught. A format-only mask still passed. The old bare M02 paste file now raises a parser exception. A paste file with a valid format header and no deposits still passes.

**Most relevant regression.** At `PTH.drl:99` I changed the Y endpoints −90.01 / −89.21 to −89.91 / −89.31. That recreates the **1.20** slot with the correct midpoint. The checker passed it. It also passed Ø0.65 pegs, deletion of the A6 paste flash, an added shell paste flash and a NaN J2 rotation, independently. A consistent ZIP can carry a connector that binds or lacks a solder deposit.

**Fix.** `tools/check_fab.py:47–55,108–122` should compare tool diameter, oriented G85 endpoints and plating one-to-one against the board. At `:88–107` require expected paste and mask geometry, including shell exclusions. At `:176–181` reject nonfinite numbers. Add re-zipped negatives for these cases. The committed files passed independent geometry checks.

## Minor

- **M1 open.** Splitting the same vertical D+ copper at generator X = −0.05, Y = 2.00–2.40 into eight segments again changed a 0.6 note to a 1.8 failure. `tools/check_board.py:338,365–369` can block unchanged copper. Accumulate actual clipped length and restrict the exception to the pair's own layer change.
- **M2 partial.** Narrowing the D+ run at X = 0.75 to 0.15 and moving its endpoint to (8.89, 17.74) still passed after refill. Removing the (−0.75, 2.00) stitch failed G11 as desired. `tools/check_board.py:224–252` still needs width and local spacing checks to catch asymmetric reroutes. The trunk floor at `:24,267` remains 0.40 against the stated 0.50 target.
- **M3 and M4 closed.** The contradictory job file is absent from the ZIP and loose plots. `quote.md:7,9–10,32–38` now counts 15 resistors, 26 passives and 38 placements. The 41 CPL rows include three separate fiducials. References, XY, side and angles agree.
- **New · stale length baseline.** `2026-12-13-ct62-slot-shuttle-design.md:114` still quotes the earlier via-inclusive numbers. The D− vertex at Y = −95.40 now lies outside the shorter land, so `tools/check_board.py:78–84` counts another 0.670 of existing track (`F_Cu.gtl:1364–1367,1376–1378`). Independent planar D+/D− totals agree with the checker at **36.460/38.167** for A and **38.238/36.844** for B. Both pass 40/3. Update the 1.6-per-transition estimates to **39.66/44.57** and **41.44/40.04**. Otherwise a later reviewer could mistake a graph endpoint change for a physical reroute.
- **New · stale drawing link.** `ct62-slot-shuttle.kicad_pcb:6910` and the library description retain the 2018 URL alongside the 2020 note. A future maintainer could restore the old slots using that link. Replace the inherited reference in `tools/gen_lib.py:74–76` for J2 only.

## Verification and limits

KiCad 10.0.6 refilled DRC with schematic parity **0/0/0**. Library, design, board and fit checks passed. All 20 supplied fab negatives and 38 netlist + 31 board + 2 fit negatives were caught. A.1 triggered six groups. SWIG printed cleanup warnings after passing. All 11 ZIP members passed CRC and matched the loose outputs. Re-export matched after timestamp normalization, with byte-identical BOM/CPL.

## Declined to judge

- Actual connector seating, case fit, finished-slot tolerance and switch life without samples.
- Part availability and PCBWay's final CAM and assembly decisions without supplier confirmation. No upload or order.
