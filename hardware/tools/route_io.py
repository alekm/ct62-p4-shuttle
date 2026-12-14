"""Specctra round-trip for Freerouting.
  export: python route_io.py export <board.kicad_pcb> <out.dsn>   (sets net classes first)
  import: python route_io.py import <board.kicad_pcb> <in.ses>    (imports routes, refills zones)
Run with KiCad's Python.
"""
import sys, pcbnew
POWER = ("/+3V3", "/VBUS", "/VBUS_F", "/LDO_OUT", "/P3V3_PANEL", "/GND")

def netclasses(b):
    ns = b.GetDesignSettings().m_NetSettings
    d = ns.GetDefaultNetclass()
    d.SetTrackWidth(pcbnew.FromMM(0.25)); d.SetClearance(pcbnew.FromMM(0.2))
    d.SetViaDiameter(pcbnew.FromMM(0.6)); d.SetViaDrill(pcbnew.FromMM(0.3))
    p = pcbnew.NETCLASS("Power")
    p.SetTrackWidth(pcbnew.FromMM(0.4)); p.SetClearance(pcbnew.FromMM(0.2))
    p.SetViaDiameter(pcbnew.FromMM(0.6)); p.SetViaDrill(pcbnew.FromMM(0.3))   # one via size: no post-route widening
    ns.SetNetclass("Power", p)
    for n in POWER: ns.SetNetclassPatternAssignment(n, "Power")
    b.SynchronizeNetsAndNetClasses(True)

def smd_pads(b):
    # via footprints: BOARD.GetPads() segfaults on a board re-loaded in the same process (KiCad 10.0.6)
    return [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]

def _gap(pos, drill, pad):
    """Via drill edge to the pad's bounding box (mm) -- the same conservative metric check_board.py uses."""
    bb = pad.GetBoundingBox()
    dx = max(bb.GetLeft() - pos.x, 0, pos.x - bb.GetRight()); dy = max(bb.GetTop() - pos.y, 0, pos.y - bb.GetBottom())
    return pcbnew.ToMM(int((dx * dx + dy * dy) ** 0.5)) - pcbnew.ToMM(drill) / 2

def clear_vias(b, min_gap=0.26, clearance=0.2, step=0.025, reach=1.6):
    """F8: move each routed via whose drill is < min_gap from an SMD pad (any net) to the nearest spot that
    clears every SMD pad by min_gap, dragging the ends of its tracks along, and keeping >= clearance to other nets.
    Returns (moved, stuck)."""
    pads = smd_pads(b); moved = stuck = 0
    cl = pcbnew.FromMM(clearance)
    for v in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]:
        if v.IsLocked(): continue   # hand-placed (gen_pcb PREVIAS): positions are deliberate
        p0 = v.GetPosition(); d = v.GetDrillValue()
        near = [p for p in pads if p.GetBoundingBox().Distance(p0) < pcbnew.FromMM(1.5)]
        if all(_gap(p0, d, p) >= min_gap for p in near): continue
        segs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and (t.GetStart() == p0 or t.GetEnd() == p0)]
        others = [o for o in [q for fp in b.GetFootprints() for q in fp.Pads()] + list(b.GetTracks()) if o.GetNetCode() != v.GetNetCode()]
        best = None
        import math
        for r in [i * step for i in range(1, int(reach / step) + 1)]:
            for k in range(48):
                a = 2 * math.pi * k / 48
                q = pcbnew.VECTOR2I(int(p0.x + pcbnew.FromMM(r * math.cos(a))), int(p0.y + pcbnew.FromMM(r * math.sin(a))))
                if any(_gap(q, d, p) < min_gap for p in pads if p.GetBoundingBox().Distance(q) < pcbnew.FromMM(1.5)): continue
                ok = True
                for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
                    ring = pcbnew.SHAPE_CIRCLE(q, int(v.GetWidth(lay) / 2))
                    shapes = [ring] + [pcbnew.SHAPE_SEGMENT(q, t.GetEnd() if t.GetStart() == p0 else t.GetStart(), t.GetWidth())
                                       for t in segs if t.GetLayer() == lay]
                    for o in others:
                        if not o.IsOnLayer(lay): continue
                        os_ = o.GetEffectiveShape(lay)
                        if any(os_.Collide(s, cl) for s in shapes): ok = False; break
                    if not ok: break
                if ok: best = q; break
            if best: break
        if not best: stuck += 1; continue
        v.SetPosition(best)
        for t in segs:
            if t.GetStart() == p0: t.SetStart(best)
            else: t.SetEnd(best)
        moved += 1
    return moved, stuck

def widen(b, widths=(0.4, 0.35, 0.3, 0.25), clearance=0.2):
    """G3: Freerouting necks power nets down to 0.15 mm past pads. Widen each unlocked power-net segment to the widest of
    `widths` that keeps `clearance` to every other-net pad, track and via, and stays out of no-track rule areas.
    Returns {width_mm: count}."""
    cl = pcbnew.FromMM(clearance); done = {}
    pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
    keep = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
    edge = b.GetBoardEdgesBoundingBox(); edge.Inflate(-pcbnew.FromMM(0.3))
    for t in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and not t.IsLocked()
              and t.GetNetname() in POWER and t.GetNetname() != "/GND"]:
        lay = t.GetLayer()
        others = [o for o in pads + list(b.GetTracks()) if o.GetNetCode() != t.GetNetCode() and o.IsOnLayer(lay)]
        for w in widths:
            W = pcbnew.FromMM(w)
            if W <= t.GetWidth(): break
            seg = pcbnew.SHAPE_SEGMENT(t.GetStart(), t.GetEnd(), W)
            bb = t.GetBoundingBox(); bb.Inflate(W + cl)
            if not (edge.Contains(t.GetStart()) and edge.Contains(t.GetEnd())): continue
            if any(z.IsOnLayer(lay) and z.Outline().Collide(seg, 0) for z in keep): continue
            if any(o.GetBoundingBox().Intersects(bb) and o.GetEffectiveShape(lay).Collide(seg, cl) for o in others): continue
            t.SetWidth(W); done[w] = done.get(w, 0) + 1; break
    return done

def stitch(b, pitch=1.5, keep=2.5, size=0.6, drill=0.3, clear=0.25):
    """Drop GND vias on a grid wherever both GND pours exist and nothing else is near."""
    gnd = b.FindNet("/GND"); bb = b.GetBoardEdgesBoundingBox()
    zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "/GND"]
    rules = [z for z in b.Zones() if z.GetIsRuleArea()]
    others = [p for p in b.GetPads() if p.GetNetname() != "/GND" or True] + [t for t in b.GetTracks()]
    reach = pcbnew.FromMM(size / 2 + clear)
    placed = []
    x = bb.GetLeft() + pcbnew.FromMM(1.0)
    while x < bb.GetRight() - pcbnew.FromMM(1.0):
        y = bb.GetTop() + pcbnew.FromMM(1.0)
        while y < bb.GetBottom() - pcbnew.FromMM(1.0):
            pt = pcbnew.VECTOR2I(int(x), int(y))
            ok = all(any(z.GetLayerSet().Contains(l) and z.HitTestFilledArea(l, pt, 0) for z in zones) for l in (pcbnew.F_Cu, pcbnew.B_Cu))
            ok = ok and not any(r.Outline().Collide(pt, reach) for r in rules)   # whole via, not just its centre
            ok = ok and not any(fp.GetCourtyard(pcbnew.F_CrtYd).Contains(pt) or fp.GetCourtyard(pcbnew.B_CrtYd).Contains(pt) for fp in b.GetFootprints())
            ok = ok and not any(o.HitTest(pt, reach) for o in others)
            ok = ok and all((pt - q).EuclideanNorm() >= pcbnew.FromMM(keep) for q in placed)
            if ok:
                v = pcbnew.PCB_VIA(b); v.SetPosition(pt); v.SetWidth(pcbnew.FromMM(size)); v.SetDrill(pcbnew.FromMM(drill))
                v.SetNet(gnd); b.Add(v); placed.append(pt)
            y += pcbnew.FromMM(pitch)
        x += pcbnew.FromMM(pitch)
    return len(placed)

if __name__ == "__main__":
    mode, pcb, f = sys.argv[1:4]
    b = pcbnew.LoadBoard(pcb)
    if mode == "export":
        netclasses(b); b.Save(pcb)
        b = pcbnew.LoadBoard(pcb)
        # hide the GND pours from Freerouting (it treats them as planes and skips GND); route GND as tracks,
        # the pours are refilled on import and merge with them
        boxes = [p.GetBoundingBox() for p in smd_pads(b)]   # before any Remove(): pcbnew crashes walking it afterwards
        removed = [z for z in list(b.Zones()) if not z.GetIsRuleArea()]   # keep Python refs alive until export
        for z in removed: b.Remove(z)
        # F8 at the source: via keepouts around every SMD pad (0.02 mm margin + router clearance), in the
        # exported copy only -- Freerouting lets same-net vias touch pads, and these stop it. Tracks are unaffected.
        # Freerouting adds its 0.2 mm clearance to keepouts: drill gap = 0.02 + 0.20 + 0.30 - 0.15 = 0.37 mm (F8 needs 0.25)
        m = pcbnew.FromMM(0.02); n = 0
        for bb in boxes:
            z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(False)
            z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
            o = z.Outline(); o.NewOutline()
            for (x, y) in ((bb.GetLeft() - m, bb.GetTop() - m), (bb.GetRight() + m, bb.GetTop() - m),
                           (bb.GetRight() + m, bb.GetBottom() + m), (bb.GetLeft() - m, bb.GetBottom() + m)):
                o.Append(int(x), int(y))
            b.Add(z); n += 1
        print("via keepouts around SMD pads", n)
        print("dsn", pcbnew.ExportSpecctraDSN(b, f))
    else:
        locked = sorted((t.GetNetname(), t.GetPosition().x, t.GetPosition().y) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.IsLocked())
        print("ses", pcbnew.ImportSpecctraSES(b, f))
        b.BuildConnectivity(); con = b.GetConnectivity(); gone = 0
        for t in list(b.GetTracks()):
            # locked vias are hand-placed (GND return/stitch vias connect only through the pours, refilled below)
            if t.Type() == pcbnew.PCB_VIA_T and not t.IsLocked() and con.GetConnectedPads(t).size() == 0 and con.GetConnectedTracks(t).size() == 0:
                b.Remove(t); gone += 1
        print("dangling vias removed", gone)
        fixed = 0   # Freerouting can pair a 0.35 mm drill with a 0.6 mm pad; enforce PCBWay's 0.15 mm annular ring
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T and t.GetWidth(pcbnew.F_Cu) - t.GetDrillValue() < pcbnew.FromMM(0.3):
                t.SetWidth(t.GetDrillValue() + pcbnew.FromMM(0.3)); fixed += 1
        print("vias widened for annular ring", fixed)
        print("vias moved clear of SMD pads (moved, stuck)", clear_vias(b))
        print("power tracks widened", widen(b))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        print("stitching vias", stitch(b))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        after = sorted((t.GetNetname(), t.GetPosition().x, t.GetPosition().y) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.IsLocked())
        if after != locked: sys.exit(f"locked vias changed on import: {len(locked)} before, {len(after)} after")
        print("locked vias preserved", len(after))
        b.Save(pcb)
        print("tracks", len(b.GetTracks()))
