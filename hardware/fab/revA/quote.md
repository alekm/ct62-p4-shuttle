# CT62 Slot Shuttle rev A — fab package and quote

Package built by `tools/export_fab.py`, checked by `tools/check_fab.py --selftest` (both run at the end of `tools/route.sh`).

| File | What it is |
|---|---|
| `ct62-slot-shuttle-revA-gerbers.zip` | 9 Gerber layers (silk clipped by mask: `--subtract-soldermask`), plated + non-plated Excellon drill (no Gerber job file: its finish/size fields contradict the order) |
| `gerbers/` | the same files unzipped, plus drill maps (PDF) |
| `bom.csv` | 18 lines, 38 placed parts (37 + U1), manufacturer part numbers, LCSC numbers, alternates, notes |
| `cpl.csv` | placement for the 38 parts plus fiducials FID1–3: KiCad absolute coordinates, mm, Y up (same origin as the Gerbers), rotation in degrees |
| `assembly-top.pdf`, `assembly-bottom.pdf` | assembly drawings: pad outlines with pin numbers, references, the slot header J1 left off (not assembled) |

## Fab settings to request (PCBWay)

- 2 layers, FR-4, 1.6 mm, 1 oz copper, 28.0 × 41.5 mm.
- **Matte black** soldermask, white silkscreen, **ENIG** finish (flat pads for the 0.5 mm-pitch USB-C and SOT-583).
- Mask dams: smallest copper gap between distinct pads is 0.23 mm, giving a 0.13 mm dam at 0.05 mm expansion. Ask PCBWay to confirm they keep dams at that size in matte black; if not, fall back to green.
- Assembly: top side only, 37 SMT placements plus U1.
  - **J2's four plated shell legs: hand-solder and inspect** (the stencil has no paste on them).
  - **Do not assemble J1** (both 1×7 rows, J1.1–J1.14). Supply two loose 1×7 2.54 mm male header strips per board; they mount 15.50 mm apart, and the buyer solders them.
  - **JP1/JP2**: bare solder jumpers. No paste, leave open.
  - **Check pin 1 / orientation** of U1, U2, U3, U4, U6, U7, Q1, Q2 and J2 against `assembly-top.pdf`.
  - Vias are tented. Don't open up or gang-relieve the mask at J2 or U4 without asking first.
- CPL origin: KiCad absolute, mm, Y up. If PCBWay wants the board's lower-left corner as (0, 0): X − 86.0, Y + 129.0. Rotations are KiCad's; −90 is the same as 270.
- U1 is the **HT-CT62-HF** (sub-GHz high band, for US 902–928 MHz). "Buy for me" from Heltec, or consigned; it isn't stocked at LCSC. Heltec's datasheet (Rev 1.1, Table 3.4) lists US915 902–928 MHz as model **HT-CT62-HF**; on Heltec's store it's the **902~928MHz** band option, SKU **ZC-141-915**, $8.90 each (2026-12-14). Don't substitute the LF version (470–510 MHz).
- Switches are the **KMR221NGLFS** (NG = no ground pin; the land has 4 pads). C&K's low-current (ULC) version is preferred if PCBWay can get it, since the pull-ups give only 0.33 mA through the contacts.

## Parts cost per board (LCSC list prices, 2026-12-13, at the 50-board break, U1 excluded)

| Line | Parts | Approx. |
|---|---|---|
| Passives (22 µF, 5 × 100 nF, 5 × 1 µF, 15 resistors) | 26 | $0.10 |
| F1 polyfuse | 1 | $0.05 |
| J2 USB-C (HRO TYPE-C-31-M-12, footprint per HRO's 2020-12-08 drawing) | 1 | ~$0.20 (price not shown; typical) |
| Q1, Q2 2N7002 | 2 | $0.03 |
| SW1, SW2 KMR221NGLFS | 2 | **≈ $0.75** |
| U2 ESD, U3 LDO, U4 mux, U6/U7 buffers | 5 | $0.90 |
| **Total without U1** | | **≈ $2.05** |

The two C&K switches are about a third of the parts cost.

**Stock at LCSC (2026-12-13):** KMR221NGLFS 0, KMR211NGLFS 6, TPD2E2U06DCKR 0. PCBWay also sources from DigiKey and Mouser. The BOM gives alternates: KMR211NGLFS, and TI's TPD2E2U06QDCKRQ1, same SC-70 package.

**As built (PCBWay order, 2026-12-17):** U2 is Tech Public **TPD2E2U06DCKR-TP** (LCSC C5350871, $0.29), not the TI part, which was out of stock (PCBWay quoted it at $9.18). Same SC-70-3 package and pinout. `bom.csv` now lists it as the primary part, with the TI parts as alternates. Every other part was bought as listed. `assembly-upload/` holds the files as uploaded, with the original TI line.

## PCBWay instant price, bare boards (2026-12-13, public calculator, no files uploaded)

2 layers, 28 × 41.5 mm, 1.6 mm, TG150, 6/6 mil, 0.3 mm min hole, matte black, white silk, ENIG, 3–4 day build. "Final price is subject to our review."

| Qty | PCB | DHL to US | Per board (PCB only) |
|---|---|---|---|
| 5 | $74.24 | $26.55 | $14.85 + shipping |
| 50 | $84.67 | $26.55 | $1.69 + shipping |

## PCBWay instant price, assembly labour (2026-12-13, public calculator, no files uploaded)

Turnkey, single pieces, top side, 18 unique parts, 38 SMD, 0 BGA/QFP, 1 through-hole (J2 shell). Excludes the PCB and the parts. "Final price is subject to our review."

| Qty | Assembly | Per board |
|---|---|---|
| 5 | $29.00 (promo; list $166.09), DHL $28.95 shown as discounted | $5.80 |
| 20 | $177.00 | $8.85 |
| 50 | $206.92 | $4.14 |
| 200 | $387.46 | $1.94 |

Rough landed estimate without U1 (PCB + assembly + parts at ~$2.05/board plus attrition + one DHL shipment):
- 5 boards: ≈ $74 + $29 + ~$15 + $27 ≈ **$145, ≈ $29/board**
- 50 boards: ≈ $85 + $207 + ~$115 + $27 ≈ **$435, ≈ $8.70/board**

Add U1 (HT-CT62-HF) per board on top: Heltec's price, plus their shipping if consigned.

## Quote (to fill in from PCBWay)

| Option | Boards | PCB | Assembly | Parts | U1 | Total | Per board |
|---|---|---|---|---|---|---|---|
| Assembled, prototypes | 5 | | | | | | |
| Assembled, batch | 50 | | | | | | |
| Bare boards + hand-soldered CT62 | 5 | | — | | | | |

Target: ≤ about $20 landed per assembled board at 50 units, excluding the antenna.

**No order has been placed. The maintainer approves and places the order.**
