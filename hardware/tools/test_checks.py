"""Prove the checkers: the real design passes, and every deliberately broken copy fails on the check it targets.
usage (KiCad python): python test_checks.py <netlist.net> <board.kicad_pcb>       exit 1 on any failure"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import check_design as cd, check_board as cb

def nl_helpers(comps, nets):
    pinnet = {rp: n for n, ms in nets.items() for rp in ms}
    def move(ref, pin, new):
        old = pinnet.get((ref, pin))
        if old: nets[old].discard((ref, pin))
        nets.setdefault(new, set()).add((ref, pin)); pinnet[(ref, pin)] = new
    def drop(ref):
        comps.pop(ref)
        for ms in nets.values():
            for rp in [x for x in ms if x[0] == ref]: ms.discard(rp)
    def add(ref, value, fp, conn):
        comps[ref] = {"value": value, "fp": fp}
        for p, n in conn.items(): move(ref, p, n)
    def r_between(a, b):
        return [r for r in comps if r.startswith("R") and {pinnet.get((r, "1")), pinnet.get((r, "2"))} == {a, b}]
    def find(pred): return [r for r, c in comps.items() if pred(r, c)]
    return pinnet, move, drop, add, r_between, find

def netlist_mutations():
    def m(fn):
        def go(comps, nets):
            pn, move, drop, add, rb, find = nl_helpers(comps, nets); fn(comps, nets, pn, move, drop, add, rb, find)
        return go
    mux = lambda f: f(lambda r, c: c["value"].startswith("TPS2116"))[0]
    buf_tx = lambda pn, f: [r for r in f(lambda r, c: c["value"].startswith("SN74LVC1T45")) if pn.get((r, "3")) == pn[("U1", "20")]][0]
    return [
     ("F1", "LM66100 back in", m(lambda c, n, pn, mv, d, a, rb, f: a("U9", "LM66100DCK", "x", {"1": "P3V3_PANEL", "3": "GND", "6": "+3V3"}))),
     ("F1", "PR1 divider top 330k", m(lambda c, n, pn, mv, d, a, rb, f: c[rb(pn[(mux(f), "4")], "P3V3_PANEL")[0]].update(value="330k"))),
     ("F1", "MODE to GND (manual mode)", m(lambda c, n, pn, mv, d, a, rb, f: mv(mux(f), "5", "GND"))),
     ("F1", "0R between panel 3V3 and +3V3", m(lambda c, n, pn, mv, d, a, rb, f: a("R99", "0R", "x", {"1": "P3V3_PANEL", "2": "+3V3"}))),
     ("F4", "no panel-rail pull-down", m(lambda c, n, pn, mv, d, a, rb, f: d(rb("P3V3_PANEL", "GND")[0] if [r for r in rb("P3V3_PANEL", "GND")] else "nope"))),
     ("F4", "C3 TX straight to panel RX", m(lambda c, n, pn, mv, d, a, rb, f: mv("U1", "20", "PANEL_RX"))),
     ("F4", "TX buffer DIR to GND", m(lambda c, n, pn, mv, d, a, rb, f: mv(buf_tx(pn, f), "5", "GND"))),
     ("F4", "C3 RX pull-up removed", m(lambda c, n, pn, mv, d, a, rb, f: d(rb(pn[("U1", "19")], "+3V3")[0]))),
     ("F4", "pull-up on panel TX to +3V3", m(lambda c, n, pn, mv, d, a, rb, f: mv(rb("PANEL_TX", "P3V3_PANEL")[0], [p for p in ("1", "2") if pn[(rb("PANEL_TX", "P3V3_PANEL")[0], p)] == "P3V3_PANEL"][0], "+3V3"))),
     ("F5", "ESD with a VBUS pin", m(lambda c, n, pn, mv, d, a, rb, f: mv(f(lambda r, x: x["value"].startswith("TPD"))[0], "3", "VBUS"))),
     ("F5", "no VBUS bleed", m(lambda c, n, pn, mv, d, a, rb, f: d(rb("VBUS_F", "GND")[0]))),
     ("F2", "jumper bypassed", m(lambda c, n, pn, mv, d, a, rb, f: mv("J1", "12", pn[("Q1", "1")]))),
     ("F3", "gate pull-down 100k", m(lambda c, n, pn, mv, d, a, rb, f: c[rb(pn[("Q1", "1")], "GND")[0]].update(value="100k"))),
     ("F3", "pull-down on the panel side of the jumper", m(lambda c, n, pn, mv, d, a, rb, f: mv(rb(pn[("Q2", "1")], "GND")[0], [p for p in ("1", "2") if pn[(rb(pn[("Q2", "1")], "GND")[0], p)] == pn[("Q2", "1")]][0], pn[("J1", "13")]))),
     ("F14", "custom CT62 footprint", m(lambda c, n, pn, mv, d, a, rb, f: c["U1"].update(fp="shuttle:HT-CT62"))),
     ("strap", "IO9 pull-up removed", m(lambda c, n, pn, mv, d, a, rb, f: d(rb(pn[("U1", "15")], "+3V3")[0]))),
     # G8 (rev A.1 review, Astra M1): faults the A.1 checker let through
     ("G8", "U1 D+/D- swapped", m(lambda c, n, pn, mv, d, a, rb, f: (mv("U1", "17", "USB_DP"), mv("U1", "18", "USB_DM")))),
     ("G8", "J2 B6 and A5 swapped", m(lambda c, n, pn, mv, d, a, rb, f: (mv("J2", "B6", "CC1"), mv("J2", "A5", "USB_DP")))),
     ("G8", "ESD IO2 and GND swapped", m(lambda c, n, pn, mv, d, a, rb, f: (mv(f(lambda r, x: x["value"].startswith("TPD"))[0], "2", "GND"), mv(f(lambda r, x: x["value"].startswith("TPD"))[0], "3", "USB_DM")))),
     ("G8", "CC1 resistor 51k", m(lambda c, n, pn, mv, d, a, rb, f: c[rb("CC1", "GND")[0]].update(value="51k"))),
     ("G8", "fuse removed", m(lambda c, n, pn, mv, d, a, rb, f: d(f(lambda r, x: "Fuse" in x["fp"])[0]))),
     ("G8", "fuse replaced by 0R", m(lambda c, n, pn, mv, d, a, rb, f: c[f(lambda r, x: "Fuse" in x["fp"])[0]].update(value="0R"))),
     ("G8", "LDO output on VBUS_F", m(lambda c, n, pn, mv, d, a, rb, f: mv(f(lambda r, x: x["value"].startswith("AP2112"))[0], "5", "VBUS_F"))),
     ("G8", "module VDD on VBUS_F", m(lambda c, n, pn, mv, d, a, rb, f: mv("U1", "12", "VBUS_F"))),
     ("G8", "RESET gate pull-down 0R", m(lambda c, n, pn, mv, d, a, rb, f: c[rb(pn[("Q1", "1")], "GND")[0]].update(value="0R"))),
     ("G8", "C3 TX pull-up 0R", m(lambda c, n, pn, mv, d, a, rb, f: c[rb(pn[("U1", "20")], "+3V3")[0]].update(value="0R"))),
     ("G8", "bulk cap 100nF", m(lambda c, n, pn, mv, d, a, rb, f: c["C1"].update(value="100nF"))),
     ("G8", "EN cap 1pF", m(lambda c, n, pn, mv, d, a, rb, f: c[[r for r in f(lambda r, x: r.startswith("C")) if {pn.get((r, "1")), pn.get((r, "2"))} == {pn[("U1", "11")], "GND"}][0]].update(value="1pF"))),
     ("G8", "buffer lost its local decoupling", m(lambda c, n, pn, mv, d, a, rb, f: d([r for r in f(lambda r, x: x["value"] == "100nF") if "P3V3_PANEL" in {pn.get((r, "1")), pn.get((r, "2"))}][0]))),
     ("G8", "fuse rated 10A", m(lambda c, n, pn, mv, d, a, rb, f: c[f(lambda r, x: "Fuse" in x["fp"])[0]].update(value="10A"))),
     ("G8", "fuse rated 0A", m(lambda c, n, pn, mv, d, a, rb, f: c[f(lambda r, x: "Fuse" in x["fp"])[0]].update(value="0A"))),
     ("G7", "divider tolerance 11%", m(lambda c, n, pn, mv, d, a, rb, f: c[rb(pn[(mux(f), "4")], "P3V3_PANEL")[0]].update(value="180k 11%"))),
     ("G8", "module 100nF is 1pF", m(lambda c, n, pn, mv, d, a, rb, f: c["C2"].update(value="1pF"))),
     ("G8", "mux VIN2 cap is 22uF", m(lambda c, n, pn, mv, d, a, rb, f: c["C11"].update(value="22uF"))),    # A.2-fix review, Astra M4
     ("G8", "LDO output cap is 4.7uF", m(lambda c, n, pn, mv, d, a, rb, f: c["C4"].update(value="4.7uF"))),
     ("G8", "fuse hold 750mA", m(lambda c, n, pn, mv, d, a, rb, f: c[f(lambda r, x: "Fuse" in x["fp"])[0]].update(value="750mA"))),
     ("G8", "mux VIN2 lost its input cap", m(lambda c, n, pn, mv, d, a, rb, f: d([r for r in f(lambda r, x: r.startswith("C")) if {pn.get((r, "1")), pn.get((r, "2"))} == {"LDO_OUT", "GND"} and r != "C4"][0]))),
     ("G7", "divider resistor not marked 1 %", m(lambda c, n, pn, mv, d, a, rb, f: c[rb(pn[(mux(f), "4")], "P3V3_PANEL")[0]].update(value="180k"))),
    ]

_KEEP = []

def board_mutations():
    def fp(b, ref): return {f.GetReference(): f for f in b.GetFootprints()}[ref]
    def nudge(b, ref, dy):
        f = fp(b, ref); p = f.GetPosition(); f.SetPosition(pcbnew.VECTOR2I(p.x, p.y + pcbnew.FromMM(dy)))
    def via_near(b):
        pad = [p for p in fp(b, "U3").Pads()][0]; v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(pad.GetPosition().x, pad.GetPosition().y + pad.GetSize().y // 2 + pcbnew.FromMM(0.35)))
        v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); b.Add(v)
    def widen(b):
        p = [p for p in fp(b, "J2").Pads() if p.GetNumber() == "A6"][0]; s = p.GetSize(); p.SetSize(pcbnew.VECTOR2I(s.x + pcbnew.FromMM(0.08), s.y))
    def pin1(b):
        t = pcbnew.PCB_TEXT(b); t.SetText("PIN 1"); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100), pcbnew.FromMM(110))); b.Add(t)
    def paste(b):
        for p in fp(b, "JP1").Pads():
            ls = p.GetLayerSet(); ls.AddLayer(pcbnew.F_Paste); p.SetLayerSet(ls)
    def nofid(b):
        f = [f for f in b.GetFootprints() if f.GetFPIDAsString().startswith("Fiducial:")][0]; _KEEP.append(f); b.Remove(f)
    def full(b):
        for z in b.Zones():
            if not z.GetIsRuleArea(): z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    def web(b): b.GetDesignSettings().m_SolderMaskMinWidth = 0
    def usb_tracks(b, net, layer=None):
        return [t for t in b.GetTracks() if t.GetNetname() == net and t.Type() == pcbnew.PCB_TRACE_T and (layer is None or t.GetLayer() == layer)]
    def split_pair(b):      # push the B.Cu D- run 3 mm away from D+
        for t in usb_tracks(b, "/USB_DM", pcbnew.B_Cu): t.Move(pcbnew.VECTOR2I(pcbnew.FromMM(-3), 0))
    def esd_branch(b): nudge_x(b, "U2", -1.5)
    def no_top_gnd(b):     # removed items stay referenced: KiCad 10 frees them and later walks crash
        for z in [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.F_Cu]: _KEEP.append(z); b.Remove(z)
    def under_shell(b):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(98.5), pcbnew.FromMM(91.0))); t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(101.5), pcbnew.FromMM(91.0)))
        t.SetWidth(pcbnew.FromMM(0.25)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("/CC2")); b.Add(t)
    def thin_trunk(b):
        ts = sorted(usb_tracks(b, "/+3V3", pcbnew.B_Cu), key=lambda t: -t.GetLength())
        ts[0].SetWidth(pcbnew.FromMM(0.15))
    def far_bypass(b): nudge_x(b, "C7", -4.0)
    def seg_at(b, net, layer, x0, y0, x1, y1):     # the track with these endpoints (either order), board coords + 100
        want = {(round(x0 + 100, 2), round(y0 + 100, 2)), (round(x1 + 100, 2), round(y1 + 100, 2))}
        for t in usb_tracks(b, net, layer):
            got = {(round(pcbnew.ToMM(t.GetStart().x), 2), round(pcbnew.ToMM(t.GetStart().y), 2)), (round(pcbnew.ToMM(t.GetEnd().x), 2), round(pcbnew.ToMM(t.GetEnd().y), 2))}
            if got == want: return t
        raise LookupError(f"{net} segment ({x0},{y0})-({x1},{y1}) not found")
    def neck_mid(b):     # A.2 review (Astra I5): 3.25 mm of 0.15 mm starting 0.71 mm from J1.5 escaped the neck rule
        seg_at(b, "/P3V3_PANEL", pcbnew.B_Cu, -7.75, 1.83, -5.45, -0.47).SetWidth(pcbnew.FromMM(0.15))
    def neck_vbus(b):    # A.2 review (Astra I5, Carbon M1): VBUS was not a graded supply path
        seg_at(b, "/VBUS", pcbnew.B_Cu, 2.92, -4.03, 4.855, -2.095).SetWidth(pcbnew.FromMM(0.15))
    def drop_via(b, net, x, y):
        v = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == net
             and abs(pcbnew.ToMM(v.GetPosition().x) - 100 - x) < 0.01 and abs(pcbnew.ToMM(v.GetPosition().y) - 100 - y) < 0.01]
        if not v: raise LookupError(f"no {net} via at ({x},{y})")
        _KEEP.append(v[0]); b.Remove(v[0]); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    def u7_return(b): drop_via(b, "/GND", -3.65, -1.43)     # Astra I3 / Carbon M2
    def pair_stitch(b): drop_via(b, "/GND", -0.44, 9.68)    # Astra I2
    def c3rx_stitch(b): drop_via(b, "/GND", -0.44, 5.40)    # A.2-fix review, Astra I2 / Ergo M2: gap whose edge sits in a via exclusion
    def vbus_bridge(w):  # A.2-fix review, Astra I3: the B.Cu bridge from the far VBUS land
        return lambda b: seg_at(b, "/VBUS", pcbnew.B_Cu, -2.55, -5.50, 2.52, -5.50).SetWidth(pcbnew.FromMM(w))
    def pair_slot(b):    # Carbon M4: one 2.6 mm wide cut under the pair's B.Cu run
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(99.4), pcbnew.FromMM(113.0)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(101.6), pcbnew.FromMM(113.0))); t.SetWidth(pcbnew.FromMM(2.6))
        t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("/IO9")); b.Add(t); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    def thin_panel(b):   # the long P3V3_PANEL crossing to U6 (a supply path, not a pull-up) necked to 0.15 mm
        ts = sorted(usb_tracks(b, "/P3V3_PANEL", pcbnew.B_Cu), key=lambda t: -t.GetLength())
        [t for t in ts if t.IsLocked()][0].SetWidth(pcbnew.FromMM(0.15))
    def nudge_x(b, ref, dx):
        f = fp(b, ref); p = f.GetPosition(); f.SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(dx), p.y))
    def silk_via(b):
        tri = [d for d in b.GetDrawings() if d.Type() == pcbnew.PCB_SHAPE_T and d.GetLayer() == pcbnew.F_SilkS and d.GetShape() == pcbnew.SHAPE_T_POLY][0]
        v = pcbnew.PCB_VIA(b); v.SetPosition(tri.GetBoundingBox().GetCenter()); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); b.Add(v)
    def no_subtract(b): b.GetPlotOptions().SetSubtractMaskFromSilk(False)
    def j1_bom(b): fp(b, "J1").SetExcludedFromBOM(False)
    def crowd_j1(b):   # an 0402 pad 0.5 mm from a header pad
        f = fp(b, "C6"); p = [q for q in fp(b, "J1").Pads() if q.GetNumber() == "5"][0].GetPosition()
        f.SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(0.85 + 0.5 + 0.31), p.y))
    def fid_cluster(b):
        f = fp(b, "FID2"); f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(112.4), pcbnew.FromMM(118.5)))
    def same_net_gap(b):    # two adjacent same-net pads 0.12 mm apart: still needs a mask dam
        u = fp(b, "U4"); p2, p3 = [q for q in u.Pads() if q.GetNumber() == "2"][0], [q for q in u.Pads() if q.GetNumber() == "3"][0]
        p3.SetNet(p2.GetNet()); q = p3.GetPosition(); d = 1 if q.y > p2.GetPosition().y else -1
        p3.SetPosition(pcbnew.VECTOR2I(q.x, q.y - d * pcbnew.FromMM(0.11)))   # 0.12 mm to pin 2, 0.34 mm to pin 4
    def swap_ant(b):        # 2026-12-14: the U.FL labels swapped
        t = {d.GetText(): d for d in b.GetDrawings() if d.Type() == pcbnew.PCB_TEXT_T and d.GetText() in ("2.4G", "LoRa")}
        t["2.4G"].SetText("LoRa"); t["LoRa"].SetText("2.4G")
    def no_ant(b):
        for d in b.GetDrawings():
            if d.Type() == pcbnew.PCB_TEXT_T and d.GetText() == "LoRa": d.SetText("")
    def cross_fp_gap(b):    # pads of two different parts 0.1 mm apart
        a = [q for q in fp(b, "U6").Pads() if q.GetNumber() == "1"][0]; f = fp(b, "C9")
        f.SetPosition(pcbnew.VECTOR2I(a.GetPosition().x, a.GetPosition().y - pcbnew.FromMM(0.175 + 0.1 + 0.28 + 0.48)))
    return [
     ("G1", "D- pulled 3 mm away from D+", split_pair),
     ("G1", "ESD clamp off the line (branch)", esd_branch),
     ("G1", "top GND reference removed", no_top_gnd),
     ("G2", "CC2 track under the USB-C shell", under_shell),
     ("G3", "U4 -> U1.12 trunk necked to 0.15 mm", thin_trunk),
     ("G3", "buffer bypass cap moved away", far_bypass),
     ("G3", "panel supply path to U6 necked to 0.15 mm", thin_panel),
     ("G3", "3.25 mm neck starting next to J1.5", neck_mid),
     ("G3", "VBUS feed necked to 0.15 mm", neck_vbus),
     ("G11", "U7 cap-side GND stitch removed", u7_return),
     ("G11", "GND stitch at the LDO crossing under the pair removed", pair_stitch),
     ("G1", "2.6 mm reference slot under the pair", pair_slot),
     ("G11", "GND stitch upstream of the C3_RX crossing removed", c3rx_stitch),
     ("G3", "far VBUS land bridge necked to 0.15 mm", vbus_bridge(0.15)),
     ("G3", "far VBUS land bridge at 0.25 mm", vbus_bridge(0.25)),
     ("G12", "antenna labels swapped", swap_ant),
     ("G12", "LoRa label missing", no_ant),
     ("G5", "via under the pin-1 triangle", silk_via),
     ("G5", "silk not clipped by mask", no_subtract),
     ("F7", "J1 back in the BOM", j1_bom),
     ("G9", "0402 crowding a header pad", crowd_j1),
     ("G10", "fiducials clustered", fid_cluster),
     ("F10", "same-net pads without a mask dam", same_net_gap),
     ("F10", "two parts' pads 0.1 mm apart", cross_fp_gap),
     ("F7", "J1 populated", lambda b: fp(b, "J1").SetDNP(False)),
     ("F11", "J2 back at rev A position", lambda b: nudge(b, "J2", 0.46)),
     ("F9", "solid pour connections", full),
     ("F8", "via next to an SMD pad", via_near),
     ("F10", "USB-C pad widened", widen),
     ("F15", "a fiducial removed", nofid),
     ("F12", "'PIN 1' text", pin1),
     ("F2", "paste on JP1", paste),
     ("F10", "no mask web rule", web),
    ]

# every rev A.1 review finding the board checker now covers must flag the A.1 board itself
A1_MUST_FAIL = ("G1", "G2", "G3", "G5", "G9", "G10")

def main(netpath, pcbpath):
    bad = []
    real = cd.run(netpath)
    if real: bad.append(f"real netlist fails {len(real)} checks: " + "; ".join(real[:6]) + (" ..." if len(real) > 6 else ""))
    model = cd.load(netpath)
    for tag, name, fn in netlist_mutations():
        comps, nets = copy.deepcopy(model)
        try: fn(comps, nets)
        except Exception as e:
            bad.append(f"netlist mutation '{name}' could not be applied: {type(e).__name__} {e}"); continue
        hits = [f for f in cd.run_model(comps, nets) if f.startswith(tag + ":")]
        if not hits: bad.append(f"netlist mutation '{name}' was NOT caught by {tag}")
    realb = cb.run(pcbnew.LoadBoard(pcbpath), gnd=True)
    if realb: bad.append(f"real board fails {len(realb)} checks: " + "; ".join(realb[:6]) + (" ..." if len(realb) > 6 else ""))
    for tag, name, fn in board_mutations():
        b = pcbnew.LoadBoard(pcbpath)
        try: fn(b)
        except Exception as e:
            bad.append(f"board mutation '{name}' could not be applied: {type(e).__name__} {e}"); continue
        if not [f for f in cb.run(b, gnd=(tag == "G11")) if f.startswith(tag + ":")]: bad.append(f"board mutation '{name}' was NOT caught by {tag}")
    old = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "rev-a1.kicad_pcb")
    flagged = cb.run(pcbnew.LoadBoard(old), gnd=True)
    for tag in A1_MUST_FAIL:
        if not [f for f in flagged if f.startswith(tag + ":")]: bad.append(f"rev A.1 fixture board was NOT flagged by {tag}")
    # G11 flag (A.2-fix review, Astra M2): off means off; on with no ground pour is a failure, not a silent skip
    if [f for f in cb.run(pcbnew.LoadBoard(old), gnd=False) if f.startswith("G11:")]: bad.append("run(gnd=False) still ran G11")
    b = pcbnew.LoadBoard(pcbpath)
    for z in [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "/GND"]: _KEEP.append(z); b.Remove(z)
    if not [f for f in cb.run(b, gnd=True) if f.startswith("G11:")]: bad.append("G11 stayed silent with every GND pour removed")
    # G4 (A.2 review, Astra M3): the fit-test comparison must see a drill-only change
    import make_fit_test as mf
    b = pcbnew.LoadBoard(pcbpath); before = mf.geometry(b)
    p1 = [p for p in b.FindFootprintByReference("J1").Pads() if p.GetNumber() == "1"][0]
    p1.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.7), pcbnew.FromMM(0.7)))
    if mf.geometry(b) == before: bad.append("fit-test geometry did NOT see a J1.1 drill change")
    b = pcbnew.LoadBoard(pcbpath); before = mf.geometry(b)     # A.2-fix review, Astra M3: corner radius
    a6 = [p for p in b.FindFootprintByReference("J2").Pads() if p.GetNumber() == "A6"][0]
    a6.SetRoundRectRadiusRatio(pcbnew.F_Cu, 0.46) if a6.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_ROUNDRECT else a6.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_ROUNDRECT)
    if mf.geometry(b) == before: bad.append("fit-test geometry did NOT see a J2.A6 corner-radius change")
    nn, nb = len(netlist_mutations()), len(board_mutations())
    for x in bad: print("FAIL", x)
    print(f"ALL PASS (real design clean; {nn} netlist + {nb} board mutations + 2 fit-test mutations caught; "
          f"A.1 board flagged on {len(A1_MUST_FAIL)} layout groups)" if not bad else f"{len(bad)} failures")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
