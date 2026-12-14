"""Layout checks DRC doesn't cover.
Rev A findings: reviews/rev-a-consolidated.md (F*).  Rev A.1 findings: reviews/rev-a1-consolidated.md (G*).
Geometry uses KiCad's real pad/track shapes (SHAPE.Collide), not bounding boxes.
usage (KiCad python): python check_board.py <board.kicad_pcb>      exit 1 on any failure"""
import sys, os, math, heapq
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MM = pcbnew.ToMM
FM = pcbnew.FromMM
PAD_GAP = 0.22          # PCBWay matte-black mask needs >= 0.22 mm copper between pads to keep a mask dam (any nets)
VIA_TO_PAD = 0.25       # drill edge to SMD pad copper: keeps a mask dam so paste can't wick into the via
OVERHANG = (0.3, 0.8)   # USB-C shell past the board edge (Hroparts layout: ~0.5 mm)
MIN_WEB = 0.10          # solder-mask minimum web enforced by KiCad
# G1 USB pair
USB_MAX_LEN = 40.0      # connector pad -> module pad, mm (A.1: 55-59 mm)
USB_MAX_SKEW = 3.0      # |D+ - D-| per plug orientation, mm
USB_PAIR_DIST = 1.4     # centreline distance that counts as "coupled", same layer
USB_COUPLED = 0.80      # fraction of each line's copper that must be coupled
USB_REF = 0.90          # fraction of each line's copper with filled GND directly on the other layer, outside the breakouts:
BREAKOUT = 2.0          #   within this of a USB-C contact or U1.17/18 the pads themselves leave no room for a reference
VIA_ZONE = 1.0          #   (the interleaved A/B joint, the module entry) -- and within this of the pair's own layer vias
# G3 power
TRUNK_W = 0.40          # U4 VOUT -> U1.12 trunk width (necks allowed within NECK mm of a U4 pad)
NECK, NECK_W = 1.0, 0.25
TRUNK_MAX = 42.0        # mm (A.1: 60 mm)
POWER_W = 0.35          # every supply-path segment: narrower copper only within NECK of a pad of that net, and never < NECK_MIN
NECK_MIN = 0.20
SUPPLY = {              # net: (source pads, load pads). Pull-up/divider branches (R*) and the buffers' DIR pins are not supply paths.
    "/+3V3": ([("U4", "2"), ("U4", "7")], [("U1", "12"), ("U7", "6"), ("U6", "1"), ("C1", None), ("C2", None), ("C7", None), ("C9", None)]),
    "/P3V3_PANEL": ([("J1", "5")], [("U4", "3"), ("U4", "5"), ("U7", "1"), ("U6", "6"), ("C6", None), ("C8", None), ("C10", None)]),
    "/LDO_OUT": ([("U3", "5")], [("U4", "6"), ("C4", None), ("C11", None)]),
    "/VBUS": ([("J2", "A4"), ("J2", "B4"), ("J2", "A9"), ("J2", "B9")], [("F1", "1")]),
    "/VBUS_F": ([("F1", "2")], [("U3", "1"), ("C3", None)]),
}
BYPASS = {("U4", "3"): 3.0, ("U4", "6"): 3.0, ("U7", "1"): 3.0, ("U7", "6"): 3.0, ("U6", "1"): 3.0, ("U6", "6"): 3.0,
          ("U3", "1"): 3.0, ("U3", "5"): 3.0, ("U1", "12"): 6.0}   # supply pin -> max routed length to its nearest cap (spec 6)
# G11 (A.2 review: Astra I2/I3, Carbon M2): the GROUND half of each loop, over real GND copper on both layers
#   (gnd_paths: 0.1 mm grid, 1.6 mm per layer change, pad edge to pad edge)
GND_RET = [(("U7", "2"), ("C7", "C8"), 10.0), (("U6", "2"), ("C9", "C10"), 10.0), (("U1", "13"), ("C2",), 10.0),   # logic decoupling
           (("U4", "1"), ("C6", "C11"), 12.0), (("U3", "2"), ("C3", "C4"), 12.0),   # power-path in/out caps (mux, LDO)
           (("U1", "13"), ("C1",), 15.0),     # bulk
           (("U2", "3"), ("J2",), 15.0)]      # ESD clamp -> any USB-C ground contact / shell
SUPPLY_EACH = {"/VBUS"}  # every physical source land must reach the load at width (A.2-fix review, Astra I3: the far USB-C land)
PAIR_DETOUR = 10.0
TAIL_MAX = 1.0          # unreferenced pair copper outside the breakouts that ends at a layer change (no far side to bridge)
NOTES = []              # printed, not failures      # where the USB pair crosses a gap in its reference, the GND path around it <= gap + this
J1_CLEAR = 1.0          # G9: iron clearance from a header pad to any SMD pad
FID_SPAN = 20.0         # G10: fiducials span at least this in X and in Y

def P(v): return (v.x, v.y)

def seg_pts(t, step=0.2):
    a, b = t.GetStart(), t.GetEnd(); L = MM(int((b - a).EuclideanNorm()))
    n = max(1, int(L / step))
    return [pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * k / n), int(a.y + (b.y - a.y) * k / n)) for k in range(n + 1)], L

def pt_seg(p, t):
    a, b = t.GetStart(), t.GetEnd(); ax, ay, bx, by, px, py = a.x, a.y, b.x, b.y, p.x, p.y
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return MM(int(math.hypot(px - ax - u * dx, py - ay - u * dy)))

class NetGraph:
    """Routed copper of one net as a graph: track ends, vias, pads. Shortest routed path between two pads."""
    def __init__(self, b, netname):
        self.adj = {}
        tracks = [t for t in b.GetTracks() if t.GetNetname() == netname]
        vias = [v for v in tracks if v.Type() == pcbnew.PCB_VIA_T]
        pads = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == netname]
        def edge(a, c, w, t=None):
            self.adj.setdefault(a, []).append((c, w, t)); self.adj.setdefault(c, []).append((a, w, t))
        for v in vias:
            for l in (pcbnew.F_Cu, pcbnew.B_Cu): edge(("v", P(v.GetPosition())), (P(v.GetPosition()), l), 0)
        for t in tracks:
            if t.Type() == pcbnew.PCB_VIA_T: continue
            l = t.GetLayer()
            edge((P(t.GetStart()), l), (P(t.GetEnd()), l), MM(int(t.GetLength())), t)
            for e in (t.GetStart(), t.GetEnd()):
                for v in vias:
                    if (e - v.GetPosition()).EuclideanNorm() <= v.GetWidth(l) / 2: edge((P(e), l), (P(v.GetPosition()), l), 0)
                for p in pads:
                    if p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(pcbnew.VECTOR2I(e), 0):
                        edge(("p", p.GetParentFootprint().GetReference(), p.GetNumber()), (P(e), l), 0)
    def path(self, src, dst):
        """(length mm, [tracks], [nodes]) of the shortest routed path between two pad keys; (None, [], []) if unrouted."""
        dist = {src: 0.0}; prev = {}; q = [(0.0, 0, src)]; k = 1
        while q:
            d, _, n = heapq.heappop(q)
            if n == dst: break
            if d > dist.get(n, 1e18): continue
            for m, w, t in self.adj.get(n, []):
                if d + w < dist.get(m, 1e18):
                    dist[m] = d + w; prev[m] = (n, t); heapq.heappush(q, (d + w, k, m)); k += 1
        if dst not in dist: return None, [], []
        ts, nodes, n = [], [dst], dst
        while n != src:
            n, t = prev[n]; nodes.append(n)
            if t is not None: ts.append(t)
        return dist[dst], ts, nodes

def bare_len(t, centres, step=0.05):
    """mm of track t lying farther than NECK from every pad centre in `centres` (the part a neck can't excuse)."""
    pts, L = seg_pts(t, step)
    if L == 0: return 0.0
    far = sum(1 for p in pts if all((p - q).EuclideanNorm() > FM(NECK) for q in centres))
    return L * far / len(pts)

def pad(fps, ref, num):
    return [p for p in fps[ref].Pads() if p.GetNumber() == num][0]

def run(b, gnd=False):
    fails = []
    def check(cond, msg):
        if not cond: fails.append(msg)
    fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
    tracks = list(b.GetTracks())
    vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T]
    smd = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.IsOnLayer(pcbnew.F_Cu)]
    shape = {id(p): p.GetEffectiveShape(pcbnew.F_Cu) for p in smd}

    # F7: slot headers ship loose -> J1 never in the assembly files or the BOM
    j1 = fps.get("J1")
    check(j1 and j1.IsDNP() and j1.IsExcludedFromPosFiles() and j1.IsExcludedFromBOM(), "F7: J1 must be DNP, excluded from position files and from the BOM")
    # F14: stock CT62 land pattern
    u1 = fps.get("U1")
    check(u1 and u1.GetFPIDAsString() == "RF_Module:Heltec_HT-CT62", f"F14: U1 footprint {u1.GetFPIDAsString() if u1 else None}")
    # F11: USB-C shell overhangs the board edge per the Hroparts layout
    edge_y = min(MM(s.GetBoundingBox().GetTop()) for s in b.GetDrawings() if s.GetLayer() == pcbnew.Edge_Cuts)
    j2 = fps.get("J2")
    if j2:
        fab = [g for g in j2.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and g.Type() == pcbnew.PCB_SHAPE_T]
        mouth = min(MM(g.GetBoundingBox().GetTop()) for g in fab)
        ov = edge_y - mouth
        check(OVERHANG[0] <= ov <= OVERHANG[1], f"F11: USB-C overhang {ov:.2f} mm, want {OVERHANG[0]}-{OVERHANG[1]}")
    # F10: copper gap between any two SMD pads (any nets, any parts; real shapes). Coincident pads (USB-C A/B) are one land.
    for i in range(len(smd)):
        a = smd[i]; ab = a.GetBoundingBox(); ab.Inflate(FM(PAD_GAP))
        for k in range(i + 1, len(smd)):
            c = smd[k]
            if a.GetPosition() == c.GetPosition() or not ab.Intersects(c.GetBoundingBox()): continue
            if shape[id(a)].Collide(shape[id(c)], FM(PAD_GAP) - 1):
                fails.append(f"F10: {a.GetParentFootprint().GetReference()}.{a.GetNumber()} / {c.GetParentFootprint().GetReference()}.{c.GetNumber()} copper gap < {PAD_GAP} mm")
    # F9: thermal reliefs on the GND pours
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        check(z.GetPadConnection() == pcbnew.ZONE_CONNECTION_THERMAL, f"F9: zone {z.GetNetname()} on {pcbnew.LayerName(z.GetLayer())} is not thermal-relief")
    # F8: vias keep clear of SMD pads (any net)
    for v in vias:
        hole = pcbnew.SHAPE_CIRCLE(v.GetPosition(), int(v.GetDrillValue() / 2))
        for p in smd:
            if p.GetBoundingBox().Distance(v.GetPosition()) > FM(2): continue
            if shape[id(p)].Collide(hole, FM(VIA_TO_PAD) - 1):
                fails.append(f"F8: via at ({MM(v.GetPosition().x):.2f},{MM(v.GetPosition().y):.2f}) < {VIA_TO_PAD} mm from {p.GetParentFootprint().GetReference()} pad {p.GetNumber()}")
    # F15: fiducials
    fid = [fp for fp in b.GetFootprints() if fp.GetFPIDAsString().startswith("Fiducial:") and not fp.IsFlipped()]
    check(len(fid) >= 3, f"F15: need 3 top-side fiducials, have {len(fid)}")
    # G10: fiducials spread over the board, not clustered in one corner
    if len(fid) >= 3:
        xs = [MM(f.GetPosition().x) for f in fid]; ys = [MM(f.GetPosition().y) for f in fid]
        check(max(xs) - min(xs) >= FID_SPAN and max(ys) - min(ys) >= FID_SPAN,
              f"G10: fiducials span {max(xs) - min(xs):.1f} x {max(ys) - min(ys):.1f} mm, want >= {FID_SPAN} in both")
    # G12: antenna labels beside U1's two identical U.FL jacks (2026-12-14): 2.4G on the pin-1 (2.4G_ANT) side,
    # LoRa on the pin-22 (LORA_ANT) side, outside the module body so they stay visible with U1 fitted
    u1 = b.FindFootprintByReference("U1")
    if u1:
        ub = u1.GetBoundingBox(False); up = {p.GetNumber(): p.GetPosition() for p in u1.Pads()}
        for label, near_pad, far_pad in (("2.4G", "1", "22"), ("LORA", "22", "1")):
            hits = [d for d in b.GetDrawings() if d.Type() == pcbnew.PCB_TEXT_T and d.GetLayer() == pcbnew.F_SilkS and d.GetText().upper() == label]
            ok = any(not ub.Intersects(d.GetBoundingBox()) and (d.GetPosition() - up[near_pad]).EuclideanNorm() < (d.GetPosition() - up[far_pad]).EuclideanNorm()
                     for d in hits)
            check(ok, f"G12: top silk '{label}' beside U1's pin-{near_pad} antenna jack, outside the module body")
    # F12/F13/G5: no misleading 'PIN 1' text; no via hole under any silkscreen (text, board graphics, footprint graphics)
    texts = [d for d in b.GetDrawings() if d.Type() == pcbnew.PCB_TEXT_T]
    for d in texts:
        check("PIN 1" not in d.GetText().upper(), f"F12: board text '{d.GetText()}' (pin 1 is marked by dots and the triangle)")
    silk = [d for d in b.GetDrawings() if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
    for fp in b.GetFootprints():
        silk += [g for g in fp.GraphicalItems() if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)
                 and not (g.Type() in (pcbnew.PCB_TEXT_T, pcbnew.PCB_FIELD_T) and not g.IsVisible())]
        silk += [t for t in (fp.Reference(), fp.Value()) if t.IsVisible() and t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
    for g in silk:
        gb = g.GetBoundingBox(); gb.Inflate(FM(0.5))
        for v in vias:
            if not gb.Contains(v.GetPosition()): continue
            hole = pcbnew.SHAPE_CIRCLE(v.GetPosition(), int(v.GetDrillValue() / 2))
            if g.GetEffectiveShape(g.GetLayer()).Collide(hole, FM(0.1)):
                fp = g.GetParentFootprint()
                tag = "F13" if g.Type() == pcbnew.PCB_TEXT_T and fp is None else "G5"
                fails.append(f"{tag}: via at ({MM(v.GetPosition().x):.2f},{MM(v.GetPosition().y):.2f}) under silkscreen "
                             f"{'of ' + fp.GetReference() if fp else 'graphic'}")
    check(b.GetPlotOptions().GetSubtractMaskFromSilk(), "G5: plot option 'subtract solder mask from silkscreen' is off")
    # F2: solder jumpers carry no paste (assembly must not bridge them)
    for ref, fp in fps.items():
        if ref.startswith("JP"):
            check(all(not p.IsOnLayer(pcbnew.F_Paste) for p in fp.Pads()), f"F2: {ref} has paste on its pads")
    check(sum(ref.startswith("JP") for ref in fps) == 2, "F2: expected two solder jumpers JP1/JP2")
    # F10: KiCad enforces a mask web
    check(MM(b.GetDesignSettings().m_SolderMaskMinWidth) >= MIN_WEB, f"F10: solder-mask min web {MM(b.GetDesignSettings().m_SolderMaskMinWidth)} < {MIN_WEB}")
    # G9: header pads (hand-soldered by the buyer) keep an iron's clearance to every SMD pad
    if j1:
        for jp in j1.Pads():
            js = jp.GetEffectiveShape(pcbnew.F_Cu)
            for p in smd:
                if p.GetBoundingBox().Distance(jp.GetPosition()) > FM(4): continue
                if js.Collide(shape[id(p)], FM(J1_CLEAR) - 1):
                    fails.append(f"G9: J1 pad {jp.GetNumber()} < {J1_CLEAR} mm from {p.GetParentFootprint().GetReference()} pad {p.GetNumber()}")

    # G2: nothing but GND on top copper under the USB-C shell (forward of the contact row, inside the shell width)
    if j2:
        cpads = [p for p in j2.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
        y_back = min(p.GetBoundingBox().GetTop() for p in cpads) - FM(0.05)
        cx = j2.GetPosition().x
        shell = pcbnew.SHAPE_RECT(pcbnew.VECTOR2I(cx - FM(4.1), FM(edge_y)), FM(8.2), y_back - FM(edge_y))
        for t in tracks:
            if t.GetNetname() == "/GND" or not t.IsOnLayer(pcbnew.F_Cu): continue
            if t.GetEffectiveShape(pcbnew.F_Cu).Collide(shell, 0):
                fails.append(f"G2: {t.GetNetname()} {'via' if t.Type() == pcbnew.PCB_VIA_T else 'track'} on F.Cu under the USB-C shell")

    # G1: USB pair -- through the ESD clamp's pads, short, matched, coupled, over continuous GND
    gzones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "/GND"]
    lines = {"/USB_DP": ("18", ("A6", "B6"), "1"), "/USB_DM": ("17", ("A7", "B7"), "2")}
    lens = {}
    esd = [r for r, f in fps.items() if f.GetValue().startswith("TPD")]
    for net, (upin, jpins, epin) in lines.items():
        g = NetGraph(b, net)
        for jpn in jpins:
            L, ts, nodes = g.path(("p", "J2", jpn), ("p", "U1", upin))
            if L is None:
                fails.append(f"G1: {net}: no routed path J2.{jpn} -> U1.{upin}"); continue
            lens[(net, jpn)] = L
            check(L <= USB_MAX_LEN, f"G1: {net} J2.{jpn} -> U1.{upin} routed {L:.1f} mm, want <= {USB_MAX_LEN}")
            if esd:   # flow-through: copper ON the chosen J2 -> U1 path overlaps the clamp pad (a stub off the path doesn't count)
                ep = pad(fps, esd[0], epin); es = ep.GetEffectiveShape(pcbnew.F_Cu)
                on = ("p", esd[0], epin) in nodes or any(t.IsOnLayer(pcbnew.F_Cu) and t.GetEffectiveShape(pcbnew.F_Cu).Collide(es, 0) for t in ts)
                check(on, f"G1: {net} J2.{jpn} -> U1.{upin} does not pass through {esd[0]}.{epin} (branch, not flow-through)")
    for a, c in ((("/USB_DP", "A6"), ("/USB_DM", "A7")), (("/USB_DP", "B6"), ("/USB_DM", "B7"))):
        if a in lens and c in lens:
            check(abs(lens[a] - lens[c]) <= USB_MAX_SKEW, f"G1: D+/D- skew {abs(lens[a] - lens[c]):.1f} mm ({a[1]}/{c[1]}), want <= {USB_MAX_SKEW}")
    usb = {n: [t for t in tracks if t.GetNetname() == n and t.Type() == pcbnew.PCB_TRACE_T] for n in lines}
    bo_pads = [p.GetPosition() for p in (j2.Pads() if j2 else []) if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    bo_pads += [p.GetPosition() for p in (u1.Pads() if u1 else []) if p.GetNumber() in ("17", "18")]
    usb_vias = [v.GetPosition() for v in vias if v.GetNetname() in lines]
    def breakout(p):
        return (any((p - q).EuclideanNorm() <= FM(BREAKOUT) for q in bo_pads)
                or any((p - q).EuclideanNorm() <= FM(VIA_ZONE) for q in usb_vias))
    for net, other in (("/USB_DP", "/USB_DM"), ("/USB_DM", "/USB_DP")):
        tot = cpl = ref = rtot = 0.0
        for t in usb[net]:
            pts, L = seg_pts(t)
            if L == 0: continue
            w = L / len(pts); opp = pcbnew.B_Cu if t.GetLayer() == pcbnew.F_Cu else pcbnew.F_Cu
            for p in pts:
                tot += w
                if any(o.GetLayer() == t.GetLayer() and pt_seg(p, o) <= USB_PAIR_DIST for o in usb[other]): cpl += w
                if breakout(p): continue
                rtot += w
                if any(z.IsOnLayer(opp) and z.HitTestFilledArea(opp, p, 0) for z in gzones): ref += w
        if tot:
            check(cpl / tot >= USB_COUPLED, f"G1: {net} coupled to its pair over {100 * cpl / tot:.0f} % of {tot:.1f} mm, want >= {100 * USB_COUPLED:.0f} %")
        if rtot:
            check(ref / rtot >= USB_REF, f"G1: {net} has GND on the other layer under {100 * ref / rtot:.0f} % of its {rtot:.1f} mm outside the breakouts, want >= {100 * USB_REF:.0f} %")

    # G3: power -- the module's supply trunk, overall power widths, and bypass loops as routed copper
    if "U4" in fps and "U1" in fps:
        g = NetGraph(b, "/+3V3"); best = None
        for vp in ("2", "7"):
            r = g.path(("p", "U4", vp), ("p", "U1", "12"))
            if r[0] is not None and (best is None or r[0] < best[0]): best = r
        if best is None: fails.append("G3: no routed +3V3 path U4 -> U1.12")
        else:
            L, ts, _ = best
            check(L <= TRUNK_MAX, f"G3: U4 -> U1.12 routed {L:.1f} mm, want <= {TRUNK_MAX}")
            u4 = [p.GetPosition() for p in fps["U4"].Pads()]
            for t in ts:
                w = MM(t.GetWidth())
                if w < NECK_W - 1e-6 or (w < TRUNK_W - 1e-6 and bare_len(t, u4) > 0.05):
                    fails.append(f"G3: U4 -> U1.12 trunk segment {w:.2f} mm wide at ({MM(t.GetStart().x):.1f},{MM(t.GetStart().y):.1f}), want >= {TRUNK_W} (>= {NECK_W} within {NECK} mm of U4)")
    for n, (srcs, loads) in SUPPLY.items():
        g = NetGraph(b, n)
        npads = [p.GetPosition() for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == n]
        for lref, lpin in loads:
            if lref not in fps: continue
            if lpin is None: lpin = [q for q in fps[lref].Pads() if q.GetNetname() == n][0].GetNumber()
            if n in SUPPLY_EACH:     # group coincident contacts (A4/B9 share a land) into physical lands
                lands = {}
                for sref, spin in srcs:
                    q = pad(fps, sref, spin).GetPosition(); lands.setdefault((round(MM(q.x) * 2), round(MM(q.y) * 2)), []).append((sref, spin))
                groups = list(lands.values())
            else: groups = [srcs]
            for grp in groups:
              best = None
              for sref, spin in grp:
                r = g.path(("p", sref, spin), ("p", lref, lpin))
                if r[0] is not None and (best is None or r[0] < best[0]): best = r
              if best is None: fails.append(f"G3: {n} supply path {grp[0][0]}.{grp[0][1]} -> {lref}.{lpin} not routed"); continue
              for t in best[1]:
                w = MM(t.GetWidth())
                if w >= POWER_W - 1e-6: continue
                bare = bare_len(t, npads)
                if w < NECK_MIN - 1e-6 or bare > 0.05:
                    fails.append(f"G3: {n} supply path {grp[0][0]}.{grp[0][1]} -> {lref}.{lpin}: {w:.2f} mm segment at ({MM(t.GetStart().x):.1f},{MM(t.GetStart().y):.1f}), "
                                 f"{bare:.2f} mm of it beyond {NECK} mm of a pad, want >= {POWER_W} (necks >= {NECK_MIN})")
    graphs = {}
    for (ref, pin), lim in BYPASS.items():
        if ref not in fps: continue
        pp = pad(fps, ref, pin); n = pp.GetNetname()
        g = graphs.setdefault(n, NetGraph(b, n))
        cs = [c for r, c in fps.items() if r.startswith("C") and {q.GetNetname() for q in c.Pads()} == {n, "/GND"}]
        best = None
        for c in cs:
            cp = [q for q in c.Pads() if q.GetNetname() == n][0]
            L = g.path(("p", ref, pin), ("p", c.GetReference(), cp.GetNumber()))[0]
            if L is not None and (best is None or L < best[0]): best = (L, c.GetReference())
        check(best is not None and best[0] <= lim,
              f"G3: {ref}.{pin} ({n}) nearest bypass cap is {'unrouted' if best is None else f'{best[1]} at {best[0]:.1f} mm'} of copper, want <= {lim}")
    if gnd:     # A.2-fix review (Astra M2): the flag alone decides; no pour is a failure, not a skip
        fails += ground_returns(b, fps, lines, breakout) if gzones else ["G11: no GND pour on the board; ground returns can't be measured"]
    return fails

def ground_returns(b, fps, lines, breakout):
    import gnd_paths as gp
    fails = []
    g = gp.GroundMap(b)
    gpads = lambda ref: [p for p in fps[ref].Pads() if p.GetNetname() == "/GND"]
    def merge(cellsets):
        out = {}
        for c in cellsets:
            for l, m in c.items(): out[l] = out[l] | m if l in out else m
        return out
    for (ic, pin), caps, lim in GND_RET:
        if ic not in fps or not all(c in fps for c in caps): continue
        d = g.distance(g.pad_cells(pad(fps, ic, pin)), lim + 1.0)
        for c in caps:
            tgt = merge(g.pad_cells(p) for p in gpads(c))
            L = min((d[l][tgt[l]].min() for l in tgt if tgt[l].any()), default=float("inf"))
            if not L <= lim:
                fails.append(f"G11: GND return {ic}.{pin} -> {c} is {'> ' + str(lim + 1) if L == float('inf') else f'{L:.1f}'} mm of ground copper, want <= {lim}")
    # the pair's reference: every gap the line crosses (outside the breakouts) must be bridged by ground close by
    for net, (upin, jpins, _) in lines.items():
        ng = NetGraph(b, net)
        for jpn in jpins:
            _, _, nodes = ng.path(("p", "J2", jpn), ("p", "U1", upin))
            pos = [n for n in reversed(nodes) if len(n) == 2 and isinstance(n[0], tuple)]
            seq = []    # (point, opposite layer, referenced, inside a breakout) per 0.2 mm; None at a layer change
            for (a, la), (c, lc) in zip(pos, pos[1:]):
                if la != lc or a == c: seq.append(None); continue
                A, C = pcbnew.VECTOR2I(*a), pcbnew.VECTOR2I(*c); L = MM(int((C - A).EuclideanNorm())); k = max(1, int(L / 0.2))
                opp = pcbnew.B_Cu if la == pcbnew.F_Cu else pcbnew.F_Cu
                for i in range(k):
                    p = pcbnew.VECTOR2I(int(A.x + (C.x - A.x) * i / k), int(A.y + (C.y - A.y) * i / k))
                    ii, jj = g._ij(MM(p.x), MM(p.y))
                    seq.append((p, opp, bool(g.cu[opp][ii, jj]), breakout(p)))
            # A.2-fix review (Astra I2, Ergo M2): a gap is graded if any of it lies outside the breakouts, even when its
            # edge falls inside one; its ends are the nearest referenced samples on the same layer. A gap with no
            # referenced copper on one side (it runs into a layer change or a pad) can't be bridged locally: up to
            # TAIL_MAX of it outside the breakouts is reported as a note (the pair's own transition, where the partner
            # line takes the other layer), longer fails.
            i = 0
            while i < len(seq):
                if seq[i] is None or seq[i][2]: i += 1; continue
                j = i
                while j < len(seq) and seq[j] is not None and not seq[j][2]: j += 1
                out = [e for e in seq[i:j] if not e[3]]
                if out:
                    left = seq[i - 1] if i > 0 else None; right = seq[j] if j < len(seq) else None
                    if left is not None and right is not None and left[1] == right[1]:
                        pa, pc, l = left[0], right[0], left[1]
                        gap = MM(int((pc - pa).EuclideanNorm()))
                        L = g.between(g.point_cells(MM(pa.x), MM(pa.y), l), g.point_cells(MM(pc.x), MM(pc.y), l), gap + PAIR_DETOUR + 1)
                        if L is None or L > gap + PAIR_DETOUR:
                            fails.append(f"G11: {net} (J2.{jpn}) crosses a {gap:.1f} mm reference gap near ({MM(pa.x) - 100:.2f},{MM(pa.y) - 100:.2f}); "
                                         f"GND around it is {'> ' + str(round(gap + PAIR_DETOUR + 1, 1)) if L is None else f'{L:.1f}'} mm, want <= gap + {PAIR_DETOUR}")
                    else:
                        q = out[0][0]; tl = 0.2 * len(out)
                        msg = (f"{net} (J2.{jpn}) has {tl:.1f} mm without GND on the other layer near ({MM(q.x) - 100:.2f},{MM(q.y) - 100:.2f}) "
                               f"that ends at a layer change or pad (no ground on one side to bridge it)")
                        if tl > TAIL_MAX + 1e-9: fails.append(f"G11: {msg}, want <= {TAIL_MAX}")
                        elif msg not in NOTES: NOTES.append(msg)
                i = j
    return sorted(set(fails))

if __name__ == "__main__":
    f = run(pcbnew.LoadBoard(sys.argv[1]), gnd=True)
    for x in NOTES: print("NOTE G11:", x)
    for x in f: print("FAIL", x)
    print("ALL PASS" if not f else f"{len(f)} failures"); sys.exit(1 if f else 0)
