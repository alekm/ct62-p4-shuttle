"""Generate hardware/ct62-slot-shuttle.kicad_sch from a net table.

Every pin gets a net label (or a no-connect flag) at its connection point, so the
netlist is exactly the NETS table below; the drawing groups parts by function.
Run: python gen_sch.py   (needs KiCad 10 installed for the stock symbol libraries)
"""
import os, uuid, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import parse, dump, find, first, Sym

HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/symbols/"
PROJECT = "ct62-slot-shuttle"
ROOT_UUID = "6f1f0c1e-5a7b-4d55-9a51-c7a1e0d5c062"
_n = [0]
def U():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"ct62-sch-{_n[0]}"))  # stable uuids between runs

def load_symbol(lib, name):
    path = os.path.join(HW, "lib", "shuttle.kicad_sym") if lib == "shuttle" else STOCK + lib + ".kicad_sym"
    root = parse(open(path, encoding="utf-8").read())
    syms = {s[1]: s for s in find(root, "symbol")}
    s = syms[name]
    ext = first(s, "extends")
    if ext:  # flatten: child's properties + parent's graphics/pins
        parent = load_symbol(lib, ext[1])
        body = [c for c in s if not (isinstance(c, list) and c and c[0] in ("extends",))]
        units = [c for c in parent if isinstance(c, list) and c and c[0] == "symbol"]
        for u in units:
            u = list(u); u[1] = u[1].replace(ext[1], name, 1); body.append(u)
        flags = [c for c in parent if isinstance(c, list) and c and c[0] in ("pin_names", "pin_numbers", "exclude_from_sim", "in_bom", "on_board")]
        have = {c[0] for c in body if isinstance(c, list) and c}
        body[2:2] = [f for f in flags if f[0] not in have]
        s = body
    return s

def pins_of(sym):
    out = {}
    def walk(n):
        for c in n:
            if isinstance(c, list) and c and c[0] == "pin":
                at = first(c, "at"); num = first(c, "number")[1]
                out.setdefault(num, (float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0, c[1]))
            elif isinstance(c, list): walk(c)
    walk(sym)
    return out

# ---------------------------------------------------------------- the circuit
# ref: (lib, symbol, value, footprint, (x, y) on the sheet in mm, {pin: net | None for no-connect})
NC = None
# optional 7th field: {"dnp": True} = not assembled (kit part), {"bom": False} = not a purchased part (copper/fiducial)
PARTS = {
 # ---- slot plug: pads 1-7 = panel J9 pins 1-7, pads 8-14 = panel J11 pins 1-7. Headers ship loose (buyer fits them).
 "J1": ("shuttle", "CrowPanel_Slot", "CrowPanel_Slot", "shuttle:CrowPanel_Slot_2x1x7_15.50mm", (38.1, 88.9),
        {"1": "PANEL_TX", "2": NC, "3": NC, "4": NC, "5": "P3V3_PANEL", "6": "GND", "7": NC,
         "8": "PANEL_RX", "9": NC, "10": NC, "11": NC, "12": "PANEL_GPIO9", "13": "PANEL_GPIO10", "14": NC}, {"dnp": True, "bom": False}),
 "U1": ("shuttle", "HT-CT62", "HT-CT62-HF", "RF_Module:Heltec_HT-CT62", (342.9, 88.9),
        {"1": NC, "2": "GND", "3": NC, "4": NC, "5": NC, "6": NC, "7": NC, "8": "IO2", "9": NC, "10": NC,
         "11": "EN", "12": "+3V3", "13": "GND", "14": NC, "15": "IO9", "16": NC, "17": "USB_DM", "18": "USB_DP",
         "19": "C3_RX", "20": "C3_TX", "21": "GND", "22": NC}),
 # ---- power: TPS2116 priority mux, panel 3V3 = VIN1 (priority), USB LDO = VIN2. Reverse blocking on both inputs.
 # PR1 divider 180k/100k: switchover 2.54-3.06 V worst case (VREF 0.92-1.08 V, 1 % parts), below the 3.2 V panel rail.
 "C6": ("Device", "C", "1uF", "Capacitor_SMD:C_0402_1005Metric", (86.36, 35.56), {"1": "P3V3_PANEL", "2": "GND"}),
 "R14": ("Device", "R", "100k", "Resistor_SMD:R_0402_1005Metric", (101.6, 35.56), {"1": "P3V3_PANEL", "2": "GND"}),
 "R12": ("Device", "R", "180k 1%", "Resistor_SMD:R_0402_1005Metric", (116.84, 35.56), {"1": "P3V3_PANEL", "2": "PR1"}),
 "R13": ("Device", "R", "100k 1%", "Resistor_SMD:R_0402_1005Metric", (132.08, 35.56), {"1": "PR1", "2": "GND"}),
 "U4": ("Power_Management", "TPS2116DRL", "TPS2116DRL", "shuttle:SOT-583-8_Narrow", (167.64, 35.56),
        {"1": "GND", "2": "+3V3", "7": "+3V3", "3": "P3V3_PANEL", "4": "PR1", "5": "P3V3_PANEL", "6": "LDO_OUT", "8": NC}),
 "C1": ("Device", "C", "22uF 10V X5R", "Capacitor_SMD:C_1206_3216Metric", (205.74, 35.56), {"1": "+3V3", "2": "GND"}),
 "C2": ("Device", "C", "100nF", "Capacitor_SMD:C_0402_1005Metric", (220.98, 35.56), {"1": "+3V3", "2": "GND"}),
 # ---- USB-C bench supply: VBUS -> fuse -> LDO -> mux VIN2; VBUS bled to 0 V when unplugged
 "J2": ("Connector", "USB_C_Receptacle_USB2.0_16P", "USB-C", "shuttle:USB_C_HRO_TYPE-C-31-M-12_Narrow", (40.64, 210.82),
        {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "SH": "GND",
         "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A5": "CC1", "B5": "CC2",
         "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A8": NC, "B8": NC}),
 "F1": ("Device", "Polyfuse", "500mA", "Fuse:Fuse_1206_3216Metric", (91.44, 182.88), {"1": "VBUS", "2": "VBUS_F"}),
 "C3": ("Device", "C", "1uF", "Capacitor_SMD:C_0402_1005Metric", (109.22, 182.88), {"1": "VBUS_F", "2": "GND"}),
 "R15": ("Device", "R", "100k", "Resistor_SMD:R_0402_1005Metric", (124.46, 182.88), {"1": "VBUS_F", "2": "GND"}),
 "U3": ("Regulator_Linear", "AP2112K-3.3", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5", (157.48, 182.88),
        {"1": "VBUS_F", "2": "GND", "3": "VBUS_F", "4": NC, "5": "LDO_OUT"}),
 "C4": ("Device", "C", "1uF", "Capacitor_SMD:C_0402_1005Metric", (187.96, 182.88), {"1": "LDO_OUT", "2": "GND"}),
 "C11": ("Device", "C", "1uF", "Capacitor_SMD:C_0402_1005Metric", (200.66, 182.88), {"1": "LDO_OUT", "2": "GND"}),   # at U4 VIN2
 "U2": ("Power_Protection", "TPD2E2U06DCK", "TPD2E2U06DCK", "Package_TO_SOT_SMD:SOT-323_SC-70", (93.98, 233.68),
        {"1": "USB_DP", "2": "USB_DM", "3": "GND"}),
 "R5": ("Device", "R", "5.1k", "Resistor_SMD:R_0402_1005Metric", (121.92, 233.68), {"1": "CC1", "2": "GND"}),
 "R6": ("Device", "R", "5.1k", "Resistor_SMD:R_0402_1005Metric", (137.16, 233.68), {"1": "CC2", "2": "GND"}),
 # ---- UART isolation: two SN74LVC1T45 (A->B fixed by DIR). Either side unpowered -> both ports Hi-Z; idle pull-ups
 # sit on each receiver's own rail, so neither side ever powers the other through a signal pin.
 "R9": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (86.36, 81.28), {"1": "P3V3_PANEL", "2": "PANEL_TX"}),
 "R10": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (101.6, 81.28), {"1": "P3V3_PANEL", "2": "PANEL_RX"}),
 "U6": ("Logic_LevelTranslator", "SN74LVC1T45DCK", "SN74LVC1T45DCK", "Package_TO_SOT_SMD:SOT-363_SC-70-6", (139.7, 71.12),
        {"1": "+3V3", "2": "GND", "3": "C3_TX", "4": "PANEL_RX", "5": "+3V3", "6": "P3V3_PANEL"}),
 "U7": ("Logic_LevelTranslator", "SN74LVC1T45DCK", "SN74LVC1T45DCK", "Package_TO_SOT_SMD:SOT-363_SC-70-6", (139.7, 101.6),
        {"1": "P3V3_PANEL", "2": "GND", "3": "PANEL_TX", "4": "C3_RX", "5": "P3V3_PANEL", "6": "+3V3"}),
 # one 100 nF per buffer supply pin: C7/C8 at U7 (VCCB/VCCA), C9/C10 at U6 (VCCA/VCCB)
 "C7": ("Device", "C", "100nF", "Capacitor_SMD:C_0402_1005Metric", (177.8, 81.28), {"1": "+3V3", "2": "GND"}),
 "C8": ("Device", "C", "100nF", "Capacitor_SMD:C_0402_1005Metric", (193.04, 81.28), {"1": "P3V3_PANEL", "2": "GND"}),
 "C9": ("Device", "C", "100nF", "Capacitor_SMD:C_0402_1005Metric", (177.8, 99.06), {"1": "+3V3", "2": "GND"}),
 "C10": ("Device", "C", "100nF", "Capacitor_SMD:C_0402_1005Metric", (193.04, 99.06), {"1": "P3V3_PANEL", "2": "GND"}),
 "R11": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (208.28, 81.28), {"1": "+3V3", "2": "C3_TX"}),
 "R16": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (223.52, 81.28), {"1": "+3V3", "2": "C3_RX"}),
 # ---- reset / boot: panel GPIO9/10 -> normally-OPEN solder jumpers -> open-drain 2N7002 (active HIGH).
 # Open (as shipped) the panel can't touch reset/boot at all; 10k gate pull-downs sit on the MOSFET side.
 "JP1": ("Jumper", "SolderJumper_2_Open", "RESET", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", (88.9, 127.0),
         {"1": "PANEL_GPIO9", "2": "RST_GATE"}, {"bom": False}),
 "R2": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (106.68, 132.08), {"1": "RST_GATE", "2": "GND"}),
 "Q1": ("Transistor_FET", "2N7002", "2N7002", "Package_TO_SOT_SMD:SOT-23", (124.46, 127.0), {"1": "RST_GATE", "2": "GND", "3": "EN"}),
 "R1": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (144.78, 121.92), {"1": "+3V3", "2": "EN"}),
 "C5": ("Device", "C", "1uF", "Capacitor_SMD:C_0402_1005Metric", (160.02, 121.92), {"1": "EN", "2": "GND"}),
 "SW1": ("Switch", "SW_Push", "RESET", "Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2", (180.34, 121.92), {"1": "EN", "2": "GND"}),
 "R7": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (200.66, 121.92), {"1": "+3V3", "2": "IO2"}),
 "JP2": ("Jumper", "SolderJumper_2_Open", "BOOT", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", (88.9, 157.48),
         {"1": "PANEL_GPIO10", "2": "BOOT_GATE"}, {"bom": False}),
 "R4": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (106.68, 162.56), {"1": "BOOT_GATE", "2": "GND"}),
 "Q2": ("Transistor_FET", "2N7002", "2N7002", "Package_TO_SOT_SMD:SOT-23", (124.46, 157.48), {"1": "BOOT_GATE", "2": "GND", "3": "IO9"}),
 "R3": ("Device", "R", "10k", "Resistor_SMD:R_0402_1005Metric", (144.78, 152.4), {"1": "+3V3", "2": "IO9"}),
 "SW2": ("Switch", "SW_Push", "BOOT", "Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2", (165.1, 152.4), {"1": "IO9", "2": "GND"}),
 # ---- fiducials (assembly)
 "FID1": ("Mechanical", "Fiducial", "Fiducial", "Fiducial:Fiducial_1mm_Mask2mm", (365.76, 195.58), {}, {"bom": False}),
 "FID2": ("Mechanical", "Fiducial", "Fiducial", "Fiducial:Fiducial_1mm_Mask2mm", (378.46, 195.58), {}, {"bom": False}),
 "FID3": ("Mechanical", "Fiducial", "Fiducial", "Fiducial:Fiducial_1mm_Mask2mm", (391.16, 195.58), {}, {"bom": False}),
 # power flags: nets fed only by passive connector/fuse pins
 "#FLG1": ("power", "PWR_FLAG", "PWR_FLAG", "", (60.96, 170.18), {"1": "VBUS"}),
 "#FLG2": ("power", "PWR_FLAG", "PWR_FLAG", "", (73.66, 170.18), {"1": "VBUS_F"}),
}
NOTES = [   # one block, bottom left, clear of the parts
 "CT62 slot shuttle rev A.2 - Contains FCC ID: 2A2GJ-HT-CT62 - hardware CERN-OHL-P v2",
 "POWER: U4 TPS2116 priority mux. VIN1 = panel 3V3 (J9-5), VIN2 = USB LDO. Reverse-blocking on both inputs: never back-feeds the panel or USB.",
 "  R12/R13 (1 % parts!) set the switchover at 2.54-3.06 V worst case. R14 holds the panel rail at 0 V when no panel is fitted. R15 bleeds VBUS to 0 V.",
 "UART: U6 (C3 TX -> panel RX) and U7 (panel TX -> C3 RX) isolate the two power domains (Ioff: both ports Hi-Z when either side is off).",
 "RESET/BOOT: JP1/JP2 ship OPEN. Bridge both only for future panel-driven flashing (MESHtop). Panel GPIO HIGH = reset / boot.",
 "USB: U2 clamps D+/D- to GND only (no VBUS pin), routed through its pads. J1 headers ship loose in the kit (DNP, not in BOM).",
 "ASSEMBLY: JP1/JP2 are bare copper jumpers with no paste: leave them OPEN. R12/R13 must be bought as 1 % parts.",
]
NOTE_AT = (25.4, 254.0)

def build():
    lib_symbols, placed = {}, []
    out = [Sym("kicad_sch"), [Sym("version"), Sym("20231120")], [Sym("generator"), "gen_sch.py"],
           [Sym("uuid"), ROOT_UUID], [Sym("paper"), "A3"]]
    items = []
    for ref, (lib, name, value, fp, (x, y), conns, *opt) in PARTS.items():
        attrs = opt[0] if opt else {}
        lid = f"{lib}:{name}"
        if lid not in lib_symbols:
            s = list(load_symbol(lib, name)); s[1] = lid; lib_symbols[lid] = s
        pins = pins_of(lib_symbols[lid])
        missing = set(pins) - set(conns)
        assert not missing, f"{ref}: pins without a net or NC: {sorted(missing)}"
        sym = [Sym("symbol"), [Sym("lib_id"), lid], [Sym("at"), x, y, 0], [Sym("unit"), 1],
               [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("no" if ref.startswith("#") or attrs.get("bom") is False else "yes")],
               [Sym("on_board"), Sym("no" if ref.startswith("#") else "yes")], [Sym("dnp"), Sym("yes" if attrs.get("dnp") else "no")], [Sym("uuid"), U()]]
        libprops = {str(c[1]): c for c in lib_symbols[lid] if isinstance(c, list) and c and str(c[0]) == "property"}
        for k, v in (("Reference", ref), ("Value", value), ("Footprint", fp)):
            lp = libprops.get(k)
            at = first(lp, "at") if lp else None
            px, py, pa = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0) if at else (0, 0, 0)
            eff = [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]
            le = first(lp, "effects") if lp else None
            j = first(le, "justify") if le else None
            if j: eff.append(list(j))
            prop = [Sym("property"), k, v, [Sym("at"), round(x + px, 2), round(y - py, 2), pa], eff]
            if k == "Footprint" or ref.startswith("#"): eff.append(Sym("hide"))
            sym.append(prop)
        for num in pins: sym.append([Sym("pin"), num, [Sym("uuid"), U()]])
        sym.append([Sym("instances"), [Sym("project"), PROJECT, [Sym("path"), "/" + ROOT_UUID, [Sym("reference"), ref], [Sym("unit"), 1]]]])
        items.append(sym)
        done = set()
        for num, (px, py, ang, ptype) in pins.items():
            ax, ay = round(x + px, 2), round(y - py, 2)
            if (ax, ay) in done: continue          # stacked pins (USB-C) share one point
            done.add((ax, ay))
            net = conns[num]
            if net is None or ptype == "no_connect":
                if ptype != "no_connect": items.append([Sym("no_connect"), [Sym("at"), ax, ay], [Sym("uuid"), U()]])
                continue
            lang = {0: 180, 180: 0, 90: 270, 270: 90}[ang]   # label points away from the body
            just = {0: "left", 180: "right", 90: "left", 270: "right"}[lang]
            items.append([Sym("label"), net, [Sym("at"), ax, ay, lang],
                          [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], [Sym("justify"), Sym(just), Sym("bottom")]], [Sym("uuid"), U()]])
    for k, t in enumerate(NOTES):
        x, y = NOTE_AT[0], NOTE_AT[1] + k * 5.08
        items.append([Sym("text"), t, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), x, y, 0],
                      [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], [Sym("justify"), Sym("left"), Sym("bottom")]], [Sym("uuid"), U()]])
    out.append([Sym("lib_symbols")] + list(lib_symbols.values()))
    out += items
    out.append([Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]])
    return out

if __name__ == "__main__":
    path = os.path.join(HW, PROJECT + ".kicad_sch")
    open(path, "w", encoding="utf-8", newline="\n").write(dump(build()) + "\n")
    print("wrote", path)
