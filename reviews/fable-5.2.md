# CT62 slot shuttle rev A — design review (Fable)

**Date:** 2026-12-13
**Reviewer:** Claude Fable 5 (independent model review, per the Task 8 HOLD)
**Reviewed at:** design files frozen at commit 9d9faec
**Scope:** judged only the files — spec (`2026-12-13-ct62-slot-shuttle-design.md`), `hardware/` (schematic, PCB, `tools/gen_sch.py` PARTS netlist, `tools/gen_pcb.py`, `tools/gen_lib.py`, `tools/check_design.py`, `lib/`, `renders/`), and the Task 7 dispositions in `.superpowers/sdd/2026-12-13-ct62-slot-shuttle-plan/progress.md`.

**Verdict: no Critical findings. One Important finding, three Minors.** The headline risk areas — footprint pin numbering, UART direction, USB D+/D−, ESP32-C3 straps, power OR-ing and back-feed — all check out.

## Verification actually run (not just read)

- ERC re-run with `--severity-all`: **0 violations**.
- DRC re-run with `--severity-all --schematic-parity`: **0 errors, 0 unconnected, 0 parity**; only the two deliberately-accepted `lib_footprint_mismatch` warnings on J1 (header graphics moved to B layers) and J2 (edge silk segment removed).
- Netlist re-exported and compared node-for-node against the `PARTS` table in `gen_sch.py`: **exact match**, no extra nodes.
- `tools/check_design.py` (the codified Task 7 review findings): **ALL PASS**.
- `tools/check_lib.py` under KiCad 10's Python: **ALL PASS**.
- Heltec's published HT-CT62 pin-map drawing fetched and compared pad-by-pad to `gen_lib.py`.
- Pin maps of every stock KiCad symbol used (LM66100DCK, AP2112K-3.3, USBLC6-2SC6, 2N7002) dumped from the installed libraries and compared to the net assignments.

---

## Important

### I-1. R2/R4 (100 k gate pull-downs) are too weak against a panel internal pull-up on GPIO9/10 — the shuttle can be held in reset or dragged into download mode

- **File:** `hardware/tools/gen_sch.py` (R2, R4 = 100 k on the Q1/Q2 gates; nets `PANEL_GPIO9`/`PANEL_GPIO10`).
- **Evidence:** ESP32-family internal weak pull-ups are ~30–80 kΩ (45 k typ). If the P4 enables one on GPIO9 or GPIO10 — plausible for an "unused" input, an IRQ line, or transiently in the ROM/bootloader — the gate divider sits at 3.3 V × 100/(100+45) ≈ 2.3 V (2.54 V at 30 k). The 2N7002's V_GS(th) is 1.0–2.5 V (typ ~1.6 V), so the FET turns on enough to sink the ~330 µA supplied by R1/R3 (10 k): EN held low = stuck in reset; IO9 held low = download mode at boot. That defeats exactly the property the Task 7 I1 fix was built for ("low, floating or unpowered = normal boot") — a pulled-up panel pin is none of those, but it isn't a deliberate drive either.
- **Fix:** drop R2/R4 to 10 k (gate ≤ 0.83 V even against a 30 k pull-up) or 4.7 k (≤ 0.45 V, more margin). Costs the panel 0.3–0.7 mA when it deliberately drives high — negligible through the panel's 0 Ω links. Keep the spec §9 "test the panel's cold-boot pin states" bench item; the fix just makes the answer not matter. Two-character edit in `gen_sch.py`, then regenerate and re-route.

## Minor

### M-1. The spec still describes the old boot/reset wiring; rev A inverted the polarity

Spec §6 says "GPIO9 → C3 EN and GPIO10 → C3 GPIO9, each through a series resistor, with pull-ups" (implicitly active-low). Rev A uses open-drain MOSFET stages, **active HIGH**. The ledger records the change, but the spec is what the MESHtop flasher and buyer docs will be written against.
**Fix:** update spec §6 (and the §9 strap-pin risk row) to the as-built scheme.

### M-2. On USB bench power with no panel, the C3's RX (GPIO20) has no defined idle level

R9 pulls `PANEL_TX` up to `P3V3_PANEL` (`gen_sch.py`), a dead net without the panel, so U1 pin 19 floats. Harmless for flashing (that's over USB), but the UART1 companion link may chew noise frames on the bench.
**Fix:** no board change — enable the C3's internal pull-up on GPIO20 in the `Heltec_ct62_companion_radio_slot` env. (The back-feed reasoning for not tying R9/R10 to +3V3 is correct; don't change that.)

### M-3. The ledger says "Board 27 × 41.5 mm"; the outline is 28 × 41.5

`gen_pcb.py` sets X = −14…+14. Trivial, but the number may flow into the case design and the PCBWay quote.
**Fix:** correct the ledger text.

---

## Checked and correct (the focus list)

- **Footprint pin numbering vs datasheet:** Heltec's HT-CT62 pin map (top view) has pin 1 = 2.4G_ANT at bottom-left ascending to 11 = EN top-left, and 12 = VDD bottom-right ascending to 22 = LoRa_ANT top-right — exactly what `ct62_y()` in `gen_lib.py` generates, and `CT62_PINS` matches name-for-name on all 22 pins. The LoRa U.FL sits at the pin-22 corner, 2.4G at the pin-1 corner; both IPEX keep-outs and the bottom keep-out under pad 22 are in the right corners (confirmed in the `.kicad_pcb` zones).
- **UART direction:** panel TX (J9-1) → pin 19 RXD/GPIO20; pin 20 TXD/GPIO21 → R11 2.2 k → panel RX (J11-1). Crossed correctly, on the right slot pads (J1 pads 1 and 8).
- **USB:** A6/B6 → USB_DP → pin 18 = GPIO19 = USB_D+; A7/B7 → USB_DM → pin 17 = GPIO18 = USB_D−. Not swapped. USBLC6 flow-through pairs (1/6, 3/4) with VBUS on 5 are correct. CC1/CC2 get separate 5.1 k pull-downs, so C-to-C cables supply VBUS.
- **ESP32-C3 straps:** IO2 pulled up (R7), IO9 pulled up (R3 + button + Q2), EN RC (R1 + C5 + button + Q1). GPIO8 is NC on the board, but Heltec's pin map shows an **internal pull-up on GPIO8/LoRa_NSS**, so download-mode entry is safe without a board pull-up.
- **Power and back-feed:** LM66100 pinout confirmed (1 VIN, 3 /CE→GND, 6 VOUT); the panel path and the USB fuse→AP2112K→ideal-diode path OR into +3V3 with reverse blocking both ways; VBUS never touches 3V3 directly; UART pull-ups reference the panel's own rail; the C3's TX reaches the panel only through R11 (≤ ~1.5 mA injection into an unpowered panel, per the documented disposition).
- **Slot geometry and orientation:** J1 pads at 2.54 mm pitch, rows exactly 15.50 mm apart, pin 1 of both rows on the panel-edge side; J9 left / J11 right in top view matching the panel; header graphics on B layers with pads unmirrored. Rotated-180° insertion is electrically survivable (panel 3V3/GND land on shuttle NC and I²C-side pads — disturbs the panel's I²C while fitted, damages nothing); the pin-1 marking the spec accepts is present on both sides.
- **Manufacturability:** PCBWay-conservative rules embedded in the board (0.15/0.15 mm track/clearance, 0.6/0.3 via, 0.25 edge), 2 layers, all-SMD top with headers loose/DNP per the kit decision, silk ≥ 0.8 mm, band checkboxes + S/N field + "Contains FCC ID: 2A2GJ-HT-CT62" + CERN-OHL-P on bottom silk.

## Declined to judge

- **CT62 pad-row end margin** (rows-centred assumption): the datasheet dimension drawing isn't machine-readable here; the design already flags it TO BE CONFIRMED and gates on the open 1:1 fit test.
- **The slot pin table itself** (J9/J11 assignments, pin-1 end, panel-edge distance): taken from spec §4; the Elecrow EAGLE sources aren't in this repo. The spec's own multimeter check before ordering covers it.
- **Mechanical fit:** height vs panel parts and case, board outline vs the panel's neighbourhood — physical checks, already open in Task 6.
- **Panel 3V3 rail under a 22 dBm TX burst** — Task 4 bench gate, blocked on hardware arrival.
- **RF keep-out sufficiency / antenna compliance** — not judgeable without measurement; the FCC grant mismatch is already escalated from Task 5.
- **Freerouting trace quality beyond DRC** (USB pair skew already documented as accepted for full-speed USB).
