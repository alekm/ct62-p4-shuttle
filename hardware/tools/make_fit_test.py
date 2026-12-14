"""1:1 paper fit test, built FROM the production board (rev A.1 review G4): same outline, and J1 (slot pins), J2 (USB-C)
and U1 (stock HT-CT62 land) exactly as placed, plus a 50 mm scale bar. Nothing is redrawn by hand, so the paper
can't drift from the board that gets fabricated.
  build: python make_fit_test.py            -> hardware/fit-test/fit-test.kicad_pcb
  check: python make_fit_test.py --check    -> exit 1 if the fit test no longer matches the production board
Run with KiCad's Python."""
import os, sys, pcbnew
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROD = os.path.join(HW, "ct62-slot-shuttle.kicad_pcb")
OUT = os.path.join(HW, "fit-test", "fit-test.kicad_pcb")
KEEP = ("J1", "J2", "U1")
_KEEP = []   # KiCad 10: removed items must stay referenced or later walks crash
V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))

def geometry(b):
    """What the paper must reproduce: board outline and the kept parts' footprints, pads and placement (nm)."""
    out = sorted((int(s.GetShape()), s.GetStart().x, s.GetStart().y, s.GetEnd().x, s.GetEnd().y)
                 for s in b.GetDrawings() if s.GetLayer() == pcbnew.Edge_Cuts)
    fps = {}
    for fp in b.GetFootprints():
        if fp.GetReference() in KEEP:
            fps[fp.GetReference()] = (fp.GetFPIDAsString(), fp.GetPosition().x, fp.GetPosition().y,
                                      round(fp.GetOrientationDegrees(), 3), fp.IsFlipped(),
                                      sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y, int(p.GetShape(pcbnew.F_Cu)),
                                              p.GetSize(pcbnew.F_Cu).x, p.GetSize(pcbnew.F_Cu).y, round(p.GetOrientationDegrees(), 3),
                                              p.GetDrillSize().x, p.GetDrillSize().y, int(p.GetDrillShape()), int(p.GetAttribute()), p.GetLayerSet().FmtHex(),
                                              round(p.GetRoundRectRadiusRatio(pcbnew.F_Cu), 4), round(p.GetChamferRectRatio(pcbnew.F_Cu), 4),
                                              p.GetChamferPositions(pcbnew.F_Cu))
                                             for p in fp.Pads()))
    return out, fps

def build():
    b = pcbnew.LoadBoard(PROD)
    for t in list(b.GetTracks()): _KEEP.append(t); b.Remove(t)
    for z in list(b.Zones()): _KEEP.append(z); b.Remove(z)
    for fp in list(b.GetFootprints()):
        if fp.GetReference() not in KEEP: _KEEP.append(fp); b.Remove(fp)
    for d in list(b.GetDrawings()):
        if d.GetLayer() != pcbnew.Edge_Cuts: _KEEP.append(d); b.Remove(d)
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    cx = (x0 + x1) / 2
    def seg(xa, ya, xb, yb, w=0.2):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(xa, ya)); s.SetEnd(V(xb, yb))
        s.SetLayer(pcbnew.F_SilkS); s.SetWidth(pcbnew.FromMM(w)); b.Add(s)
    def txt(t, x, y, h=1.2):
        o = pcbnew.PCB_TEXT(b); o.SetText(t); o.SetPosition(V(x, y)); o.SetLayer(pcbnew.F_SilkS)
        o.SetTextSize(V(h, h)); o.SetTextThickness(pcbnew.FromMM(0.18)); b.Add(o)
    txt("CT62 slot shuttle fit test 1:1 (top view, from the production board)", cx, y0 - 6, 1.5)
    txt("panel edge / USB-C this way ^", cx, y0 - 3)
    ys = y1 + 6
    seg(cx - 25, ys, cx + 25, ys)
    for i in range(6): seg(cx - 25 + 10 * i, ys - 1.5, cx - 25 + 10 * i, ys + 1.5)
    txt("50 mm - measure this before trusting the print", cx, ys + 4)
    b.Save(OUT); print("saved", OUT)

def check():
    p, f = geometry(pcbnew.LoadBoard(PROD)), geometry(pcbnew.LoadBoard(OUT))
    fails = []
    if p[0] != f[0]: fails.append("G4: fit-test outline differs from the production board")
    for ref in KEEP:
        if p[1].get(ref) != f[1].get(ref): fails.append(f"G4: fit-test {ref} differs from the production board ({f[1].get(ref, ('missing',))[0]})")
    for x in fails: print("FAIL", x)
    print("fit test matches the production board" if not fails else f"{len(fails)} failures")
    return not fails

if __name__ == "__main__":
    if "--check" in sys.argv: sys.exit(0 if check() else 1)
    build()
