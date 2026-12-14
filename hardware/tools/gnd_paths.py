"""Ground-return path lengths over the board's real GND copper (both layers).
Rasterises every GND item (filled zones, tracks, pads, vias) per layer on a CELL grid, then runs a capped
8-neighbour shortest-path wavefront. Layer changes happen only at GND vias / plated GND pads and cost VIA_COST,
the same convention the rev A.2 reviewers used (Astra, Carbon). Returns mm, or None if not reached within the cap.
Approximate by design: geometric path, not a current-density solve. The finding it catches is copper topology --
separate islands, slots, one-sided stitching -- which shows up as a long detour."""
import numpy as np
import pcbnew

CELL = 0.1        # mm per grid cell
VIA_COST = 1.6    # mm per layer change (nominal 1.6 mm board)
MM, FM = pcbnew.ToMM, pcbnew.FromMM
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)

def _edges(poly):
    """All polygon edges (outlines + holes) of a SHAPE_POLY_SET as an (E, 4) mm array."""
    e = []
    for i in range(poly.OutlineCount()):
        chains = [poly.Outline(i)] + [poly.Hole(i, h) for h in range(poly.HoleCount(i))]
        for ch in chains:
            n = ch.PointCount()
            pts = [(MM(ch.CPoint(k).x), MM(ch.CPoint(k).y)) for k in range(n)]
            for k in range(n):
                (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % n]
                e.append((x0, y0, x1, y1))
    return np.array(e, dtype=float).reshape(-1, 4)

class GroundMap:
    def __init__(self, b, net="/GND"):
        bb = b.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = MM(bb.GetLeft()) - 0.5, MM(bb.GetTop()) - 0.5
        self.nx = int((MM(bb.GetWidth()) + 1.0) / CELL) + 1
        self.ny = int((MM(bb.GetHeight()) + 1.0) / CELL) + 1
        self.cu = {}
        err = FM(0.005)
        for l in LAYERS:
            poly = pcbnew.SHAPE_POLY_SET()
            for z in b.Zones():
                if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(l):
                    poly.Append(z.GetFilledPolysList(l))
            for t in b.GetTracks():
                if t.GetNetname() == net and t.IsOnLayer(l):
                    t.TransformShapeToPolygon(poly, l, 0, err, pcbnew.ERROR_INSIDE)
            for fp in b.GetFootprints():
                for p in fp.Pads():
                    if p.GetNetname() == net and p.IsOnLayer(l):
                        p.TransformShapeToPolygon(poly, l, 0, err, pcbnew.ERROR_INSIDE)
            self.cu[l] = self._raster(poly)
        # layer changes: GND vias and plated GND through-hole pads
        self.link = np.zeros((self.ny, self.nx), bool)
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net:
                self._disc(self.link, t.GetPosition(), MM(t.GetDrill()) / 2 + 0.05)
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == net and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetDrillSize().x > 0:
                    self._disc(self.link, p.GetPosition(), MM(p.GetDrillSize().x) / 2 + 0.05)
        self.link &= self.cu[pcbnew.F_Cu] & self.cu[pcbnew.B_Cu]
        self.cache = {}

    def _raster(self, poly):
        """Even-odd scanline fill, one polygon at a time (OR'd), sampled at cell centres."""
        grid = np.zeros((self.ny, self.nx), bool)
        ys = self.y0 + (np.arange(self.ny) + 0.5) * CELL
        xs = self.x0 + (np.arange(self.nx) + 0.5) * CELL
        poly.Simplify()
        for i in range(poly.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(poly.Outline(i))
            for h in range(poly.HoleCount(i)): one.AddHole(poly.Hole(i, h))
            E = _edges(one)
            if not len(E): continue
            ylo, yhi = np.minimum(E[:, 1], E[:, 3]), np.maximum(E[:, 1], E[:, 3])
            rows = np.nonzero((ys >= ylo.min()) & (ys <= yhi.max()))[0]
            for r in rows:
                y = ys[r]
                m = (ylo <= y) & (y < yhi)
                if not m.any(): continue
                e = E[m]
                xi = np.sort(e[:, 0] + (y - e[:, 1]) * (e[:, 2] - e[:, 0]) / (e[:, 3] - e[:, 1]))
                for a, c in zip(xi[0::2], xi[1::2]):
                    grid[r] |= (xs >= a) & (xs < c)
        return grid

    def _ij(self, x, y):
        return int((y - self.y0) / CELL), int((x - self.x0) / CELL)

    def _disc(self, grid, pos, rad):
        cx, cy = MM(pos.x), MM(pos.y)
        i0, j0 = self._ij(cx - rad, cy - rad); i1, j1 = self._ij(cx + rad, cy + rad)
        for i in range(max(0, i0), min(self.ny, i1 + 1)):
            for j in range(max(0, j0), min(self.nx, j1 + 1)):
                x, y = self.x0 + (j + 0.5) * CELL, self.y0 + (i + 0.5) * CELL
                if (x - cx) ** 2 + (y - cy) ** 2 <= rad * rad: grid[i, j] = True

    def pad_cells(self, p):
        """Copper cells of a pad, on each copper layer it occupies."""
        out = {}
        bb = p.GetBoundingBox()
        i0, j0 = self._ij(MM(bb.GetLeft()), MM(bb.GetTop())); i1, j1 = self._ij(MM(bb.GetRight()), MM(bb.GetBottom()))
        for l in LAYERS:
            if not p.IsOnLayer(l): continue
            m = np.zeros((self.ny, self.nx), bool)
            for i in range(max(0, i0), min(self.ny, i1 + 1)):
                for j in range(max(0, j0), min(self.nx, j1 + 1)):
                    v = pcbnew.VECTOR2I(FM(self.x0 + (j + 0.5) * CELL), FM(self.y0 + (i + 0.5) * CELL))
                    if p.GetEffectiveShape(l).Collide(v, 0): m[i, j] = True
            out[l] = m & self.cu[l]
        return out

    def point_cells(self, x, y, layer):
        m = np.zeros((self.ny, self.nx), bool); i, j = self._ij(x, y)
        if 0 <= i < self.ny and 0 <= j < self.nx and self.cu[layer][i, j]: m[i, j] = True
        return {layer: m}

    def distance(self, src, cap):
        """Shortest GND copper distance field (mm) from source cells {layer: mask}, explored up to `cap` mm."""
        INF = np.inf
        d = {l: np.where(src.get(l, False), 0.0, INF) if l in src else np.full((self.ny, self.nx), INF) for l in LAYERS}
        steps = [((0, 1), CELL), ((0, -1), CELL), ((1, 0), CELL), ((-1, 0), CELL),
                 ((1, 1), CELL * 2 ** .5), ((1, -1), CELL * 2 ** .5), ((-1, 1), CELL * 2 ** .5), ((-1, -1), CELL * 2 ** .5)]
        for _ in range(int(4 * cap / CELL) + 50):
            changed = False
            for l in LAYERS:
                cur = d[l]; new = cur.copy()
                for (di, dj), w in steps:
                    sh = np.full_like(cur, INF)
                    sh[max(di, 0):self.ny + min(di, 0), max(dj, 0):self.nx + min(dj, 0)] = \
                        cur[max(-di, 0):self.ny + min(-di, 0), max(-dj, 0):self.nx + min(-dj, 0)] + w
                    np.minimum(new, sh, out=new)
                new[~self.cu[l]] = INF; new[new > cap] = INF
                if (new < cur).any(): changed = True
                d[l] = new
            f, bk = d[pcbnew.F_Cu], d[pcbnew.B_Cu]
            fb = np.where(self.link, bk + VIA_COST, INF); bf = np.where(self.link, f + VIA_COST, INF)
            if (fb < f).any() or (bf < bk).any(): changed = True
            d[pcbnew.F_Cu] = np.minimum(f, fb); d[pcbnew.B_Cu] = np.minimum(bk, bf)
            for l in LAYERS: d[l][d[l] > cap] = INF
            if not changed: break
        return d

    def between(self, a, c, cap=40.0):
        """Shortest GND distance (mm) between two cell sets, or None beyond `cap`."""
        d = self.distance(a, cap)
        best = min((d[l][c[l]].min() for l in c if c[l].any()), default=np.inf)
        return None if not np.isfinite(best) else float(best)
