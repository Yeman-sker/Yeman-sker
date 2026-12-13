#!/usr/bin/env python3
"""
Builds the Museum-Grade Chinese Ink-Wash Architectural Scroll + Live Split-Tine
Fountain-Pen Reveal, Calligraphic `yeman` Signature, Cinnabar Seal Chop, and
Live 52-Week Contribution Horizon for https://github.com/Yeman-sker.

Zero external Python dependencies (Python 3 stdlib only, GitHub Actions ready).
Generates:
  - assets/chinese-ink-light.svg  (Warm Xuan Paper, Sumi Ink, Cinnabar Seal)
  - assets/chinese-ink-dark.svg   (Moonlit Obsidian Silk, Silver-Ivory Ink, Cinnabar Seal)
"""

import base64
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
            "User-Agent": "yeman-chinese-ink-builder",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]


def build_contrib_horizon_path(weeks, x0=44.0, x1=520.0, base_y=518.0, max_h=15.0):
    """Builds a whisper-delicate smooth cubic curve encoding all 52 real commit weeks."""
    w52 = weeks[-52:] if len(weeks) >= 52 else weeks
    vals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in w52]
    max_v = max(vals) or 1
    n = len(vals)
    pts = []
    for i, v in enumerate(vals):
        px = x0 + (x1 - x0) * (i / max(1, n - 1))
        py = base_y - ((v / max_v) ** 0.72) * max_h
        pts.append((px, py))

    # Smooth Catmull-Rom / quadratic midpoints
    cmds = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(1, len(pts) - 1):
        mx = (pts[i][0] + pts[i + 1][0]) * 0.5
        my = (pts[i][1] + pts[i + 1][1]) * 0.5
        cmds.append(f"Q{pts[i][0]:.1f},{pts[i][1]:.1f} {mx:.1f},{my:.1f}")
    cmds.append(f"L{pts[-1][0]:.1f},{pts[-1][1]:.1f}")
    line_d = " ".join(cmds)
    area_d = line_d + f" L{x1:.1f},{base_y:.1f} L{x0:.1f},{base_y:.1f} Z"
    return line_d, area_d


def sample_cubic_chain(segments, samples_per_seg=24):
    """Sample a chain of cubic Beziers [(p0, p1, p2, p3), ...] with cumulative arc length."""
    pts = []
    cum = 0.0
    prev = None
    for p0, p1, p2, p3 in segments:
        for k in range(samples_per_seg + 1):
            if pts and k == 0:
                continue
            t = k / samples_per_seg
            mt = 1.0 - t
            x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            dx = 3 * mt**2 * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t**2 * (p3[0] - p2[0])
            dy = 3 * mt**2 * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t**2 * (p3[1] - p2[1])
            mag = math.hypot(dx, dy) or 1.0
            if prev is not None:
                cum += math.hypot(x - prev[0], y - prev[1])
            pts.append((x, y, dx / mag, dy / mag, cum))
            prev = (x, y)
    return pts, cum


def point_at_frac(pts, total_len, frac):
    target = max(0.0, min(1.0, frac)) * total_len
    lo, hi = 0, len(pts) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if pts[mid][4] <= target:
            lo = mid
        else:
            hi = mid
    a, b = pts[lo], pts[hi]
    span = max(b[4] - a[4], 1e-6)
    u = max(0.0, min(1.0, (target - a[4]) / span))
    return (
        a[0] + (b[0] - a[0]) * u,
        a[1] + (b[1] - a[1]) * u,
        a[2] + (b[2] - a[2]) * u,
        a[3] + (b[3] - a[3]) * u,
    )


def chinese_cinnabar_seal_markup(uid, cx, cy, size=24.0):
    """
    Authentic carved Chinese cinnabar-vermilion square seal chop (`野` stylized seal-script)
    with subtle weathered stone texture!
    """
    half = size * 0.5
    x0, y0 = cx - half, cy - half
    # Stylized geometric Xiaozhuan (小篆) seal carving inside cinnabar red stamp
    return f"""    <g class="{uid}-seal" transform-origin="{cx:.1f}px {cy:.1f}px">
      <rect x="{x0:.1f}" y="{y0:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2.6" fill="#B93829" filter="url(#{uid}-seal-tex)" />
      <rect x="{x0 + 1.9:.1f}" y="{y0 + 1.9:.1f}" width="{size - 3.8:.1f}" height="{size - 3.8:.1f}" rx="1.4" fill="none" stroke="#F6F1E7" stroke-width="1.05" opacity="0.90" />
      <!-- Stylized Seal-Script Carving (里 + 予 -> 野) -->
      <g stroke="#F6F1E7" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round" fill="none" opacity="0.92">
        <!-- Left radical (里) -->
        <rect x="{x0 + 4.4:.1f}" y="{y0 + 4.8:.1f}" width="6.2" height="5.6" rx="0.6" />
        <line x1="{x0 + 7.5:.1f}" y1="{y0 + 4.8:.1f}" x2="{x0 + 7.5:.1f}" y2="{y0 + 18.4:.1f}" />
        <line x1="{x0 + 4.6:.1f}" y1="{y0 + 7.6:.1f}" x2="{x0 + 10.4:.1f}" y2="{y0 + 7.6:.1f}" />
        <line x1="{x0 + 4.6:.1f}" y1="{y0 + 14.2:.1f}" x2="{x0 + 10.4:.1f}" y2="{y0 + 14.2:.1f}" />
        <line x1="{x0 + 4.0:.1f}" y1="{y0 + 18.4:.1f}" x2="{x0 + 10.8:.1f}" y2="{y0 + 18.4:.1f}" />
        <!-- Right radical (予) -->
        <path d="M{x0 + 13.0:.1f},{y0 + 5.2:.1f} H{x0 + 19.2:.1f} L{x0 + 16.0:.1f},{y0 + 8.6:.1f}" />
        <path d="M{x0 + 12.6:.1f},{y0 + 10.8:.1f} H{x0 + 19.6:.1f} L{x0 + 17.8:.1f},{y0 + 13.0:.1f}" />
        <path d="M{x0 + 16.2:.1f},{y0 + 10.8:.1f} V{y0 + 18.2:.1f} L{x0 + 14.0:.1f},{y0 + 16.8:.1f}" />
      </g>
    </g>"""


def build_chinese_ink_svg(total_contribs, weeks, plate_path: Path, theme="light", uid="cnl"):
    is_dark = (theme == "dark")
    plate_b64 = base64.b64encode(plate_path.read_bytes()).decode("ascii")

    # Palette matched seamlessly to the warm Xuan paper / moonlit obsidian plate edges
    if not is_dark:
        bg = "#F3EFE4"
        ink = "#1D1B18"
        muted = "#706B60"
        faint = "#C8C2B5"
        border = "rgba(29, 27, 24, 0.09)"
        accent = "#B93829"  # Chinese cinnabar vermilion
    else:
        bg = "#141519"
        ink = "#ECE7DC"
        muted = "#8F8D88"
        faint = "#32343D"
        border = "rgba(236, 231, 220, 0.09)"
        accent = "#CF4A38"

    # Graceful sweeping fountain-pen brush trajectory across the Chinese ink-wash skyline
    # (Starts left pine/eaves -> sweeps up over flying-eave hall & pagoda -> modern skyscrapers -> central arch -> right watchtower!)
    sweep_segs = [
        ((72, 392),  (135, 345), (195, 295), (255, 276)),  # left Huizhou eaves -> flying-eave pavilion
        ((255, 276), (305, 260), (332, 185), (362, 232)),  # soaring skyscraper & octagonal pagoda
        ((362, 232), (420, 318), (485, 362), (555, 326)),  # arched stone bridge -> central pavilions
        ((555, 326), (605, 295), (628, 192), (668, 224)),  # rising modern skyline (Jin Mao / SWFC)
        ((668, 224), (735, 278), (795, 338), (868, 304)),  # right gatehouse & right stone bridge
        ((868, 304), (905, 286), (925, 315), (942, 342)),  # sweeping misty ink trail off right edge
    ]
    sweep_pts, sweep_len = sample_cubic_chain(sweep_segs, samples_per_seg=22)
    sweep_d = f"M{sweep_segs[0][0][0]:.1f},{sweep_segs[0][0][1]:.1f} " + " ".join(
        f"C{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}"
        for (_, p1, p2, p3) in sweep_segs
    )

    # Secondary wide soft ink-wash reveal sweep (expands full-bleed edge-to-edge with zero horizontal seam!)
    upper_wash_d = "M-30,130 C220,105 420,100 640,105 C790,110 900,120 1030,135"
    lower_wash_d = "M-30,445 C220,460 440,460 660,445 C800,435 910,430 1030,425"

    # Real 52-week contribution horizon waveform (subtle bottom-left archival signature)
    horizon_line_d, horizon_area_d = build_contrib_horizon_path(weeks, x0=44.0, x1=524.0, base_y=516.0, max_h=14.0)

    # v17 `yeman` signature placed cleanly in the open bottom-right Xuan paper!
    sig_strokes = g.prepare_strokes()
    sig_tx, sig_ty, sig_scale = 656.0, 446.0, 0.50

    # Unified museum scroll choreography (total = 12.20s seamless loop):
    #   0.00 -> 0.24s : Pen touches down on left Xuan paper
    #   0.24 -> 3.34s : Pen sweeps gracefully across the scroll; ink-wash architecture blooms organically under & behind nib!
    #   3.34 -> 3.74s : Graceful airborne arc to bottom-right signature space
    #   3.74 -> 5.50s : Live calligraphic `yeman` fountain-pen signature
    #   5.50 -> 5.92s : Pen lifts gracefully away + cinnabar seal stamps cleanly onto the Xuan paper!
    #   5.92 -> 11.45s: 5.5s serene gallery contemplation hold
    #   11.45-> 12.10s: Gentle soft fade out & seamless loop reset
    t_sk_start = 0.24
    t_sk_dur = 3.10
    t_sk_end = t_sk_start + t_sk_dur       # 3.34s
    t_sig_base = 3.74                      # 400ms airborne hop
    sig_time_scale = 0.72                  # graceful calligraphic pace
    t_sig_end = t_sig_base + (2.71 - 0.26) * sig_time_scale  # ~5.50s
    t_pen_exit = t_sig_end + 0.44          # ~5.94s
    t_seal_in = t_sig_end + 0.08           # ~5.58s (cinnabar chop presses right as signature finishes!)
    total = 12.20

    def sweep_frac_at(t):
        if t <= t_sk_start:
            return 0.0
        if t >= t_sk_end:
            return 1.0
        u = (t - t_sk_start) / t_sk_dur
        return g.smoothstep(u) * 0.35 + u * 0.65

    def eval_combined_pen(t):
        x0, y0, _, _, _ = sweep_pts[0]
        if t < t_sk_start:
            u = g.smoothstep(t / max(t_sk_start - 0.03, 1e-6))
            lift = 1.0 - u
            op = g.smoothstep(min(1.0, t / 0.14))
            return (x0 + 22 * lift, y0 - 28 * lift, 11 * lift, 1 + 0.09 * lift, 1 + 0.09 * lift, op, lift, 0.35 * (1 - lift), 3.0 * (1 - lift), 0.7 * (1 - lift))
        if t <= t_sk_end:
            f = sweep_frac_at(t)
            x, y, tx, ty = point_at_frac(sweep_pts, sweep_len, f)
            rot = max(-15.0, min(15.0, tx * 8.0 - ty * 8.0))
            press = 0.40 + 0.50 * max(0.0, ty)
            return (x, y, rot, 1 + 0.035 * press, 1 - 0.04 * press, 1.0, 0.0, press, 4.2 * press, 0.85)
        sig_s0 = sig_strokes[0]["start"]
        sx0 = sig_tx + sig_s0[0] * sig_scale
        sy0 = sig_ty + sig_s0[1] * sig_scale
        if t < t_sig_base:
            u = min(1.0, (t - t_sk_end) / max(t_sig_base - 0.03 - t_sk_end, 1e-6))
            su = g.smoothstep(u)
            lift = math.sin(math.pi * u)
            ex, ey = sweep_pts[-1][0], sweep_pts[-1][1]
            return (ex + (sx0 - ex) * su, ey + (sy0 - ey) * su - 38.0 * lift, -12.0 * lift, 1.0 + 0.12 * lift, 1.0 + 0.12 * lift, 1.0, lift, 0.0, 0.0, 0.0)
        if t <= t_pen_exit:
            sig_local_t = 0.26 + (t - t_sig_base) / sig_time_scale
            px, py, rot, scx, scy, op, lift, press, tine, gl, dip = g.eval_pen_pose(sig_local_t, sig_strokes)
            return (sig_tx + px * sig_scale, sig_ty + (py + dip) * sig_scale, rot, scx * 0.92, scy * 0.92, op, lift, press, tine, gl)
        return (sx0 + 210, sy0 - 24, 14.0, 0.95, 0.95, 0.0, 1.0, 0.0, 0.0, 0.0)

    # Timeline sample timestamps (~55ms steps for silky smooth Blink main-thread sync)
    ts = set()
    k = 0
    while True:
        t = round(k * 0.055, 4)
        if t >= t_pen_exit:
            break
        ts.add(t)
        k += 1
    for b in (0.0, t_sk_start - 0.002, t_sk_start, t_sk_end, t_sig_base - 0.002, t_sig_base, t_sig_end, t_seal_in, t_pen_exit, total - 0.75, total - 0.14, total):
        ts.add(round(max(0.0, b), 4))
    ts_sorted = sorted(ts)

    rules = []
    p_sk0 = (t_sk_start / total) * 100.0
    p_sk1 = (t_sk_end / total) * 100.0
    p_w0 = ((t_sk_start + 0.35) / total) * 100.0
    p_w1 = ((t_sk_end + 0.72) / total) * 100.0
    p_fs = ((total - 0.75) / total) * 100.0
    p_fe = ((total - 0.14) / total) * 100.0
    p_seal0 = (t_seal_in / total) * 100.0
    p_seal1 = ((t_seal_in + 0.26) / total) * 100.0

    # 1. Organic Ink-Wash Scroll Reveal Mask Strokes (using `pathLength="100"`)
    # Primary center brushstroke tracks the fountain pen directly; upper & lower mist blooms follow softly!
    rules.append(f"""
    .{uid}-rev-main {{
      stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0;
      animation: {uid}-rm {total:.2f}s linear infinite;
    }}
    @keyframes {uid}-rm {{
      0%, {max(0.0, p_sk0 - 0.05):.3f}% {{ stroke-dashoffset: 100; opacity: 0; }}
      {p_sk0:.3f}% {{ stroke-dashoffset: 100; opacity: 1; }}
      {p_sk1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 1; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-rev-bloom {{
      stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0;
      animation: {uid}-rb {total:.2f}s ease-out infinite;
    }}
    @keyframes {uid}-rb {{
      0%, {max(0.0, p_w0 - 0.05):.3f}% {{ stroke-dashoffset: 100; opacity: 0; }}
      {p_w0:.3f}% {{ stroke-dashoffset: 100; opacity: 1; }}
      {p_w1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 1; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-hz-line {{
      stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0;
      animation: {uid}-hzl {total:.2f}s ease-out infinite;
    }}
    @keyframes {uid}-hzl {{
      0%, {max(0.0, p_sk0 - 0.05):.3f}% {{ stroke-dashoffset: 100; opacity: 0; }}
      {p_sk0:.3f}% {{ stroke-dashoffset: 100; opacity: 0.72; }}
      {p_sk1:.3f}%, {p_fs:.3f}% {{ stroke-dashoffset: 0; opacity: 0.72; }}
      {p_fe:.3f}%, 100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .{uid}-hz-area {{
      opacity: 0;
      animation: {uid}-hza {total:.2f}s ease-out infinite;
    }}
    @keyframes {uid}-hza {{
      0%, {p_w0:.3f}% {{ opacity: 0; }}
      {p_w1:.3f}%, {p_fs:.3f}% {{ opacity: 1; }}
      {p_fe:.3f}%, 100% {{ opacity: 0; }}
    }}
    .{uid}-seal {{
      opacity: 0;
      transform: scale(1.18);
      animation: {uid}-sl {total:.2f}s cubic-bezier(0.22, 1, 0.36, 1) infinite;
    }}
    @keyframes {uid}-sl {{
      0%, {p_seal0:.3f}% {{ opacity: 0; transform: scale(1.18); }}
      {p_seal1:.3f}%, {p_fs:.3f}% {{ opacity: 0.94; transform: scale(1.00); }}
      {p_fe:.3f}%, 100% {{ opacity: 0; transform: scale(0.98); }}
    }}""")

    # 2. Live Calligraphic `yeman` Signature Masks (exact 0px Blink main-thread sync!)
    for idx, st in enumerate(sig_strokes):
        dash = st["dash"]

        def make_sig_eval(st_=st):
            def _ev(t):
                if t < t_sig_base:
                    return (round(st_["dash"], 1), 0.0)
                local_t = 0.26 + (t - t_sig_base) / sig_time_scale
                off, vis = g.eval_stroke_offset(local_t, st_)
                op = 1.0 if vis else 0.0
                if t >= total - 0.75:
                    if t >= total - 0.14:
                        op, off = 0.0, st_["dash"]
                    else:
                        op *= 1.0 - g.smoothstep((t - (total - 0.75)) / 0.61)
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

    # 3. Unified Split-Tine Fountain Pen Animation (Blink main-thread locked via letter-spacing!)
    pen_kf, sh_kf, ao_kf, tl_kf, tr_kf, gl_kf = [], [], [], [], [], []
    for t in ts_sorted:
        pct = (t / total) * 100.0
        px, py, rot, sx, sy, op, lift, press, tine, gl = eval_combined_pen(t)
        sh_dx, sh_dy = 4.2 + lift * 16.0, 6.0 + lift * 22.0
        sh_sc = 0.92 + lift * 0.20 + press * 0.06
        sh_op = op * (0.42 - lift * 0.24 + press * 0.14)
        ao_op = op * (1.0 - lift) * (0.28 + press * 0.44)
        ao_sc = 0.75 + press * 0.50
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
    @keyframes {uid}-pl {{ 0%, 100% {{ opacity: 0.50; }} 50% {{ opacity: 1; }} }}
    .{uid}-mono {{
      font-family: ui-monospace, 'SFMono-Regular', Menlo, Monaco, Consolas, monospace;
      font-size: 9.8px; letter-spacing: 0.14em; fill: {muted};
    }}
    @media (prefers-reduced-motion: reduce) {{
      .{uid}-pen, .{uid}-sh, .{uid}-ao {{ display: none !important; }}
      .{uid}-rev-main, .{uid}-rev-bloom, .{uid}-hz-line, .{uid}-hz-area, .{uid}-seal, .{uid}-sm0, .{uid}-sm1, .{uid}-sm2 {{
        animation: none !important; stroke-dashoffset: 0 !important; opacity: 1 !important; transform: none !important;
      }}
    }}""")

    sig_mask_defs, sig_main_paths = [], []
    for idx, st in enumerate(sig_strokes):
        sig_mask_defs.append(f"""    <mask id="{uid}-m{idx}" maskUnits="userSpaceOnUse" x="0" y="0" width="600" height="200">
      <path class="{uid}-sm{idx}" fill="none" stroke="#ffffff" stroke-width="{st['mask_w']:.1f}" stroke-linecap="round" stroke-linejoin="round" d="{st['center_d']}" />
    </mask>""")
        sig_main_paths.append(f'      <path fill="{ink}" mask="url(#{uid}-m{idx})" d="{st["ribbon_d"]}" />')

    data_uri = f"data:image/jpeg;base64,{plate_b64}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1000 562" width="1000" height="562" role="img" aria-label="yeman — Chinese Ink and Wash Architectural Scroll ({total_contribs:,} commits)">
  <title>yeman — Chinese Ink &amp; Wash Architectural Skyline ({total_contribs:,} commits)</title>
  <defs>
    <clipPath id="{uid}-card">
      <rect x="0" y="0" width="1000" height="562" rx="16" />
    </clipPath>
    <!-- Soft Feathered Chinese Ink-Wash Brush Reveal Filter -->
    <filter id="{uid}-brush-feather" x="-10%" y="-10%" width="120%" height="120%">
      <feTurbulence type="fractalNoise" baseFrequency="0.028" numOctaves="3" seed="17" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="34" xChannelSelector="R" yChannelSelector="G" result="disp"/>
      <feGaussianBlur in="disp" stdDeviation="14" />
    </filter>
    <!-- Subtle Weathered Stone Texture on Cinnabar Seal -->
    <filter id="{uid}-seal-tex" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="5" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="0.9" />
    </filter>
    <!-- Dynamic Organic Ink-Wash Reveal Mask synced to Fountain Pen! -->
    <mask id="{uid}-scroll-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="1000" height="562">
      <rect x="0" y="0" width="1000" height="562" fill="#000000" />
      <g filter="url(#{uid}-brush-feather)">
        <path class="{uid}-rev-main" pathLength="100" d="{sweep_d}" fill="none" stroke="#ffffff" stroke-width="265" stroke-linecap="round" stroke-linejoin="round" />
        <path class="{uid}-rev-bloom" pathLength="100" d="{upper_wash_d}" fill="none" stroke="#ffffff" stroke-width="340" stroke-linecap="round" />
        <path class="{uid}-rev-bloom" pathLength="100" d="{lower_wash_d}" fill="none" stroke="#ffffff" stroke-width="340" stroke-linecap="round" />
      </g>
    </mask>
    <linearGradient id="{uid}-hz-grad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{ink}" stop-opacity="{0.14 if not is_dark else 0.22}" />
      <stop offset="100%" stop-color="{ink}" stop-opacity="0" />
    </linearGradient>
{g.pen_defs_markup(uid, dark=is_dark)}
{chr(10).join(sig_mask_defs)}
  </defs>

  <style><![CDATA[
    svg {{ shape-rendering: geometricPrecision; }}
{"".join(rules)}
  ]]></style>

  <g clip-path="url(#{uid}-card)">
    <!-- Archival Warm Xuan Paper / Moonlit Obsidian Silk Ground -->
    <rect x="0" y="0" width="1000" height="562" fill="{bg}" />

    <!-- Museum-Grade Chinese Ink-Wash Architectural Scroll (revealed live under fountain pen!) -->
    <image x="0" y="0" width="1000" height="562" preserveAspectRatio="xMidYMid slice"
           mask="url(#{uid}-scroll-mask)"
           href="{data_uri}" xlink:href="{data_uri}" />

    <!-- Delicate Archival Corner Registration Crop Marks -->
    <g stroke="{faint}" stroke-width="0.75" opacity="0.65">
      <line x1="20" y1="28" x2="32" y2="28" /><line x1="26" y1="22" x2="26" y2="34" />
      <line x1="968" y1="28" x2="980" y2="28" /><line x1="974" y1="22" x2="974" y2="34" />
      <line x1="20" y1="534" x2="32" y2="534" /><line x1="26" y1="528" x2="26" y2="540" />
      <line x1="968" y1="534" x2="980" y2="534" /><line x1="974" y1="528" x2="974" y2="540" />
    </g>

    <!-- Header Archival Colophon (Daily Auto-Synced Commit Count) -->
    <circle class="{uid}-pulse" cx="48" cy="34" r="3.1" fill="{accent}" />
    <text class="{uid}-mono" x="60" y="37.5">YEMAN · {total_contribs:,} COMMITS</text>
    <text class="{uid}-mono" x="954" y="37.5" text-anchor="end">52 WEEKS · INK &amp; WASH</text>

    <!-- Whisper-Subtle Real 52-Week Contribution Horizon Waveform (Bottom-Left) -->
    <g>
      <path class="{uid}-hz-area" d="{horizon_area_d}" fill="url(#{uid}-hz-grad)" />
      <path class="{uid}-hz-line" pathLength="100" d="{horizon_line_d}" fill="none" stroke="{ink}" stroke-width="0.90" stroke-linecap="round" stroke-linejoin="round" />
      <line x1="44" y1="516.5" x2="524" y2="516.5" stroke="{faint}" stroke-width="0.65" opacity="0.6" />
    </g>
    <text class="{uid}-mono" x="44" y="534">JAN — DEC · GITHUB.COM/YEMAN-SKER</text>

    <!-- Live Calligraphic `yeman` Fountain-Pen Signature (Bottom-Right Open Xuan Paper!) -->
    <g transform="translate({sig_tx:.1f}, {sig_ty:.1f}) scale({sig_scale:.3f})">
{chr(10).join(sig_main_paths)}
    </g>

    <!-- Authentic Chinese Cinnabar-Vermilion Carved Seal Chop (presses in right after signature!) -->
{chinese_cinnabar_seal_markup(uid, cx=918.0, cy=502.0, size=24.0)}

    <!-- Split-Tine Luxury Fountain Pen (sweeps ink scroll -> hops -> signs `yeman`!) -->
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

  <rect x="0.5" y="0.5" width="999" height="561" rx="15.5" fill="none" stroke="{border}" />
</svg>
"""


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/gh-chinese-scroll")
    plates_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else (HERE / "plates")
    json_src = sys.argv[3] if len(sys.argv) > 3 else "/tmp/yeman-contribs.json"
    out_dir.mkdir(parents=True, exist_ok=True)

    light_plate = plates_dir / "plate-light.jpg"
    dark_plate = plates_dir / "plate-dark.jpg"
    if not light_plate.exists() or not dark_plate.exists():
        raise FileNotFoundError(f"Missing plates in {plates_dir}")

    total_contribs, weeks = load_contributions(json_src if Path(json_src).exists() else None)
    light_svg = build_chinese_ink_svg(total_contribs, weeks, light_plate, theme="light", uid="cnl")
    dark_svg = build_chinese_ink_svg(total_contribs, weeks, dark_plate, theme="dark", uid="cnd")

    (out_dir / "chinese-ink-light.svg").write_text(light_svg, encoding="utf-8")
    (out_dir / "chinese-ink-dark.svg").write_text(dark_svg, encoding="utf-8")

    if str(out_dir).startswith("/tmp"):
        preview = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><style>
body {{ margin: 0; padding: 20px; background: #E6E3DC; display: flex; flex-direction: column; gap: 18px; align-items: center; }}
.box {{ width: 960px; border-radius: 16px; overflow: hidden; box-shadow: 0 18px 48px rgba(0,0,0,0.12); }}
.box svg {{ display: block; width: 100%; height: auto; }}
</style></head><body>
<div class="box">{light_svg}</div>
<div class="box">{dark_svg}</div>
</body></html>"""
        (out_dir / "preview.html").write_text(preview, encoding="utf-8")

    print(f"Built Chinese Ink Scroll SVGs: light={len(light_svg)//1024}KB, dark={len(dark_svg)//1024}KB for {total_contribs} commits -> {out_dir}")


if __name__ == "__main__":
    main()
