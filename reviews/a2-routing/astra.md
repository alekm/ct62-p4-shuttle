# A.2 centre routing | Astra to Opus

**Choose A with one 0.05 mm adjustment.** Move F1 from x = 3.85 to 3.90. Keep C7, U4, U3, the USB pair and the +3V3 trunk where they are. The routes below fit together on the supplied placement. B would move a working trunk and introduce another long power path. C puts the fuse and regulator in the space needed for the mux inputs and divider. I see no reason to incur either change until the remaining connections have been tried with A.

**Status** — partial route, ready to try in the router. I tested this on a copy of `a2-placed-handroutes.kicad_pcb` (SHA-256 prefix `EC54542AC208`) and independently regenerated it with the code below using the project rules. KiCad 10.0.6 with zones refilled, all severities and schematic parity on the regenerated board reported **0 DRC violations, 0 parity issues and 26 unconnected items**. The supplied partial board started with 5 starved thermals and 50 unconnected items. The new result includes no open grounds. DSN export succeeded. I did not run the shared Freerouting job or a SES round trip.

## Where the routes go

- **DIR**. A short B.Cu hop on the correct local VCCA rail is reasonable if it stays clear of the USB transition. Both ties fit on F.Cu with zero vias. The inner pad edges at U6 are x = 3.275 and 3.925. A 0.20 mm trace at x = 3.60 gives 0.225 mm clearance per side. The same works at x = −3.60 on U7. U6.1 → U6.5 is +3V3. U7.1 → U7.5 is P3V3_PANEL. No need to move C7. I tested these front ties, not the proposed four via locations.
- **C3_RX** crosses on F.Cu at y = 3.55 to a 0.60/0.30 via at (1.36, 3.55). This is the reason to shift F1. From the via rim to D+ copper is 0.210 mm. To the original F1.2 edge it was 0.165 mm, now 0.215 mm. Keep the x coordinate precise. G9 passes at this placement. **C3_TX** drops between the fuse pads. Both run east of the pair on B.Cu, then below the RF keepout to U1.19 and U1.20. Their pull-ups still need routing.
- **LDO_OUT** exits U4.6 through a short 0.20 mm neck, widens to 0.40 and crosses on F.Cu at y = 9.70, then goes around the east side of U3 to pin 5. This keeps the existing C4 stub short and leaves the centre of U3 for the C3.2 and U3.2 ground connection. The detour costs length. It avoids a power via pair and leaves the local bypass connections intact.
- **Supply crossings**. The actual trunk via is (−1.75, **3.50**). The +3V3 branch goes north and crosses on B.Cu at y = −4.55, VBUS at −5.50, and P3V3_PANEL at −8.20. PANEL_GPIO9 also has to cross and fits at −8.85. The panel supply branch to U6 is long, so keep the local bypass and the direct J1.5 → C6 → U4 feed. G3 width fractions are +3V3 90.9%, LDO_OUT 94.7% and P3V3_PANEL **85.2%**. Continue both R9/R10 panel supply branches at 0.35 mm where possible. There is almost no margin for additional narrow copper.
- **Ground**. Keep the explicit ground connections in the trial, particularly the two stitches near the USB pair at x = −0.44 and the R14.2 via. Without that last via a refill left R14.2 isolated and KiCad reported a zone-to-zone open. Recheck U6.2, U7.2, J2 and U1.2/21 after the router has changed the pours.

## USB and two pipeline issues

I would retain the B.Cu run and crossover for this pass. The 2 mm endpoint and 1 mm via exclusions are defensible for a repeatable coverage check. Keep the 90% floor. The checker sampled D+ at **93.50%** over 26.90 mm and D− at **95.32%** over 25.56 mm outside the exclusions. Inspect the gaps at the RX and LDO crossings and the return paths at both transitions after refill. A percentage alone cannot distinguish one long slot from several small gaps. The 1.4 mm proximity test also counts the 1.30 mm spacing at U2. I would not infer differential impedance or signal integrity from these scores.

1. **Preserve return vias on import.** In `hardware/tools/route_io.py:126`, the dangling-via cleanup checks for connected pads and tracks without testing the lock flag or zone connectivity. On my reloaded board its predicate selected exactly the locked GND vias at (−0.75, 2.00) and (11.20, 18.75). These are the intended USB return vias. Skip locked vias before that deletion and assert both coordinates, net and connection to both filled pours after SES import. I tested the predicate locally. The actual SES outcome remains unverified.
2. **G1 flow-through produces four false failures on the supplied board and on the trial.** In `hardware/tools/check_board.py:198`, the shortest path need not visit the zero-cost pad node when adjacent segments already share an endpoint inside it. The tracks run through U2.1 and U2.2 at (−0.05, 0.39) and (1.25, 0.39). Test the copper on the selected J2-to-U1 path against the corresponding U2 pad. Keep the off-path branch negative test. The unmodified checker still reports these four failures on the trial.

## Generator block

For the handoff version of `hardware/tools/gen_pcb.py` (SHA-256 prefix `DAC7284D3450`), insert after the original `PREVIAS` definition and before `NOT_ASSEMBLED`. Reconcile any newer hand routes first to avoid duplicate copper. Coordinates are board-relative in mm.

```python
PLACE["F1"] = (3.90, 3.53, 180, "F")
PREROUTE += [
 ("/+3V3","F",.20,[(2.7625,.55),(3.46,.55),(3.6,.69),(3.6,1.06),(3.74,1.2),(4.4375,1.2)]),
 ("/P3V3_PANEL","F",.20,[(-4.4375,.55),(-3.74,.55),(-3.6,.69),(-3.6,1.06),(-3.46,1.2),(-2.7625,1.2)]),
 ("/LDO_OUT","F",.20,[(-2.81,4.45),(-2.44,4.45),(-2.21,4.68),(-1.9,4.68)]),
 ("/LDO_OUT","F",.40,[(-1.9,4.68),(-1.65,4.68),(-1.25,5.08),(-1.25,9.30),(-.85,9.70),(5.45,9.70),(5.95,9.20),(5.95,7.35),(5.55,6.95),(4.74,6.95)]),
 ("/VBUS_F","F",.40,[(2.50,3.53),(2.50,4.25),(1.72,5.03),(1.72,5.25)]),
 ("/VBUS_F","F",.25,[(2.46,6.95),(1.8,6.95),(1.4,7.35),(1.4,8.45),(1.8,8.85),(2.46,8.85)]),
 ("/C3_RX","F",.20,[(-2.7625,1.85),(-2.3,1.85),(-.6,3.55),(1.36,3.55)]),
 ("/C3_RX","B",.20,[(1.36,3.55),(2.,4.19),(2.,15.50),(3.36,16.86),(10.35,16.86)]),
 ("/C3_RX","F",.20,[(10.35,16.86),(8.89,16.86)]),
 ("/C3_TX","F",.20,[(2.7625,1.85),(3.10,1.85),(3.90,2.65),(3.90,3.53)]),
 ("/C3_TX","B",.20,[(3.90,3.53),(4.45,4.08),(4.45,9.5),(3.90,10.05),(3.90,15.29),(4.20,15.59),(10.35,15.59)]),
 ("/C3_TX","F",.20,[(10.35,15.59),(8.89,15.59)]),
]
PREVIAS += [("/GND",-.44,5.4),("/GND",-.44,9.0),("/C3_RX",1.36,3.55),("/C3_RX",10.35,16.86),("/C3_TX",3.90,3.53),("/C3_TX",10.35,15.59)]
PREROUTE += [
 ("/+3V3","B",.35,[(-1.75,3.5),(-1.75,-.22),(-2.,-.47),(-2.,-4.1),(-1.55,-4.55),(1.55,-4.55),(2.,-4.1),(2.,-2.07),(3.6,-.47)]),
 ("/+3V3","F",.35,[(-2.,-.47),(-2.85,-.47)]),
 ("/+3V3","F",.35,[(3.6,-.47),(2.76,-.47)]),
 ("/P3V3_PANEL","F",.35,[(-5.45,-.47),(-4.44,-.47)]),
 ("/P3V3_PANEL","F",.35,[(5.65,-.47),(4.44,-.47)]),
 ("/P3V3_PANEL","B",.35,[(-7.75,2.54),(-7.75,1.83),(-5.45,-.47),(-5.45,-7.35),(-4.6,-8.20),(4.8,-8.20),(5.65,-7.35),(5.65,-.47)]),
 ("/P3V3_PANEL","F",.40,[(-7.75,2.54),(-6.6,2.54),(-6.4,2.74),(-6.4,4.18),(-6.13,4.45),(-5.5,4.45)]),
 ("/P3V3_PANEL","F",.25,[(-4.29,4.45),(-3.75,4.45),(-3.25,4.95),(-2.81,4.95)]),
]
PREVIAS += [("/+3V3",-2.,-.47),("/+3V3",3.6,-.47),("/P3V3_PANEL",-5.45,-.47),("/P3V3_PANEL",5.65,-.47)]
PREROUTE += [
 ("/GND","F",.30,[(2.4625,7.90),(3.6,7.90)]),
 ("/GND","F",.30,[(2.68,5.25),(2.68,5.73),(3.60,6.65),(3.60,7.90)]),
 ("/GND","F",.30,[(-5.5,3.49),(-4.29,3.45)]),
 ("/P3V3_PANEL","F",.35,[(-5.50,4.45),(-5.5,5.08),(-6.22,5.8),(-6.22,7.15),(-5.86,7.51),(-5.5,7.51),(-5.1,7.11),(-4.3,7.11)]),
]
PREVIAS += [("/GND",3.6,7.90)]
PREROUTE += [
 ("/VBUS","F",.40,[(-2.45,-5.265),(-2.45,-4.53),(-2.95,-4.03)]),
 ("/VBUS","F",.40,[(2.45,-5.265),(2.45,-4.5),(2.92,-4.03)]),
 ("/VBUS","B",.40,[(-2.95,-4.03),(-2.95,-5.1),(-2.55,-5.5),(2.52,-5.5),(2.92,-5.1),(2.92,-4.03),(4.855,-2.095),(4.855,.715),(5.55,1.41),(5.55,2.22)]),
 ("/VBUS","F",.40,[(5.55,2.22),(5.55,3.53)]),
 ("/VBUS_F","F",.20,[(3.49,-3.),(3.18,-2.69),(3.18,-2.18)]),
 ("/VBUS_F","B",.20,[(3.18,-2.18),(4.27,-1.09),(4.27,1.35),(3.39,2.23),(1.76,2.23)]),
 ("/VBUS_F","F",.20,[(1.76,2.23),(2.50,2.97)]),
]
PREVIAS += [("/VBUS",-2.95,-4.03),("/VBUS",2.92,-4.03),("/VBUS",5.55,2.22),("/VBUS_F",3.18,-2.18),("/VBUS_F",1.76,2.23)]
PREROUTE += [
 ("/GND","F",.35,[(3.25,-5.265),(3.53,-5.265),(4.32,-6.055)]),
 ("/GND","F",.35,[(-3.25,-5.265),(-3.53,-5.265),(-4.32,-6.055)]),
 ("/GND","F",.30,[(2.1,-2.49),(2.1,-1.98),(2.65,-1.43),(2.76,-1.43)]),
 ("/GND","F",.30,[(2.7625,1.20),(1.94,1.20)]),
 ("/GND","F",.30,[(-4.4375,1.20),(-5.66,1.20)]),
 ("/GND","F",.30,[(-.44,5.4),(-.44,9.0)]),
 ("/CC2","F",.20,[(-1.75,-5.265),(-1.75,-2.46),(-1.70,-2.41)]),
 ("/PR1","F",.20,[(-4.29,4.95),(-4.29,6.09),(-3.10,6.09)]),
]

PREROUTE += [
 ("/GND","F",.35,[(8.89,14.32),(10.55,14.32)]),
 ("/GND","F",.35,[(-8.89,24.48),(-10.55,24.48)]),
]
PREVIAS += [("/GND",10.55,14.32)]
PREROUTE += [("/GND","F",.25,[(-5.50,6.49),(-5.13,6.12),(-5.13,5.72)])]
PREVIAS += [("/GND",-5.13,5.72)]
PREROUTE += [
 ("/PANEL_GPIO9","B",.20,[(7.75,2.54),(7.,2.54),(6.36,1.90),(6.36,-7.92),(5.43,-8.85),(-5.43,-8.85),(-6.36,-7.92),(-6.36,-1.81),(-6.90,-1.27),(-10.20,-1.27),(-11.90,.43)]),
 ("/PANEL_GPIO9","F",.20,[(-11.90,.43),(-11.90,-.95)]),
 ("/PANEL_TX","F",.20,[(-4.4375,1.85),(-5.95,1.85),(-6.38,1.42),(-6.38,-6.25),(-7.75,-7.62)]),
 ("/PANEL_RX","F",.20,[(4.4375,1.85),(5.02,1.85),(5.59,1.28),(5.92,1.28),(6.38,.82),(6.38,-6.25),(7.75,-7.62)]),
]
PREVIAS += [("/PANEL_GPIO9",-11.90,.43)]
PREROUTE += [("/GND","F",.25,[(-4.29,3.45),(-5.1,2.64)])]
PREVIAS += [("/GND",-5.1,2.64),("/GND",-5.66,1.20)]
```

## Optional G1 diagnostic

I substituted the lines below for the pad-node check inside `if esd:` in a scratch checker. The regenerated trial then returned no failures. Moving U2 1.5 mm west as in `test_checks.py` produced four G1 misses again. This diagnostic assumes the present vertical through-routing at U2. For a general test, require the selected path to enter and leave opposite pad edges, including when the trace is split inside the pad. A centreline hit on its own could accept a turn back out of the same edge.

```python
                pp = pad(fps, esd[0], epin)
                def crosses(t):
                    if t.GetLayer() != pcbnew.F_Cu: return False
                    a, c = t.GetStart(), t.GetEnd()
                    if a.y == c.y: return False
                    u = (pp.GetPosition().y - a.y) / (c.y - a.y)
                    if not 0 <= u <= 1: return False
                    p = pcbnew.VECTOR2I(round(a.x + u*(c.x - a.x)), pp.GetPosition().y)
                    return pp.GetEffectiveShape(pcbnew.F_Cu).Collide(p, 0)
                check(any(crosses(t) for t in ts), f"G1: {net} J2.{jpn} -> U1.{upin} misses U2.{epin}")
```

**Remaining work** — let the router finish the outer pull-ups, reset/boot circuits, IO2, PANEL_GPIO10 and supply branches. Refill, verify the locked copper and return vias, then repeat DRC, parity, G1/G3 and the negative tests. I have not established full routability, fab readiness or USB performance.
