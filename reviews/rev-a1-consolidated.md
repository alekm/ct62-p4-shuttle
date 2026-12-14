# Rev A.1 review — consolidated (c65141d)

Reviews: `astra-a1.md` (Astra High), `carbon-a1.md` (Carbon High), `ergo-a1.md` (Ergo-1.0). Fable 5.2 did not review A.1.
All three independently reproduced: ERC 0, DRC 0 (all severities, parity), all checkers pass, 25/25 mutations caught,
J2 overhang 0.46 mm, mask dams 0.130 mm min at J2/U4 (> PCBWay matte black 0.114 mm), BOM 35 / CPL 35+3 FID, no jumper paste.
No reviewer found a Critical. The rev-A power-path Critical is confirmed fixed by all three.

Verified by me (Claude) on the board file before accepting: power-rail widths and copper under the J2 shell.

| # | Finding | Raised by | Verified | Disposition |
|---|---|---|---|---|
| G1 | USB D+/D- routed as two independent nets ~6.5 mm apart, 59/46 mm, 4/2 vias, T-stubs to U2, gaps in reference plane | Astra I2, Ergo I1, Carbon M1 | yes (lengths match) | **Fix**: hand-route J2 → U2 (flow-through) → U1 as a coupled pair on one layer over solid GND, lock before autoroute. Board check: DP/DM coupling + reference sampling, with mutation. |
| G2 | D+ track + via, CC1 via, CC2 track on F.Cu under J2's grounded steel shell | Carbon I1 | yes | **Fix**: F.Cu track/via keepout under the shell forward of the pads. Board check + mutation. Falls out of G1 for D+. |
| G3 | Power rails mostly 0.15 mm (+3V3 77.8/101 mm, P3V3_PANEL 45.6/74, LDO_OUT 7.6/16); U4 VOUT→U1.12 ~60 mm; C6/C8 bypass loops 10–31 mm | Carbon I2, Astra I3 | yes | **Fix**: hand-route U4 in/out, U1 supply and local bypass at ≥0.4 mm (neck only at U4 pins); move C6/C8 next to their pins. Board check: ≥85 % of power length ≥0.35 mm + bypass distance, with mutations. |
| G4 | Fit-test sheet still uses retired custom CT62 lands | all three | yes | **Fix**: generate fit test from the production board (Edge.Cuts, J1, J2, U1 as placed) at 1:1 with a 50 mm bar; delete the dead `shuttle:HT-CT62` footprint and its check. |
| G5 | Silk graphics (pin-1 dots, triangle, footprint outlines) over vias; subtractmaskfromsilk off | all three | — | **Fix**: turn on subtract-mask-from-silk; extend via keepouts and the board check to silk shapes. |
| G6 | TPS2116 worst-case 2.54 V low trip: with USB present and the panel rail sagging slowly, radio can sit below ESP32-C3's 3.0 V min | Astra I1 | truth table only lists VIN1-low with VIN2 ≥ 1.6 V; behaviour with VIN2 absent is **unverified** | **the maintainer: option A** (all three reviewers agree). First-article test on the real A.1 shuttle (the LoRa-Shuttle can't exercise U4): sweep panel 3V3 both ways, USB on and off, idle and TX; scope U1.12 and EN; confirm clean brownout recovery. |
| G7 | R12/R13 1 % only in notes | Carbon M5, Ergo M3 | — | **Fix**: values become "180k 1%" / "100k 1%"; J1 also ExBOM; assembly note for JP1/JP2. |
| G8 | Checker gaps: 12 further mutations pass (USB pin swaps, CC value, fuse removed/0 Ω, rail moves, bias/cap values); same-net pad gaps skipped; no cross-footprint pad gap | Astra M1, Carbon M5, Ergo M4 | — | **Fix**: add all 12 as negative tests first (RED), then tighten check_design/check_board. |
| G9 | J1 pads 5–7 within 0.68 mm of C6/R14 (buyer hand-solder) | Carbon M3 | — | **Fix**: ≥1.0 mm clearance; folds into G3 re-placement. |
| G10 | Fiducials span 9.5 mm in Y, far from J2 | Carbon M4 | — | **Fix**: move FID2 north to bracket U4/J2 if routing allows; FID stays in CPL (assemblers want fiducial coords; Carbon's ExPos suggestion declined). |

## G6 options (handoff threshold)
The PR1 reference is 0.92–1.08 V (±8 %), so a fixed divider's trip window is ~0.5 V wide. It cannot sit both above 3.0 V and below
the lowest healthy panel rail (~3.2 V). If it trips with no USB attached, VOUT has no source (truth table), so a high threshold
risks dropping panel-only units on a healthy-but-low panel rail.
- **A. Keep 2.54–3.06 V (recommended).** The panel rail is a regulated 3.3 V; a slow sag means the panel is failing anyway. Accept
  a possible brownout-reset-and-recover, document it, and sweep it on the bench in Task 4.
- **B. Nudge up to ~2.65–3.18 V.** Buys ~0.1 V; eats margin against a low panel rail.
- **C. Supervisor with hysteresis driving PR1.** One more part. It sets a much tighter threshold but does not by itself guarantee ≥3.0 V at the module: switchover delay, effective capacitance and load still matter (Astra). Rev B candidate if the first-article test shows a problem.

**Decision (the maintainer, 2026-12-13): A.** Keep the divider for the first five boards; brownout recovery is explicitly tested on the first article.

## Reviewer refinements adopted for the routing pass (A.2)
- USB: a matched via pair with ground-return vias beside it is acceptable; continuous reference and coupling come first (Astra).
- Power: check the U4 → U1.12 path on its own (minimum width and length), and measure bypass loops as routed copper length, not part spacing (Astra).
- Geometry checks use the real pad shapes, not bounding boxes (Astra).
- Every new check must fail on the A.1 geometry: the A.1 board is kept as a test fixture and the suite asserts the new checks flag it (Ergo).
- Re-check the USB tails after autorouting, not just the hand-routed part (Ergo).
