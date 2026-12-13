#!/usr/bin/env python3
"""
Master Architectural Ink & Watercolor Skyline Generator (Round 2 — Perspective,
True Stepped Massing, Distinct Ground Storefronts, Clean Depth Overlap & Urban Life)

Transforms Yeman-sker's real 52-week GitHub contribution calendar into a
multi-layered urban-sketcher panorama drawn live by the v17 split-tine fountain pen
and signed `yeman`.

Zero external Python dependencies (Python 3 stdlib only, GitHub Actions ready).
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
    w52 = weeks[-52:] if len(weeks) >= 52 else weeks
    n_plots = 20
    plots = []
    for i in range(n_plots):
        i0 = int(round(i * len(w52) / n_plots))
        i1 = max(i0 + 1, int(round((i + 1) * len(w52) / n_plots)))
        c = sum(d["contributionCount"] for w in w52[i0:i1] for d in w["contributionDays"])
        plots.append({"idx": i, "commits": c})

    max_c = max((p["commits"] for p in plots), default=1) or 1
    sorted_idx = sorted(range(n_plots), key=lambda k: plots[k]["commits"], reverse=True)
    peak_set = set(sorted_idx[:4])
    high_set = set(sorted_idx[4:10])

    landmark_cycle = ["art_deco_spire", "domed_pavilion", "gothic_clock", "stepped_chrysler"]
    high_cycle = ["haussmann_mansion", "industrial_loft", "machiya_atelier", "palazzo_arcade"]
    mid_cycle = ["machiya_shop", "dutch_gable", "courtyard_house"]
    low_cycle = ["viaduct_bridge", "park_trees", "garden_pavilion"]

    li = hi = mi = loi = 0
    for p in plots:
        ratio = (p["commits"] / max_c) ** 0.70 if p["commits"] > 0 else 0.0
        p["ratio"] = ratio
        if p["idx"] in peak_set and p["commits"] > 0:
            p["tier"] = "peak"
            p["archetype"] = landmark_cycle[li % len(landmark_cycle)]
            p["weight"] = 1.28
            li += 1
        elif p["idx"] in high_set and p["commits"] > 0:
            p["tier"] = "high"
            p["archetype"] = high_cycle[hi % len(high_cycle)]
            p["weight"] = 1.10
            hi += 1
        elif ratio >= 0.15:
            p["tier"] = "mid"
            p["archetype"] = mid_cycle[mi % len(mid_cycle)]
            p["weight"] = 0.94
            mi += 1
        else:
            p["tier"] = "low"
            p["archetype"] = low_cycle[loi % len(low_cycle)]
            p["weight"] = 0.84
            loi += 1
    return plots


class SketchBuilder:
    def __init__(self, seed=2026):
        self.rng = random.Random(seed)
        self.strokes = []
        self.washes = []
        self.bg_washes = []
        self.eave_anchors = []  # for delicate urban catenary wires!

    def _j(self, amt):
        return (self.rng.random() - 0.5) * 2.0 * amt

    def add_line(self, x1, y1, x2, y2, w=1.22, op=0.92, overshoot=1.6, jitter=0.48, kind="main", plot=0):
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 0.7:
            return
        ux, uy = dx / dist, dy / dist
        nx, ny = -uy, ux
        ov1 = self.rng.uniform(0.3, 0.95) * overshoot if dist > 9 else overshoot * 0.2
        ov2 = self.rng.uniform(0.3, 0.95) * overshoot if dist > 9 else overshoot * 0.2
        sx = x1 - ux * ov1 + self._j(jitter * 0.32)
        sy = y1 - uy * ov1 + self._j(jitter * 0.32)
        ex = x2 + ux * ov2 + self._j(jitter * 0.32)
        ey = y2 + uy * ov2 + self._j(jitter * 0.32)
        mx = (sx + ex) * 0.5 + nx * self._j(jitter)
        my = (sy + ey) * 0.5 + ny * self._j(jitter)
        d = f"M{sx:.1f},{sy:.1f} Q{mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}"
        steps = max(2, min(6, int(dist / 24) + 2))
        pts = [((1 - s / steps) ** 2 * sx + 2 * (1 - s / steps) * (s / steps) * mx + (s / steps) ** 2 * ex,
                (1 - s / steps) ** 2 * sy + 2 * (1 - s / steps) * (s / steps) * my + (s / steps) ** 2 * ey)
               for s in range(steps + 1)]
        self.strokes.append({
            "pts": pts, "d": d, "w": w, "op": op,
            "kind": kind, "plot": plot, "len": dist + ov1 + ov2,
        })

    def add_double_line(self, x1, y1, x2, y2, w=1.42, op=0.94, overshoot=2.0, plot=0):
        self.add_line(x1, y1, x2, y2, w=w, op=op, overshoot=overshoot, jitter=0.46, kind="main", plot=plot)
        self.add_line(x1 + self._j(0.5), y1 + self._j(0.5), x2 + self._j(0.5), y2 + self._j(0.5),
                      w=w * 0.42, op=op * 0.45, overshoot=overshoot * 1.05, jitter=0.68, kind="detail", plot=plot)

    def add_polyline(self, points, w=1.30, op=0.92, jitter=0.42, kind="main", plot=0):
        if len(points) < 2:
            return
        jpts = [(p[0] + self._j(jitter), p[1] + self._j(jitter)) for p in points]
        cmds = [f"M{jpts[0][0]:.1f},{jpts[0][1]:.1f}"]
        tlen = 0.0
        for i in range(1, len(jpts)):
            p0, p1 = jpts[i - 1], jpts[i]
            mx = (p0[0] + p1[0]) * 0.5 + self._j(jitter * 0.62)
            my = (p0[1] + p1[1]) * 0.5 + self._j(jitter * 0.62)
            cmds.append(f"Q{mx:.1f},{my:.1f} {p1[0]:.1f},{p1[1]:.1f}")
            tlen += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        self.strokes.append({
            "pts": jpts, "d": " ".join(cmds), "w": w, "op": op,
            "kind": kind, "plot": plot, "len": tlen,
        })

    def add_arch(self, cx, base_y, half_w, arch_h, w=0.88, op=0.82, kind="detail", plot=0, pointed=False):
        pts = []
        steps = 8
        for s in range(steps + 1):
            u = s / steps
            if pointed:
                if u <= 0.5:
                    t = u * 2.0
                    px = cx - half_w * (1.0 - t)
                    py = base_y - arch_h * (math.sin(t * math.pi * 0.5) ** 0.82)
                else:
                    t = (u - 0.5) * 2.0
                    px = cx + half_w * t
                    py = base_y - arch_h * (math.cos(t * math.pi * 0.5) ** 0.82)
            else:
                ang = math.pi - math.pi * u
                px = cx + math.cos(ang) * half_w
                py = base_y - math.sin(ang) * arch_h
            pts.append((px, py))
        self.add_polyline(pts, w=w, op=op, jitter=0.20, kind=kind, plot=plot)

    def add_hatch_box(self, x, y, w, h, spacing=4.2, angle_deg=-44.0, stroke_w=0.56, op=0.48, plot=0, cross=False):
        if w < 2.2 or h < 3.5:
            return
        angles = (angle_deg, angle_deg + 78.0) if cross else (angle_deg,)
        for a_idx, ang in enumerate(angles):
            sp = spacing * (1.35 if a_idx == 1 else 1.0)
            rad = math.radians(ang)
            dx, dy = math.cos(rad), math.sin(rad)
            nx, ny = -dy, dx
            corners = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
            projs = [cx * nx + cy * ny for cx, cy in corners]
            cur = min(projs) + 1.0
            p_max = max(projs) - 1.0
            while cur <= p_max:
                hits = []
                if abs(ny) > 1e-6:
                    for ex in (x, x + w):
                        ey = (cur - nx * ex) / ny
                        if y - 0.1 <= ey <= y + h + 0.1:
                            hits.append((ex, ey))
                if abs(nx) > 1e-6:
                    for ey in (y, y + h):
                        ex = (cur - ny * ey) / nx
                        if x - 0.1 <= ex <= x + w + 0.1:
                            hits.append((ex, ey))
                if len(hits) >= 2:
                    hits.sort()
                    p0, p1 = hits[0], hits[-1]
                    if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 2.4:
                        self.add_line(
                            p0[0], p0[1], p1[0], p1[1],
                            w=stroke_w, op=op * (0.70 if a_idx == 1 else 1.0) * self.rng.uniform(0.84, 1.06),
                            overshoot=0.45, jitter=0.25, kind="hatch", plot=plot
                        )
                cur += sp * self.rng.uniform(0.90, 1.12)

    def add_wash_poly(self, pts, role="facade", op=0.55, plot=0, bleed=1.3, bg=False):
        if len(pts) < 3:
            return
        wpts = []
        n = len(pts)
        for i in range(n):
            p0, p1 = pts[i], pts[(i + 1) % n]
            wpts.append((p0[0] + self._j(bleed), p0[1] + self._j(bleed)))
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 22:
                wpts.append(((p0[0] + p1[0]) * 0.5 + self._j(bleed * 1.1),
                             (p0[1] + p1[1]) * 0.5 + self._j(bleed * 1.1)))
        cmds = [f"M{wpts[0][0]:.1f},{wpts[0][1]:.1f}"] + [f"L{p[0]:.1f},{p[1]:.1f}" for p in wpts[1:]] + ["Z"]
        item = {"d": " ".join(cmds), "role": role, "op": op, "plot": plot}
        (self.bg_washes if bg else self.washes).append(item)

    def add_masonry_ticks(self, x, top_y, front_w, h, plot):
        """Subtle hand-drawn stone quoin / masonry course ticks so walls feel tactile & sketched."""
        for _ in range(max(2, int(h / 36))):
            ty = top_y + self.rng.uniform(14, max(18, h - 22))
            tx = x + (2.0 if self.rng.random() < 0.55 else front_w - 8.0)
            self.add_line(tx, ty, tx + self.rng.uniform(4.0, 6.5), ty, w=0.48, op=0.42, overshoot=0.1, jitter=0.12, kind="detail", plot=plot)

    def add_painterly_volume(self, x, top_y, front_w, h, side_w, facade_role, shadow_role, is_peak, plot, draw_top_edge=True):
        """
        True eye-level perspective volume!
        - Right flank roof slopes gently DOWNWARD (+side_dy) toward eye-level horizon — ZERO upward shark-fin!
        - Leaves a 2.2px sunlit raw-paper highlight on the left edge!
        - Applies subtle wet-on-wet lower-right watercolor glaze + hand-inked contours & cross-hatching!
        """
        base_y = top_y + h
        # Eye-level perspective: tall rooflines slope softly DOWNWARD on the receding right flank!
        side_dy_top = min(4.5, max(1.4, (base_y - top_y) * 0.032))
        hl = 2.2

        # Watercolor washes (sunlit paper highlight left edge + wet-on-wet lower-right glaze + deep shadow flank)
        self.add_wash_poly([(x + hl, top_y + 1), (x + front_w, top_y), (x + front_w, base_y), (x + hl, base_y)],
                           role=facade_role, op=0.60 if is_peak else 0.48, plot=plot, bleed=1.3)
        self.add_wash_poly([(x + front_w * 0.45, top_y + h * 0.42), (x + front_w, top_y + h * 0.25),
                            (x + front_w, base_y), (x + front_w * 0.16, base_y)],
                           role=shadow_role, op=0.15 if is_peak else 0.12, plot=plot, bleed=2.0)
        if side_w > 2.5:
            self.add_wash_poly([(x + front_w, top_y), (x + front_w + side_w, top_y + side_dy_top),
                                (x + front_w + side_w, base_y), (x + front_w, base_y)],
                               role=shadow_role, op=0.66 if is_peak else 0.56, plot=plot, bleed=1.1)

        # Primary hand-inked structural contours
        self.add_double_line(x, base_y, x, top_y, w=1.45, plot=plot)
        self.add_double_line(x + front_w, base_y, x + front_w, top_y, w=1.45, plot=plot)
        if draw_top_edge:
            self.add_double_line(x - 1.8, top_y, x + front_w + 1.8, top_y, w=1.50, plot=plot)
        if side_w > 2.5:
            self.add_line(x + front_w + side_w, base_y, x + front_w + side_w, top_y + side_dy_top, w=1.10, op=0.85, plot=plot)
            self.add_line(x + front_w, top_y, x + front_w + side_w, top_y + side_dy_top, w=1.18, op=0.88, plot=plot)
            # Signature cross-hatching inside true perspective flank!
            self.add_hatch_box(x + front_w + 0.8, top_y + side_dy_top + 1.5, side_w - 1.6, h - side_dy_top - 3.5,
                               spacing=3.8 if is_peak else 4.5, angle_deg=-44.0,
                               stroke_w=0.56, op=0.54 if is_peak else 0.44, plot=plot, cross=is_peak)

        # Subtle cornice molding & masonry texture ticks
        self.add_line(x - 1.4, top_y + 4.0, x + front_w + 1.4, top_y + 4.0, w=0.82, op=0.78, kind="detail", plot=plot)
        self.add_hatch_box(x + 1.5, top_y + 4.2, front_w - 3.0, 4.8, spacing=3.6, angle_deg=-50.0, stroke_w=0.48, op=0.36, plot=plot)
        self.add_masonry_ticks(x, top_y, front_w, h, plot)

    def add_windows(self, x, y, w, h, cols, rows, style="rect", plot=0):
        """Disciplined architectural fenestration — ZERO missing-tooth gaps!"""
        if cols <= 0 or rows <= 0 or w < 10 or h < 12:
            return
        pad_x = max(3.6, w * 0.12)
        pad_y = max(3.8, h * 0.06)
        iw, ih = w - 2 * pad_x, h - 2 * pad_y
        if iw <= 4 or ih <= 4:
            return
        cw, rh = iw / cols, ih / rows
        ww = min(6.6 if style == "atelier" else 5.5, cw * 0.58)
        wh = min(11.2 if style in ("french", "atelier", "lancet") else 8.5, rh * 0.62)

        for r in range(rows):
            for c in range(cols):
                wx = x + pad_x + c * cw + (cw - ww) * 0.5
                wy = y + pad_y + r * rh + (rh - wh) * 0.5
                # Vary warm glowing panes vs cool recessed glass (never skip a window!)
                roll = self.rng.random()
                pane_role = "win_lit" if roll < 0.28 else ("win_warm" if roll < 0.42 else "win_dark")
                pane_op = 0.72 if pane_role == "win_lit" else (0.45 if pane_role == "win_warm" else 0.36)
                self.add_wash_poly(
                    [(wx, wy + (1.4 if style in ("arched", "lancet") else 0)),
                     (wx + ww, wy + (1.4 if style in ("arched", "lancet") else 0)),
                     (wx + ww, wy + wh), (wx, wy + wh)],
                    role=pane_role, op=pane_op, plot=plot, bleed=0.42
                )
                if style in ("arched", "lancet"):
                    ah = ww * (0.68 if style == "lancet" else 0.48)
                    self.add_arch(wx + ww * 0.5, wy + ah, ww * 0.5, ah, w=0.72, op=0.78, kind="detail", plot=plot, pointed=(style == "lancet"))
                    self.add_line(wx, wy + ah - 0.3, wx, wy + wh, w=0.70, op=0.76, overshoot=0.32, jitter=0.14, kind="detail", plot=plot)
                    self.add_line(wx + ww, wy + ah - 0.3, wx + ww, wy + wh, w=0.64, op=0.68, overshoot=0.32, jitter=0.14, kind="detail", plot=plot)
                    self.add_line(wx - 1.1, wy + wh, wx + ww + 1.1, wy + wh, w=0.92, op=0.84, overshoot=0.38, jitter=0.12, kind="detail", plot=plot)
                    if ww >= 4.4:
                        self.add_line(wx + ww * 0.5, wy + ah * 0.45, wx + ww * 0.5, wy + wh, w=0.42, op=0.50, overshoot=0.08, jitter=0.08, kind="detail", plot=plot)
                else:
                    self.add_line(wx - 0.8, wy, wx + ww + 0.8, wy, w=0.82, op=0.80, overshoot=0.32, jitter=0.12, kind="detail", plot=plot)
                    self.add_line(wx, wy, wx, wy + wh, w=0.70, op=0.76, overshoot=0.36, jitter=0.14, kind="detail", plot=plot)
                    self.add_line(wx + ww, wy, wx + ww, wy + wh, w=0.64, op=0.66, overshoot=0.36, jitter=0.14, kind="detail", plot=plot)
                    self.add_line(wx - 1.1, wy + wh, wx + ww + 1.1, wy + wh, w=0.95, op=0.86, overshoot=0.40, jitter=0.12, kind="detail", plot=plot)
                    if style in ("french", "atelier"):
                        self.add_line(wx + ww * 0.5, wy, wx + ww * 0.5, wy + wh, w=0.44, op=0.54, overshoot=0.08, jitter=0.08, kind="detail", plot=plot)
                        self.add_line(wx, wy + wh * 0.52, wx + ww, wy + wh * 0.52, w=0.44, op=0.54, overshoot=0.08, jitter=0.08, kind="detail", plot=plot)
                    if style == "french":
                        self.add_line(wx - 1.3, wy + wh - 2.5, wx + ww + 1.3, wy + wh - 2.5, w=0.56, op=0.66, overshoot=0.18, jitter=0.10, kind="detail", plot=plot)

    def add_ground_storefront(self, x, base_y, front_w, plinth_h, kind, plot):
        """Distinct street-level architectural storefronts by typology!"""
        py = base_y - plinth_h
        self.add_line(x - 1.4, py, x + front_w + 1.4, py, w=1.06, op=0.88, overshoot=1.0, kind="detail", plot=plot)

        if kind == "arcade":
            count = 3 if front_w > 40 else (2 if front_w > 26 else 1)
            aw = front_w / count
            for k in range(count):
                acx = x + (k + 0.5) * aw
                hw = min(aw * 0.34, 6.2)
                ah = min(plinth_h * 0.36, 6.5)
                ay = base_y - plinth_h * 0.44
                self.add_wash_poly([(acx - hw, ay), (acx, ay - ah), (acx + hw, ay), (acx + hw, base_y), (acx - hw, base_y)],
                                   role="vault", op=0.44, plot=plot, bleed=0.35)
                self.add_arch(acx, ay, hw, ah, w=0.90, op=0.86, kind="detail", plot=plot)
                self.add_line(acx - hw, ay, acx - hw, base_y, w=0.82, op=0.82, overshoot=0.25, kind="detail", plot=plot)
                self.add_line(acx + hw, ay, acx + hw, base_y, w=0.82, op=0.82, overshoot=0.25, kind="detail", plot=plot)

        elif kind == "cafe_awning":
            # Parisian café striped canvas awning + warm glowing display window + central door!
            aw_h = 5.5
            self.add_wash_poly([(x - 2, py + 1), (x + front_w + 2, py + 1), (x + front_w + 3.5, py + 1 + aw_h), (x - 3.5, py + 1 + aw_h)],
                               role="awning", op=0.78, plot=plot, bleed=0.6)
            self.add_polyline([(x - 2, py + 1), (x + front_w + 2, py + 1), (x + front_w + 3.5, py + 1 + aw_h),
                               (x - 3.5, py + 1 + aw_h), (x - 2, py + 1)], w=0.92, plot=plot)
            for sx in range(int(x), int(x + front_w), 5):
                self.add_line(sx, py + 1, sx, py + 1 + aw_h, w=0.48, op=0.58, overshoot=0.0, kind="detail", plot=plot)
            # Warm glowing café interior windows below awning
            self.add_wash_poly([(x + 3.5, py + aw_h + 2), (x + front_w - 3.5, py + aw_h + 2),
                                (x + front_w - 3.5, base_y - 1), (x + 3.5, base_y - 1)], role="win_lit", op=0.48, plot=plot, bleed=0.4)
            self.add_line(x + front_w * 0.5, py + aw_h + 1, x + front_w * 0.5, base_y, w=0.85, op=0.82, kind="detail", plot=plot)
            self.add_line(x + 3.5, py + aw_h + 2, x + 3.5, base_y, w=0.75, op=0.75, kind="detail", plot=plot)
            self.add_line(x + front_w - 3.5, py + aw_h + 2, x + front_w - 3.5, base_y, w=0.75, op=0.75, kind="detail", plot=plot)

        elif kind == "loft_shop":
            # Industrial iron-framed square shopfront panes!
            self.add_wash_poly([(x + 3, py + 3), (x + front_w - 3, py + 3), (x + front_w - 3, base_y - 1), (x + 3, base_y - 1)],
                               role="win_warm", op=0.42, plot=plot, bleed=0.4)
            self.add_polyline([(x + 3, base_y), (x + 3, py + 3), (x + front_w - 3, py + 3), (x + front_w - 3, base_y)], w=0.88, plot=plot)
            for frac in (0.35, 0.68):
                self.add_line(x + front_w * frac, py + 3, x + front_w * frac, base_y, w=0.72, op=0.76, kind="detail", plot=plot)
            self.add_line(x + 3, py + plinth_h * 0.45, x + front_w - 3, py + plinth_h * 0.45, w=0.58, op=0.66, kind="detail", plot=plot)

        elif kind == "machiya":
            # Japanese timber eave + warm noren curtain + vertical koushi sliding lattice!
            self.add_wash_poly([(x - 2.5, py), (x + front_w + 2.5, py), (x + front_w + 4.5, py + 5.5), (x - 4.5, py + 5.5)],
                               role="peak_roof", op=0.70, plot=plot, bleed=0.6)
            self.add_polyline([(x - 3, py), (x + front_w + 3, py), (x + front_w + 4.5, py + 5.5), (x - 4.5, py + 5.5), (x - 3, py)], w=0.96, plot=plot)
            # Warm shoji glow behind timber lattice
            self.add_wash_poly([(x + 3, py + 6), (x + front_w - 3, py + 6), (x + front_w - 3, base_y), (x + 3, base_y)],
                               role="win_lit", op=0.46, plot=plot, bleed=0.4)
            # Hanging split noren curtain in center!
            nx1, nx2 = x + front_w * 0.28, x + front_w * 0.72
            self.add_wash_poly([(nx1, py + 6), (nx2, py + 6), (nx2, py + 12.5), (nx1, py + 12.5)], role="noren", op=0.82, plot=plot, bleed=0.3)
            self.add_polyline([(nx1, py + 6), (nx1, py + 12.5), (nx2, py + 12.5), (nx2, py + 6)], w=0.72, op=0.82, kind="detail", plot=plot)
            self.add_line((nx1 + nx2) * 0.5, py + 6.5, (nx1 + nx2) * 0.5, py + 12.5, w=0.52, op=0.72, kind="detail", plot=plot)
            for lx in range(int(x + 4), int(x + front_w - 3), 4):
                self.add_line(lx, py + 6, lx, base_y, w=0.48, op=0.60, overshoot=0.05, kind="detail", plot=plot)

    def add_sketch_tree(self, cx, base_y, height, plot):
        trunk_top = base_y - height * 0.46
        puffs = [
            (-height * 0.24, -height * 0.62, height * 0.28, height * 0.23, "foliage", 0.56),
            (height * 0.20, -height * 0.65, height * 0.29, height * 0.24, "foliage_dark", 0.50),
            (0.0, -height * 0.84, height * 0.28, height * 0.23, "foliage", 0.60),
        ]
        for ox, oy, rx, ry, role, op in puffs:
            cpts = [(cx + ox + math.cos(2 * math.pi * k / 9) * rx,
                     base_y + oy + math.sin(2 * math.pi * k / 9) * ry) for k in range(9)]
            self.add_wash_poly(cpts, role=role, op=op, plot=plot, bleed=2.2)
        self.add_line(cx - 1.2, base_y, cx - 0.4, trunk_top, w=1.18, op=0.86, overshoot=0.3, kind="detail", plot=plot)
        self.add_line(cx + 1.3, base_y, cx + 1.0, trunk_top + 2, w=0.92, op=0.80, overshoot=0.3, kind="detail", plot=plot)
        self.add_line(cx, trunk_top + 2, cx - height * 0.16, trunk_top - height * 0.17, w=0.72, op=0.72, overshoot=0.2, kind="detail", plot=plot)
        self.add_line(cx + 0.5, trunk_top + 3, cx + height * 0.17, trunk_top - height * 0.15, w=0.72, op=0.72, overshoot=0.2, kind="detail", plot=plot)
        canopy = [
            (cx - height * 0.38, base_y - height * 0.48), (cx - height * 0.46, base_y - height * 0.66),
            (cx - height * 0.28, base_y - height * 0.88), (cx - height * 0.05, base_y - height * 1.04),
            (cx + height * 0.22, base_y - height * 0.96), (cx + height * 0.44, base_y - height * 0.78),
            (cx + height * 0.46, base_y - height * 0.55), (cx + height * 0.26, base_y - height * 0.44),
        ]
        self.add_polyline(canopy, w=0.90, op=0.82, jitter=1.1, kind="detail", plot=plot)
        self.add_hatch_box(cx + 2, base_y - height * 0.72, height * 0.34, height * 0.24, spacing=4.2, angle_deg=-38.0, stroke_w=0.46, op=0.40, plot=plot)

    def add_streetlamp(self, lx, base_y, plot):
        top_y = base_y - 25.0
        self.add_line(lx, base_y, lx, top_y, w=0.90, op=0.86, overshoot=0.3, jitter=0.18, kind="detail", plot=plot)
        self.add_line(lx - 2.2, base_y, lx + 2.2, base_y, w=1.25, op=0.88, overshoot=0.2, kind="detail", plot=plot)
        self.add_polyline([(lx, top_y + 2), (lx + 3.5, top_y - 2.5), (lx + 6.5, top_y + 0.5)], w=0.76, op=0.82, jitter=0.14, kind="detail", plot=plot)
        self.add_wash_poly([(lx + 4.0, top_y + 0.5), (lx + 9.0, top_y + 0.5), (lx + 8.2, top_y + 5.5), (lx + 4.8, top_y + 5.5)], role="win_lit", op=0.90, plot=plot, bleed=1.3)

    def draw_distant_skyline(self, x_start, x_end, base_y):
        bg_specs = [
            (116, 44, 78, "spire"), (204, 52, 64, "gable"),
            (376, 56, 88, "dome"),  (462, 46, 70, "flat"),
            (612, 58, 102, "spire"), (796, 50, 78, "gable"),
        ]
        for bx, bw, bh, shape in bg_specs:
            ty = base_y - bh
            if shape == "spire":
                pts = [(bx, base_y), (bx, ty + 18), (bx + bw * 0.26, ty + 18),
                       (bx + bw * 0.5, ty - 16), (bx + bw * 0.74, ty + 18),
                       (bx + bw, ty + 18), (bx + bw, base_y)]
            elif shape == "dome":
                pts = [(bx, base_y), (bx, ty + 16), (bx + bw * 0.18, ty + 16),
                       (bx + bw * 0.35, ty), (bx + bw * 0.65, ty),
                       (bx + bw * 0.82, ty + 16), (bx + bw, ty + 16), (bx + bw, base_y)]
            elif shape == "gable":
                pts = [(bx, base_y), (bx, ty + 12), (bx + bw * 0.5, ty - 6),
                       (bx + bw, ty + 12), (bx + bw, base_y)]
            else:
                pts = [(bx, base_y), (bx, ty), (bx + bw, ty), (bx + bw, base_y)]
            pi = max(0, min(19, int((bx - x_start) / ((x_end - x_start) / 20))))
            self.add_wash_poly(pts, role="distant", op=0.22, plot=pi, bleed=2.4, bg=True)

    def draw_building(self, plot_idx, x, base_y, slot_w, h, archetype, tier):
        """
        Draws each building cleanly inside its slot (`front_w + side_w <= slot_w * 0.96`)
        so shadow flanks NEVER accidentally bleed across the next neighbor's facade!
        """
        is_peak = (tier == "peak")
        side_w = max(6.5, min(11.5, slot_w * 0.20))
        front_w = slot_w * 0.74 if is_peak else slot_w * 0.72
        top_y = base_y - h

        facade_role = "peak_lit" if is_peak else ("high_lit" if tier == "high" else "facade")
        shadow_role = "peak_shadow" if is_peak else "shadow"
        roof_role = "peak_roof" if is_peak else "roof"

        # ── Low-activity intimate streetscape ──
        if archetype in ("viaduct_bridge", "park_trees", "garden_pavilion"):
            wall_h = max(21.0, min(33.0, h))
            wy = base_y - wall_h
            fw = slot_w * 0.88
            if archetype == "viaduct_bridge":
                self.add_wash_poly([(x, wy), (x + fw, wy), (x + fw, base_y), (x, base_y)], role="facade", op=0.46, plot=plot_idx)
                self.add_double_line(x - 2, wy, x + fw + 2, wy, w=1.40, plot=plot_idx)
                self.add_line(x - 1, wy + 3.8, x + fw + 1, wy + 3.8, w=0.78, op=0.74, kind="detail", plot=plot_idx)
                self.add_line(x, base_y, x, wy, w=1.22, plot=plot_idx)
                self.add_line(x + fw, base_y, x + fw, wy, w=1.22, plot=plot_idx)
                n_a = 2
                aw = fw / n_a
                for k in range(n_a):
                    acx = x + (k + 0.5) * aw
                    hw = aw * 0.34
                    ay = base_y - wall_h * 0.38
                    self.add_wash_poly([(acx - hw, ay), (acx, ay - hw * 0.9), (acx + hw, ay), (acx + hw, base_y), (acx - hw, base_y)], role="vault", op=0.40, plot=plot_idx, bleed=0.35)
                    self.add_arch(acx, ay, hw, hw * 0.9, w=0.92, op=0.86, kind="detail", plot=plot_idx)
                    self.add_line(acx - hw, ay, acx - hw, base_y, w=0.82, op=0.82, kind="detail", plot=plot_idx)
                    self.add_line(acx + hw, ay, acx + hw, base_y, w=0.82, op=0.82, kind="detail", plot=plot_idx)
                self.add_streetlamp(x + fw * 0.16, wy, plot_idx)
            elif archetype == "park_trees":
                low_h = 15.0
                ly = base_y - low_h
                self.add_wash_poly([(x, ly), (x + fw, ly), (x + fw, base_y), (x, base_y)], role="facade", op=0.42, plot=plot_idx)
                self.add_line(x, base_y, x, ly, w=1.18, plot=plot_idx)
                self.add_line(x - 1, ly, x + fw + 1, ly, w=1.32, plot=plot_idx)
                self.add_line(x + fw, base_y, x + fw, ly, w=1.18, plot=plot_idx)
                self.add_hatch_box(x + fw * 0.55, ly + 2, fw * 0.42, low_h - 3, spacing=4.2, plot=plot_idx)
                self.add_sketch_tree(x + fw * 0.46, ly + 2, height=41.0, plot=plot_idx)
                if plot_idx % 2 == 0:
                    self.add_streetlamp(x + fw * 0.84, base_y, plot_idx)
            else:
                self.add_wash_poly([(x + 3, wy + 2), (x + fw - 3, wy + 2), (x + fw - 3, base_y), (x + 3, base_y)], role="facade", op=0.42, plot=plot_idx)
                py = wy - 13.0
                self.add_wash_poly([(x - 4, wy + 2), (x + fw * 0.5, py), (x + fw + 4, wy + 2)], role="roof", op=0.62, plot=plot_idx)
                self.add_polyline([(x - 5, wy + 3), (x + fw * 0.28, wy - 4), (x + fw * 0.5, py),
                                   (x + fw * 0.72, wy - 4), (x + fw + 5, wy + 3)], w=1.42, plot=plot_idx)
                self.add_line(x - 3, wy + 3, x + fw + 3, wy + 3, w=1.12, plot=plot_idx)
                for frac in (0.14, 0.38, 0.62, 0.86):
                    self.add_line(x + fw * frac, wy + 3, x + fw * frac, base_y, w=0.86, op=0.82, kind="detail", plot=plot_idx)
                self.add_hatch_box(x + 4, wy + 4, fw - 8, 5.0, spacing=3.8, plot=plot_idx)
            return

        plinth_h = 19.0 if h > 64 else 15.0

        # ═══════════════════════════════════════════════════════════════════════
        # HERO LANDMARKS — TRUE SCULPTED / STEPPED ARCHITECTURAL MASSING!
        # ═══════════════════════════════════════════════════════════════════════
        if archetype in ("art_deco_spire", "stepped_chrysler"):
            # 1. Wider Rusticated Stone Podium Base (bottom 26% of height)
            pod_h = max(36.0, h * 0.27)
            pod_y = base_y - pod_h
            self.add_painterly_volume(x, pod_y, front_w, pod_h, side_w, facade_role, shadow_role, is_peak, plot_idx)
            self.add_ground_storefront(x, base_y, front_w, plinth_h, "arcade", plot_idx)
            self.add_windows(x, pod_y + 6, front_w, max(12, pod_h - plinth_h - 8), cols=3, rows=1, style="rect", plot=plot_idx)

            # 2. Stepped-Back Mid Tower Shaft (narrower by 14% — true 1930s skyscraper silhouette!)
            sh_inset = front_w * 0.08
            sh_x = x + sh_inset
            sh_w = front_w - 2 * sh_inset
            sh_h = h - pod_h
            sh_y = pod_y - sh_h
            self.add_painterly_volume(sh_x, sh_y, sh_w, sh_h, side_w * 0.82, facade_role, shadow_role, is_peak, plot_idx)
            for frac in (0.26, 0.50, 0.74):
                px = sh_x + sh_w * frac
                self.add_line(px, sh_y + 6, px, pod_y - 2, w=0.68, op=0.64, overshoot=0.4, kind="detail", plot=plot_idx)
            self.add_windows(sh_x, sh_y + 8, sh_w, max(20, sh_h - 12), cols=3, rows=max(3, int(sh_h / 19)), style="rect", plot=plot_idx)

            # 3. Terracotta/Copper Crown + Stepped Spire or Chrysler Sunburst Arch!
            c1_w = sh_w * 0.68
            c1_x = sh_x + (sh_w - c1_w) * 0.5
            c1_h = 20.0
            c1_y = sh_y - c1_h
            self.add_painterly_volume(c1_x, c1_y, c1_w, c1_h, side_w * 0.55, roof_role, shadow_role, is_peak, plot_idx)
            if archetype == "stepped_chrysler":
                # Iconic 3-ring Chrysler sunburst crown!
                cx = sh_x + sh_w * 0.5
                for r_w, r_h, op_r in ((c1_w * 0.46, 15.0, 0.78), (c1_w * 0.34, 11.0, 0.65), (c1_w * 0.22, 7.0, 0.55)):
                    apts = [(cx + math.cos(math.pi - math.pi * k / 10) * r_w, c1_y - math.sin(math.pi - math.pi * k / 10) * r_h) for k in range(11)]
                    self.add_wash_poly(apts, role=roof_role, op=op_r, plot=plot_idx, bleed=0.6)
                    self.add_polyline(apts, w=1.18 if r_h == 15.0 else 0.75, op=0.88, jitter=0.22, kind="main" if r_h == 15.0 else "detail", plot=plot_idx)
                self.add_line(cx, c1_y - 15.0, cx, c1_y - 36.0, w=1.28, overshoot=0.3, plot=plot_idx)
            else:
                c2_w = c1_w * 0.46
                c2_x = sh_x + (sh_w - c2_w) * 0.5
                c2_y = c1_y - 11.0
                self.add_wash_poly([(c2_x, c2_y), (c2_x + c2_w, c2_y), (c2_x + c2_w, c1_y), (c2_x, c1_y)], role=roof_role, op=0.82, plot=plot_idx)
                self.add_polyline([(c2_x, c1_y), (c2_x, c2_y), (c2_x + c2_w, c2_y), (c2_x + c2_w, c1_y)], w=1.15, plot=plot_idx)
                self.add_line(sh_x + sh_w * 0.5, c2_y, sh_x + sh_w * 0.5, c2_y - 24.0, w=1.25, overshoot=0.3, plot=plot_idx)
            return

        if archetype == "gothic_clock":
            # Medieval / Alpine Town-Hall Belfry: buttressed shaft + projecting corbeled clock gallery + steep spire!
            # 1. Main tapered shaft
            self.add_painterly_volume(x + 2, top_y + 28, front_w - 4, h - 28, side_w * 0.85, facade_role, shadow_role, is_peak, plot_idx, draw_top_edge=False)
            self.add_ground_storefront(x + 2, base_y, front_w - 4, plinth_h, "arcade", plot_idx)
            self.add_windows(x + 2, top_y + 34, front_w - 4, max(20, h - plinth_h - 38), cols=2, rows=max(2, int((h - 56) / 22)), style="lancet", plot=plot_idx)

            # 2. Projecting Corbeled Clock Gallery (wider than shaft below!)
            gal_y = top_y
            gal_h = 28.0
            self.add_painterly_volume(x - 1, gal_y, front_w + 2, gal_h, side_w * 0.92, facade_role, shadow_role, is_peak, plot_idx)
            # Corbel stone brackets under gallery overhang (including right side flank!)
            for bx in range(int(x), int(x + front_w + 1), 6):
                self.add_line(bx, gal_y + gal_h, bx, gal_y + gal_h + 3.8, w=0.65, op=0.75, overshoot=0.0, kind="detail", plot=plot_idx)
            self.add_line(x + front_w + 1 + side_w * 0.92, gal_y + gal_h, x + front_w - 2 + side_w * 0.85, gal_y + gal_h + 4.5, w=0.88, op=0.82, overshoot=0.1, kind="detail", plot=plot_idx)
            # Ornate Clock Medallion
            rx_mid = x + front_w * 0.5
            cy = gal_y + 14.5
            cr = min(8.8, front_w * 0.24)
            cpts = [(rx_mid + math.cos(2 * math.pi * k / 16) * cr, cy + math.sin(2 * math.pi * k / 16) * cr) for k in range(17)]
            self.add_wash_poly(cpts, role="win_lit", op=0.52, plot=plot_idx, bleed=0.4)
            self.add_polyline(cpts, w=1.05, op=0.88, jitter=0.18, kind="detail", plot=plot_idx)
            for htick in range(0, 12, 3):
                ang = math.radians(htick * 30 - 90)
                self.add_line(rx_mid + math.cos(ang) * cr * 0.70, cy + math.sin(ang) * cr * 0.70,
                              rx_mid + math.cos(ang) * cr * 0.94, cy + math.sin(ang) * cr * 0.94,
                              w=0.62, op=0.80, overshoot=0.05, kind="detail", plot=plot_idx)
            self.add_line(rx_mid, cy, rx_mid, cy - cr * 0.60, w=0.90, op=0.88, overshoot=0.1, kind="detail", plot=plot_idx)
            self.add_line(rx_mid, cy, rx_mid + cr * 0.50, cy + cr * 0.22, w=0.90, op=0.88, overshoot=0.1, kind="detail", plot=plot_idx)

            # 3. Steep 3D Hipped Gothic Spire Roof (connects cleanly to right-flank eave!)
            roof_h = 34.0
            apex_x, apex_y = rx_mid, gal_y - roof_h
            self.add_wash_poly([(x - 3, gal_y), (apex_x, apex_y), (x + front_w + 3, gal_y)], role=roof_role, op=0.80, plot=plot_idx)
            self.add_wash_poly([(x + front_w + 1, gal_y), (apex_x, apex_y), (x + front_w + 1 + side_w * 0.92, gal_y + 2.5)], role=shadow_role, op=0.72, plot=plot_idx)
            self.add_polyline([(x - 4, gal_y + 1), (apex_x, apex_y), (x + front_w + 3, gal_y + 1)], w=1.45, plot=plot_idx)
            self.add_line(apex_x, apex_y, x + front_w + 1 + side_w * 0.92, gal_y + 2.5, w=1.15, op=0.88, plot=plot_idx)
            self.add_line(apex_x, apex_y, apex_x, apex_y - 14.0, w=1.18, overshoot=0.25, plot=plot_idx)
            self.add_line(apex_x - 3.8, apex_y - 8, apex_x + 3.8, apex_y - 8, w=0.72, op=0.80, overshoot=0.15, kind="detail", plot=plot_idx)
            return

        if archetype == "domed_pavilion":
            # Renaissance / Parisian Domed Pavilion: Warm Ivory Limestone Body + Oxidized Verdigris-Copper Cupola!
            self.add_painterly_volume(x, top_y, front_w, h, side_w, "limestone", "shadow", is_peak, plot_idx)
            self.add_ground_storefront(x, base_y, front_w, plinth_h, "arcade", plot_idx)
            # Double classical pilasters framing gallery
            self.add_line(x + 4.2, top_y + 7, x + 4.2, base_y - plinth_h, w=0.70, op=0.65, kind="detail", plot=plot_idx)
            self.add_line(x + front_w - 4.2, top_y + 7, x + front_w - 4.2, base_y - plinth_h, w=0.70, op=0.65, kind="detail", plot=plot_idx)
            self.add_windows(x + 2, top_y + 10, front_w - 4, max(24, h - plinth_h - 14), cols=3, rows=max(3, int((h - 32) / 21)), style="arched", plot=plot_idx)
            # Cylindrical clerestory drum
            drum_w = front_w * 0.78
            drum_x = x + (front_w - drum_w) * 0.5
            drum_y = top_y - 16.0
            self.add_wash_poly([(drum_x, drum_y), (drum_x + drum_w, drum_y), (drum_x + drum_w, top_y), (drum_x, top_y)], role="limestone", op=0.68, plot=plot_idx)
            self.add_polyline([(drum_x, top_y), (drum_x, drum_y), (drum_x + drum_w, drum_y), (drum_x + drum_w, top_y)], w=1.22, plot=plot_idx)
            for df in (0.24, 0.50, 0.76):
                self.add_arch(drum_x + drum_w * df, drum_y + 11.5, 2.5, 4.2, w=0.66, op=0.74, kind="detail", plot=plot_idx)
            # Classical triangular pediment resting in front of drum base
            self.add_polyline([(x - 2, top_y), (x + front_w * 0.5, top_y - 9.5), (x + front_w + 2, top_y)], w=1.22, plot=plot_idx)
            # Ribbed oxidized-verdigris copper cupola dome + lantern + finial!
            dcx = x + front_w * 0.5
            dr = drum_w * 0.50
            dome_pts = [(dcx + math.cos(math.pi - math.pi * k / 12) * dr,
                         drum_y - math.sin(math.pi - math.pi * k / 12) * dr * 1.18) for k in range(13)]
            self.add_wash_poly(dome_pts, role="verdigris", op=0.82, plot=plot_idx)
            self.add_polyline(dome_pts, w=1.42, jitter=0.28, plot=plot_idx)
            for rib in (-0.42, -0.14, 0.14, 0.42):
                self.add_polyline([(dcx + rib * dr * 0.9, drum_y), (dcx + rib * dr * 0.58, drum_y - dr * 0.72), (dcx, drum_y - dr * 1.18)],
                                  w=0.64, op=0.68, jitter=0.16, kind="detail", plot=plot_idx)
            lt_y = drum_y - dr * 1.18
            self.add_polyline([(dcx - 3.5, lt_y + 1), (dcx - 3.5, lt_y - 6.5), (dcx + 3.5, lt_y - 6.5), (dcx + 3.5, lt_y + 1)], w=0.95, plot=plot_idx)
            self.add_line(dcx, lt_y - 6.5, dcx, lt_y - 16.5, w=1.12, overshoot=0.25, plot=plot_idx)
            return

        # ═══════════════════════════════════════════════════════════════════════
        # MID-RISE HERITAGE & URBAN STREETSCAPE BUILDINGS
        # ═══════════════════════════════════════════════════════════════════════
        self.add_painterly_volume(x, top_y, front_w, h, side_w, facade_role, shadow_role, is_peak, plot_idx)
        self.eave_anchors.append((x + front_w * 0.5, top_y + 6.0, plot_idx))

        if archetype == "haussmann_mansion":
            self.add_ground_storefront(x, base_y, front_w, plinth_h, "cafe_awning", plot_idx)
            mh = 16.0
            inset = front_w * 0.15
            self.add_wash_poly([(x - 1, top_y), (x + inset, top_y - mh), (x + front_w - inset, top_y - mh), (x + front_w + 1, top_y)], role=roof_role, op=0.68, plot=plot_idx)
            # Proper 3D sloped side mansard plane!
            self.add_wash_poly([(x + front_w, top_y), (x + front_w - inset, top_y - mh), (x + front_w + side_w - inset * 0.5, top_y - mh + 2.5), (x + front_w + side_w, top_y + 2.5)], role=shadow_role, op=0.64, plot=plot_idx)
            self.add_polyline([(x - 2, top_y), (x + inset, top_y - mh), (x + front_w - inset, top_y - mh), (x + front_w + 2, top_y)], w=1.35, plot=plot_idx)
            self.add_line(x + front_w - inset, top_y - mh, x + front_w + side_w - inset * 0.5, top_y - mh + 2.5, w=0.95, op=0.82, plot=plot_idx)
            self.add_line(x + front_w + side_w - inset * 0.5, top_y - mh + 2.5, x + front_w + side_w, top_y + 2.5, w=1.02, op=0.84, plot=plot_idx)
            for df in (0.33, 0.67):
                dx = x + front_w * df
                self.add_arch(dx, top_y - 3.5, 3.2, 5.0, w=0.80, op=0.86, kind="detail", plot=plot_idx)
                self.add_wash_poly([(dx - 2.6, top_y - 7.8), (dx + 2.6, top_y - 7.8), (dx + 2.6, top_y - 2), (dx - 2.6, top_y - 2)], role="win_lit", op=0.58, plot=plot_idx, bleed=0.25)
            ch_x = x + front_w * 0.74
            self.add_polyline([(ch_x, top_y - mh), (ch_x, top_y - mh - 6.5), (ch_x + 6, top_y - mh - 6.5), (ch_x + 6, top_y - mh)], w=0.86, op=0.82, kind="detail", plot=plot_idx)
            self.add_line(ch_x + 1.8, top_y - mh - 6.5, ch_x + 1.8, top_y - mh - 9.5, w=0.82, op=0.80, overshoot=0.1, kind="detail", plot=plot_idx)
            self.add_line(ch_x + 4.4, top_y - mh - 6.5, ch_x + 4.4, top_y - mh - 9.5, w=0.82, op=0.80, overshoot=0.1, kind="detail", plot=plot_idx)
            for bfrac in (0.30, 0.64):
                if h > 68 or bfrac == 0.30:
                    by = top_y + h * bfrac
                    self.add_line(x - 2.4, by, x + front_w + 2.4, by, w=1.08, op=0.86, kind="detail", plot=plot_idx)
                    self.add_line(x - 2.4, by - 4.0, x + front_w + 2.4, by - 4.0, w=0.58, op=0.66, kind="detail", plot=plot_idx)
                    for bx in range(int(x), int(x + front_w), 5):
                        self.add_line(bx, by - 4.0, bx, by, w=0.40, op=0.50, overshoot=0.0, kind="detail", plot=plot_idx)
            self.add_windows(x, top_y + 8, front_w, max(20, h - plinth_h - 12), cols=3, rows=max(2, int((h - 30) / 21)), style="french", plot=plot_idx)

        elif archetype == "industrial_loft":
            self.add_ground_storefront(x, base_y, front_w, plinth_h, "loft_shop", plot_idx)
            wt_x = x + front_w * 0.54
            self.add_line(wt_x, top_y, wt_x + 1, top_y - 9, w=0.80, op=0.80, kind="detail", plot=plot_idx)
            self.add_line(wt_x + 10, top_y, wt_x + 9, top_y - 9, w=0.80, op=0.80, kind="detail", plot=plot_idx)
            self.add_line(wt_x + 0.5, top_y - 2, wt_x + 9.5, top_y - 8, w=0.50, op=0.58, kind="detail", plot=plot_idx)
            self.add_wash_poly([(wt_x - 1, top_y - 19), (wt_x + 11, top_y - 19), (wt_x + 11, top_y - 9), (wt_x - 1, top_y - 9)], role=roof_role, op=0.66, plot=plot_idx)
            self.add_polyline([(wt_x - 1, top_y - 9), (wt_x - 1, top_y - 19), (wt_x + 5, top_y - 24), (wt_x + 11, top_y - 19), (wt_x + 11, top_y - 9), (wt_x - 1, top_y - 9)], w=1.00, plot=plot_idx)
            self.add_line(wt_x - 1, top_y - 13, wt_x + 11, top_y - 13, w=0.52, op=0.64, kind="detail", plot=plot_idx)
            self.add_windows(x, top_y + 9, front_w, max(20, h - plinth_h - 12), cols=2, rows=max(2, int((h - 28) / 20)), style="atelier", plot=plot_idx)

        elif archetype in ("machiya_atelier", "machiya_shop"):
            self.add_ground_storefront(x, base_y, front_w, 20.0, "machiya", plot_idx)
            gh = 15.0 if archetype == "machiya_atelier" else 12.0
            rx = x + front_w * 0.5
            self.add_wash_poly([(x - 5, top_y + 2), (x + front_w * 0.22, top_y - gh * 0.65), (rx, top_y - gh),
                                (x + front_w * 0.78, top_y - gh * 0.65), (x + front_w + 5, top_y + 2)], role=roof_role, op=0.72, plot=plot_idx)
            self.add_wash_poly([(rx, top_y - gh), (x + front_w + 4, top_y + 2), (x + front_w + side_w, top_y + 3.5), (rx + side_w * 0.7, top_y - gh + 2.5)], role=shadow_role, op=0.62, plot=plot_idx)
            self.add_polyline([(x - 6, top_y + 3), (x + front_w * 0.22, top_y - gh * 0.65), (rx, top_y - gh),
                               (x + front_w * 0.78, top_y - gh * 0.65), (x + front_w + 6, top_y + 3)], w=1.45, plot=plot_idx)
            for tf in (0.25, 0.42, 0.58, 0.75):
                tx = x + front_w * tf
                self.add_line(tx, top_y - gh * (1.0 - abs(tf - 0.5) * 1.4), tx, top_y + 2, w=0.48, op=0.50, overshoot=0.1, kind="detail", plot=plot_idx)
            self.add_windows(x, top_y + 8, front_w, max(14, h - 32), cols=2, rows=max(1, int((h - 32) / 19)), style="french", plot=plot_idx)

        elif archetype == "dutch_gable":
            self.add_ground_storefront(x, base_y, front_w, plinth_h, "loft_shop", plot_idx)
            sh = 16.0
            s1x, s2x = x + front_w * 0.22, x + front_w * 0.78
            s3x, s4x = x + front_w * 0.36, x + front_w * 0.64
            gpts = [(x - 1, top_y), (x - 1, top_y - sh * 0.35), (s1x, top_y - sh * 0.35),
                    (s1x, top_y - sh * 0.72), (s3x, top_y - sh * 0.72), (s3x, top_y - sh),
                    (s4x, top_y - sh), (s4x, top_y - sh * 0.72), (s2x, top_y - sh * 0.72),
                    (s2x, top_y - sh * 0.35), (x + front_w + 1, top_y - sh * 0.35), (x + front_w + 1, top_y)]
            self.add_wash_poly(gpts, role=roof_role, op=0.64, plot=plot_idx)
            self.add_polyline(gpts, w=1.32, plot=plot_idx)
            self.add_windows(x, top_y + 7, front_w, max(16, h - plinth_h - 10), cols=2, rows=max(2, int((h - 26) / 18)), style="rect", plot=plot_idx)

        else:
            self.add_ground_storefront(x, base_y, front_w, plinth_h, "cafe_awning" if archetype == "palazzo_arcade" else "loft_shop", plot_idx)
            if archetype == "palazzo_arcade":
                self.add_double_line(x - 3.2, top_y - 2.5, x + front_w + 3.2, top_y - 2.5, w=1.40, plot=plot_idx)
                for bx in range(int(x), int(x + front_w), 6):
                    self.add_line(bx, top_y - 2.5, bx, top_y + 2.5, w=0.56, op=0.66, overshoot=0.0, kind="detail", plot=plot_idx)
            self.add_windows(x, top_y + 8, front_w, max(16, h - plinth_h - 12), cols=3 if front_w > 34 else 2,
                             rows=max(2, int((h - 28) / 20)), style="arched" if archetype == "palazzo_arcade" else "rect", plot=plot_idx)

    def add_urban_catenary_wires(self):
        """Delicate sagging overhead urban wires linking 2 nearby eaves (authentic Tokyo/Paris sketch touch!)."""
        for idx in range(len(self.eave_anchors) - 1):
            x1, y1, p1 = self.eave_anchors[idx]
            x2, y2, p2 = self.eave_anchors[idx + 1]
            if 35 < (x2 - x1) < 95 and abs(y2 - y1) < 38 and idx % 2 == 0:
                mx = (x1 + x2) * 0.5
                my = (y1 + y2) * 0.5 + 11.0
                self.add_polyline([(x1, y1), (mx, my), (x2, y2)], w=0.45, op=0.42, jitter=0.2, kind="detail", plot=p2)


def build_sketch_skyline_svg(total_contribs, weeks, theme="light", uid="skl"):
    is_dark = (theme == "dark")
    plots = aggregate_city_blocks(weeks)

    sb = SketchBuilder(seed=2026)

    base_y = 294.0
    x_start = 64.0
    x_end = 928.0
    span_w = x_end - x_start

    # 0. Loose architect's baseline sweep + subtle pavement reflection strokes
    sb.add_line(x_start - 14, base_y, x_end + 14, base_y, w=1.45, op=0.86, overshoot=4.0, jitter=0.60, kind="main", plot=-1)
    sb.add_line(x_start + 10, base_y + 3.4, x_end - 22, base_y + 3.4, w=0.60, op=0.36, overshoot=2.0, jitter=0.45, kind="detail", plot=-1)

    # 1. Atmospheric ground wash + distant misty background rooftops
    sb.add_wash_poly([(60, base_y + 1), (932, base_y + 1), (914, base_y + 13), (78, base_y + 11)],
                     role="ground", op=0.22 if not is_dark else 0.18, plot=0, bleed=4.5)
    sb.draw_distant_skyline(x_start, x_end, base_y)

    # 2. Layout 19 plots cleanly with organic width rhythm & ZERO ugly flank collision!
    total_wt = sum(p["weight"] for p in plots)
    cur_x = x_start
    for p in plots:
        i = p["idx"]
        slot = span_w * (p["weight"] / total_wt)
        if p["tier"] == "peak":
            h = 108.0 + p["ratio"] * 64.0
        elif p["tier"] == "high":
            h = 72.0 + p["ratio"] * 54.0
        elif p["tier"] == "mid":
            h = 48.0 + p["ratio"] * 42.0
        else:
            h = 24.0 + p["ratio"] * 12.0
        sb.draw_building(i, cur_x, base_y, slot, h, p["archetype"], p["tier"])
        cur_x += slot

    sb.add_urban_catenary_wires()

    # ── Continuous Artist's Pen Drawing Timeline ──
    n_plots = len(plots)
    plot_order = [-1] + list(range(n_plots))
    pen_waypoints = []
    plot_time_window = {}

    t_sk_start = 0.22
    t_sk_dur = 4.30
    t_sk_end = t_sk_start + t_sk_dur
    t_sig_base = 4.88
    sig_time_scale = 0.68
    t_sig_end = t_sig_base + (2.71 - 0.26) * sig_time_scale
    t_pen_exit = t_sig_end + 0.42
    total = 11.40

    main_by_plot = {pi: [] for pi in plot_order}
    for st in sb.strokes:
        if st["kind"] == "main":
            main_by_plot[st["plot"]].append(st)

    plot_weights = {pi: max(30.0, sum(s["len"] for s in main_by_plot[pi])) for pi in plot_order}
    total_w = sum(plot_weights.values())

    cur_t = t_sk_start
    for pi in plot_order:
        dur = t_sk_dur * (plot_weights[pi] / total_w)
        t0, t1 = cur_t, cur_t + dur
        plot_time_window[pi] = (t0, t1)
        raw_pts = []
        for s in main_by_plot[pi]:
            raw_pts.append(s["pts"][0])
            if len(s["pts"]) >= 3:
                raw_pts.append(s["pts"][len(s["pts"]) // 2])
            raw_pts.append(s["pts"][-1])
        if not raw_pts:
            raw_pts = [(x_start + max(0, pi) * 42, base_y - 25)]
        m = len(raw_pts)
        for idx_p, (px, py) in enumerate(raw_pts):
            pen_waypoints.append((t0 + (t1 - t0) * (idx_p / max(1, m - 1)), px, py))
        cur_t = t1

    def eval_sketch_pen_xy(t):
        if t <= pen_waypoints[0][0]:
            return pen_waypoints[0][1], pen_waypoints[0][2], 1.0, 0.0
        if t >= pen_waypoints[-1][0]:
            return pen_waypoints[-1][1], pen_waypoints[-1][2], 1.0, 0.0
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
        x, y = x0 + (x1 - x0) * su, y0 + (y1 - y0) * su
        dx, dy = x1 - x0, y1 - y0
        d = math.hypot(dx, dy) or 1.0
        return x, y, dx / d, dy / d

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
            return (ex + (sx0 - ex) * su, ey + (sy0 - ey) * su - 34.0 * lift, -12.0 * lift, 1.0 + 0.11 * lift, 1.0 + 0.11 * lift, 1.0, lift, 0.0, 0.0, 0.0)
        if t <= t_pen_exit:
            sig_local_t = 0.26 + (t - t_sig_base) / sig_time_scale
            px, py, rot, scx, scy, op, lift, press, tine, gl, dip = g.eval_pen_pose(sig_local_t, sig_strokes)
            return (sig_tx + px * sig_scale, sig_ty + (py + dip) * sig_scale, rot, scx * 0.82, scy * 0.82, op, lift, press, tine, gl)
        return (sx0 + 180, sy0 - 20, 14.0, 0.9, 0.9, 0.0, 1.0, 0.0, 0.0, 0.0)

    # ── Watercolor & Sumi-Ink Palette ──
    if not is_dark:
        bg = "#F4F1EA"
        ink = "#1C1A17"
        muted = "#736E64"
        faint = "#C6C0B4"
        border = "rgba(28, 26, 23, 0.09)"
        wash_colors = {
            "distant": "#B8C4CE",
            "ground": "#B8B0A0",
            "facade": f"url(#{uid}-wf)",
            "high_lit": f"url(#{uid}-wh)",
            "shadow": f"url(#{uid}-ws)",
            "roof": "#786A60",
            "peak_lit": f"url(#{uid}-wp)",
            "limestone": "#EAE1CD",    # luminous Parisian cream limestone for domed pavilion!
            "verdigris": "#5F9689",    # authentic oxidized copper-patina cupola dome!
            "peak_shadow": "#AE6D44",
            "peak_roof": "#C16840",
            "awning": "#B85C42",       # Parisian bistro terracotta awning!
            "noren": "#3B526B",        # Indigo Japanese noren curtain!
            "win_lit": "#EBB860",
            "win_warm": "#D9C39E",
            "win_dark": "#5A6B7C",
            "vault": "#495360",
            "foliage": "#7F9674",
            "foliage_dark": "#566D52",
        }
        sky_a, sky_b = "#AAC3D6", "#E3C5A0"
        wf_top, wf_bot = "#EEE6D2", "#DACDB5"
        wh_top, wh_bot = "#E5EAEF", "#C8D3DD"
        ws_top, ws_bot = "#94A3B4", "#6E7F94"
        wp_top, wp_bot = "#F2CCA0", "#D5965E"
        dot_glow = "#C16840"
        vig_hi, vig_lo = "#FFFFFF", "#6B5E48"
        tooth_op = "0.35"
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
            "distant": "#222B3A",
            "ground": "#1D212B",
            "facade": f"url(#{uid}-wf)",
            "high_lit": f"url(#{uid}-wh)",
            "shadow": f"url(#{uid}-ws)",
            "roof": "#3E3947",
            "peak_lit": f"url(#{uid}-wp)",
            "limestone": "#3A3D4A",    # moonlit classical limestone for domed pavilion
            "verdigris": "#4E857A",    # oxidized verdigris-copper cupola dome in moonlight!
            "peak_shadow": "#3E291C",
            "peak_roof": "#CB8452",
            "awning": "#9A4C3A",
            "noren": "#2E4662",
            "win_lit": "#F0BD68",
            "win_warm": "#8A6D4A",
            "win_dark": "#181E2A",
            "vault": "#0B0D12",
            "foliage": "#415B4A",
            "foliage_dark": "#293C31",
        }
        sky_a, sky_b = "#273B56", "#4B3626"
        wf_top, wf_bot = "#333A49", "#212530"
        wh_top, wh_bot = "#3B4457", "#262C39"
        ws_top, ws_bot = "#1E2430", "#13161E"
        wp_top, wp_bot = "#7E593E", "#523724"
        dot_glow = "#D69464"
        vig_hi, vig_lo = "#FFFFFF", "#000000"
        tooth_op = "0.33"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="3" seed="9" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.3" diffuseConstant="0.55" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
      <feColorMatrix in="d" result="hi" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.30 0 0 0 -0.15"/>
      <feColorMatrix in="d" result="lo" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -0.60 0 0 0 0.30"/>
      <feMerge><feMergeNode in="lo"/><feMergeNode in="hi"/></feMerge>
    </filter>"""

    # ── CSS Keyframes ──
    rules = []
    p_fs = ((total - 0.65) / total) * 100.0
    p_fe = ((total - 0.12) / total) * 100.0

    for pi in plot_order:
        t0, t1 = plot_time_window[pi]
        p0 = (max(0.0, t0 - 0.005) / total) * 100.0
        p1 = (t1 / total) * 100.0
        pd0 = (max(0.0, t0 + (t1 - t0) * 0.32) / total) * 100.0
        pd1 = (min(t_sk_end + 0.35, t1 + 0.24) / total) * 100.0
        pw0 = (min(t_sk_end + 0.8, t1 + 0.16) / total) * 100.0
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

    pen_kf, sh_kf, ao_kf, tl_kf, tr_kf, gl_kf = [], [], [], [], [], []
    for t in ts_sorted:
        pct = (t / total) * 100.0
        px, py, rot, sx, sy, op, lift, press, tine, gl = eval_combined_pen(t)
        sh_dx, sh_dy = 4.0 + lift * 15.0, 5.5 + lift * 21.0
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

    bg_wash_elems = [
        f'      <path class="{uid}-wc-p{w["plot"]}" d="{w["d"]}" fill="{wash_colors["distant"]}" fill-opacity="{w["op"]:.2f}" />'
        for w in sb.bg_washes
    ]
    wash_elems = [
        f'      <path class="{uid}-wc-{"base" if w["plot"] == -1 else f"p{w["plot"]}"}" d="{w["d"]}" fill="{wash_colors.get(w["role"], wash_colors["facade"])}" fill-opacity="{w["op"]:.2f}" />'
        for w in sb.washes
    ]
    ink_elems = [
        f'      <path class="{uid}-{"ink" if st["kind"] == "main" else "det"}-{"base" if st["plot"] == -1 else f"p{st["plot"]}"}" d="{st["d"]}" fill="none" stroke="{ink}" stroke-width="{st["w"]:.2f}" stroke-opacity="{st["op"]:.2f}" stroke-linecap="round" stroke-linejoin="round" />'
        for st in sb.strokes
    ]

    sig_mask_defs, sig_main_paths = [], []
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
    <filter id="{uid}-wc-edge" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="11" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="2.6" xChannelSelector="R" yChannelSelector="G" result="disp"/>
      <feGaussianBlur in="disp" stdDeviation="0.42" />
    </filter>
    <filter id="{uid}-mist" x="-5%" y="-5%" width="110%" height="110%">
      <feGaussianBlur stdDeviation="1.4" />
    </filter>
    <radialGradient id="{uid}-vig" cx="50%" cy="46%" r="72%">
      <stop offset="0%" stop-color="{vig_hi}" stop-opacity="{0.22 if not is_dark else 0.03}" />
      <stop offset="68%" stop-color="{vig_hi}" stop-opacity="0" />
      <stop offset="100%" stop-color="{vig_lo}" stop-opacity="{0.11 if not is_dark else 0.16}" />
    </radialGradient>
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
    <rect x="0" y="0" width="1000" height="440" fill="{bg}" />
    <rect x="0" y="0" width="1000" height="440" fill="url(#{uid}-vig)" />
    <ellipse class="{uid}-wc-p0" cx="390" cy="188" rx="340" ry="125" fill="url(#{uid}-sky1)" />
    <ellipse class="{uid}-wc-p10" cx="715" cy="182" rx="280" ry="115" fill="url(#{uid}-sky2)" />
    <rect x="0" y="0" width="1000" height="440" filter="url(#{uid}-tooth)" opacity="{tooth_op}" />

    <g stroke="{faint}" stroke-width="0.75" opacity="0.68">
      <line x1="24" y1="30" x2="36" y2="30" /><line x1="30" y1="24" x2="30" y2="36" />
      <line x1="964" y1="30" x2="976" y2="30" /><line x1="970" y1="24" x2="970" y2="36" />
      <line x1="24" y1="410" x2="36" y2="410" /><line x1="30" y1="404" x2="30" y2="416" />
      <line x1="964" y1="410" x2="976" y2="410" /><line x1="970" y1="404" x2="970" y2="416" />
      <line x1="52" y1="54" x2="948" y2="54" opacity="0.32" />
      <line x1="52" y1="386" x2="948" y2="386" opacity="0.32" />
    </g>

    <circle class="{uid}-pulse" cx="56" cy="35" r="3.2" fill="{dot_glow}" />
    <text class="{uid}-mono" x="68" y="38.5">YEMAN · INK &amp; WASH SKYLINE · {total_contribs:,} COMMITS</text>
    <text class="{uid}-mono" x="948" y="38.5" text-anchor="end">52 WEEKS · LIVE SKETCH</text>

    <g filter="url(#{uid}-mist)">
{chr(10).join(bg_wash_elems)}
    </g>

    <g filter="url(#{uid}-wc-edge)">
{chr(10).join(wash_elems)}
    </g>

    <g>
{chr(10).join(ink_elems)}
    </g>

    <g transform="translate({sig_tx:.1f}, {sig_ty:.1f}) scale({sig_scale:.3f})">
{chr(10).join(sig_main_paths)}
    </g>
    <g transform="translate(940, 352)">
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-cu)" />
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-sheen)" />
    </g>

    <text class="{uid}-mono" x="52" y="410">JAN — DEC · GITHUB.COM/YEMAN-SKER</text>
    <text class="{uid}-mono" x="948" y="410" text-anchor="end">FOUNTAIN PEN &amp; WATERCOLOR · DAILY SYNC</text>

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
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/gh-sketch-r2")
    json_src = sys.argv[2] if len(sys.argv) > 2 else "/tmp/yeman-contribs.json"
    out_dir.mkdir(parents=True, exist_ok=True)

    total_contribs, weeks = load_contributions(json_src if Path(json_src).exists() else None)
    light_svg = build_sketch_skyline_svg(total_contribs, weeks, theme="light", uid="skl")
    dark_svg = build_sketch_skyline_svg(total_contribs, weeks, theme="dark", uid="skd")

    (out_dir / "architect-skyline-light.svg").write_text(light_svg, encoding="utf-8")
    (out_dir / "architect-skyline-dark.svg").write_text(dark_svg, encoding="utf-8")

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

    print(f"Built R2 sketch-skyline-light.svg ({len(light_svg)//1024}KB), sketch-skyline-dark.svg ({len(dark_svg)//1024}KB) for {total_contribs} commits -> {out_dir}")


if __name__ == "__main__":
    main()
