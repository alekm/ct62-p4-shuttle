# CT62 Slot Shuttle — Rev A fabrication package review (Ergo)

**Reviewed:** commit `17f3f9d` on `ct62-slot-shuttle-plan`, from an immutable `git archive`
snapshot, not the live folder. Compared with `4edafcb`. No project files were edited.

**Verdict: hold the PCBWay upload.** No Critical finding, but three Important assembly-data
problems need resolution first: J2's land pattern is not the current HRO pattern, the KMR2 MPN
has a ground terminal that the four-pad footprint cannot accept, and the CPL omits the fiducials.
The Gerber set itself is complete and internally consistent, the drill split is correct, both
silkscreens are mask-subtracted, and the 0.13 mm minimum mask dam is real.

## Claims independently reproduced

| Claim | Result |
|---|---|
| `check_fab.py --selftest` | **ALL PASS, 7 fab mutations caught** |
| `test_checks.py` | **ALL PASS: 38 netlist + 31 board + 2 fit-test mutations; A.1 flagged on 6 groups** |
| `check_board.py`, `make_fit_test.py --check` | **ALL PASS / fit test matches** |
| KiCad DRC, all severities + parity | **0 violations / 0 unconnected / 0 parity** |
| Both silkscreen Gerbers contain `%LPC*%` | **Confirmed** |
| Shared mask openings | **Only JP1, JP2, and J2's four stacked same-net contact pairs** |
| Minimum mask dam | **0.130 mm**, between U4.3/U4.4; J2's adjacent signal openings also 0.130 mm |

The zip contains exactly the nine Gerbers, PTH and NPTH drill files, and the job file; every zip
member is byte-identical to the unzipped `gerbers/` copy.

### Gerber, drill, and outline checks

- All nine Gerbers are `FSLAX46Y46` / `MOMM`, with `TF.SameCoordinates,Original`. CPL coordinates
  use the same absolute origin and Y-up convention: e.g. U1 `(100.0000,-119.4000)`, J2
  `(100.0000,-90.6900)`. All 38 placed parts are on Top; there are no bottom-side rotations to mirror.
- Edge.Cuts is a 28.0 x 41.5 mm centreline rectangle from `(86,-87.5)` to `(114,-129)`. The job
  file's 28.1 x 41.6 mm is the 0.1 mm profile stroke included in the bounding box, not a different
  board. The quote's 28.0 x 41.5 mm is the correct routed size.
- PTH: 64 x 0.30 mm vias, 14 x 1.00 mm J1 holes, and four J2 shell slots. NPTH: two J2 pegs.
  J1's holes are correctly present in the bare-board drill even though J1 is not assembled.
- F.Paste has 134 flashes and no JP1/JP2 apertures. B.Paste is correctly empty.
- U1 pin 1 is at board `(91.11,125.75)` with the stock footprint's pin-1 triangle; CPL rotation is
  90°. U4 pin 1 is `(95.71,103.45)` at rotation 0°. J2 is rotation 180° with its mouth toward the
  board edge. The CPL values match the board for every part. This does not remove the need to check
  PCBWay's placement preview, but I found no actual rotation/mirroring error in `cpl.csv`.

## Important

### I1 — J2's custom footprint is the older KiCad HRO land pattern, not the current drawing's pattern

**Evidence.** `hardware/lib/shuttle.pretty/USB_C_HRO_TYPE-C-31-M-12_Narrow.kicad_mod` keeps the
old KiCad pad centres and lengths, with only the widths reduced for mask dams:

| Feature | In this package | Current HRO drawing-derived pattern |
|---|---|---|
| Signal pads | 0.27 x **1.45 mm** at local y = -4.045 | 0.30 x **1.14 mm** at y = -3.67 |
| Wide VBUS/GND pads | 0.56 x **1.45 mm** at x = ±3.25/±2.45 | 0.60 x **1.14 mm** at x = ±3.20/±2.40 |
| Locating pegs | **0.65 mm** NPTH | **0.60 mm** NPTH |
| Front shell | 1.0 x 2.1 copper, 0.6 x 1.7 drill | 0.9 x 2.0 copper, 0.6 x 1.7 drill |
| Rear shell | 1.0 x 1.6 copper, **0.6 x 1.2 drill** | 0.9 x 1.7 copper, **0.6 x 1.4 drill** |

The current LCSC-hosted HRO drawing is [C165948's drawing](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948)
(redirected from the [LCSC product page](https://www.lcsc.com/product-detail/USB-Connectors_Korean-Hroparts-Elec-TYPE-C-31-M-12_C165948.html)).
Its 0.60 mm holes, 0.90 mm shell widths, 5.78 mm hole spacing, 6.40/8.65 mm shell dimensions are
visible in the drawing. A current KiCad transcription of that drawing gives the 1.14 mm pad length
and the centres above: [Adom's `type-c-31-m-12.kicad_mod`](https://wiki.adom.inc/adom/type-c-31-m-12/files/type-c-31-m-12.kicad_mod)
and its [changelog](https://wiki.adom.inc/adom/type-c-31-m-12), which explicitly identifies the
1.45 mm / 0.65 mm geometry as the older KiCad pattern.

On the board, J2 is at `(100.00,90.69)`, rotation 180°. Its A6 pad spans board y = 94.01–95.46 mm;
the drawing-derived pad would span 93.79–94.93 mm. The rear shell slots are at x = 95.68/104.32,
y = 89.64 mm, with 0.6 x 1.2 mm drills.

**Failure scenario.** The purchased C165948 connector follows the current drawing. Its rear shell
legs may not enter the 0.2 mm-short slots, and its 0.60 mm locating pegs have 0.05 mm extra play.
The signal pads are also 0.31 mm longer and shifted 0.375 mm, changing paste volume and toe position
on a 0.5 mm-pitch connector. That can produce a connector that will not seat, is held off the board
by the shell, or needs rework before the USB pins can be soldered.

**Fix.** Hold J2 and verify the actual purchased part against the drawing. If it is the current
HRO part, update the footprint's pad centres/lengths, peg holes, shell copper and rear slot drills
to the drawing. Keep the deliberate 0.27/0.56 mm widths if matte-black dams are required, then
re-run DRC, the mask-dam audit, fit test and CPL/assembly checks. Do not simply widen the pads to
0.30/0.60 mm without rechecking the 0.10 mm resulting dam against the 0.114 mm matte-black limit.

### I2 — The KMR2 MPN has a ground terminal, but the footprint has only four signal pads

**Evidence.** `hardware/tools/export_fab.py:27-30` specifies **KMR221GLFS** and alternate
**KMR211GLFS**. In C&K's KMR2 ordering code, `G` means "Ground Pin"; both are five-terminal parts
(four switch terminals plus the ground pin). The [C&K KMR2 datasheet](https://www.littelfuse.com/assetdocs/littelfuse-ck-tactile-kmr2-series-datasheet?assetguid=f782bfc7-b600-4ab5-8c8d-a2a094a642e3)
shows the ground pin and its separate recommended land. LCSC's [C72443](https://www.lcsc.com/product-detail/C72443.html)
is the 2 N KMR221GLFS.

The board uses `Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2`, which has only four pads and no ground
land. SW1 is at `(88.10,90.40)` and SW2 at `(111.90,90.40)`, both rotation 90°. The alternate does
not solve this: KMR211GLFS also has `G`.

**Failure scenario.** The assembler places a five-terminal switch on a four-pad land. The centre
ground pin has no aperture or pad, so the switch can sit proud of the board or be forced into the
soldermask. The four signal joints then have poor wetting or the part is flagged as an MPN/footprint
mismatch.

**Fix.** Either order the **NG** versions (KMR221NGLFS / KMR211NGLFS, no ground pin), or change to
the five-pad KMR2xxG footprint and decide/document the ground-pin connection. Update the MPN,
alternate, CPL/assembly notes and the BOM review check together. Do not treat the current
KMR211GLFS alternate as a drop-in.

### I3 — The CPL omits FID1–FID3, contrary to the explicit A.1 disposition

**Evidence.** `hardware/tools/export_fab.py:61-62,68,80` exports positions but then keeps only refs
that appear in the BOM. FID1–FID3 are excluded from the BOM, so they are dropped from `cpl.csv`.
`hardware/tools/check_fab.py:33-35,80-84` defines `assembled()` the same way and therefore requires
the CPL to contain exactly the 38 BOM parts and no fiducials.

This reverses the G10 disposition in `reviews/rev-a1-consolidated.md:21`: "FID stays in CPL
(assemblers want fiducial coords; Carbon's ExPos suggestion declined)." The A.1 review record also
reported CPL 35+3 FID. The current `cpl.csv` has 38 rows and no FID1/FID2/FID3, while
`assembly-top.pdf` still prints all three fiducial references.

**Failure scenario.** The assembler has no fiducial coordinates in the placement file for a board
with 0.5 mm-pitch USB-C and SOT-583 parts. It must infer fiducials from Gerbers, ask an EQ, or use
local fiducials, delaying or misregistering the build.

**Fix.** Include FID1 `(87.60,127.40)`, FID2 `(112.60,106.60)` and FID3 `(112.40,128.00)` in the
CPL with Top/0° while keeping them out of the BOM. Change `check_fab.py` to expect 38 BOM refs plus
three CPL-only fiducials, and add a mutation that removes a fiducial from the CPL.

## Minor

### M1 — The package does not implement pin-in-paste for J2; the quote offers it as an option

**Evidence.** `quote.md:18` says "plus J2's four plated shell legs (pin-in-paste or hand-solder)".
In the J2 footprint, all four SH pads have layers `*.Cu *.Mask` and no F.Paste. The delivered
F.Paste Gerber has no apertures at the shell coordinates `(95.68,89.64)`, `(95.68,93.82)`,
`(104.32,89.64)`, `(104.32,93.82)`; only the 16 SMD contacts have paste.

**Failure scenario.** PCBWay selects pin-in-paste from the quote, but the stencil data has no
shell-leg paste. The job stops for an EQ, or the legs are left unsoldered. Conversely, if the
assembler hand-solders them, the package is fine—but that choice should be explicit.

**Fix.** Make "hand-solder the four J2 shell legs after reflow" the single instruction for this
package, or add suitable F.Paste apertures and specify the PIHR stencil/process. Do not leave the
two alternatives ambiguous.

### M2 — `check_fab.py` misses rotation, NPTH, JP paste, zip integrity and MPN changes

**Evidence.** I applied these independent mutations to copies of the delivered package:

| Mutation | Result |
|---|---|
| U1 CPL rotation 90 → 0 | **escaped** |
| J2 CPL rotation 180 → 0 | **escaped** |
| U4 CPL rotation 0 → 90 | **escaped** |
| Delete NPTH drill file | **escaped** |
| Add a paste aperture over JP1 | **escaped** |
| Add a stale member to the Gerber zip | **escaped** |
| Change `TPS2116DRLR` to a fake MPN | **escaped** |

The causes are visible in `check_fab.py`: lines 85-94 check CPL position and side but not rotation;
lines 56-58 require a PTH file but never require NPTH; lines 46-55 exclude JP parts from the mask
check and there is no paste check; lines 58-59 count zip files but never compare their contents;
line 71 checks only that an MPN is non-empty.

**Failure scenario.** A later export rotates U1, drops the NPTH file, pastes a solder jumper, or
ships a stale zip, and the release gate still prints ALL PASS. A wrong MPN also passes as long as
it is non-blank, which is how the KMR2 issue above remains invisible to the checker.

**Fix.** Add exact CPL rotation checks, required NPTH tools/counts and coordinates, JP paste
exclusion, zip-vs-directory hashes, and a regression comparison of the complete MPN table. Add
mutations for each. Keep external MPN/footprint verification as a manual release step; a checker
cannot establish that from the board alone.

### M3 — U1's "Mfg Part #" is not an unambiguous orderable SKU

**Evidence.** `hardware/tools/export_fab.py:31-32` and BOM line 14 use
`HT-CT62 (902-928 MHz, HF)` as the Mfg Part #. That is a description, not a clean order code. The
[Heltec product page](https://heltec.org/project/ht-ct62) presents HT-CT62 with frequency options,
while distributor naming for "HT-CT62-HF" is not consistent about the exact band. The note does
say "US 902-928 MHz variant" and buy-for-me/consigned, so the intent is clear, but the SKU is not.

**Failure scenario.** A buyer substitutes an 868 MHz or otherwise different HT-CT62 variant, and
the assembled radio cannot operate on the intended US band.

**Fix.** Have Heltec/PCBWay confirm the exact 902–928 MHz order code in the quote and put that
code in the BOM/PO. Keep the buy-for-me/consign instruction and the pin-1 note.

### M4 — Small quote/job metadata errors should be cleaned up before release

**Evidence.**

- `quote.md:25` says 16 resistors; BOM lines 7–11 contain 9 + 2 + 1 + 1 + 2 = **15**. The passives
  subtotal is therefore 26, not 27, and the board has 37 placed parts without U1, not 38.
- `gerbers/ct62-slot-shuttle-job.gbrjob` says `"Finish": "None"`, while `quote.md:16` requires
  ENIG. It also carries the 28.1 x 41.6 mm stroke-inclusive size.

**Failure scenario.** The quote's parts count is reconciled against the BOM and raises an EQ, or
an assembler imports the job file and treats the finish as unspecified/default instead of ENIG.

**Fix.** Correct the resistor/passive counts and make the portal instructions authoritative:
2 layers, 1.6 mm, 1 oz, ENIG, matte-black mask, white silk, 28.0 x 41.5 mm routed outline. Do not
rely on the KiCad job file to communicate finish or mask colour.

## BOM/circuit review

The following MPN/footprint/circuit combinations are consistent with their manufacturer data:

- C1 `CL31A226KPHNNNE`, 22 µF 10 V X5R 1206; C2/C7–C10 `CL05B104KO5NNNC`, 100 nF 16 V 0402;
  C3/C4/C5/C6/C11 `CL05A105KO5NNNC`, 1 µF 16 V X5R 0402. The 16 V rating on C3 is appropriate
  for 5 V USB; C1's 10 V rating is appropriate for 3.3 V.
- F1 `MF-NSMF050-2`, 500 mA hold / 1 A trip / 13.2 V 1206, matching the 500 mA design value.
- R12/R13 `0402WGF1803TCE` / `0402WGF1003TCE`, both 1%; the switchover-critical tolerance is
  present in the BOM, not just notes. R14/R15 100k and the 10k/5.1k values are consistent.
- Q1/Q2 `2N7002,215`, SOT-23; U3 `AP2112K-3.3TRG1`, SOT-25, 3.3 V/600 mA with pin 3 enable
  tied to VBUS_F; U4 `TPS2116DRLR`, SOT-583, with the TI pinout used by the schematic.
- U2 `TPD2E2U06DCKR`, SC-70-3, IO1/IO2/GND on pins 1/2/3. The `TPD2E2U06QDCKRQ1` alternate is
  also DCK/SC-70 with the same pinout, so it is a valid package/electrical alternate.
- U6/U7 `SN74LVC1T45DCKR`, SC-70-6, with the correct dual-supply/Ioff family.

Sources checked include [TI TPS2116](https://www.ti.com/lit/ds/symlink/tps2116.pdf),
[TI TPD2E2U06-Q1](https://www.ti.com/product/TPD2E2U06-Q1/part-details/TPD2E2U06QDCKRQ1),
[Diodes AP2112](https://www.diodes.com/datasheet/download/AP2112.pdf),
[LCSC C9382](https://www.lcsc.com/product-detail/C9382.html),
[LCSC C75464](https://www.lcsc.com/product-detail/C75464.html), and
[LCSC C29266](https://www.lcsc.com/product-detail/C29266.html). Stock must be reconfirmed at order
time; the quote's stock notes are date-specific.

## Assembly instructions and mask

- J1 is DNP and excluded from BOM and position files, and its outline is crossed out in the
  assembly drawing. JP1/JP2 are excluded from BOM/CPL, have no paste, and are documented to ship
  open. Those instructions are correct.
- The matte-black request and green fallback are appropriate. PCBWay's published guidance calls
  for at least 0.22 mm pad spacing for non-green mask on 1 oz copper; the distinct J2/U4 copper
  gaps are 0.23 mm. My Gerber measurement found a 0.130 mm minimum remaining dam, above the
  project's 0.10 mm rule and the 0.114 mm matte-black figure used in the earlier reviews. Final
  acceptance still rests with PCBWay's DFM.
- The assembly PDFs include references and pad numbers. They also expose the CPL/fiducial mismatch:
  FID1–FID3 are drawn but absent from `cpl.csv`.

## Declined to judge

- **Physical J2 and KMR2 fit.** The drawing/MPN mismatches are established from the files, but
  whether a particular connector batch still seats needs the purchased parts or a corrected
  footprint and first-article fit check.
- **PCBWay's final DFM and placement preview.** I can verify coordinates and rotations against the
  board, not PCBWay's library-specific orientation corrections. U1, U4 and J2 must be checked in
  the portal preview before payment.
- **Stock, price and lead time at order time**, including the U1 buy-for-me/consign quote.
- **G6 switchover/brownout behavior, USB signal integrity, RF/FCC compliance, and actual matte-black
  yield.** These remain first-article/DFM questions, not things this package can prove.
