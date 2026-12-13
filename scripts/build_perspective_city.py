#!/usr/bin/env python3
"""
Master 3D Two-Point Perspective Architectural Metropolis (Round 2)
True steep two-point / boulevard-corridor perspective (~56 buildings across 4
receding depth planes, dramatic 42-50 deg inward-angled avenue facades, arched
stone bridges, shimmering canal watercolor reflections, receding streetlamps,
sagging 3D catenary wires, architectural scale figures, and 4 soaring landmarks
driven by Yeman-sker's real 52-week GitHub contribution data).

Drawn live by the v17 split-tine fountain pen and signed `yeman`.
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


class Camera3D:
    """
    Dramatic wide-angle architectural sketchbook pinhole camera.
    Vanishing point slightly off-center (x=452, horizon y=274) so the grand avenue
    & canal plunge deeply into the distance while leaving clean bottom-right paper
    for the handwritten `yeman` signature!
    """

    def __init__(self, cx=452.0, cy=274.0, focal=540.0, cam_x=0.0, cam_y=40.0, cam_z=-245.0):
        self.cx = cx
        self.cy = cy
        self.focal = focal
        self.cam_x = cam_x
        self.cam_y = cam_y
        self.cam_z = cam_z

    def project(self, wx, wy, wz):
        dz = max(35.0, wz - self.cam_z)
        sc = self.focal / dz
        sx = self.cx + (wx - self.cam_x) * sc
        sy = self.cy - (wy - self.cam_y) * sc
        return (sx, sy)

    def scale_at(self, wz):
        return self.focal / max(35.0, wz - self.cam_z)


class PerspectiveCityBuilder:
    def __init__(self, cam: Camera3D, seed=2026):
        self.cam = cam
        self.rng = random.Random(seed)
        self.entities = []

    def _j(self, amt):
        return (self.rng.random() - 0.5) * 2.0 * amt

    def _make_ink_line_d(self, p0, p1, overshoot=1.5, jitter=0.42):
        x1, y1 = p0
        x2, y2 = p1
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 0.8:
            return ""
        ux, uy = dx / dist, dy / dist
        nx, ny = -uy, ux
        ov1 = self.rng.uniform(0.3, 0.95) * overshoot if dist > 8 else overshoot * 0.2
        ov2 = self.rng.uniform(0.3, 0.95) * overshoot if dist > 8 else overshoot * 0.2
        sx = x1 - ux * ov1 + self._j(jitter * 0.28)
        sy = y1 - uy * ov1 + self._j(jitter * 0.28)
        ex = x2 + ux * ov2 + self._j(jitter * 0.28)
        ey = y2 + uy * ov2 + self._j(jitter * 0.28)
        mx = (sx + ex) * 0.5 + nx * self._j(jitter)
        my = (sy + ey) * 0.5 + ny * self._j(jitter)
        return f"M{sx:.1f},{sy:.1f} Q{mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}"

    def _make_poly_d(self, pts, jitter=0.35, close=False):
        if len(pts) < 2:
            return ""
        jpts = [(p[0] + self._j(jitter), p[1] + self._j(jitter)) for p in pts]
        cmds = [f"M{jpts[0][0]:.1f},{jpts[0][1]:.1f}"]
        n = len(jpts)
        limit = n if close else n - 1
        for i in range(limit):
            p0 = jpts[i]
            p1 = jpts[(i + 1) % n]
            mx = (p0[0] + p1[0]) * 0.5 + self._j(jitter * 0.62)
            my = (p0[1] + p1[1]) * 0.5 + self._j(jitter * 0.62)
            cmds.append(f"Q{mx:.1f},{my:.1f} {p1[0]:.1f},{p1[1]:.1f}")
        return " ".join(cmds)

    def _make_wash_d(self, pts, bleed=1.0):
        if len(pts) < 3:
            return ""
        wpts = []
        n = len(pts)
        for i in range(n):
            p0, p1 = pts[i], pts[(i + 1) % n]
            wpts.append((p0[0] + self._j(bleed), p0[1] + self._j(bleed)))
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 22:
                wpts.append(((p0[0] + p1[0]) * 0.5 + self._j(bleed),
                             (p0[1] + p1[1]) * 0.5 + self._j(bleed)))
        return " ".join([f"M{wpts[0][0]:.1f},{wpts[0][1]:.1f}"] + [f"L{p[0]:.1f},{p[1]:.1f}" for p in wpts[1:]] + ["Z"])

    def _bilerp_project(self, c00, c10, c11, c01, u, v):
        x = (1 - u) * (1 - v) * c00[0] + u * (1 - v) * c10[0] + u * v * c11[0] + (1 - u) * v * c01[0]
        y = (1 - u) * (1 - v) * c00[1] + u * (1 - v) * c10[1] + u * v * c11[1] + (1 - u) * v * c01[1]
        z = (1 - u) * (1 - v) * c00[2] + u * (1 - v) * c10[2] + u * v * c11[2] + (1 - u) * v * c01[2]
        return self.cam.project(x, y, z)

    def _hatch_quad_3d(self, ent, c00, c10, c11, c01, spacing_px=4.0, cross=False):
        p00, p10, p01 = self.cam.project(*c00), self.cam.project(*c10), self.cam.project(*c01)
        w_px = math.hypot(p10[0] - p00[0], p10[1] - p00[1])
        h_px = math.hypot(p01[0] - p00[0], p01[1] - p00[1])
        if w_px < 3.0 or h_px < 6.0:
            return
        passes = (1.0, -1.0) if cross else (1.0,)
        for p_idx, sign in enumerate(passes):
            sp = spacing_px * (1.42 if p_idx == 1 else 1.0)
            s_min = -h_px if sign < 0 else 0.0
            s_max = w_px if sign < 0 else (w_px + h_px)
            s = s_min + sp * 0.55
            while s < s_max - sp * 0.3:
                uvs = []
                for u in (0.04, 0.96):
                    v = (s - u * w_px) / (sign * h_px)
                    if 0.02 <= v <= 0.98:
                        uvs.append((u, v))
                for v in (0.02, 0.98):
                    u = (s - sign * v * h_px) / w_px
                    if 0.04 <= u <= 0.96:
                        uvs.append((u, v))
                if len(uvs) >= 2:
                    uvs.sort()
                    q0 = self._bilerp_project(c00, c10, c11, c01, uvs[0][0], uvs[0][1])
                    q1 = self._bilerp_project(c00, c10, c11, c01, uvs[-1][0], uvs[-1][1])
                    if math.hypot(q1[0] - q0[0], q1[1] - q0[1]) > 2.6:
                        ent["hatch"].append(self._make_ink_line_d(q0, q1, overshoot=0.32, jitter=0.20))
                s += sp * self.rng.uniform(0.90, 1.12)

    def _add_windows_on_face(self, ent, c00, c10, c11, c01, cols, rows, style="rect", is_shaded=False, detail_lvl=2):
        if cols <= 0 or rows <= 0 or detail_lvl <= 0:
            return
        p_bl, p_br, p_tl = self.cam.project(*c00), self.cam.project(*c10), self.cam.project(*c01)
        fw_px = math.hypot(p_br[0] - p_bl[0], p_br[1] - p_bl[1])
        fh_px = math.hypot(p_tl[0] - p_bl[0], p_tl[1] - p_bl[1])
        if fw_px < 7.5 or fh_px < 10.0:
            return
        cols = min(cols, max(1, int(fw_px / 7.2)))
        rows = min(rows, max(1, int(fh_px / 9.8)))

        pad_u, pad_v = 0.11, 0.07
        du = (1.0 - 2 * pad_u) / cols
        dv = (1.0 - 2 * pad_v) / rows
        wu = du * 0.56
        wv = dv * 0.60

        for r in range(rows):
            for c in range(cols):
                u0 = pad_u + c * du + (du - wu) * 0.5
                v0 = pad_v + r * dv + (dv - wv) * 0.5
                u1, v1 = u0 + wu, v0 + wv
                bl = self._bilerp_project(c00, c10, c11, c01, u0, v0)
                br = self._bilerp_project(c00, c10, c11, c01, u1, v0)
                tr = self._bilerp_project(c00, c10, c11, c01, u1, v1)
                tl = self._bilerp_project(c00, c10, c11, c01, u0, v1)
                if math.hypot(br[0] - bl[0], br[1] - bl[1]) < 1.9:
                    continue

                roll = self.rng.random()
                if is_shaded:
                    role = "win_lit" if roll < 0.25 else "win_dark"
                    op = 0.64 if role == "win_lit" else 0.42
                else:
                    role = "win_lit" if roll < 0.30 else ("win_warm" if roll < 0.44 else "win_dark")
                    op = 0.72 if role == "win_lit" else (0.44 if role == "win_warm" else 0.36)
                ent["washes"].append((self._make_wash_d([bl, br, tr, tl], bleed=0.25), role, op))

                if style in ("arched", "lancet") and detail_lvl >= 2:
                    um = (u0 + u1) * 0.5
                    vs = v0 + wv * 0.62
                    sl = self._bilerp_project(c00, c10, c11, c01, u0, vs)
                    sr = self._bilerp_project(c00, c10, c11, c01, u1, vs)
                    arch_pts = [
                        self._bilerp_project(
                            c00, c10, c11, c01,
                            um + math.cos(math.pi - math.pi * k / 6.0) * (wu * 0.5),
                            vs + math.sin(math.pi - math.pi * k / 6.0) * (wv * (0.44 if style == "lancet" else 0.38)),
                        )
                        for k in range(7)
                    ]
                    ent["detail"].append(self._make_poly_d(arch_pts, jitter=0.12))
                    ent["detail"].append(self._make_ink_line_d(bl, sl, overshoot=0.2, jitter=0.10))
                    ent["detail"].append(self._make_ink_line_d(br, sr, overshoot=0.2, jitter=0.10))
                    ent["detail"].append(self._make_ink_line_d(bl, br, overshoot=0.55, jitter=0.10))
                else:
                    ent["detail"].append(self._make_ink_line_d(bl, tl, overshoot=0.22, jitter=0.10))
                    ent["detail"].append(self._make_ink_line_d(br, tr, overshoot=0.22, jitter=0.10))
                    ent["detail"].append(self._make_ink_line_d(tl, tr, overshoot=0.40, jitter=0.09))
                    ent["detail"].append(self._make_ink_line_d(bl, br, overshoot=0.62, jitter=0.10))
                    if detail_lvl >= 2 and style in ("french", "atelier") and math.hypot(br[0] - bl[0], br[1] - bl[1]) > 4.0:
                        ent["detail"].append(self._make_ink_line_d(
                            self._bilerp_project(c00, c10, c11, c01, (u0 + u1) * 0.5, v0),
                            self._bilerp_project(c00, c10, c11, c01, (u0 + u1) * 0.5, v1), overshoot=0.04, jitter=0.07))
                        ent["detail"].append(self._make_ink_line_d(
                            self._bilerp_project(c00, c10, c11, c01, u0, (v0 + v1) * 0.5),
                            self._bilerp_project(c00, c10, c11, c01, u1, (v0 + v1) * 0.5), overshoot=0.04, jitter=0.07))

    def _add_ground_storefront_3d(self, ent, c00, c10, c11, c01, kind):
        p_bl, p_br = self.cam.project(*c00), self.cam.project(*c10)
        fw_px = math.hypot(p_br[0] - p_bl[0], p_br[1] - p_bl[1])
        if fw_px < 10.0:
            return
        pt3 = lambda u, v: self._bilerp_project(c00, c10, c11, c01, u, v)
        ent["detail"].append(self._make_ink_line_d(pt3(-0.02, 1.0), pt3(1.02, 1.0), overshoot=0.7, jitter=0.20))

        if kind == "arcade":
            count = 3 if fw_px > 38 else (2 if fw_px > 21 else 1)
            du = 1.0 / count
            for k in range(count):
                um = (k + 0.5) * du
                hu = du * 0.34
                arch_pts = [pt3(um + math.cos(math.pi - math.pi * s / 6.0) * hu, 0.52 + math.sin(math.pi - math.pi * s / 6.0) * 0.34) for s in range(7)]
                vault = [pt3(um - hu, 0.0)] + arch_pts + [pt3(um + hu, 0.0)]
                ent["washes"].append((self._make_wash_d(vault, bleed=0.25), "vault", 0.45))
                ent["detail"].append(self._make_poly_d(arch_pts, jitter=0.14))
                ent["detail"].append(self._make_ink_line_d(pt3(um - hu, 0.0), pt3(um - hu, 0.52), overshoot=0.18, jitter=0.12))
                ent["detail"].append(self._make_ink_line_d(pt3(um + hu, 0.0), pt3(um + hu, 0.52), overshoot=0.18, jitter=0.12))
        elif kind == "cafe_awning":
            aw = [pt3(-0.03, 0.96), pt3(1.03, 0.96), pt3(1.06, 0.64), pt3(-0.06, 0.64)]
            ent["washes"].append((self._make_wash_d(aw, bleed=0.4), "awning", 0.82))
            ent["detail"].append(self._make_poly_d(aw, jitter=0.16, close=True))
            for k in range(1, 6):
                u = k / 6.0
                ent["detail"].append(self._make_ink_line_d(pt3(u, 0.96), pt3(u, 0.64), overshoot=0.05, jitter=0.08))
            win = [pt3(0.08, 0.0), pt3(0.92, 0.0), pt3(0.92, 0.62), pt3(0.08, 0.62)]
            ent["washes"].append((self._make_wash_d(win, bleed=0.25), "win_lit", 0.50))
            ent["detail"].append(self._make_ink_line_d(pt3(0.5, 0.0), pt3(0.5, 0.64), overshoot=0.12, jitter=0.10))
        elif kind == "machiya":
            aw = [pt3(-0.04, 0.98), pt3(1.04, 0.98), pt3(1.07, 0.68), pt3(-0.07, 0.68)]
            ent["washes"].append((self._make_wash_d(aw, bleed=0.4), "peak_roof", 0.72))
            ent["detail"].append(self._make_poly_d(aw, jitter=0.16, close=True))
            shoji = [pt3(0.07, 0.0), pt3(0.93, 0.0), pt3(0.93, 0.66), pt3(0.07, 0.66)]
            ent["washes"].append((self._make_wash_d(shoji, bleed=0.25), "win_lit", 0.48))
            noren = [pt3(0.28, 0.34), pt3(0.72, 0.34), pt3(0.72, 0.66), pt3(0.28, 0.66)]
            ent["washes"].append((self._make_wash_d(noren, bleed=0.2), "noren", 0.85))
            ent["detail"].append(self._make_poly_d(noren, jitter=0.12, close=True))
            for k in range(1, 7):
                u = 0.08 + 0.84 * (k / 7.0)
                ent["detail"].append(self._make_ink_line_d(pt3(u, 0.0), pt3(u, 0.66), overshoot=0.04, jitter=0.08))
        else:
            win = [pt3(0.08, 0.0), pt3(0.92, 0.0), pt3(0.92, 0.82), pt3(0.08, 0.82)]
            ent["washes"].append((self._make_wash_d(win, bleed=0.25), "win_warm", 0.44))
            ent["detail"].append(self._make_poly_d(win, jitter=0.14, close=True))
            ent["detail"].append(self._make_ink_line_d(pt3(0.38, 0.0), pt3(0.38, 0.82), overshoot=0.08, jitter=0.10))
            ent["detail"].append(self._make_ink_line_d(pt3(0.68, 0.0), pt3(0.68, 0.82), overshoot=0.08, jitter=0.10))

    def add_3d_box_volume(self, ent, cx, y0, cz, bw, bh, bd, yaw_deg, lit_role, shade_role,
                          detail_lvl=2, win_style="rect", win_cols=3, storefront=None, is_peak=False, balcony=False):
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        hw, hd = bw * 0.5, bd * 0.5
        to_w = lambda lx, ly, lz: (cx + lx * c - lz * s, y0 + ly, cz + lx * s + lz * c)

        b_fl, b_fr, b_br, b_bl = to_w(-hw, 0, -hd), to_w(hw, 0, -hd), to_w(hw, 0, hd), to_w(-hw, 0, hd)
        t_fl, t_fr, t_br, t_bl = to_w(-hw, bh, -hd), to_w(hw, bh, -hd), to_w(hw, bh, hd), to_w(-hw, bh, hd)

        # Outward normals in world XZ
        faces = [
            ("front", (b_fl, b_fr, t_fr, t_fl), (s, -c)),
            ("right", (b_fr, b_br, t_br, t_fr), (c, s)),
            ("left",  (b_bl, b_fl, t_fl, t_bl), (-c, -s)),
        ]
        # Directional sunlight from upper-left (-0.78, -0.45): dot(normal, sun) determines sunlit vs shaded face!
        sun_x, sun_z = -0.82, -0.57
        visible = []
        for name, quad, (nx, nz) in faces:
            fcx = sum(p[0] for p in quad) * 0.25
            fcz = sum(p[2] for p in quad) * 0.25
            vx, vz = self.cam.cam_x - fcx, self.cam.cam_z - fcz
            if nx * vx + nz * vz > 0.0:
                sun_dot = nx * sun_x + nz * sun_z
                visible.append((name, quad, sun_dot < 0.08))

        for name, quad, is_shaded in visible:
            pts2 = [self.cam.project(*p) for p in quad]
            ent["undercoats"].append(self._make_wash_d(pts2, bleed=0.35))

            role = shade_role if is_shaded else lit_role
            op = (0.62 if is_peak else 0.48) if is_shaded else (0.58 if is_peak else 0.48)
            if detail_lvl == 0:
                op = 0.42 if is_shaded else 0.30
            ent["washes"].append((self._make_wash_d(pts2, bleed=0.95), role, op))

            p00, p10, p11, p01 = pts2
            if detail_lvl >= 1:
                ov = 1.5 if detail_lvl >= 2 else 0.85
                ent["main"].append(self._make_ink_line_d(p00, p01, overshoot=ov, jitter=0.38))
                ent["main"].append(self._make_ink_line_d(p10, p11, overshoot=ov, jitter=0.38))
                ent["main"].append(self._make_ink_line_d(p01, p11, overshoot=ov, jitter=0.38))
                if y0 == 0:
                    # Crisp dark ground-contact anchor line!
                    ent["main"].append(self._make_ink_line_d(p00, p10, overshoot=1.2, jitter=0.30))
                ent["pen_pts"].extend([p00, p01, p11])
            else:
                # Misty distant architectural silhouette: delicate horizon ink only + faint vertical flutes!
                ent["detail"].append(self._make_ink_line_d(p00, p01, overshoot=0.4, jitter=0.28))
                ent["detail"].append(self._make_ink_line_d(p01, p11, overshoot=0.4, jitter=0.28))
                ent["detail"].append(self._make_ink_line_d(p10, p11, overshoot=0.4, jitter=0.28))
                if not is_shaded:
                    for uf in (0.33, 0.67):
                        ent["detail"].append(self._make_ink_line_d(
                            self._bilerp_project(*quad, uf, 0.12),
                            self._bilerp_project(*quad, uf, 0.90), overshoot=0.1, jitter=0.18))

            if is_shaded and detail_lvl >= 1:
                self._hatch_quad_3d(ent, *quad, spacing_px=3.8 if is_peak else 4.5, cross=(is_peak and detail_lvl >= 2))

            if detail_lvl >= 1:
                plinth_frac = min(0.28, 17.0 / max(bh, 20.0)) if (storefront and y0 == 0 and bh > 34) else 0.0
                c00, c10, c11, c01 = quad
                # Put storefront on the widest visible ground face (or both front & avenue-facing side!)
                fw_px = math.hypot(p10[0] - p00[0], p10[1] - p00[1])
                if plinth_frac > 0 and detail_lvl >= 2 and fw_px > 16.0:
                    p_l = (c00[0], c00[1] + bh * plinth_frac, c00[2])
                    p_r = (c10[0], c10[1] + bh * plinth_frac, c10[2])
                    self._add_ground_storefront_3d(ent, c00, c10, p_r, p_l, storefront)
                    win_quad = (p_l, p_r, c11, c01)
                else:
                    win_quad = quad

                if detail_lvl >= 2:
                    m_l = self.cam.project(c01[0], c01[1] - 3.0, c01[2])
                    m_r = self.cam.project(c11[0], c11[1] - 3.0, c11[2])
                    ent["detail"].append(self._make_ink_line_d(m_l, m_r, overshoot=0.7, jitter=0.20))
                    # Continuous wrought-iron balconies converging in 3D perspective on Haussmann facades!
                    if balcony and bh > 55 and fw_px > 18.0:
                        for bf in (0.36, 0.70):
                            bl1 = self._bilerp_project(*quad, -0.02, bf)
                            br1 = self._bilerp_project(*quad, 1.02, bf)
                            bl2 = self._bilerp_project(*quad, -0.02, bf + 0.05)
                            br2 = self._bilerp_project(*quad, 1.02, bf + 0.05)
                            ent["detail"].append(self._make_ink_line_d(bl1, br1, overshoot=0.6, jitter=0.16))
                            ent["detail"].append(self._make_ink_line_d(bl2, br2, overshoot=0.5, jitter=0.14))

                w_rows = max(1, int((bh * (1.0 - plinth_frac)) / 15.0))
                self._add_windows_on_face(ent, *win_quad, cols=win_cols, rows=w_rows,
                                          style=win_style, is_shaded=is_shaded, detail_lvl=detail_lvl)

        return (t_fl, t_fr, t_br, t_bl)

    def add_3d_pitched_roof(self, ent, top_corners, roof_h, role, shade_role, detail_lvl=2, mansard=False):
        t_fl, t_fr, t_br, t_bl = top_corners
        if mansard:
            cx = sum(p[0] for p in top_corners) * 0.25
            cz = sum(p[2] for p in top_corners) * 0.25
            ctr = (cx, t_fl[1], cz)
            lerp3 = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + roof_h, a[2] + (b[2] - a[2]) * t)
            m_fl, m_fr, m_br, m_bl = [lerp3(p, ctr, 0.24) for p in top_corners]
            slopes = [
                ((t_fl, t_fr, m_fr, m_fl), role),
                ((t_fr, t_br, m_br, m_fr), shade_role),
                ((t_bl, t_fl, m_fl, m_bl), role),
            ]
            for q, r_col in slopes:
                poly = [self.cam.project(*p) for p in q]
                # Draw only forward-facing slopes (positive screen area)
                area = (poly[1][0] - poly[0][0]) * (poly[2][1] - poly[0][1]) - (poly[1][1] - poly[0][1]) * (poly[2][0] - poly[0][0])
                if area < -4.0:
                    ent["undercoats"].append(self._make_wash_d(poly, bleed=0.25))
                    ent["washes"].append((self._make_wash_d(poly, bleed=0.8), r_col, 0.72 if detail_lvl >= 1 else 0.42))
                    if detail_lvl >= 1:
                        ent["main"].append(self._make_poly_d(poly, jitter=0.26, close=True))
                    else:
                        ent["detail"].append(self._make_poly_d(poly, jitter=0.22, close=True))
                    if detail_lvl >= 2 and abs(poly[1][0] - poly[0][0]) > 22:
                        for df in (0.33, 0.67):
                            dp = self._bilerp_project(q[0], q[1], q[2], q[3], df, 0.46)
                            r = 2.6
                            dpoly = [(dp[0] - r, dp[1] + r), (dp[0] - r, dp[1] - r * 0.6), (dp[0], dp[1] - r * 1.4), (dp[0] + r, dp[1] - r * 0.6), (dp[0] + r, dp[1] + r)]
                            ent["washes"].append((self._make_wash_d(dpoly, bleed=0.2), "win_lit", 0.64))
                            ent["detail"].append(self._make_poly_d(dpoly, jitter=0.12))
        else:
            apex = (sum(p[0] for p in top_corners) * 0.25, t_fl[1] + roof_h, sum(p[2] for p in top_corners) * 0.25)
            p_ap = self.cam.project(*apex)
            p_fl, p_fr, p_br, p_bl = [self.cam.project(*p) for p in top_corners]
            for tri, r_col in (([p_fl, p_fr, p_ap], role), ([p_fr, p_br, p_ap], shade_role), ([p_bl, p_fl, p_ap], role)):
                area = (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0])
                if area < -3.0:
                    ent["undercoats"].append(self._make_wash_d(tri, bleed=0.25))
                    ent["washes"].append((self._make_wash_d(tri, bleed=0.8), r_col, 0.78 if detail_lvl >= 1 else 0.40))
                    if detail_lvl >= 1:
                        ent["main"].append(self._make_poly_d(tri, jitter=0.26, close=True))
                    else:
                        ent["detail"].append(self._make_poly_d(tri, jitter=0.22, close=True))
            ent["pen_pts"].append(p_ap)
            return apex

    def add_3d_building(self, cx, cz, bw, bh, bd, yaw_deg, archetype, tier, detail_lvl, stage_id):
        ent = {
            "depth": cz, "stage": stage_id, "undercoats": [], "washes": [],
            "main": [], "detail": [], "hatch": [], "pen_pts": [], "detail_lvl": detail_lvl,
        }
        is_peak = (tier == "peak")
        if detail_lvl == 0:
            lit_role, shade_role, roof_role = "distant", "distant_shade", "distant_shade"
        else:
            lit_role = "peak_lit" if is_peak else ("high_lit" if tier == "high" else "facade")
            shade_role = "peak_shadow" if is_peak else "shadow"
            roof_role = "peak_roof" if is_peak else "roof"

        if archetype in ("art_deco_spire", "stepped_chrysler"):
            pod_h = bh * 0.26
            self.add_3d_box_volume(ent, cx, 0, cz, bw, pod_h, bd, yaw_deg, lit_role, shade_role,
                                   detail_lvl=detail_lvl, win_style="rect", win_cols=3, storefront="arcade", is_peak=is_peak)
            self.add_3d_box_volume(ent, cx, pod_h, cz, bw * 0.80, bh - pod_h, bd * 0.80, yaw_deg, lit_role, shade_role,
                                   detail_lvl=detail_lvl, win_style="rect", win_cols=3, storefront=None, is_peak=is_peak)
            cr_h = 20.0
            self.add_3d_box_volume(ent, cx, bh, cz, bw * 0.52, cr_h, bd * 0.52, yaw_deg, roof_role, shade_role,
                                   detail_lvl=max(0, detail_lvl - 1), win_style="rect", win_cols=1, storefront=None, is_peak=is_peak)
            p_base = self.cam.project(cx, bh + cr_h, cz)
            p_tip = self.cam.project(cx, bh + cr_h + (32.0 if archetype == "stepped_chrysler" else 26.0), cz)
            sc = self.cam.scale_at(cz)
            if archetype == "stepped_chrysler" and detail_lvl >= 1:
                for rw, rh, op_r in ((bw * 0.25 * sc, 15.0 * sc, 0.84), (bw * 0.16 * sc, 9.5 * sc, 0.66)):
                    apts = [(p_base[0] + math.cos(math.pi - math.pi * k / 10) * rw,
                             p_base[1] - math.sin(math.pi - math.pi * k / 10) * rh) for k in range(11)]
                    ent["undercoats"].append(self._make_wash_d(apts, bleed=0.2))
                    ent["washes"].append((self._make_wash_d(apts, bleed=0.6), roof_role, op_r))
                    ent["main"].append(self._make_poly_d(apts, jitter=0.20))
                ent["main"].append(self._make_ink_line_d((p_base[0], p_base[1] - 15.0 * sc), p_tip, overshoot=0.3, jitter=0.18))
            else:
                (ent["main"] if detail_lvl >= 1 else ent["detail"]).append(self._make_ink_line_d(p_base, p_tip, overshoot=0.3, jitter=0.18))
            ent["pen_pts"].append(p_tip)

        elif archetype == "domed_pavilion":
            b_lit = "distant" if detail_lvl == 0 else "limestone"
            b_sh = "distant_shade" if detail_lvl == 0 else "shadow"
            d_col = "distant_shade" if detail_lvl == 0 else "verdigris"
            self.add_3d_box_volume(ent, cx, 0, cz, bw, bh, bd, yaw_deg, b_lit, b_sh,
                                   detail_lvl=detail_lvl, win_style="arched", win_cols=3, storefront="arcade", is_peak=is_peak)
            drum_h = 16.0
            self.add_3d_box_volume(ent, cx, bh, cz, bw * 0.72, drum_h, bd * 0.72, yaw_deg, b_lit, b_sh,
                                   detail_lvl=max(0, detail_lvl - 1), win_style="arched", win_cols=2, storefront=None, is_peak=False)
            p_dc = self.cam.project(cx, bh + drum_h, cz)
            sc = self.cam.scale_at(cz)
            dr = bw * 0.40 * sc
            dome_pts = [(p_dc[0] + math.cos(math.pi - math.pi * k / 12) * dr,
                         p_dc[1] - math.sin(math.pi - math.pi * k / 12) * dr * 1.22) for k in range(13)]
            ent["undercoats"].append(self._make_wash_d(dome_pts, bleed=0.2))
            ent["washes"].append((self._make_wash_d(dome_pts, bleed=0.7), d_col, 0.84 if detail_lvl >= 1 else 0.46))
            (ent["main"] if detail_lvl >= 1 else ent["detail"]).append(self._make_poly_d(dome_pts, jitter=0.24))
            if detail_lvl >= 1:
                for rib in (-0.42, -0.14, 0.14, 0.42):
                    rpts = [(p_dc[0] + rib * dr * 0.88, p_dc[1]), (p_dc[0] + rib * dr * 0.56, p_dc[1] - dr * 0.72), (p_dc[0], p_dc[1] - dr * 1.22)]
                    ent["detail"].append(self._make_poly_d(rpts, jitter=0.14))
            lt_y = p_dc[1] - dr * 1.22
            (ent["main"] if detail_lvl >= 1 else ent["detail"]).append(self._make_ink_line_d((p_dc[0], lt_y), (p_dc[0], lt_y - 15.0 * sc), overshoot=0.2, jitter=0.16))
            ent["pen_pts"].append((p_dc[0], lt_y - 13.0 * sc))

        elif archetype == "gothic_clock":
            shaft_h = bh - 26.0
            self.add_3d_box_volume(ent, cx, 0, cz, bw * 0.88, shaft_h, bd * 0.88, yaw_deg, lit_role, shade_role,
                                   detail_lvl=detail_lvl, win_style="lancet", win_cols=2, storefront="arcade", is_peak=is_peak)
            gal_top = self.add_3d_box_volume(ent, cx, shaft_h, cz, bw * 1.02, 26.0, bd * 1.02, yaw_deg, lit_role, shade_role,
                                             detail_lvl=max(0, detail_lvl - 1), win_style="rect", win_cols=0, storefront=None, is_peak=is_peak)
            if detail_lvl >= 1:
                rad = math.radians(yaw_deg)
                fx, fz = cx + math.sin(rad) * (bd * 0.52), cz - math.cos(rad) * (bd * 0.52)
                p_clk = self.cam.project(fx, shaft_h + 13.0, fz)
                sc = self.cam.scale_at(fz)
                cr = max(3.2, min(8.8, bw * 0.22 * sc))
                cpts = [(p_clk[0] + math.cos(2 * math.pi * k / 14) * cr, p_clk[1] + math.sin(2 * math.pi * k / 14) * cr) for k in range(15)]
                ent["washes"].append((self._make_wash_d(cpts, bleed=0.25), "win_lit", 0.64))
                ent["detail"].append(self._make_poly_d(cpts, jitter=0.14))
                ent["detail"].append(self._make_ink_line_d(p_clk, (p_clk[0], p_clk[1] - cr * 0.62), overshoot=0.08, jitter=0.08))
                ent["detail"].append(self._make_ink_line_d(p_clk, (p_clk[0] + cr * 0.52, p_clk[1] + cr * 0.20), overshoot=0.08, jitter=0.08))
            apex = self.add_3d_pitched_roof(ent, gal_top, roof_h=34.0, role=roof_role, shade_role=shade_role, detail_lvl=detail_lvl)
            p_ap = self.cam.project(*apex)
            p_fin = self.cam.project(apex[0], apex[1] + 15.0, apex[2])
            (ent["main"] if detail_lvl >= 1 else ent["detail"]).append(self._make_ink_line_d(p_ap, p_fin, overshoot=0.2, jitter=0.14))

        elif archetype == "haussmann_mansion":
            top_c = self.add_3d_box_volume(ent, cx, 0, cz, bw, bh, bd, yaw_deg, lit_role, shade_role,
                                           detail_lvl=detail_lvl, win_style="french", win_cols=3, storefront="cafe_awning", balcony=True)
            self.add_3d_pitched_roof(ent, top_c, roof_h=15.0, role=roof_role, shade_role=shade_role, detail_lvl=detail_lvl, mansard=True)

        elif archetype == "machiya_shop":
            top_c = self.add_3d_box_volume(ent, cx, 0, cz, bw, bh, bd, yaw_deg, lit_role, shade_role,
                                           detail_lvl=detail_lvl, win_style="french", win_cols=2, storefront="machiya")
            self.add_3d_pitched_roof(ent, top_c, roof_h=12.0, role=roof_role, shade_role=shade_role, detail_lvl=detail_lvl, mansard=False)

        elif archetype == "industrial_loft":
            self.add_3d_box_volume(ent, cx, 0, cz, bw, bh, bd, yaw_deg, lit_role, shade_role,
                                   detail_lvl=detail_lvl, win_style="atelier", win_cols=2, storefront="loft_shop")
            if detail_lvl >= 1:
                p_b = self.cam.project(cx + bw * 0.14, bh, cz)
                sc = self.cam.scale_at(cz)
                tw, th, lg = 9.0 * sc, 9.0 * sc, 7.0 * sc
                ent["detail"].append(self._make_ink_line_d((p_b[0] - tw * 0.4, p_b[1]), (p_b[0] - tw * 0.35, p_b[1] - lg), overshoot=0.1, jitter=0.10))
                ent["detail"].append(self._make_ink_line_d((p_b[0] + tw * 0.4, p_b[1]), (p_b[0] + tw * 0.35, p_b[1] - lg), overshoot=0.1, jitter=0.10))
                tank = [(p_b[0] - tw * 0.5, p_b[1] - lg), (p_b[0] - tw * 0.5, p_b[1] - lg - th),
                        (p_b[0], p_b[1] - lg - th - 4.5 * sc), (p_b[0] + tw * 0.5, p_b[1] - lg - th), (p_b[0] + tw * 0.5, p_b[1] - lg)]
                ent["undercoats"].append(self._make_wash_d(tank, bleed=0.2))
                ent["washes"].append((self._make_wash_d(tank, bleed=0.5), roof_role, 0.72))
                ent["detail"].append(self._make_poly_d(tank, jitter=0.18, close=True))

        elif archetype == "gabled_house":
            top_c = self.add_3d_box_volume(ent, cx, 0, cz, bw, bh, bd, yaw_deg, lit_role, shade_role,
                                           detail_lvl=detail_lvl, win_style="rect", win_cols=2, storefront="loft_shop")
            self.add_3d_pitched_roof(ent, top_c, roof_h=14.0, role=roof_role, shade_role=shade_role, detail_lvl=detail_lvl, mansard=False)

        else:
            self.add_3d_box_volume(ent, cx, 0, cz, bw, bh, bd, yaw_deg, lit_role, shade_role,
                                   detail_lvl=detail_lvl, win_style="arched", win_cols=3 if bw > 34 else 2,
                                   storefront="arcade" if detail_lvl >= 2 else None)

        self.entities.append(ent)

    def add_3d_stone_bridge(self, x1, x2, cz, arch_h=15.0, stage_id=6):
        ent = {"depth": cz, "stage": stage_id, "undercoats": [], "washes": [], "main": [], "detail": [], "hatch": [], "pen_pts": [], "detail_lvl": 2}
        n_arch = 3
        p_bl, p_br = self.cam.project(x1, 0, cz), self.cam.project(x2, 0, cz)
        p_tl, p_tr = self.cam.project(x1, arch_h + 7.5, cz), self.cam.project(x2, arch_h + 7.5, cz)
        ent["undercoats"].append(self._make_wash_d([p_bl, p_br, p_tr, p_tl], bleed=0.3))
        ent["washes"].append((self._make_wash_d([p_bl, p_br, p_tr, p_tl], bleed=0.8), "limestone", 0.66))
        ent["main"].append(self._make_ink_line_d(p_tl, p_tr, overshoot=1.8, jitter=0.32))
        ent["detail"].append(self._make_ink_line_d(self.cam.project(x1, arch_h + 4.2, cz), self.cam.project(x2, arch_h + 4.2, cz), overshoot=1.0, jitter=0.22))
        dx = (x2 - x1) / n_arch
        for k in range(n_arch):
            ax0, ax1 = x1 + k * dx + dx * 0.14, x1 + (k + 1) * dx - dx * 0.14
            axm, hw = (ax0 + ax1) * 0.5, (ax1 - ax0) * 0.5
            apts = [self.cam.project(axm + math.cos(math.pi - math.pi * s / 8.0) * hw, 1.5 + math.sin(math.pi - math.pi * s / 8.0) * (arch_h - 1.5), cz) for s in range(9)]
            vault = [self.cam.project(ax0, 0, cz)] + apts + [self.cam.project(ax1, 0, cz)]
            ent["washes"].append((self._make_wash_d(vault, bleed=0.25), "vault", 0.54))
            ent["main"].append(self._make_poly_d(apts, jitter=0.18))
        ent["pen_pts"].extend([p_tl, p_tr])
        self.entities.append(ent)

    def add_3d_tree(self, wx, wz, height, stage_id):
        ent = {"depth": wz - 2.0, "stage": stage_id, "undercoats": [], "washes": [], "main": [], "detail": [], "hatch": [], "pen_pts": [], "detail_lvl": 2}
        base, top = self.cam.project(wx, 0, wz), self.cam.project(wx, height, wz)
        h_px = max(14.0, base[1] - top[1])
        cx, by = base
        puffs = [
            (-h_px * 0.24, -h_px * 0.62, h_px * 0.28, h_px * 0.23, "foliage", 0.58),
            (h_px * 0.20, -h_px * 0.65, h_px * 0.29, h_px * 0.24, "foliage_dark", 0.52),
            (0.0, -h_px * 0.84, h_px * 0.28, h_px * 0.23, "foliage", 0.62),
        ]
        for ox, oy, rx, ry, role, op in puffs:
            cpts = [(cx + ox + math.cos(2 * math.pi * k / 9) * rx, by + oy + math.sin(2 * math.pi * k / 9) * ry) for k in range(9)]
            ent["undercoats"].append(self._make_wash_d(cpts, bleed=0.25))
            ent["washes"].append((self._make_wash_d(cpts, bleed=1.8), role, op))
        ent["detail"].append(self._make_ink_line_d((cx - 1.0, by), (cx - 0.3, by - h_px * 0.48), overshoot=0.25, jitter=0.22))
        ent["detail"].append(self._make_ink_line_d((cx + 1.1, by), (cx + 0.8, by - h_px * 0.45), overshoot=0.25, jitter=0.22))
        canopy = [
            (cx - h_px * 0.38, by - h_px * 0.48), (cx - h_px * 0.46, by - h_px * 0.66),
            (cx - h_px * 0.26, by - h_px * 0.88), (cx - h_px * 0.04, by - h_px * 1.04),
            (cx + h_px * 0.22, by - h_px * 0.96), (cx + h_px * 0.44, by - h_px * 0.78),
            (cx + h_px * 0.44, by - h_px * 0.54), (cx + h_px * 0.24, by - h_px * 0.44),
        ]
        ent["main"].append(self._make_poly_d(canopy, jitter=0.90))
        ent["pen_pts"].append((cx, by - h_px * 0.8))
        self.entities.append(ent)

    def add_3d_streetlamp(self, wx, wz, facing=1, stage_id=4):
        ent = {"depth": wz - 3.0, "stage": stage_id, "undercoats": [], "washes": [], "main": [], "detail": [], "hatch": [], "pen_pts": [], "detail_lvl": 2}
        b, t = self.cam.project(wx, 0, wz), self.cam.project(wx, 23.0, wz)
        sc = self.cam.scale_at(wz)
        ent["detail"].append(self._make_ink_line_d(b, t, overshoot=0.25, jitter=0.16))
        arm = [(t[0], t[1] + 2 * sc), (t[0] + facing * 3.8 * sc, t[1] - 2.2 * sc), (t[0] + facing * 6.5 * sc, t[1] + 0.5 * sc)]
        ent["detail"].append(self._make_poly_d(arm, jitter=0.10))
        lx, ly = arm[-1]
        r = max(1.8, 3.0 * sc)
        ent["washes"].append((self._make_wash_d([(lx - r, ly), (lx + r, ly), (lx + r * 0.8, ly + r * 1.6), (lx - r * 0.8, ly + r * 1.6)], bleed=0.9), "win_lit", 0.94))
        self.entities.append(ent)

    def add_3d_scale_figure(self, wx, wz, stage_id, wy=0.0):
        """Classic architect's 10px hand-inked pedestrian scale figure (gives buildings monumental scale!)."""
        ent = {"depth": wz - 4.0, "stage": stage_id, "undercoats": [], "washes": [], "main": [], "detail": [], "hatch": [], "pen_pts": [], "detail_lvl": 2}
        b = self.cam.project(wx, wy, wz)
        h = self.cam.project(wx, wy + 11.5, wz)
        px, py = b
        hh = max(6.0, b[1] - h[1])
        # Tiny head + expressive coat silhouette + 2 walking legs + cast shadow!
        ent["detail"].append(self._make_ink_line_d((px - 0.8, py), (px - 0.3, py - hh * 0.45), overshoot=0.1, jitter=0.1))
        ent["detail"].append(self._make_ink_line_d((px + 1.1, py), (px + 0.5, py - hh * 0.45), overshoot=0.1, jitter=0.1))
        coat = [(px - 1.8, py - hh * 0.38), (px - 1.4, py - hh * 0.82), (px + 1.4, py - hh * 0.82), (px + 1.8, py - hh * 0.38)]
        ent["washes"].append((self._make_wash_d(coat, bleed=0.2), "vault", 0.72))
        ent["detail"].append(self._make_poly_d(coat, jitter=0.12, close=True))
        # Tiny head dot
        ent["detail"].append(self._make_ink_line_d((px - 0.5, py - hh * 0.95), (px + 0.5, py - hh * 0.95), overshoot=0.3, jitter=0.05))
        # Cast shadow on promenade
        ent["detail"].append(self._make_ink_line_d((px, py), (px + hh * 0.55, py + 1.2), overshoot=0.2, jitter=0.1))
        self.entities.append(ent)

    def add_3d_catenary_wire(self, p1_3d, p2_3d, sag=10.0, stage_id=6):
        ent = {"depth": min(p1_3d[2], p2_3d[2]) - 5.0, "stage": stage_id, "undercoats": [], "washes": [], "main": [], "detail": [], "hatch": [], "pen_pts": [], "detail_lvl": 2}
        pts = []
        for k in range(9):
            u = k / 8.0
            wx = p1_3d[0] + (p2_3d[0] - p1_3d[0]) * u
            wy = p1_3d[1] + (p2_3d[1] - p1_3d[1]) * u - sag * math.sin(math.pi * u)
            wz = p1_3d[2] + (p2_3d[2] - p1_3d[2]) * u
            pts.append(self.cam.project(wx, wy, wz))
        ent["detail"].append(self._make_poly_d(pts, jitter=0.15))
        self.entities.append(ent)


def build_perspective_city_svg(total_contribs, weeks, theme="light", uid="skl"):
    is_dark = (theme == "dark")
    w52 = weeks[-52:] if len(weeks) >= 52 else weeks
    biweeks = [sum(d["contributionCount"] for w in w52[i:i + 2] for d in w["contributionDays"]) for i in range(0, len(w52), 2)]
    while len(biweeks) < 26:
        biweeks.append(0)
    max_c = max(biweeks) or 1
    ratios = [(c / max_c) ** 0.68 if c > 0 else 0.10 for c in biweeks]

    cam = Camera3D(cx=452.0, cy=274.0, focal=540.0, cam_x=0.0, cam_y=40.0, cam_z=-245.0)
    city = PerspectiveCityBuilder(cam, seed=2026)

    # ═══════════════════════════════════════════════════════════════════════════
    # LAYER 0 · DISTANT ATMOSPHERIC HORIZON METROPOLIS (z = 590 .. 820, 18 Misty Towers!)
    # Pure atmospheric cerulean/slate watercolor depth — zero distracting bright accents!
    # ═══════════════════════════════════════════════════════════════════════════
    bg_towers = [
        (-520, 620, 68, 165, 54, 24, "art_deco_spire"),
        (-435, 660, 64, 145, 50, 20, "haussmann_mansion"),
        (-355, 690, 62, 188, 52, 18, "domed_pavilion"),
        (-275, 650, 66, 150, 52, 16, "industrial_loft"),
        (-200, 720, 64, 198, 54, 12, "stepped_chrysler"),
        (-125, 710, 60, 160, 50, 10, "palazzo"),
        (-58,  790, 58, 175, 50, 6,  "gabled_house"),
        (0,    840, 70, 232, 58, 0,  "gothic_clock"),       # Soaring distant cathedral spire right at VP!
        (68,   780, 60, 172, 50, -6, "palazzo"),
        (138,  710, 64, 195, 54, -10,"art_deco_spire"),
        (215,  690, 66, 165, 52, -12,"domed_pavilion"),
        (295,  660, 64, 185, 52, -16,"haussmann_mansion"),
        (375,  650, 66, 192, 54, -18,"stepped_chrysler"),
        (460,  640, 64, 158, 50, -20,"industrial_loft"),
        (545,  620, 66, 148, 52, -24,"gabled_house"),
        (630,  600, 64, 134, 50, -26,"palazzo"),
    ]
    for idx, (bx, bz, bw, bh, bd, yaw, arch) in enumerate(bg_towers):
        r = ratios[(idx * 2) % 26]
        stg = max(1, min(11, 1 + int(((bx + 540) / 1180.0) * 10)))
        city.add_3d_building(bx, bz, bw, bh * (0.82 + 0.28 * r), bd, yaw, arch, "bg", detail_lvl=0, stage_id=stg)

    # ═══════════════════════════════════════════════════════════════════════════
    # LAYER 1 · SECOND-ROW HERO SKYLINE TERRACE (z = 380 .. 520, 16 Soaring Landmarks!)
    # Driven directly by Yeman's 52-week contribution bursts — towering dramatic silhouettes!
    # ═══════════════════════════════════════════════════════════════════════════
    mid_rear = [
        # Left Bank Terraced Skyline (Jan -> Jun)
        (-395, 410, 58, 138, 48, 32, "haussmann_mansion", "high", 1),
        (-330, 435, 56, 128, 46, 28, "industrial_loft",   "high", 2),
        (-258, 425, 62, 198, 52, 26, "art_deco_spire",    "peak", 3),   # Grand Left April-Peak Art-Deco Skyscraper!
        (-192, 465, 54, 132, 44, 22, "machiya_shop",      "mid",  4),
        (-132, 495, 52, 118, 42, 18, "gabled_house",      "mid",  5),
        (-78,  525, 48, 108, 40, 14, "palazzo",           "mid",  5),
        # Right Bank Terraced Skyline (Jul -> Dec Hero Cluster!)
        (76,   525, 48, 112, 40, -14,"palazzo",           "mid",  7),
        (132,  485, 54, 135, 44, -18,"machiya_shop",      "high", 8),
        (192,  445, 60, 188, 52, -22,"domed_pavilion",    "peak", 8),   # Soaring Verdigris-Copper Domed Cathedral!
        (258,  425, 56, 140, 48, -26,"haussmann_mansion", "high", 9),
        (320,  415, 60, 194, 52, -28,"gothic_clock",      "peak", 9),   # Monumental Corbeled Gothic Clock Tower!
        (392,  405, 62, 202, 54, -30,"stepped_chrysler",  "peak", 10),  # Monumental Chrysler Sunburst Skyscraper!
        (468,  425, 56, 138, 48, -32,"industrial_loft",   "high", 11),
        (538,  440, 54, 118, 44, -34,"gabled_house",      "mid",  12),
    ]
    for idx, (bx, bz, bw, bh, bd, yaw, arch, tier, stg) in enumerate(mid_rear):
        r = ratios[(idx * 2 + 1) % 26]
        scale_h = 0.90 + 0.20 * r if tier == "peak" else 0.80 + 0.34 * r
        city.add_3d_building(bx, bz, bw, bh * scale_h, bd, yaw, arch, tier, detail_lvl=2 if tier == "peak" else 1, stage_id=stg)

    # ═══════════════════════════════════════════════════════════════════════════
    # LAYER 2 · STEEP 2-POINT RECEDING GRAND CANAL & BOULEVARD AVENUES (z = 165 .. 400)
    # Angled steeply (+42..+48 deg left, -42..-48 deg right) so entire facades rush toward VP!
    # ═══════════════════════════════════════════════════════════════════════════
    # Left Boulevard Promenade (sweeping from close foreground-left straight toward VP!)
    left_ave = [
        (-242, 175, 56, 136, 62, 46, "haussmann_mansion", "high", 1),   # Hero foreground-left Parisian corner mansion!
        (-196, 238, 50, 96,  54, 44, "machiya_shop",      "mid",  2),
        (-152, 294, 48, 108, 52, 42, "industrial_loft",   "high", 3),
        (-112, 348, 46, 84,  48, 38, "gabled_house",      "mid",  4),
        (-78,  400, 42, 74,  44, 34, "palazzo",           "mid",  5),
    ]
    for idx, (bx, bz, bw, bh, bd, yaw, arch, tier, stg) in enumerate(left_ave):
        r = ratios[idx % 26]
        city.add_3d_building(bx, bz, bw, bh * (0.86 + 0.22 * r), bd, yaw, arch, tier, detail_lvl=2, stage_id=stg)

    # Right Boulevard Promenade (receding toward VP, stepping back gently on far right for generous `yeman` signature cushion!)
    right_ave = [
        (74,  400, 42, 76,  44, -34, "gabled_house",      "mid",  7),
        (108, 348, 46, 92,  48, -38, "machiya_shop",      "high", 8),
        (148, 296, 48, 108, 52, -42, "haussmann_mansion", "high", 9),
        (194, 252, 50, 94,  54, -44, "industrial_loft",   "mid",  10),
        (256, 286, 48, 76,  48, -36, "machiya_shop",      "mid",  11),
        (324, 314, 48, 66,  46, -32, "gabled_house",      "mid",  12),
    ]
    for idx, (bx, bz, bw, bh, bd, yaw, arch, tier, stg) in enumerate(right_ave):
        r = ratios[(14 + idx) % 26]
        city.add_3d_building(bx, bz, bw, bh * (0.86 + 0.22 * r), bd, yaw, arch, tier, detail_lvl=2, stage_id=stg)

    # ═══════════════════════════════════════════════════════════════════════════
    # LAYER 3 · BRIDGES, RECEDING STREETLAMPS, TREES, CATENARY WIRES & SCALE FIGURES!
    # ═══════════════════════════════════════════════════════════════════════════
    city.add_3d_stone_bridge(-58, 54, 375, arch_h=16.5, stage_id=6)
    city.add_3d_stone_bridge(-48, 44, 545, arch_h=14.0, stage_id=6)

    # Receding Parisian streetlamps marching down BOTH sides of the canal promenade!
    for wz, stg in ((185, 1), (252, 3), (322, 5)):
        city.add_3d_streetlamp(-62 + (wz - 185) * 0.11, wz, facing=1, stage_id=stg)
    for wz, stg in ((215, 9), (288, 8), (345, 7)):
        city.add_3d_streetlamp(56 - (wz - 215) * 0.11, wz, facing=-1, stage_id=stg)

    # Lush olive-sage watercolor trees positioned cleanly INSIDE viewport!
    city.add_3d_tree(-166, 200, 36.0, stage_id=2)
    city.add_3d_tree(-96,  290, 30.0, stage_id=4)
    city.add_3d_tree(96,   288, 30.0, stage_id=8)
    city.add_3d_tree(366,  286, 36.0, stage_id=12)

    # Tiny classic architectural scale figures strolling along the promenade (instant monumental scale!)
    city.add_3d_scale_figure(-122, 205, stage_id=2)
    city.add_3d_scale_figure(-112, 212, stage_id=2)
    city.add_3d_scale_figure(82,   242, stage_id=8)
    city.add_3d_scale_figure(-14,  372, stage_id=6, wy=23.5)  # strolling ON TOP of the stone bridge deck!

    # Delicate sagging 3D perspective catenary tram/power wires across the avenue!
    city.add_3d_catenary_wire((-168, 72, 245), (156, 76, 255), sag=14.0, stage_id=6)
    city.add_3d_catenary_wire((-122, 62, 325), (116, 65, 330), sag=10.0, stage_id=6)

    # Sort ALL 50+ 3D entities strictly BACK-TO-FRONT by depth `wz` descending!
    city.entities.sort(key=lambda e: e["depth"], reverse=True)

    # ── Perspective Promenade Curbs, Canal Wash & Shimmering Building Reflections! ──
    vp = (cam.cx, cam.cy)
    b_l0, b_r0 = cam.project(-66, 0, 115), cam.project(62, 0, 115)
    b_l1, b_r1 = cam.project(-38, 0, 620), cam.project(36, 0, 620)
    canal_wash_d = city._make_wash_d([b_l0, b_r0, b_r1, b_l1], bleed=3.0)

    # Sidewalk / stone promenade quay slabs flanking the canal
    q_l = [cam.project(-265, 0, 140), b_l0, b_l1, cam.project(-105, 0, 560)]
    q_r = [b_r0, cam.project(235, 0, 155), cam.project(105, 0, 560), b_r1]
    quay_left_d = city._make_wash_d(q_l, bleed=3.0)
    quay_right_d = city._make_wash_d(q_r, bleed=3.0)

    boulevard_guides = [
        city._make_ink_line_d((54, cam.cy), (946, cam.cy), overshoot=2.0, jitter=0.42),
        city._make_ink_line_d(b_l0, b_l1, overshoot=2.0, jitter=0.38),
        city._make_ink_line_d(b_r0, b_r1, overshoot=2.0, jitter=0.38),
        city._make_ink_line_d(cam.project(-145, 0, 130), cam.project(-78, 0, 500), overshoot=1.5, jitter=0.32),
        city._make_ink_line_d(cam.project(140, 0, 130), cam.project(74, 0, 500), overshoot=1.5, jitter=0.32),
    ]
    # Shimmering horizontal water ripples & subtle vertical golden reflections in the canal!
    ripple_lines = []
    for rz in (148, 175, 206, 242, 285, 338, 415, 480):
        rl = cam.project(-36 + (rz - 148) * 0.04, 0, rz)
        rr = cam.project(32 - (rz - 148) * 0.04, 0, rz)
        ripple_lines.append(city._make_ink_line_d(rl, rr, overshoot=0.5, jitter=0.32))
    # Soft watercolor reflection patches shimmering down the canal
    refl_washes = [
        (city._make_wash_d([cam.project(-46, 0, 165), cam.project(-18, 0, 165), cam.project(-14, 0, 290), cam.project(-36, 0, 290)], bleed=2.0), "peak_lit", 0.16),
        (city._make_wash_d([cam.project(14, 0, 175), cam.project(42, 0, 175), cam.project(34, 0, 310), cam.project(12, 0, 310)], bleed=2.0), "verdigris", 0.15),
        (city._make_wash_d([cam.project(-8, 0, 190), cam.project(8, 0, 190), cam.project(6, 0, 330), cam.project(-6, 0, 330)], bleed=2.0), "win_lit", 0.20),
    ]

    # ── Continuous Fountain-Pen Drawing Timeline ──
    n_stages = 13
    t_sk_start = 0.22
    t_sk_dur = 4.45
    t_sk_end = t_sk_start + t_sk_dur
    t_sig_base = 5.02
    sig_time_scale = 0.68
    t_sig_end = t_sig_base + (2.71 - 0.26) * sig_time_scale
    t_pen_exit = t_sig_end + 0.42
    total = 11.60

    stage_windows = {}
    pen_waypoints = []
    stage_windows[0] = (t_sk_start, t_sk_start + 0.48)
    s0_pts = [(58, cam.cy), (452, cam.cy), (935, cam.cy), b_l0, vp, b_r0]
    for k, (px, py) in enumerate(s0_pts):
        pen_waypoints.append((t_sk_start + 0.48 * (k / (len(s0_pts) - 1)), px, py))

    cur_t = t_sk_start + 0.48
    per_stage = (t_sk_dur - 0.48) / 12.0
    for stg in range(1, 13):
        t0, t1 = cur_t, cur_t + per_stage
        stage_windows[stg] = (t0, t1)
        pts = []
        for e in city.entities:
            if e["stage"] == stg and e["pen_pts"]:
                pts.append(e["pen_pts"][0])
                pts.append(e["pen_pts"][-1])
        if not pts:
            gx = 90 + (stg / 12.0) * 800
            pts = [(gx, 210), (gx + 30, 250)]
        if len(pts) > 6:
            step = (len(pts) - 1) / 5.0
            pts = [pts[int(round(i * step))] for i in range(6)]
        for k, (px, py) in enumerate(pts):
            pen_waypoints.append((t0 + per_stage * (k / max(1, len(pts) - 1)), px, py))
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
    sig_tx, sig_ty, sig_scale = 738.0, 314.0, 0.40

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

    # ── Palette ──
    if not is_dark:
        bg = "#F4F1EA"
        ink = "#1C1A17"
        muted = "#736E64"
        faint = "#C6C0B4"
        border = "rgba(28, 26, 23, 0.09)"
        wash_colors = {
            "distant": "#C3CED8",
            "distant_shade": "#A4B4C4",
            "canal": f"url(#{uid}-cn)",
            "quay": "#D7CFC0",
            "facade": f"url(#{uid}-wf)",
            "high_lit": f"url(#{uid}-wh)",
            "shadow": f"url(#{uid}-ws)",
            "roof": "#77685D",
            "peak_lit": f"url(#{uid}-wp)",
            "limestone": "#ECE3D0",
            "verdigris": "#5D978A",
            "peak_shadow": "#AE6D44",
            "peak_roof": "#C16840",
            "awning": "#BA5B40",
            "noren": "#3B546E",
            "win_lit": "#EEB85C",
            "win_warm": "#DBC49C",
            "win_dark": "#5A6B7C",
            "vault": "#46505D",
            "foliage": "#7F9774",
            "foliage_dark": "#556E52",
        }
        sky_a, sky_b = "#A9C4D8", "#E6C7A0"
        cn_top, cn_bot = "#9EB7C8", "#DDD8CB"
        wf_top, wf_bot = "#EFE7D4", "#D9CCB3"
        wh_top, wh_bot = "#E5EBF0", "#C7D2DD"
        ws_top, ws_bot = "#93A2B4", "#6C7D92"
        wp_top, wp_bot = "#F2CCA0", "#D4955C"
        dot_glow = "#C16840"
        vig_hi, vig_lo = "#FFFFFF", "#6B5E48"
        tooth_op = "0.34"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.72" numOctaves="3" seed="7" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.45" diffuseConstant="0.68" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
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
            "distant": "#222C3D",
            "distant_shade": "#192130",
            "canal": f"url(#{uid}-cn)",
            "quay": "#1A1E28",
            "facade": f"url(#{uid}-wf)",
            "high_lit": f"url(#{uid}-wh)",
            "shadow": f"url(#{uid}-ws)",
            "roof": "#3E3948",
            "peak_lit": f"url(#{uid}-wp)",
            "limestone": "#3B3E4C",
            "verdigris": "#4E887C",
            "peak_shadow": "#3E291C",
            "peak_roof": "#CC8452",
            "awning": "#9E4D3B",
            "noren": "#2F4865",
            "win_lit": "#F2BF68",
            "win_warm": "#8E704C",
            "win_dark": "#181E2B",
            "vault": "#0B0D12",
            "foliage": "#415C4B",
            "foliage_dark": "#293D32",
        }
        sky_a, sky_b = "#273C58", "#4D3727"
        cn_top, cn_bot = "#263850", "#141720"
        wf_top, wf_bot = "#343B4B", "#212632"
        wh_top, wh_bot = "#3C4558", "#262C39"
        ws_top, ws_bot = "#1E2430", "#13161E"
        wp_top, wp_bot = "#7E593E", "#523724"
        dot_glow = "#D69464"
        vig_hi, vig_lo = "#FFFFFF", "#000000"
        tooth_op = "0.32"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="3" seed="9" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.3" diffuseConstant="0.55" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
      <feColorMatrix in="d" result="hi" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.30 0 0 0 -0.15"/>
      <feColorMatrix in="d" result="lo" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -0.60 0 0 0 0.30"/>
      <feMerge><feMergeNode in="lo"/><feMergeNode in="hi"/></feMerge>
    </filter>"""

    # ── CSS Keyframes (`pathLength="100"`) ──
    rules = []
    p_fs = ((total - 0.65) / total) * 100.0
    p_fe = ((total - 0.12) / total) * 100.0

    for stg in range(n_stages):
        t0, t1 = stage_windows[stg]
        p0 = (max(0.0, t0 - 0.005) / total) * 100.0
        p1 = (t1 / total) * 100.0
        pd0 = (max(0.0, t0 + (t1 - t0) * 0.28) / total) * 100.0
        pd1 = (min(t_sk_end + 0.35, t1 + 0.25) / total) * 100.0
        pw0 = (min(t_sk_end + 0.75, t1 + 0.12) / total) * 100.0
        pw1 = (min(t_sig_base + 0.65, t1 + 0.90) / total) * 100.0
        rules.append(f"""
    .{uid}-ik-{stg} {{
      stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0;
      animation: {uid}-aik-{stg} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-aik-{stg} {{
      0%, {max(0.0, p0 - 0.05):.3f}% {{ stroke-dashoffset: 100; opacity: 0; }}
      {p0:.3f}% {{ stroke-dashoffset: 100; opacity: 1; }}
      {p1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 1; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-dt-{stg} {{
      stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0;
      animation: {uid}-adt-{stg} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-adt-{stg} {{
      0%, {max(0.0, pd0 - 0.05):.3f}% {{ stroke-dashoffset: 100; opacity: 0; }}
      {pd0:.3f}% {{ stroke-dashoffset: 100; opacity: 1; }}
      {pd1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 1; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-uc-{stg} {{
      opacity: 0;
      animation: {uid}-auc-{stg} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-auc-{stg} {{
      0%, {max(0.0, p0 - 0.05):.3f}% {{ opacity: 0; }}
      {min(p1, p0 + 0.8):.3f}%, {p_fs:.3f}% {{ opacity: 1; }}
      {p_fe:.3f}%, 100% {{ opacity: 0; }}
    }}
    .{uid}-wc-{stg} {{
      opacity: 0;
      animation: {uid}-awc-{stg} {total:.2f}s ease-out infinite;
    }}
    @keyframes {uid}-awc-{stg} {{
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
      stroke-dasharray: {dash:.1f}; stroke-dashoffset: {dash:.1f}; opacity: 0;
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
      font-size: 9.5px; letter-spacing: 0.14em; fill: {muted};
    }}
    @media (prefers-reduced-motion: reduce) {{
      .{uid}-pen, .{uid}-sh, .{uid}-ao {{ display: none !important; }}
      [class^="{uid}-ik-"], [class^="{uid}-dt-"], [class^="{uid}-uc-"], [class^="{uid}-wc-"], .{uid}-sm0, .{uid}-sm1, .{uid}-sm2 {{
        animation: none !important; stroke-dashoffset: 0 !important; opacity: 1 !important;
      }}
    }}""")

    entity_groups = []
    for e in city.entities:
        stg = e["stage"]
        dl = e["detail_lvl"]
        parts = []
        if e["undercoats"]:
            uc_d = " ".join(d for d in e["undercoats"] if d)
            parts.append(f'        <path class="{uid}-uc-{stg}" d="{uc_d}" fill="{bg}" />')
        if e["washes"]:
            w_lines = [f'          <path d="{d}" fill="{wash_colors.get(role, wash_colors["facade"])}" fill-opacity="{op:.2f}" />'
                       for (d, role, op) in e["washes"] if d]
            flt = f' filter="url(#{uid}-wc-edge)"' if dl >= 1 else f' filter="url(#{uid}-mist)"'
            parts.append(f'        <g class="{uid}-wc-{stg}"{flt}>\n' + "\n".join(w_lines) + "\n        </g>")
        if e["hatch"]:
            hd = " ".join(d for d in e["hatch"] if d)
            parts.append(f'        <path class="{uid}-dt-{stg}" pathLength="100" d="{hd}" fill="none" stroke="{ink}" stroke-width="0.52" stroke-opacity="0.46" stroke-linecap="round" />')
        if e["detail"]:
            dd = " ".join(d for d in e["detail"] if d)
            dw = "0.72" if dl >= 2 else ("0.60" if dl == 1 else "0.46")
            dop = "0.78" if dl >= 2 else ("0.56" if dl == 1 else "0.22")
            parts.append(f'        <path class="{uid}-dt-{stg}" pathLength="100" d="{dd}" fill="none" stroke="{ink}" stroke-width="{dw}" stroke-opacity="{dop}" stroke-linecap="round" stroke-linejoin="round" />')
        if e["main"]:
            md = " ".join(d for d in e["main"] if d)
            mw = "1.34" if dl >= 2 else "1.02"
            mop = "0.92" if dl >= 2 else "0.78"
            parts.append(f'        <path class="{uid}-ik-{stg}" pathLength="100" d="{md}" fill="none" stroke="{ink}" stroke-width="{mw}" stroke-opacity="{mop}" stroke-linecap="round" stroke-linejoin="round" />')
        entity_groups.append("      <g>\n" + "\n".join(parts) + "\n      </g>")

    sig_mask_defs, sig_main_paths = [], []
    for idx, st in enumerate(sig_strokes):
        sig_mask_defs.append(f"""    <mask id="{uid}-m{idx}" maskUnits="userSpaceOnUse" x="0" y="0" width="600" height="200">
      <path class="{uid}-sm{idx}" fill="none" stroke="#ffffff" stroke-width="{st['mask_w']:.1f}" stroke-linecap="round" stroke-linejoin="round" d="{st['center_d']}" />
    </mask>""")
        sig_main_paths.append(f'      <path fill="{ink}" mask="url(#{uid}-m{idx})" d="{st["ribbon_d"]}" />')

    guide_d = " ".join(d for d in boulevard_guides if d)
    ripple_d = " ".join(d for d in ripple_lines if d)
    refl_elems = [f'        <path d="{d}" fill="{wash_colors.get(r, wash_colors["canal"])}" fill-opacity="{op:.2f}" />' for (d, r, op) in refl_washes]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 440" width="1000" height="440" role="img" aria-label="yeman — 3D Two-Point Perspective Hand-Drawn Ink and Watercolor Contribution Metropolis ({total_contribs:,} commits)">
  <title>yeman — 3D Two-Point Perspective Ink &amp; Watercolor Skyline ({total_contribs:,} commits)</title>
  <defs>
    <clipPath id="{uid}-card">
      <rect x="0" y="0" width="1000" height="440" rx="16" />
    </clipPath>
    <clipPath id="{uid}-viewport">
      <rect x="48" y="56" width="904" height="328" />
    </clipPath>
{paper_filter}
    <filter id="{uid}-wc-edge" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="11" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="2.2" xChannelSelector="R" yChannelSelector="G" result="disp"/>
      <feGaussianBlur in="disp" stdDeviation="0.38" />
    </filter>
    <filter id="{uid}-mist" x="-5%" y="-5%" width="110%" height="110%">
      <feGaussianBlur stdDeviation="1.15" />
    </filter>
    <radialGradient id="{uid}-vig" cx="50%" cy="46%" r="72%">
      <stop offset="0%" stop-color="{vig_hi}" stop-opacity="{0.22 if not is_dark else 0.03}" />
      <stop offset="68%" stop-color="{vig_hi}" stop-opacity="0" />
      <stop offset="100%" stop-color="{vig_lo}" stop-opacity="{0.11 if not is_dark else 0.16}" />
    </radialGradient>
    <radialGradient id="{uid}-sky1" cx="45%" cy="38%" r="48%">
      <stop offset="0%" stop-color="{sky_a}" stop-opacity="{0.26 if not is_dark else 0.30}" />
      <stop offset="62%" stop-color="{sky_a}" stop-opacity="{0.08 if not is_dark else 0.10}" />
      <stop offset="100%" stop-color="{sky_a}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="{uid}-sky2" cx="72%" cy="36%" r="44%">
      <stop offset="0%" stop-color="{sky_b}" stop-opacity="{0.24 if not is_dark else 0.24}" />
      <stop offset="65%" stop-color="{sky_b}" stop-opacity="{0.06 if not is_dark else 0.08}" />
      <stop offset="100%" stop-color="{sky_b}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="{uid}-cn" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{cn_top}"/><stop offset="100%" stop-color="{cn_bot}"/></linearGradient>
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
    <ellipse class="{uid}-wc-0" cx="452" cy="178" rx="360" ry="128" fill="url(#{uid}-sky1)" />
    <ellipse class="{uid}-wc-6" cx="715" cy="170" rx="285" ry="118" fill="url(#{uid}-sky2)" />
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
    <text class="{uid}-mono" x="68" y="38.5">YEMAN · PERSPECTIVE METROPOLIS · {total_contribs:,} COMMITS</text>
    <text class="{uid}-mono" x="948" y="38.5" text-anchor="end">52 WEEKS · LIVE INK &amp; WASH</text>

    <g clip-path="url(#{uid}-viewport)">
      <!-- Perspective Stone Promenade Quays & Shimmering Canal Reflections -->
      <g class="{uid}-wc-0" filter="url(#{uid}-wc-edge)">
        <path d="{quay_left_d}" fill="{wash_colors['quay']}" fill-opacity="{0.30 if not is_dark else 0.45}" />
        <path d="{quay_right_d}" fill="{wash_colors['quay']}" fill-opacity="{0.26 if not is_dark else 0.42}" />
        <path d="{canal_wash_d}" fill="{wash_colors['canal']}" fill-opacity="{0.46 if not is_dark else 0.58}" />
{chr(10).join(refl_elems)}
      </g>
      <path class="{uid}-ik-0" pathLength="100" d="{guide_d}" fill="none" stroke="{ink}" stroke-width="0.72" stroke-opacity="0.32" stroke-linecap="round" />
      <path class="{uid}-dt-0" pathLength="100" d="{ripple_d}" fill="none" stroke="{ink}" stroke-width="0.56" stroke-opacity="0.22" stroke-linecap="round" />

      <!-- All 50+ 3D Perspective Buildings, Bridges, Streetlamps, Trees, Wires & Scale Figures! -->
{chr(10).join(entity_groups)}
    </g>

    <!-- Artist's Handwritten Signature Block (directly on continuous textured rag paper!) -->
    <g transform="translate({sig_tx:.1f}, {sig_ty:.1f}) scale({sig_scale:.3f})">
{chr(10).join(sig_main_paths)}
    </g>
    <g transform="translate(940, 356)">
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-cu)" />
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-sheen)" />
    </g>

    <text class="{uid}-mono" x="52" y="410">JAN — DEC · GITHUB.COM/YEMAN-SKER</text>
    <text class="{uid}-mono" x="948" y="410" text-anchor="end">3D PERSPECTIVE · FOUNTAIN PEN &amp; WATERCOLOR</text>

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
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/gh-persp-r2")
    json_src = sys.argv[2] if len(sys.argv) > 2 else "/tmp/yeman-contribs.json"
    out_dir.mkdir(parents=True, exist_ok=True)

    total_contribs, weeks = load_contributions(json_src if Path(json_src).exists() else None)
    light_svg = build_perspective_city_svg(total_contribs, weeks, theme="light", uid="skl")
    dark_svg = build_perspective_city_svg(total_contribs, weeks, theme="dark", uid="skd")

    (out_dir / "perspective-skyline-light.svg").write_text(light_svg, encoding="utf-8")
    (out_dir / "perspective-skyline-dark.svg").write_text(dark_svg, encoding="utf-8")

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

    print(f"Built 3D Perspective City R2: light={len(light_svg)//1024}KB, dark={len(dark_svg)//1024}KB for {total_contribs} commits -> {out_dir}")


if __name__ == "__main__":
    main()
