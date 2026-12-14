# CT62 Slot Shuttle Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A sellable plug-in board for the CrowPanel P4 wireless slot. It carries an HT-CT62 running MeshCore companion firmware over the slot UART, and MESHtop talks to it as a "Serial (slot)" radio.

**Architecture:** There are three deliverables that meet at one interface: MeshCore's companion serial framing (`'<'`/`'>'` start byte, 2-byte little-endian length, payload, 115200 8N1).
1. A MeshCore build target turns on the companion's existing hardware-serial interface on CT62 GPIO20/21.
2. MESHtop gets a UART implementation of its existing `bleradio::` link interface, with auto-detect of the slot pin pair.
3. A KiCad carrier board joins the two, plus a production flash-and-test script.

**Tech Stack:**
- MeshCore: PlatformIO, Arduino-ESP32, ESP32-C3.
- MESHtop: PlatformIO, ESP-IDF/Arduino on ESP32-P4, C++17, LVGL. Its `sim/` Makefile builds host tests.
- KiCad 8.
- Python 3.11 with pytest and the `meshcore` library for production tooling.

**Spec:** `2026-12-13-ct62-slot-shuttle-design.md`. Read it: sections 4, 5, 6 and 6a carry the pin facts.

## Global Constraints

- Slot: J9/J11 are 1×7 female sockets, 2.54 mm pitch, **row centers 15.50 mm apart**.
  - J9: 1=UART panel-TX, 2=SCK, 3=MISO, 4=MOSI, 5=3V3, 6=GND, 7=5V_W (unpowered).
  - J11: 1=UART panel-RX, 2=SCL, 3=SDA, 4=nc, 5=GPIO9, 6=GPIO10, 7=nc.
- Panel UART GPIOs: **V1.1 = TX 53 / RX 54**; **V1.2, V1.3, V2.0 = TX 27 / RX 28**.
- Shuttle power comes **only from J9-5 (3.3 V)**. Never connect USB VBUS to module 3V3 directly.
- CT62 UART0: **RX GPIO20, TX GPIO21**, 115200 8N1. USB D−/D+: GPIO18/19. Boot strap: GPIO9. EN.
- The CT62 TX LED (`P_LORA_TX_LED=18`) **must be disabled** in our build.
- Order the module variant **902–928 MHz** (US). The EU 863–870 variant is a build option on the same PCB.
- Frame limit: `MAX_FRAME = 176` bytes (MESHtop `linux/radio_link.h`).
- Silkscreen: "Contains FCC ID: 2A2GJ-HT-CT62", band checkbox (US/EU), serial-number field, pin-1 mark.
- Cost target: ≤ about $20 landed per assembled board at a 50-unit batch, excluding the antenna.
- Licenses: hardware **CERN-OHL-S v2** (was CERN-OHL-P until 2026-12-14); our firmware changes MIT-compatible.
- **Ask the maintainer before:** any upstream PR or issue (MeshCore, MESHtop), any order or quote submission, and flashing their devices other than the LoRa-Shuttle and the new boards.

## Review Focus

1. **Garbage or partial bytes on the UART** (the C3 booting, a ROM boot log at 115200 on UART0, or a mid-frame reset) → MESHtop resyncs at the next valid start byte and never hangs. Pinned in Task 2.
2. **A length field over 176 or a truncated frame** → the frame is dropped, counted, and the decoder resyncs. Pinned in Task 2.
3. **Empty slot or a dead radio** → MESHtop in serial mode shows "no radio", keeps retrying, and the UI and boot never block. Pinned in Task 3.
4. **Wrong pin pair for the board revision** → auto-detect tries 53/54 then 27/28 and settles on the one that answers. If neither answers, the manual setting wins. Pinned in Task 3.
5. **Panel GPIO9/10 low or floating at panel cold boot** → the C3 still boots into firmware, not download mode. Pinned in Task 4 (bench) and Task 9 (first boards).

---

### Task 1: MeshCore slot-companion build target

**Files** (fork of meshcore-dev/MeshCore at a MeshCore clone, branch `ct62-slot`):
- Modify: `variants/heltec_ct62/platformio.ini`
- Create: `firmware\README.md` (fork URL, branch, build commands)

**Interfaces:**
- Produces:
  - PlatformIO env **`Heltec_ct62_companion_radio_slot`**: companion over UART0, 115200, no BLE, no TX LED.
  - Env **`Heltec_ct62_companion_radio_slot_usbdebug`**: the same plus `-D ENABLE_USB_INTERFACE`, so a PC can drive it over USB for testing. MeshCore's `interface_manager` runs both interfaces.
  - Output `.bin` files used by Tasks 4, 8 and 9.

- [ ] **Step 1:** Clone the MeshCore fork and create branch `ct62-slot` from `main`. Record the base commit in `firmware/README.md`.
- [ ] **Step 2:** Add `[env:Heltec_ct62_companion_radio_slot]`:
  - extends `Heltec_ct62`
  - `build_unflags = -D P_LORA_TX_LED=18`
  - `build_flags` adds `-D SERIAL_RX=20 -D SERIAL_TX=21 -D MAX_CONTACTS=350 -D MAX_GROUP_CHANNELS=40`
  - `build_src_filter` adds `+<../examples/companion_radio/*.cpp>`
  - `lib_deps` matches the `Heltec_v3_companion_radio_usb` env's companion deps
  
  Add `_usbdebug` extending it with `-D ENABLE_USB_INTERFACE`.
- [ ] **Step 3:** Run `pio run -e Heltec_ct62_companion_radio_slot -e Heltec_ct62_companion_radio_slot_usbdebug`. Expected: both `SUCCESS`, no warning about an undefined `P_LORA_TX_LED`.
- [ ] **Step 4:** Check the companion source wiring:
  ```
  grep -n "SERIAL_RX" examples/companion_radio/main.cpp
  ```
  Expected: `companion_serial.setPins(SERIAL_RX, SERIAL_TX)` and `begin(115200)` are present on lines 310–315. HardwareSerial(1) is UART1 routed to GPIO20/21, which is fine on the C3.
- [ ] **Step 5 (when the LoRa-Shuttle arrives; ask the maintainer before flashing):**
  - Flash `_usbdebug` over the shuttle's USB.
  - Run `python -I -c "import asyncio; from meshcore import MeshCore; ..."` and call `send_appstart` / `self_info` over USB.
  - Expected: the radio name and public key come back.
  - Set the radio to 910.525 / 62.5 / 7 / 5.
- [ ] **Step 6:** Commit with the message `heltec_ct62: add slot companion (UART0) build targets`.

### Task 2: MESHtop serial frame codec (host-tested)

**Files** (fork of HamRadioDude/MESHTop at a MESHTop clone, branch `serial-slot`):
- Create: `src/core/serial_frame.h`, `src/core/serial_frame.cpp`
- Create: `sim/frametest/test_serial_frame.cpp`
- Modify: `sim/Makefile` (add a `frame-test` target, following the `logtest` and `nodetest` pattern)
- Modify: `linux/radio_serial.cpp` (use the shared codec instead of its private encode/decode; behavior unchanged)

**Interfaces:**
- Produces, in namespace `st`:
  - `std::vector<uint8_t> encodeFrame(const uint8_t *data, size_t len);` returns `'<'`, len&0xFF, len>>8, then the data. It returns empty if `len > MAX_FRAME`.
  - `class FrameDecoder { public: explicit FrameDecoder(size_t maxFrame = 176); bool push(uint8_t b, std::vector<uint8_t> &out); uint32_t dropped() const; void reset(); };`
    - `push` returns true when `out` holds one complete `'>'` frame payload.
    - Bytes before a `'>'` are skipped.
    - A length over `maxFrame` increments `dropped()` and resyncs.

- [ ] **Step 1: Write the failing tests** in `test_serial_frame.cpp`:
  - `encode_basic`: `encodeFrame({0x01,0x02})` == `{'<',0x02,0x00,0x01,0x02}`
  - `encode_too_long`: a 177-byte input gives an empty result
  - `decode_basic`: feeding `{'>',0x03,0x00,0xA,0xB,0xC}` yields exactly one frame `{0xA,0xB,0xC}`
  - `decode_skips_boot_noise`: `"ESP-ROM:esp32c3\r\n"` bytes followed by a valid frame yields one frame and `dropped()==0`
  - `decode_oversize_resync`: `{'>',0xB1,0x00}` (177) then a valid frame yields one frame and `dropped()==1`
  - `decode_split_bytes`: a valid frame fed one byte at a time across two buffers yields one frame
  - `decode_back_to_back`: two frames in one buffer yield two frames in order
  - `decode_zero_length`: `{'>',0,0}` yields one empty frame (MeshCore never sends one, but it must not wedge the decoder)
- [ ] **Step 2:** Run `make -C sim frame-test`. Expected: compile failure, because `serial_frame.h` is missing.
- [ ] **Step 3:** Implement `encodeFrame` and `FrameDecoder` in `src/core/serial_frame.{h,cpp}`. The decoder is a 4-state machine: WAIT_START, LEN_LO, LEN_HI, BODY.
- [ ] **Step 4:** Run `make -C sim frame-test`. Expected: all 8 tests PASS.
- [ ] **Step 5:** Switch `linux/radio_serial.cpp` to the codec, then run `make -C linux all ble-test`. Expected: the build succeeds and the existing BLE/serial harness tests pass, or are skipped exactly as before when `libsystemd-dev` is missing.
- [ ] **Step 6:** Commit with the message `core: shared MeshCore serial frame codec with resync`.

### Task 3: MESHtop P4 "Serial (slot)" radio link with pin auto-detect

**Files:**
- Create: `src/core/slot_probe.h`, `src/core/slot_probe.cpp` (pure logic, host-tested)
- Create: `src/device/uart_radio.cpp` (P4 only: an ESP-IDF `uart_driver` on UART2 implementing the `bleradio::` functions in `src/device/ble_radio.h`)
- Modify: `src/device/ble_radio.cpp` (dispatch by link type), `src/ui/ui_radio.cpp` (Radio link choice: Bluetooth / Serial (slot); a pin-pair setting Auto / V1.1 53-54 / V1.2+ 27-28), `src/device/store.cpp` (persist `radio_link`, `slot_pins`)
- Create: `sim/frametest/test_slot_probe.cpp`

**Interfaces:**
- Consumes: `st::encodeFrame`, `st::FrameDecoder` (Task 2), and the existing `bleradio::start/configure/poll/write` contract and `EvType` events.
- Produces:
  - `enum class SlotPins : uint8_t { Auto, V11_53_54, V12_27_28 };`
  - `struct PinPair { int tx; int rx; };`
  - `std::vector<PinPair> probeOrder(SlotPins s);`
    - Auto gives `{{53,54},{27,28}}`.
    - The fixed settings give only their own pair.
  - `class SlotProber { public: explicit SlotProber(SlotPins s, uint32_t perPairMs = 1500); PinPair current() const; bool onTick(uint32_t nowMs); void onFrame(); bool settled() const; bool exhausted() const; };`
    - `onTick` returns true when it's time to switch to the next pair.
    - `onFrame` is called on any valid frame and settles on the current pair.
    - `exhausted` means every pair was tried with no answer. The caller restarts after `retryMs = 5000` and posts `BE_DISCONNECTED("no radio in slot")`.
  - The probe stimulus is MeshCore's `CMD_APP_START` frame, the same bytes `core/companion.cpp` already sends first on BLE connect.

- [ ] **Step 1: Write the failing tests** in `test_slot_probe.cpp`:
  - `order_auto`: `probeOrder(Auto)` == `{{53,54},{27,28}}`
  - `order_fixed`: `probeOrder(V12_27_28)` == `{{27,28}}`
  - `settles_on_answer`: Auto, `onFrame()` at t=200 ms gives `settled()`, `current()=={53,54}`, and `onTick(5000)` returns false
  - `advances_when_silent`: Auto, `onTick(1600)` returns true and `current()=={27,28}`
  - `exhausted_then_reports`: Auto with no frames, `onTick(1600)` then `onTick(3200)` gives `exhausted()`
  - `fixed_never_switches`: `V11_53_54`, `onTick(10000)` does not change `current()`
- [ ] **Step 2:** Run `make -C sim frame-test`. Expected: FAIL, `slot_probe.h` missing.
- [ ] **Step 3:** Implement `slot_probe.{h,cpp}`.
- [ ] **Step 4:** Run `make -C sim frame-test`. Expected: the 6 probe tests and 8 codec tests PASS.
- [ ] **Step 5:** Implement `uart_radio.cpp`. It runs a FreeRTOS task:
  - Open UART2 at 115200 on `prober.current()`.
  - Send `CMD_APP_START` and feed rx bytes to `FrameDecoder`.
  - On the first frame, call `onFrame()` and post `BE_CONNECTED(<radio name from SELF_INFO>)`.
  - Once settled, forward frames to `postFrame` and drain `write()` frames with `encodeFrame`.
  - On a switch or retry, `uart_set_pin` to the new pair (no reboot).
  - Never block the UI thread. Queue full: drop and count, as `ble_radio.cpp` does.
- [ ] **Step 6:** Wire the settings UI and store, then build `pio run -e crowpanel_p4 -e crowpanel_p4_r3`. Expected: SUCCESS for both. The Bluetooth path is unchanged when `radio_link=ble`.
- [ ] **Step 7:** Commit with the message `p4: Serial (slot) radio link with pin-pair auto-detect`.

### Task 4: Bench integration gate (LoRa-Shuttle jumpered to the panel)

**Files:** Create `test\bench-2026-xx-xx.md` (results log).

**Interfaces:** Consumes the Task 1 `.bin`, the Task 3 MESHtop build, and the spec's slot table.

- [ ] **Step 1:** Confirm the LoRa-Shuttle's TX/RX header pins are GPIO21/20: continuity to the module pads, per the Heltec pin map.
- [ ] **Step 2:** Confirm the slot's pin 1 orientation on the maintainer's panel. With the panel powered and a meter, expect 3.3 V on J9-5 and GND on J9-6. Photograph it and record which end is pin 1.
- [ ] **Step 3:** Flash the shuttle with `Heltec_ct62_companion_radio_slot` (non-debug). Jumper J9-1 → shuttle RX, J11-1 ← shuttle TX, J9-5 → 3V3, J9-6 → GND. Flash MESHtop (Task 3) to the panel. **Ask the maintainer before flashing the panel**, and keep the current MESHtop 4.0.2 image for rollback.
- [ ] **Step 4:** Set MESHtop to Serial (slot), Auto. Expected:
  - status Connected within 3 s, auto-detect settles on 53/54;
  - contacts populate;
  - a #test message sent from the panel is heard by a fixed home station.
- [ ] **Step 5 (Review Focus 5):**
  - Cold-boot the panel 5 times with the shuttle attached. Expected: the C3 runs firmware every time (MESHtop connects).
  - Then wire panel GPIO9 → shuttle EN and GPIO10 → shuttle GPIO9 through 1 kΩ, with 10 kΩ pull-ups to 3V3 on the shuttle side, and repeat the 5 boots. Record each.
- [ ] **Step 6 (power):**
  - Panel at 100% brightness. Send 20 adverts at 22 dBm while scoping or metering J9-5.
  - Pass: no panel reset, no radio reset, 3V3 dip under 150 mV.
  - On fail: add 100 µF at the shuttle and retest, then 20 dBm, then 17 dBm, per the spec's decision rules. Record the outcome.
- [ ] **Step 7 (Review Focus 3):** Unplug the shuttle with MESHtop running. Expected: "no radio in slot" within 10 s, the UI stays responsive, and it reconnects within 10 s of replugging.
- [ ] **Step 8:** Commit the results log. **Gate:** Tasks 6–8 don't finalize until Steps 4–7 pass.

### Task 5: FCC grant and antenna verification

**Files:** Create `docs/fcc-notes.md` in the project.

- [ ] **Step 1:** From fccid.io or the FCC EAS record for **2A2GJ-HT-CT62**, record:
  - grant date;
  - rule parts;
  - frequency range (must include 902–928);
  - the modular type (single or limited);
  - the **approved antenna list with type and max gain**;
  - any host conditions;
  - the labeling text.
- [ ] **Step 2:** Pick the antenna and pigtail SKUs to bundle or recommend. Pass: same type, at most the granted gain, and a pigtail loss accounted for. Record part numbers and prices.
- [ ] **Step 3:** Record what Part 15B (host) requires before the first sale, SDoC or otherwise, and the "Contains FCC ID" placement. **Gate:** Task 7 silkscreen and the Task 10 docs use this text verbatim.
- [ ] **Step 4:** Commit with the message `docs: FCC modular grant + antenna notes`.

### Task 6: KiCad project, footprints, 1:1 fit test

**Files:**
- Create: `hardware/ct62-slot-shuttle.kicad_pro`, `.kicad_sch`, `.kicad_pcb`
- Create: `hardware/lib/shuttle.pretty/HT-CT62.kicad_mod`, `hardware/lib/shuttle.pretty/CrowPanel_Slot_2x1x7_15.50mm.kicad_mod`
- Create: `hardware/lib/shuttle.kicad_sym`
- Create: `LICENSE` (CERN-OHL-S v2) and `README.md` at the project root
- Initialize: `git init` at the project root, if it isn't a repo yet

**Interfaces:**
- Produces:
  - Footprint `HT-CT62`: 2×11 castellated pads at 1.27 mm pitch, 17.78 mm square body, from Heltec's datasheet drawing.
  - Footprint `CrowPanel_Slot_2x1x7_15.50mm`: two 1×7 2.54 mm THT male header rows, centers 15.50 mm apart, pin 1 per the Task 4 photo.
  - Symbol `HT-CT62` with pins named per Heltec (3V3, GND, EN, IO0–IO21 as exposed).

- [ ] **Step 1:** Draw both footprints. Put the datasheet page number and the dimension source in each footprint's description field.
- [ ] **Step 2 (the test):** Print the PCB at 1:1, both footprints only, and lay it on the panel's slot and on a real CT62 (the one on the LoRa-Shuttle). Pass:
  - the header holes line up with all 14 socket centers;
  - the CT62 outline and pads match within 0.2 mm.
  
  Record it with a photo.
- [ ] **Step 3:** Commit with the message `hw: footprints verified 1:1 against panel and module`.

### Task 7: Schematic and PCB layout

**Files:** Modify `hardware/ct62-slot-shuttle.kicad_sch` and `.kicad_pcb`.

**Interfaces:** Consumes the Task 6 footprints, the Task 4 results (capacitor size, TX power, strap resistor values), and the Task 5 label text.

- [ ] **Step 1:** Draw the schematic exactly per spec sections 6 and 6a:
  - J9-5 → module 3V3, with bulk capacitance (Task 4 value, minimum 22 µF + 100 nF); J9-6 → GND.
  - J9-1 → IO20; IO21 → J11-1.
  - J11-5 → 1 kΩ → EN; J11-6 → 1 kΩ → IO9; 10 kΩ pull-ups on EN and IO9; RC on EN per Espressif guidance.
  - RESET and BOOT buttons.
  - USB-C to IO18/19 with ESD protection (e.g. USBLC6-2SC6) and 5.1 kΩ CC pull-downs.
  - Bench power, if included: VBUS → polyfuse → LDO → diode-OR into 3V3 so it can never back-feed the panel.
  - SPI/I2C slot pins left unconnected, with no-connect flags.
- [ ] **Step 2:** Run ERC. Expected: 0 errors. Any warnings are justified in a schematic note.
- [ ] **Step 3:** Lay out the PCB:
  - headers on the bottom, module on top;
  - no copper or ground pour under the module's U.FL socket area per Heltec;
  - USB-C on a board edge;
  - height check against the V1.1 `.brd` part heights near J9/J11;
  - silkscreen per Global Constraints;
  - a keying or orientation mark that makes reversed insertion visibly wrong.
- [ ] **Step 4:** Run DRC with the chosen fab's rule set (PCBWay 2-layer standard). Expected: 0 errors, 0 unconnected.
- [ ] **Step 5:** Self-review against the spec checklist (§6, §6a, §9). Then dispatch a fresh reviewer with only the spec and the KiCad files. Fix its findings.
- [ ] **Step 6:** Commit with the message `hw: schematic + layout rev A`.

### Task 8: Fabrication package and quote

**Files:** Create `hardware/fab/revA/` (gerbers, drill, BOM `.csv`, CPL `.csv`, assembly drawing PDF).

- [ ] **Step 1:** Export the gerbers, drill, BOM (with manufacturer PNs; HT-CT62 902–928 as a "buy for me" or consigned line) and CPL.
- [ ] **Step 2:** Run the fab's online DFM and gerber viewer checks. Expected: no errors, and the module orientation is right in the assembly preview.
- [ ] **Step 3:** Price it: 5 prototypes and 50 units, both assembled, versus bare boards plus hand-soldered CT62. Compare against the ≤ $20 target and apply the spec's sourcing rule. Record it in `hardware/fab/revA/quote.md`.
- [ ] **Step 4:** **Ask the maintainer to approve and place the order.** Never submit an order ourselves.
- [ ] **Step 5:** Commit with the message `hw: rev A fab package`.

### Task 9: Production flash-and-test tool

**Files:**
- Create: `production/flash_and_test.py`, `production/units.csv` (header only)
- Create: `production/tests/test_flash_and_test.py`

**Interfaces:**
- Consumes: the Task 1 `.bin` path, `esptool`, and the `meshcore` Python library over the board's USB.
- Produces:
  - CLI: `python -I production/flash_and_test.py --port COMx --bin <path> --serial SN0001 [--band US|EU] [--skip-flash]`
  - Functions:
    - `parse_self_info(frame: bytes) -> dict` with keys `name`, `pubkey_hex`, `freq_mhz`
    - `record_unit(csv_path: str, row: dict) -> None` (appends; refuses a duplicate serial or pubkey)
    - `check_radio_params(info: dict, band: str) -> list[str]`, which returns its problems: US is 910.525/62.5/7/5; EU leaves it empty
    - `main(argv) -> int` (0 pass, 1 fail)

- [ ] **Step 1: Write the failing tests:**
  - `test_parse_self_info_fixture`: a captured SELF_INFO frame from Task 1 Step 5, stored as hex, gives the expected name and 64-hex pubkey
  - `test_record_unit_appends`
  - `test_record_unit_rejects_duplicate_serial`
  - `test_record_unit_rejects_duplicate_pubkey`
  - `test_check_params_us_ok`
  - `test_check_params_us_wrong_bw` returns `["bandwidth 250.0 != 62.5"]`
  - `test_main_fails_cleanly_when_port_missing` returns 1 with the message `port COM99 not found`
- [ ] **Step 2:** Run `python -I -m pytest production/tests -q`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement it.
  - Flash: `esptool --chip esp32c3 write_flash 0x0 <merged.bin>`.
  - Then connect via `MeshCore.create_serial(port)`, set the radio params for the band, read SELF_INFO, send a flood advert, and record the row with a timestamp and pass/fail.
- [ ] **Step 4:** Run the tests. Expected: 7 passed.
- [ ] **Step 5 (first rev A boards):** For each board:
  - Run the tool.
  - Confirm the home station logs the advert, using the existing `mcc_advert` table query from this project's notes.
  - Fit it to the panel and repeat Task 4 Steps 4–7 on one board.
  
  Record the results in `test/revA-bringup.md`.
- [ ] **Step 6:** Commit with the message `production: flash-and-test tool + rev A bring-up results`.

### Task 10: Buyer quick-start and upstream contributions

**Files:**
- Create: `docs/quick-start.md` (and an exported PDF)
- Modify: `firmware/README.md`

- [ ] **Step 1:** Write the one-page quick-start:
  - fitting it (with a pin-1 photo);
  - antenna and pigtail, using Task 5's approved list;
  - first flash and recovery over USB-C;
  - MESHtop: Settings → Radio link → Serial (slot);
  - the FCC labeling text from Task 5;
  - band variants.
  
  Test: the maintainer follows it cold on a fresh rev A board and every step works as written. Fix anything they trip on.
- [ ] **Step 2:** **Ask the maintainer** whether to open the upstream PRs:
  - MeshCore: the Task 1 env.
  - MESHtop: Tasks 2–3. Its CONTRIBUTING.md is followed, and the PR includes the sim tests.
  
  Open them only on the maintainer's yes.
- [ ] **Step 3:** Commit with the message `docs: quick-start + firmware notes`.
