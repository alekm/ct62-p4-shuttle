# CT62 Slot Shuttle — Rev A review, consolidated

Reviewed revision: Rev A, commit `9d9faec` (frozen). Reviews: Astra High (`astra-high.md`), Fable 5.2 (`fable-5.2.md`), Carbon High (`carbon-high.md`), Ergo-1.0 (`ergo-1.0.md`), plus the earlier Opus review (fixed in `9d9faec`).

Rule: a finding counts when it holds up against the datasheet, the netlist or the board, not by how many reviewers raised it. "Verified" means I checked the source myself.

## Scorecard (the findings that split reviewers)

| Finding | Opus | Astra | Fable | Carbon | Ergo |
|---|---|---|---|---|---|
| F1 LM66100 CE grounded (Critical) | missed | **caught** | missed, called it correct | **caught** | **caught** |
| F3 Gate pull-downs too weak vs P4 pull-up | missed | missed | **caught** | missed | **caught** |
| F8 Vias touching SMD pads | missed | missed | missed | **caught** | **caught** |
| F10 Matte-black mask dams on USB-C | missed | missed | missed | **caught** | **caught** |
| F11 USB-C has no overhang | missed | missed | missed | **caught** | **caught** |
| F16 IO8 strap needs a pull-up | n/a | n/a | n/a | raised (wrong) | **correctly rejected** |
| Ran negative tests on the checker | no | **yes** (2 mutations, M3) | no | no | **yes** (4 mutations) |

Ergo-1.0 caught every verified finding, rejected Carbon's one false positive with the right evidence, and (like Astra, M3) mutated the netlist to prove the checker blind.

## Findings

Severity is re-graded by what a buyer gets if it ships.

| # | Finding | Raised by | Verification | Severity | Disposition |
|---|---|---|---|---|---|
| F1 | U4/U5 LM66100 `~CE` tied to GND = always-on PMOS. Panel and USB rails paralleled through ~0.25 Ω; USB powers a dead panel; panel back-drives LDO and VBUS. | Astra C1, Carbon C1, Ergo C1 | **Verified**, TI SLVSEZ8A §8.3.1 (CE→GND = RPP only), §8.3.2 (RCB needs CE→VOUT), §9.2.1/9.2.2 (equal inputs both turn off) | Critical | **Fix:** TPS2116 priority mux. VIN1 = panel 3V3 (priority, PR1 divider ~2.6 V threshold), VIN2 = USB LDO. Replaces U4, U5, R8. Chosen over LM66200 because two equal 3.3 V rails need deterministic priority, not "highest wins". |
| F2 | Panel GPIO9/GPIO10 driven HIGH holds EN in reset / IO9 in download mode. | Astra I1, Carbon I1, Ergo I1 | **Verified** in netlist (active-high 2N7002 to EN/IO9) | Important | **Fix:** two solder jumpers, open by default, between J11-5/6 and the gates. Decline Carbon's AC coupling: a reflash must hold boot low for seconds, and coupling would break that. |
| F3 | 100 k gate pull-downs vs P4 internal pull-up (~45 k) → gate ~2.3 V, inside 2N7002 Vth 1.0–2.5 V. | Fable I-1, Ergo I2 | **Verified** by divider math against the 2N7002 Vth range | Important | **Fix:** R2/R4 → 10 k (gate ≤0.83 V against 30 k). Decline Carbon's FET swap: at 3.3 V drive the 2N7002 sinks 0.33 mA easily. |
| F4 | UART signal-level paths: ~270 µA from C3 TX into an unpowered panel rail; C3 RX pulled low (panel off) or floating (panel unplugged) on USB power. | Astra I2, Fable M-2, Carbon M4, Ergo M5 | **Verified** (R9/R10/R11 topology) | Minor-to-Important | **Your call (A).** Hardware: two Ioff buffers (SN74LVC1G125 panel side, '126-type C3 side) with pull-ups on the C3 rail. Cheaper alternative (Ergo): firmware pull-up on GPIO20, symmetric series resistor, document the injection budget. I lean hardware. |
| F5 | USBLC6 pin 5 on raw VBUS: D+ pull-up leaks onto an unplugged VBUS; clamp sits upstream of F1. | Astra I3, Carbon M1, Ergo I3 | **Verified** in netlist | Important | **Fix:** TPD2E2U06DCK (no VBUS pin) + 100 k VBUS bleed (Carbon). |
| F6 | USB pair not flow-through across the ESD part; D+/D− 38–43 mm, split apart, plane changes; no top ground under the module. | Carbon M1, Ergo I3, Astra M1 | **Verified** on board | Minor (works at 12 Mb/s), fixing anyway | **Fix:** place ESD inline J2→U2→U1, route as a coupled pair over continuous ground, allow GND pour back under the module. |
| F7 | J1 still populated in BOM/CPL (`--exclude-dnp` keeps it, CPL says top). | Astra I4, Carbon I6, Ergo I4 | **Verified** (Ergo ran the export) | Important | **Fix:** DNP + exclude-from-pos in gen_sch/gen_pcb; checker asserts J1 is absent from pos/BOM. |
| F8 | 13 vias touch or overlap SMD pads (worst −0.068 mm at R8, −0.033 mm at F1). | Carbon I5, Ergo I5 | Both measured the same numbers; I'll re-measure in the fix pass | Important | **Fix:** via-to-pad clearance rule (≥0.25 mm drill edge to pad edge) in the router and in a KiCad custom DRC rule, so DRC fails if it recurs. |
| F9 | GND pours use solid connections: hard hand-soldering of J1-6, 0402 tombstone risk. | Carbon I5, Ergo I5 | **Verified** (`ZONE_CONNECTION_FULL`) | Important | **Fix:** thermal reliefs (wider spokes so the earlier "starved thermal" DRC doesn't return). |
| F10 | Matte-black mask: USB-C 0.20 mm pad gaps leave no mask dam. | Carbon I4, Ergo I6 | **Verified**, PCBWay capability table: black-mask bridge ≥4.5 mil (0.114 mm), opening 2 mil std / 1.5 mil adv; 0.20 − 2×0.05 = 0.10 mm < 0.114 | Important | **Your call (C).** Recommend 1.5 mil (0.038 mm) mask expansion on fine-pitch parts (USB-C, TPS2116) → 0.124 mm dam, plus a KiCad min-web rule of 0.114 mm so DRC enforces it; PCBWay DFM confirms. Fallbacks: gang relief on those pins, or green mask. |
| F11 | USB-C mouth flush with the board edge (no shell overhang); shuttle edge only 0.5 mm past the panel edge. | Carbon I3, Ergo I7 | **Verified** against the Hroparts drawing (LCSC C165948), measured to scale (51 px/mm both axes) and independently by Astra. **5.79** runs from the locating-hole line to the PCB edge (1.64 = pad end to hole line; measured 1.69 / 5.76). **5.78** is the hole-to-hole spacing (= footprint +/-2.89). Edge = hole (fp y -2.60) + 5.79 = fp **+3.19**; body front +3.70 -> Hroparts intends **~0.5 mm** shell overhang. Board: edge should be y -12.04; ours is -12.50, so J2 sits **~0.46 mm** too far inboard. (An earlier revision of this row said ~2.1 mm; that misread the datum, and Astra's DRC test shows it would put the front shield pads through the edge.) | Important (mechanical) | **Fix:** J2 to y = -9.31, keep Y0 = -12.50 (pulling Y0 in would cut SW1/SW2 pads). Confirm with calipers on a real connector and the fit test; case-wall alignment from the fit test. |
| F12 | "PIN 1" text printed at the pin-7 end. | Astra M2, Carbon M3, Ergo M1 | **Verified** | Minor | **Fix:** remove; add "1" beside the pin-1 pads; ▲ box stays. |
| F13 | Silkscreen over via holes; subtract-mask-from-silk off. | Carbon M3, Ergo M1 | Verified by coordinates | Minor | **Fix:** keep stitching vias out of text; enable subtract-mask-from-silk. |
| F14 | Custom CT62 footprint: 1.0 mm paste under the body, keepouts smaller than the body, IPEX keepouts short, 90° CPL-rotation trap. | Carbon M2, Ergo M2 | **Verified**: KiCad stock `RF_Module:Heltec_HT-CT62` has the same pin map (1.0×1.5 mm pads, pin 1 top-left) | Minor-to-Important (assembly) | **Fix:** switch to the stock footprint; keepouts sized to the body and stock IPEX rectangles; regenerate the paper fit test from it. |
| F15 | No fiducials. | Carbon M2, Ergo M2 | Verified | Minor | **Fix:** three 1 mm top fiducials. |
| F16 | IO8 strap left NC; needs a carrier pull-up. | Carbon I2 | **Rejected**: Heltec's module schematic has R1 10 k from LoRa_NSS (IO8) to 3V3 inside the module (Ergo; Astra and Fable agree) | — | **Decline.** Cost if wrong: download mode unreliable; the bench test (Task 4) would show it. |
| F17 | check_design.py misses the failures it exists for (R11→0 Ω, removed pull-downs, CE wiring all pass). | Astra M3, Ergo M3 | **Verified** by Ergo's mutations | Important (process) | **Fix first (TDD):** exact pin/value checks, power-path topology, J1 DNP, plus a negative-fixture suite that must fail. |
| F18 | Schematic text overlaps; hard for a person to read. | Astra M4 | Verified | Minor | **Fix.** |
| F19 | Spec §6/§9 still describe the old active-low reset/boot scheme. | Fable M-1, Ergo I1 | Verified | Minor | **Fix:** update spec. |
| F20 | Records: 28×41.5 mm (not 27); DRC emits 2 warnings (J1 and J2), not 1; checker docstring advertises an unused argument. | Fable M-3, Carbon M5, Ergo M4 | Verified | Minor | **Fix;** keep a `--severity-all` DRC report as the release artifact. |
| F21 | J1 `lib_footprint_mismatch` caused by gen_pcb mutating its layers. | Carbon M5 | Verified | Minor | **Fix:** draw J1 graphics on B layers in gen_lib. |
| F22 | TX current up to ~170 mA at 22 dBm (spec assumed ~120 mA). | Ergo (declined section) | To check against the SX1262 datasheet | Bench | **Task 4:** measure panel rail droop at full TX. |
| F23 | Speaker outline sits 1.5 mm under the shuttle's module end. | the maintainer | Verified in panel V1.1 board file | Docs | **Task 6/10:** fit-test check; quick-start says fit shuttle first, then speaker. |

## Decisions for the maintainer

- **A. UART isolation:** hardware buffers (recommended) or firmware pull-up + documentation.
- **B. USB-C position:** RESOLVED - J2 to y = -9.31 (~0.46 mm outward, ~0.5 mm shell overhang), board edge unchanged.
- **C. Matte-black mask:** 1.5 mil local expansion + DRC rule (recommended), gang relief, or green.
- **D. Jumpers (F2):** all four reviewers converged; treating as agreed unless you object.

## Rev A.1 order of work

1. Strengthen check_design.py with negative fixtures; watch it fail on rev A (F17).
2. Schematic: F1, F2, F3, F4 (per A), F5, F7, VBUS bleed, F18.
3. Footprints/library: F14, F21.
4. Board: F6, F8, F9, F10 (per C), F11 (per B), F12, F13, F15; re-route.
5. ERC / check_design / DRC `--severity-all` clean; spec and ledger (F19, F20).
6. Commit, push, then the maintainer re-runs the reviewers on rev A.1.
