"""Checks the fabrication package in hardware/fab/revA against the board and schematic (Task 8).
  python check_fab.py <fab dir> <board.kicad_pcb>             exit 1 on any failure
  python check_fab.py --selftest <fab dir> <board.kicad_pcb>  each deliberate break of a copy must trip its own check
Run with KiCad's Python (pcbnew)."""
import csv, hashlib, math, os, re, shutil, sys, tempfile, zipfile
import pcbnew

GERBERS = ("F_Cu", "B_Cu", "F_Paste", "B_Paste", "F_Silkscreen", "B_Silkscreen", "F_Mask", "B_Mask", "Edge_Cuts")
BOM_COLS = ("Item", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description", "Package", "Type", "LCSC #", "Alternate", "Notes")
CPL_COLS = ("Designator", "Mid X", "Mid Y", "Layer", "Rotation")
OUTLINE = (28.0, 41.5)
# Independent of export_fab.PARTS, so a wrong entry there can't certify itself (fab reviews: Astra I4, Ergo M2).
CRITICAL = {"R12": "0402WGF1803TCE", "R13": "0402WGF1003TCE", "F1": "MF-NSMF050-2", "U2": "TPD2E2U06DCKR-TP", "U3": "AP2112K-3.3TRG1",
            "U4": "TPS2116DRLR", "U6": "SN74LVC1T45DCKR", "U7": "SN74LVC1T45DCKR", "C4": "CL05A105KO5NNNC", "C11": "CL05A105KO5NNNC",
            "J2": "TYPE-C-31-M-12", "U1": "HT-CT62-HF"}
NO_GROUND_KMR2 = re.compile(r"^KMR2\d\dNGLFS$")   # the board's KMR2 land has 4 pads: a G (ground-pin) part doesn't fit (fab reviews: all three)
ONE_PCT = re.compile(r"(?<![\d.])1\s*%")

def files(d):
    return sorted(os.listdir(d)) if os.path.isdir(d) else []

def gerber(d, layer):
    m = [f for f in files(d) if re.search(r"-" + layer + r"\.g\w+$", f)]
    return os.path.join(d, m[0]) if len(m) == 1 else None

def text(p): return open(p, encoding="ascii", errors="replace").read()

def _dec(s): return int(re.search(r"%FSLAX\d(\d)Y", s).group(1))

def coords(s):
    dec = _dec(s); return [(int(x) / 10 ** dec, int(y) / 10 ** dec) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D0[123]", s)]

def mask_regions(g):
    s = text(g); dec = _dec(s)
    return [[(int(x) / 10 ** dec, int(y) / 10 ** dec) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D0[12]", blk)]
            for blk in re.findall(r"G36\*(.*?)G37\*", s, re.S)]

def flashes(g):
    s = text(g); dec = _dec(s); return [(int(x) / 10 ** dec, int(y) / 10 ** dec) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D03", s)]

def inside(pt, poly):
    x, y = pt; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c

def drill(p):
    """Excellon (metric, absolute, decimal). Round holes as (x, y, dia); G85 slots as (x, y, length, width, ux, uy):
    centre, overall length (endpoint distance + tool), tool width, and the unit vector along the slot."""
    holes, slots, tools, cur = [], [], {}, None
    for l in text(p).splitlines():
        l = l.strip()
        m = re.match(r"(T\d+)C([\d.]+)$", l)
        if m: tools[m.group(1)] = float(m.group(2)); continue
        m = re.match(r"(T\d+)$", l)
        if m: cur = tools.get(m.group(1)); continue
        m = re.match(r"X(-?[\d.]+)Y(-?[\d.]+)(G85X(-?[\d.]+)Y(-?[\d.]+))?$", l)
        if not m or cur is None: continue
        x1, y1 = float(m.group(1)), float(m.group(2))
        if m.group(3):
            x2, y2 = float(m.group(4)), float(m.group(5)); d = math.hypot(x2 - x1, y2 - y1) or 1e-9
            slots.append(((x1 + x2) / 2, (y1 + y2) / 2, d + cur, cur, (x2 - x1) / d, (y2 - y1) / d))
        else: holes.append((x1, y1, cur))
    return holes, slots

def board_drills(b):
    """What the board says should be drilled, in the gerber frame: plated/non-plated round holes and plated slots."""
    pth, npth, slots = [], [], []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T: pth.append((*xy(t.GetPosition()), round(pcbnew.ToMM(t.GetDrillValue()), 3)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            a = p.GetAttribute()
            if a not in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH): continue
            dx, dy = pcbnew.ToMM(p.GetDrillSizeX()), pcbnew.ToMM(p.GetDrillSizeY())
            if abs(dx - dy) < 1e-6:
                (npth if a == pcbnew.PAD_ATTRIB_NPTH else pth).append((*xy(p.GetPosition()), round(dx, 3)))
            else:
                ang = math.radians(p.GetOrientation().AsDegrees()) + (0 if dx > dy else math.pi / 2)
                slots.append((*xy(p.GetPosition()), max(dx, dy), min(dx, dy), math.cos(ang), math.sin(ang)))   # y up: KiCad angles are CCW on screen
    return pth, npth, slots

def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))

def assembled(b):
    """References the assembler places: in the BOM and not DNP."""
    return {fp.GetReference(): fp for fp in b.GetFootprints() if not fp.IsExcludedFromBOM() and not fp.IsDNP()}

def fiducials(b):
    return {fp.GetReference(): fp for fp in b.GetFootprints() if fp.GetReference().startswith("FID") and not fp.IsExcludedFromPosFiles()}

def xy(v): return round(pcbnew.ToMM(v.x), 3), round(-pcbnew.ToMM(v.y), 3)     # gerber/CPL frame: absolute, Y up

def near(a, b, tol=0.01): return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol

def check(d, b):
    fails = []
    gd = os.path.join(d, "gerbers")
    for l in GERBERS:
        if not gerber(gd, l): fails.append(f"FAB: gerber for {l} missing in {gd}")
    # silk clipped by mask: KiCad CLI ignores the board's stored flag (A.2 reviews: Carbon I1, Ergo I3); the clear block must draw something
    for l in ("F_Silkscreen", "B_Silkscreen"):
        g = gerber(gd, l)
        if not g: continue
        s = text(g); k = s.find("%LPC*%")
        if k < 0 or not re.search(r"G36\*|D0[13]\*", s[k:]):
            fails.append(f"FAB: {l} gerber has no clear (%LPC*%) mask cut-outs: export with --subtract-soldermask")
    e = gerber(gd, "Edge_Cuts")
    if e:
        c = coords(text(e))
        w, h = (max(p[0] for p in c) - min(p[0] for p in c), max(p[1] for p in c) - min(p[1] for p in c)) if c else (0, 0)
        if abs(w - OUTLINE[0]) > 0.02 or abs(h - OUTLINE[1]) > 0.02: fails.append(f"FAB: outline {w:.2f} x {h:.2f} mm, want {OUTLINE[0]} x {OUTLINE[1]}")
    # paste: none on the solder jumpers or the slot header, none on the bottom
    fpaste = gerber(gd, "F_Paste")
    if fpaste:
        fl = flashes(fpaste); regs = mask_regions(fpaste)
        deposit = lambda q: any(near(f, q, 0.05) for f in fl) or any(inside(q, r) for r in regs)
        for fp in b.GetFootprints():
            for p in fp.Pads():
                n, q = f"{fp.GetReference()}.{p.GetNumber()}", xy(p.GetPosition())
                bare = fp.GetReference().startswith("JP") or fp.GetReference() == "J1" or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                if bare and deposit(q): fails.append(f"FAB: F_Paste has an aperture on {n} (must be bare: no paste)")
                elif not bare and p.IsOnLayer(pcbnew.F_Paste) and not fp.IsDNP() and not deposit(q): fails.append(f"FAB: no paste on {n}")
    bp = gerber(gd, "B_Paste")
    if bp and (flashes(bp) or "G36" in text(bp)): fails.append("FAB: B_Paste has apertures; nothing is assembled on the bottom")
    # matte-black mask dams: no opening may span pads of two nets (KiCad merges openings closer than its min web)
    for l, ml in (("F_Mask", pcbnew.F_Mask), ("B_Mask", pcbnew.B_Mask)):
        g = gerber(gd, l)
        if not g: continue
        pads = [(f"{fp.GetReference()}.{p.GetNumber()}", p.GetNetname(), *xy(p.GetPosition()))
                for fp in b.GetFootprints() if not fp.GetReference().startswith("JP")   # solder jumpers: one opening by design
                for p in fp.Pads() if p.IsOnLayer(ml)]
        for r in mask_regions(g):
            hit = [(n, net) for n, net, x, y in pads if inside((x, y), r)]
            if len({net for _, net in hit}) > 1: fails.append(f"FAB: {l} opening spans pads of different nets {[n for n, _ in hit]}: no mask dam")
    # drill: plated (vias, J1, J2 shell slots) and non-plated (J2 pegs), each hole where the board has it
    # one-to-one: position, diameter, and for slots length, width and direction (fab-fix review, Astra I4)
    drl = {k: [os.path.join(gd, f) for f in files(gd) if f.endswith(k + ".drl")] for k in ("-PTH", "-NPTH")}
    want_pth, want_npth, want_slot = board_drills(b)
    for k, wh, ws in (("-PTH", want_pth, want_slot), ("-NPTH", want_npth, [])):
        if len(drl[k]) != 1: fails.append(f"FAB: want one {k[1:]} drill file, have {len(drl[k])}"); continue
        h, s = drill(drl[k][0])
        if len(h) != len(wh): fails.append(f"FAB: {k[1:]} drill has {len(h)} round holes, board has {len(wh)}")
        if len(s) != len(ws): fails.append(f"FAB: {k[1:]} drill has {len(s)} slots, board has {len(ws)}")
        left = list(h)
        for w in wh:
            m = [g for g in left if near(g, w) and abs(g[2] - w[2]) <= 0.01]
            if m: left.remove(m[0])
            else: fails.append(f"FAB: {k[1:]} hole Ø{w[2]} at ({w[0]:.3f},{w[1]:.3f}) missing or a different size in the drill file")
        left = list(s)
        for w in ws:
            m = [g for g in left if near(g, w) and abs(g[2] - w[2]) <= 0.01 and abs(g[3] - w[3]) <= 0.01 and abs(g[4] * w[5] - g[5] * w[4]) < 0.01]
            if m: left.remove(m[0])
            else: fails.append(f"FAB: {k[1:]} slot {w[3]}x{w[2]} at ({w[0]:.3f},{w[1]:.3f}) missing, mis-sized or turned in the drill file")
    # the zip is what gets uploaded: exactly the loose files, byte for byte; no job file (its finish/size metadata contradicts the order)
    zips = [f for f in files(d) if f.endswith(".zip")]
    if len(zips) != 1: fails.append(f"FAB: want one gerber zip, have {zips}")
    else:
        loose = {f: hashlib.sha256(open(os.path.join(gd, f), "rb").read()).hexdigest() for f in files(gd) if not f.endswith(".pdf")}
        try:
            with zipfile.ZipFile(os.path.join(d, zips[0])) as z:
                bad = z.testzip()
                got = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
            if bad or got != loose: fails.append(f"FAB: gerber zip doesn't match gerbers/ (extra {sorted(set(got) - set(loose))}, "
                                                 f"missing {sorted(set(loose) - set(got))}, differing {sorted(n for n in got if n in loose and got[n] != loose[n])})")
        except zipfile.BadZipFile: fails.append("FAB: gerber zip is not a valid zip")
    if any(f.endswith(".gbrjob") for f in files(gd)): fails.append("FAB: .gbrjob in the package (finish 'None', size 28.1 x 41.6): leave it out")
    want = assembled(b)
    bom_p, cpl_p = os.path.join(d, "bom.csv"), os.path.join(d, "cpl.csv")
    if not os.path.exists(bom_p): fails.append("FAB: bom.csv missing"); return fails
    if not os.path.exists(cpl_p): fails.append("FAB: cpl.csv missing"); return fails
    bom = read_csv(bom_p)
    if not bom or tuple(bom[0].keys()) != BOM_COLS: fails.append(f"FAB: bom.csv columns {list(bom[0].keys()) if bom else []}, want {list(BOM_COLS)}")
    seen, line_of = {}, {}
    for r in bom:
        refs = [x.strip() for x in r.get("Designator", "").split(",") if x.strip()]
        for x in refs: seen[x] = seen.get(x, 0) + 1; line_of[x] = r
        if str(len(refs)) != r.get("Qty"): fails.append(f"FAB: BOM line {refs}: Qty {r.get('Qty')} != {len(refs)} designators")
        if not r.get("Manufacturer") or not r.get("Mfg Part #"): fails.append(f"FAB: BOM line {refs} has no manufacturer part number")
        if any(x in ("R12", "R13") for x in refs) and not ONE_PCT.search(r.get("Description", "")):
            fails.append(f"FAB: BOM line {refs} must say 1 % (TPS2116 switchover window)")
        if "J2" in refs and (not re.search(r"hand-solder", r.get("Notes", ""), re.I) or re.search(r"pin-in-paste", r.get("Notes", ""), re.I)):
            fails.append("FAB: J2 line must say hand-solder (and inspect) the shell legs, with no pin-in-paste option")
        if "U1" in refs and not re.search(r"consign|buy for me", r.get("Notes", ""), re.I):
            fails.append("FAB: U1 (HT-CT62) line must say consigned or buy-for-me")
        if any(x.startswith("SW") for x in refs):
            for mpn in [r.get("Mfg Part #", "")] + [a for a in r.get("Alternate", "").split(";") if a.strip()]:
                if not NO_GROUND_KMR2.match(mpn.strip()): fails.append(f"FAB: {refs} part {mpn!r} is not a 4-terminal KMR2 (want KMR2xxNGLFS: no ground pin)")
    for ref, mpn in CRITICAL.items():
        r = line_of.get(ref)
        if r is not None and r.get("Mfg Part #", "").strip() != mpn: fails.append(f"FAB: {ref} is {r.get('Mfg Part #')!r}, want {mpn}")
    for x, n in seen.items():
        if n > 1: fails.append(f"FAB: {x} on {n} BOM lines")
    if set(seen) != set(want):
        fails.append(f"FAB: BOM designators differ from the assembled parts: extra {sorted(set(seen) - set(want))}, missing {sorted(set(want) - set(seen))}")
    # CPL: the assembled parts plus the fiducials (A.1 ruling: assemblers want fiducial coordinates; fab reviews Carbon I1 / Ergo I3)
    cpl = read_csv(cpl_p)
    if not cpl or tuple(cpl[0].keys()) != CPL_COLS: fails.append(f"FAB: cpl.csv columns {list(cpl[0].keys()) if cpl else []}, want {list(CPL_COLS)}")
    wantc = {**want, **fiducials(b)}
    got = {}
    for r in cpl:
        ref = r.get("Designator")
        if ref in got: fails.append(f"FAB: CPL has {ref} more than once")
        got[ref] = r
    if set(got) != set(wantc):
        fails.append(f"FAB: CPL designators differ from the assembled parts + fiducials: extra {sorted(set(got) - set(wantc))}, missing {sorted(set(wantc) - set(got))}")
    for ref, r in got.items():
        fp = wantc.get(ref)
        if not fp: continue
        try:
            x, y, rot = float(r["Mid X"]), float(r["Mid Y"]), float(r["Rotation"])
            if not all(map(math.isfinite, (x, y, rot))): raise ValueError
        except (KeyError, ValueError, TypeError): fails.append(f"FAB: CPL {ref} position or rotation unreadable"); continue
        ox, oy = xy(fp.GetPosition())
        if abs(x - ox) > 0.01 or abs(y - oy) > 0.01: fails.append(f"FAB: CPL {ref} at ({x},{y}), board has ({ox:.3f},{oy:.3f})")
        dr = (rot - fp.GetOrientationDegrees()) % 360
        if min(dr, 360 - dr) > 0.01: fails.append(f"FAB: CPL {ref} rotation {rot:g}, board has {fp.GetOrientationDegrees() % 360:g}")
        side = "Bottom" if fp.IsFlipped() else "Top"
        if r.get("Layer") != side: fails.append(f"FAB: CPL {ref} layer {r.get('Layer')}, board has {side}")
    for n in ("assembly-top.pdf", "assembly-bottom.pdf"):
        p = os.path.join(d, n)
        if not os.path.exists(p) or os.path.getsize(p) < 1000 or open(p, "rb").read(5) != b"%PDF-": fails.append(f"FAB: {n} missing or not a PDF")
    return fails

def selftest(d, b):
    """Each break must trip the check it targets (the expected text), not just any failure. CAM breaks re-zip so the
    archive check alone can't catch them."""
    bad = []
    def rezip(c):
        z = [f for f in files(c) if f.endswith(".zip")][0]; gd = os.path.join(c, "gerbers")
        with zipfile.ZipFile(os.path.join(c, z), "w", zipfile.ZIP_DEFLATED) as zf:
            for f in files(gd):
                if not f.endswith(".pdf"): zf.write(os.path.join(gd, f), f)
    def rewrite(p, f):
        s = open(p, encoding="utf-8", errors="replace").read(); open(p, "w", encoding="utf-8", newline="").write(f(s))
    G = lambda c, l: gerber(os.path.join(c, "gerbers"), l)
    def cam(fn): return lambda c: (fn(c), rezip(c))
    def merged_mask(c):     # one opening over all of U4: the dams between its pins are gone
        fp = b.FindFootprintByReference("U4"); bb = fp.GetBoundingBox(False)
        x0, x1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight()); y0, y1 = -pcbnew.ToMM(bb.GetBottom()), -pcbnew.ToMM(bb.GetTop())
        q = lambda v: str(int(round(v * 1e6)))
        blk = "G36*\n" + "".join(f"X{q(x)}Y{q(y)}D0{1 if i else 2}*\n" for i, (x, y) in enumerate([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])) + "G37*\n"
        rewrite(G(c, "F_Mask"), lambda s: s.replace("M02*", blk + "M02*"))
    def jp_paste(c):
        p = list(b.FindFootprintByReference("JP1").Pads())[0]; x, y = xy(p.GetPosition())
        rewrite(G(c, "F_Paste"), lambda s: s.replace("M02*", f"X{int(round(x * 1e6))}Y{int(round(y * 1e6))}D03*\nM02*"))
    def cpl(fn): return lambda c: rewrite(os.path.join(c, "cpl.csv"), lambda s: "\n".join(fn(l) for l in s.splitlines()) + "\n")
    def bom(a, z): return lambda c: rewrite(os.path.join(c, "bom.csv"), lambda s: s.replace(a, z, 1))
    def rot(ref, r): return cpl(lambda l: re.sub(r",[^,]*$", f",{r}", l) if l.startswith(ref + ",") else l)
    def drop_npth(c): os.remove([os.path.join(c, "gerbers", f) for f in files(os.path.join(c, "gerbers")) if f.endswith("-NPTH.drl")][0])
    def stale_zip(c):
        with zipfile.ZipFile(os.path.join(c, [f for f in files(c) if f.endswith(".zip")][0]), "a") as z: z.writestr("old-F_Cu.gtl", "G04 stale*\nM02*\n")
    def short_slot(c):      # first G85 slot: pull each endpoint 0.10 mm toward the middle (length -0.20, same centre)
        def f(s):
            m = re.search(r"X(-?[\d.]+)Y(-?[\d.]+)G85X(-?[\d.]+)Y(-?[\d.]+)", s)
            x1, y1, x2, y2 = map(float, m.groups()); d = 0.10 if y2 > y1 else -0.10
            return s[:m.start()] + f"X{x1}Y{y1 + d:.3f}G85X{x2}Y{y2 - d:.3f}" + s[m.end():]
        rewrite([os.path.join(c, "gerbers", f) for f in files(os.path.join(c, "gerbers")) if f.endswith("-PTH.drl")][0], f)
    def fat_pegs(c):
        rewrite([os.path.join(c, "gerbers", f) for f in files(os.path.join(c, "gerbers")) if f.endswith("-NPTH.drl")][0],
                lambda s: re.sub(r"(T\d+C)0\.600", r"\g<1>0.650", s))
    def drop_paste(ref, pad):
        def f(c):
            p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == pad][0]; x, y = xy(p.GetPosition())
            rewrite(G(c, "F_Paste"), lambda s: re.sub(rf"X{int(round(x * 1e6))}Y{int(round(y * 1e6))}D03\*\n", "", s))
        return f
    def shell_paste(c):
        p = [q for q in b.FindFootprintByReference("J2").Pads() if q.GetNumber() == "SH"][0]; x, y = xy(p.GetPosition())
        rewrite(G(c, "F_Paste"), lambda s: s.replace("M02*", f"X{int(round(x * 1e6))}Y{int(round(y * 1e6))}D03*\nM02*"))
    def garbage_zip(c): open(os.path.join(c, [f for f in files(c) if f.endswith(".zip")][0]), "wb").write(b"PK\x03")
    cases = [
        ("silk not clipped", cam(lambda c: rewrite(G(c, "F_Silkscreen"), lambda s: s.replace("%LPC*%", "%LPD*%"))), "clear (%LPC*%)"),
        ("an MPN blanked", bom("CL05B104KO5NNNC", ""), "no manufacturer part number"),
        ("U4 missing from CPL", cpl(lambda l: "" if l.startswith("U4,") else l), "missing ['U4']"),
        ("U4 moved 0.5 mm in CPL", cpl(lambda l: re.sub(r"^(U4,)(-?[\d.]+)", lambda m: m.group(1) + f"{float(m.group(2)) + 0.5:.4f}", l)), "CPL U4 at"),
        ("R12 lost its 1 %", bom("180k 1% 1/16W", "180k 1/16W"), "must say 1 %"),
        ("R12 tolerance 11 %", bom("180k 1% 1/16W", "180k 11% 1/16W"), "must say 1 %"),
        ("F.Paste gerber missing", cam(lambda c: os.remove(G(c, "F_Paste"))), "gerber for F_Paste missing"),
        ("U4 mask openings merged", cam(merged_mask), "no mask dam"),
        ("U1 rotated 180 in CPL", rot("U1", "270"), "CPL U1 rotation"),
        ("J2 rotation 0 in CPL", rot("J2", "0"), "CPL J2 rotation"),
        ("U1 listed twice in CPL", cpl(lambda l: l + ("\n" + l if l.startswith("U1,") else "")), "CPL has U1 more than once"),
        ("FID2 missing from CPL", cpl(lambda l: "" if l.startswith("FID2,") else l), "missing ['FID2']"),
        ("NPTH drill missing", cam(drop_npth), "want one NPTH drill file"),
        ("stale member in the zip", stale_zip, "gerber zip doesn't match"),
        ("zip is garbage", garbage_zip, "not a valid zip"),
        ("paste on JP1", cam(jp_paste), "aperture on JP1"),
        ("top assembly drawing missing", lambda c: os.remove(os.path.join(c, "assembly-top.pdf")), "assembly-top.pdf missing"),
        ("R12 wrong MPN, description intact", bom("0402WGF1803TCE", "0402WGF1003TCE"), "R12 is '0402WGF1003TCE'"),
        ("TPS2116 replaced by a fake MPN", bom("TPS2116DRLR", "TPS2116XYZ"), "U4 is 'TPS2116XYZ'"),
        ("switch with a ground pin", bom("KMR221NGLFS", "KMR221GLFS"), "not a 4-terminal KMR2"),
        # fab-fix review (Astra I3/I4): each passed the earlier checker
        ("rear shell slot back to 1.20 mm, midpoint kept", cam(short_slot), "PTH slot"),
        ("locating pegs drilled 0.65", cam(fat_pegs), "NPTH hole"),
        ("J2.A6 paste flash removed", cam(drop_paste("J2", "A6")), "no paste on J2.A6"),
        ("paste flash on a J2 shell leg", cam(shell_paste), "aperture on J2.SH"),
        ("J2 rotation NaN in CPL", rot("J2", "nan"), "CPL J2 position or rotation"),
        ("J2 BOM line allows pin-in-paste", bom("Hand-solder and inspect", "Pin-in-paste or hand-solder; inspect"), "J2 line must say hand-solder"),
    ]
    for name, fn, expect in cases:
        with tempfile.TemporaryDirectory() as t:
            c = os.path.join(t, "fab"); shutil.copytree(d, c); fn(c)
            f = check(c, b)
            if not any(expect in x for x in f): bad.append(f"fab mutation '{name}' did NOT trip '{expect}' (got {f[:2]})")
    return bad, len(cases)

if __name__ == "__main__":
    st = sys.argv[1] == "--selftest"; a = sys.argv[2:] if st else sys.argv[1:]
    b = pcbnew.LoadBoard(a[1])
    f = check(a[0], b); n = 0
    if st and not f: f, n = selftest(a[0], b)
    for x in f: print("FAIL", x)
    print(("ALL PASS" + (f" ({n} fab mutations each tripped their own check)" if st else "")) if not f else f"{len(f)} failures"); sys.exit(1 if f else 0)
