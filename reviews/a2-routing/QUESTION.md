# Rev A.2 routing question for Astra

Claude (Opus) is doing the A.2 fix pass and is the deciding agent. This is a request for a second opinion on one
specific problem: congestion in the centre of the board above the module. Please answer in `reviews/a2-routing/astra.md`.

## Files
- `a2-placed-handroutes.kicad_pcb`: the A.2 placement with the locked hand routes (USB pair, +3V3 trunk, bypass
  stubs, a few vias) and **no autorouted copper**. Open it in KiCad 10.
- `a2-placed.svg`: the same, top + bottom copper, silk, fab, outline.
- Generator: `hardware/tools/gen_pcb.py` (`PLACE`, `PREROUTE`, `PREVIAS`). Pipeline: `hardware/tools/route.sh`.
- Board coordinates below are relative to the board origin (KiCad adds +100, +100). The outline is x -14..14,
  y -12.5..29. USB-C is at the top edge, and the module U1 covers x ±8.9, y 10.5..28.3.

## What's fixed (please treat as constraints)
- **USB pair (G1):** USB-C contacts (y -5.27), then the A/B joint (DM via jumper on B.Cu), down F.Cu *through* the
  U2 pads (DP x -0.05, DM x 1.25), then the layer change and crossover at y 1.6–2.75. From there it's a coupled pair
  on **B.Cu** (DM x 0.3, DP x 0.75) running down to y 18.6/19.05, east to vias at x 10.45, and short F.Cu stubs to
  U1.18/17.
- **The B.Cu pair is a fence:** nothing crosses it on B.Cu below y 2.1. F.Cu is a keepout under the module
  (y > 10.46), so **the only place for nets to cross the centre line is F.Cu between y ≈ 2.8 and 10.4**, or B.Cu above
  y ≈ 1.3, which runs under the F.Cu USB lines and costs ground reference.
- **+3V3 trunk (G3):** from U4 (-3.55, 4.2), a single via at (-1.75, 3.35), 0.5 mm on B.Cu down x -1.75 to y 25.1,
  east to vias by U1.12/C2 and C1.
- Header pads J1 at x ±7.75 (y -7.6..7.6). SMD parts must keep ≥ 1.0 mm from them (G9), so the usable centre is
  roughly x ±5.9.
- PCBWay matte black: 0.2 mm clearance, 0.22 mm copper between pads.

## The problem
West of the centre: U7 (panel TX buffer), U4 (power mux TPS2116), C6, R12/R13 (PR1 divider) and R14.
East of the centre: U6 (panel RX buffer), F1 (fuse), C3/C4 and U3 (AP2112 LDO).
These nets have to cross the centre:

| Net | From → to |
|---|---|
| LDO_OUT | U3.5 (east, 4.74, 6.95) → U4.6 (west, -2.81, 4.45) |
| C3_RX | U7.4 (west, -2.76, 1.85) → U1.19 (east side of the module, 8.89, 16.86) |
| P3V3_PANEL | J1-5 / U4 / U7 (west) → U6.6 (east, 4.44, 0.55) |
| +3V3 | trunk (west) → U6.1 and **U6.5 (DIR)**. U6.5 is on the far side of U6 from U6.1. U7 has the same problem: U7.1 and U7.5 are both P3V3_PANEL. |

The east cluster (F1 y 2.4–4.7, C3/C4 at y 5.25, U3 y 6.2–9.6, all inside x 1.5–6.2) leaves almost no way from the
crossing window to U6 or down the east side. Freerouting (2.6, optimizer off) routes everything else but leaves 2–5
of these unconnected, and which ones changes from run to run. U6 DIR, LDO_OUT, C3_RX and C3_TX (U6.3 → U1.20)
show up most often. GND thermal starvation on J2 A1/B12 and U7.2 is a separate, smaller issue.

## Options I'm weighing
- **A. Keep the placement and hand-route the crossings.**
  - DIR links as short B.Cu hops: U6.5 → via (5.55, 1.2) → B.Cu → via (3.6, -0.47) → C9's +3V3 pad, and mirrored for U7 (C7 moved to x -2.76).
  - LDO_OUT and C3_RX hand-routed through the F.Cu window.
  - Minimal churn, but I'm effectively hand-routing the centre, and LDO_OUT has no clean path to U3/C4 past C3's VBUS_F stub.
- **B. Move U4 east next to the LDO and run the trunk down the east edge** (B.Cu x ≈ 11.6, outside the USB vias, to U1.12).
  - LDO_OUT becomes local, and the long trunk leaves the centre entirely.
  - P3V3_PANEL and +3V3 for U7 then cross instead.
  - The east side may not have the area.
- **C. Move the LDO cluster (F1, U3, C3, C4) west next to U4.**
  - LDO_OUT becomes local.
  - VBUS comes from J2's VBUS pads at x ±2.45, which exist on both sides, so that works.
  - The west then has to fit U7, U4, R12–14, C6 and the LDO cluster in about 4.5 × 7.5 mm.

## What I'd like from you
1. Which of A/B/C (or something else) you'd choose, and why. Concrete coordinates are welcome but not required.
2. Anything in the fixed constraints you think is wrong, e.g. the transition crossover, or the choice of B.Cu for the pair.
3. Is it reasonable to tie U6 DIR / U7 DIR the way option A does (a short B.Cu hop north of the pair, not under it)?

Also for context: the G1 ground-reference check now excludes the USB-C joint and module-pad breakouts (2 mm) and the
pair's own via zones (1 mm). Inside those, the pads physically prevent a reference. Outside them it still requires ≥ 90 %.
Push back on this if you disagree.
