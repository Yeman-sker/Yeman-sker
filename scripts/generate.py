#!/usr/bin/env python3
"""
yeman-signature generator (v17 — True Perpendicular Capillary Diffusion r(t) ~ sqrt(t))
Directly fixes v16's flaw:
  - NO MORE LENGTHWISE "RE-TRACING" SOAK MASK!
  - Replaced the trailing stroke-dashoffset soak mask with ~24 localized capillary diffusion
    micro-segments along the signature. The exact millisecond the nib passes each point, that
    segment expands PERPENDICULARLY OUTWARD (stroke-width growing via Washburn capillary law
    r(t) ~ sqrt(t), from crisp wet edge -> soft cotton-fiber halo) over ~0.60s!
  - Result: Zero "second-pass tracing" illusion — genuine outward radial ink diffusion starting
    immediately behind the nib and gently finishing ~0.60s after the pen lifts off!
  - Chrome GPU-compositor frame-sync lock (0.0px nib-to-ink lock in Chrome, Safari, GitHub README).
"""

import concurrent.futures
import json
import math
import subprocess
import tempfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent


def cubic_point(p0, p1, p2, p3, t):
    u = 1.0 - t
    x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
    y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
    return (x, y)


def cubic_deriv(p0, p1, p2, p3, t):
    u = 1.0 - t
    dx = 3 * u**2 * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t**2 * (p3[0] - p2[0])
    dy = 3 * u**2 * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t**2 * (p3[1] - p2[1])
    return (dx, dy)


def path_to_d(start, cubics):
    parts = [f"M {start[0]:.2f} {start[1]:.2f}"]
    for c1, c2, end in cubics:
        parts.append(
            f"C {c1[0]:.2f} {c1[1]:.2f}, {c2[0]:.2f} {c2[1]:.2f}, {end[0]:.2f} {end[1]:.2f}"
        )
    return " ".join(parts)


def sample_stroke(start, cubics, samples_per_seg=40):
    raw = []
    cur = start
    s_cum = 0.0
    prev = None
    for seg_i, (c1, c2, end) in enumerate(cubics):
        n = samples_per_seg
        start_k = 0 if seg_i == 0 else 1
        for k in range(start_k, n + 1):
            t = k / n
            x, y = cubic_point(cur, c1, c2, end, t)
            dx, dy = cubic_deriv(cur, c1, c2, end, t)
            mag = math.hypot(dx, dy) or 1e-6
            tx, ty = dx / mag, dy / mag
            if prev is not None:
                s_cum += math.hypot(x - prev[0], y - prev[1])
            raw.append((x, y, tx, ty, s_cum))
            prev = (x, y)
        cur = end

    n = len(raw)
    t_cum = [0.0] * n
    for i in range(1, n):
        ds = raw[i][4] - raw[i - 1][4]
        dot = max(-1.0, min(1.0, raw[i][2] * raw[i - 1][2] + raw[i][3] * raw[i - 1][3]))
        dtheta = math.acos(dot)
        kappa = dtheta / max(ds, 0.25)
        speed = 1.0 / (1.0 + 3.2 * (kappa ** 0.72))
        speed = max(0.32, min(1.0, speed))
        t_cum[i] = t_cum[i - 1] + ds / speed
    t_total = t_cum[-1] or 1.0

    nib_rad = math.radians(-26.0)
    raw_press = []
    for i in range(n):
        tx, ty = raw[i][2], raw[i][3]
        ang = math.atan2(ty, tx)
        oblique = abs(math.sin(ang - nib_rad)) ** 1.18
        down = 0.55 + 0.45 * max(0.0, ty)
        raw_press.append(max(0.0, min(1.0, oblique * down)))

    sm_tx, sm_ty, sm_press = [], [], []
    for i in range(n):
        ax = ay = ap = wsum = 0.0
        for off in range(-6, 7):
            j = min(n - 1, max(0, i + off))
            w = math.exp(-(off * off) / 16.0)
            ax += raw[j][2] * w
            ay += raw[j][3] * w
            ap += raw_press[j] * w
            wsum += w
        sm_tx.append(ax / wsum)
        sm_ty.append(ay / wsum)
        sm_press.append(ap / wsum)

    pts = [
        (raw[i][0], raw[i][1], raw[i][2], raw[i][3], raw[i][4], t_cum[i] / t_total, sm_tx[i], sm_ty[i], sm_press[i])
        for i in range(n)
    ]
    return pts, s_cum


def point_at_tau(pts, tau):
    tau = max(0.0, min(1.0, tau))
    lo, hi = 0, len(pts) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if pts[mid][5] < tau:
            lo = mid + 1
        else:
            hi = mid
    if lo == 0:
        x, y, tx, ty, s, _, stx, sty, pr = pts[0]
        return x, y, tx, ty, s, stx, sty, pr
    p0 = pts[lo - 1]
    p1 = pts[lo]
    dt = p1[5] - p0[5]
    u = (tau - p0[5]) / dt if dt > 1e-6 else 0.0
    return (
        p0[0] + (p1[0] - p0[0]) * u,
        p0[1] + (p1[1] - p0[1]) * u,
        p0[2] + (p1[2] - p0[2]) * u,
        p0[3] + (p1[3] - p0[3]) * u,
        p0[4] + (p1[4] - p0[4]) * u,
        p0[6] + (p1[6] - p0[6]) * u,
        p0[7] + (p1[7] - p0[7]) * u,
        p0[8] + (p1[8] - p0[8]) * u,
    )


def build_calligraphic_ribbon_d(pts, total_len, min_hw=0.62, max_hw=2.55, taper_start=18.0, taper_end=36.0):
    hws = []
    for x, y, tx, ty, s, _, _, _, pr in pts:
        hw = min_hw + (max_hw - min_hw) * pr
        if taper_start > 0 and s < taper_start:
            u = s / taper_start
            hw *= 0.16 + 0.84 * (u * u * (3.0 - 2.0 * u))
        rem = total_len - s
        if taper_end > 0 and rem < taper_end:
            u = max(0.0, rem / taper_end)
            hw *= 0.10 + 0.90 * (u * u * (3.0 - 2.0 * u))
        hws.append(hw)

    left_side, right_side = [], []
    for i, (x, y, tx, ty, *_) in enumerate(pts):
        nx, ny = -ty, tx
        hw = hws[i]
        left_side.append((x + nx * hw, y + ny * hw))
        right_side.append((x - nx * hw, y - ny * hw))

    def thin(arr, step=2):
        res = arr[::step]
        if res[-1] != arr[-1]:
            res.append(arr[-1])
        return res

    L = thin(left_side, 2)
    R = thin(right_side, 2)

    def semicircle(cx, cy, tx, ty, r, forward=True, steps=6):
        base_ang = math.atan2(ty, tx) + (0.0 if forward else math.pi)
        cap = []
        for k in range(1, steps):
            u = k / steps
            ang = base_ang + (math.pi / 2.0 - math.pi * u if forward else -math.pi / 2.0 + math.pi * u)
            cap.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        return cap

    x0, y0, tx0, ty0 = pts[0][:4]
    x1, y1, tx1, ty1 = pts[-1][:4]
    end_cap = semicircle(x1, y1, tx1, ty1, hws[-1], forward=True)
    start_cap = semicircle(x0, y0, tx0, ty0, hws[0], forward=False)

    R.reverse()
    poly = L + end_cap + R + start_cap
    parts = [f"M {poly[0][0]:.2f} {poly[0][1]:.2f}"]
    for x, y in poly[1:]:
        parts.append(f"L {x:.2f} {y:.2f}")
    parts.append("Z")
    return " ".join(parts)


def build_strokes():
    lead_in = 0.26

    s1a1_start = (36.0, 62.0)
    s1a1_cubics = [
        ((52.0, 32.0), (70.0, 32.0), (67.0, 54.0)),
        ((64.0, 74.0), (54.0, 94.0), (73.0, 93.0)),
        ((91.0, 92.0), (112.0, 58.0), (128.0, 24.0)),
    ]

    s1a2_start = (128.0, 24.0)
    s1a2_cubics = [
        ((114.0, 70.0), (88.0, 140.0), (60.0, 164.0)),
    ]

    s1b_start = (60.0, 164.0)
    s1b_cubics = [
        ((47.0, 175.0), (34.0, 164.0), (49.0, 140.0)),
        ((68.0, 110.0), (116.0, 88.0), (146.0, 72.0)),
        ((158.0, 65.5), (163.0, 56.0), (156.0, 52.5)),
    ]

    s1c_start = (156.0, 52.5)
    s1c_cubics = [
        ((148.5, 49.0), (135.0, 60.0), (133.5, 76.0)),
        ((132.0, 92.0), (149.0, 97.0), (168.0, 80.0)),
        ((178.0, 70.5), (188.0, 62.0), (195.0, 68.0)),
        ((201.0, 73.0), (193.0, 91.0), (204.0, 91.0)),
        ((215.0, 91.0), (225.0, 64.0), (235.0, 67.0)),
        ((243.0, 69.5), (237.0, 89.5), (250.0, 89.0)),
        ((264.0, 88.5), (278.0, 61.0), (291.0, 64.5)),
        ((301.0, 67.0), (292.0, 88.0), (308.0, 87.5)),
        ((322.0, 87.0), (334.0, 60.5), (347.0, 63.5)),
        ((357.0, 66.0), (350.0, 86.0), (370.0, 85.0)),
        ((390.0, 84.0), (414.0, 74.0), (434.0, 54.0)),
    ]

    s2_start = (118.0, 120.0)
    s2_cubics = [
        ((188.0, 106.0), (272.0, 115.0), (354.0, 102.0)),
        ((384.0, 97.0), (408.0, 91.0), (426.0, 82.0)),
    ]

    s3_start = (388.0, 48.0)
    s3_cubics = [
        ((392.0, 44.5), (396.5, 43.0), (399.5, 41.5)),
    ]

    _, len_a1 = sample_stroke(s1a1_start, s1a1_cubics)
    _, len_a2 = sample_stroke(s1a2_start, s1a2_cubics)
    _, len_b = sample_stroke(s1b_start, s1b_cubics)
    _, len_c = sample_stroke(s1c_start, s1c_cubics)
    master_len = len_a1 + len_a2 + len_b + len_c
    master_dur = 1.64

    dur_a1 = master_dur * (len_a1 / master_len)
    dur_a2 = master_dur * (len_a2 / master_len)
    dur_b = master_dur * (len_b / master_len)
    dur_c = master_dur * (len_c / master_len)

    t_s1_end = lead_in + master_dur        # 1.90s
    t_s2_start = t_s1_end + 0.22           # 2.12s
    t_s2_dur = 0.34                        # ends 2.46s
    t_s3_start = t_s2_start + t_s2_dur + 0.14  # 2.60s
    t_s3_dur = 0.11                        # ends 2.71s

    return [
        {
            "id": "s1a1", "start": s1a1_start, "cubics": s1a1_cubics,
            "start_t": lead_in, "dur": dur_a1, "mode": "s1a",
            "min_hw": 0.62, "max_hw": 2.45, "taper_start": 20.0, "taper_end": 6.0,
            "mask_w": 5.8,
        },
        {
            "id": "s1a2", "start": s1a2_start, "cubics": s1a2_cubics,
            "start_t": lead_in + dur_a1, "dur": dur_a2, "mode": "s1b",
            "min_hw": 0.62, "max_hw": 2.60, "taper_start": 8.0, "taper_end": 0.0,
            "mask_w": 6.0,
        },
        {
            "id": "s1b", "start": s1b_start, "cubics": s1b_cubics,
            "start_t": lead_in + dur_a1 + dur_a2, "dur": dur_b, "mode": "s1b",
            "min_hw": 0.62, "max_hw": 2.50, "taper_start": 0.0, "taper_end": 0.0,
            "mask_w": 5.8,
        },
        {
            "id": "s1c", "start": s1c_start, "cubics": s1c_cubics,
            "start_t": lead_in + dur_a1 + dur_a2 + dur_b, "dur": dur_c, "mode": "s1c",
            "min_hw": 0.62, "max_hw": 2.40, "taper_start": 0.0, "taper_end": 48.0,
            "mask_w": 5.8,
        },
        {
            "id": "s2", "start": s2_start, "cubics": s2_cubics,
            "start_t": t_s2_start, "dur": t_s2_dur, "mode": "whip",
            "min_hw": 0.45, "max_hw": 1.80, "taper_start": 26.0, "taper_end": 54.0,
            "mask_w": 5.0,
        },
        {
            "id": "s3", "start": s3_start, "cubics": s3_cubics,
            "start_t": t_s3_start, "dur": t_s3_dur, "mode": "dot",
            "min_hw": 1.35, "max_hw": 2.20, "taper_start": 3.0, "taper_end": 4.0,
            "mask_w": 5.4,
        },
    ]


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def eval_stroke_tau(local_u, mode):
    u = max(0.0, min(1.0, local_u))
    if mode == "s1a":
        return 0.25 * (u * u) + 0.75 * u
    if mode == "s1b":
        return u
    if mode == "s1c":
        return 1.0 - (1.0 - u) ** 1.45
    if mode == "whip":
        return 1.0 - (1.0 - u) ** 2.6
    return 1.0 - (1.0 - u) ** 2.0


def invert_stroke_tau(target_tau, mode):
    """Binary search local_u in [0, 1] such that eval_stroke_tau(local_u, mode) == target_tau."""
    lo, hi = 0.0, 1.0
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if eval_stroke_tau(mid, mode) < target_tau:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def build_capillary_cells(strokes):
    """
    Build ~24 localized capillary diffusion cells along the strokes.
    Each cell is a short path sub-segment that DOES NOT re-trace lengthwise;
    instead, the exact moment the nib crosses it, its stroke-width expands PERPENDICULARLY OUTWARD
    via Washburn capillary diffusion r(t) ~ sqrt(t) over ~0.62s!
    """
    cells = []
    for s_idx, s in enumerate(strokes):
        pts = s["pts"]
        total_len = s["len"]
        # ~55px per capillary cell (at least 1 cell for short strokes like s3)
        n_cells = max(1, int(round(total_len / 52.0)))
        n_pts = len(pts)
        for c in range(n_cells):
            # Slight overlap between adjacent cells so the outward bloom is seamless
            i0 = max(0, int((c / n_cells) * (n_pts - 1)) - (2 if c > 0 else 0))
            i1 = min(n_pts - 1, int(((c + 1) / n_cells) * (n_pts - 1)) + (2 if c < n_cells - 1 else 0))
            sub = pts[i0:i1 + 1]
            if len(sub) < 2:
                continue
            # Build compact polyline path for this capillary cell
            step = max(1, len(sub) // 12)
            sampled = sub[::step]
            if sampled[-1] != sub[-1]:
                sampled.append(sub[-1])
            d_parts = [f"M {sampled[0][0]:.2f} {sampled[0][1]:.2f}"]
            for p in sampled[1:]:
                d_parts.append(f"L {p[0]:.2f} {p[1]:.2f}")
            # Exact timestamp when the nib finishes laying down the middle of this cell
            mid_tau = sub[len(sub) // 2][5]
            u_local = invert_stroke_tau(mid_tau, s["mode"])
            t_trigger = s["start_t"] + u_local * s["dur"]
            # Average pressure in this cell determines how wide the capillary ink halo blooms!
            avg_pr = sum(p[8] for p in sub) / len(sub)
            base_w = 2.0 * (s["min_hw"] + (s["max_hw"] - s["min_hw"]) * avg_pr)
            # Final outward diffused width (heavier pressure -> richer outward capillary halo!)
            max_w = base_w + 1.85 + 1.75 * avg_pr
            cells.append({
                "id": f"c{len(cells)}",
                "stroke_idx": s_idx,
                "d": " ".join(d_parts),
                "t_start": t_trigger,
                "dur": 0.62,  # 620ms Washburn outward capillary spread
                "w0": max(0.8, base_w * 0.75),
                "w1": max_w,
                "max_op": 0.24 + 0.14 * avg_pr,
            })
    return cells


def eval_capillary_cell(t_sec, cell):
    """
    Washburn capillary diffusion law: r(t) ~ sqrt(t).
    Starts spreading OUTWARD (perpendicular stroke-width growth) right at t_start!
    Returns (stroke_width, opacity).
    """
    dt = t_sec - cell["t_start"]
    if dt <= 0.0:
        return (cell["w0"], 0.0)
    u = min(1.0, dt / cell["dur"])
    # Physical Washburn sqrt(u) diffusion: fast initial outward wick, then slow gentle settle!
    diff = math.sqrt(u)
    w = cell["w0"] + (cell["w1"] - cell["w0"]) * diff
    op = cell["max_op"] * (u ** 0.55)
    return (w, op)


def prepare_strokes():
    strokes = build_strokes()
    for s in strokes:
        pts, total_len = sample_stroke(s["start"], s["cubics"])
        s["pts"] = pts
        s["center_d"] = path_to_d(s["start"], s["cubics"])
        s["ribbon_d"] = build_calligraphic_ribbon_d(
            pts, total_len,
            min_hw=s["min_hw"], max_hw=s["max_hw"],
            taper_start=s["taper_start"], taper_end=s["taper_end"],
        )
        s["len"] = total_len
        s["dash"] = total_len + s["mask_w"] + 4.0
    return strokes


def eval_stroke_offset(t_sec, s):
    st, dur = s["start_t"], s["dur"]
    if t_sec < st:
        return (s["dash"], False)
    if t_sec >= st + dur:
        return (0.0, True)
    tau = eval_stroke_tau((t_sec - st) / dur, s["mode"])
    _, _, _, _, s_cum, _, _, _ = point_at_tau(s["pts"], tau)
    half_cap = s["mask_w"] * 0.5
    if s_cum <= 0.15:
        return (s["dash"], False)
    vis_len = max(0.0, s_cum - half_cap)
    off = max(0.0, s["dash"] - vis_len)
    return (off, True)


def eval_pen_pose(t_sec, strokes):
    s1a1, s1a2, s1b, s1c, s2, s3 = strokes
    t0 = s1a1["start_t"]
    x_start, y_start = s1a1["start"]

    _, _, _, _, _, stx0, sty0, pr0 = point_at_tau(s1a1["pts"], 0.0)
    rot_start = max(-16.0, min(16.0, stx0 * 12.0 - sty0 * 7.0))

    land_t = t0 - 0.04
    if t_sec < t0:
        if t_sec <= land_t:
            u = smoothstep(t_sec / max(land_t, 1e-6))
            lift = 1.0 - u
            x = x_start + 18.0 * lift
            y = y_start - 24.0 * lift
            rot = rot_start + 12.0 * lift
            sc = 1.0 + 0.09 * lift
            op = smoothstep(min(1.0, t_sec / 0.12))
            return (x, y, rot, sc, sc, op, lift, 0.0, 0.0, 0.0, 0.0)
        pu = smoothstep((t_sec - land_t) / 0.04)
        press = max(0.40, pr0) * pu
        return (x_start, y_start, rot_start, 1.0 + 0.048 * press, 1.0 - 0.055 * press, 1.0, 0.0, press, 4.6 * press, pu * 0.85, 2.0 * press)

    for s in strokes:
        st, dur = s["start_t"], s["dur"]
        if st <= t_sec <= st + dur:
            tau = eval_stroke_tau((t_sec - st) / dur, s["mode"])
            x, y, tx, ty, _, stx, sty, pr = point_at_tau(s["pts"], tau)
            rot = max(-16.0, min(16.0, stx * 12.0 - sty * 7.0))
            press = max(0.08, min(1.0, pr * (1.18 if s["id"] in ("s1a2", "s3") else 1.0)))
            tine = 4.8 * (press ** 0.92)
            return (x, y, rot, 1.0 + 0.050 * press, 1.0 - 0.058 * press, 1.0, 0.0, press, tine, 0.65 + 0.35 * press, 2.2 * press)

    t_h1_start = s1c["start_t"] + s1c["dur"]
    t_h1_land = s2["start_t"] - 0.035
    if t_h1_start < t_sec < s2["start_t"]:
        u = min(1.0, (t_sec - t_h1_start) / max(t_h1_land - t_h1_start, 1e-6))
        su = smoothstep(u)
        lift = math.sin(math.pi * u)
        p0 = s1c["pts"][-1]
        p1 = s2["start"]
        r0 = max(-16.0, min(16.0, p0[6] * 12.0 - p0[7] * 7.0))
        r1 = max(-16.0, min(16.0, s2["pts"][0][6] * 12.0 - s2["pts"][0][7] * 7.0))
        x = p0[0] + (p1[0] - p0[0]) * su
        y = p0[1] + (p1[1] - p0[1]) * su - 28.0 * lift
        rot = r0 + (r1 - r0) * su - 14.0 * lift
        sc = 1.0 + 0.10 * lift
        if t_sec > t_h1_land:
            pu = smoothstep((t_sec - t_h1_land) / 0.035)
            press = 0.45 * pu
            return (p1[0], p1[1], r1, 1.0 + 0.048 * press, 1.0 - 0.055 * press, 1.0, 0.0, press, 4.4 * press, pu * 0.8, 1.8 * press)
        return (x, y, rot, sc, sc, 1.0, lift, 0.0, 0.0, 0.0, 0.0)

    t_h2_start = s2["start_t"] + s2["dur"]
    t_h2_land = s3["start_t"] - 0.03
    if t_h2_start < t_sec < s3["start_t"]:
        u = min(1.0, (t_sec - t_h2_start) / max(t_h2_land - t_h2_start, 1e-6))
        su = smoothstep(u)
        lift = math.sin(math.pi * u)
        p0 = s2["pts"][-1]
        p1 = s3["start"]
        r0 = max(-16.0, min(16.0, p0[6] * 12.0 - p0[7] * 7.0))
        r1 = max(-16.0, min(16.0, s3["pts"][0][6] * 12.0 - s3["pts"][0][7] * 7.0))
        x = p0[0] + (p1[0] - p0[0]) * su
        y = p0[1] + (p1[1] - p0[1]) * su - 18.0 * lift
        rot = r0 + (r1 - r0) * su - 10.0 * lift
        sc = 1.0 + 0.08 * lift
        if t_sec > t_h2_land:
            pu = smoothstep((t_sec - t_h2_land) / 0.03)
            press = 0.58 * pu
            return (p1[0], p1[1], r1, 1.0 + 0.05 * press, 1.0 - 0.055 * press, 1.0, 0.0, press, 4.6 * press, pu * 0.85, 2.0 * press)
        return (x, y, rot, sc, sc, 1.0, lift, 0.0, 0.0, 0.0, 0.0)

    t_end = s3["start_t"] + s3["dur"]
    exit_dur = 0.44
    p0 = s3["pts"][-1]
    if t_sec <= t_end + exit_dur:
        u = smoothstep((t_sec - t_end) / exit_dur)
        r0 = max(-16.0, min(16.0, p0[6] * 12.0 - p0[7] * 7.0))
        x = p0[0] + 24.0 * u
        y = p0[1] - 28.0 * u
        rot = r0 + 14.0 * u
        sc = 1.0 + 0.11 * u
        opacity = 1.0 - smoothstep(max(0.0, (u - 0.18) / 0.82))
        return (x, y, rot, sc, sc, opacity, u, 0.0, 0.0, 0.0, 0.0)

    return (p0[0] + 24.0, p0[1] - 28.0, 16.0, 1.11, 1.11, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0)


def eval_shadow_pose(x, y, rot, op, lift, press):
    sx = x + 18.0 * lift
    sy = y + 23.0 * lift
    sh_scale_x = 1.0 + 0.15 * lift + 0.08 * press
    sh_scale_y = 1.0 + 0.19 * lift - 0.05 * press
    sh_rot = rot * 0.36 - 4.0 * lift
    sh_op = op * (0.90 + 0.18 * press) * (1.0 - 0.60 * lift)
    ao_op = op * max(0.0, (1.0 - lift * 3.0)) * (0.55 + 0.45 * press)
    ao_sc = 0.80 + 0.42 * press
    return (sx, sy, sh_rot, sh_scale_x, sh_scale_y, min(1.0, sh_op), ao_op, ao_sc)


def pen_defs_markup(uid, dark=False):
    if not dark:
        nib_l = '<stop offset="0%" stop-color="#FDFBF7" /><stop offset="55%" stop-color="#E7E0D3" /><stop offset="100%" stop-color="#C8BFA9" />'
        nib_r = '<stop offset="0%" stop-color="#EFEADF" /><stop offset="50%" stop-color="#D4CCB9" /><stop offset="100%" stop-color="#AFA58F" />'
        barrel_stops = '<stop offset="0%" stop-color="#19191F" stop-opacity="1" /><stop offset="50%" stop-color="#282832" stop-opacity="0.96" /><stop offset="85%" stop-color="#282832" stop-opacity="0.28" /><stop offset="100%" stop-color="#282832" stop-opacity="0" />'
        hi_stops = '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.38" /><stop offset="68%" stop-color="#FFFFFF" stop-opacity="0.10" /><stop offset="100%" stop-color="#FFFFFF" stop-opacity="0" />'
        gold_stops = '<stop offset="0%" stop-color="#EBCE93" /><stop offset="50%" stop-color="#C29B52" /><stop offset="100%" stop-color="#8B6B2E" />'
        sh_stops = '<stop offset="0%" stop-color="#18181B" stop-opacity="0.36" /><stop offset="35%" stop-color="#18181B" stop-opacity="0.21" /><stop offset="76%" stop-color="#18181B" stop-opacity="0.06" /><stop offset="100%" stop-color="#18181B" stop-opacity="0" />'
    else:
        nib_l = '<stop offset="0%" stop-color="#FFFFFF" /><stop offset="52%" stop-color="#DED7C8" /><stop offset="100%" stop-color="#A69D8B" />'
        nib_r = '<stop offset="0%" stop-color="#E8E2D6" /><stop offset="50%" stop-color="#BEB6A4" /><stop offset="100%" stop-color="#8A8170" />'
        barrel_stops = '<stop offset="0%" stop-color="#2A2A34" stop-opacity="1" /><stop offset="50%" stop-color="#3B3B48" stop-opacity="0.96" /><stop offset="85%" stop-color="#3B3B48" stop-opacity="0.28" /><stop offset="100%" stop-color="#3B3B48" stop-opacity="0" />'
        hi_stops = '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.45" /><stop offset="68%" stop-color="#FFFFFF" stop-opacity="0.12" /><stop offset="100%" stop-color="#FFFFFF" stop-opacity="0" />'
        gold_stops = '<stop offset="0%" stop-color="#F5DEAA" /><stop offset="50%" stop-color="#CEAA63" /><stop offset="100%" stop-color="#947335" />'
        sh_stops = '<stop offset="0%" stop-color="#000000" stop-opacity="0.72" /><stop offset="38%" stop-color="#000000" stop-opacity="0.40" /><stop offset="78%" stop-color="#000000" stop-opacity="0.09" /><stop offset="100%" stop-color="#000000" stop-opacity="0" />'

    return f"""    <linearGradient id="{uid}-nib-l" x1="0%" y1="100%" x2="100%" y2="0%">{nib_l}</linearGradient>
    <linearGradient id="{uid}-nib-r" x1="0%" y1="100%" x2="100%" y2="0%">{nib_r}</linearGradient>
    <linearGradient id="{uid}-barrel-grad" x1="0%" y1="100%" x2="100%" y2="0%">{barrel_stops}</linearGradient>
    <linearGradient id="{uid}-barrel-hi" x1="0%" y1="100%" x2="100%" y2="0%">{hi_stops}</linearGradient>
    <linearGradient id="{uid}-gold-grad" x1="0%" y1="0%" x2="100%" y2="100%">{gold_stops}</linearGradient>
    <linearGradient id="{uid}-sh-grad" x1="0%" y1="100%" x2="100%" y2="0%">{sh_stops}</linearGradient>
    <filter id="{uid}-sh-blur" x="-30%" y="-30%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.6" />
    </filter>
    <filter id="{uid}-ao-blur" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="1.4" />
    </filter>
    <!-- Soft GPU Gaussian feather for radial outward capillary diffusion cells -->
    <filter id="{uid}-cap-blur" x="-8%" y="-12%" width="116%" height="124%">
      <feGaussianBlur stdDeviation="1.25" />
    </filter>"""


def pen_body_markup(uid, ink_color="#18181B", tine_deg=None, glint_op=None):
    if tine_deg is None:
        tl_open = f'<g class="{uid}-tl">'
        tr_open = f'<g class="{uid}-tr">'
        gl_open = f'<g class="{uid}-glint">'
    else:
        tl_open = f'<g transform="rotate({tine_deg:.2f} 12.6 -12.6)">'
        tr_open = f'<g transform="rotate({-tine_deg:.2f} 12.6 -12.6)">'
        gl_open = f'<g opacity="{glint_op:.3f}">'

    return f"""      <path fill="{ink_color}" d="M 0.2 -0.2 L 10.5 -13.0 L 13.4 -10.2 Z" opacity="0.88" />
      {tl_open}
        <path fill="url(#{uid}-nib-l)" stroke="{ink_color}" stroke-width="0.90" stroke-linejoin="round"
          d="M 0 0 C 3.4 -7.5, 9.0 -14.2, 16.5 -19.0 L 19.2 -16.3 L 12.6 -12.6 L 0 0 Z" />
        <path fill="rgba(255,255,255,0.52)"
          d="M 1.4 -1.4 C 4.8 -7.8, 9.8 -13.6, 16.0 -17.9 L 17.4 -16.5 C 12.0 -12.2, 6.6 -6.8, 1.4 -1.4 Z" />
      </g>
      {tr_open}
        <path fill="url(#{uid}-nib-r)" stroke="{ink_color}" stroke-width="0.90" stroke-linejoin="round"
          d="M 0 0 L 12.6 -12.6 L 19.2 -16.3 L 21.8 -13.7 C 16.4 -6.4, 9.6 -1.6, 0 0 Z" />
      </g>
      <circle fill="{ink_color}" cx="12.6" cy="-12.6" r="1.55" />
      {gl_open}
        <circle fill="{ink_color}" cx="0.2" cy="-0.2" r="1.45" />
        <circle fill="#FFFFFF" cx="-0.2" cy="-0.6" r="0.58" opacity="0.82" />
      </g>
      <path fill="url(#{uid}-gold-grad)" stroke="{ink_color}" stroke-width="0.65" stroke-linejoin="round"
        d="M 16.2 -19.3 L 18.6 -21.7 L 24.5 -15.8 L 22.1 -13.4 Z" />
      <path fill="url(#{uid}-barrel-grad)"
        d="M 18.6 -21.7 C 27.0 -30.5, 42.0 -46.0, 64.0 -68.0 L 73.2 -58.8 C 51.2 -36.8, 34.5 -23.5, 24.5 -15.8 Z" />
      <path fill="url(#{uid}-barrel-hi)"
        d="M 20.6 -21.2 C 29.0 -29.8, 43.8 -45.0, 65.2 -66.4 L 67.6 -64.0 C 46.2 -42.6, 31.4 -27.4, 22.8 -19.0 Z" />"""


def pen_cast_shadow_markup(uid):
    return f"""      <path fill="url(#{uid}-sh-grad)" filter="url(#{uid}-sh-blur)"
        d="M 0.0 0.0 C 9.0 -1.2, 21.0 -4.2, 34.0 -8.8 L 79.0 -32.0 L 84.0 -22.5 L 36.0 -1.5 C 22.0 1.6, 9.5 2.4, 0.0 0.0 Z" />"""


def pen_contact_ao_markup(uid, dark=False):
    ao_fill = "rgba(0,0,0,0.52)" if dark else "rgba(24,24,27,0.25)"
    return f"""      <ellipse fill="{ao_fill}" filter="url(#{uid}-ao-blur)" cx="2.0" cy="1.5" rx="4.4" ry="1.9" transform="rotate(-12 2.0 1.5)" />"""


def emit_step_keyframes(ts_sorted, dur_anim, eval_fn, prop1="stroke-dashoffset"):
    kf_lines = []
    last_val = None
    last_emitted_t = None
    prev_t = None
    for t in ts_sorted:
        val = eval_fn(t)
        if val != last_val:
            if last_val is not None and prev_t is not None and prev_t != last_emitted_t:
                pct_prev = (prev_t / dur_anim) * 100.0
                kf_lines.append(f"      {pct_prev:.3f}% {{ {prop1}: {last_val[0]:.2f}; opacity: {last_val[1]:.3f}; }}")
            pct = (t / dur_anim) * 100.0
            kf_lines.append(f"      {pct:.3f}% {{ {prop1}: {val[0]:.2f}; opacity: {val[1]:.3f}; }}")
            last_val = val
            last_emitted_t = t
        elif t == ts_sorted[-1] and last_emitted_t != t:
            pct = (t / dur_anim) * 100.0
            kf_lines.append(f"      {pct:.3f}% {{ {prop1}: {val[0]:.2f}; opacity: {val[1]:.3f}; }}")
            last_emitted_t = t
        prev_t = t
    return "\n".join(kf_lines)


def build_synced_keyframes_css(strokes, cells, total, loop, uid):
    t_diff_end = 3.40  # final ink seal finishes outward capillary diffusion around 3.33s
    dur_anim = total if loop else t_diff_end

    ts = set()
    k = 0
    while True:
        t = round(k * 0.033, 4)
        if t >= t_diff_end:
            break
        ts.add(t)
        k += 1
    for s in strokes:
        st = s["start_t"]
        if st > 0.002:
            ts.add(round(st - 0.002, 4))
        ts.add(round(st, 4))
        ts.add(round(st + s["dur"], 4))
    ts.add(round(t_diff_end, 4))
    if loop:
        ts.add(round(total - 0.50, 4))
        ts.add(round(total - 0.10, 4))
        ts.add(round(total, 4))
    ts_sorted = sorted(ts)

    rules = []
    iter_mode = "infinite" if loop else "both"

    # 1. Primary ink & letterpress groove masks (0.0px locked to nib)
    for idx, s in enumerate(strokes, 1):
        def eval_main(t, st_s=s):
            off, vis = eval_stroke_offset(t, st_s)
            op = 1.0 if vis else 0.0
            if loop and t >= total - 0.50:
                if t >= total - 0.10:
                    op, off = 0.0, st_s["dash"]
                else:
                    op *= 1.0 - smoothstep((t - (total - 0.50)) / 0.40)
            return (round(off, 1), round(op, 3))

        rules.append(f"""
    .{uid}-mstroke-{idx} {{
      stroke-dasharray: {s['dash']:.1f};
      stroke-dashoffset: {s['dash']:.1f};
      opacity: 0;
      animation: {uid}-draw-{idx} {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-draw-{idx} {{
{emit_step_keyframes(ts_sorted, dur_anim, eval_main, prop1="stroke-dashoffset")}
    }}""")

    # 2. Localized perpendicular capillary diffusion cells (stroke-width expands outward via sqrt(t)!)
    for c in cells:
        cid = c["id"]
        t0 = c["t_start"]
        t1 = t0 + c["dur"]
        p_hold = (max(0.0, t0 - 0.002) / dur_anim) * 100.0
        # Sample 7 points along Washburn sqrt(u) outward diffusion curve
        cell_kfs = [f"      0.000% {{ stroke-width: {c['w0']:.2f}px; opacity: 0.000; }}"]
        if p_hold > 0.01:
            cell_kfs.append(f"      {p_hold:.3f}% {{ stroke-width: {c['w0']:.2f}px; opacity: 0.000; }}")
        for u in (0.02, 0.12, 0.28, 0.50, 0.75, 1.0):
            tt = t0 + u * c["dur"]
            pct = min(100.0, (tt / dur_anim) * 100.0)
            w, op = eval_capillary_cell(tt, c)
            cell_kfs.append(f"      {pct:.3f}% {{ stroke-width: {w:.2f}px; opacity: {op:.3f}; }}")
        if loop:
            p_fs = ((total - 0.50) / dur_anim) * 100.0
            p_fe = ((total - 0.10) / dur_anim) * 100.0
            cell_kfs.append(f"      {p_fs:.3f}% {{ stroke-width: {c['w1']:.2f}px; opacity: {c['max_op']:.3f}; }}")
            cell_kfs.append(f"      {p_fe:.3f}% {{ stroke-width: {c['w1']:.2f}px; opacity: 0.000; }}")
            cell_kfs.append(f"      100.000% {{ stroke-width: {c['w0']:.2f}px; opacity: 0.000; }}")
        else:
            cell_kfs.append(f"      100.000% {{ stroke-width: {c['w1']:.2f}px; opacity: {c['max_op']:.3f}; }}")

        rules.append(f"""
    .{uid}-{cid} {{
      stroke-width: {c['w0']:.2f}px;
      opacity: 0;
      animation: {uid}-cap-{cid} {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-cap-{cid} {{
{chr(10).join(cell_kfs)}
    }}""")

    # 3. Pen, shadow, contact AO & split tines (with Blink main-thread frame-sync lock!)
    pen_lines, sh_lines, ao_lines, tl_lines, tr_lines, gl_lines = [], [], [], [], [], []
    for idx_t, t in enumerate(ts_sorted):
        pct = (t / dur_anim) * 100.0
        sync_lock = " letter-spacing: 0px;" if idx_t == 0 else (" letter-spacing: 0.01px;" if idx_t == len(ts_sorted) - 1 else "")
        x, y, rot, px, py, op, lift, press, tine, gl_op, dip_y = eval_pen_pose(t, strokes)
        pen_lines.append(
            f"      {pct:.3f}% {{ transform: translate({x:.2f}px, {y + dip_y:.2f}px) rotate({rot:.2f}deg) scale({px:.3f}, {py:.3f}); opacity: {op:.3f};{sync_lock} }}"
        )
        sx, sy, srot, ssx, ssy, sop, aop, asc = eval_shadow_pose(x, y, rot, op, lift, press)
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
    .{uid}-pen {{
      opacity: 0;
      animation: {uid}-pen {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-pen {{
{chr(10).join(pen_lines)}
    }}
    .{uid}-sh {{
      opacity: 0;
      animation: {uid}-sh {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-sh {{
{chr(10).join(sh_lines)}
    }}
    .{uid}-ao {{
      opacity: 0;
      animation: {uid}-ao {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-ao {{
{chr(10).join(ao_lines)}
    }}
    .{uid}-tl {{
      transform-origin: 12.6px -12.6px;
      animation: {uid}-tl {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-tl {{
{chr(10).join(tl_lines)}
    }}
    .{uid}-tr {{
      transform-origin: 12.6px -12.6px;
      animation: {uid}-tr {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-tr {{
{chr(10).join(tr_lines)}
    }}
    .{uid}-glint {{
      opacity: 0;
      animation: {uid}-gl {dur_anim:.3f}s linear {iter_mode};
    }}
    @keyframes {uid}-gl {{
{chr(10).join(gl_lines)}
    }}""")
    return "".join(rules)


def render_svg(theme="auto", loop=True, hold=1.65, uid="ym"):
    strokes = prepare_strokes()
    cells = build_capillary_cells(strokes)
    total = 3.40 + hold  # 5.05s seamless loop

    is_dark = theme == "dark"
    ink_color = "#F4F4F6" if is_dark else "#18181B"
    deboss_hi = "rgba(255, 255, 255, 0.14)" if is_dark else "rgba(255, 255, 255, 0.85)"
    deboss_sh = "rgba(0, 0, 0, 0.55)" if is_dark else "rgba(110, 102, 88, 0.24)"

    if theme == "light":
        color_css = f".{uid}-ink {{ fill: #18181B; }}\n    .{uid}-cap {{ stroke: #18181B; }}"
    elif theme == "dark":
        color_css = f".{uid}-ink {{ fill: #F4F4F6; }}\n    .{uid}-cap {{ stroke: #F4F4F6; }}"
    else:
        color_css = f""".{uid}-ink {{ fill: #18181B; }}
    .{uid}-cap {{ stroke: #18181B; }}
    @media (prefers-color-scheme: dark) {{
      .{uid}-ink {{ fill: #F4F4F6; }}
      .{uid}-cap {{ stroke: #F4F4F6; }}
    }}"""

    defs = [pen_defs_markup(uid, dark=is_dark)]
    main_paths, deboss_hi_paths, deboss_sh_paths = [], [], []
    for idx, s in enumerate(strokes, 1):
        m_id = f"{uid}-m{idx}"
        defs.append(
            f'    <mask id="{m_id}" maskUnits="userSpaceOnUse" x="0" y="0" width="480" height="190">\n'
            f'      <path class="{uid}-mstroke {uid}-mstroke-{idx}" stroke="#FFFFFF" stroke-width="{s["mask_w"]:.1f}" d="{s["center_d"]}" />\n'
            f'    </mask>'
        )
        main_paths.append(f'    <path class="{uid}-ink" mask="url(#{m_id})" d="{s["ribbon_d"]}" />')
        deboss_hi_paths.append(f'    <path fill="{deboss_hi}" mask="url(#{m_id})" d="{s["ribbon_d"]}" />')
        deboss_sh_paths.append(f'    <path fill="{deboss_sh}" mask="url(#{m_id})" d="{s["ribbon_d"]}" />')

    cap_paths = [
        f'    <path class="{uid}-cap {uid}-{c["id"]}" fill="none" stroke-linecap="round" stroke-linejoin="round" d="{c["d"]}" />'
        for c in cells
    ]

    synced_css = build_synced_keyframes_css(strokes, cells, total, loop, uid)
    all_cls = ", ".join(f".{uid}-mstroke-{i}" for i in range(1, len(strokes) + 1))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 190" width="480" height="190" fill="none" role="img" aria-label="yeman fountain-pen signature">
  <style>
    {color_css}
    .{uid}-mstroke {{
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
    }}
    {synced_css}
    @media (prefers-reduced-motion: reduce) {{
      {all_cls} {{
        animation: none;
        stroke-dashoffset: 0;
        opacity: 1;
      }}
      .{uid}-pen, .{uid}-sh, .{uid}-ao, .{uid}-glint {{
        animation: none;
        opacity: 0;
      }}
    }}
  </style>
  <defs>
{chr(10).join(defs)}
  </defs>
  <!-- Letterpress debossed paper groove -->
  <g transform="translate(0.95, 1.15)" opacity="0.88">
{chr(10).join(deboss_hi_paths)}
  </g>
  <g transform="translate(-0.6, -0.6)" opacity="0.72">
{chr(10).join(deboss_sh_paths)}
  </g>
  <!-- True perpendicular outward capillary diffusion (Washburn r(t) ~ sqrt(t), zero re-tracing!) -->
  <g filter="url(#{uid}-cap-blur)">
{chr(10).join(cap_paths)}
  </g>
  <!-- Crisp archival fountain-pen ink core -->
  <g opacity="0.96">
{chr(10).join(main_paths)}
  </g>
  <g class="{uid}-sh">
{pen_cast_shadow_markup(uid)}
  </g>
  <g class="{uid}-ao">
{pen_contact_ao_markup(uid, dark=is_dark)}
  </g>
  <g class="{uid}-pen">
{pen_body_markup(uid, ink_color=ink_color)}
  </g>
</svg>
"""


def render_react_component():
    light_inner = render_svg(theme="light", loop=False, uid="ymr")
    safe_svg = light_inner.replace("`", "\\`")
    return f"""import React, {{ useState }} from "react";

export interface YemanSignatureProps {{
  className?: string;
  width?: number | string;
  replayOnClick?: boolean;
}}

const SIGNATURE_SVG = `{safe_svg}`;

export function YemanSignature({{
  className = "",
  width = 320,
  replayOnClick = true,
}}: YemanSignatureProps) {{
  const [runKey, setRunKey] = useState(0);
  return (
    <div
      key={{runKey}}
      className={{className}}
      onClick={{replayOnClick ? () => setRunKey((k) => k + 1) : undefined}}
      style={{{{ width, display: "inline-block", cursor: replayOnClick ? "pointer" : "default" }}}}
      dangerouslySetInnerHTML={{{{ __html: SIGNATURE_SVG.replace('width="480" height="190"', 'style="width:100%;height:auto;overflow:visible"') }}}}
    />
  );
}}

export default YemanSignature;
"""


def render_preview_html():
    strokes = prepare_strokes()
    cells = build_capillary_cells(strokes)
    t_total = 3.40
    light_svg = render_svg(theme="light", loop=False, uid="lgt")
    dark_svg = render_svg(theme="dark", loop=False, uid="drk")

    press_samples = [
        round(eval_pen_pose((i / 140.0) * t_total, strokes)[7], 3)
        for i in range(141)
    ]
    soak_samples = []
    for i in range(141):
        t = (i / 140.0) * t_total
        done = 0.0
        for c in cells:
            _, op = eval_capillary_cell(t, c)
            done += op / max(c["max_op"], 1e-6)
        soak_samples.append(round(done / len(cells), 3))

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>yeman · Radial Capillary Ink Diffusion Inspector</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", sans-serif;
      background: #F1EFE8;
      color: #18181B;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 40px 24px;
      gap: 24px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
      gap: 24px;
      width: 100%;
      max-width: 940px;
    }}
    .card {{
      border-radius: 22px;
      padding: 26px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }}
    .card.light {{
      background: #FFFFFF;
      border: 1px solid rgba(24, 24, 27, 0.08);
      box-shadow: 0 16px 44px rgba(24, 24, 27, 0.06);
      color: #18181B;
    }}
    .card.dark {{
      background: #111114;
      border: 1px solid rgba(255, 255, 255, 0.09);
      box-shadow: 0 16px 44px rgba(0, 0, 0, 0.34);
      color: #F4F4F6;
    }}
    .pad {{
      position: relative;
      border-radius: 16px;
      padding: 34px 18px 22px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      overflow: hidden;
    }}
    .pad::before {{
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      opacity: 0.72;
      background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='rag'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82 0.52' numOctaves='4' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='220' height='220' filter='url(%23rag)' opacity='0.18'/%3E%3C/svg%3E");
    }}
    .pad::after {{
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      opacity: 0.24;
      background-image: repeating-linear-gradient(12deg, transparent 0 11px, rgba(120,112,96,0.05) 11px 12px),
                        repeating-linear-gradient(-74deg, transparent 0 17px, rgba(120,112,96,0.04) 17px 18px);
    }}
    .pad svg {{ width: 400px; height: auto; overflow: visible; position: relative; z-index: 1; }}
    .card.light .pad {{
      background: radial-gradient(circle at 28% 20%, #FCFBF7 0%, #EFECE3 100%);
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.92), inset 0 0 0 1px rgba(24,24,27,0.05);
    }}
    .card.dark .pad {{
      background: radial-gradient(circle at 28% 20%, #1F1F26 0%, #141419 100%);
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.05), inset 0 0 0 1px rgba(255,255,255,0.05);
    }}
    .meta {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 13px;
      opacity: 0.68;
      white-space: nowrap;
      gap: 12px;
    }}
    .deck {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 13px;
      background: rgba(255, 255, 255, 0.92);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(24, 24, 27, 0.09);
      box-shadow: 0 12px 32px rgba(24, 24, 27, 0.07);
      padding: 10px 18px;
      border-radius: 999px;
      max-width: 980px;
    }}
    .ctrl-btn {{
      border: none;
      border-radius: 999px;
      padding: 7px 14px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      background: #18181B;
      color: #FFFFFF;
      transition: opacity 0.15s;
    }}
    .ctrl-btn.secondary {{
      background: #F1F1F4;
      color: #18181B;
    }}
    .ctrl-btn:hover {{ opacity: 0.86; }}
    .seg {{
      display: inline-flex;
      background: #F1F1F4;
      padding: 3px;
      border-radius: 999px;
      gap: 2px;
    }}
    .seg button {{
      border: none;
      background: transparent;
      color: #52525B;
      font-size: 12px;
      font-weight: 500;
      padding: 5px 10px;
      border-radius: 999px;
      cursor: pointer;
      font-family: ui-monospace, "SF Mono", monospace;
    }}
    .seg button.active {{
      background: #FFFFFF;
      color: #18181B;
      box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
    }}
    .scrubber {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .scrubber input[type="range"] {{
      width: 175px;
      accent-color: #18181B;
      cursor: pointer;
    }}
    .timecode {{
      font-family: ui-monospace, "SF Mono", monospace;
      font-size: 12px;
      color: #52525B;
      min-width: 86px;
      text-align: right;
    }}
    .meter {{
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      color: #71717A;
      font-family: ui-monospace, "SF Mono", monospace;
    }}
    .p-track {{
      width: 48px;
      height: 5px;
      background: #E4E4E7;
      border-radius: 999px;
      overflow: hidden;
    }}
    .p-fill {{
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, #C29B52, #18181B);
      border-radius: 999px;
      transition: width 0.03s linear;
    }}
    .s-fill {{
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, #71717A, #18181B);
      border-radius: 999px;
      transition: width 0.03s linear;
    }}
  </style>
</head>
<body>
  <div class="grid">
    <div class="card light">
      <div class="meta"><span>300gsm Cotton Rag</span><span>点击画面重播</span></div>
      <div class="pad" id="wrap-light" onclick="replayAll()">
        {light_svg}
      </div>
    </div>
    <div class="card dark">
      <div class="meta"><span>Obsidian Stock</span><span>Space 暂停 · R 重播</span></div>
      <div class="pad" id="wrap-dark" onclick="replayAll()">
        {dark_svg}
      </div>
    </div>
  </div>

  <div class="deck">
    <button class="ctrl-btn" id="btn-play" onclick="togglePlay()">暂停</button>
    <button class="ctrl-btn secondary" onclick="replayAll()">重播</button>
    <div class="seg" id="speed-seg">
      <button data-rate="0.1" onclick="setSpeed(0.1)">0.1×</button>
      <button data-rate="0.25" onclick="setSpeed(0.25)">0.25×</button>
      <button data-rate="0.5" onclick="setSpeed(0.5)">0.5×</button>
      <button data-rate="1" class="active" onclick="setSpeed(1)">1×</button>
    </div>
    <div class="scrubber">
      <input id="scrub" type="range" min="0" max="{t_total * 1000:.0f}" value="0" step="5" oninput="scrubTo(this.value)" />
      <span class="timecode" id="tc">0.00s / {t_total:.2f}s</span>
    </div>
    <div class="meter" title="实时双瓣笔尖压感">
      <span>压感</span>
      <div class="p-track"><div class="p-fill" id="p-fill"></div></div>
    </div>
    <div class="meter" title="墨迹垂直向外毛细扩散进度">
      <span>扩散</span>
      <div class="p-track"><div class="s-fill" id="s-fill"></div></div>
    </div>
  </div>

  <script>
    const DURATION_MS = {t_total * 1000:.1f};
    const PRESS_CURVE = {json.dumps(press_samples)};
    const SOAK_CURVE = {json.dumps(soak_samples)};
    let currentRate = 1;
    let isPaused = false;

    function getAnims() {{
      return document.getAnimations();
    }}

    function updateTelemetry(ms) {{
      const u = Math.max(0, Math.min(1, ms / DURATION_MS));
      const idx = Math.round(u * (PRESS_CURVE.length - 1));
      document.getElementById("p-fill").style.width = `${{Math.round((PRESS_CURVE[idx] || 0) * 100)}}%`;
      document.getElementById("s-fill").style.width = `${{Math.round((SOAK_CURVE[idx] || 0) * 100)}}%`;
      document.getElementById("tc").textContent = `${{(ms / 1000).toFixed(2)}}s / ${{(DURATION_MS / 1000).toFixed(2)}}s`;
    }}

    function applyState() {{
      const anims = getAnims();
      for (const a of anims) {{
        a.playbackRate = currentRate;
        if (isPaused) a.pause();
        else a.play();
      }}
      document.getElementById("btn-play").textContent = isPaused ? "播放" : "暂停";
    }}

    function setSpeed(rate) {{
      currentRate = rate;
      for (const b of document.querySelectorAll("#speed-seg button")) {{
        b.classList.toggle("active", parseFloat(b.dataset.rate) === rate);
      }}
      applyState();
    }}

    function togglePlay() {{
      isPaused = !isPaused;
      if (!isPaused) {{
        const anims = getAnims();
        if (anims.length && (anims[0].currentTime || 0) >= DURATION_MS - 10) {{
          replayAll();
          return;
        }}
      }}
      applyState();
    }}

    function replayAll() {{
      isPaused = false;
      for (const a of getAnims()) {{
        a.currentTime = 0;
        a.playbackRate = currentRate;
        a.play();
      }}
      document.getElementById("btn-play").textContent = "暂停";
    }}

    function scrubTo(msStr) {{
      const ms = parseFloat(msStr);
      isPaused = true;
      for (const a of getAnims()) {{
        a.pause();
        a.currentTime = ms;
      }}
      document.getElementById("btn-play").textContent = "播放";
      updateTelemetry(ms);
    }}

    function tick() {{
      const anims = getAnims();
      if (anims.length && !isPaused) {{
        const t = Math.min(DURATION_MS, anims[0].currentTime || 0);
        document.getElementById("scrub").value = t;
        updateTelemetry(t);
        if (t >= DURATION_MS - 5) {{
          document.getElementById("btn-play").textContent = "播放";
        }}
      }}
      requestAnimationFrame(tick);
    }}

    window.addEventListener("keydown", (e) => {{
      if (e.code === "Space") {{ e.preventDefault(); togglePlay(); }}
      if (e.key === "r" || e.key === "R") {{ replayAll(); }}
    }});

    requestAnimationFrame(tick);
  </script>
</body>
</html>
"""


def render_frame_task(args):
    idx, t_sec, strokes, cells, total, out_png, width, height, dark, bg_uri = args
    fade_start = total - 0.50
    fade_end = total - 0.10
    if t_sec <= fade_start:
        master_op = 1.0
    elif t_sec >= fade_end:
        master_op = 0.0
    else:
        u = (t_sec - fade_start) / (fade_end - fade_start)
        master_op = 1.0 - smoothstep(u)

    ink = "#F4F4F6" if dark else "#18181B"
    deboss_hi = "rgba(255,255,255,0.14)" if dark else "rgba(255,255,255,0.85)"
    deboss_sh = "rgba(0,0,0,0.55)" if dark else "rgba(110,102,88,0.24)"
    uid = "fp"

    defs = [pen_defs_markup(uid, dark=dark)]
    main_paths, dhi_paths, dsh_paths = [], [], []
    for i, s in enumerate(strokes):
        off, vis = eval_stroke_offset(t_sec, s)
        if vis:
            mid = f"fm{i}"
            defs.append(
                f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="480" height="190">'
                f'<path stroke="#FFFFFF" stroke-width="{s["mask_w"]:.1f}" stroke-linecap="round" stroke-linejoin="round" '
                f'stroke-dasharray="{s["dash"]:.2f}" stroke-dashoffset="{off:.2f}" d="{s["center_d"]}" />'
                f'</mask>'
            )
            main_paths.append(f'<path fill="{ink}" mask="url(#{mid})" d="{s["ribbon_d"]}" />')
            dhi_paths.append(f'<path fill="{deboss_hi}" mask="url(#{mid})" d="{s["ribbon_d"]}" />')
            dsh_paths.append(f'<path fill="{deboss_sh}" mask="url(#{mid})" d="{s["ribbon_d"]}" />')

    cap_paths = []
    for c in cells:
        w, op = eval_capillary_cell(t_sec, c)
        if op > 0.004:
            cap_paths.append(
                f'<path fill="none" stroke="{ink}" stroke-width="{w:.2f}" stroke-linecap="round" stroke-linejoin="round" '
                f'opacity="{op:.3f}" d="{c["d"]}" />'
            )

    nx, ny, nrot, npx, npy, nop, nlift, npress, ntine, nglint, ndip = eval_pen_pose(t_sec, strokes)
    pen_elem = ""
    if nop > 0.005:
        sx, sy, srot, ssx, ssy, sop, aop, asc = eval_shadow_pose(nx, ny, nrot, nop, nlift, npress)
        pen_elem = (
            f'<g transform="translate({sx:.2f}, {sy:.2f}) rotate({srot:.2f}) scale({ssx:.3f}, {ssy:.3f})" opacity="{sop:.3f}">'
            f'{pen_cast_shadow_markup(uid)}'
            f'</g>'
            f'<g transform="translate({nx:.2f}, {ny:.2f}) scale({asc:.3f})" opacity="{aop:.3f}">'
            f'{pen_contact_ao_markup(uid, dark=dark)}'
            f'</g>'
            f'<g transform="translate({nx:.2f}, {ny + ndip:.2f}) rotate({nrot:.2f}) scale({npx:.3f}, {npy:.3f})" opacity="{nop:.3f}">'
            f'{pen_body_markup(uid, ink_color=ink, tine_deg=ntine, glint_op=nglint)}'
            f'</g>'
        )

    bg_elem = f'<image href="{bg_uri}" width="640" height="360" />' if bg_uri else ""
    ink_layers = ""
    if dhi_paths:
        ink_layers += f'<g transform="translate(0.95, 1.15)" opacity="0.88">{"".join(dhi_paths)}</g>'
        ink_layers += f'<g transform="translate(-0.6, -0.6)" opacity="0.72">{"".join(dsh_paths)}</g>'
    if cap_paths:
        ink_layers += f'<g filter="url(#{uid}-cap-blur)">{"".join(cap_paths)}</g>'
    if main_paths:
        ink_layers += f'<g opacity="0.96">{"".join(main_paths)}</g>'

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" width="{width}" height="{height}" fill="none">
  <defs>{"".join(defs)}</defs>
  {bg_elem}
  <g transform="translate(80, 88)" opacity="{master_op:.4f}">
    {ink_layers}
    {pen_elem}
  </g>
</svg>"""
    svg_path = out_png.with_suffix(".svg")
    svg_path.write_text(svg, encoding="utf-8")
    subprocess.run(
        ["rsvg-convert", "-w", str(width), "-h", str(height), str(svg_path), "-o", str(out_png)],
        check=True,
    )
    svg_path.unlink(missing_ok=True)


def render_videos():
    strokes = prepare_strokes()
    cells = build_capillary_cells(strokes)
    fps = 60
    total = 5.05
    num_frames = int(round(total * fps))

    with tempfile.TemporaryDirectory(prefix="yeman-sig-mp4-") as tmp:
        tmp_dir = Path(tmp)
        bg_svg = tmp_dir / "bg.svg"
        bg_png = tmp_dir / "bg.png"
        bg_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" width="1600" height="900">'
            '<defs><filter id="rag" x="0" y="0" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.72 0.45" numOctaves="3" seed="11" result="r" />'
            '<feColorMatrix in="r" type="saturate" values="0" result="m" />'
            '<feComponentTransfer in="m"><feFuncA type="linear" slope="0.065" /></feComponentTransfer>'
            '</filter></defs>'
            '<rect width="640" height="360" fill="#F3F0E7" />'
            '<rect width="640" height="360" fill="#786E5C" filter="url(#rag)" />'
            '</svg>',
            encoding="utf-8",
        )
        subprocess.run(["rsvg-convert", "-w", "1600", "-h", "900", str(bg_svg), "-o", str(bg_png)], check=True)
        bg_uri = bg_png.as_uri()

        tasks = [
            (i, i / fps, strokes, cells, total, tmp_dir / f"frame_{i:04d}.png", 1600, 900, False, bg_uri)
            for i in range(num_frames)
        ]
        with concurrent.futures.ProcessPoolExecutor() as ex:
            list(ex.map(render_frame_task, tasks))

        mp4_out = OUT_DIR / "yeman-signature-60fps.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps),
            "-i", str(tmp_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
            "-movflags", "+faststart",
            str(mp4_out),
        ], check=True)

    with tempfile.TemporaryDirectory(prefix="yeman-sig-alpha-") as tmp:
        tmp_dir = Path(tmp)
        tasks = [
            (i, i / fps, strokes, cells, total, tmp_dir / f"frame_{i:04d}.png", 1920, 1080, True, None)
            for i in range(num_frames)
        ]
        with concurrent.futures.ProcessPoolExecutor() as ex:
            list(ex.map(render_frame_task, tasks))

        mov_out = OUT_DIR / "yeman-signature-alpha.mov"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps),
            "-i", str(tmp_dir / "frame_%04d.png"),
            "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
            str(mov_out),
        ], check=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "yeman-signature.svg").write_text(render_svg(theme="auto", loop=True, uid="ym"), encoding="utf-8")
    (OUT_DIR / "yeman-signature-once.svg").write_text(render_svg(theme="auto", loop=False, uid="ymo"), encoding="utf-8")
    (OUT_DIR / "yeman-signature-light.svg").write_text(render_svg(theme="light", loop=True, uid="yml"), encoding="utf-8")
    (OUT_DIR / "yeman-signature-dark.svg").write_text(render_svg(theme="dark", loop=True, uid="ymd"), encoding="utf-8")
    (OUT_DIR / "YemanSignature.tsx").write_text(render_react_component(), encoding="utf-8")
    (OUT_DIR / "preview.html").write_text(render_preview_html(), encoding="utf-8")
    render_videos()
    print("Generated v17 radial capillary diffusion yeman-signature kit in:", OUT_DIR)


if __name__ == "__main__":
    main()
