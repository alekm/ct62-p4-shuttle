# CT62 Slot Shuttle: design

**Date:** 2026-12-13
**Status:** APPROVED by the maintainer 2026-12-13 (including Claude's proposed cost target and licensing)

## 1. What this is and why

A small plug-in board for the **wireless slot** on the Elecrow CrowPanel Advanced 7" ESP32-P4. It carries a Heltec **HT-CT62** module: an ESP32-C3 and an SX1262 LoRa radio in one solder-down can.

- The C3 runs **stock MeshCore companion firmware**, so the board is a self-contained MeshCore radio with its own identity and settings.
- The panel keeps running **MESHtop** (MIT). MESHtop talks to the radio over the slot's serial line instead of over Bluetooth to a separate device, the way stock MESHtop pairs with a companion radio today.

**Why:**
- Put the radio *inside* the laser-cut acrylic case, with one USB cable and no dongle.
- Avoid running MeshCore on the P4 itself. That path exists (the kgiannadakis GPL-3 firmware with Elecrow's bare SX1262 slot module), but it replaces MESHtop.
- Make something buildable more than once, and possibly sellable to other mesh users.

## 2. Goals, non-goals, anti-goals

**Goals**
1. Plugs into the slot with no modification to the panel: no soldering, no fitting missing parts.
2. Works on every panel revision (V1.1, 1.2, 1.3, 2.0). The slot is physically and electrically identical across all of them; see section 4.
3. Runs stock MeshCore built for the CT62. Only a new build target is needed (a serial companion on the slot UART), not a port.
4. MESHtop gets serial-radio support, contributed upstream as a pull request.
5. The antenna mounts on the case wall (SMA) and connects to the module by a pigtail.
6. The radio can be flashed from a PC without opening the case. Later, the panel itself can flash it.
   - The reference acrylic case is laser-cut, so **the case is designed around the shuttle**: a USB-C cutout lines up with the shuttle's USB-C, plus an SMA bulkhead hole. (Claude's call)

7. **Designed to sell from v1** (2026-12-13: "if it's worth doing, it's worth overdoing"). See section 6a.

**Non-goals (v1)**
- GPS, battery, sensors, or a display on the shuttle.
- Wi-Fi or Bluetooth use on the C3. The radio is serial-only to the panel.
- Supporting other panels (the 5" and 9" P4s may share the slot, but they are unverified and out of scope).

**Anti-goals** (a failure even if it works)
- Anything that requires MeshCore on the P4, or that breaks MESHtop's existing Bluetooth radio option.
- A board that only fits V1.1.
- Its own RF layout (matching network, antenna trace). The module's U.FL socket is used instead.

## 3. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| **A** | **HT-CT62 module on a small carrier board** | Firmware is nearly free (MeshCore `heltec_ct62` target exists). The module has its own U.FL antenna socket, so there is no RF layout. Risk: sourcing the module for assembly. | **Chosen** |
| B | Separate ESP32-C3-MINI plus an SX1262 module (e.g. Ebyte E22-900M22S) | Common parts JLC likely stocks. Bigger board, more routing, and a new MeshCore board definition. | Fallback if A can't be sourced |
| C | Bare C3 and SX1262 chips | Full RF design. Beyond what we can lay out reliably. | Rejected |
| D | Elecrow's bare SX1262 slot module, MeshCore on the P4 | No custom PCB, but MESHtop is lost. | Rejected (anti-goal) |
| E | nRF52840 + SX1262 module (Elecrow nRFLR1262) | Lower power, BLE. Not a C3, and it's a different footprint and family. | Possible future variant |

The maintainer chose A.

## 4. The slot, from Elecrow's EAGLE source (verified)

Source: `Elecrow-RD/CrowPanel-Advanced-7inch-ESP32-P4-...` repo, `Eagle_SCH&PCB/{1.1,1.2,1.3,2.0}/*.sch` and `.brd`, parsed directly. Local copies are in the session scratchpad under `p4sch/`.

**Connectors:** J9 and J11, two **1×7 female sockets, 2.54 mm pitch**, SMD, about 5 mm tall (`H7-2.54-18.28X2.5X5MM`).
- Row centers are **15.50 mm apart**. This is *not* a multiple of 2.54, so a perfboard won't fit; a PCB has to place the rows exactly.
- Both rows are rotated 270° on the panel, with their pin 1 ends on the same side.

| Pin | J9 | J11 |
|---|---|---|
| 1 | UART TX from panel (22 Ω series resistor) | UART RX into panel (22 Ω series resistor) |
| 2 | SPI SCK (GPIO8) | I2C1 SCL (3.3 V) |
| 3 | SPI MISO (GPIO7) | I2C1 SDA (3.3 V) |
| 4 | SPI MOSI (GPIO6) | not connected |
| 5 | 3.3 V (through a 0 Ω part from the main 3.3 V rail) | GPIO9 (0 Ω) |
| 6 | GND | GPIO10 (0 Ω) |
| 7 | 5 V_W, **not powered**: L4 is not fitted on any revision | not connected |

The panel-side GPIO behind the UART pins depends on the revision:

| Revision | J9-1 (panel TX) | J11-1 (panel RX) |
|---|---|---|
| V1.1 (first test panel) | GPIO53 | GPIO54 |
| V1.2, V1.3, V2.0 | GPIO27 | GPIO28 |

On V1.2 and later, Elecrow's own SX1262 module uses GPIO27/28 as IRQ and RESET. That doesn't matter here, because our board never exposes the radio's control pins to the panel.

**The shuttle uses:** 3.3 V, GND, the UART pair, and GPIO9/10 (optional, for panel-driven flashing). SPI and I2C are left unconnected on the shuttle, which keeps them free for the panel.

## 5. The module (HT-CT62)

- ESP32-C3FH4 (4 MB flash) and SX1262, 17.78 × 17.78 × 2.8 mm.
- 2 × 11 castellated pads at 1.27 mm pitch.
- **Onboard IPEX 1.0 (U.FL) LoRa antenna socket.**
- TX power 21 ±1 dBm.
- Order the **902–928 MHz** variant. Heltec lists it from $8.90.
- Inside the module, the radio is already wired to the C3, so those signals never reach our board. MeshCore's `heltec_ct62` target uses these internal pins: SCK 10, MISO 6, MOSI 7, NSS 8, BUSY 4, RESET 5, DIO1 3, DIO2 as RF switch, TCXO 1.8 V.
- Pins we route out from the module: 3V3, GND, EN, GPIO9 (boot strap), GPIO20/21 (UART0 RX/TX), GPIO18/19 (native USB D−/D+).
- **The exact pad numbering comes from Heltec's datasheet pin map**, which is an image on the product page; the HT-CT62 datasheet is on resource.heltec.cn. The builder must get the footprint from that drawing, not from this document.
- MeshCore's CT62 target uses GPIO18 as a TX LED. Because GPIO18 is a USB pin on our board, our build target must turn that LED off.

## 6. The board (decided)

- **2-layer PCB.** Two 1×7 2.54 mm **male** pin headers on the underside, rows 15.50 mm apart, mating J9/J11. The CT62 sits on top.
- **Power (rev A.1):** a TPS2116 priority power mux feeds the module.
  - VIN1 (priority) = panel 3V3 from J9-5; VIN2 = USB 5 V → 500 mA polyfuse → AP2112K 3.3 V LDO. GND from J9-6.
  - The mux blocks reverse current on both inputs: the shuttle never back-feeds the panel's rail or USB.
  - Switchover from the panel to USB happens when the panel rail falls to 2.54–3.06 V (worst case, 180k/100k 1 % divider on PR1).
  - 100 k pull-downs hold the panel rail and VBUS at 0 V when nothing drives them.
  - Bulk capacitance near the module: 22 µF + 100 nF.
  - **Layout (rev A.2):** the mux output reaches U1.12 on a hand-routed 0.5 mm trunk on B.Cu (≤ 42 mm; necks only within 1 mm of the mux pads). Every supply path, from source to each IC supply pin and decoupling cap, is ≥ 0.35 mm. Each buffer supply pin has its own 100 nF right beside it (C7/C8 at U7, C9/C10 at U6). Each IC supply pin's nearest cap is ≤ 3 mm of copper away (≤ 6 mm at U1.12). That includes U4's USB input (VIN2), which has its own 1 µF (C11). The **ground** half of each loop is measured too, over real ground copper on both layers, from each IC's ground pin to its caps' ground pads: ≤ 10 mm for logic decoupling (the buffers' 100 nF, the module's 100 nF), ≤ 12 mm for the power-path input and output caps (LDO: C3/C4; mux: C6/C11), ≤ 15 mm to the 22 µF bulk cap, and ≤ 15 mm from the ESD clamp to the USB-C ground. These are project regression limits set against this layout, not derived from a standard; C11's return is 10.5 mm, which is why the power-path class is 12 mm. The first-article test still scopes U4 VIN2 against U4 ground during handoff. A supply-path trace may be narrower than 0.35 mm only within 1 mm of a pad, and never below 0.20 mm. VBUS and the fused VBUS count as supply paths.
  - Peak TX current is about 120–170 mA at 22 dBm. See the risk in section 9.
- **Serial**, crossed over, through two SN74LVC1T45 single-bit buffers (rev A.1):
  - Panel TX (J9-1) → buffer → C3 RX (GPIO20).
  - C3 TX (GPIO21) → buffer → panel RX (J11-1).
  - Both sides are 3.3 V; the buffers are there for **isolation**, not level shifting. Each buffer's ports go Hi-Z when either rail is off, so a powered panel can't feed an unpowered radio through its RX pin, or the reverse.
  - 10 k idle-high pull-ups on each side, each to its own side's rail.
- **Flashing, two paths:**
  1. **USB-C on the shuttle**, wired to the C3's native USB (GPIO18/19). This is the main path: flash and recover it from a PC.
     - USB 5 V never touches the module's 3.3 V directly: it goes fuse → LDO → mux VIN2 (see Power). D+/D− have a TPD2E2U06 ESD clamp (to GND only, no VBUS pin).
     - **Layout (rev A.2):** D+/D− are hand-routed as a coupled pair. The A/B contacts join at the connector, the lines run *through* the clamp's pads, and the pair runs on B.Cu under solid top-side ground to the module. Each line is ≤ 40 mm, with ≤ 3 mm skew, for both plug orientations. These are planar routing targets: vias count as zero length. On the HRO 2020 land (rev A fab fix), planar D+/D− totals are 36.46 / 38.17 mm for orientation A and 38.24 / 36.84 mm for B. Counting 1.6 mm per layer change: A is 39.66 / 44.57 mm and B is 41.44 / 40.04 mm (the shorter USB-C pads moved where the pair's track starts, not the copper route). At full speed (12 Mbps, ≥ 4 ns edges), 5 mm of skew is about 30 ps, which doesn't matter. Wherever the pair crosses a gap in its reference ground, ground stitches on both sides keep the return path within the gap + 10 mm. That includes a gap whose edge falls inside a breakout or via exclusion. Unreferenced pair copper that runs into the pair's own layer change, with no ground on one side to bridge, is limited to 1 mm outside the exclusions (reported, not failed, up to that). Each physical VBUS contact on the USB-C connector must reach the fuse at supply width. No copper but GND is on the top layer under the USB-C shell.
     - It faces a case edge, and the case gets a matching cutout (goal 6).
  2. **Panel-driven (rev A.1, active HIGH, ships disabled):** panel GPIO9 → solder jumper JP1 → 2N7002 → C3 EN; panel GPIO10 → JP2 → 2N7002 → C3 GPIO9 (boot). Panel pin **HIGH = hold in reset / boot mode**; low or floating = run.
     - JP1 and JP2 are normally **open** as shipped, so the panel can't touch reset or boot at all. 10 k gate pull-downs sit on the MOSFET side of each jumper.
     - A buyer who wants future MESHtop-driven reflashing (esp-serial-flasher over the UART) bridges both jumpers with solder.
     - The C3 straps keep their own 10 k pull-ups to 3.3 V (EN, GPIO9, GPIO2); EN also has a 1 µF RC delay.
- **Buttons:** small RESET (EN) and BOOT (GPIO9) tactile buttons.
- **LEDs:** none required. One optional status LED on a free GPIO, builder's call.
- **Antenna:** U.FL on the module → IPEX-to-SMA bulkhead pigtail → SMA on the acrylic case wall. No RF copper on our board. Keep ground and copper pours out from under the module's antenna socket area per Heltec's guidance.
- **Mounting:** the headers carry the board. Add one M2 or M3 hole if it can line up with something on the panel; builder's call.
- **Assembly:** PCBWay (they source parts from anywhere) or Elecrow. JLC only if LCSC stocks the CT62. The order is the maintainer's.

## 6a. Product requirements (because it will be sold)

- **FCC: use the module's own certification.**
  - The HT-CT62 is filed as a modular transmitter under **FCC ID 2A2GJ-HT-CT62**: Heltec's 2024 request letter says it was tested standalone, with Category I labeling.
  - Before layout is final, confirm all of these from the grant itself:
    - that the grant was issued and covers the 902–928 MHz variant;
    - the rule part it was tested under;
    - the **approved antenna types and maximum gain**, because our U.FL pigtail and external SMA antenna must stay within them;
    - any host-integration conditions.
  - Our board must not alter the module's RF path.
  - The board, or the product label and quick-start, carries **"Contains FCC ID: 2A2GJ-HT-CT62"**.
  - The bundled or recommended antenna must match the grant's antenna list.
  - The product still needs Part 15B unintentional-emitter compliance as a host device. For a small kit this is usually a supplier's declaration of conformity (SDoC), not a lab grant. Confirm what's required before the first sale.
- **Works in any enclosure, not only the reference case.**
  - USB-C on a board edge.
  - The antenna leaves by the module's U.FL socket, so buyers choose a direct SMA pigtail or a bulkhead.
  - Board height is kept low (target: shuttle plus module no taller than the panel's tallest nearby part); the builder confirms from the V1.1 `.brd`.
  - The reference laser-cut case is one accessory, not a requirement.
- **Regions:** the same PCB with a different module variant (902–928 for the US, 863–870 for the EU) as a build option. The silkscreen has a band checkbox.
- **Cost target** (Claude's proposal; the maintainer to confirm or change): **about $20 or less landed per assembled board at a 50-unit batch**, excluding antenna and pigtail.
- **Ruggedness:** ESD protection on the USB-C data lines, a reverse-insertion key or a clear pin-1 marking so it can't be fitted backwards, and a polyfuse or current limit on any USB-to-3.3 V bench-power path.
- **Production flash and test:**
  - A one-command script flashes the firmware over USB-C and reads back the node's public key, to record against a **serial number** (silkscreen field or QR code).
  - A quick RF check: the unit transmits an advert, and a known receiver (e.g. a fixed home station) logs its SNR.
  - Pass or fail is recorded per unit.
- **Buyer documentation:** a one-page quick-start covering fitting it, the antenna, flashing, choosing "Serial (slot)" in MESHtop, and FCC labeling. Kept with the design files.
- **Licensing** (Claude's proposal): hardware files under **CERN-OHL-S v2** (strongly reciprocal; changed from CERN-OHL-P on 2026-12-14 so modified boards publish their sources); firmware changes MIT-compatible to match MESHtop and MeshCore.

## 7. Firmware

- **Radio (MeshCore):** a new PlatformIO environment based on `variants/heltec_ct62`, building `examples/companion_radio` with the serial interface on **UART0 (GPIO20/21) at 115200 baud** instead of BLE, and the TX LED disabled.
  - Name the target something like `Heltec_ct62_companion_radio_uart_slot`.
  - Upstreaming it to MeshCore is optional. Ask the maintainer before opening any pull request or issue.
- **Panel (MESHtop):** add a "Serial (slot)" radio option next to Bluetooth.
  - It opens a UART on the right pair of pins (53/54 or 27/28) and speaks the same MeshCore companion protocol MESHtop already uses over BLE.
  - Pin pair: auto-detect by trying both, or a setting. Builder's call, but auto-detect is preferred.
  - Contribute it upstream to HamRadioDude/MESHTop (MIT). Ask the maintainer before opening the pull request.

## 8. Build order

1. **Prove it on the bench first,** with no PCB, using the LoRa-Shuttle board already in the mail (the same CT62 module). According to its examples repo (allexoK/Lora-Shuttle-examples), it flashes over the C3's native USB (Arduino "CDC on boot") and breaks out TX/RX pins. Confirm the TX/RX pins are GPIO21/20 when it arrives.
   - Flash it with the UART-companion build.
   - Wire its UART, 3.3 V and GND to the panel's slot with jumpers.
   - Get MESHtop talking to it.
   
   This validates the firmware, the MESHtop change, the pinout and power, and it de-risks everything except the PCB itself.
2. Footprint and schematic in KiCad.
3. PCB layout, then a review, then order **5 boards** with assembly (or bare boards plus a hand-soldered module for the first spin).
4. Fit check in the panel, power test with a TX burst, then integration into the case.

Expect one or two board revisions.

## 9. Risks and how to check them

| Risk | Check |
|---|---|
| The panel's 3.3 V rail can't supply a ~120 mA TX burst cleanly (the main buck is an MT3406-class part; headroom unverified) | Bench step 1: watch for brownouts or resets during a 22 dBm TX with the panel running at full brightness. If it's marginal, add more bulk capacitance, or lower TX power to 20 dBm. |
| Pin 1 orientation of the slot misread | Confirm from a photo of the real panel and a multimeter (3.3 V on J9-5, ground on J9-6) before ordering. |
| Sockets too short or the module too tall for the case | Measure the clearance between the panel's back and the case's back panel. |
| CT62 sourcing for assembly | Get a PCBWay quote with the CT62 as a customer-sourced or buy-for-me part before finishing the layout. Fall back to approach B. |
| C3 strap pins: the panel's GPIO9/10 at boot could reset the C3 or put it in download mode | Rev A.1: JP1/JP2 ship open, so the panel can't reach the straps. Only buyers who bridge them need the panel to hold GPIO9/10 low (or Hi-Z) at boot; the 10 k gate pull-downs make Hi-Z safe. Test the panel's cold-boot pin states before documenting the bridge. |
| MESHtop maintainers decline the serial option | Keep a fork; the radio side is unaffected. |
| The TPS2116's priority switchover is only specified with VIN2 ≥ 1.6 V; behaviour with USB absent is unverified (rev A.1 review G6) | First article: sweep the panel rail with USB on and off, idle and transmitting, and scope U1.12 and EN. Use the real A.1/A.2 shuttle; the LoRa-Shuttle can't exercise U4. |

**Decision rules** (Claude's calls):
- **Sourcing.** If PCBWay or Elecrow can't buy the CT62, or buying it adds more than about 2 weeks, order the boards **without** the module and hand-solder our own CT62s. Castellated 1.27 mm pads are hand-solderable. Approach B is only a fallback if the CT62 itself becomes unobtainable.
- **Power.** If 22 dBm browns out the panel's 3.3 V even with added bulk capacitance, run at 20 dBm. If 17 dBm still isn't clean, stop and revisit: a 5 V feed means fitting L4 on the panel, which breaks goal 1, so that becomes the maintainer's decision.
- **Later panel revisions.** For v1, the schematic check across V1.2/1.3/2.0 counts as verification, because the slot nets and parts are identical in Elecrow's EAGLE files. Test on real hardware when anyone with a newer panel is available. MESHtop's auto-detect falls back to a manual setting.

## 10. Left to the builder

- Pad-level footprint from Heltec's drawing.
- Capacitor values, resistor values, and button and USB-C part choices.
- Board outline and size, as long as it clears the panel's nearby parts. Check the V1.1 `.brd` around J9/J11.
- Whether USB powers the shuttle on the bench.
- Optional LED and mounting hole.
- Firmware naming and code structure in both projects.
