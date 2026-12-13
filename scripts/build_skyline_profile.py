#!/usr/bin/env python3
"""
Builds the Architectural Isometric Contribution Skyline + Live Fountain-Pen Sketch & Signature
for https://github.com/Yeman-sker/Yeman-sker.

Zero external Python dependencies (runs cleanly in GitHub Actions with Python 3 stdlib!).
Generates:
  - assets/skyline-light.svg  (300gsm archival cotton rag paper, ceramic towers, copper peak caps)
  - assets/skyline-dark.svg   (matte obsidian stock, charcoal-slate towers, warm copper peak caps)
"""

import json
import math
import os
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


def build_skyline_grid(weeks):
    """
    Aggregate 52-53 weeks into 26 clean architectural bays (2 weeks per bay) x 3 depth tiers:
      - Row 0 (back):  Mon-Tue commits
      - Row 1 (mid):   Wed-Thu commits
      - Row 2 (front): Fri-Sun commits
    Each bay produces monumental, legible isometric towers rather than noisy tiny dots.
    """
    # Take latest 52 weeks
    w52 = weeks[-52:] if len(weeks) >= 52 else weeks
    bays = []
    for i in range(0, len(w52), 2):
        pair = w52[i:i + 2]
        r0 = r1 = r2 = 0
        for w in pair:
            for d in w["contributionDays"]:
                wd = d["weekday"]  # 0=Sun, 1=Mon..6=Sat
                c = d["contributionCount"]
                if wd in (1, 2):
                    r0 += c
                elif wd in (3, 4):
                    r1 += c
                else:
                    r2 += c
        bays.append((r0, r1, r2))

    flat_max = max(max(b) for b in bays) or 1
    return bays, flat_max


def iso_tower_geometry(col, row, val, max_val):
    """
    Project (col in 0..25, row in 0..2) onto a wide, sculptural isometric terrace across 1000x440:
      - Gentle architectural elevation sweep from left (Jan) to right (Dec)
      - Back-to-front painter's order: row 0 -> 1 -> 2, col 0 -> 25
    """
    # Clean isometric diamond footprint (half-width rx=15.5, half-depth ry=7.8)
    rx, ry = 15.2, 7.6
    # Base origin centered beautifully inside 1000x440 (leaving clean breathing sky at top & signature corner below-right)
    cx = 92.0 + col * 31.2 + row * 11.5
    base_y = 266.0 - col * 1.15 + row * 17.5

    if val <= 0:
        h = 3.5
        is_peak = False
    else:
        norm = val / max_val
        h = 10.0 + 132.0 * (norm ** 0.66)
        is_peak = norm >= 0.48

    top_y = base_y - h
    # Top diamond vertices: N, E, S, W
    tN = (cx, top_y - ry)
    tE = (cx + rx, top_y)
    tS = (cx, top_y + ry)
    tW = (cx - rx, top_y)
    # Bottom visible vertices: E, S, W
    bE = (cx + rx, base_y)
    bS = (cx, base_y + ry)
    bW = (cx - rx, base_y)

    top_poly = f"{tN[0]:.1f},{tN[1]:.1f} {tE[0]:.1f},{tE[1]:.1f} {tS[0]:.1f},{tS[1]:.1f} {tW[0]:.1f},{tW[1]:.1f}"
    left_poly = f"{tW[0]:.1f},{tW[1]:.1f} {tS[0]:.1f},{tS[1]:.1f} {bS[0]:.1f},{bS[1]:.1f} {bW[0]:.1f},{bW[1]:.1f}"
    right_poly = f"{tS[0]:.1f},{tS[1]:.1f} {tE[0]:.1f},{tE[1]:.1f} {bE[0]:.1f},{bE[1]:.1f} {bS[0]:.1f},{bS[1]:.1f}"
    ridge_pt = tN  # rooftop peak point for the architect's pen contour!

    return {
        "col": col, "row": row, "val": val, "h": h, "is_peak": is_peak,
        "cx": cx, "base_y": base_y, "top_y": top_y,
        "tN": tN, "tE": tE, "tS": tS, "tW": tW, "bE": bE, "bS": bS, "bW": bW,
        "top_poly": top_poly, "left_poly": left_poly, "right_poly": right_poly,
        "ridge_pt": ridge_pt,
    }


def build_architect_sketch_path(towers):
    """
    Build ONE continuous, crisp architectural fountain-pen sketch line that traces the
    stepped isometric skyline contour (left-to-right across the tallest roof crest of each bay,
    dropping vertically along tower edges & stepping cleanly across rooftops like a real architect!).
    Returns (pts, d_str, total_len, col_times_frac) where pts are (x, y, tx, ty, s_cum, frac).
    """
    # Find tallest tower in each column (0..25) to define the dramatic skyline silhouette
    by_col = {}
    for tw in towers:
        c = tw["col"]
        if c not in by_col or tw["top_y"] < by_col[c]["top_y"]:
            by_col[c] = tw

    cols = sorted(by_col.keys())
    waypoints = []
    # Start gently on the left architectural datum baseline
    first = by_col[cols[0]]
    waypoints.append((first["tW"][0] - 22.0, first["base_y"] + 4.0))
    waypoints.append((first["tW"][0], first["base_y"] + 2.0))

    col_wp_idx = {}
    for c in cols:
        tw = by_col[c]
        # Climb up left vertical corner -> across top-north ridge -> over to right corner
        waypoints.append(tw["tW"])
        col_wp_idx[c] = len(waypoints)
        waypoints.append(tw["tN"])
        waypoints.append(tw["tE"])
    last = by_col[cols[-1]]
    waypoints.append((last["bE"][0], last["base_y"] + 2.0))
    waypoints.append((last["bE"][0] + 24.0, last["base_y"] + 2.0))

    # Build clean polyline SVG path & dense arc-length samples
    d_parts = [f"M {waypoints[0][0]:.2f} {waypoints[0][1]:.2f}"]
    for x, y in waypoints[1:]:
        d_parts.append(f"L {x:.2f} {y:.2f}")
    d_str = " ".join(d_parts)

    pts = []
    s_cum = 0.0
    col_s = {}
    for i in range(len(waypoints) - 1):
        x0, y0 = waypoints[i]
        x1, y1 = waypoints[i + 1]
        seg_len = math.hypot(x1 - x0, y1 - y0)
        if seg_len < 1e-5:
            continue
        tx, ty = (x1 - x0) / seg_len, (y1 - y0) / seg_len
        steps = max(2, int(math.ceil(seg_len / 5.0)))
        start_k = 0 if i == 0 else 1
        for k in range(start_k, steps + 1):
            u = k / steps
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u
            if pts:
                s_cum += math.hypot(x - pts[-1][0], y - pts[-1][1])
            pts.append((x, y, tx, ty, s_cum))
        for c, widx in col_wp_idx.items():
            if widx == i + 1:
                col_s[c] = s_cum

    total_len = s_cum or 1.0
    pts_norm = [(x, y, tx, ty, s, s / total_len) for (x, y, tx, ty, s) in pts]
    col_frac = {c: (s / total_len) for c, s in col_s.items()}
    return pts_norm, d_str, total_len, col_frac


def point_at_frac(pts, frac):
    frac = max(0.0, min(1.0, frac))
    lo, hi = 0, len(pts) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if pts[mid][5] < frac:
            lo = mid + 1
        else:
            hi = mid
    if lo == 0:
        return pts[0][:5]
    p0, p1 = pts[lo - 1], pts[lo]
    df = p1[5] - p0[5]
    u = (frac - p0[5]) / df if df > 1e-6 else 0.0
    return (
        p0[0] + (p1[0] - p0[0]) * u,
        p0[1] + (p1[1] - p0[1]) * u,
        p0[2] + (p1[2] - p0[2]) * u,
        p0[3] + (p1[3] - p0[3]) * u,
        p0[4] + (p1[4] - p0[4]) * u,
    )


def build_skyline_svg(total_contribs, weeks, theme="light", uid="skl"):
    is_dark = theme == "dark"
    bays, max_val = build_skyline_grid(weeks)

    # Build all towers in strict back-to-front painter's order (row 0 -> 1 -> 2, col 0 -> 25)
    towers = []
    for row in (0, 1, 2):
        for col, trio in enumerate(bays):
            towers.append(iso_tower_geometry(col, row, trio[row], max_val))

    sketch_pts, sketch_d, sketch_len, col_frac = build_architect_sketch_path(towers)
    sketch_dash = sketch_len + 10.0

    # Prepare v17 `yeman` signature placed cleanly in bottom-right architectural title block!
    sig_strokes = g.prepare_strokes()
    sig_tx, sig_ty, sig_scale = 724.0, 294.0, 0.44  # compact, crisp architect's corner signature with generous bottom margin!

    # Unified choreography timeline (total = 9.50s seamless loop):
    #   0.00 -> 0.22s : Pen touches down at Jan baseline
    #   0.22 -> 3.02s : Pen sketches the 26-bay isometric skyline contour (2.80s); towers rise behind nib!
    #   3.02 -> 3.36s : Graceful airborne hop to bottom-right signature corner
    #   3.36 -> 5.06s : Pen signs `yeman` (1.70s compressed crisp pace)
    #   5.06 -> 5.48s : Pen lifts off & fades out
    #   5.48 -> 8.90s : Quiet exhibition hold (copper rooftops shimmer gently)
    #   8.90 -> 9.40s : Soft fade out & seamless loop reset
    t_sk_start = 0.22
    t_sk_dur = 2.80
    t_sk_end = t_sk_start + t_sk_dur       # 3.02s
    t_sig_base = 3.36                      # signature begins (after 340ms airborne hop)
    sig_time_scale = 0.68                  # crisp 1.7s signature pace
    t_sig_end = t_sig_base + (2.71 - 0.26) * sig_time_scale  # ~5.03s
    t_pen_exit = t_sig_end + 0.42          # ~5.45s
    total = 9.50

    def sketch_frac_at(t):
        if t <= t_sk_start:
            return 0.0
        if t >= t_sk_end:
            return 1.0
        u = (t - t_sk_start) / t_sk_dur
        return g.smoothstep(u) * 0.35 + u * 0.65

    def eval_combined_pen(t):
        """Returns (x, y, rot, sx, sy, op, lift, press, tine, glint)."""
        x0, y0, _, _, _ = sketch_pts[0][:5]
        # 1. Touchdown at skyline start
        if t < t_sk_start:
            u = g.smoothstep(t / max(t_sk_start - 0.03, 1e-6))
            lift = 1.0 - u
            op = g.smoothstep(min(1.0, t / 0.12))
            return (x0 + 18 * lift, y0 - 24 * lift, 10 * lift, 1 + 0.09 * lift, 1 + 0.09 * lift, op, lift, 0.3 * (1 - lift), 2.8 * (1 - lift), 0.7 * (1 - lift))

        # 2. Sketching the architectural skyline!
        if t <= t_sk_end:
            f = sketch_frac_at(t)
            x, y, tx, ty, _ = point_at_frac(sketch_pts, f)
            rot = max(-14.0, min(14.0, tx * 10.0 - ty * 5.0))
            press = 0.35 + 0.55 * max(0.0, ty)
            return (x, y, rot, 1 + 0.04 * press, 1 - 0.045 * press, 1.0, 0.0, press, 4.2 * press, 0.8)

        # 3. Airborne hop from Dec skyline end -> signature start
        sig_s0 = sig_strokes[0]["start"]
        sx0 = sig_tx + sig_s0[0] * sig_scale
        sy0 = sig_ty + sig_s0[1] * sig_scale
        if t < t_sig_base:
            u = min(1.0, (t - t_sk_end) / max(t_sig_base - 0.03 - t_sk_end, 1e-6))
            su = g.smoothstep(u)
            lift = math.sin(math.pi * u)
            ex, ey = sketch_pts[-1][0], sketch_pts[-1][1]
            x = ex + (sx0 - ex) * su
            y = ey + (sy0 - ey) * su - 34.0 * lift
            rot = -12.0 * lift
            sc = 1.0 + 0.11 * lift
            return (x, y, rot, sc, sc, 1.0, lift, 0.0, 0.0, 0.0)

        # 4. Live `yeman` fountain-pen signature (mapped into bottom-right title block!)
        if t <= t_pen_exit:
            sig_local_t = 0.26 + (t - t_sig_base) / sig_time_scale
            px, py, rot, scx, scy, op, lift, press, tine, gl, dip = g.eval_pen_pose(sig_local_t, sig_strokes)
            wx = sig_tx + px * sig_scale
            wy = sig_ty + (py + dip) * sig_scale
            return (wx, wy, rot, scx * 0.82, scy * 0.82, op, lift, press, tine, gl)

        return (sx0 + 180, sy0 - 20, 14.0, 0.9, 0.9, 0.0, 1.0, 0.0, 0.0, 0.0)

    # Palette (300gsm Warm Cotton Rag vs Matte Obsidian Architectural Model)
    if not is_dark:
        bg = "#F3F1EC"
        ink = "#18181B"
        muted = "#78746C"
        faint = "#C4BFB4"
        border = "rgba(24, 24, 27, 0.09)"
        t_top = "#FAF8F3"
        t_left = "#E5E1D8"
        t_right = "#CFC9BC"
        t_edge = "rgba(24, 24, 27, 0.34)"
        peak_top = f"url(#{uid}-cu)"
        peak_left = "#D8B99B"
        peak_right = "#B58D6B"
        datum_col = "rgba(24, 24, 27, 0.14)"
        vig_hi, vig_lo = "#FFFFFF", "#6B5E48"
        dot_glow = "#C48A5E"
        tooth_op = "0.34"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.78" numOctaves="3" seed="7" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.4" diffuseConstant="0.65" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="50"/></feDiffuseLighting>
      <feColorMatrix in="d" result="hi" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.95 0 0 0 -0.48"/>
      <feColorMatrix in="d" result="lo" values="0 0 0 0 0.33  0 0 0 0 0.30  0 0 0 0 0.25  -1.1 0 0 0 0.55"/>
      <feMerge><feMergeNode in="lo"/><feMergeNode in="hi"/></feMerge>
    </filter>"""
    else:
        bg = "#111114"
        ink = "#F4F4F6"
        muted = "#8B8A94"
        faint = "#32323B"
        border = "rgba(255, 255, 255, 0.09)"
        t_top = "#2E2E38"
        t_left = "#212129"
        t_right = "#17171D"
        t_edge = "rgba(244, 244, 246, 0.28)"
        peak_top = f"url(#{uid}-cu)"
        peak_left = "#4B3A2F"
        peak_right = "#2E231D"
        datum_col = "rgba(244, 244, 246, 0.14)"
        vig_hi, vig_lo = "#FFFFFF", "#000000"
        dot_glow = "#D69E72"
        tooth_op = "0.38"
        paper_filter = f"""    <filter id="{uid}-tooth" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" seed="9" result="n0"/>
      <feColorMatrix in="n0" result="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0"/>
      <feGaussianBlur in="n" stdDeviation="0.35" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="1.3" diffuseConstant="0.55" lighting-color="#fff" result="d"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
      <feColorMatrix in="d" result="hi" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.32 0 0 0 -0.16"/>
      <feColorMatrix in="d" result="lo" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -0.60 0 0 0 0.30"/>
      <feMerge><feMergeNode in="lo"/><feMergeNode in="hi"/></feMerge>
    </filter>"""

    # Timeline timestamps (~55ms steps -> crisp, lean ~95KB SVG)
    ts = set()
    k = 0
    while True:
        t = round(k * 0.055, 4)
        if t >= t_pen_exit:
            break
        ts.add(t)
        k += 1
    for b in (0.0, t_sk_start - 0.002, t_sk_start, t_sk_end, t_sig_base - 0.002, t_sig_base, t_sig_end, t_pen_exit, total - 0.60, total - 0.12, total):
        ts.add(round(max(0.0, b), 4))
    ts_sorted = sorted(ts)

    rules = []

    # 1. Skyline continuous architect contour mask
    def eval_sk_mask(t):
        if t < t_sk_start:
            return (round(sketch_dash, 1), 0.0)
        f = sketch_frac_at(t)
        vis = f * sketch_len
        off = max(0.0, sketch_dash - vis)
        op = 1.0
        if t >= total - 0.60:
            op = 0.0 if t >= total - 0.12 else (1.0 - g.smoothstep((t - (total - 0.60)) / 0.48))
            if t >= total - 0.12:
                off = sketch_dash
        return (round(off, 1), round(op, 3))

    rules.append(f"""
    .{uid}-sk-line {{
      stroke-dasharray: {sketch_dash:.1f};
      stroke-dashoffset: {sketch_dash:.1f};
      opacity: 0;
      animation: {uid}-sk {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-sk {{
{g.emit_step_keyframes(ts_sorted, total, eval_sk_mask, prop1="stroke-dashoffset")}
    }}""")

    # 2. Per-column isometric towers rise smoothly RIGHT as the fountain pen passes each bay!
    for col in range(len(bays)):
        cf = col_frac.get(col, col / max(1, len(bays) - 1))
        # Exact time the pen arrives at this bay
        t_arrive = t_sk_start + cf * t_sk_dur
        t_done = min(t_sk_end + 0.35, t_arrive + 0.42)
        p0 = (max(0.0, t_arrive - 0.01) / total) * 100.0
        p1 = (t_done / total) * 100.0
        p_fs = ((total - 0.60) / total) * 100.0
        p_fe = ((total - 0.12) / total) * 100.0
        rules.append(f"""
    .{uid}-col-{col} {{
      opacity: 0;
      animation: {uid}-c{col} {total:.2f}s ease-out infinite;
    }}
    @keyframes {uid}-c{col} {{
      0%, {p0:.2f}% {{ opacity: 0; transform: translateY(7px); }}
      {p1:.2f}% {{ opacity: 1; transform: translateY(0px); }}
      {p_fs:.2f}% {{ opacity: 1; transform: translateY(0px); }}
      {p_fe:.2f}%, 100% {{ opacity: 0; transform: translateY(0px); }}
    }}""")

    # 3. Signature strokes (triggered smoothly at t_sig_base!)
    sig_defs = []
    sig_main_paths = []
    for idx, s in enumerate(sig_strokes, 1):
        m_id = f"{uid}-sm{idx}"
        sig_defs.append(
            f'    <mask id="{m_id}" maskUnits="userSpaceOnUse" x="0" y="0" width="480" height="190">'
            f'<path class="{uid}-mstroke {uid}-sstr-{idx}" stroke="#FFFFFF" stroke-width="{s["mask_w"]:.1f}" d="{s["center_d"]}" />'
            f'</mask>'
        )
        sig_main_paths.append(f'      <path fill="{ink}" mask="url(#{m_id})" d="{s["ribbon_d"]}" />')

        def eval_sig_s(t, st_s=s):
            if t < t_sig_base:
                return (round(st_s["dash"], 1), 0.0)
            local_t = 0.26 + (t - t_sig_base) / sig_time_scale
            off, vis = g.eval_stroke_offset(local_t, st_s)
            op = 1.0 if vis else 0.0
            if t >= total - 0.60:
                if t >= total - 0.12:
                    op, off = 0.0, st_s["dash"]
                else:
                    op *= 1.0 - g.smoothstep((t - (total - 0.60)) / 0.48)
            return (round(off, 1), round(op, 3))

        rules.append(f"""
    .{uid}-sstr-{idx} {{
      stroke-dasharray: {s['dash']:.1f};
      stroke-dashoffset: {s['dash']:.1f};
      opacity: 0;
      animation: {uid}-sd-{idx} {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-sd-{idx} {{
{g.emit_step_keyframes(ts_sorted, total, eval_sig_s, prop1="stroke-dashoffset")}
    }}""")

    # 4. Combined fountain pen + shadow + split tines (with Blink main-thread frame-sync lock!)
    pen_lines, sh_lines, ao_lines, tl_lines, tr_lines, gl_lines = [], [], [], [], [], []
    for idx_t, t in enumerate(ts_sorted):
        pct = (t / total) * 100.0
        sync_lock = " letter-spacing: 0px;" if idx_t == 0 else (" letter-spacing: 0.01px;" if idx_t == len(ts_sorted) - 1 else "")
        x, y, rot, px, py, op, lift, press, tine, gl_op = eval_combined_pen(t)
        pen_lines.append(
            f"      {pct:.3f}% {{ transform: translate({x:.2f}px, {y:.2f}px) rotate({rot:.2f}deg) scale({px:.3f}, {py:.3f}); opacity: {op:.3f};{sync_lock} }}"
        )
        sx, sy, srot, ssx, ssy, sop, aop, asc = g.eval_shadow_pose(x, y, rot, op, lift, press)
        sh_lines.append(
            f"      {pct:.3f}% {{ transform: translate({sx:.2f}px, {sy:.2f}px) rotate({srot:.2f}deg) scale({ssx:.3f}, {ssy:.3f}); opacity: {sop:.3f};{sync_lock} }}"
        )
        ao_lines.append(
            f"      {pct:.3f}% {{ transform: translate({x:.2f}px, {y:.2f}px) scale({asc:.3f}); opacity: {aop:.3f};{sync_lock} }}"
        )
        tl_lines.append(f"      {pct:.3f}% {{ transform: rotate({tine:.2f}deg);{sync_lock} }}")
        tr_lines.append(f"      {pct:.3f}% {{ transform: rotate({-tine:.2f}deg);{sync_lock} }}")
        gl_lines.append(f"      {pct:.3f}% {{ opacity: {gl_op:.3f};{sync_lock} }}")

    rules.append(f"""
    .{uid}-pen {{ opacity: 0; animation: {uid}-pen {total:.2f}s linear infinite; }}
    @keyframes {uid}-pen {{
{chr(10).join(pen_lines)}
    }}
    .{uid}-sh {{ opacity: 0; animation: {uid}-sh {total:.2f}s linear infinite; }}
    @keyframes {uid}-sh {{
{chr(10).join(sh_lines)}
    }}
    .{uid}-ao {{ opacity: 0; animation: {uid}-ao {total:.2f}s linear infinite; }}
    @keyframes {uid}-ao {{
{chr(10).join(ao_lines)}
    }}
    .{uid}-tl {{ transform-origin: 12.6px -12.6px; animation: {uid}-tl {total:.2f}s linear infinite; }}
    @keyframes {uid}-tl {{
{chr(10).join(tl_lines)}
    }}
    .{uid}-tr {{ transform-origin: 12.6px -12.6px; animation: {uid}-tr {total:.2f}s linear infinite; }}
    @keyframes {uid}-tr {{
{chr(10).join(tr_lines)}
    }}
    .{uid}-glint {{ opacity: 0; animation: {uid}-gl {total:.2f}s linear infinite; }}
    @keyframes {uid}-gl {{
{chr(10).join(gl_lines)}
    }}
    .{uid}-pulse {{ animation: {uid}-pulse 2.6s ease-in-out infinite; }}
    @keyframes {uid}-pulse {{ 0%, 100% {{ opacity: 0.95; }} 50% {{ opacity: 0.30; }} }}""")

    # Build isometric towers SVG markup grouped by row (back->front) and column
    tower_elems = []
    for tw in towers:
        c = tw["col"]
        top_fill = peak_top if tw["is_peak"] else t_top
        left_fill = peak_left if tw["is_peak"] else t_left
        right_fill = peak_right if tw["is_peak"] else t_right
        sheen_poly = f'<polygon points="{tw["top_poly"]}" fill="url(#{uid}-sheen)" />' if tw["is_peak"] else ""
        tower_elems.append(
            f'      <g class="{uid}-col-{c}">'
            f'<polygon points="{tw["left_poly"]}" fill="{left_fill}" stroke="{t_edge}" stroke-width="0.65" stroke-linejoin="round" />'
            f'<polygon points="{tw["right_poly"]}" fill="{right_fill}" stroke="{t_edge}" stroke-width="0.65" stroke-linejoin="round" />'
            f'<polygon points="{tw["top_poly"]}" fill="{top_fill}" stroke="{t_edge}" stroke-width="0.70" stroke-linejoin="round" />'
            f'{sheen_poly}'
            f'</g>'
        )

    defs = [
        f'    <clipPath id="{uid}-clip"><rect width="1000" height="440" rx="16" /></clipPath>',
        f'    <radialGradient id="{uid}-vig" cx="440" cy="110" r="820" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="{vig_hi}" stop-opacity="{0.46 if not is_dark else 0.05}"/>'
        f'<stop offset="58%" stop-color="{vig_hi}" stop-opacity="0"/>'
        f'<stop offset="100%" stop-color="{vig_lo}" stop-opacity="{0.09 if not is_dark else 0.38}"/>'
        f'</radialGradient>',
        paper_filter,
        f'    <linearGradient id="{uid}-cu" x1="0" y1="0" x2="1" y2="0.4">'
        f'<stop offset="0%" stop-color="#D9A377"/><stop offset="50%" stop-color="#BA7D52"/><stop offset="100%" stop-color="#8F5A36"/>'
        f'</linearGradient>',
        f'    <linearGradient id="{uid}-sheen" x1="0" y1="0" x2="1" y2="0.35">'
        f'<stop offset="35%" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="50%" stop-color="#FFE9D2" stop-opacity="0.65"/>'
        f'<stop offset="65%" stop-color="#fff" stop-opacity="0"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" values="-1.4 0;1.4 0;-1.4 0" dur="9s" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1" repeatCount="indefinite"/>'
        f'</linearGradient>',
        g.pen_defs_markup(uid, dark=is_dark),
    ] + sig_defs

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="440" viewBox="0 0 1000 440" fill="none" role="img" aria-label="yeman — {total_contribs:,} Contributions Architectural Skyline">
  <title>yeman · {total_contribs:,} contributions</title>
  <style>
    .{uid}-mono {{
      font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Monaco, Consolas, monospace;
      font-size: 10.5px;
      letter-spacing: 0.14em;
      fill: {muted};
    }}
    .{uid}-mstroke {{
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
    }}
    {"".join(rules)}
    @media (prefers-reduced-motion: reduce) {{
      .{uid}-pen, .{uid}-sh, .{uid}-ao, .{uid}-glint, .{uid}-pulse {{ animation: none; opacity: 0; }}
    }}
  </style>
  <defs>
{chr(10).join(defs)}
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <!-- 300gsm Cotton Rag / Matte Obsidian Substrate -->
    <rect width="1000" height="440" fill="{bg}" />
    <rect width="1000" height="440" fill="#000" filter="url(#{uid}-tooth)" opacity="{tooth_op}" />
    <rect width="1000" height="440" fill="url(#{uid}-vig)" />

    <!-- Precision Architectural Blueprint Registration Frame -->
    <g stroke="{faint}" stroke-width="0.9" opacity="0.56">
      <line x1="24" y1="30" x2="36" y2="30" /><line x1="30" y1="24" x2="30" y2="36" />
      <line x1="964" y1="30" x2="976" y2="30" /><line x1="970" y1="24" x2="970" y2="36" />
      <line x1="24" y1="410" x2="36" y2="410" /><line x1="30" y1="404" x2="30" y2="416" />
      <line x1="964" y1="410" x2="976" y2="410" /><line x1="970" y1="404" x2="970" y2="416" />
      <line x1="52" y1="54" x2="948" y2="54" opacity="0.32" />
      <line x1="52" y1="386" x2="948" y2="386" opacity="0.32" />
    </g>

    <!-- Quiet Architectural Datum Grid behind the Skyline -->
    <g stroke="{datum_col}" stroke-width="0.7" stroke-dasharray="2 5">
      <line x1="68" y1="274" x2="932" y2="244" />
      <line x1="68" y1="308" x2="932" y2="278" />
    </g>

    <!-- Header Colophon -->
    <circle class="{uid}-pulse" cx="56" cy="35" r="3.2" fill="{dot_glow}" />
    <text class="{uid}-mono" x="68" y="38.5">YEMAN · ARCHITECTURAL SKYLINE · {total_contribs:,} COMMITS</text>
    <text class="{uid}-mono" x="948" y="38.5" text-anchor="end">52 WEEKS · LIVE DATA</text>

    <!-- 3D Isometric Contribution Towers (rising live behind the fountain pen!) -->
    <g>
{chr(10).join(tower_elems)}
    </g>

    <!-- Crisp Architect's Fountain-Pen Skyline Contour Line -->
    <path class="{uid}-sk-line" stroke="{ink}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" d="{sketch_d}" opacity="0.86" />

    <!-- Bottom-Right Architect's Handwritten Signature Block -->
    <g transform="translate({sig_tx:.1f}, {sig_ty:.1f}) scale({sig_scale:.3f})">
{chr(10).join(sig_main_paths)}
    </g>
    <!-- Shimmering brushed-copper seal dot beside signature -->
    <g transform="translate(942, 344)">
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-cu)" />
      <circle cx="0" cy="0" r="4.2" fill="url(#{uid}-sheen)" />
    </g>

    <!-- Footer Colophon -->
    <text class="{uid}-mono" x="52" y="410">JAN — DEC · GITHUB.COM/YEMAN-SKER</text>
    <text class="{uid}-mono" x="948" y="410" text-anchor="end">PURE VECTOR · DAILY SYNC</text>

    <!-- Luxury Split-Tine Fountain Pen (draws skyline -> hops -> signs yeman!) -->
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
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/gh-skyline-preview")
    json_src = sys.argv[2] if len(sys.argv) > 2 else "/tmp/yeman-contribs.json"
    out_dir.mkdir(parents=True, exist_ok=True)

    total_contribs, weeks = load_contributions(json_src if Path(json_src).exists() else None)
    light_svg = build_skyline_svg(total_contribs, weeks, theme="light", uid="skl")
    dark_svg = build_skyline_svg(total_contribs, weeks, theme="dark", uid="skd")

    (out_dir / "skyline-light.svg").write_text(light_svg, encoding="utf-8")
    (out_dir / "skyline-dark.svg").write_text(dark_svg, encoding="utf-8")

    if str(out_dir).startswith("/tmp"):
        preview = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><style>
body {{ margin: 0; padding: 28px; background: #E6E3DC; display: flex; flex-direction: column; gap: 24px; align-items: center; }}
.box {{ width: 960px; border-radius: 16px; overflow: hidden; box-shadow: 0 18px 48px rgba(0,0,0,0.12); }}
.box svg {{ display: block; width: 100%; height: auto; }}
</style></head><body>
<div class="box">{light_svg}</div>
<div class="box">{dark_svg}</div>
</body></html>"""
        (out_dir / "preview.html").write_text(preview, encoding="utf-8")

    print(f"Built skyline-light.svg ({len(light_svg)//1024}KB), skyline-dark.svg ({len(dark_svg)//1024}KB) for {total_contribs} commits -> {out_dir}")


if __name__ == "__main__":
    main()
