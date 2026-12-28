import csv
import json
import math
import re
import statistics
import struct
import subprocess
from pathlib import Path

from verify_mh370 import solve_arc_lon, t2s

ART_DIR = Path(__file__).resolve().parent.parent / "figures"
BASE = Path(__file__).resolve().parent.parent
P2 = BASE / "data" / "phase2"
SCRATCH = Path("/tmp/mh370_chart_render")
SCRATCH.mkdir(parents=True, exist_ok=True)


def render_svg_to_png(svg_code: str, out_png: Path, width: int, height: int):
    html_path = SCRATCH / (out_png.stem + ".html")
    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: #ffffff; width: {width}px; height: {height}px; overflow: hidden; font-family: 'Noto Sans CJK TC', 'DejaVu Sans', Arial, sans-serif; }}
</style>
</head>
<body>{svg_code}</body>
</html>"""
    html_path.write_text(html)
    cmd = [
        "google-chrome",
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        f"--window-size={width},{height}",
        "--force-device-scale-factor=2",
        f"--screenshot={out_png}",
        f"file://{html_path}",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Rendered {out_png.name} ({out_png.stat().st_size} bytes)")


def make_fig1():
    rows = json.loads((BASE / "results" / "posterior_summary.json").read_text())
    rows = sorted(rows, key=lambda r: r["lat_bin"], reverse=True)  # -28.0 .. -39.5
    W, H = 1400, 880
    ml, mr, mt, mb = 95, 95, 75, 65
    pw = W - ml - mr
    # Top panel: y 75..415 (H=340); Bottom panel: y 485..815 (H=330)
    def x_pos(lat):
        # -28.0 -> left, -39.5 -> right
        return ml + ((-28.0 - lat) / 11.5) * pw

    # Top panel: log10(chi2) or capped chi2 (log scale from 5 to 2000!)
    t_top, t_bot = 85, 405
    def y_chi(c):
        c_clamped = max(5.0, min(2000.0, c))
        frac = (math.log10(c_clamped) - math.log10(5.0)) / (math.log10(2000.0) - math.log10(5.0))
        return t_bot - frac * (t_bot - t_top)

    # Bottom panel: left axis gap_km2 (0..500), right axis post_prob (0..55%)
    b_top, b_bot = 485, 805
    def y_gap(g):
        return b_bot - min(1.0, g / 500.0) * (b_bot - b_top)
    def y_post(p_pct):
        return b_bot - min(1.0, p_pct / 55.0) * (b_bot - b_top)

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append(f'<text x="{W//2}" y="36" text-anchor="middle" font-size="22" font-weight="700" fill="#111827">第 7 弧線 (28°S–39.5°S) Inmarsat 殘差剖面、聲納盲區與貝氏後驗機率收斂圖</text>')
    parts.append(f'<text x="{W//2}" y="60" text-anchor="middle" font-size="13" fill="#4b5563">全 15 筆實測 BTO/BFO（Hermite 衛星插值 + 修正 AES 水平補償）結合 AusSeabed 2014–17 聲納盲區與漂流先驗</text>')

    # Shaded candidate corridors
    x_oi0, x_oi1 = x_pos(-33.8), x_pos(-34.8)
    x_pr0, x_pr1 = x_pos(-36.4), x_pos(-37.8)
    parts.append(f'<rect x="{x_oi0:.1f}" y="{t_top}" width="{x_oi1-x_oi0:.1f}" height="{b_bot-t_top}" fill="#fef3c7" opacity="0.55"/>')
    parts.append(f'<rect x="{x_pr0:.1f}" y="{t_top}" width="{x_pr1-x_pr0:.1f}" height="{b_bot-t_top}" fill="#dbeafe" opacity="0.65"/>')
    parts.append(f'<text x="{(x_oi0+x_oi1)/2:.1f}" y="{t_top+18}" text-anchor="middle" font-size="11" font-weight="700" fill="#92400e">UGIB/OI 核心帶</text>')
    parts.append(f'<text x="{(x_pr0+x_pr1)/2:.1f}" y="{t_top+18}" text-anchor="middle" font-size="11" font-weight="700" fill="#1e40af">本文收斂主區 (36.5°S–37.6°S)</text>')

    # Top panel frame & grid
    parts.append(f'<rect x="{ml}" y="{t_top}" width="{pw}" height="{t_bot-t_top}" fill="none" stroke="#cbd5e1" stroke-width="1.2"/>')
    for yv in [10, 20, 50, 100, 300, 1000]:
        yy = y_chi(yv)
        parts.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{W-mr}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-dasharray="4,4"/>')
        parts.append(f'<text x="{ml-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv}</text>')
    parts.append(f'<text x="28" y="{(t_top+t_bot)/2:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b" transform="rotate(-90 28 {(t_top+t_bot)/2:.1f})">15 點 Inmarsat χ² (對數刻度)</text>')

    # Plot 2-leg and 3-leg chi2 curves
    pts2 = [(x_pos(r["lat_bin"]), y_chi(r["chi2_2leg"])) for r in rows if r["chi2_2leg"] < 990]
    pts3 = [(x_pos(r["lat_bin"]), y_chi(r["chi2_3leg"])) for r in rows if r["chi2_3leg"] < 990]
    parts.append(f'<polyline fill="none" stroke="#64748b" stroke-width="2.2" stroke-dasharray="7,4" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts3) + '"/>')
    parts.append(f'<polyline fill="none" stroke="#0f172a" stroke-width="2.8" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts2) + '"/>')
    for x, y in pts2:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#0f172a"/>')
    for x, y in pts3:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#64748b"/>')

    # Key annotations top panel
    gx, gy = x_pos(-37.0), y_chi(9.04)
    parts.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="6" fill="#dc2626" stroke="#fff" stroke-width="1.5"/>')
    parts.append(f'<text x="{gx:.1f}" y="{gy+22:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#b91c1c">最佳 2-Leg CTT: 36.97°S (χ²=9.04)</text>')
    ox, oy = x_pos(-34.5), y_chi(41.3)
    parts.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="5" fill="#d97706"/>')
    parts.append(f'<text x="{ox-10:.1f}" y="{oy+18:.1f}" text-anchor="end" font-size="11" font-weight="700" fill="#92400e">34.5°S 最佳 3-Leg 仍達 χ²=41.3</text>')

    # Legend top panel
    lx, ly = ml + 18, t_top + 18
    parts.append(f'<rect x="{lx}" y="{ly}" width="265" height="58" rx="6" fill="#ffffff" fill-opacity="0.92" stroke="#cbd5e1"/>')
    parts.append(f'<line x1="{lx+12}" y1="{ly+20}" x2="{lx+42}" y2="{ly+20}" stroke="#0f172a" stroke-width="2.8"/>')
    parts.append(f'<text x="{lx+50}" y="{ly+24}" font-size="12" fill="#0f172a">兩段等速 CTT (最小 χ²=9.04)</text>')
    parts.append(f'<line x1="{lx+12}" y1="{ly+42}" x2="{lx+42}" y2="{ly+42}" stroke="#64748b" stroke-width="2.2" stroke-dasharray="7,4"/>')
    parts.append(f'<text x="{lx+50}" y="{ly+46}" font-size="12" fill="#475569">三段可變速/轉折 CTT</text>')

    # Bottom panel frame & grid
    parts.append(f'<rect x="{ml}" y="{b_top}" width="{pw}" height="{b_bot-b_top}" fill="none" stroke="#cbd5e1" stroke-width="1.2"/>')
    for g_val in [0, 100, 200, 300, 400, 500]:
        yy = y_gap(g_val)
        parts.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{W-mr}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-dasharray="4,4"/>')
        parts.append(f'<text x="{ml-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#0284c7">{g_val}</text>')
    for p_val in [0, 10, 20, 30, 40, 50]:
        yy = y_post(p_val)
        parts.append(f'<text x="{W-mr+10}" y="{yy+4:.1f}" text-anchor="start" font-size="11" font-weight="700" fill="#dc2626">{p_val}%</text>')
    parts.append(f'<text x="28" y="{(b_top+b_bot)/2:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#0284c7" transform="rotate(-90 28 {(b_top+b_bot)/2:.1f})">AusSeabed 未掃描盲區面積 (km² / 0.5°)</text>')
    parts.append(f'<text x="{W-25}" y="{(b_top+b_bot)/2:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#dc2626" transform="rotate(90 {W-25} {(b_top+b_bot)/2:.1f})">綜合貝氏後驗機率 (%)</text>')

    # Gap bars + Posterior curve
    bar_w = (pw / 23.0) * 0.62
    post_pts = []
    for r in rows:
        xx = x_pos(r["lat_bin"])
        gy_top = y_gap(r["gap_km2"])
        parts.append(f'<rect x="{xx-bar_w/2:.1f}" y="{gy_top:.1f}" width="{bar_w:.1f}" height="{b_bot-gy_top:.1f}" fill="#38bdf8" fill-opacity="0.6" stroke="#0284c7" stroke-width="0.8"/>')
        post_pts.append((xx, y_post(r["post_prob"] * 100.0)))
    parts.append(f'<polyline fill="none" stroke="#dc2626" stroke-width="3.2" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in post_pts) + '"/>')
    for r, (x, y) in zip(rows, post_pts):
        if r["post_prob"] * 100.0 > 1.0:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#dc2626" stroke="#fff" stroke-width="1"/>')

    # Label peaks
    px_375, py_375 = x_pos(-37.5), y_post(47.01)
    parts.append(f'<text x="{px_375-10:.1f}" y="{py_375-10:.1f}" text-anchor="end" font-size="12" font-weight="700" fill="#b91c1c">後驗主峰 37.5°S: 47.0% (盲區 137.5 km²)</text>')
    px_365, py_365 = x_pos(-36.5), y_post(27.74)
    parts.append(f'<text x="{px_365-10:.1f}" y="{py_365-10:.1f}" text-anchor="end" font-size="12" font-weight="700" fill="#b91c1c">次峰 36.5°S: 27.7% (盲區 182.1 km²)</text>')
    parts.append(f'<text x="{x_pos(-34.5):.1f}" y="{y_gap(444.3)-8:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#0369a1">34.5°S 盲區 444.3 km²</text>')

    # X-axis ticks
    for lat in [-28, -29, -30, -31, -32, -33, -34, -35, -36, -37, -38, -39]:
        xx = x_pos(lat)
        parts.append(f'<line x1="{xx:.1f}" y1="{b_bot}" x2="{xx:.1f}" y2="{b_bot+6}" stroke="#475569"/>')
        parts.append(f'<text x="{xx:.1f}" y="{b_bot+22}" text-anchor="middle" font-size="12" fill="#1e293b">{abs(lat)}°S</text>')
    parts.append(f'<text x="{W//2}" y="{H-14}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b">第 7 弧線南緯 (Degrees South)</text>')
    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), ART_DIR / "fig1_inmarsat_posterior_7th_arc.png", W, H)


def make_fig2():
    W, H = 1500, 860
    s7 = t2s("00:19:29.416")
    arc_pts_full = []
    for i in range(95):
        la = 8.0 - i * 0.5
        lo = solve_arc_lon(s7, 18400.0, la, 11.0, 65.0, 125.0)
        if lo is not None:
            arc_pts_full.append((la, lo))

    gaps = []
    with open(BASE / "data/external/layer4/gaps_in_2014_17_coverage.csv", newline="") as f:
        for r in csv.DictReader(f):
            gaps.append((float(r["lat"]), float(r["lon"]), float(r["area_km2"]), float(r["dist_from_arc_km (+SE / -NW)"])))

    drifters = {}
    for fn in sorted(P2.glob("gdp_*.csv")):
        pts = [ln.split(",") for ln in fn.read_text().splitlines() if ln.strip()]
        if pts:
            drifters[fn.stem[4:]] = [(float(x[1]), float(x[2])) for x in pts[::4]]

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append('<defs><clipPath id="leftClip"><rect x="70" y="65" width="650" height="740"/></clipPath><clipPath id="rightClip"><rect x="770" y="65" width="680" height="740"/></clipPath></defs>')
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append(f'<text x="{W//2}" y="34" text-anchor="middle" font-size="22" font-weight="700" fill="#0f172a">MH370 第 7 弧線、AusSeabed 聲納盲區、NOAA 實體漂流浮標與各家位置假說對照圖</text>')

    lx0, ly0, lw, lh = 70, 65, 650, 740
    def lxy(la, lo):
        x = lx0 + ((lo - 65.0) / 51.0) * lw
        y = ly0 + ((10.0 - la) / 52.0) * lh
        return x, y

    parts.append(f'<rect x="{lx0}" y="{ly0}" width="{lw}" height="{lh}" fill="#f0f9ff" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(f'<text x="{lx0+lw/2}" y="{ly0+24}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">全印度洋幾何約束與實測漂流浮標 (65°E–116°E)</text>')
    for lo in range(70, 116, 10):
        x, _ = lxy(0, lo)
        parts.append(f'<line x1="{x:.1f}" y1="{ly0}" x2="{x:.1f}" y2="{ly0+lh}" stroke="#cbd5e1" stroke-dasharray="3,4"/>')
        parts.append(f'<text x="{x:.1f}" y="{ly0+lh+18}" text-anchor="middle" font-size="11" fill="#475569">{lo}°E</text>')
    for la in range(-40, 11, 10):
        _, y = lxy(la, 70)
        parts.append(f'<line x1="{lx0}" y1="{y:.1f}" x2="{lx0+lw}" y2="{y:.1f}" stroke="#cbd5e1" stroke-dasharray="3,4"/>')
        lbl_la = f"{abs(la)}°S" if la < 0 else (f"{la}°N" if la > 0 else "0°")
        parts.append(f'<text x="{lx0-8}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{lbl_la}</text>')

    parts.append('<g clip-path="url(#leftClip)">')
    for bid, pts in drifters.items():
        col = "#059669" if bid == "300234060756420" else "#94a3b8"
        sw = "2.5" if bid == "300234060756420" else "1.1"
        op = "0.9" if bid == "300234060756420" else "0.55"
        poly = " ".join(f"{lxy(la, lo)[0]:.1f},{lxy(la, lo)[1]:.1f}" for la, lo in pts if 65 <= lo <= 116 and -42 <= la <= 10)
        if poly:
            parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="{sw}" opacity="{op}" points="{poly}"/>')

    arc_poly = " ".join(f"{lxy(la, lo)[0]:.1f},{lxy(la, lo)[1]:.1f}" for la, lo in arc_pts_full if 65 <= lo <= 116)
    parts.append(f'<polyline fill="none" stroke="#dc2626" stroke-width="2.6" points="{arc_poly}"/>')

    for name, la, lo, col, dx, dy in [
        ("Iannello 18:22 雷達 (6.58N,96.33E)", 6.583, 96.329, "#7c3aed", -6, -10),
        ("CSL 光點 (5.35N,94.21E)", 5.354, 94.212, "#db2777", -8, 14),
        ("Java 假說 (8.36S,107.92E)", -8.36, 107.92, "#64748b", -8, -8),
        ("Godfrey WSPR (29.13S,99.93E)", -29.128, 99.934, "#64748b", 8, -4),
        ("PL Hole (33.0S,100.3E)", -33.0, 100.3, "#64748b", 8, -10),
        ("UGIB/OI (34.23S,93.78E)", -34.23, 93.78, "#d97706", 8, 2),
        ("本文主區 (37.48S,90.12E)", -37.48, 90.12, "#1d4ed8", 8, 16),
        ("CTBTO H01W (34.89S,114.14E)", -34.89, 114.14, "#0f766e", -8, 18),
        ("浮標 300234060756420 (唯一西渡)", -26.9, 69.1, "#059669", 6, -8),
    ]:
        px, py = lxy(la, lo)
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{col}" stroke="#fff" stroke-width="1.2"/>')
        parts.append(f'<text x="{px+dx:.1f}" y="{py+dy:.1f}" font-size="10.5" font-weight="700" fill="{col}" text-anchor="{"end" if dx<0 else "start"}">{name}</text>')

    zx0, zy0 = lxy(-32.2, 87.0)
    zx1, zy1 = lxy(-39.0, 96.8)
    parts.append(f'<rect x="{zx0:.1f}" y="{zy0:.1f}" width="{zx1-zx0:.1f}" height="{zy1-zy0:.1f}" fill="none" stroke="#1d4ed8" stroke-width="2" stroke-dasharray="5,3"/>')
    parts.append('</g>')

    rx0, ry0, rw, rh = 770, 65, 680, 740
    def rxy(la, lo):
        x = rx0 + ((lo - 87.0) / 9.8) * rw
        y = ry0 + ((-32.2 - la) / 6.8) * rh
        return x, y

    parts.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(f'<text x="{rx0+rw/2}" y="{ry0+24}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">第 7 弧線核心放大圖：2014–17 聲納盲區與最佳收斂座標 (32.2°S–39°S)</text>')
    for lo in range(88, 97, 2):
        x, _ = rxy(-35, lo)
        parts.append(f'<line x1="{x:.1f}" y1="{ry0}" x2="{x:.1f}" y2="{ry0+rh}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{x:.1f}" y="{ry0+rh+18}" text-anchor="middle" font-size="11" fill="#475569">{lo}°E</text>')
    for la in [-33, -34, -35, -36, -37, -38]:
        _, y = rxy(la, 90)
        parts.append(f'<line x1="{rx0}" y1="{y:.1f}" x2="{rx0+rw}" y2="{y:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{rx0-8}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{abs(la)}°S</text>')

    parts.append('<g clip-path="url(#rightClip)">')
    arc_z = [(la, lo) for la, lo in arc_pts_full if -39.2 <= la <= -32.0]
    poly_band_e = [rxy(la, lo + 0.48) for la, lo in arc_z]
    poly_band_w = [rxy(la, lo - 0.48) for la, lo in reversed(arc_z)]
    band_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in poly_band_e + poly_band_w)
    parts.append(f'<polygon points="{band_pts}" fill="#fee2e2" opacity="0.45"/>')
    parts.append(f'<polyline fill="none" stroke="#dc2626" stroke-width="3" points="' + " ".join(f"{rxy(la,lo)[0]:.1f},{rxy(la,lo)[1]:.1f}" for la, lo in arc_z) + '"/>')

    for la, lo, area, off in gaps:
        if -39.0 <= la <= -32.2 and 87.0 <= lo <= 96.8:
            gx, gy = rxy(la, lo)
            rad = max(2.8, math.sqrt(area) * 1.45)
            col = "#0284c7" if area < 50 else "#1d4ed8"
            parts.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{rad:.1f}" fill="{col}" fill-opacity="0.35" stroke="{col}" stroke-width="1.2"/>')

    highlights = [
        ("Gap #1 (365.5 km²)", -34.59, 92.986, "#0369a1", -12, -16),
        ("Iannello 陡坡盲區 (34.53S, 93.84E)", -34.53, 93.84, "#d97706", 10, 14),
        ("UGIB / OI 中心 (34.23S, 93.78E)", -34.23, 93.78, "#b45309", 10, -10),
        ("CSIRO 2017 (35.60S, 92.80E)", -35.60, 92.80, "#64748b", 10, 4),
        ("Gap #3 (140.7 km², +57.6km)", -36.666, 91.566, "#1e40af", 12, -8),
        ("無約束 CTT 最佳 (36.97S, 90.12E, χ²=9.04)", -36.970, 90.124, "#dc2626", 12, -10),
        ("本文收斂主區 Gap #4 (99.6 km², 37.48S, 90.12E)", -37.481, 90.118, "#1d4ed8", 14, 6),
        ("CSL 通過點 (37.59S, 89.38E, χ²=14.52)", -37.594, 89.376, "#db2777", 12, 18),
    ]
    for lbl, la, lo, col, dx, dy in highlights:
        px, py = rxy(la, lo)
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<text x="{px+dx:.1f}" y="{py+dy:.1f}" font-size="11" font-weight="700" fill="{col}" text-anchor="{"end" if dx<0 else "start"}">{lbl}</text>')

    parts.append(f'<rect x="{rx0+14}" y="{ry0+rh-98}" width="320" height="84" rx="6" fill="#ffffff" fill-opacity="0.93" stroke="#cbd5e1"/>')
    parts.append(f'<line x1="{rx0+26}" y1="{ry0+rh-78}" x2="{rx0+56}" y2="{ry0+rh-78}" stroke="#dc2626" stroke-width="3"/>')
    parts.append(f'<text x="{rx0+64}" y="{ry0+rh-74}" font-size="11.5" fill="#1e293b">第 7 弧線 (00:19:29Z FL360) 及 ±25 NM 帶</text>')
    parts.append(f'<circle cx="{rx0+41}" cy="{ry0+rh-52}" r="7" fill="#1d4ed8" fill-opacity="0.35" stroke="#1d4ed8"/>')
    parts.append(f'<text x="{rx0+64}" y="{ry0+rh-48}" font-size="11.5" fill="#1e293b">AusSeabed 2014–17 聲納未掃描區 (圓面積∝面積)</text>')
    parts.append(f'<circle cx="{rx0+41}" cy="{ry0+rh-28}" r="5" fill="#059669"/>')
    parts.append(f'<text x="{rx0+64}" y="{ry0+rh-24}" font-size="11.5" fill="#1e293b">左圖綠線：實際西渡印度洋的 NOAA 實體浮標</text>')
    parts.append('</g>')

    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), ART_DIR / "fig2_corridor_map_and_gaps.png", W, H)


def make_fig3():
    W, H = 1420, 680
    d0 = json.loads((BASE / "data/external/viirs/light-0.json").read_text())
    vals0 = d0["values"]

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append(f'<text x="{W//2}" y="34" text-anchor="middle" font-size="21" font-weight="700" fill="#0f172a">2026 年 12 月 VIIRS DNB 光點原始像素輻射與 00:19 UTC 急墜 BFO 物理反演</text>')

    gx0, gy0, cell = 75, 85, 17
    parts.append(f'<text x="{gx0+263}" y="68" text-anchor="middle" font-size="14" font-weight="700" fill="#1e293b">Suomi NPP VIIRS DNB CSL 31×31 像素矩陣 (18:55:37Z)</text>')
    vmin, vmax = 0.05, 0.95
    for r in range(31):
        for c in range(31):
            v = vals0[r * 31 + c]
            t = 0.0 if v is None else max(0.0, min(1.0, (v - vmin) / (vmax - vmin)))
            rr = int(15 + 240 * (t ** 0.7))
            gg = int(20 + 210 * (max(0.0, t - 0.35) / 0.65) ** 1.1)
            bb = int(60 + 140 * math.sin(math.pi * t) * (1 - t * 0.6))
            parts.append(f'<rect x="{gx0+c*cell}" y="{gy0+r*cell}" width="{cell}" height="{cell}" fill="rgb({rr},{gg},{bb})"/>')
    cx, cy = gx0 + 15.5 * cell, gy0 + 15.5 * cell
    px_end, py_end = cx + 11.8 * cell, cy + 2.1 * cell
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="12" fill="none" stroke="#38bdf8" stroke-width="2"/>')
    parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{px_end:.1f}" y2="{py_end:.1f}" stroke="#22c55e" stroke-width="3"/>')
    parts.append(f'<circle cx="{px_end:.1f}" cy="{py_end:.1f}" r="6" fill="#22c55e" stroke="#fff" stroke-width="1.5"/>')
    parts.append(f'<text x="{cx:.1f}" y="{cy-16:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#e0f2fe">海面峰值 0.934 (11.98σ) | QF 3 blurry</text>')
    parts.append(f'<text x="{px_end-6:.1f}" y="{py_end+22:.1f}" text-anchor="end" font-size="11.5" font-weight="700" fill="#bbf7d0">FL380 視差 +8.86 km (5.357°N, 94.208°E)</text>')
    parts.append(f'<rect x="{gx0}" y="{gy0+538}" width="{31*cell}" height="50" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>')
    parts.append(f'<text x="{gx0+12}" y="{gy0+558}" font-size="11.5" fill="#0f172a">• Aqua MODIS 19:10Z 亮溫 297.6 K (晴空海面)；Second Light (73 km 外)：峰值 0.902 (11.82σ, QF 3)</text>')
    parts.append(f'<text x="{gx0+12}" y="{gy0+577}" font-size="11.5" fill="#475569">• 182 晚歷史重播：33 晚皆出現合格亮點（晴夜重現率 19/112 = 17.0%）</text>')

    rx0, ry0, rw, rh = 720, 85, 630, 505
    parts.append(f'<text x="{rx0+rw/2}" y="68" text-anchor="middle" font-size="14" font-weight="700" fill="#1e293b">修正 AES 垂直速度補償後之 00:19 UTC 墜海加速反演</text>')
    parts.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    def vx(vs): return rx0 + (abs(vs) / 18000.0) * rw
    def vy(hz): return ry0 + ((280.0 - hz) / 320.0) * rh

    for hz in [-20, 0, 50, 100, 150, 200, 250]:
        yy = vy(hz)
        parts.append(f'<line x1="{rx0}" y1="{yy:.1f}" x2="{rx0+rw}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-dasharray="4,4"/>')
        parts.append(f'<text x="{rx0-8}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{hz} Hz</text>')
    for vs in [0, -3000, -6000, -9000, -12000, -15000, -18000]:
        xx = vx(vs)
        parts.append(f'<line x1="{xx:.1f}" y1="{ry0}" x2="{xx:.1f}" y2="{ry0+rh}" stroke="#e2e8f0" stroke-dasharray="4,4"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ry0+rh+18}" text-anchor="middle" font-size="11" fill="#475569">{vs}</text>')

    l_37 = f"{vx(0):.1f},{vy(259.1):.1f} {vx(-17000):.1f},{vy(259.1 - 17.51*17):.1f}"
    l_34 = f"{vx(0):.1f},{vy(254.9):.1f} {vx(-17000):.1f},{vy(254.9 - 17.52*17):.1f}"
    parts.append(f'<polyline fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="6,4" points="{l_34}"/>')
    parts.append(f'<polyline fill="none" stroke="#1d4ed8" stroke-width="3" points="{l_37}"/>')

    pts_obs = [
        ("00:11:00Z 平飛 (252 Hz)", 0, 252, "#059669", 18, -8),
        ("00:19:29Z R600 (182 Hz => -4,402 fpm)", -4402, 182, "#d97706", 14, -10),
        ("00:19:37Z R1200 (-2 Hz => -14,913 fpm)", -14913, -2, "#dc2626", -14, 18),
    ]
    for lbl, vs, hz, col, dx, dy in pts_obs:
        px, py = vx(vs), vy(hz)
        parts.append(f'<line x1="{rx0}" y1="{py:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="{col}" stroke-width="1" stroke-dasharray="3,3"/>')
        parts.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{px:.1f}" y2="{ry0+rh}" stroke="{col}" stroke-width="1" stroke-dasharray="3,3"/>')
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<text x="{px+dx:.1f}" y="{py+dy:.1f}" font-size="12" font-weight="700" fill="{col}" text-anchor="{"end" if dx<0 else "start"}">{lbl}</text>')

    parts.append(f'<rect x="{rx0+rw-245}" y="{ry0+16}" width="228" height="54" rx="5" fill="#ffffff" fill-opacity="0.92" stroke="#cbd5e1"/>')
    parts.append(f'<line x1="{rx0+rw-232}" y1="{ry0+34}" x2="{rx0+rw-202}" y2="{ry0+34}" stroke="#1d4ed8" stroke-width="3"/>')
    parts.append(f'<text x="{rx0+rw-194}" y="{ry0+38}" font-size="11" fill="#1e293b">37.4°S 模型 (17.51 Hz/1000fpm)</text>')
    parts.append(f'<line x1="{rx0+rw-232}" y1="{ry0+54}" x2="{rx0+rw-202}" y2="{ry0+54}" stroke="#d97706" stroke-width="2" stroke-dasharray="6,4"/>')
    parts.append(f'<text x="{rx0+rw-194}" y="{ry0+58}" font-size="11" fill="#92400e">34.2°S 模型 (17.52 Hz/1000fpm)</text>')

    parts.append(f'<text x="{rx0+rw/2}" y="{H-38}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1e293b">垂直下降率 (fpm) — 8 秒內俯衝加速 ≈ -1,310 fpm/s (-0.68 g)</text>')
    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), ART_DIR / "fig3_viirs_and_descent_physics.png", W, H)


def make_fig4():
    W, H = 1440, 860
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append(f'<text x="{W//2}" y="34" text-anchor="middle" font-size="21" font-weight="700" fill="#0f172a">第二階段：四大獨立外部觀測網（2014 年 3 月 7–8 日原始實測）交叉檢核結果</text>')

    def panel_box(x, y, w, h, title):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.3"/>')
        parts.append(f'<text x="{x+w/2}" y="{y+26}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">{title}</text>')

    ax, ay, aw, ah = 45, 58, 660, 365
    panel_box(ax, ay, aw, ah, "(A) IGRA2 實測高空風速 (200 hPa) 與四種自動駕駛導航 χ²")
    st_winds = [("檳城 00Z", 29), ("科科斯 00Z", 19), ("伯斯 00Z", 83), ("阿爾巴尼 00Z", 85)]
    for i, (nm, kt) in enumerate(st_winds):
        bx = ax + 35 + i * 70
        bh = (kt / 100.0) * 210
        by = ay + 295 - bh
        col = "#38bdf8" if kt < 40 else "#0284c7"
        parts.append(f'<rect x="{bx}" y="{by:.1f}" width="44" height="{bh:.1f}" fill="{col}" rx="3"/>')
        parts.append(f'<text x="{bx+22}" y="{by-6:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">{kt} kt</text>')
        parts.append(f'<text x="{bx+22}" y="{ay+313}" text-anchor="middle" font-size="10.5" fill="#334155">{nm}</text>')
    modes = [("CTT\n等真航跡", 30.77, "#16a34a"), ("CTH\n等真航向", 130.44, "#eab308"), ("CMT\n等磁航跡", 199.42, "#f97316"), ("CMH\n等磁航向", 828.16, "#dc2626")]
    for i, (nm, c2, col) in enumerate(modes):
        bx = ax + 355 + i * 70
        bh = (math.log10(c2) / math.log10(1000)) * 210
        by = ay + 295 - bh
        parts.append(f'<rect x="{bx}" y="{by:.1f}" width="44" height="{bh:.1f}" fill="{col}" rx="3"/>')
        parts.append(f'<text x="{bx+22}" y="{by-6:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#1e293b">χ²={c2:.1f}</text>')
        parts.append(f'<text x="{bx+22}" y="{ay+313}" text-anchor="middle" font-size="10.5" fill="#334155">{nm.splitlines()[0]}</text>')
        parts.append(f'<text x="{bx+22}" y="{ay+328}" text-anchor="middle" font-size="10" fill="#64748b">{nm.splitlines()[1]}</text>')
    parts.append(f'<text x="{ax+aw/2}" y="{ay+352}" text-anchor="middle" font-size="11" fill="#475569">僅 CTT（等真航跡）通過真實 85 kt 西風噴流檢驗；磁航向／真航向均嚴重偏離 Inmarsat 觀測</text>')

    bx, by, bw, bh = 735, 58, 660, 365
    panel_box(bx, by, bw, bh, "(B) 澳洲 IMOS 伯斯峽谷 (PAPCA/3376) 與斯科特礁原始 6 kHz 水聲監測排程")
    tx0, tw = bx + 65, 560
    def tx(min_after_0030): return tx0 + (min_after_0030 / 55.0) * tw
    sx0, sx1 = tx(10.5), tx(18.5)
    parts.append(f'<rect x="{sx0:.1f}" y="{by+55}" width="{sx1-sx0:.1f}" height="235" fill="#fee2e2" opacity="0.8"/>')
    parts.append(f'<text x="{(sx0+sx1)/2:.1f}" y="{by+72}" text-anchor="middle" font-size="11" font-weight="700" fill="#b91c1c">32–39°S 理論 SOFAR 到達窗</text>')
    for m0, m1, pk in [(5, 10, "2.1x"), (20, 25, "1.8x"), (35, 40, "1.5x")]:
        parts.append(f'<rect x="{tx(m0):.1f}" y="{by+105}" width="{tx(m1)-tx(m0):.1f}" height="52" fill="#2563eb" rx="4"/>')
        parts.append(f'<text x="{(tx(m0)+tx(m1))/2:.1f}" y="{by+135}" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">{pk}</text>')
    for m0, m1 in [(10, 20), (25, 35), (40, 50)]:
        parts.append(f'<rect x="{tx(m0):.1f}" y="{by+105}" width="{tx(m1)-tx(m0):.1f}" height="52" fill="#e2e8f0" stroke="#94a3b8" stroke-dasharray="4,3" rx="4"/>')
        parts.append(f'<text x="{(tx(m0)+tx(m1))/2:.1f}" y="{by+135}" text-anchor="middle" font-size="10.5" fill="#64748b">休眠空白 (無錄音)</text>')
    parts.append(f'<text x="{bx+16}" y="{by+135}" font-size="11" font-weight="700" fill="#1e40af">伯斯</text>')

    for m0, m1, pk in [(15, 20, "10.2x"), (30, 35, "14.2x"), (45, 50, "9.5x")]:
        parts.append(f'<rect x="{tx(m0):.1f}" y="{by+195}" width="{tx(m1)-tx(m0):.1f}" height="52" fill="#ea580c" rx="4"/>')
        parts.append(f'<text x="{(tx(m0)+tx(m1))/2:.1f}" y="{by+219}" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">{pk}</text>')
        parts.append(f'<text x="{(tx(m0)+tx(m1))/2:.1f}" y="{by+235}" text-anchor="middle" font-size="9.5" fill="#ffedd5">寬頻脈衝</text>')
    parts.append(f'<text x="{bx+16}" y="{by+225}" font-size="11" font-weight="700" fill="#9a3412">斯科特</text>')

    for m in range(0, 56, 5):
        mm = 30 + m
        hh_s = f"00:{mm:02d}" if mm < 60 else f"01:{mm-60:02d}"
        parts.append(f'<text x="{tx(m):.1f}" y="{by+308}" text-anchor="middle" font-size="10.5" fill="#475569">{hh_s}Z</text>')
    parts.append(f'<text x="{bx+bw/2}" y="{by+345}" text-anchor="middle" font-size="11" fill="#475569">揭露：伯斯峽谷公開主站 00:40–00:50Z 與 01:10–01:20Z 均為 10 分鐘休眠空白</text>')

    cx, cy, cw, ch = 45, 450, 660, 365
    panel_box(cx, cy, cw, ch, "(C) IRIS >2 Hz 高通濾波地震／T 相檢驗：MY.KUM 實測驗證 vs 印度洋島嶼站")
    iris_bars = [
        ("MY.KUM 居林\n18:57Z (M2.7 蘇門答臘)", 16.3, "#dc2626"),
        ("II.COCO 科科斯\n00:24Z (無持續 T 相)", 3.5, "#64748b"),
        ("II.COCO 科科斯\n00:52Z (背景微震)", 3.1, "#64748b"),
        ("AU.XMIS 聖誕島\n00:45–54Z (背景微震)", 3.4, "#64748b"),
        ("G.PAF 凱爾蓋朗\n00:15–01:05Z", 1.6, "#94a3b8"),
    ]
    for i, (lbl, val, col) in enumerate(iris_bars):
        ry = cy + 68 + i * 54
        bw_i = (val / 18.0) * 340
        parts.append(f'<text x="{cx+20}" y="{ry+14}" font-size="11" font-weight="700" fill="#1e293b">{lbl.splitlines()[0]}</text>')
        parts.append(f'<text x="{cx+20}" y="{ry+28}" font-size="10" fill="#64748b">{lbl.splitlines()[1]}</text>')
        parts.append(f'<rect x="{cx+225}" y="{ry+4}" width="{bw_i:.1f}" height="24" fill="{col}" rx="4"/>')
        parts.append(f'<text x="{cx+233+bw_i:.1f}" y="{ry+21}" font-size="11.5" font-weight="700" fill="{col}">{val:.1f}x 中位背景</text>')
    parts.append(f'<text x="{cx+cw/2}" y="{cy+350}" text-anchor="middle" font-size="11" fill="#475569">測站確具偵測遠海 M2.7 能力，但 00:20–01:00Z 印度洋島嶼站皆未出現顯著 T 相封包</text>')

    dx, dy, dw, dh = 735, 450, 660, 365
    panel_box(dx, dy, dw, dh, "(D) 全球 WSPR 實測邊界審計 與 NOAA 實體漂流浮標實況")
    cards = [
        ("WSPR 00:00–00:40Z 全球 6,393 筆實測點", "距 Godfrey (29.13°S, 99.93°E) 500 km 內鏈路數：0 條", "14 MHz 費涅爾面積 5.01×10⁷ m² vs B777 截面積 300 m²（比值 5.99×10⁻⁶）；", "所謂長路徑命中僅係歐洲 136 kHz 本地短距地波之反極幾何延伸。", "#fef2f2", "#dc2626"),
        ("NOAA GDP 2014 年實測進入 7 弧帶浮標 (n=7)", "6 枚受困／東移於副熱帶渦旋 (83°E–106°E)；僅 1 枚西渡抵達西印度洋", "唯一西渡浮標 #300234060756420 經 33.75°S 耗時 ~22 個月抵 26°S, 65.5°E，", "實體印證留尼旺漂流時程與多數碎片長期滯留海盆的動力機制。", "#ecfdf5", "#059669"),
        ("Aqua MODIS 19:10Z Band 31 紅外雲頂亮溫", "CSL 現場亮溫 297.3–298.5 K（24–25°C 晴空溫暖海面）", "證明蘇門答臘西北外海當時完全無對流雲遮蔽，", "一般海面漁船／魷釣船與高空目標皆具備直視衛星的暢通視野。", "#eff6ff", "#1d4ed8"),
    ]
    for i, (t1, t2, l1, l2, bg, bd) in enumerate(cards):
        cy_i = dy + 52 + i * 98
        parts.append(f'<rect x="{dx+22}" y="{cy_i}" width="{dw-44}" height="86" rx="6" fill="{bg}" stroke="{bd}" stroke-width="1.2"/>')
        parts.append(f'<text x="{dx+34}" y="{cy_i+21}" font-size="12" font-weight="700" fill="{bd}">{t1}</text>')
        parts.append(f'<text x="{dx+34}" y="{cy_i+41}" font-size="12.5" font-weight="700" fill="#0f172a">{t2}</text>')
        parts.append(f'<text x="{dx+34}" y="{cy_i+60}" font-size="10.8" fill="#334155">{l1}</text>')
        parts.append(f'<text x="{dx+34}" y="{cy_i+76}" font-size="10.8" fill="#334155">{l2}</text>')

    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), ART_DIR / "fig4_phase2_multisensor_audit.png", W, H)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
