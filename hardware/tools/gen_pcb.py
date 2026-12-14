"""Place rev A of the shuttle PCB from the schematic netlist (routing is done separately).

Run with KiCad's Python:  "C:/Program Files/KiCad/10.0/bin/python.exe" gen_pcb.py <netlist.net>
Coordinates: origin = centre of the slot (midway between panel J9 and J11, midway pin 1..7),
top view. Shuttle top view = panel top view (the shuttle sits face-up on the sockets).
-y = toward pin 1 and the nearby panel edge (panel PCB edge is 13 mm past centre).
"""
import os, sys
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import parse, find, first

HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/footprints/"
OX, OY = 100.0, 100.0                     # board origin offset on the KiCad sheet
X0, X1, Y0, Y1 = -14.0, 14.0, -12.5, 29.0  # board outline (relative)
MOD = (0.0, 19.4)                          # CT62 centre
V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))

# ref: (x, y, rotation deg, side)  side: F or B
PLACE = {
 "J1": (-7.75, -7.62, 0, "F"),      # footprint origin = J9 pin 1; headers mount on the bottom (library graphics are on B layers)
 "U1": (MOD[0], MOD[1], 90, "F"),   # stock footprint rotated: pin 1 bottom-left, 12-22 up the right side
 "J2": (0.0, -9.31, 180, "F"),      # USB-C (HRO 2020-12-08 land pattern): Hroparts layout puts the edge 5.79 mm past the locating holes (~0.5 mm shell overhang)
 "SW1": (-11.9, -9.6, 90, "F"),     # RESET, top-left corner
 "SW2": (11.9, -9.6, 90, "F"),      # BOOT, top-right corner
 # USB: ESD clamp turned so D+/D- run straight through its pads; CC pull-downs under their contacts
 "U2": (0.6, -0.5, 90, "F"),
 "R5": (2.1, -3.0, 270, "F"), "R6": (-1.7, -1.9, 270, "F"),
 # UART isolation: U7 west (panel TX side), U6 east; each supply pin has its own 100 nF right above it
 "U7": (-3.6, 1.2, 0, "F"), "C8": (-4.44, -0.95, 90, "F"), "C7": (-2.85, -0.95, 90, "F"),
 "U6": (3.6, 1.2, 0, "F"), "C9": (2.76, -0.95, 90, "F"), "C10": (4.44, -0.95, 90, "F"),
 # power mux west of the USB corridor, its VIN1 cap on pin 3; PR1 divider and panel-rail pull-down below
 "U4": (-3.55, 4.2, 0, "F"), "C6": (-5.5, 3.97, 90, "F"), "C11": (-2.05, 6.50, 270, "F"),
 "R12": (-4.3, 6.6, 90, "F"), "R13": (-3.1, 6.6, 270, "F"), "R14": (-5.5, 7.0, 90, "F"),
 # USB supply east of the corridor: fuse, LDO with its in/out caps, VBUS_F bleed up by the connector
 "F1": (3.85, 3.53, 180, "F"), "C3": (2.2, 5.25, 0, "F"), "C4": (4.2, 5.25, 0, "F"), "U3": (3.6, 7.9, 0, "F"),
 "R15": (4.0, -3.0, 0, "F"),
 # left strip: panel TX pull-up, RESET jumper, gate pull-down + MOSFET, EN RC, IO2 pull-up
 "R9": (-11.9, -4.6, 90, "F"), "JP1": (-11.9, -1.6, 90, "F"), "R2": (-11.9, 3.6, 90, "F"), "Q1": (-11.9, 10.6, 90, "F"),
 "R1": (-11.9, 13.8, 90, "F"), "C5": (-11.9, 16.0, 90, "F"), "R7": (-11.9, 18.2, 90, "F"),
 # right strip: panel RX pull-up, BOOT jumper, gate pull-down + MOSFET, IO9 pull-up, C3 UART pull-ups, bulk + HF decoupling
 "R10": (11.9, -4.6, 90, "F"), "JP2": (11.9, -1.6, 90, "F"), "R4": (11.9, 3.6, 90, "F"), "Q2": (11.9, 10.6, 90, "F"),
 "R3": (11.9, 13.8, 90, "F"), "R11": (11.2, 16.0, 90, "F"), "R16": (12.6, 16.0, 90, "F"),
 "C1": (11.9, 22.1, 90, "F"), "C2": (11.9, 25.7, 90, "F"),
 # fiducials: spread > 20 mm in X and Y, FID2 up the right edge beside the fine-pitch parts
 "FID1": (-12.4, 27.4, 0, "F"), "FID2": (12.6, 6.6, 0, "F"), "FID3": (12.4, 28.0, 0, "F"),
}
# Hand routes, locked before autorouting (rev A.1 review G1/G3). Segments break at every pad they pass through (U2), so
# the copper visibly flows through the clamp. (net, layer, width, [points]); layer F or B.
#   USB: J2 contacts -> joint (D- crosses on B.Cu) -> through U2's pads -> swap sides at a matched via pair ->
#   coupled pair on B.Cu under the corridor and the module (solid top GND above) -> vias -> short stubs to U1.17/18.
#   +3V3: U4 VOUT -> 0.5 mm trunk on B.Cu under the module -> U1.12, C1, C2.
USB_W, TRUNK = 0.2, 0.5
PREROUTE = [
 ("/USB_DP", "F", USB_W, [(-0.75, -5.27), (-0.75, -4.45), (-1.3, -3.9), (-1.3, -3.0), (0.25, -3.0)]),
 ("/USB_DP", "F", USB_W, [(0.25, -5.27), (0.25, -3.0), (-0.05, -2.7), (-0.05, 0.39), (-0.05, 2.4), (0.7, 2.4), (1.05, 2.75)]),
 ("/USB_DP", "B", USB_W, [(1.05, 2.75), (0.75, 3.05), (0.75, 18.6), (9.95, 18.6), (10.45, 18.13)]),
 ("/USB_DP", "F", USB_W, [(10.45, 18.13), (8.89, 18.13)]),
 ("/USB_DM", "F", USB_W, [(-0.25, -5.27), (-0.25, -4.6), (-0.5, -3.7)]),
 ("/USB_DM", "B", USB_W, [(-0.5, -3.7), (0.95, -3.55)]),
 ("/USB_DM", "F", USB_W, [(0.75, -5.27), (0.75, -4.6), (0.95, -3.55), (1.25, -3.0), (1.25, 0.39), (1.25, 1.6)]),
 ("/USB_DM", "B", USB_W, [(1.25, 1.6), (0.3, 2.1), (0.3, 19.05), (10.1, 19.05), (10.45, 19.4)]),
 ("/USB_DM", "F", USB_W, [(10.45, 19.4), (8.89, 19.4)]),
 ("/CC1", "F", 0.2, [(1.25, -5.27), (1.25, -4.45), (1.8, -3.9), (2.1, -3.6), (2.1, -3.51)]),
 ("/GND", "F", 0.3, [(0.6, -1.39), (0.6, -2.4)]),                       # U2 clamp ground straight to a via
 ("/+3V3", "F", 0.27, [(-4.29, 3.95), (-2.81, 3.95), (-2.2, 3.95)]),      # U4 VOUT pins 2 + 7 (neck between the pins)
 ("/+3V3", "F", TRUNK, [(-2.2, 3.95), (-1.75, 3.5)]),                          # up and away: U4 pins 5/6 escape east
 ("/+3V3", "B", TRUNK, [(-1.75, 3.5), (-1.75, 25.1), (9.8, 25.1), (10.9, 26.2)]),   # under the module, below the USB pair
 ("/+3V3", "F", TRUNK, [(10.9, 26.2), (11.9, 26.18)]),                          # -> C2 (100 nF)
 ("/+3V3", "F", TRUNK, [(10.9, 26.2), (10.45, 25.75), (8.89, 25.75)]),          # -> U1.12 from below: pads 13-22 escape east freely
 ("/+3V3", "B", TRUNK, [(9.8, 25.1), (13.0, 25.1), (13.35, 24.75), (13.35, 23.6)]),   # branch to the bulk cap, outboard of it
 ("/+3V3", "F", TRUNK, [(13.35, 23.6), (11.9, 23.58)]),                         # -> C1 (22 uF)
 # bypass caps straight onto their supply pins
 ("/P3V3_PANEL", "F", 0.3, [(-4.44, -0.47), (-4.44, 0.55)]),              # C8 -> U7.1
 ("/+3V3", "F", 0.3, [(-2.85, -0.47), (-2.76, 0.55)]),                    # C7 -> U7.6
 ("/+3V3", "F", 0.3, [(2.76, -0.47), (2.76, 0.55)]),                      # C9 -> U6.1
 ("/P3V3_PANEL", "F", 0.3, [(4.44, -0.47), (4.44, 0.55)]),                # C10 -> U6.6
 ("/P3V3_PANEL", "F", 0.27, [(-5.5, 4.45), (-4.29, 4.45)]),               # C6 -> U4.3 (VIN1)
 ("/LDO_OUT", "F", 0.4, [(3.72, 5.25), (3.72, 5.8), (4.74, 6.8), (4.74, 6.95)]),   # C4 -> U3.5
 ("/VBUS_F", "F", 0.4, [(1.72, 5.25), (1.72, 5.9), (2.46, 6.64), (2.46, 6.95)]),   # C3 -> U3.1
]
PREVIAS = [("/USB_DM", -0.5, -3.7), ("/USB_DM", 0.95, -3.55), ("/USB_DM", 1.25, 1.6), ("/USB_DP", 1.05, 2.75),
           ("/USB_DP", 10.45, 18.13), ("/USB_DM", 10.45, 19.4),
           ("/GND", 0.6, -2.4), ("/GND", -0.75, 2.0), ("/GND", 11.2, 18.75),      # clamp ground + return vias at the pair's layer changes
           ("/+3V3", -1.75, 3.5), ("/+3V3", 10.9, 26.2), ("/+3V3", 13.35, 23.6)]
# ---- centre routing (rev A.2): option A from Astra's review, reviews/a2-routing/astra.md, adopted verbatim ----
#  DIR ties on F.Cu between the buffer pad rows; C3_RX/C3_TX drop to B.Cu east of the pair; LDO_OUT crosses at y 9.70
#  and wraps U3; supply branches cross on B.Cu under the USB-C joint/shell (outside the G1-graded span); explicit
#  ground stubs/vias for every pad that had a starved thermal. F1 moves 0.05 mm east to clear the C3_RX via.
PLACE["F1"] = (3.90, 3.53, 180, "F")
PREROUTE += [
 ("/+3V3","F",.20,[(2.7625,.55),(3.46,.55),(3.6,.69),(3.6,1.06),(3.74,1.2),(4.4375,1.2)]),
 ("/P3V3_PANEL","F",.20,[(-4.4375,.55),(-3.74,.55),(-3.6,.69),(-3.6,1.06),(-3.46,1.2),(-2.7625,1.2)]),
 ("/LDO_OUT","F",.20,[(-2.81,4.45),(-2.44,4.45),(-2.21,4.68),(-1.9,4.68)]),
 ("/LDO_OUT","F",.40,[(-1.9,4.68),(-1.65,4.68),(-1.25,5.08),(-1.25,8.40),(-.85,8.80),(.40,8.80),(1.30,9.70),(5.45,9.70),(5.95,9.20),(5.95,7.35),(5.55,6.95),(4.74,6.95)]),
 ("/VBUS_F","F",.40,[(2.50,3.53),(2.50,4.25),(1.72,5.03),(1.72,5.25)]),
 ("/VBUS_F","F",.25,[(2.46,6.95),(1.8,6.95),(1.4,7.35),(1.4,8.45),(1.8,8.85),(2.46,8.85)]),
 ("/C3_RX","F",.20,[(-2.7625,1.85),(-2.3,1.85),(-.6,3.55),(1.36,3.55)]),
 ("/C3_RX","B",.20,[(1.36,3.55),(2.,4.19),(2.,15.50),(3.36,16.86),(10.35,16.86)]),
 ("/C3_RX","F",.20,[(10.35,16.86),(8.89,16.86)]),
 ("/C3_TX","F",.20,[(2.7625,1.85),(3.10,1.85),(3.90,2.65),(3.90,3.53)]),
 ("/C3_TX","B",.20,[(3.90,3.53),(4.45,4.08),(4.45,9.5),(3.90,10.05),(3.90,15.29),(4.20,15.59),(10.35,15.59)]),
 ("/C3_TX","F",.20,[(10.35,15.59),(8.89,15.59)]),
]
PREVIAS += [("/GND",-.44,5.4),("/GND",-.44,8.0),("/C3_RX",1.36,3.55),("/C3_RX",10.35,16.86),("/C3_TX",3.90,3.53),("/C3_TX",10.35,15.59)]
PREROUTE += [
 ("/+3V3","B",.35,[(-1.75,3.5),(-1.75,-.22),(-2.,-.47),(-2.,-4.1),(-1.55,-4.55),(1.55,-4.55),(2.,-4.1),(2.,-2.07),(3.6,-.47)]),
 ("/+3V3","F",.35,[(-2.,-.47),(-2.85,-.47)]),
 ("/+3V3","F",.35,[(3.6,-.47),(2.76,-.47)]),
 ("/P3V3_PANEL","F",.35,[(-5.45,-.47),(-4.44,-.47)]),
 ("/P3V3_PANEL","F",.35,[(5.65,-.47),(4.44,-.47)]),
 ("/P3V3_PANEL","B",.35,[(-7.75,2.54),(-7.75,1.83),(-5.45,-.47),(-5.45,-7.35),(-4.6,-8.20),(4.8,-8.20),(5.65,-7.35),(5.65,-.47)]),
 ("/P3V3_PANEL","F",.40,[(-7.75,2.54),(-6.6,2.54),(-6.4,2.74),(-6.4,4.18),(-6.13,4.45),(-5.5,4.45)]),
 ("/P3V3_PANEL","F",.25,[(-4.29,4.45),(-3.75,4.45),(-3.25,4.95),(-2.81,4.95)]),
]
PREVIAS += [("/+3V3",-2.,-.47),("/+3V3",3.6,-.47),("/P3V3_PANEL",-5.45,-.47),("/P3V3_PANEL",5.65,-.47)]
PREROUTE += [
 ("/GND","F",.30,[(2.4625,7.90),(3.6,7.90)]),
 ("/GND","F",.30,[(2.68,5.25),(2.68,5.73),(3.60,6.65),(3.60,7.90)]),
 ("/GND","F",.30,[(-5.5,3.49),(-4.29,3.45)]),
 ("/P3V3_PANEL","F",.35,[(-5.50,4.45),(-5.5,5.08),(-6.22,5.8),(-6.22,7.15),(-5.86,7.51),(-5.5,7.51),(-5.1,7.11),(-4.3,7.11)]),
]
PREVIAS += [("/GND",3.6,7.90)]
PREROUTE += [
 ("/VBUS","F",.40,[(-2.40,-5.265),(-2.40,-4.58),(-2.95,-4.03)]),
 ("/VBUS","F",.40,[(2.40,-5.265),(2.40,-4.55),(2.92,-4.03)]),
 ("/VBUS","B",.40,[(-2.95,-4.03),(-2.95,-5.1),(-2.55,-5.5),(2.52,-5.5),(2.92,-5.1),(2.92,-4.03),(4.855,-2.095),(4.855,.715),(5.55,1.41),(5.55,2.22)]),
 ("/VBUS","F",.40,[(5.55,2.22),(5.55,3.53)]),
 ("/VBUS_F","F",.20,[(3.49,-3.),(3.18,-2.69),(3.18,-2.18)]),
 ("/VBUS_F","B",.20,[(3.18,-2.18),(4.27,-1.09),(4.27,1.35),(3.39,2.23),(1.76,2.23)]),
 ("/VBUS_F","F",.20,[(1.76,2.23),(2.50,2.97)]),
]
PREVIAS += [("/VBUS",-2.95,-4.03),("/VBUS",2.92,-4.03),("/VBUS",5.55,2.22),("/VBUS_F",3.18,-2.18),("/VBUS_F",1.76,2.23)]
PREROUTE += [
 ("/GND","F",.35,[(3.20,-5.265),(3.53,-5.265),(4.325,-6.06)]),
 ("/GND","F",.35,[(-3.20,-5.265),(-3.53,-5.265),(-4.325,-6.06)]),
 ("/GND","F",.30,[(2.1,-2.49),(2.1,-1.98),(2.65,-1.43),(2.76,-1.43)]),
 ("/GND","F",.30,[(2.7625,1.20),(1.94,1.20)]),
 ("/GND","F",.30,[(-4.4375,1.20),(-5.66,1.20)]),
 ("/GND","F",.30,[(-.44,5.4),(-.44,8.0)]),
 ("/CC2","F",.20,[(-1.75,-5.265),(-1.75,-2.46),(-1.70,-2.41)]),
 ("/PR1","F",.20,[(-4.29,4.95),(-4.29,6.09),(-3.10,6.09)]),
]

PREROUTE += [
 ("/GND","F",.35,[(8.89,14.32),(10.55,14.32)]),
 ("/GND","F",.35,[(-8.89,24.48),(-10.55,24.48)]),
]
PREVIAS += [("/GND",10.55,14.32)]
PREROUTE += [("/GND","F",.25,[(-5.50,6.49),(-5.13,6.12),(-5.13,5.72)])]
PREVIAS += [("/GND",-5.13,5.72)]
PREROUTE += [
 ("/PANEL_GPIO9","B",.20,[(7.75,2.54),(7.,2.54),(6.36,1.90),(6.36,-7.92),(5.43,-8.85),(-5.43,-8.85),(-6.36,-7.92),(-6.36,-1.81),(-6.90,-1.27),(-10.20,-1.27),(-11.90,.43)]),
 ("/PANEL_GPIO9","F",.20,[(-11.90,.43),(-11.90,-.95)]),
 ("/PANEL_TX","F",.20,[(-4.4375,1.85),(-5.95,1.85),(-6.38,1.42),(-6.38,-6.25),(-7.75,-7.62)]),
 ("/PANEL_RX","F",.20,[(4.4375,1.85),(5.02,1.85),(5.59,1.28),(5.92,1.28),(6.38,.82),(6.38,-6.25),(7.75,-7.62)]),
]
PREVIAS += [("/PANEL_GPIO9",-11.90,.43)]
PREROUTE += [("/GND","F",.25,[(-4.29,3.45),(-5.1,2.64)])]
PREVIAS += [("/GND",-5.1,2.64),("/GND",-5.66,1.20)]

# ---- rev A.2 review fixes (reviews/astra-a2.md I1-I3, carbon-a2.md M2) ----
# I2: LDO_OUT crosses the pair's F.Cu reference with GND stitches on BOTH sides (were both north of it: 42 mm detour)
PREVIAS += [("/GND", -.44, 9.68)]
# I3 / M2: U7's caps and the ESD clamp return straight down to the B.Cu pour (were 15-17 mm round the USB-C shell)
PREVIAS += [("/GND", -3.65, -1.43), ("/GND", -1.06, -.68)]
# I1: C11 1 uF right at U4 VIN2 (TPS2116 CIN); C4 stays at the LDO output
PREROUTE += [("/LDO_OUT", "F", .35, [(-1.65, 4.68), (-1.65, 4.85), (-2.05, 5.25), (-2.05, 6.02)]),
             ("/GND", "F", .30, [(-2.05, 6.98), (-2.05, 7.40), (-2.52, 7.87)])]
PREVIAS += [("/GND", -2.52, 7.87)]
# C4's ground reached C3/U3 only through a 0.15 mm tie the A.2 autorouter happened to add under C4.1; lock it
PREROUTE += [("/GND", "F", .15, [(2.68, 5.25), (3.28, 4.65), (4.08, 4.65), (4.68, 5.25)])]

NOT_ASSEMBLED = {"J1"}                  # ships loose in the kit
NOT_PURCHASED = ("JP", "FID")           # copper features, not BOM lines

def load_fp(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(HW, "lib", "shuttle.pretty") if lib == "shuttle" else STOCK + lib + ".pretty"
    return pcbnew.FootprintLoad(path, name)

def netlist(path):
    n = parse(open(path, encoding="utf-8").read())
    comps = {}
    for c in find(first(n, "components"), "comp"):
        comps[first(c, "ref")[1]] = (first(c, "value")[1], first(c, "footprint")[1])
    pinnet = {}
    for net in find(first(n, "nets"), "net"):
        name = first(net, "name")[1]
        for node in find(net, "node"):
            pinnet[(first(node, "ref")[1], first(node, "pin")[1])] = name
    return comps, pinnet

def seg(b, x1, y1, x2, y2, layer, w=0.15):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(w)); b.Add(s)

def text(b, t, x, y, h=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False):
    o = pcbnew.PCB_TEXT(b); o.SetText(t); o.SetPosition(V(x, y)); o.SetLayer(layer)
    o.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h), pcbnew.FromMM(h))); o.SetTextThickness(pcbnew.FromMM(max(0.15, h * 0.15)))
    o.SetBold(bold)
    if rot: o.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    if layer in (pcbnew.B_SilkS, pcbnew.B_Fab): o.SetMirrored(True)
    b.Add(o)

def zone(b, net, layer, pts, keepout=False, name="", fills=False):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(not fills)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        if name: z.SetZoneName(name)
    else:
        z.SetNet(net); z.SetMinThickness(pcbnew.FromMM(0.2)); z.SetLocalClearance(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)   # reliefs: hand-soldered header pin, even 0402 wetting
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)   # no floating copper for spokes to land on
        z.SetThermalReliefGap(pcbnew.FromMM(0.25)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.35))
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
    b.Add(z); return z

def build(netpath):
    comps, pinnet = netlist(netpath)
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    # PCBWay standard 2-layer capability (conservative): 0.15 mm track/space, 0.3 mm drill, 0.6 mm via
    ds.m_TrackMinWidth = pcbnew.FromMM(0.15); ds.m_MinClearance = pcbnew.FromMM(0.15)
    ds.m_ViasMinSize = pcbnew.FromMM(0.6); ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.25)
    ds.m_ViasMinAnnularWidth = pcbnew.FromMM(0.15)   # PCBWay standard; ds.m_HoleClearance = pcbnew.FromMM(0.25)
    # matte-black mask (PCBWay): openings 0.05 mm past copper, >= 0.10 mm web; pads are >= 0.22 mm apart so every dam survives
    ds.m_SolderMaskExpansion = pcbnew.FromMM(0.05); ds.m_SolderMaskMinWidth = pcbnew.FromMM(0.10)
    nets = {}
    for name in sorted(set(pinnet.values())):
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni); nets[name] = ni
    for ref, (val, fpid) in comps.items():
        if ref.startswith("#"): continue
        fp = load_fp(fpid); fp.SetReference(ref); fp.SetValue(val)
        fp.SetFPIDAsString(fpid) if hasattr(fp, "SetFPIDAsString") else None
        x, y, rot, side = PLACE[ref]
        b.Add(fp)
        fp.SetPosition(V(x, y))
        if rot: fp.SetOrientationDegrees(rot)
        if side == "B": fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT if hasattr(pcbnew, "FLIP_DIRECTION_LEFT_RIGHT") else False)
        for p in fp.Pads():
            n = pinnet.get((ref, p.GetNumber()))
            if n: p.SetNet(nets[n])
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
        fp.Reference().SetTextThickness(pcbnew.FromMM(0.12))
        fp.Reference().SetVisible(False)
        if ref in NOT_ASSEMBLED: fp.SetDNP(True); fp.SetExcludedFromPosFiles(True); fp.SetExcludedFromBOM(True)
        if ref == "J2":   # shell tabs: large mechanical PTH, machine-soldered -> solid to GND (no spoke islands)
            for pd in fp.Pads():
                if pd.GetNumber() == "SH": pd.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if ref.startswith(NOT_PURCHASED): fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(ref.startswith("JP"))
    for (x1, y1, x2, y2) in [(X0, Y0, X1, Y0), (X1, Y0, X1, Y1), (X1, Y1, X0, Y1), (X0, Y1, X0, Y0)]:
        seg(b, x1, y1, x2, y2, pcbnew.Edge_Cuts, 0.1)
    # ground pour both layers, keep-outs under the module's two IPEX sockets (Heltec: no copper under the sockets)
    m = 0.2
    poly = [(X0 + m, Y0 + m), (X1 - m, Y0 + m), (X1 - m, Y1 - m), (X0 + m, Y1 - m)]
    zone(b, nets["/GND"], pcbnew.F_Cu, poly); zone(b, nets["/GND"], pcbnew.B_Cu, poly)
    mx, my = MOD
    # IPEX sockets: the stock footprint's outlines (4.39-8.30 mm from centre, rotated with the module): no copper under them
    for x0, x1, y0, y1, nm in ((mx + 4.39, mx + 8.30, my - 8.30, my - 4.39, "LoRa IPEX keepout"),
                               (mx - 8.30, mx - 4.39, my + 4.39, my + 8.30, "2.4G IPEX keepout")):
        for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
            zone(b, None, lay, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], keepout=True, name=nm)
    # no top-side tracks or vias under the module body, but the GND pour stays (reference plane for USB and RF)
    zone(b, None, pcbnew.F_Cu, [(mx - 7.9, my - 8.94), (mx + 7.9, my - 8.94), (mx + 7.9, my + 8.94), (mx - 7.9, my + 8.94)],
         keepout=True, name="under-module top keepout", fills=True)
    # nothing on the bottom directly under the LoRa RF pad (22)
    zone(b, None, pcbnew.B_Cu, [(mx + 7.3, my - 7.4), (mx + 10.2, my - 7.4), (mx + 10.2, my - 5.3), (mx + 7.3, my - 5.3)],
         keepout=True, name="LoRa pad keepout")
    # G2: no top copper but GND under the USB-C shell (forward of the contact row): the steel shell sits on the mask
    zone(b, None, pcbnew.F_Cu, [(-4.1, Y0 + 0.05), (4.1, Y0 + 0.05), (4.1, -6.1), (-4.1, -6.1)], keepout=True, name="USB-C shell keepout", fills=True)
    # hand routes (locked: Freerouting keeps them)
    L = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
    for net, lay, w, pts in PREROUTE:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(pcbnew.FromMM(w))
            t.SetLayer(L[lay]); t.SetNet(nets[net]); t.SetLocked(True); b.Add(t)
    for net, x, y in PREVIAS:
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3))
        v.SetNet(nets[net]); v.SetLocked(True); b.Add(v)
    b.GetPlotOptions().SetSubtractMaskFromSilk(True)   # G5: silk never prints on a pad or via opening
    # silkscreen (white on matte black: 0.15 mm min line, >= 0.8 mm text)
    # bottom (hidden once fitted): identity and compliance
    for i, t in enumerate(("CT62 SLOT SHUTTLE  rev A.2", "Contains FCC ID: 2A2GJ-HT-CT62", "US [ ]  EU [ ]   S/N _______", "CERN-OHL-S v2   N4OG")):
        # block shifted 0.8 mm west, FCC line 0.8 mm: keeps the +3V3 trunk vias near U1.12 clear of silk (G5)
        text(b, t, -0.8, Y1 - 1.6 - i * 1.6, (1.0, 0.8, 0.9, 1.0)[i], pcbnew.B_SilkS)
    text(b, "HEADERS GO ON THIS SIDE", 0, 12.0, 1.0, pcbnew.B_SilkS)
    text(b, "J9", -7.75, -9.6, 1.0, pcbnew.B_SilkS); text(b, "J11", 7.75, -9.6, 1.0, pcbnew.B_SilkS)
    # top (what you see when fitting): pin-1 dots matching the panel, socket names, which end faces the panel edge
    text(b, "J9", -7.75, -9.7, 1.0); text(b, "J11", 7.75, -9.7, 1.0)
    # same mark as the panel's silkscreen: a triangle in a rounded box between the socket rows, pointing at pin 1
    cx, cy = -2.4, 9.4
    tri = pcbnew.PCB_SHAPE(b); tri.SetShape(pcbnew.SHAPE_T_POLY); tri.SetFilled(True); tri.SetLayer(pcbnew.F_SilkS)
    tri.SetPolyPoints([V(cx, cy - 0.55), V(cx + 0.6, cy + 0.45), V(cx - 0.6, cy + 0.45)]); tri.SetWidth(pcbnew.FromMM(0.1)); b.Add(tri)
    box = pcbnew.PCB_SHAPE(b); box.SetShape(pcbnew.SHAPE_T_RECTANGLE); box.SetLayer(pcbnew.F_SilkS)
    box.SetStart(V(cx - 1.0, cy - 0.95)); box.SetEnd(V(cx + 1.0, cy + 0.8)); box.SetWidth(pcbnew.FromMM(0.15))
    if hasattr(box, "SetCornerRadius"): box.SetCornerRadius(pcbnew.FromMM(0.4))
    b.Add(box)
    text(b, "RST", -10.0, -1.6, 0.8, rot=90); text(b, "BOOT", 10.0, -1.6, 0.8, rot=90)   # solder jumpers (ship open)
    text(b, "RST", -11.9, -6.15, 0.9); text(b, "BOOT", 11.9, -6.15, 0.9)
    # U1's two U.FL jacks look identical: label each one beside the module (G12). 2.4G jack at pin 1, LoRa at pin 22.
    text(b, "2.4G", -11.4, 23.4, 0.8, rot=90); text(b, "LoRa", 8.2, 9.2, 0.8)   # just above the module corner with the LoRa jack
    for side in (pcbnew.F_SilkS,):   # bottom: the header outline already marks pin 1
        for px in (-9.55, 9.55):   # beside pin 1 of each socket row
            d = pcbnew.PCB_SHAPE(b); d.SetShape(pcbnew.SHAPE_T_CIRCLE); d.SetFilled(True); d.SetLayer(side)
            d.SetCenter(V(px, -7.62)); d.SetEnd(V(px + 0.45, -7.62)); d.SetWidth(pcbnew.FromMM(0.1)); b.Add(d)
    filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
    # fiducials: 2 mm mask opening + 0.6 mm footprint clearance that Freerouting can't see -> copper keepout around each
    for fp in b.GetFootprints():
        if not fp.GetReference().startswith("FID"): continue
        c = fp.GetPosition(); r = pcbnew.FromMM(1.2)   # 0.5 pad + 0.6 clearance + margin
        for lay in (pcbnew.F_Cu,):
            z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            z.SetLayer(lay); z.SetZoneName(fp.GetReference() + " keepout")
            o = z.Outline(); o.NewOutline()
            for (dx, dy) in ((-r, -r), (r, -r), (r, r), (-r, r)): o.Append(c.x + dx, c.y + dy)
            b.Add(z)

    # F13/G5: no vias under any silkscreen -- board text and graphics and footprint graphics (router and stitcher
    # respect rule areas; tracks may still pass). One thin box per line segment so outlines don't block their insides.
    def silk_boxes():
        for d in b.GetDrawings():
            if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS): yield d.GetBoundingBox()
        for fp in b.GetFootprints():
            for g in fp.GraphicalItems():
                if g.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS): continue
                if g.Type() in (pcbnew.PCB_TEXT_T, pcbnew.PCB_FIELD_T) and not g.IsVisible(): continue
                if g.Type() == pcbnew.PCB_SHAPE_T and g.GetShape() == pcbnew.SHAPE_T_RECTANGLE and not g.IsAnyFill():
                    c = g.GetRectCorners()
                    for k in range(4):
                        bx = pcbnew.BOX2I(c[k], pcbnew.VECTOR2I(0, 0)); bx.Merge(c[(k + 1) % 4]); bx.Inflate(g.GetWidth() // 2); yield bx
                else: yield g.GetBoundingBox()
    for bb in list(silk_boxes()):
        m = pcbnew.FromMM(0.1)   # + the router's 0.2 mm clearance + 0.3 via ring: drill >= 0.45 mm from silk (G5 needs 0.1)
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
        z.SetZoneName("no vias under silk")
        o = z.Outline(); o.NewOutline()
        for (x, y) in ((bb.GetLeft() - m, bb.GetTop() - m), (bb.GetRight() + m, bb.GetTop() - m),
                       (bb.GetRight() + m, bb.GetBottom() + m), (bb.GetLeft() - m, bb.GetBottom() + m)):
            o.Append(int(x), int(y))
        b.Add(z)
    return b

if __name__ == "__main__":
    out = os.path.join(HW, "ct62-slot-shuttle.kicad_pcb")
    b = build(sys.argv[1]); b.Save(out); print("saved", out)
