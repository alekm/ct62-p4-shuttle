# FCC and antenna notes (Task 5)

Source: FCC ID 2A2GJ-HT-CT62 grant and exhibits (fccid.io, read 2026-12-13).

## What Heltec's modular grant covers
- Single Modular Approval, Part 15C, grant dated 2024-09-13 (TCB: Eurofins).
- LoRa as **DTS: 500 kHz bandwidth, 903–914.2 MHz, 8 channels**, 0.0172 W
  (about 12.4 dBm) average conducted. A second application covers a hopping
  (DSS) mode at 902.3–914.9 MHz, 0.0161 W.
- Same grant also covers BLE (3 mW) and Wi-Fi 2.4 GHz (29.6 mW).
- Tested antenna: Honant H1C75F1D167A internal spring, 868–915 MHz,
  **1 ±0.5 dBi** (report says 1.1 dBi), linear, omni, 33 mm 1.13 mm pigtail to I-PEX.
- Grant condition: max antenna gain **3.0 dBi**; "Only those antenna(s) tested
  with the device or similar antenna(s) with equal or lesser gain may be used";
  20 cm separation from people; host integrator must follow KDB 996369.
- Host label: "Contains FCC ID: 2A2GJ-HT-CT62".

## The problem for a sold, pre-flashed product
MeshCore's US settings are a single fixed channel at 62.5 kHz bandwidth and
default to 22 dBm. That matches neither mode Heltec tested: it is not 500 kHz
DTS and does not hop. It is also roughly 10 dB above the granted power. So a
unit **shipped running MeshCore companion firmware is not covered by the
module grant**, and a single-channel 62.5 kHz transmitter at that power does
not fit any Part 15 rule. This is true of every pre-flashed MeshCore and
Meshtastic device on the market. Vendors sell them as dev boards, and the
operator's configuration is the operator's responsibility.

Licensed hams operating under Part 97 are a different case (902–928 MHz is a
ham band, and amateur equipment needs no certification). That's how the
project's own test mesh runs.

## Decision (2026-12-13): option 1, dev kit
"devkit it is. must be flashed by the consumer." Boards ship **without MeshCore**.
The production test may run firmware on the bench, but each unit is erased
before it ships. The buyer flashes MeshCore and owns the configuration. The
quick-start carries the "Contains FCC ID" label text and a compliance note.

## Options considered
1. **Sell as a dev board or kit,** like Heltec, RAK and Elecrow do: board
   shipped blank or with a test image, and the buyer flashes and configures
   it. "Contains FCC ID" label and a compliance note in the quick-start.
   Lowest effort; same posture as the rest of the market.
2. **Market to licensed amateurs** (Part 97). Ships pre-flashed, with a
   "for licensed amateur radio use" statement. Narrower market.
3. **Own certification.** Lab testing plus a firmware mode that fits a rule
   (500 kHz DTS, or hopping). MeshCore doesn't do either, so this means a
   MeshCore fork. Thousands of dollars; not justified for a small run.

The hardware is the same under all three options, so this does not block the
board design (Tasks 6–8).

## Antenna choice
- Bundle a **915 MHz SMA whip of 3 dBi or less** (a monopole or sleeve dipole,
  "similar" to the tested monopole), plus a U.FL-to-SMA bulkhead pigtail
  (1.13 mm, ≤15 cm). That's inside the grant's antenna limit under option 1.
- Higher-gain antennas (5–8 dBi, like a fixed repeater's) are fine for Part 97 use but
  must not be **bundled** with a Part 15 product.
