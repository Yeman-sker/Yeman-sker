#!/usr/bin/env python3
"""
Builds a genuine Hand-Drawn Fountain-Pen & Watercolor Architectural Skyline
from Yeman-sker's real 52-week GitHub contribution data, fused with the v17
split-tine fountain pen sketching the linework live and signing `yeman`.

Zero external Python dependencies (runs cleanly in GitHub Actions with Python 3 stdlib).
"""

import json
import math
import os
import random
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import generate as g  # reuse exact v17 fountain-pen & signature geometry


def load_contributions(json_path=None):
    if json_path and Path(json_path).exists():
        data = json.loads(Path(json_path).read_text(encoding="utf-8"))
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        return cal["totalContributions"], cal["weeks"]

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("No local contributions JSON and no GITHUB_TOKEN set.")

    query = {
        "query": """
        query {
          user(login: "Yeman-sker") {
            contributionsCollection {
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays { date contributionCount weekday }
                }
              }
            }
          }
        }
        """
    }
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(query).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "yeman-skyline-builder",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]


def aggregate_city_blocks(weeks):
    """
    Group 52 weeks into 22 urban-sketch architectural plots (Jan -> Dec).
    Returns list of dicts with commit count, normalized height, and archetype.
    """
    w52 = weeks[-52:] if len(weeks) >= 52 else weeks
    n_plots = 22
    plots = []
    for i in range(n_plots):
        i0 = int(round(i * len(w52) / n_plots))
        i1 = max(i0 + 1, int(round((i + 1) * len(w52) / n_plots)))
        c = 0
        for w in w52[i0:i1]:
            for d in w["contributionDays"]:
                c += d["contributionCount"]
        plots.append({"idx": i, "commits": c})

    max_c = max((p["commits"] for p in plots), default=1) or 1
    # Rank plots to assign landmark archetypes to top peaks
    sorted_idx = sorted(range(n_plots), key=lambda k: plots[k]["commits"], reverse=True)
    peak_set = set(sorted_idx[:4])
    high_set = set(sorted_idx[4:10])

    landmark_cycle = ["art_deco_spire", "domed_observatory", "clock_tower", "stepped_atelier"]
    high_cycle = ["mansard_house", "modernist_loft", "arched_palazzo", "gabled_guild"]
    mid_cycle = ["shophouse", "courtyard_studio", "townhouse"]
    low_cycle = ["viaduct_arch", "garden_pavilion", "cypress_wall"]

    li = hi = mi = loi = 0
    for p in plots:
        ratio = (p["commits"] / max_c) ** 0.72 if p["commits"] > 0 else 0.0
        p["ratio"] = ratio
        if p["idx"] in peak_set and p["commits"] > 0:
            p["tier"] = "peak"
            p["archetype"] = landmark_cycle[li % len(landmark_cycle)]
            li += 1
        elif p["idx"] in high_set and p["commits"] > 0:
            p["tier"] = "high"
            p["archetype"] = high_cycle[hi % len(high_cycle)]
            hi += 1
        elif ratio >= 0.16:
            p["tier"] = "mid"
            p["archetype"] = mid_cycle[mi % len(mid_cycle)]
            mi += 1
        else:
            p["tier"] = "low"
            p["archetype"] = low_cycle[loi % len(low_cycle)]
            loi += 1
    return plots


# ─────────────────────────────────────────────────────────────────────────────
# Hand-Inked Architectural Sketch Geometry Primitives
# ─────────────────────────────────────────────────────────────────────────────

class SketchBuilder:
    """
    Generates authentic hand-drawn fountain-pen strokes (with slight nib tremor,
    confident corner overshoots, variable line weight, and diagonal cross-hatching)
    plus organic hand-painted watercolor wash shapes.
    """

    def __init__(self, seed=42):
        self.rng = random.Random(seed)
        # Each stroke: {"pts": [(x,y), ...], "d": str, "w": float, "op": float, "kind": "main"|"detail"|"hatch", "plot": int}
        self.strokes = []
        # Each wash: {"d": str, "role": "facade"|"shadow"|"roof"|"peak"|"sky", "plot": int, "op": float}
        self.washes = []

    def _jitter(self, amt):
        return (self.rng.random() - 0.5) * 2.0 * amt

    def add_line(self, x1, y1, x2, y2, w=1.25, op=0.92, overshoot=1.8, jitter=0.55, kind="main", plot=0):
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 0.8:
            return
        ux, uy = dx / dist, dy / dist
        nx, ny = -uy, ux

        # Architect's confident overshoot at endpoints
        ov1 = self.rng.uniform(0.3, 1.0) * overshoot if dist > 10 else overshoot * 0.25
        ov2 = self.rng.uniform(0.3, 1.0) * overshoot if dist > 10 else overshoot * 0.25
        sx, sy = x1 - ux * ov1 + self._jitter(jitter * 0.35), y1 - uy * ov1 + self._jitter(jitter * 0.35)
        ex, ey = x2 + ux * ov2 + self._jitter(jitter * 0.35), y2 + uy * ov2 + self._jitter(jitter * 0.35)

        # Gentle organic hand-drawn bow in the middle
        mx = (sx + ex) * 0.5 + nx * self._jitter(jitter)
        my = (sy + ey) * 0.5 + ny * self._jitter(jitter)

        d = f"M{sx:.1f},{sy:.1f} Q{mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}"
        # Sample 3-5 points along quadratic curve for accurate nib tracking
        steps = max(2, min(6, int(dist / 22) + 2))
        pts = []
        for s in range(steps + 1):
            t = s / steps
            mt = 1.0 - t
            px = mt * mt * sx + 2 * mt * t * mx + t * t * ex
            py = mt * mt * sy + 2 * mt * t * my + t * t * ey
            pts.append((px, py))

        self.strokes.append({
            "pts": pts,
            "d": d,
            "w": w,
            "op": op,
            "kind": kind,
            "plot": plot,
            "len": dist + ov1 + ov2,
        })

    def add_polyline(self, points, w=1.35, op=0.94, jitter=0.5, kind="main", plot=0):
        if len(points) < 2:
            return
        jpts = [(p[0] + self._jitter(jitter), p[1] + self._jitter(jitter)) for p in points]
        cmds = [f"M{jpts[0][0]:.1f},{jpts[0][1]:.1f}"]
        total_len = 0.0
        for i in range(1, len(jpts)):
            p0, p1 = jpts[i - 1], jpts[i]
            mx = (p0[0] + p1[0]) * 0.5 + self._jitter(jitter * 0.7)
            my = (p0[1] + p1[1]) * 0.5 + self._jitter(jitter * 0.7)
            cmds.append(f"Q{mx:.1f},{my:.1f} {p1[0]:.1f},{p1[1]:.1f}")
            total_len += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        self.strokes.append({
            "pts": jpts,
            "d": " ".join(cmds),
            "w": w,
            "op": op,
            "kind": kind,
            "plot": plot,
            "len": total_len,
        })

    def add_arch(self, cx, base_y, half_w, arch_h, w=0.85, op=0.78, kind="detail", plot=0):
        pts = []
        steps = 7
        for s in range(steps + 1):
            ang = math.pi - (math.pi * s / steps)
            px = cx + math.cos(ang) * half_w
            py = base_y - math.sin(ang) * arch_h
            pts.append((px, py))
        self.add_polyline(pts, w=w, op=op, jitter=0.25, kind=kind, plot=plot)

    def add_hatch_box(self, x, y, w, h, spacing=4.6, angle_deg=-42.0, stroke_w=0.62, op=0.46, plot=0):
        """Hand-drawn diagonal fountain-pen shading on the shadow flank of a building."""
        if w < 3 or h < 6:
            return
        rad = math.radians(angle_deg)
        dx, dy = math.cos(rad), math.sin(rad)
        # Sweep diagonal lines intersecting rectangle [x, x+w] x [y, y+h]
        # Parametrize by offset along normal (-dy, dx)
        nx, ny = -dy, dx
        corners = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        projs = [cx * nx + cy * ny for cx, cy in corners]
        p_min, p_max = min(projs) + 1.5, max(projs) - 1.5
        cur = p_min
        while cur <= p_max:
            # Find intersection of line (nx*X + ny*Y = cur) with box
            hits = []
            # Left & right edges
            if abs(ny) > 1e-6:
                for ex in (x, x + w):
                    ey = (cur - nx * ex) / ny
                    if y - 0.1 <= ey <= y + h + 0.1:
                        hits.append((ex, ey))
            # Top & bottom edges
            if abs(nx) > 1e-6:
                for ey in (y, y + h):
                    ex = (cur - ny * ey) / nx
                    if x - 0.1 <= ex <= x + w + 0.1:
                        hits.append((ex, ey))
            if len(hits) >= 2:
                # Pick farthest pair
                hits.sort()
                p0, p1 = hits[0], hits[-1]
                if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 3.2:
                    self.add_line(
                        p0[0], p0[1], p1[0], p1[1],
                        w=stroke_w, op=op * self.rng.uniform(0.82, 1.05),
                        overshoot=0.6, jitter=0.32, kind="hatch", plot=plot
                    )
            cur += spacing * self.rng.uniform(0.92, 1.12)

    def add_wash_poly(self, pts, role="facade", op=0.55, plot=0, bleed=1.3):
        """Irregular hand-brushed watercolor wash polygon (slightly bleeds past ink)."""
        if len(pts) < 3:
            return
        wpts = []
        n = len(pts)
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            wpts.append((p0[0] + self._jitter(bleed), p0[1] + self._jitter(bleed)))
            # Subdivide long edges for natural brush-edge undulation
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 24:
                mx = (p0[0] + p1[0]) * 0.5 + self._jitter(bleed * 1.15)
                my = (p0[1] + p1[1]) * 0.5 + self._jitter(bleed * 1.15)
                wpts.append((mx, my))
        cmds = [f"M{wpts[0][0]:.1f},{wpts[0][1]:.1f}"]
        for i in range(1, len(wpts)):
            cmds.append(f"L{wpts[i][0]:.1f},{wpts[i][1]:.1f}")
        cmds.append("Z")
        self.washes.append({"d": " ".join(cmds), "role": role, "op": op, "plot": plot})

    def add_windows_grid(self, x, y, w, h, cols, rows, arched=False, plot=0):
        """Hand-inked architectural windows with mullions and subtle sash ticks."""
        if cols <= 0 or rows <= 0 or w < 10 or h < 12:
            return
        pad_x = max(3.5, w * 0.14)
        pad_y = max(4.5, h * 0.08)
        iw = w - 2 * pad_x
        ih = h - 2 * pad_y
        if iw <= 4 or ih <= 4:
            return
        cw = iw / cols
        rh = ih / rows
        ww = min(5.4, cw * 0.54)
        wh = min(9.0, rh * 0.56)

        for r in range(rows):
            for c in range(cols):
                wx = x + pad_x + c * cw + (cw - ww) * 0.5
                wy = y + pad_y + r * rh + (rh - wh) * 0.5
                if self.rng.random() < 0.08:
                    continue
                # Subtle watercolor window pane wash (warm lit window or cool shaded glass!)
                pane_role = "win_lit" if self.rng.random() < 0.28 else "win_dark"
                self.add_wash_poly(
                    [(wx, wy), (wx + ww, wy), (wx + ww, wy + wh), (wx, wy + wh)],
                    role=pane_role,
                    op=0.62 if pane_role == "win_lit" else 0.34,
                    plot=plot,
                    bleed=0.5,
                )
                if arched:
                    self.add_arch(wx + ww * 0.5, wy + wh * 0.38, ww * 0.5, ww * 0.48, w=0.72, op=0.74, kind="detail", plot=plot)
                    self.add_line(wx, wy + wh * 0.35, wx, wy + wh, w=0.72, op=0.74, overshoot=0.4, jitter=0.18, kind="detail", plot=plot)
                    self.add_line(wx + ww, wy + wh * 0.35, wx + ww, wy + wh, w=0.72, op=0.74, overshoot=0.4, jitter=0.18, kind="detail", plot=plot)
                    self.add_line(wx - 0.8, wy + wh, wx + ww + 0.8, wy + wh, w=0.85, op=0.78, overshoot=0.4, jitter=0.15, kind="detail", plot=plot)
                else:
                    # Crisp sketch window frame (left, right, heavy sill, top lintel)
                    self.add_line(wx, wy, wx, wy + wh, w=0.72, op=0.72, overshoot=0.45, jitter=0.18, kind="detail", plot=plot)
                    self.add_line(wx + ww, wy, wx + ww, wy + wh, w=0.65, op=0.64, overshoot=0.45, jitter=0.18, kind="detail", plot=plot)
                    self.add_line(wx - 0.6, wy, wx + ww + 0.6, wy, w=0.68, op=0.68, overshoot=0.35, jitter=0.15, kind="detail", plot=plot)
                    self.add_line(wx - 0.9, wy + wh, wx + ww + 0.9, wy + wh, w=0.92, op=0.82, overshoot=0.45, jitter=0.15, kind="detail", plot=plot)

    def draw_building(self, plot_idx, x, base_y, w, h, archetype, tier):
        """
        Draws a rich 2.5D hand-sketched building (front lit facade + angled right shadow flank)
        complete with roofline architecture, cornices, windows, shadow hatching, and watercolor washes.
        """
        # 2.5D oblique side flank (gives real architectural depth while staying effortlessly legible!)
        side_w = max(7.0, min(14.0, w * 0.28))
        side_dy = -side_w * 0.42  # gentle upward oblique perspective on right flank
        front_w = w
        top_y = base_y - h

        is_peak = (tier == "peak")
        facade_role = "peak_lit" if is_peak else ("high_lit" if tier == "high" else "facade")
        shadow_role = "peak_shadow" if is_peak else "shadow"
        roof_role = "peak_roof" if is_peak else "roof"

        # ── Low-activity intimate streetscape (viaduct / pavilion / cypress wall) ──
        if archetype in ("viaduct_arch", "garden_pavilion", "cypress_wall"):
            wall_h = max(20.0, min(38.0, h))
            wy = base_y - wall_h
            self.add_wash_poly([(x, wy), (x + front_w, wy), (x + front_w, base_y), (x, base_y)], role="facade", op=0.44, plot=plot_idx)
            self.add_wash_poly([(x + front_w, wy), (x + front_w + side_w * 0.7, wy + side_dy * 0.7), (x + front_w + side_w * 0.7, base_y + side_dy * 0.7), (x + front_w, base_y)], role="shadow", op=0.45, plot=plot_idx)
            # Outer walls + parapet coping
            self.add_line(x, base_y, x, wy, w=1.25, plot=plot_idx)
            self.add_line(x - 1.5, wy, x + front_w + 1.5, wy, w=1.35, plot=plot_idx)
            self.add_line(x + front_w, wy, x + front_w, base_y, w=1.25, plot=plot_idx)
            self.add_line(x - 1.0, wy + 3.5, x + front_w + 1.0, wy + 3.5, w=0.75, op=0.7, kind="detail", plot=plot_idx)
            if archetype == "viaduct_arch":
                # Twin stone viaduct arches!
                n_arch = 2
                aw = front_w / n_arch
                for k in range(n_arch):
                    acx = x + (k + 0.5) * aw
                    self.add_arch(acx, base_y - wall_h * 0.32, aw * 0.32, wall_h * 0.34, w=0.95, op=0.84, kind="detail", plot=plot_idx)
                    self.add_line(acx - aw * 0.32, base_y - wall_h * 0.32, acx - aw * 0.32, base_y, w=0.85, op=0.8, kind="detail", plot=plot_idx)
                    self.add_line(acx + aw * 0.32, base_y - wall_h * 0.32, acx + aw * 0.32, base_y, w=0.85, op=0.8, kind="detail", plot=plot_idx)
            elif archetype == "garden_pavilion":
                # Delicate pitched pavilion roof + slender columns
                peak_y = wy - 12.0
                self.add_wash_poly([(x - 3, wy), (x + front_w * 0.5, peak_y), (x + front_w + 3, wy)], role="roof", op=0.52, plot=plot_idx)
                self.add_polyline([(x - 4, wy + 1), (x + front_w * 0.5, peak_y), (x + front_w + 4, wy + 1)], w=1.35, plot=plot_idx)
                for cx in (x + front_w * 0.3, x + front_w * 0.7):
                    self.add_line(cx, wy + 3, cx, base_y, w=0.8, op=0.75, kind="detail", plot=plot_idx)
            else:
                # Loose urban-sketcher leafy courtyard tree rising behind low stone wall!
                tcx = x + front_w * 0.50
                trunk_top = wy - 12.0
                # Loose olive-sage watercolor foliage puffs
                for ox, oy, rx, ry in ((-6, -18, 9, 8), (5, -20, 10, 8.5), (0, -27, 9.5, 8.5)):
                    cpts = [(tcx + ox + math.cos(2 * math.pi * k / 9) * rx, wy + oy + math.sin(2 * math.pi * k / 9) * ry) for k in range(9)]
                    self.add_wash_poly(cpts, role="foliage", op=0.52, plot=plot_idx, bleed=1.8)
                # Expressive fountain-pen trunk & loose leafy scribble canopy
                self.add_line(tcx - 1.0, wy, tcx - 0.5, trunk_top, w=1.05, op=0.84, overshoot=0.3, kind="detail", plot=plot_idx)
                self.add_line(tcx + 1.2, wy, tcx + 1.5, trunk_top + 2, w=0.85, op=0.78, overshoot=0.3, kind="detail", plot=plot_idx)
                canopy = [
                    (tcx - 11, wy - 13), (tcx - 14, wy - 20), (tcx - 8, wy - 27),
                    (tcx - 4, wy - 33), (tcx + 3, wy - 35), (tcx + 9, wy - 30),
                    (tcx + 14, wy - 23), (tcx + 12, wy - 15), (tcx + 6, wy - 12),
                ]
                self.add_polyline(canopy, w=0.92, op=0.82, jitter=1.1, kind="detail", plot=plot_idx)
                self.add_hatch_box(x + front_w * 0.52, wy + 4, front_w * 0.44, wall_h - 6, spacing=4.6, plot=plot_idx)
            return

        # ── Main Facade & Shadow Flank Watercolor Washes ──
        self.add_wash_poly([(x, top_y), (x + front_w, top_y), (x + front_w, base_y), (x, base_y)], role=facade_role, op=0.62 if is_peak else 0.50, plot=plot_idx)
        self.add_wash_poly([
            (x + front_w, top_y),
            (x + front_w + side_w, top_y + side_dy),
            (x + front_w + side_w, base_y + side_dy),
            (x + front_w, base_y),
        ], role=shadow_role, op=0.64 if is_peak else 0.54, plot=plot_idx)

        # ── Primary Hand-Inked Architectural Silhouette (Heavy Fountain-Pen Nib) ──
        # Left vertical, right corner edge, shadow-flank far edge, top cornice
        self.add_line(x, base_y, x, top_y, w=1.42, plot=plot_idx)
        self.add_line(x + front_w, base_y, x + front_w, top_y, w=1.42, plot=plot_idx)
        self.add_line(x + front_w + side_w, base_y + side_dy, x + front_w + side_w, top_y + side_dy, w=1.12, op=0.86, plot=plot_idx)
        self.add_line(x - 1.8, top_y, x + front_w + 1.8, top_y, w=1.48, plot=plot_idx)
        self.add_line(x + front_w, top_y, x + front_w + side_w, top_y + side_dy, w=1.18, op=0.88, plot=plot_idx)
        # Double cornice molding just below roofline
        self.add_line(x - 1.2, top_y + 4.0, x + front_w + 1.2, top_y + 4.0, w=0.82, op=0.78, kind="detail", plot=plot_idx)
        # Ground-floor plinth molding
        if h > 58:
            plinth_y = base_y - 17.0
            self.add_line(x - 1.0, plinth_y, x + front_w + 1.0, plinth_y, w=0.92, op=0.82, kind="detail", plot=plot_idx)
            # Ground-floor arched doorway / colonnade
            self.add_arch(x + front_w * 0.5, base_y - 6.0, min(6.5, front_w * 0.22), 7.5, w=0.9, op=0.82, kind="detail", plot=plot_idx)
            self.add_line(x + front_w * 0.5 - min(6.5, front_w * 0.22), base_y - 6.0, x + front_w * 0.5 - min(6.5, front_w * 0.22), base_y, w=0.82, op=0.78, kind="detail", plot=plot_idx)
            self.add_line(x + front_w * 0.5 + min(6.5, front_w * 0.22), base_y - 6.0, x + front_w * 0.5 + min(6.5, front_w * 0.22), base_y, w=0.82, op=0.78, kind="detail", plot=plot_idx)

        # ── Distinctive Rooftop / Crown Architecture by Archetype ──
        if archetype == "art_deco_spire":
            # 2-tier Art-Deco setback + needle spire!
            s1_w = front_w * 0.66
            s1_x = x + (front_w - s1_w) * 0.5
            s1_h = min(26.0, h * 0.20)
            s1_y = top_y - s1_h
            self.add_wash_poly([(s1_x, s1_y), (s1_x + s1_w, s1_y), (s1_x + s1_w, top_y), (s1_x, top_y)], role=roof_role, op=0.70, plot=plot_idx)
            self.add_line(s1_x, top_y, s1_x, s1_y, w=1.30, plot=plot_idx)
            self.add_line(s1_x + s1_w, top_y, s1_x + s1_w, s1_y, w=1.30, plot=plot_idx)
            self.add_line(s1_x - 1.2, s1_y, s1_x + s1_w + 1.2, s1_y, w=1.35, plot=plot_idx)
            # Crown lantern + spire needle
            s2_w = s1_w * 0.46
            s2_x = x + (front_w - s2_w) * 0.5
            s2_y = s1_y - 12.0
            self.add_wash_poly([(s2_x, s2_y), (s2_x + s2_w, s2_y), (s2_x + s2_w, s1_y), (s2_x, s1_y)], role=roof_role, op=0.76, plot=plot_idx)
            self.add_polyline([(s2_x, s1_y), (s2_x, s2_y), (s2_x + s2_w, s2_y), (s2_x + s2_w, s1_y)], w=1.18, plot=plot_idx)
            self.add_line(x + front_w * 0.5, s2_y, x + front_w * 0.5, s2_y - 22.0, w=1.22, overshoot=0.5, plot=plot_idx)
            # Vertical Art-Deco fluting ribs on main facade
            for ffrac in (0.28, 0.50, 0.72):
                fx = x + front_w * ffrac
                self.add_line(fx, top_y + 7, fx, base_y - 20, w=0.72, op=0.65, overshoot=0.5, kind="detail", plot=plot_idx)
            self.add_windows_grid(x, top_y + 7, front_w, max(20, h - 28), cols=3, rows=max(3, int((h - 28) / 18)), arched=False, plot=plot_idx)

        elif archetype == "domed_observatory":
            # Classical ribbed cupola dome + finial + arched gallery!
            drum_w = front_w * 0.72
            drum_x = x + (front_w - drum_w) * 0.5
            drum_y = top_y - 11.0
            self.add_wash_poly([(drum_x, drum_y), (drum_x + drum_w, drum_y), (drum_x + drum_w, top_y), (drum_x, top_y)], role=facade_role, op=0.62, plot=plot_idx)
            self.add_polyline([(drum_x, top_y), (drum_x, drum_y), (drum_x + drum_w, drum_y), (drum_x + drum_w, top_y)], w=1.18, plot=plot_idx)
            # Semicircular dome wash & contour
            dcx = x + front_w * 0.5
            dr = drum_w * 0.48
            dome_pts = [(dcx + math.cos(math.pi - math.pi * k / 10) * dr, drum_y - math.sin(math.pi - math.pi * k / 10) * dr * 1.12) for k in range(11)]
            self.add_wash_poly(dome_pts, role=roof_role, op=0.72, plot=plot_idx)
            self.add_polyline(dome_pts, w=1.35, jitter=0.35, plot=plot_idx)
            # Dome meridian ribs + finial
            for rib in (-0.35, 0.0, 0.35):
                self.add_polyline([(dcx + rib * dr * 0.85, drum_y), (dcx + rib * dr * 0.55, drum_y - dr * 0.7), (dcx, drum_y - dr * 1.12)], w=0.68, op=0.65, jitter=0.2, kind="detail", plot=plot_idx)
            self.add_line(dcx, drum_y - dr * 1.12, dcx, drum_y - dr * 1.12 - 12.0, w=1.1, overshoot=0.4, plot=plot_idx)
            self.add_windows_grid(x, top_y + 8, front_w, max(20, h - 28), cols=3, rows=max(2, int((h - 28) / 20)), arched=True, plot=plot_idx)

        elif archetype == "clock_tower":
            # Steep Gothic/Alpine pitched spire roof + circular clock rose!
            roof_h = 26.0
            rx_mid = x + front_w * 0.5
            self.add_wash_poly([(x - 2, top_y), (rx_mid, top_y - roof_h), (x + front_w + 2, top_y)], role=roof_role, op=0.74, plot=plot_idx)
            self.add_polyline([(x - 3, top_y + 1), (rx_mid, top_y - roof_h), (x + front_w + 3, top_y + 1)], w=1.40, plot=plot_idx)
            self.add_line(rx_mid, top_y - roof_h, rx_mid, top_y - roof_h - 11.0, w=1.1, overshoot=0.4, plot=plot_idx)
            # Clock medallion near top of tower
            cy = top_y + 18.0
            cr = min(7.5, front_w * 0.23)
            cpts = [(rx_mid + math.cos(2 * math.pi * k / 12) * cr, cy + math.sin(2 * math.pi * k / 12) * cr) for k in range(13)]
            self.add_polyline(cpts, w=0.95, op=0.85, jitter=0.22, kind="detail", plot=plot_idx)
            self.add_line(rx_mid, cy, rx_mid, cy - cr * 0.65, w=0.85, op=0.85, overshoot=0.2, kind="detail", plot=plot_idx)
            self.add_line(rx_mid, cy, rx_mid + cr * 0.5, cy + cr * 0.2, w=0.85, op=0.85, overshoot=0.2, kind="detail", plot=plot_idx)
            self.add_windows_grid(x, top_y + 32, front_w, max(16, h - 52), cols=2, rows=max(2, int((h - 52) / 20)), arched=True, plot=plot_idx)

        elif archetype == "mansard_house":
            # Parisian Haussmann mansard roof with dormer windows + balcony bands!
            mh = 14.0
            inset = front_w * 0.14
            self.add_wash_poly([(x - 1, top_y), (x + inset, top_y - mh), (x + front_w - inset, top_y - mh), (x + front_w + 1, top_y)], role=roof_role, op=0.62, plot=plot_idx)
            self.add_polyline([(x - 2, top_y), (x + inset, top_y - mh), (x + front_w - inset, top_y - mh), (x + front_w + 2, top_y)], w=1.30, plot=plot_idx)
            # 2 dormer windows on mansard
            for df in (0.33, 0.67):
                dx = x + front_w * df
                self.add_arch(dx, top_y - 4.0, 3.0, 4.5, w=0.78, op=0.82, kind="detail", plot=plot_idx)
            # Balcony horizontal railings
            if h > 65:
                by = top_y + h * 0.36
                self.add_line(x - 2.2, by, x + front_w + 2.2, by, w=1.05, op=0.85, kind="detail", plot=plot_idx)
                self.add_line(x - 2.2, by - 4.0, x + front_w + 2.2, by - 4.0, w=0.65, op=0.65, kind="detail", plot=plot_idx)
            self.add_windows_grid(x, top_y + 7, front_w, max(18, h - 26), cols=3, rows=max(2, int((h - 26) / 19)), arched=False, plot=plot_idx)

        elif archetype == "modernist_loft":
            # Horizontal ribbon windows + rooftop studio water-tower / pergola!
            wt_x = x + front_w * 0.62
            self.add_line(wt_x, top_y, wt_x, top_y - 7, w=0.8, op=0.75, kind="detail", plot=plot_idx)
            self.add_line(wt_x + 8, top_y, wt_x + 8, top_y - 7, w=0.8, op=0.75, kind="detail", plot=plot_idx)
            self.add_wash_poly([(wt_x - 1, top_y - 16), (wt_x + 9, top_y - 16), (wt_x + 9, top_y - 7), (wt_x - 1, top_y - 7)], role=roof_role, op=0.58, plot=plot_idx)
            self.add_polyline([(wt_x - 1, top_y - 7), (wt_x - 1, top_y - 16), (wt_x + 4, top_y - 20), (wt_x + 9, top_y - 16), (wt_x + 9, top_y - 7), (wt_x - 1, top_y - 7)], w=0.95, plot=plot_idx)
            # Crisp horizontal modernist ribbon bands
            n_floors = max(2, int((h - 22) / 16))
            for fl in range(n_floors):
                fy = top_y + 10 + fl * ((h - 26) / n_floors)
                self.add_line(x + 3.5, fy, x + front_w - 3.5, fy, w=0.78, op=0.75, kind="detail", plot=plot_idx)
                self.add_line(x + 3.5, fy + 5.5, x + front_w - 3.5, fy + 5.5, w=0.92, op=0.82, kind="detail", plot=plot_idx)
                for m in (0.33, 0.66):
                    mx = x + front_w * m
                    self.add_line(mx, fy, mx, fy + 5.5, w=0.65, op=0.68, overshoot=0.2, kind="detail", plot=plot_idx)

        elif archetype in ("gabled_guild", "shophouse"):
            # Classic pitched gable roof + chimney!
            gh = 17.0 if archetype == "gabled_guild" else 13.0
            rx = x + front_w * 0.5
            self.add_wash_poly([(x - 2, top_y), (rx, top_y - gh), (x + front_w + 2, top_y)], role=roof_role, op=0.60, plot=plot_idx)
            self.add_polyline([(x - 3, top_y + 1), (rx, top_y - gh), (x + front_w + 3, top_y + 1)], w=1.38, plot=plot_idx)
            # Little side chimney
            ch_x = x + front_w * 0.74
            self.add_polyline([(ch_x, top_y - gh * 0.45), (ch_x, top_y - gh - 4), (ch_x + 5, top_y - gh - 4), (ch_x + 5, top_y - gh * 0.25)], w=0.92, op=0.82, plot=plot_idx)
            self.add_windows_grid(x, top_y + 7, front_w, max(16, h - 24), cols=2, rows=max(2, int((h - 24) / 18)), arched=(archetype == "gabled_guild"), plot=plot_idx)

        else:
            # Stepped Atelier / Palazzo / Courtyard Studio / Townhouse
            if archetype == "stepped_atelier":
                pw = front_w * 0.56
                px = x + front_w * 0.22
                py = top_y - 16.0
                self.add_wash_poly([(px, py), (px + pw, py), (px + pw, top_y), (px, top_y)], role=roof_role, op=0.66, plot=plot_idx)
                self.add_polyline([(px, top_y), (px, py), (px + pw, py), (px + pw, top_y)], w=1.25, plot=plot_idx)
                self.add_line(px + pw * 0.5, py, px + pw * 0.5, py - 11.0, w=1.0, overshoot=0.4, plot=plot_idx)
            self.add_windows_grid(
                x, top_y + 7, front_w, max(16, h - 24),
                cols=3 if front_w > 34 else 2,
                rows=max(2, int((h - 24) / 19)),
                arched=(archetype == "arched_palazzo"),
                plot=plot_idx,
            )

        # ── Signature Fountain-Pen Diagonal Cross-Hatching on Shadow Flank! ──
        self.add_hatch_box(
            x + front_w + 1.0,
            top_y + 2.0,
            side_w - 2.0,
            h - 4.0,
            spacing=4.2 if is_peak else 4.9,
            angle_deg=-44.0,
            stroke_w=0.62,
            op=0.52 if is_peak else 0.44,
            plot=plot_idx,
        )
        # Subtle under-cornice shadow hatching on front facade
        self.add_hatch_box(x + 2.0, top_y + 4.5, front_w - 4.0, 5.5, spacing=4.2, angle_deg=-52.0, stroke_w=0.52, op=0.34, plot=plot_idx)


def build_sketch_skyline_svg(total_contribs, weeks, theme="light", uid="skl"):
    is_dark = (theme == "dark")
    plots = aggregate_city_blocks(weeks)

    sb = SketchBuilder(seed=2026)

    # Horizon / street baseline across card (x: 68 -> 932, y = 292)
    base_y = 294.0
    x_start = 66.0
    x_end = 926.0
    span_w = x_end - x_start

    # 0. Loose architect's baseline sweep (first stroke the pen draws!)
    sb.add_line(x_start - 12, base_y, x_end + 14, base_y, w=1.35, op=0.82, overshoot=3.5, jitter=0.7, kind="main", plot=-1)
    sb.add_line(x_start + 8, base_y + 3.2, x_end - 18, base_y + 3.2, w=0.65, op=0.38, overshoot=2.0, jitter=0.5, kind="detail", plot=-1)

    # 1. Soft atmospheric ground-reflection watercolor wash (sky is rendered as feathered radial washes!)
    sb.add_wash_poly([(62, base_y + 1), (930, base_y + 1), (912, base_y + 13), (82, base_y + 11)], role="ground", op=0.22 if not is_dark else 0.18, plot=0, bleed=4.0)

    # 2. Draw all 22 architectural plots left -> right (Jan -> Dec) with organic urban overlap
    n_plots = len(plots)
    slot_w = span_w / n_plots
    rng_layout = random.Random(77)

    for p in plots:
        i = p["idx"]
        # Slight organic width variation so it feels like a real historic streetscape!
        w = slot_w * rng_layout.uniform(0.76, 0.94)
        x = x_start + i * slot_w + rng_layout.uniform(-2.0, 2.0)
        if p["tier"] == "peak":
            h = 118.0 + p["ratio"] * 78.0
        elif p["tier"] == "high":
            h = 74.0 + p["ratio"] * 68.0
        elif p["tier"] == "mid":
            h = 46.0 + p["ratio"] * 48.0
        else:
            h = 24.0 + p["ratio"] * 18.0
        sb.draw_building(i, x, base_y, w, h, p["archetype"], p["tier"])

    # ── Build Continuous Artist's Pen Drawing Timeline (Left -> Right, Plot by Plot!) ──
    # Group strokes by plot index so the pen sketches each building cohesively from Jan -> Dec.
    # For the pen motion path, we follow the primary ("main") silhouette strokes of each plot
    # so the nib moves decisively like a master sketcher (without frantic micro-jitter on 500 hatch lines),
    # while detail & hatch strokes of each plot ink right under/immediately behind the pen!
    plot_order = [-1] + list(range(n_plots))
    pen_waypoints = []  # (x, y, plot_idx, stroke_len_cum)
    plot_time_window = {}  # plot_idx -> (t0, t1)

    t_sk_start = 0.22
    t_sk_dur = 4.20   # 4.2s of expressive architectural sketching!
    t_sk_end = t_sk_start + t_sk_dur  # 4.42s
    t_sig_base = 4.78                 # 360ms graceful airborne hop to bottom-right
    sig_time_scale = 0.68
    t_sig_end = t_sig_base + (2.71 - 0.26) * sig_time_scale  # ~6.45s
    t_pen_exit = t_sig_end + 0.42     # ~6.87s
    total = 11.20                     # unhurried gallery hold + seamless loop

    # Build a crisp, expressive pen path across every plot's silhouette & crown
    main_by_plot = {pi: [] for pi in plot_order}
    for st in sb.strokes:
        if st["kind"] == "main":
            main_by_plot[st["plot"]].append(st)

    # Allocate time proportionally to each plot's main ink length
    plot_weights = {}
    for pi in plot_order:
        wlen = sum(s["len"] for s in main_by_plot[pi])
        plot_weights[pi] = max(28.0, wlen)
    total_w = sum(plot_weights.values())

    cur_t = t_sk_start
    for pi in plot_order:
        dur = t_sk_dur * (plot_weights[pi] / total_w)
        t0, t1 = cur_t, cur_t + dur
        plot_time_window[pi] = (t0, t1)

        # Sample key nib points along this plot's main strokes
        mstrokes = main_by_plot[pi]
        raw_pts = []
        for s in mstrokes:
            # Start & end of each main stroke (plus midpoint for curves/gables)
            raw_pts.append(s["pts"][0])
            if len(s["pts"]) >= 3:
                raw_pts.append(s["pts"][len(s["pts"]) // 2])
            raw_pts.append(s["pts"][-1])
        if not raw_pts:
            cx = x_start + max(0, pi) * slot_w
            raw_pts = [(cx, base_y), (cx + slot_w * 0.5, base_y - 30)]

        # Spread points smoothly across [t0, t1]
        m = len(raw_pts)
        for idx_p, (px, py) in enumerate(raw_pts):
            pt = t0 + (t1 - t0) * (idx_p / max(1, m - 1))
            pen_waypoints.append((pt, px, py))
        cur_t = t1

    def eval_sketch_pen_xy(t):
        if t <= pen_waypoints[0][0]:
            return pen_waypoints[0][1], pen_waypoints[0][2], 1.0, 0.0
        if t >= pen_waypoints[-1][0]:
            return pen_waypoints[-1][1], pen_waypoints[-1][2], 1.0, 0.0
        # Binary search
        lo, hi = 0, len(pen_waypoints) - 1
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if pen_waypoints[mid][0] <= t:
                lo = mid
            else:
                hi = mid
        t0, x0, y0 = pen_waypoints[lo]
        t1, x1, y1 = pen_waypoints[hi]
        u = (t - t0) / max(t1 - t0, 1e-6)
        su = g.smoothstep(u)
        x = x0 + (x1 - x0) * su
        y = y0 + (y1 - y0) * su
        dx, dy = x1 - x0, y1 - y0
        d = math.hypot(dx, dy) or 1.0
        return x, y, dx / d, dy / d

    # Prepare v17 `yeman` signature in bottom-right architectural title block
    sig_strokes = g.prepare_strokes()
    sig_tx, sig_ty, sig_scale = 732.0, 304.0, 0.42

    def eval_combined_pen(t):
        x0, y0 = pen_waypoints[0][1], pen_waypoints[0][2]
        if t < t_sk_start:
            u = g.smoothstep(t / max(t_sk_start - 0.03, 1e-6))
            lift = 1.0 - u
            op = g.smoothstep(min(1.0, t / 0.12))
            return (x0 + 18 * lift, y0 - 24 * lift, 10 * lift, 1 + 0.09 * lift, 1 + 0.09 * lift, op, lift, 0.3 * (1 - lift), 2.8 * (1 - lift), 0.7 * (1 - lift))

        if t <= t_sk_end:
            x, y, tx, ty = eval_sketch_pen_xy(t)
            rot = max(-14.0, min(14.0, tx * 9.0 - ty * 5.0))
            press = 0.35 + 0.55 * max(0.0, ty)
            return (x, y, rot, 1 + 0.035 * press, 1 - 0.04 * press, 1.0, 0.0, press, 4.0 * press, 0.8)

        sig_s0 = sig_strokes[0]["start"]
        sx0 = sig_tx + sig_s0[0] * sig_scale
        sy0 = sig_ty + sig_s0[1] * sig_scale
        if t < t_sig_base:
            u = min(1.0, (t - t_sk_end) / max(t_sig_base - 0.03 - t_sk_end, 1e-6))
            su = g.smoothstep(u)
            lift = math.sin(math.pi * u)
            ex, ey = pen_waypoints[-1][1], pen_waypoints[-1][2]
            x = ex + (sx0 - ex) * su
            y = ey + (sy0 - ey) * su - 34.0 * lift
            rot = -12.0 * lift
            sc = 1.0 + 0.11 * lift
            return (x, y, rot, sc, sc, 1.0, lift, 0.0, 0.0, 0.0)

        if t <= t_pen_exit:
            sig_local_t = 0.26 + (t - t_sig_base) / sig_time_scale
            px, py, rot, scx, scy, op, lift, press, tine, gl, dip = g.eval_pen_pose(sig_local_t, sig_strokes)
            wx = sig_tx + px * sig_scale
            wy = sig_ty + (py + dip) * sig_scale
            return (wx, wy, rot, scx * 0.82, scy * 0.82, op, lift, press, tine, gl)

        return (sx0 + 180, sy0 - 20, 14.0, 0.9, 0.9, 0.0, 1.0, 0.0, 0.0, 0.0)

    # ── Watercolor & Sumi-Ink Palette (Light Cold-Press Paper vs Dark Nocturne Rag) ──
    if not is_dark:
        bg = "#F4F1EA"
        ink = "#1D1B18"
        muted = "#736E64"
        faint = "#C6C0B4"
        border = "rgba(29, 27, 24, 0.09)"
        wash_colors = {
            "ground": "#B8B0A0",            # soft warm pavement wash
            "facade": f"url(#{uid}-wf)",    # wet-on-wet warm limestone wash
            "high_lit": f"url(#{uid}-wh)",  # wet-on-wet cool French-grey wash
            "shadow": f"url(#{uid}-ws)",    # indigo-slate watercolor shadow wash
            "roof": "#7A6A5E",              # weathered slate-umber roof wash
            "peak_lit": f"url(#{uid}-wp)",  # glowing raw-sienna / honey-ochre peak wash
            "peak_shadow": "#B27247",       # burnt-sienna watercolor shadow
            "peak_roof": "#C26D44",         # Venetian copper-terracotta dome/spire
            "win_lit": "#E8B96A",           # warm golden interior window glow
            "win_dark": "#5F6E7E",          # cool shadowed glass wash
            "foliage": "#7D9174",           # soft olive-sage watercolor tree wash
        }
        sky_a, sky_b = "#AFC6D6", "#DFC6A6"
        wf_top, wf_bot = "#ECE4D0", "#D9CEB8"
        wh_top, wh_bot = "#E4E9EC", "#C9D3DC"
        ws_top, ws_bot = "#97A5B5", "#728296"
        wp_top, wp_bot = "#F0C99E", "#D69B66"
        dot_glow = "#C26D44"
        vig_hi, vig_lo = "#FFFFFF", "#6B5E48"
        tooth_op = "0.36"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.72" numOctaves="3" seed="7" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.5" diffuseConstant="0.68" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
      <feColorMatrix in="d" result="hi" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.95 0 0 0 -0.48"/>
      <feColorMatrix in="d" result="lo" values="0 0 0 0 0.34  0 0 0 0 0.30  0 0 0 0 0.24  -1.15 0 0 0 0.56"/>
      <feMerge><feMergeNode in="lo"/><feMergeNode in="hi"/></feMerge>
    </filter>"""
    else:
        bg = "#121318"
        ink = "#ECE9E1"
        muted = "#8B8A92"
        faint = "#32333D"
        border = "rgba(236, 233, 225, 0.09)"
        wash_colors = {
            "ground": "#1E222B",            # wet night street wash
            "facade": f"url(#{uid}-wf)",    # moonlit slate wet-on-wet wash
            "high_lit": f"url(#{uid}-wh)",  # cool indigo-graphite wash
            "shadow": f"url(#{uid}-ws)",    # deep nocturnal shadow wash
            "roof": "#3B3742",              # plum-charcoal roof wash
            "peak_lit": f"url(#{uid}-wp)",  # warm candlelit amber-ochre landmark
            "peak_shadow": "#3E2A1E",       # deep umber shadow
            "peak_roof": "#C78355",         # glowing brushed-copper cupola/spire
            "win_lit": "#E6B46A",           # warm candlelit night windows!
            "win_dark": "#1A202C",          # deep night glass
            "foliage": "#3B5243",           # midnight olive-pine foliage wash
        }
        sky_a, sky_b = "#273A54", "#4A3628"
        wf_top, wf_bot = "#323846", "#222630"
        wh_top, wh_bot = "#3A4254", "#272C38"
        ws_top, ws_bot = "#1F2430", "#14171F"
        wp_top, wp_bot = "#7C583E", "#523826"
        dot_glow = "#D69464"
        vig_hi, vig_lo = "#FFFFFF", "#000000"
        tooth_op = "0.34"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="3" seed="9" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.3" diffuseConstant="0.55" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
      <feColorMatrix in="d" result="hi" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.30 0 0 0 -0.15"/>
      <feColorMatrix in="d" result="lo" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -0.60 0 0 0 0.30"/>
      <feMerge><feMergeNode in="lo"/><feMergeNode in="hi"/></feMerge>
    </filter>"""

    # ── CSS Keyframes (Zero JS, Blink Main-Thread Locked) ──
    rules = []
    p_fs = ((total - 0.65) / total) * 100.0
    p_fe = ((total - 0.12) / total) * 100.0

    # 1. Per-plot ink drawing animations (stroke-dashoffset reveals hand-drawn linework live!)
    for pi in plot_order:
        t0, t1 = plot_time_window[pi]
        # Main linework draws during [t0, t1]
        p0 = (max(0.0, t0 - 0.005) / total) * 100.0
        p1 = (t1 / total) * 100.0
        # Detail & hatching strokes draw right as the pen finishes the silhouette!
        pd0 = (max(0.0, t0 + (t1 - t0) * 0.35) / total) * 100.0
        pd1 = (min(t_sk_end + 0.35, t1 + 0.22) / total) * 100.0
        # Watercolor washes bloom softly right after the ink linework dries!
        pw0 = (min(t_sk_end + 0.8, t1 + 0.18) / total) * 100.0
        pw1 = (min(t_sig_base + 0.6, t1 + 0.92) / total) * 100.0

        cls_id = "base" if pi == -1 else f"p{pi}"
        main_dash = 960 if pi == -1 else 260
        det_dash = 920 if pi == -1 else 130
        rules.append(f"""
    .{uid}-ink-{cls_id} {{
      stroke-dasharray: {main_dash};
      stroke-dashoffset: {main_dash};
      opacity: 0;
      animation: {uid}-ik-{cls_id} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-ik-{cls_id} {{
      0%, {max(0.0, p0 - 0.05):.3f}% {{ stroke-dashoffset: {main_dash}; opacity: 0; }}
      {p0:.3f}% {{ stroke-dashoffset: {main_dash}; opacity: 1; }}
      {p1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 1; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-det-{cls_id} {{
      stroke-dasharray: {det_dash};
      stroke-dashoffset: {det_dash};
      opacity: 0;
      animation: {uid}-dt-{cls_id} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-dt-{cls_id} {{
      0%, {max(0.0, pd0 - 0.05):.3f}% {{ stroke-dashoffset: {det_dash}; opacity: 0; }}
      {pd0:.3f}% {{ stroke-dashoffset: {det_dash}; opacity: 1; }}
      {pd1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 1; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-wc-{cls_id} {{
      opacity: 0;
      animation: {uid}-w-{cls_id} {total:.2f}s ease-out infinite;
    }}
    @keyframes {uid}-w-{cls_id} {{
      0%, {pw0:.3f}% {{ opacity: 0; }}
      {pw1:.3f}%, {p_fs:.3f}% {{ opacity: 1; }}
      {p_fe:.3f}%, 100% {{ opacity: 0; }}
    }}""")

    # 2. Bottom-right `yeman` signature masks (synced with pen!)
    ts = set()
    k = 0
    while True:
        t = round(k * 0.06, 4)
        if t >= t_pen_exit:
            break
        ts.add(t)
        k += 1
    for b in (0.0, t_sk_start - 0.002, t_sk_start, t_sk_end, t_sig_base - 0.002, t_sig_base, t_sig_end, t_pen_exit, total - 0.65, total - 0.12, total):
        ts.add(round(max(0.0, b), 4))
    ts_sorted = sorted(ts)

    for idx, st in enumerate(sig_strokes):
        dash = st["dash"]

        def make_sig_eval(st_=st):
            def _ev(t):
                if t < t_sig_base:
                    return (round(st_["dash"], 1), 0.0)
                local_t = 0.26 + (t - t_sig_base) / sig_time_scale
                off, vis = g.eval_stroke_offset(local_t, st_)
                op = 1.0 if vis else 0.0
                if t >= total - 0.65:
                    if t >= total - 0.12:
                        op, off = 0.0, st_["dash"]
                    else:
                        op *= 1.0 - g.smoothstep((t - (total - 0.65)) / 0.53)
                return (round(off, 1), round(op, 3))
            return _ev

        rules.append(f"""
    .{uid}-sm{idx} {{
      stroke-dasharray: {dash:.1f};
      stroke-dashoffset: {dash:.1f};
      opacity: 0;
      animation: {uid}-smk{idx} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-smk{idx} {{
{g.emit_step_keyframes(ts_sorted, total, make_sig_eval(), prop1="stroke-dashoffset")}
    }}""")

    # 3. Unified Fountain Pen, Shadow, AO, Split-Tine Flex (Blink Main-Thread Locked!)
    pen_kf, sh_kf, ao_kf, tl_kf, tr_kf, gl_kf = [], [], [], [], [], []
    for t in ts_sorted:
        pct = (t / total) * 100.0
        px, py, rot, sx, sy, op, lift, press, tine, gl = eval_combined_pen(t)
        sh_dx = 4.0 + lift * 15.0
        sh_dy = 5.5 + lift * 21.0
        sh_sc = 0.90 + lift * 0.20 + press * 0.06
        sh_op = op * (0.42 - lift * 0.24 + press * 0.14)
        ao_op = op * (1.0 - lift) * (0.28 + press * 0.45)
        ao_sc = 0.72 + press * 0.50
        ls = 0.01 * (t / total)

        pen_kf.append(f"      {pct:.3f}% {{ transform: translate({px:.1f}px, {py:.1f}px) rotate({rot:.1f}deg) scale({sx:.3f}, {sy:.3f}); opacity: {op:.3f}; letter-spacing: {ls:.4f}px; }}")
        sh_kf.append(f"      {pct:.3f}% {{ transform: translate({px + sh_dx:.1f}px, {py + sh_dy:.1f}px) rotate({rot * 0.85:.1f}deg) scale({sh_sc:.3f}); opacity: {sh_op:.3f}; letter-spacing: {ls:.4f}px; }}")
        ao_kf.append(f"      {pct:.3f}% {{ transform: translate({px:.1f}px, {py:.1f}px) scale({ao_sc:.3f}); opacity: {ao_op:.3f}; letter-spacing: {ls:.4f}px; }}")
        tl_kf.append(f"      {pct:.3f}% {{ transform: rotate({tine:.2f}deg); letter-spacing: {ls:.4f}px; }}")
        tr_kf.append(f"      {pct:.3f}% {{ transform: rotate({-tine:.2f}deg); letter-spacing: {ls:.4f}px; }}")
        gl_kf.append(f"      {pct:.3f}% {{ opacity: {gl:.3f}; }}")

    rules.append(f"""
    .{uid}-pen {{ opacity: 0; animation: {uid}-p {total:.2f}s linear infinite; }}
    @keyframes {uid}-p {{
{chr(10).join(pen_kf)}
    }}
    .{uid}-sh {{ opacity: 0; animation: {uid}-s {total:.2f}s linear infinite; }}
    @keyframes {uid}-s {{
{chr(10).join(sh_kf)}
    }}
    .{uid}-ao {{ opacity: 0; animation: {uid}-a {total:.2f}s linear infinite; }}
    @keyframes {uid}-a {{
{chr(10).join(ao_kf)}
    }}
    .{uid}-tl {{ animation: {uid}-tlk {total:.2f}s linear infinite; }}
    @keyframes {uid}-tlk {{
{chr(10).join(tl_kf)}
    }}
    .{uid}-tr {{ animation: {uid}-trk {total:.2f}s linear infinite; }}
    @keyframes {uid}-trk {{
{chr(10).join(tr_kf)}
    }}
    .{uid}-gl {{ opacity: 0; animation: {uid}-glk {total:.2f}s linear infinite; }}
    @keyframes {uid}-glk {{
{chr(10).join(gl_kf)}
    }}
    .{uid}-pulse {{ animation: {uid}-pl 3.2s ease-in-out infinite; }}
    @keyframes {uid}-pl {{ 0%, 100% {{ opacity: 0.48; }} 50% {{ opacity: 1; }} }}
    .{uid}-mono {{
      font-family: ui-monospace, 'SFMono-Regular', Menlo, Monaco, Consolas, monospace;
      font-size: 9.5px;
      letter-spacing: 0.14em;
      fill: {muted};
    }}
    @media (prefers-reduced-motion: reduce) {{
      .{uid}-pen, .{uid}-sh, .{uid}-ao {{ display: none !important; }}
      [class^="{uid}-ink-"], [class^="{uid}-det-"], [class^="{uid}-wc-"], .{uid}-sm0, .{uid}-sm1, .{uid}-sm2 {{
        animation: none !important; stroke-dashoffset: 0 !important; opacity: 1 !important;
      }}
    }}""")

    # ── Assemble SVG Elements ──
    # Watercolor wash layers (grouped by plot, with organic watercolor-edge filter!)
    wash_elems = []
    for witem in sb.washes:
        cls_id = "base" if witem["plot"] == -1 else f"p{witem['plot']}"
        col = wash_colors.get(witem["role"], wash_colors["facade"])
        wash_elems.append(
            f'      <path class="{uid}-wc-{cls_id}" d="{witem["d"]}" fill="{col}" fill-opacity="{witem["op"]:.2f}" />'
        )

    # Hand-inked fountain-pen linework (main silhouette + details + cross-hatching)
    ink_elems = []
    for st in sb.strokes:
        cls_id = "base" if st["plot"] == -1 else f"p{st['plot']}"
        cls_prefix = "ink" if st["kind"] == "main" else "det"
        ink_elems.append(
            f'      <path class="{uid}-{cls_prefix}-{cls_id}" d="{st["d"]}" fill="none" stroke="{ink}" stroke-width="{st["w"]:.2f}" stroke-opacity="{st["op"]:.2f}" stroke-linecap="round" stroke-linejoin="round" />'
        )

    # Signature masks & paths
    sig_mask_defs = []
    sig_main_paths = []
    for idx, st in enumerate(sig_strokes):
        sig_mask_defs.append(f"""    <mask id="{uid}-m{idx}" maskUnits="userSpaceOnUse" x="0" y="0" width="600" height="200">
      <path class="{uid}-sm{idx}" fill="none" stroke="#ffffff" stroke-width="{st['mask_w']:.1f}" stroke-linecap="round" stroke-linejoin="round" d="{st['center_d']}" />
    </mask>""")
        sig_main_paths.append(f'      <path fill="{ink}" mask="url(#{uid}-m{idx})" d="{st["ribbon_d"]}" />')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 440" width="1000" height="440" role="img" aria-label="yeman — Hand-Drawn Fountain-Pen and Watercolor Contribution Skyline ({total_contribs:,} commits)">
  <title>yeman — Hand-Drawn Architectural Contribution Skyline ({total_contribs:,} commits)</title>
  <defs>
    <clipPath id="{uid}-card">
      <rect x="0" y="0" width="1000" height="440" rx="16" />
    </clipPath>
{paper_filter}
    <!-- Authentic Cold-Press Watercolor Wet-Edge Filter -->
    <filter id="{uid}-wc-edge" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="11" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="2.8" xChannelSelector="R" yChannelSelector="G" result="disp"/>
      <feGaussianBlur in="disp" stdDeviation="0.45" />
    </filter>
    <radialGradient id="{uid}-vig" cx="50%" cy="46%" r="72%">
      <stop offset="0%" stop-color="{vig_hi}" stop-opacity="{0.22 if not is_dark else 0.03}" />
      <stop offset="68%" stop-color="{vig_hi}" stop-opacity="0" />
      <stop offset="100%" stop-color="{vig_lo}" stop-opacity="{0.11 if not is_dark else 0.16}" />
    </radialGradient>
    <!-- Soft Feathered Atmospheric Watercolor Sky Washes (Zero Hard Edges!) -->
    <radialGradient id="{uid}-sky1" cx="38%" cy="44%" r="48%">
      <stop offset="0%" stop-color="{sky_a}" stop-opacity="{0.24 if not is_dark else 0.28}" />
      <stop offset="62%" stop-color="{sky_a}" stop-opacity="{0.08 if not is_dark else 0.10}" />
      <stop offset="100%" stop-color="{sky_a}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="{uid}-sky2" cx="72%" cy="40%" r="42%">
      <stop offset="0%" stop-color="{sky_b}" stop-opacity="{0.22 if not is_dark else 0.22}" />
      <stop offset="65%" stop-color="{sky_b}" stop-opacity="{0.06 if not is_dark else 0.08}" />
      <stop offset="100%" stop-color="{sky_b}" stop-opacity="0" />
    </radialGradient>
    <!-- Wet-on-Wet Vertical Watercolor Pigment Gradients -->
    <linearGradient id="{uid}-wf" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{wf_top}"/><stop offset="100%" stop-color="{wf_bot}"/></linearGradient>
    <linearGradient id="{uid}-wh" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{wh_top}"/><stop offset="100%" stop-color="{wh_bot}"/></linearGradient>
    <linearGradient id="{uid}-ws" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{ws_top}"/><stop offset="100%" stop-color="{ws_bot}"/></linearGradient>
    <linearGradient id="{uid}-wp" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{wp_top}"/><stop offset="100%" stop-color="{wp_bot}"/></linearGradient>
    <linearGradient id="{uid}-cu" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E6B68A" />
      <stop offset="52%" stop-color="#C47C52" />
      <stop offset="100%" stop-color="#8A4B2C" />
    </linearGradient>
    <linearGradient id="{uid}-sheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0" />
      <stop offset="48%" stop-color="#FFF4E6" stop-opacity="0.72" />
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0" />
      <animateTransform attributeName="gradientTransform" type="translate" from="-1.4 0" to="1.4 0" dur="5.5s" repeatCount="indefinite" />
    </linearGradient>
{g.pen_defs_markup(uid, dark=is_dark)}
{chr(10).join(sig_mask_defs)}
  </defs>

  <style><![CDATA[
    svg {{ shape-rendering: geometricPrecision; }}
{"".join(rules)}
  ]]></style>

  <g clip-path="url(#{uid}-card)">
    <!-- Archival Cold-Press Watercolor Paper Base -->
    <rect x="0" y="0" width="1000" height="440" fill="{bg}" />
    <rect x="0" y="0" width="1000" height="440" fill="url(#{uid}-vig)" />
    <!-- Feathered Watercolor Sky Atmosphere (blooms gently, zero hard rectangle!) -->
    <ellipse class="{uid}-wc-p0" cx="390" cy="188" rx="340" ry="125" fill="url(#{uid}-sky1)" />
    <ellipse class="{uid}-wc-p10" cx="715" cy="182" rx="280" ry="115" fill="url(#{uid}-sky2)" />
    <rect x="0" y="0" width="1000" height="440" filter="url(#{uid}-tooth)" opacity="{tooth_op}" />

    <!-- Subtle Architectural Margin Rules & Corner Crop Marks -->
    <g stroke="{faint}" stroke-width="0.75" opacity="0.68">
      <line x1="24" y1="30" x2="36" y2="30" /><line x1="30" y1="24" x2="30" y2="36" />
      <line x1="964" y1="30" x2="976" y2="30" /><line x1="970" y1="24" x2="970" y2="36" />
      <line x1="24" y1="410" x2="36" y2="410" /><line x1="30" y1="404" x2="30" y2="416" />
      <line x1="964" y1="410" x2="976" y2="410" /><line x1="970" y1="404" x2="970" y2="416" />
      <line x1="52" y1="54" x2="948" y2="54" opacity="0.32" />
      <line x1="52" y1="386" x2="948" y2="386" opacity="0.32" />
    </g>

    <!-- Header Colophon -->
    <circle class="{uid}-pulse" cx="56" cy="35" r="3.2" fill="{dot_glow}" />
    <text class="{uid}-mono" x="68" y="38.5">YEMAN · INK &amp; WASH SKYLINE · {total_contribs:,} COMMITS</text>
    <text class="{uid}-mono" x="948" y="38.5" text-anchor="end">52 WEEKS · LIVE SKETCH</text>

    <!-- Layer 1: Hand-Painted Translucent Watercolor Washes (blooming organically after ink!) -->
    <g filter="url(#{uid}-wc-edge)">
{chr(10).join(wash_elems)}
    </g>

    <!-- Layer 2: Hand-Inked Fountain-Pen Architectural Linework, Windows & Cross-Hatching -->
    <g>
{chr(10).join(ink_elems)}
    </g>

    <!-- Layer 3: Artist's Handwritten Signature Block (Bottom-Right) -->
    <g transform="translate({sig_tx:.1f}, {sig_ty:.1f}) scale({sig_scale:.3f})">
{chr(10).join(sig_main_paths)}
    </g>
    <!-- Artist's Brushed-Copper Seal Dot -->
    <g transform="translate(940, 352)">
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-cu)" />
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-sheen)" />
    </g>

    <!-- Footer Colophon -->
    <text class="{uid}-mono" x="52" y="410">JAN — DEC · GITHUB.COM/YEMAN-SKER</text>
    <text class="{uid}-mono" x="948" y="410" text-anchor="end">FOUNTAIN PEN &amp; WATERCOLOR · DAILY SYNC</text>

    <!-- Layer 4: Split-Tine Luxury Fountain Pen (sketches skyline live -> hops -> signs yeman!) -->
    <g class="{uid}-sh">
{g.pen_cast_shadow_markup(uid)}
    </g>
    <g class="{uid}-ao">
{g.pen_contact_ao_markup(uid, dark=is_dark)}
    </g>
    <g class="{uid}-pen">
{g.pen_body_markup(uid, ink_color=ink)}
    </g>
  </g>

  <rect x="0.5" y="0.5" width="999" height="439" rx="15.5" fill="none" stroke="{border}" />
</svg>
"""


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/gh-sketch-preview")
    json_src = sys.argv[2] if len(sys.argv) > 2 else "/tmp/yeman-contribs.json"
    out_dir.mkdir(parents=True, exist_ok=True)

    total_contribs, weeks = load_contributions(json_src if Path(json_src).exists() else None)
    light_svg = build_sketch_skyline_svg(total_contribs, weeks, theme="light", uid="skl")
    dark_svg = build_sketch_skyline_svg(total_contribs, weeks, theme="dark", uid="skd")

    (out_dir / "sketch-skyline-light.svg").write_text(light_svg, encoding="utf-8")
    (out_dir / "sketch-skyline-dark.svg").write_text(dark_svg, encoding="utf-8")

    if str(out_dir).startswith("/tmp"):
        preview = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><style>
body {{ margin: 0; padding: 24px; background: #E6E3DC; display: flex; flex-direction: column; gap: 20px; align-items: center; }}
.box {{ width: 980px; border-radius: 16px; overflow: hidden; box-shadow: 0 18px 48px rgba(0,0,0,0.12); }}
.box svg {{ display: block; width: 100%; height: auto; }}
</style></head><body>
<div class="box">{light_svg}</div>
<div class="box">{dark_svg}</div>
</body></html>"""
        (out_dir / "preview.html").write_text(preview, encoding="utf-8")

    print(f"Built hand-sketched skyline-light.svg ({len(light_svg)//1024}KB), skyline-dark.svg ({len(dark_svg)//1024}KB) for {total_contribs} commits -> {out_dir}")


if __name__ == "__main__":
    main()
