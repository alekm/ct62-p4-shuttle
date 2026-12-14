# 1:1 fit test

`fit-test-1to1.pdf` is generated from the production board (`tools/make_fit_test.py`): the real outline,
the slot pins (J1), the USB-C connector (J2) and the stock HT-CT62 land (U1), exactly where they sit on the
board you'd order. `make_fit_test.py --check` fails if the board moves and the fit test isn't rebuilt.

1. Print `fit-test-1to1.pdf` at **100% / actual size**. Turn off "fit to page".
2. Measure the 50 mm scale bar. If it isn't 50.0 mm (±0.3), fix the print scale first.
3. **Slot:** cut along the board outline. Lay it over the panel's wireless slot, printed side up, with
   the USB-C end at the panel edge. Push a pin or a header through the holes: all 14 must land in socket
   centres (square pads = pin 1 of each socket, matching the panel's pin-1 marks).
4. **Panel edge:** the USB-C mouth should sit at the panel edge (about 0.5 mm proud of the board outline).
5. **Speakers:** with the paper in place, check the outline clears the speaker positions (and anything else
   on the panel near the slot). If you fit the speakers, fit the shuttle first and confirm the speaker
   still drops into place below it. The quick-start will say the same.
6. **CT62:** lay the real module (on the LoRa-Shuttle) over U1, pin 1 at the dot. Each castellation must
   sit on its pad, within 0.2 mm.
7. Take a photo of each and save them here as `slot-fit.jpg`, `edge-fit.jpg` and `ct62-fit.jpg`.
