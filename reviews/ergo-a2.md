# CT62 Slot Shuttle — Rev A.2 verification (Ergo)

**Reviewed:** commit `32c6e29` on `ct62-slot-shuttle-plan`, from an immutable `git archive`
snapshot. The live working tree was being edited during part of this review; those transient
changes are not included.

**Verdict:** no Critical found. I would not call G1/G3 fully closed yet: U4 VIN2 lacks a local
bypass, and the G1 reference metric can certify a split return plane. The Gerber export also
needs an explicit mask-subtraction flag before Task 8.

## Claims independently reproduced

| Claim | Result |
|---|---|
| ERC, all severities | **0 violations** |
| DRC, all severities + schematic parity | **0 violations / 0 unconnected / 0 parity** |
| `check_design.py`, `check_lib.py`, `check_board.py` | **ALL PASS** |
| `make_fit_test.py --check` | **matches production board** |
| `test_checks.py` | **ALL PASS**, but see M5: 53 mutations + 6 old-board tag assertions, not 59 mutations |
| A.1 fixture | **104 failures**: G1 14, G2 13, G3 54, G5 16, G9 5, G10 1, F7 1 |

The A.1 fixture failures are genuine geometry failures, not just a fixture-tag formality.

USB flow-through is real: copper crosses U2.1 at `(99.95,100.3875)` and U2.2 at
`(101.25,100.3875)`. Total copper is D+ 40.51 mm / 2 vias and D- 39.91 mm / 4 vias, all locked.
Planar path lengths are A6/A7 36.46/37.50 mm and B6/B7 38.24/36.17 mm; skew is 1.04/2.06 mm.

The actual G3 power copper is substantially better than A.1: U4→U1.12 is **38.15 mm**, 0.50 mm
apart from the permitted U4-pad neck. U4→U7.6 is 7.19 mm, U4→U6.1 19.48 mm, J1→U6.6 31.05 mm,
and U3.5→U4.6 16.84 mm. The normal supply-side bypass legs are short: U4.3→C6 1.21 mm,
U7→C7/C8 1.02 mm each, U6→C9/C10 1.02 mm each, U3.1→C3 2.01 mm, U3.5→C4 1.98 mm, and
U1.12→C2 3.20 mm. U4.6 is the exception, below.

## Important

### I1 — U4 VIN2 has no local input capacitor; its nearest LDO_OUT cap is 18.82 mm away

**Evidence.** `tools/gen_sch.py:69` puts U4.6 on `LDO_OUT`; `tools/gen_pcb.py:95-96` routes that
net around U3 to C4 at U3's output. On the board, U4.6 is `(97.19,104.45)` and C4.1 is
`(103.72,105.25)`. My routed-copper measurement from U4.6 to the nearest LDO_OUT capacitor is
**18.818 mm**, versus 1.21 mm at U4.3 and 2.897 mm at U4.5. `tools/check_board.py:32-33` checks
U4.3 but omits U4.6 from `BYPASS`, so the suite passes. This also misses spec line 104's
requirement that each IC supply pin have its nearest cap within 3 mm of copper.

**Failure scenario.** During USB-powered operation or a panel/USB handoff, a load step at U4 VIN2
must be supplied through the long LDO_OUT route. C4 can hold U3's output while U4's local input
still dips or rings, potentially disturbing switchover or the module rail. The agreed PR1 sweep
does not replace a VIN2 local-bypass check.

**Fix.** Add a local VIN2-to-GND capacitor at U4.6 (1 µF is consistent with the existing LDO
capacitor), update schematic/BOM/placement and `BYPASS`, and rerun routing and all negative tests.
Astra's trial placement at relative `(-2.05,6.50)` measured 2.76 mm; I did not independently
re-run that placement, but the missing-cap measurement above is direct from A.2.

### I2 — G1's reference check can pass while the return plane is split; the exclusions are only defensible as a secondary metric

**Evidence.** `tools/check_board.py:19-21,209-231` excludes 2 mm around every J2 SMD contact and
U1.17/18, plus 1 mm around the pair's own vias, then requires 90% aggregate opposite-layer GND.
Those exclusions remove about one-third of each USB net, including the module tails. Raw
end-to-end coverage is only **71.9% D+ / 67.2% D-**, while the graded trunk scores are
**93.5% / 95.3%**.

The exclusions are physically motivated—connector pads, the A/B crossover and via antipads do
interrupt the pour, and return vias are provided. I therefore accept them for a **secondary trunk
metric**. I do not accept them as proof of end-to-end reference or as closure of G1 by themselves.

There is also a real discontinuity inside the graded region. The F.Cu LDO_OUT crossing at
`y=109.70` separates the F.Cu GND region over the B.Cu pair: samples at `(100.75,107.5)` and
`(100.75,111.0)` land on different filled islands. Eligible unreferenced runs are **0.808 mm on
D+** at `y=109.310..110.118` and **0.605 mm on D-** at `y=109.364..109.970`. The nearby locked
GND vias `(99.56,105.4)` and `(99.56,109.0)` are both on the connector side of the crossing; the
next stitch near the pair is `(111.2,118.75)` at the module end.

**Failure scenario.** A USB edge's return current must detour around the LDO_OUT slot or find a
distant stitch. That increases loop area and can worsen emissions/susceptibility. This geometry
does not prove an enumeration failure, but the present 90% score does not demonstrate the
“continuous reference” that G1 was meant to secure.

**Fix.** Keep the breakout-aware score, but report raw and eligible coverage together; add a
maximum contiguous unreferenced-length check and a filled-region return-connectivity check across
each crossing; grade the module tails separately. Add a stitch on the module side of the LDO_OUT
crossing, or adopt a tested reroute/stitch arrangement such as Astra's I2 proposal. Also require
the selected path to cross the U2 pads through opposite edges rather than accepting any copper
overlap, and add explicit expected-return-via locations.

### I3 — The normal Gerber CLI export silently drops mask subtraction from silkscreen

**Evidence.** `tools/gen_pcb.py:274` and `ct62-slot-shuttle.kicad_pcb:83` enable
`subtractmaskfromsilk`, and `tools/check_board.py:161` checks that board flag. However, my export
of the A.2 snapshot with:

`kicad-cli pcb export gerbers -o <dir> ct62-slot-shuttle.kicad_pcb`

produced **zero `LPC` polarity commands** in F.Silkscreen/B.Silkscreen. Repeating with
`--subtract-soldermask` produced `LPC=1`. `tools/route.sh:31-35` has no Gerber export gate at all.

**Failure scenario.** Task 8 uses the conventional CLI command and ships silkscreen that is not
clipped by mask openings. Ink can remain on exposed pads/jumper openings, including JP1/JP2,
instead of the intended mask-subtracted artwork. This is a manufacturing-output problem even
though the board file itself is correct.

**Fix.** Pass `--subtract-soldermask` explicitly in the Task 8 export and assert that both
plotted silkscreen Gerbers contain the expected `%LPC*%` knockout block. Do not rely on the
`.kicad_pcb` plot option when using the CLI.

## Minor

### M1 — The revised G3 rule is right, but its implementation still lets thin supply copper escape

**Ruling.** Grading source→each IC supply pin/decoupling cap is better than “85% of all net
copper”; exempting microamp pull-up and DIR branches is electrically defensible. Shortest-path
grading is adequate for the present radial topology, but it is not proof about non-shortest
parallel supply copper.

**Evidence.** `tools/check_board.py:245,261` grants a whole segment the neck exemption when
**either** endpoint is within 1 mm of any same-net pad. `SUPPLY` at lines 27-31 omits `/VBUS` and
`/VBUS_F`.

I applied these independent mutations to the A.2 snapshot:

- P3V3_PANEL B.Cu `(92.25,101.83)→(94.55,99.53)`, **3.253 mm**, changed from 0.35 to **0.15 mm**:
  `check_board.run()` returned **0 failures**. Its start is 0.71 mm from J1.5, exempting the
  entire segment.
- VBUS B.Cu `(102.92,95.97)→(104.855,97.905)`, **2.737 mm**, changed from 0.40 to **0.15 mm**:
  **0 failures**, because VBUS is not in `SUPPLY`.

The committed copper at both locations is correctly 0.35/0.40 mm, so this is a checker finding,
not a claim that A.2 already has thin supply copper.

**Failure scenario.** A later nondeterministic routing pass narrows a load-bearing feed and the
green report survives, increasing drop and heating contrary to spec line 104.

**Fix.** Clip segments against the permitted pad-escape regions rather than using one-endpoint
`min`; enforce an explicit minimum neck width; add VBUS and VBUS_F source/load paths; add both
mutations above. Document the neck exception and the 0.40 mm checker floor versus the 0.50 mm
trunk design target.

### M2 — `BYPASS` measures only the supply leg; U7's capacitor ground returns are 13.16/14.75 mm

**Evidence.** `tools/check_board.py:264-276` measures IC supply pin to capacitor positive pad
only. My routed-ground graph gives U7.2→C8.2 **13.158 mm** and U7.2→C7.2 **14.748 mm**, making
full loops approximately **14.18/15.77 mm**, despite 1.02 mm positive legs. The ground detours
run through the J2 shell-tab/PTH region and the via at `(94.34,101.2)`, rather than directly from
the capacitor grounds to U7.2.

**Failure scenario.** Fast UART edges see the local 100 nF capacitors through a much larger loop
than the placement suggests, increasing ground bounce and emissions. This is unlikely to stop
115200-baud UART by itself, so I rank it Minor, but it defeats the purpose of the bypass check.

**Fix.** Check capacitor GND→IC GND as well as the supply leg. A locked GND stitch near
`(96.35,98.57)` between C8.2 and C7.2 is the direct layout remedy; Astra reports a tested version
reducing the return to roughly 4.3 mm. Re-run DRC/connectivity and add a return-only mutation.

### M3 — USB length/skew compliance silently assigns zero length to via transitions

**Evidence.** `tools/check_board.py:60-67,194-208` gives layer changes zero graph cost. The
planar results pass, but D+ has two transitions and D- has four. Using a nominal 1.6 mm board
thickness only as a sensitivity check gives A6/A7 **39.66/43.90 mm, 4.24 mm skew**, and B6
**41.44 mm**. Those exceed the 40/3 mm budgets even though the planar check passes.

**Failure scenario.** The review record claims physical length/skew compliance while a future
layout meets only the planar convention. This is not a USB timing concern at Full Speed, but it
is an ambiguous acceptance criterion.

**Fix.** State that the limits are planar routing targets, or include a documented via-length
allowance and test both plug orientations. Do not add a compensating stub merely to make the
number look matched; verify both orientations on the first article.

### M4 — The fit-test comparison misses drill/pad geometry and does not verify the PDF

**Evidence.** `tools/make_fit_test.py:15-25,52-60` compares footprint ID, placement, orientation,
flip, pad numbers and pad centres only. I changed J1.1's drill from **1.00 to 0.70 mm** in a
scratch board and `geometry()` still compared equal. The check also compares the production board
to `fit-test.kicad_pcb`, not to `fit-test-1to1.pdf`, so a stale PDF is invisible.

**Failure scenario.** A hole or land-pattern edit, or a failure to re-export the paper PDF, passes
the fit gate and a buyer gets an incorrect 1:1 drilling/fit template.

**Fix.** Compare pad shapes, dimensions, rotations, layers and drill geometry; add a drill-only
negative test; regenerate or hash-check the PDF as part of the gate.

### M5 — “59 mutations caught” overstates the suite, and tag-prefix matching can accept the wrong failure

**Evidence.** `tools/test_checks.py:179-181` counts 30 netlist mutations + 23 board mutations +
6 A.1 tag assertions = 59, then prints “59 mutations caught.” Only **53** are mutations. The
assertions at lines 165, 174 and 177-178 accept any failure beginning with the expected tag, not
the specific failure the mutation was designed to provoke.

**Failure scenario.** A mutation breaks a different property with the same tag and the suite
still reports success, overstating regression coverage.

**Fix.** Print the three counts separately and assert a specific check ID/message for each
mutation. Keep the A.1 fixture assertions; they are valuable, but they are not mutations.

### M6 — Freerouting left a redundant 30.9 mm × 0.15 mm P3V3_PANEL pull-up feed under J2

**Evidence.** Unlocked B.Cu copper runs from `(110.06,100.699)` south, west through
`(108.243,90.773)→(91.719,90.773)` (16.524 mm), then to `(89.109,93.383)`, feeding R10 even
though the hand-routed east-side panel branch is nearby. Part of it runs about 0.20 mm from
PANEL_GPIO9 at `y=91.15` for roughly 11 mm and cuts another slot in connector-side B.Cu GND.
This is a pull-up feed, so I agree it is outside the supply-width rule; it is not a G3 failure.

**Failure scenario.** With U6 Hi-Z, GPIO9 edges couple into the R10/PANEL_RX pull-up node, and
the unnecessary route further fragments the connector return pour. Risk is low at this UART
speed, and I would not respin A.2 solely for it.

**Fix.** On the next routing touch, add a short locked tie from the east P3V3_PANEL branch/C10
area to R10.1 and remove the cross-board feed, or run one optimizer pass and re-check the result.

## New A.2 geometry I did not find defective

- **DIR ties:** the 0.20 mm F.Cu ties at x = 96.4/103.6 mm have about 0.225 mm copper clearance
  to adjacent buffer pads; DRC is clean. I found no basis to reject Astra's option A here.
- **GND stubs/vias:** all **33 locked vias** match `gen_pcb.py` by net and position, and all
  locked GND vias connect to both filled pours.
- **USB-shell region:** no non-GND F.Cu track/via is under the forward shell. The new B.Cu
  supply/GPIO crossings are on the opposite side from the shell; I found no short or clearance
  failure in the committed board and DRC reports none.
- **Matte black / silk:** the minimum distinct SMD land gap is 0.230 mm, leaving a nominal
  0.130 mm dam with 0.05 mm expansion per side, above the project's 0.10 mm web rule and the
  0.114 mm matte-black threshold used in the A.1 review. Mask subtraction is enabled in the
  board, subject to I3's export warning. No via-under-silk failure was found.
- **Placement details:** R12/R13 are `180k 1%`/`100k 1%`; J1 is DNP/ExPos/ExBOM; fiducials span
  25.0 × 21.4 mm. The fit-test board matches production geometry as far as M4's comparison goes.

## Declined to judge

- **G6 brownout/switchover behavior**, including TPS2116 behavior with VIN2 absent: retain the
  agreed 180k/100k option A and the first-article panel sweep, USB on/off, idle/TX, scoping
  U1.12, EN and U4 VIN2. Files cannot establish this.
- **USB differential impedance, eye margin, ESD immunity, RF performance and FCC compliance.**
  The coupling/reference checks are geometric proxies, not a field-solver or compliance result.
- **Actual return-current distribution and EMI margin.** The split-island and loop-length
  measurements identify geometry; they do not quantify current density or predict a compliance
  failure.
- **Physical panel/case fit, header solderability, connector durability and matte-black mask
  yield.** These need the paper/mechanical fit checks and fabricated samples. I retain the
  user-confirmed 5.79 mm HRO datum and make no new claim about its drawing.
