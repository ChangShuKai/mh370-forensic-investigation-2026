#!/usr/bin/env python3
"""
Render Phase 4 publication-grade PNG figures into the Artifact Directory:
- fig8_bathy_slope_and_sss_coverage.png
- fig9_nondetection_mechanisms_and_targets.png
"""
import base64
import io
import json
import math
import os
import subprocess
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART_DIR = os.path.join(BASE_DIR, "figures")
SCRATCH_DIR = "/tmp/mh370_chart_render"
os.makedirs(SCRATCH_DIR, exist_ok=True)


def render_svg_to_png(svg_str, png_name, w=1400, h=760):
    html_path = os.path.join(SCRATCH_DIR, png_name.replace(".png", ".html"))
    png_path = os.path.join(ART_DIR, png_name)
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:0; background:#ffffff; font-family: -apple-system, BlinkMacSystemFont, "Noto Sans TC", "Segoe UI", Roboto, sans-serif; }}
</style></head><body>{svg_str}</body></html>"""
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    cmd = [
        "/usr/bin/google-chrome", "--headless", "--disable-gpu", "--no-sandbox",
        f"--window-size={w},{h}", "--force-device-scale-factor=2",
        f"--screenshot={png_path}", f"file://{html_path}"
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Rendered {png_path}")


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def slope_color(slope, is_sss):
    # Subtle bright seafloor palette; darker/indigo-tinted when unscanned
    if slope < 3.0:
        r, g, b = 226, 232, 240
    elif slope < 7.0:
        r, g, b = 186, 210, 232
    elif slope < 10.0:
        r, g, b = 253, 224, 130
    elif slope < 15.0:
        r, g, b = 249, 158, 56
    elif slope < 20.0:
        r, g, b = 229, 72, 42
    else:
        r, g, b = 153, 27, 27

    if not is_sss:
        # Unscanned corridor/gaps: cool slate-navy shadow mask so unscanned zones jump out
        r = int(r * 0.42 + 18)
        g = int(g * 0.48 + 34)
        b = int(b * 0.65 + 78)
    return (r, g, b)


def make_fig8():
    res = json.load(open(os.path.join(BASE_DIR, "results", "phase4_results.json")))
    mpts = json.load(open(os.path.join(BASE_DIR, "results", "phase4_map_grid.json")))["pts"]
    arc_pts = json.load(open(os.path.join(BASE_DIR, "data/external/layer4/arc7_points.json")))["10.668"]
    dhj_parts = json.load(open(os.path.join(BASE_DIR, "data/phase4/dhj_coverage.geojson")))["features"][0]["geometry"]["coordinates"]

    W, H = 1400, 760
    # Panel A map box
    mx, my, mw, mh = 68, 86, 700, 608
    lon_min, lon_max = 87.4, 93.4
    lat_min, lat_max = -38.1, -35.5

    def to_px(lon, lat):
        x = mx + (lon - lon_min) / (lon_max - lon_min) * mw
        y = my + (lat_max - lat) / (lat_max - lat_min) * mh
        return x, y

    # Render seafloor slope + SSS coverage raster via PIL at map dimensions
    img = Image.new("RGB", (mw, mh), (248, 250, 252))
    draw = ImageDraw.Draw(img)
    for pt in mpts:
        lon, lat, depth, slope, is_sss, is_dhj = pt
        if not (lon_min <= lon <= lon_max and lat_min <= lat <= lat_max):
            continue
        px = (lon - lon_min) / (lon_max - lon_min) * mw
        py = (lat_max - lat) / (lat_max - lat_min) * mh
        col = slope_color(slope, is_sss)
        draw.rectangle([px - 1.6, py - 1.6, px + 1.6, py + 1.6], fill=col)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_map = base64.b64encode(buf.getvalue()).decode("ascii")

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

    # Header
    parts.append('<text x="36" y="34" font-size="20" font-weight="700" fill="#0f172a">Phase 4 海床地形斜率、2014–17 聲納覆蓋與「東海救 101 號」高風險區空間診斷</text>')
    parts.append('<text x="36" y="56" font-size="12.5" fill="#475569">資料源：AusSeabed 150 m 測深網格（經 Mercator cos(φ) 尺度校正）、5 m 深拖 SSS 6,758 個多邊形與 DHJ ProSAS-60 SAS 覆蓋區（35.5°S–38.1°S）</text>')

    # Panel A frame & raster
    parts.append(f'<text x="{mx}" y="{my-10}" font-size="13.5" font-weight="700" fill="#1e293b">(A) 35.5°S–38.1°S 真實海底斜率與 2014–17 聲納盲區／DHJ 掃描疊圖</text>')
    parts.append(f'<image x="{mx}" y="{my}" width="{mw}" height="{mh}" href="data:image/png;base64,{b64_map}"/>')
    parts.append(f'<defs><clipPath id="mapclip"><rect x="{mx}" y="{my}" width="{mw}" height="{mh}"/></clipPath></defs>')
    parts.append('<g clip-path="url(#mapclip)">')

    # Core zone & South Wing lat bands
    y_c_top = to_px(lon_min, -35.8)[1]
    y_c_bot = to_px(lon_min, -36.7)[1]
    y_p_top = to_px(lon_min, -36.0)[1]
    y_p_bot = to_px(lon_min, -36.5)[1]
    y_s_top = to_px(lon_min, -37.0)[1]
    y_s_bot = to_px(lon_min, -38.0)[1]
    parts.append(f'<rect x="{mx}" y="{y_c_top:.1f}" width="{mw}" height="{y_c_bot-y_c_top:.1f}" fill="none" stroke="#0284c7" stroke-width="1.5" stroke-dasharray="6,4"/>')
    parts.append(f'<rect x="{mx}" y="{y_p_top:.1f}" width="{mw}" height="{y_p_bot-y_p_top:.1f}" fill="#0ea5e9" fill-opacity="0.06" stroke="#0369a1" stroke-width="1.8"/>')
    parts.append(f'<rect x="{mx}" y="{y_s_top:.1f}" width="{mw}" height="{y_s_bot-y_s_top:.1f}" fill="none" stroke="#64748b" stroke-width="1.2" stroke-dasharray="4,4"/>')

    # DHJ ProSAS polygons
    for poly in dhj_parts:
        ring = poly[0]
        pts_str = " ".join(f"{to_px(p[0], p[1])[0]:.1f},{to_px(p[0], p[1])[1]:.1f}" for p in ring[::3])
        parts.append(f'<polygon points="{pts_str}" fill="#7c3aed" fill-opacity="0.10" stroke="#6d28d9" stroke-width="1.8" stroke-dasharray="5,3"/>')

    # 7th Arc & +/-25 NM lines
    arc_poly = []
    arc_e25 = []
    arc_w25 = []
    for lon, lat in arc_pts:
        if -38.3 <= lat <= -35.3:
            arc_poly.append(f"{to_px(lon, lat)[0]:.1f},{to_px(lon, lat)[1]:.1f}")
            dlon = 46.3 / (111.3195 * math.cos(math.radians(lat)) * math.cos(math.radians(38.0)))
            # perpendicular offset ~ 46.3 / cos(brg) along lon? Better: offset normal to ~38 deg brg
            brg = math.radians(38.0)
            dn_lat = -46.3 * math.sin(brg) / 111.1329
            de_lon = 46.3 * math.cos(brg) / (111.3195 * math.cos(math.radians(lat)))
            arc_e25.append(f"{to_px(lon + de_lon, lat + dn_lat)[0]:.1f},{to_px(lon + de_lon, lat + dn_lat)[1]:.1f}")
            arc_w25.append(f"{to_px(lon - de_lon, lat - dn_lat)[0]:.1f},{to_px(lon - de_lon, lat - dn_lat)[1]:.1f}")
    parts.append(f'<polyline points="{" ".join(arc_poly)}" fill="none" stroke="#06b6d4" stroke-width="2.6"/>')
    parts.append(f'<polyline points="{" ".join(arc_e25)}" fill="none" stroke="#0f172a" stroke-width="1.4" stroke-dasharray="4,3"/>')
    parts.append(f'<polyline points="{" ".join(arc_w25)}" fill="none" stroke="#0f172a" stroke-width="1.4" stroke-dasharray="4,3"/>')

    # Priority blocks (Top 4 Unscanned in cyan, Top 4 Suspect in magenta)
    for idx_b, b in enumerate(res["top_unscanned_blocks"][:4], 1):
        x1, y1 = to_px(b["lon_range"][0], b["lat_range"][1])
        x2, y2 = to_px(b["lon_range"][1], b["lat_range"][0])
        parts.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2-x1:.1f}" height="{y2-y1:.1f}" fill="none" stroke="#22d3ee" stroke-width="2.2"/>')
        parts.append(f'<text x="{x2+3:.1f}" y="{y2-2:.1f}" font-size="10.5" font-weight="700" fill="#cffafe" stroke="#0f172a" stroke-width="2.5" paint-order="stroke">U{idx_b}</text>')

    for idx_b, b in enumerate(res["top_suspect_scanned_blocks"][:5], 1):
        x1, y1 = to_px(b["lon_range"][0], b["lat_range"][1])
        x2, y2 = to_px(b["lon_range"][1], b["lat_range"][0])
        parts.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2-x1:.1f}" height="{y2-y1:.1f}" fill="none" stroke="#e11d48" stroke-width="2.2"/>')
        parts.append(f'<text x="{x1-16:.1f}" y="{y1+11:.1f}" font-size="10.5" font-weight="700" fill="#ffe4e6" stroke="#881337" stroke-width="2.5" paint-order="stroke">S{idx_b}</text>')

    # Zone callouts inside map
    parts.append(f'<text x="{mx+12}" y="{y_p_top+18:.1f}" font-size="11.5" font-weight="700" fill="#0369a1">新核心主峰帶 36.0°S–36.5°S</text>')
    parts.append(f'<text x="{mx+12}" y="{y_p_top+34:.1f}" font-size="10.5" fill="#0f172a">59.6% 由 DHJ 101 掃描</text>')
    parts.append(f'<text x="{mx+12}" y="{y_s_top+20:.1f}" font-size="11" font-weight="700" fill="#334155">次要南翼 37.0°S–38.0°S (49.9% DHJ)</text>')
    # Callout for SE 0% coverage strip
    cx_se, cy_se = to_px(92.22, -36.26)
    parts.append(f'<text x="{cx_se:.1f}" y="{cy_se:.1f}" font-size="10.5" font-weight="700" fill="#fef08a" stroke="#0f172a" stroke-width="2.4" paint-order="stroke">東南緣 +37~+46 km</text>')
    parts.append(f'<text x="{cx_se:.1f}" y="{cy_se+14:.1f}" font-size="10" font-weight="700" fill="#fef08a" stroke="#0f172a" stroke-width="2.4" paint-order="stroke">0% 覆蓋帶 (855 km²)</text>')
    parts.append('</g>')
    parts.append(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" fill="none" stroke="#334155" stroke-width="1.2"/>')

    # Map axes ticks
    for lon_t in [88, 89, 90, 91, 92, 93]:
        xt, _ = to_px(lon_t, lat_min)
        parts.append(f'<line x1="{xt:.1f}" y1="{my+mh}" x2="{xt:.1f}" y2="{my+mh+5}" stroke="#334155"/>')
        parts.append(f'<text x="{xt:.1f}" y="{my+mh+18}" font-size="11" text-anchor="middle" fill="#334155">{lon_t}°E</text>')
    for lat_t in [-38.0, -37.5, -37.0, -36.5, -36.0, -35.5]:
        _, yt = to_px(lon_min, lat_t)
        parts.append(f'<line x1="{mx-5}" y1="{yt:.1f}" x2="{mx}" y2="{yt:.1f}" stroke="#334155"/>')
        parts.append(f'<text x="{mx-8}" y="{yt+4:.1f}" font-size="11" text-anchor="end" fill="#334155">{abs(lat_t):.1f}°S</text>')

    # Map Legend strip at bottom left
    ly = my + mh + 28
    leg_items = [
        ("#e2e8f0", "<3° 平坦沉積"), ("#f59e0b", "10°–15° 陡坡"), ("#e5482a", ">15° 斷崖峽谷"),
        ("#2a4269", "未掃描盲區"), ("#7c3aed", "DHJ ProSAS 覆蓋"), ("#06b6d4", "第7弧線"), ("#e11d48", "S1-S5 疑似漏檢")
    ]
    lx_cur = mx
    for col, lbl in leg_items:
        parts.append(f'<rect x="{lx_cur}" y="{ly}" width="12" height="12" fill="{col}" stroke="#475569" stroke-width="0.7"/>')
        parts.append(f'<text x="{lx_cur+16}" y="{ly+10}" font-size="10.5" fill="#334155">{esc(lbl)}</text>')
        lx_cur += 16 + len(lbl) * 10.5 + 10

    # Panel B (Right Top): Steep slope % comparison across zones
    bx, by, bw, bh = 825, 100, 535, 250
    parts.append(f'<text x="{bx}" y="{by-12}" font-size="13.5" font-weight="700" fill="#1e293b">(B) 各區「已掃描海域」陡坡佔比實測（150 m 測深）</text>')
    parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#f8fafc" stroke="#cbd5e1"/>')
    z_order = [
        ("core_peak_360_365", "主峰 36.0-36.5°S", "#0284c7"),
        ("core_358_367", "核心 35.8-36.7°S", "#2563eb"),
        ("south_370_380", "南翼 37.0-38.0°S", "#7c3aed"),
        ("north_340_352", "北段 34.0-35.2°S", "#ea580c"),
    ]
    cats = [
        ("gt10_pct", "斜率 >10°"),
        ("gt15_pct", "斜率 >15°"),
        ("gt20_pct", "斜率 >20°"),
        ("maxnbr_gt15_pct", "8鄰域極值 >15°"),
    ]
    y_max_b = 24.0
    for ytick in [0, 5, 10, 15, 20]:
        yy = by + bh - (ytick / y_max_b) * (bh - 35) - 25
        parts.append(f'<line x1="{bx+40}" y1="{yy:.1f}" x2="{bx+bw-12}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{bx+35}" y="{yy+4:.1f}" font-size="10" text-anchor="end" fill="#64748b">{ytick}%</text>')

    group_w = (bw - 55) / len(cats)
    bar_w = 21
    for ci, (ckey, clbl) in enumerate(cats):
        gx = bx + 48 + ci * group_w
        for zi, (zkey, zlbl, zcol) in enumerate(z_order):
            val = res["zones"][zkey]["slope_stats_scanned"][ckey]
            b_h = (val / y_max_b) * (bh - 35)
            xx = gx + zi * (bar_w + 3)
            yy = by + bh - 25 - b_h
            parts.append(f'<rect x="{xx:.1f}" y="{yy:.1f}" width="{bar_w}" height="{b_h:.1f}" fill="{zcol}" rx="2"/>')
            parts.append(f'<text x="{xx+bar_w/2:.1f}" y="{yy-4:.1f}" font-size="9" text-anchor="middle" font-weight="600" fill="#1e293b">{val:.1f}</text>')
        parts.append(f'<text x="{gx + 2*bar_w:.1f}" y="{by+bh-8}" font-size="10.5" text-anchor="middle" fill="#334155">{esc(clbl)}</text>')

    # Legend for Panel B
    for zi, (_, zlbl, zcol) in enumerate(z_order):
        lx_b = bx + 15 + (zi % 2) * 240
        ly_b = by + 12 + (zi // 2) * 16
        parts.append(f'<rect x="{lx_b}" y="{ly_b}" width="10" height="10" fill="{zcol}" rx="1"/>')
        parts.append(f'<text x="{lx_b+14}" y="{ly_b+9}" font-size="10.5" fill="#1e293b">{esc(zlbl)}</text>')

    # Panel C (Right Bottom): Slope Histogram (Core vs South) + Sonar Shadow/Clutter Miss Curve
    cx, cy, cw, ch = 825, 420, 535, 274
    parts.append(f'<text x="{cx}" y="{cy-12}" font-size="13.5" font-weight="700" fill="#1e293b">(C) 地形斜率分佈與聲納幾何陰影＋雜訊漏檢率曲線</text>')
    parts.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" fill="#f8fafc" stroke="#cbd5e1"/>')
    px0, py0, pw, ph = cx + 46, cy + 20, cw - 92, ch - 55
    x_max_deg = 28.0
    for deg_t in [0, 5, 10, 15, 20, 25]:
        xx = px0 + (deg_t / x_max_deg) * pw
        parts.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0+ph}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py0+ph+15}" font-size="10" text-anchor="middle" fill="#475569">{deg_t}°</text>')
    parts.append(f'<text x="{px0+pw/2:.1f}" y="{py0+ph+30}" font-size="10.5" text-anchor="middle" fill="#334155">海床地形斜率 (度)</text>')

    # Left axis: % of scanned area per 1-deg bin (0 to 25%)
    for pct_t in [0, 5, 10, 15, 20, 25]:
        yy = py0 + ph - (pct_t / 25.0) * ph
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0+pw}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{px0-6}" y="{yy+3.5:.1f}" font-size="9.5" text-anchor="end" fill="#2563eb">{pct_t}%</text>')
    # Right axis: miss rate % (0 to 60%)
    for mr_t in [0, 15, 30, 45, 60]:
        yy = py0 + ph - (mr_t / 60.0) * ph
        parts.append(f'<text x="{px0+pw+6}" y="{yy+3.5:.1f}" font-size="9.5" fill="#dc2626">{mr_t}%</text>')

    core_hist = res["zones"]["core_358_367"]["slope_hist_1deg_km2"]
    tot_core = sum(core_hist)
    for d in range(28):
        pct = 100.0 * core_hist[d] / tot_core
        bh_c = min(ph, (pct / 25.0) * ph)
        xx = px0 + (d / x_max_deg) * pw
        bw_c = pw / x_max_deg * 0.8
        parts.append(f'<rect x="{xx:.1f}" y="{py0+ph-bh_c:.1f}" width="{bw_c:.1f}" height="{bh_c:.1f}" fill="#3b82f6" fill-opacity="0.45"/>')

    # Overlay two physics miss curves:
    # 1) Pure geometric ray shadow (EdgeTech DT-1 H=100m, y=50..750m, mean cross-track projection ~0.64)
    pts_geom = []
    pts_full = []
    for d_i in range(1, 29):
        d = float(d_i)
        tan_d = math.tan(math.radians(d)) * 0.64
        yc = 100.0 / max(1e-5, tan_d)
        psh = 0.5 * max(0.0, min(1.0, (750.0 - yc) / 700.0)) * 100.0
        # Full slope-band miss rate curve (smooth step matching model)
        if d < 5:
            pfull = 0.8 + 0.7 * (d / 5.0)
        elif d < 10:
            pfull = 4.5 + 3.0 * ((d - 5) / 5.0)
        elif d < 15:
            pfull = 14.0 + 10.0 * ((d - 10) / 5.0)
        elif d < 20:
            pfull = 32.0 + 12.0 * ((d - 15) / 5.0)
        else:
            pfull = 54.0
        xx = px0 + ((d - 0.5) / x_max_deg) * pw
        pts_geom.append(f"{xx:.1f},{py0+ph - (psh/60.0)*ph:.1f}")
        pts_full.append(f"{xx:.1f},{py0+ph - (pfull/60.0)*ph:.1f}")
    parts.append(f'<polyline points="{" ".join(pts_geom)}" fill="none" stroke="#0f766e" stroke-width="2.2" stroke-dasharray="5,3"/>')
    parts.append(f'<polyline points="{" ".join(pts_full)}" fill="none" stroke="#dc2626" stroke-width="2.6"/>')

    # Legend inside Panel C
    parts.append(f'<rect x="{px0+130}" y="{py0+8}" width="11" height="11" fill="#3b82f6" fill-opacity="0.5"/>')
    parts.append(f'<text x="{px0+146}" y="{py0+17}" font-size="10.5" fill="#1e293b">核心區斜率佔比 (左軸, 總積 1,525 km² >10°)</text>')
    parts.append(f'<line x1="{px0+130}" y1="{py0+32}" x2="{px0+145}" y2="{py0+32}" stroke="#dc2626" stroke-width="2.5"/>')
    parts.append(f'<text x="{px0+150}" y="{py0+36}" font-size="10.5" fill="#dc2626">綜合地形漏檢率 (陰影+疊掩+碎石雜訊, 右軸)</text>')
    parts.append(f'<line x1="{px0+130}" y1="{py0+50}" x2="{px0+145}" y2="{py0+50}" stroke="#0f766e" stroke-width="2.2" stroke-dasharray="5,3"/>')
    parts.append(f'<text x="{px0+150}" y="{py0+54}" font-size="10.5" fill="#0f766e">純 150 m 幾何聲納陰影下界 (右軸)</text>')

    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig8_bathy_slope_and_sss_coverage.png", W, H)


def make_fig9():
    res = json.load(open(os.path.join(BASE_DIR, "results", "phase4_results.json")))
    W, H = 1400, 760
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

    parts.append('<text x="36" y="34" font-size="20" font-weight="700" fill="#0f172a">Phase 4 未尋獲原因量化拆解：跨弧覆蓋缺口、物理因果權重與優先重掃座標矩陣</text>')
    parts.append('<text x="36" y="56" font-size="12.5" fill="#475569">整合 2014–17 覆蓋輪廓、6.11 GJ 墜海碎裂物理、GA 2022 實證 LPD 審計基準與 35.8°S–38.0°S 後驗分布</text>')

    # Panel A (Top Left): Cross-Arc Coverage Profile (-65 to +65 km)
    ax, ay, aw, ah = 64, 96, 630, 265
    parts.append(f'<text x="{ax}" y="{ay-12}" font-size="13.5" font-weight="700" fill="#1e293b">(A) 垂直第 7 弧線覆蓋率分佈 vs 失控螺旋 / 滑翔落點機率</text>')
    parts.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#f8fafc" stroke="#cbd5e1"/>')
    px0, py0, pw, ph = ax + 45, ay + 18, aw - 65, ah - 54
    dmin, dmax = -65.0, 65.0

    def dx_to_x(d):
        return px0 + (d - dmin) / (dmax - dmin) * pw

    # Highlight 0% coverage SE belt (+36 to +46.3 km)
    x_gap_l = dx_to_x(36.0)
    x_gap_r = dx_to_x(46.3)
    parts.append(f'<rect x="{x_gap_l:.1f}" y="{py0}" width="{x_gap_r-x_gap_l:.1f}" height="{ph}" fill="#fef08a" fill-opacity="0.75"/>')
    parts.append(f'<text x="{(x_gap_l+x_gap_r)/2:.1f}" y="{py0+15}" font-size="9.5" text-anchor="middle" font-weight="700" fill="#9a3412">SE 0% 覆蓋帶</text>')

    for ypct in [0, 25, 50, 75, 100]:
        yy = py0 + ph - (ypct / 100.0) * ph
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0+pw}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{px0-6}" y="{yy+3.5:.1f}" font-size="9.5" text-anchor="end" fill="#475569">{ypct}%</text>')
    for dtick in [-60, -46.3, -25, 0, 25, 46.3, 60]:
        xx = dx_to_x(dtick)
        col_t = "#0f172a" if abs(dtick) == 46.3 else "#cbd5e1"
        dash = "4,3" if abs(dtick) == 46.3 else "none"
        parts.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0+ph}" stroke="{col_t}" stroke-dasharray="{dash}"/>')
        lbl = "±25NM" if abs(dtick) == 46.3 else f"{dtick:+.0f}"
        if dtick == -46.3: lbl = "-25NM"
        if dtick == 46.3: lbl = "+25NM"
        parts.append(f'<text x="{xx:.1f}" y="{py0+ph+14}" font-size="9.5" text-anchor="middle" fill="#334155">{lbl}</text>')
    parts.append(f'<text x="{px0+pw/2:.1f}" y="{py0+ph+30}" font-size="10.5" text-anchor="middle" fill="#334155">距離第 7 弧線垂距 (km，負=西北 / 正=東南)</text>')

    # Plot Core, South, North coverage curves
    for zn, col, sw in [("core_358_367", "#0284c7", 2.8), ("south_370_380", "#7c3aed", 2.0), ("north_340_352", "#ea580c", 1.8)]:
        pts_c = []
        for b in res["zones"][zn]["d_arc_profile"]:
            if dmin <= b["d_mid_km"] <= dmax:
                pts_c.append(f"{dx_to_x(b['d_mid_km']):.1f},{py0+ph - b['cov_frac']*ph:.1f}")
        parts.append(f'<polyline points="{" ".join(pts_c)}" fill="none" stroke="{col}" stroke-width="{sw}"/>')

    # Overlay normalized PDF for Uncontrolled Spiral (sigma=13.4) and Partial Glide (sigma=18 at +50km)
    pts_sp = []
    pts_gl = []
    for k in range(131):
        d = -65.0 + k
        p_sp = math.exp(-0.5 * (d / 13.4) ** 2) * 0.72
        p_gl = (0.5 * math.exp(-0.5 * ((d - 50.0) / 18.0) ** 2) + 0.5 * math.exp(-0.5 * ((d + 50.0) / 18.0) ** 2)) * 0.65
        pts_sp.append(f"{dx_to_x(d):.1f},{py0+ph - p_sp*ph:.1f}")
        pts_gl.append(f"{dx_to_x(d):.1f},{py0+ph - p_gl*ph:.1f}")
    parts.append(f'<polyline points="{" ".join(pts_sp)}" fill="none" stroke="#059669" stroke-width="2.0" stroke-dasharray="5,3"/>')
    parts.append(f'<polyline points="{" ".join(pts_gl)}" fill="none" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="2,3"/>')

    # Panel A legend with clean white box
    leg_a = [("#0284c7", "核心帶 35.8-36.7°S 覆蓋率"), ("#7c3aed", "南翼 37.0-38.0°S"), ("#ea580c", "北段 34.0-35.2°S (僅22.7%)"),
             ("#059669", "急墜螺旋分布 (σ=13.4km)"), ("#dc2626", "短暫滑翔逃逸 (±50km)")]
    parts.append(f'<rect x="{px0+4}" y="{py0+14}" width="175" height="74" fill="#ffffff" fill-opacity="0.90" stroke="#cbd5e1" stroke-width="0.8" rx="3"/>')
    for i, (c_l, t_l) in enumerate(leg_a):
        lx_a = px0 + 10
        ly_a = py0 + 24 + i * 13.5
        parts.append(f'<line x1="{lx_a}" y1="{ly_a}" x2="{lx_a+14}" y2="{ly_a}" stroke="{c_l}" stroke-width="2.2"/>')
        parts.append(f'<text x="{lx_a+18}" y="{ly_a+3.5}" font-size="9.5" fill="#1e293b">{esc(t_l)}</text>')

    # Panel B (Top Right): 4-Mechanism Causal Decomposition (Regime A vs Regime B)
    bx, by, bw, bh = 735, 96, 625, 265
    parts.append(f'<text x="{bx}" y="{by-12}" font-size="13.5" font-weight="700" fill="#1e293b">(B) 未尋獲四大主因量化佔比：急墜情節 vs 短暫滑翔情節 (35.8°S–38.0°S)</text>')
    parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#f8fafc" stroke="#cbd5e1"/>')

    cd = res["causal_decomposition_358_380"]
    regimes = [
        ("情節 A：00:19 失控螺旋急墜 (無滑翔，綜合漏檢 13.5%)", cd["regime_A_uncontrolled_spiral_near_arc"], by + 35),
        ("情節 B：含短暫拉平／滑翔／東南漂移 (綜合漏檢 24.6%)", cd["regime_B_partial_glide_or_se_drift"], by + 135),
    ]
    m_meta = [
        ("M4_operational_LPD_DHJ_degradation_pct", "4. 歷史作業降級 (DHJ/LPD)", "#7c3aed"),
        ("M2_impact_pulverization_small_target_pct", "2. 高速撞擊碎裂/小目標", "#ea580c"),
        ("M1_sonar_shadow_steep_terrain_pct", "1. 陡坡陰影與雜訊遮蔽", "#0284c7"),
        ("M3_cross_arc_escape_unscanned_edge_pct", "3. 飛出±25NM或SE零覆蓋帶", "#e11d48"),
    ]
    bar_x0, bar_w_max = bx + 20, bw - 40
    for rtitle, rdict, ry in regimes:
        parts.append(f'<text x="{bar_x0}" y="{ry}" font-size="11.5" font-weight="700" fill="#0f172a">{esc(rtitle)}</text>')
        cur_x = bar_x0
        for mkey, mlbl, mcol in m_meta:
            pct = rdict[mkey]
            seg_w = (pct / 100.0) * bar_w_max
            parts.append(f'<rect x="{cur_x:.1f}" y="{ry+10}" width="{seg_w:.1f}" height="38" fill="{mcol}" stroke="#ffffff" stroke-width="1"/>')
            if seg_w >= 46:
                parts.append(f'<text x="{cur_x+seg_w/2:.1f}" y="{ry+33}" font-size="11" font-weight="700" text-anchor="middle" fill="#ffffff">{pct:.1f}%</text>')
            cur_x += seg_w
        # Detail row beneath bar
        hr = rdict["raw_hazard_rates_pct"]
        parts.append(f'<text x="{bar_x0}" y="{ry+64}" font-size="10" fill="#475569">單項原始漏檢風險：作業LPD {hr["M4"]}% ｜ 碎裂小目標 {hr["M2"]}% ｜ 陡坡陰影 {hr["M1"]}% ｜ 跨弧逃逸 {hr["M3"]}%</text>')

    # Legend at bottom of Panel B
    lx_b = bar_x0
    for _, mlbl, mcol in m_meta:
        parts.append(f'<rect x="{lx_b}" y="{by+bh-24}" width="11" height="11" fill="{mcol}" rx="2"/>')
        parts.append(f'<text x="{lx_b+15}" y="{by+bh-14}" font-size="10" fill="#1e293b">{esc(mlbl)}</text>')
        lx_b += 15 + len(mlbl) * 9.3 + 12

    # Panel C (Bottom full width): Prioritized Rescan Blocks Matrix
    tx, ty, tw, th = 64, 402, 1296, 326
    parts.append(f'<text x="{tx}" y="{ty-10}" font-size="13.5" font-weight="700" fill="#1e293b">(C) 若明天重啟搜尋：第一優先「未覆蓋盲區」與「已掃過但品質可疑之陡坡/DHJ 區塊」具體座標清單</text>')

    # Left Table: Top 6 Unscanned Blocks
    lx_t, lw_t = tx, 625
    parts.append(f'<rect x="{lx_t}" y="{ty}" width="{lw_t}" height="{th}" fill="#f0f9ff" stroke="#0284c7" stroke-width="1.2" rx="4"/>')
    parts.append(f'<rect x="{lx_t}" y="{ty}" width="{lw_t}" height="30" fill="#0284c7" rx="4"/>')
    parts.append(f'<text x="{lx_t+12}" y="{ty+20}" font-size="12" font-weight="700" fill="#ffffff">優先類別一：未覆蓋盲區與 SE 邊緣零覆蓋帶（需優先填補）</text>')
    headers_u = ["代號", "緯度 / 經度區間", "距第7弧", "水深", "未掃面積", "最高坡度", "積分"]
    cols_u = [12, 60, 232, 315, 385, 475, 560]
    for h_txt, cx_u in zip(headers_u, cols_u):
        parts.append(f'<text x="{lx_t+cx_u}" y="{ty+50}" font-size="10.5" font-weight="700" fill="#0369a1">{h_txt}</text>')
    parts.append(f'<line x1="{lx_t+8}" y1="{ty+56}" x2="{lx_t+lw_t-8}" y2="{ty+56}" stroke="#bae6fd"/>')

    u_rows = res["top_unscanned_blocks"][:7]
    for i, b in enumerate(u_rows):
        ry = ty + 78 + i * 33
        if i % 2 == 1:
            parts.append(f'<rect x="{lx_t+4}" y="{ry-16}" width="{lw_t-8}" height="28" fill="#e0f2fe" rx="2"/>')
        lat_s = f"{abs(b['lat_range'][1]):.1f}–{abs(b['lat_range'][0]):.1f}°S, {b['lon_range'][0]:.1f}–{b['lon_range'][1]:.1f}°E"
        vals = [f"U{i+1}", lat_s, f"{b['d_arc_km']:+.1f} km", f"{b['depth_m']:.0f} m",
                f"{b['unscanned_km2']:.1f} km² ({b['unscanned_pct']:.0f}%)", f"{b['max_slope_deg']:.1f}°", f"{b['priority_score']:.3f}"]
        for v_txt, cx_u in zip(vals, cols_u):
            fw = "700" if cx_u == 12 else "500"
            parts.append(f'<text x="{lx_t+cx_u}" y="{ry}" font-size="10.5" font-weight="{fw}" fill="#0f172a">{esc(v_txt)}</text>')

    # Right Table: Top 7 Scanned-but-Suspect Blocks
    rx_t, rw_t = tx + 645, 651
    parts.append(f'<rect x="{rx_t}" y="{ty}" width="{rw_t}" height="{th}" fill="#fff1f2" stroke="#e11d48" stroke-width="1.2" rx="4"/>')
    parts.append(f'<rect x="{rx_t}" y="{ty}" width="{rw_t}" height="30" fill="#be123c" rx="4"/>')
    parts.append(f'<text x="{rx_t+12}" y="{ty+20}" font-size="12" font-weight="700" fill="#ffffff">優先類別二：已掃描但品質可疑（極陡地形 + DHJ 101 冬季強浪區，建議重掃）</text>')
    headers_s = ["代號", "緯度 / 經度區間", "距第7弧", "DHJ佔比", ">10° / >15°", "估漏檢率", "積分"]
    cols_s = [12, 58, 228, 305, 382, 495, 585]
    for h_txt, cx_s in zip(headers_s, cols_s):
        parts.append(f'<text x="{rx_t+cx_s}" y="{ty+50}" font-size="10.5" font-weight="700" fill="#9f1239">{h_txt}</text>')
    parts.append(f'<line x1="{rx_t+8}" y1="{ty+56}" x2="{rx_t+rw_t-8}" y2="{ty+56}" stroke="#fecdd3"/>')

    s_rows = res["top_suspect_scanned_blocks"][:7]
    for i, b in enumerate(s_rows):
        ry = ty + 78 + i * 33
        if i % 2 == 1:
            parts.append(f'<rect x="{rx_t+4}" y="{ry-16}" width="{rw_t-8}" height="28" fill="#ffe4e6" rx="2"/>')
        lat_s = f"{abs(b['lat_range'][1]):.1f}–{abs(b['lat_range'][0]):.1f}°S, {b['lon_range'][0]:.1f}–{b['lon_range'][1]:.1f}°E"
        vals = [f"S{i+1}", lat_s, f"{b['d_arc_km']:+.1f} km", f"{b['dhj_pct']:.0f}%",
                f"{b['steep10_pct']:.1f}% / {b['steep15_pct']:.1f}%", f"{b['est_miss_rate_pct']:.1f}%", f"{b['priority_score']:.3f}"]
        for v_txt, cx_s in zip(vals, cols_s):
            fw = "700" if cx_s == 12 else "500"
            parts.append(f'<text x="{rx_t+cx_s}" y="{ry}" font-size="10.5" font-weight="{fw}" fill="#0f172a">{esc(v_txt)}</text>')

    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig9_nondetection_mechanisms_and_targets.png", W, H)


if __name__ == "__main__":
    make_fig8()
    make_fig9()
