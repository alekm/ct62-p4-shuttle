# Firmware

## Radio (MeshCore on the HT-CT62)

- Upstream: https://github.com/meshcore-dev/MeshCore, base commit `0ec90837` (2026-12-10)
- Environment: `Heltec_ct62_companion_radio_slot` in `variants/heltec_ct62/platformio.ini`
  - companion over UART1, GPIO20 RX / GPIO21 TX, 115200 8N1 (to the panel slot)
  - companion over native USB CDC (GPIO18/19), for flashing, setup and production test
  - TX LED removed (GPIO18 is a USB pin)

Build:

    pio run -e Heltec_ct62_companion_radio_slot

Output: `.pio/build/Heltec_ct62_companion_radio_slot/firmware.bin`. The production tool merges it with the bootloader and partitions using `esptool merge_bin`.

No upstream PR yet: it goes upstream after the first prototypes are proven (plan Task 10).

## Panel (MESHtop)

See plan Tasks 2-3. Upstream: https://github.com/HamRadioDude/MESHTop.

## Patches in this repo
The firmware changes live here as `git format-patch` files until they go upstream.
- `meshcore-patches/`: apply on MeshCore `0ec90837` (`git am meshcore-patches/*.patch`).
- `meshtop-patches/`: apply on HamRadioDude/MESHTop `6ba7306` (`git am meshtop-patches/*.patch`).

Working branches: MeshCore `ct62-slot` and MESHTop `serial-slot`. Re-export after new
commits with `git format-patch <base>..<branch> -o <dir>`.
