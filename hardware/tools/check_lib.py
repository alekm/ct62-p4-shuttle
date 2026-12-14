"""Load the generated footprints through KiCad's pcbnew and check them against the source numbers.
Run: "C:/Program Files/KiCad/10.0/bin/python.exe" tools/check_lib.py   (exit 0 = all checks pass)"""
import os, sys, pcbnew
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(HERE, "lib", "shuttle.pretty")
mm = pcbnew.ToMM
fails = []
def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)
def pads(fp): return {p.GetNumber(): (round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3), p) for p in fp.Pads()}

# U1 uses the stock RF_Module:Heltec_HT-CT62 footprint (checked by check_design/check_board F14).
sl = pcbnew.FootprintLoad(LIB, "CrowPanel_Slot_2x1x7_15.50mm"); S = pads(sl)
check(len(S) == 14, "slot has 14 pads")
for k in range(7):
    a, b = S[str(1 + k)], S[str(8 + k)]
    check(abs((b[0] - a[0]) - 15.50) < 1e-3 and abs(b[1] - a[1]) < 1e-3, f"slot J9-{k+1} and J11-{k+1} 15.50 mm apart, level")
    if k: check(abs((a[1] - S[str(k)][1]) - 2.54) < 1e-3, f"slot J9 pin {k}->{k+1} pitch 2.54")
check(all(abs(mm(p.GetDrillSize().x) - 1.0) < 1e-3 for p in sl.Pads()), "slot drills 1.0 mm")
check(S["1"][2].GetShape() == pcbnew.PAD_SHAPE_RECT and S["8"][2].GetShape() == pcbnew.PAD_SHAPE_RECT, "slot pin-1 pads square")
# USB-C: HRO TYPE-C-31-M-12 "RECOMMEND P.C.B LAYOUT", drawing dated 2020-12-08 (LCSC C165948), +-0.05 (fab reviews: Astra I2, Ergo I1).
# Pad widths stay narrowed (0.27 / 0.56) for the matte-black mask dams; everything else is the drawing.
u = pcbnew.FootprintLoad(LIB, "USB_C_HRO_TYPE-C-31-M-12_Narrow")
SIG = {"A5": -1.25, "A6": -0.25, "A7": 0.25, "A8": 1.25, "B5": 1.75, "B6": 0.75, "B7": -0.75, "B8": -1.75}
PWR = {"A1": -3.2, "B12": -3.2, "A4": -2.4, "B9": -2.4, "A9": 2.4, "B4": 2.4, "A12": 3.2, "B1": 3.2}
up = {}
for p in u.Pads(): up.setdefault(p.GetNumber(), []).append(p)
for n, x in list(SIG.items()) + list(PWR.items()):
    p = up.get(n, [None])[0]
    ok = p is not None and abs(mm(p.GetPosition().x) - x) < 1e-3 and abs(mm(p.GetPosition().y) + 3.67) < 1e-3 and abs(mm(p.GetSize(pcbnew.F_Cu).y) - 1.14) < 1e-3 \
         and abs(mm(p.GetSize(pcbnew.F_Cu).x) - (0.27 if n in SIG else 0.56)) < 1e-3
    check(ok, f"USB-C {n} at ({x}, -3.67), 1.14 long, {'0.27' if n in SIG else '0.56'} wide")
np = [p for p in u.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
check(sorted((round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3), round(mm(p.GetDrillSize().x), 3)) for p in np) == [(-2.89, -2.6, 0.6), (2.89, -2.6, 0.6)],
      "USB-C locating pegs 0.60 mm at (+-2.89, -2.6)")
sh = sorted((round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3), round(mm(p.GetSize(pcbnew.F_Cu).x), 3), round(mm(p.GetSize(pcbnew.F_Cu).y), 3),
             round(mm(p.GetDrillSize().x), 3), round(mm(p.GetDrillSize().y), 3)) for p in up.get("SH", []))
check(sh == [(-4.325, -3.1, 0.9, 2.0, 0.6, 1.7), (-4.325, 1.08, 0.9, 1.7, 0.6, 1.4), (4.325, -3.1, 0.9, 2.0, 0.6, 1.7), (4.325, 1.08, 0.9, 1.7, 0.6, 1.4)],
      f"USB-C shell: 0.9x2.0 on 0.6x1.7 at y -3.1, 0.9x1.7 on 0.6x1.4 at y 1.08, x +-4.325 (got {sh})")
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
