"""Generate the shuttle's KiCad footprints and symbols from datasheet numbers.

Run with KiCad's Python or any Python 3: python gen_lib.py <hardware dir>
Sources:
  HT-CT62: Heltec "HT-CT62 Rev 1.1" datasheet, p.5-7 (pin map, Table 2.2), p.11 (4.1 Physical dimensions):
    body 17.78 x 17.78 x 2.8 mm, 2 x 11 stamp holes, pitch 1.27 (N = 10*1.27), module pad 1.0 x 0.5 mm, half-hole 0.6.
  CrowPanel slot: Elecrow CrowPanel Advanced 7" ESP32-P4 V1.1 board file (Eagle_SCH&PCB/1.1/*.brd):
    J9 at x=145.17, J11 at x=160.67 (15.50 mm apart), both R270; pin 1 at y=98.62, pin n at 98.62-(n-1)*2.54 (Eagle, y up).
    Same geometry on V1.2, V1.3, V2.0.
"""
import sys, os, uuid, math

def U(): return str(uuid.uuid4())
HW = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRETTY = os.path.join(HW, "lib", "shuttle.pretty")

# ---------------- HT-CT62 ----------------
CT62_PINS = {1: "2.4G_ANT", 2: "GND", 3: "IO7", 4: "IO6", 5: "IO5", 6: "IO4", 7: "IO3", 8: "IO2", 9: "IO1",
             10: "IO0", 11: "EN", 12: "VDD", 13: "GND", 14: "IO10", 15: "IO9", 16: "IO8", 17: "IO18",
             18: "IO19", 19: "RXD", 20: "TXD", 21: "GND", 22: "LORA_ANT"}
# U1 uses KiCad's stock RF_Module:Heltec_HT-CT62 land pattern (rev A review F14); only the symbol is generated here.

# ---------------- CrowPanel slot (two 1x7 male headers) ----------------
ROW_DX, P = 15.50, 2.54
def slot_pos(pad):  # pads 1-7 = J9 pin 1-7, pads 8-14 = J11 pin 1-7; KiCad y down, pin 1 at the top
    row, pin = (0, pad) if pad <= 7 else (1, pad - 7)
    return row * ROW_DX, (pin - 1) * P

def fp_slot():
    L = ['(footprint "CrowPanel_Slot_2x1x7_15.50mm" (version 20240108) (generator "gen_lib.py") (layer "F.Cu")',
         ' (descr "Plug for the CrowPanel Advanced 7in ESP32-P4 wireless slot: two 1x7 2.54 mm male headers on the board underside, rows 15.50 mm apart. Pads 1-7 = panel J9 pins 1-7, pads 8-14 = panel J11 pins 1-7. Source: Elecrow V1.1 .brd (J9 x=145.17, J11 x=160.67, pin 1 at y=98.62).")',
         ' (tags "CrowPanel ESP32-P4 wireless slot header")', ' (attr through_hole)',
         f' (property "Reference" "J1" (at 7.75 -3 0) (layer "B.SilkS") (uuid "{U()}") (hide yes) (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))',
         f' (property "Value" "CrowPanel_Slot" (at 7.75 18.3 0) (layer "F.Fab") (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))']
    for row, name in ((0, "J9"), (1, "J11")):
        x = row * ROW_DX
        # headers are fitted from the UNDERSIDE: outline, courtyard and pin-1 bar on the bottom layers (pads not mirrored);
        # the board carries its own J9/J11 labels
        L.append(f' (fp_rect (start {x - 1.27:.3f} -1.27) (end {x + 1.27:.3f} {6 * P + 1.27:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "B.SilkS") (uuid "{U()}"))')
        L.append(f' (fp_rect (start {x - 1.77:.3f} -1.77) (end {x + 1.77:.3f} {6 * P + 1.77:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd") (uuid "{U()}"))')
        L.append(f' (fp_rect (start {x - 1.27:.3f} -1.27) (end {x + 1.27:.3f} {6 * P + 1.27:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "B.Fab") (uuid "{U()}"))')
        L.append(f' (fp_line (start {x - 1.8:.3f} -1.27) (end {x - 1.8:.3f} 1.27) (stroke (width 0.25) (type solid)) (layer "B.SilkS") (uuid "{U()}"))')  # pin-1 bar
    for pad in range(1, 15):
        x, y = slot_pos(pad)
        shape = "rect" if pad in (1, 8) else "circle"
        L.append(f' (pad "{pad}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (uuid "{U()}"))')
    L.append(')')
    return "\n".join(L) + "\n"

# ---------------- narrowed stock footprints (PCBWay matte black: >= 0.22 mm copper between pads keeps a mask dam) ----
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/footprints/"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def narrowed(lib, name, newname, shrink, drop_silk_beyond=None, note="", edit=None):
    """Copy a stock footprint, narrowing the across-pitch dimension of SMD pads: shrink = {old: new} in mm.
    drop_silk_beyond: remove F.SilkS lines reaching past y = this (the USB-C outline toward the board edge)."""
    from sexpr import parse, dump, find, first, Sym
    root = parse(open(STOCK + lib + ".pretty/" + name + ".kicad_mod", encoding="utf-8").read())
    root[1] = newname
    for pad in find(root, "pad"):
        if pad[2] != Sym("smd") and str(pad[2]) != "smd": continue
        sz = first(pad, "size"); w, h = float(sz[1]), float(sz[2])
        i = 1 if w <= h else 2
        old = round(min(w, h), 3)
        if old in shrink: sz[i] = shrink[old]
    if drop_silk_beyond is not None:
        keep = []
        for c in root:
            if isinstance(c, list) and c and str(c[0]) == "fp_line" and str(first(c, "layer")[1]) == "F.SilkS":
                ys = [float(first(c, "start")[2]), float(first(c, "end")[2])]
                if max(ys) > drop_silk_beyond: continue
            keep.append(c)
        root[:] = keep
    if edit: edit(root)
    d = first(root, "descr")
    if d: d[1] = d[1] + " | " + note
    return dump(root) + "\n"

def hro_2020(root):
    """KiCad's stock HRO footprint follows HRO's 2018 sheet. Move it to the current drawing ("RECOMMEND P.C.B LAYOUT",
    2020-12-08, LCSC C165948; fab reviews Astra I2 / Ergo I1): signal pads 1.14 long centred 1.07 behind the peg line,
    power pads at +-3.20/+-2.40, pegs 0.60, shell copper 0.9 wide, short slots 1.4. Origin, peg line and widths unchanged."""
    from sexpr import find, first
    d = first(root, "descr")
    if d: d[1] = d[1].replace("http://www.krhro.com/uploads/soft/180320/1-1P320120243.pdf",
                              "HRO TYPE-C-31-M-12 drawing 2020-12-08 (LCSC C165948: https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf); KiCad's stock land followed the 2018 sheet")
    POWER_X = {3.25: 3.2, 2.45: 2.4}
    for pad in find(root, "pad"):
        at, sz = first(pad, "at"), first(pad, "size"); kind = str(pad[2])
        if kind == "smd":
            x = float(at[1]); at[1] = math.copysign(POWER_X.get(round(abs(x), 2), abs(x)), x); at[2] = -3.67; sz[2] = 1.14
        elif kind == "np_thru_hole":
            sz[1] = sz[2] = 0.6; first(pad, "drill")[1] = 0.6
        elif kind == "thru_hole":
            dr = first(pad, "drill"); front = float(at[2]) < 0
            at[1] = math.copysign(4.325, float(at[1])); at[2] = -3.1 if front else 1.08
            sz[1], sz[2] = (0.9, 2.0) if front else (0.9, 1.7)
            dr[2], dr[3] = (0.6, 1.7) if front else (0.6, 1.4)

# ---------------- symbols ----------------
SLOT_PINS = {1: ("J9_1_PANEL_TX", "output"), 2: ("J9_2_SCK", "passive"), 3: ("J9_3_MISO", "passive"), 4: ("J9_4_MOSI", "passive"),
             5: ("J9_5_3V3", "power_out"), 6: ("J9_6_GND", "power_out"), 7: ("J9_7_5V_NC", "no_connect"),
             8: ("J11_1_PANEL_RX", "input"), 9: ("J11_2_SCL", "passive"), 10: ("J11_3_SDA", "passive"), 11: ("J11_4_NC", "no_connect"),
             12: ("J11_5_GPIO9", "passive"), 13: ("J11_6_GPIO10", "passive"), 14: ("J11_7_NC", "no_connect")}
CT62_TYPES = {"GND": "power_in", "VDD": "power_in", "EN": "input", "2.4G_ANT": "passive", "LORA_ANT": "passive"}

def sym(name, ref, pins, w, fp, descr):
    """pins: {num: (name, type)}; left column = first half, right = second half."""
    nums = sorted(pins); half = (len(nums) + 1) // 2
    hgt = half * 2.54 + 2.54
    out = [f'  (symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)',
           f'   (property "Reference" "{ref}" (at 0 {hgt / 2 + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'   (property "Value" "{name}" (at 0 {-hgt / 2 - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'   (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'   (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'   (property "Description" "{descr}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'   (symbol "{name}_0_1" (rectangle (start {-w:.2f} {hgt / 2:.2f}) (end {w:.2f} {-hgt / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',
           f'   (symbol "{name}_1_1"']
    for i, n in enumerate(nums):
        pname, ptype = pins[n]
        left = i < half; row = i if left else i - half
        y = hgt / 2 - 2.54 - row * 2.54
        x = -w - 2.54 if left else w + 2.54
        ang = 0 if left else 180
        out.append(f'    (pin {ptype} line (at {x:.2f} {y:.2f} {ang}) (length 2.54) (name "{pname}" (effects (font (size 1.016 1.016)))) (number "{n}" (effects (font (size 1.016 1.016)))))')
    out.append('   )')
    out.append('  )')
    return "\n".join(out)

def symlib():
    ct = {n: (nm, CT62_TYPES.get(nm, "bidirectional")) for n, nm in CT62_PINS.items()}
    return "\n".join(['(kicad_symbol_lib (version 20231120) (generator "gen_lib.py")',
                      sym("HT-CT62", "U", ct, 10.16, "shuttle:HT-CT62", "Heltec HT-CT62 ESP32-C3 + SX1262 module (pin names per datasheet Table 2.2)"),
                      sym("CrowPanel_Slot", "J", SLOT_PINS, 12.7, "shuttle:CrowPanel_Slot_2x1x7_15.50mm", "CrowPanel Advanced P4 wireless slot plug, panel J9 (pads 1-7) and J11 (pads 8-14)"),
                      ')']) + "\n"

if __name__ == "__main__":
    os.makedirs(PRETTY, exist_ok=True)
    open(os.path.join(PRETTY, "CrowPanel_Slot_2x1x7_15.50mm.kicad_mod"), "w", newline="\n").write(fp_slot())
    open(os.path.join(HW, "lib", "shuttle.kicad_sym"), "w", newline="\n").write(symlib())
    open(os.path.join(PRETTY, "USB_C_HRO_TYPE-C-31-M-12_Narrow.kicad_mod"), "w", newline="\n").write(
        narrowed("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB_C_HRO_TYPE-C-31-M-12_Narrow", {0.3: 0.27, 0.6: 0.56},
                 drop_silk_beyond=2.2, edit=hro_2020,
                 note="shuttle: HRO 2020-12-08 recommended layout; signal pads 0.27, power pads 0.56 (mask dams); edge silk dropped"))
    open(os.path.join(PRETTY, "SOT-583-8_Narrow.kicad_mod"), "w", newline="\n").write(
        narrowed("Package_TO_SOT_SMD", "SOT-583-8", "SOT-583-8_Narrow", {0.3: 0.27},
                 note="shuttle: pads 0.27 wide (0.23 mm gaps for matte-black mask dams)"))
    print("wrote footprints and symbols to", os.path.join(HW, "lib"))
