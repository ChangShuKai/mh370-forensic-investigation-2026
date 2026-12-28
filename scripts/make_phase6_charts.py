#!/usr/bin/env python3
"""
Render Phase 6 publication-grade Traditional Chinese + English charts:
- fig12_phase6_march2014_forward_drift.png
- fig13_phase6_scenarios_and_oi_confrontation.png
"""

import json
import math
import os
import statistics
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART_DIR = os.path.join(BASE_DIR, "figures")
SCRATCH_DIR = "/tmp/mh370_chart_render"
os.makedirs(SCRATCH_DIR, exist_ok=True)


def render_svg_to_png(svg_str, png_name, w=1400, h=780):
    html_path = os.path.join(SCRATCH_DIR, png_name.replace(".png", ".html"))
    png_path = os.path.join(ART_DIR, png_name)
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:0; background:#ffffff; font-family: "Noto Sans CJK TC", "Noto Sans TC", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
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


def make_fig12(res, tracks):
    W, H = 1400, 780
    # Left panel: Map 27.5S..46.0S, 86.5E..100.5E
    mx0, my0, mw, mh = 68, 86, 680, 636
    lon_min, lon_max = 86.5, 100.5
    lat_min, lat_max = -46.0, -27.5

    def px(lo):
        return mx0 + (lo - lon_min) / (lon_max - lon_min) * mw

    def py(la):
        return my0 + (lat_max - la) / (lat_max - lat_min) * mh

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    svg.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

    # Title banner
    svg.append('<text x="34" y="34" font-size="20" font-weight="700" fill="#0f172a">圖12｜2014年3月實測HYCOM+CCMP順向漂流場、409枚GDP浮標與衛星／空中目擊物核對 (03-08 → 03-31 UTC)</text>')
    svg.append('<text x="34" y="56" font-size="12.5" fill="#475569">實測來源：NRL HYCOM 1/12°海流 + RSS CCMP V3.1 6h風場 + 9枚2014-03實時GDP浮標驗證 + GA 2017/13 Pleiades 1A (03-23) + RNZAF P-3K2 EXIF (03-29)</text>')

    # Map background & grid
    svg.append(f'<rect x="{mx0}" y="{my0}" width="{mw}" height="{mh}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    # Shaded 44S exclusion band
    y43 = py(-43.2)
    y46 = py(-46.0)
    svg.append(f'<rect x="{mx0}" y="{y43:.1f}" width="{mw}" height="{y46-y43:.1f}" fill="#fef2f2" opacity="0.75"/>')
    svg.append(f'<line x1="{mx0}" y1="{y43:.1f}" x2="{mx0+mw}" y2="{y43:.1f}" stroke="#ef4444" stroke-width="1" stroke-dasharray="5,4"/>')
    svg.append(f'<text x="{mx0+mw-10}" y="{y43+16:.1f}" font-size="11" font-weight="700" text-anchor="end" fill="#b91c1c">44°S早期誤導帶（距第7弧漂流雲 &gt;620–1,080 km，0%可達）</text>')

    for lo in range(88, 101, 2):
        x = px(lo)
        svg.append(f'<line x1="{x:.1f}" y1="{my0}" x2="{x:.1f}" y2="{my0+mh}" stroke="#e2e8f0" stroke-width="0.9"/>')
        svg.append(f'<text x="{x:.1f}" y="{my0+mh+18}" font-size="11" text-anchor="middle" fill="#64748b">{lo}°E</text>')
    for la in (-28, -30, -32, -34, -36, -38, -40, -42, -44):
        y = py(la)
        svg.append(f'<line x1="{mx0}" y1="{y:.1f}" x2="{mx0+mw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="0.9"/>')
        svg.append(f'<text x="{mx0-8}" y="{y+4:.1f}" font-size="11" text-anchor="end" fill="#64748b">{abs(la)}°S</text>')

    # 7th Arc line
    arc_pts = [(-28.0, 99.877), (-30.0, 98.247), (-32.0, 96.364), (-34.234, 93.877), (-34.5, 93.549),
               (-35.6, 92.106), (-36.0, 91.543), (-36.25, 91.180), (-36.5, 90.808), (-37.0, 90.035), (-37.5, 89.218), (-38.5, 87.445)]
    arc_poly = " ".join(f"{px(lo):.1f},{py(la):.1f}" for la, lo in arc_pts)
    svg.append(f'<polyline points="{arc_poly}" fill="none" stroke="#0f172a" stroke-width="2.2" stroke-dasharray="7,4"/>')
    svg.append(f'<text x="{px(99.8):.1f}" y="{py(-27.8):.1f}" font-size="11" font-weight="700" text-anchor="end" fill="#0f172a">7th Arc (00:19 UTC)</text>')

    # Live Mar 2014 GDP buoy tracks inside map
    for did in ("101706", "300234011279030"):
        pts = [p for p in tracks[did] if 16137 <= p[0] <= 16160 and lon_min <= p[2] <= lon_max and lat_min <= p[1] <= lat_max]
        if len(pts) > 1:
            poly = " ".join(f"{px(p[2]):.1f},{py(p[1]):.1f}" for p in pts)
            svg.append(f'<polyline points="{poly}" fill="none" stroke="#64748b" stroke-width="1.6" opacity="0.7"/>')
            svg.append(f'<circle cx="{px(pts[-1][2]):.1f}" cy="{py(pts[-1][1]):.1f}" r="3.5" fill="#475569"/>')
            dy_g = 12 if did == "300234011279030" else 4
            svg.append(f'<text x="{px(pts[-1][2])+5:.1f}" y="{py(pts[-1][1])+dy_g:.1f}" font-size="9.5" fill="#475569">GDP {did[-5:]}</text>')

    # Plot d15 (2014-03-23) HYCOM+CCMP Stokes 1.2% clouds for key zones
    clouds = res["chart_clouds"]
    cloud_styles = [
        ("Control_North_29.7S", "#94a3b8", "北控制區 29.7°S 03-23雲", 0.35),
        ("South_Flank_37.5S", "#6366f1", "南翼 37.5°S 03-23雲", 0.35),
        ("CSIRO_Blelly_35.6S", "#0284c7", "CSIRO/Blelly 35.6°S 03-23雲", 0.35),
        ("UGIB_OI_34.35S", "#ea580c", "UGIB/OI 34.35°S 03-23雲", 0.45),
        ("Phase3_Core_36.25S", "#059669", "本研究核心 36.25°S 03-23雲", 0.50),
    ]
    for zname, col, lbl, alp in cloud_styles:
        pts = clouds[zname]["d15_stokes"]
        for la, lo in pts:
            if lat_min <= la <= lat_max and lon_min <= lo <= lon_max:
                svg.append(f'<circle cx="{px(lo):.1f}" cy="{py(la):.1f}" r="2.2" fill="{col}" opacity="{alp}"/>')
        # Centroid + label for main 2
        mla = statistics.mean(p[0] for p in pts)
        mlo = statistics.mean(p[1] for p in pts)
        svg.append(f'<circle cx="{px(mlo):.1f}" cy="{py(mla):.1f}" r="5.5" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>')

    # Source zone markers along 7th arc
    src_markers = [
        (-36.25, 91.180, "#059669", "起點: 核心 36.25°S"),
        (-34.38, 93.710, "#ea580c", "起點: OI/UGIB 34.4°S"),
        (-35.60, 92.800, "#0284c7", "起點: CSIRO 35.6°S"),
    ]
    for la, lo, col, txt in src_markers:
        svg.append(f'<rect x="{px(lo)-5:.1f}" y="{py(la)-5:.1f}" width="10" height="10" fill="{col}" stroke="#0f172a" stroke-width="1.3"/>')

    # Centroid annotations with white halo
    svg.append(f'<rect x="{px(95.1)+8:.1f}" y="{py(-34.1)+4:.1f}" width="206" height="18" rx="3" fill="#ffffff" fill-opacity="0.88"/>')
    svg.append(f'<text x="{px(95.1)+12:.1f}" y="{py(-34.1)+17:.1f}" font-size="11" font-weight="700" fill="#c2410c">OI 34.4°S 03-23質心 (東偏95.0°E)</text>')
    svg.append(f'<rect x="{px(91.4)+12:.1f}" y="{py(-36.05)+12:.1f}" width="218" height="18" rx="3" fill="#ffffff" fill-opacity="0.88"/>')
    svg.append(f'<text x="{px(91.4)+16:.1f}" y="{py(-36.05)+25:.1f}" font-size="11" font-weight="700" fill="#047857">36.25°S 03-23質心 (滯留36.0°S,91.4°E)</text>')

    # Sighting markers
    # GA 2017/13 Pleiades 1A (03-23) - purple stars/diamonds
    phr = [
        (-34.4851, 91.3325, "GA Pleiades PHR_4 (03-23, 9件)"),
        (-34.5755, 90.4749, "PHR_3 (2件)"),
        (-35.2053, 90.4580, "GA PHR_1-1 (03-23, 39m²)"),
    ]
    for la, lo, lbl in phr:
        x, y = px(lo), py(la)
        svg.append(f'<polygon points="{x:.1f},{y-7:.1f} {x+6:.1f},{y:.1f} {x:.1f},{y+7:.1f} {x-6:.1f},{y:.1f}" fill="#9333ea" stroke="#ffffff" stroke-width="1.2"/>')
    svg.append(f'<text x="{px(91.33)-12:.1f}" y="{py(-34.48)-11:.1f}" font-size="11" font-weight="700" text-anchor="end" fill="#7e22ce">GA Pleiades PHR_4 (9件)</text>')
    svg.append(f'<text x="{px(90.46)-10:.1f}" y="{py(-35.21)+4:.1f}" font-size="11" font-weight="700" text-anchor="end" fill="#7e22ce">PHR_1-1 (36.25°S雲21.2%命中&lt;100km)</text>')

    # RNZAF P-3K2 EXIF (03-29) - blue triangles
    rnz = [
        (-32.4764, 97.8245, "RNZAF 5809 (03-29)"),
        (-29.1933, 95.1250, "RNZAF 5853 (03-29)"),
        (-28.3927, 97.7750, "RNZAF 5832 (03-29)"),
    ]
    for la, lo, lbl in rnz:
        x, y = px(lo), py(la)
        svg.append(f'<polygon points="{x:.1f},{y-7:.1f} {x+6:.1f},{y+5:.1f} {x-6:.1f},{y+5:.1f}" fill="#2563eb" stroke="#ffffff" stroke-width="1.2"/>')
        svg.append(f'<text x="{x-9:.1f}" y="{y+3:.1f}" font-size="10.5" font-weight="700" text-anchor="end" fill="#1d4ed8">{esc(lbl)}</text>')

    # 44S false sightings - red X
    s44 = [
        (-44.0506, 91.2242, "DigitalGlobe (03-16)"),
        (-44.9581, 90.2286, "Gaofen-1 (03-18)"),
        (-44.6920, 90.5070, "French MRSA (03-23, 122件)"),
    ]
    for idx_s, (la, lo, lbl) in enumerate(s44):
        x, y = px(lo), py(la)
        svg.append(f'<line x1="{x-5:.1f}" y1="{y-5:.1f}" x2="{x+5:.1f}" y2="{y+5:.1f}" stroke="#dc2626" stroke-width="2.2"/>')
        svg.append(f'<line x1="{x+5:.1f}" y1="{y-5:.1f}" x2="{x-5:.1f}" y2="{y+5:.1f}" stroke="#dc2626" stroke-width="2.2"/>')
        dy = 4 if idx_s == 0 else (15 if idx_s == 1 else 4)
        svg.append(f'<text x="{x+9:.1f}" y="{y+dy:.1f}" font-size="10.5" font-weight="700" fill="#b91c1c">{esc(lbl)}</text>')

    # Map Legend box
    lx, ly = mx0 + 12, my0 + 12
    svg.append(f'<rect x="{lx}" y="{ly}" width="228" height="114" rx="6" fill="#ffffff" fill-opacity="0.92" stroke="#cbd5e1"/>')
    leg_rows = [
        ("circle", "#059669", "36.25°S 核心帶 03-23 漂流雲"),
        ("circle", "#ea580c", "34.35°S OI/UGIB 03-23 漂流雲"),
        ("circle", "#0284c7", "35.60°S CSIRO/Blelly 03-23 雲"),
        ("diamond", "#9333ea", "GA 2017/13 Pleiades (03-23)"),
        ("tri", "#2563eb", "RNZAF P-3K2 航空目擊 (03-29)"),
    ]
    for i, (shp, col, txt) in enumerate(leg_rows):
        yy = ly + 20 + i * 20
        if shp == "circle":
            svg.append(f'<circle cx="{lx+16}" cy="{yy-4}" r="4.5" fill="{col}"/>')
        elif shp == "diamond":
            svg.append(f'<polygon points="{lx+16},{yy-9} {lx+21},{yy-4} {lx+16},{yy+1} {lx+11},{yy-4}" fill="{col}"/>')
        else:
            svg.append(f'<polygon points="{lx+16},{yy-9} {lx+21},{yy+1} {lx+11},{yy+1}" fill="{col}"/>')
        svg.append(f'<text x="{lx+28}" y="{yy}" font-size="11" fill="#1e293b">{esc(txt)}</text>')

    # Right Panel Top: Horizontal Grouped Bar Chart of Median & Min Distance to GA Pleiades (03-23) & RNZAF (03-29)
    rx0, ry0, rw, rh = 786, 86, 586, 315
    svg.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>')
    svg.append(f'<text x="{rx0+16}" y="{ry0+26}" font-size="14.5" font-weight="700" fill="#0f172a">實測漂流雲與關鍵目擊目標距離比較（HYCOM+CCMP 1.2% Stokes）</text>')
    svg.append(f'<text x="{rx0+16}" y="{ry0+45}" font-size="11.5" fill="#475569">柱長 = 中位數距離 (km)；左側實心標記 = 最近粒子距離 (min km)</text>')

    se = res["sighting_eval"]
    groups = [
        ("GA PHR_4 (03-23)", "GA_Pleiades_PHR4_0323"),
        ("GA PHR_1 (03-23)", "GA_Pleiades_PHR1_0323"),
        ("RNZAF 5809 (03-29)", "RNZAF_5809_0329"),
    ]
    z_bars = [
        ("Phase3_Core_36.25S", "36.25°S 核心", "#059669"),
        ("CSIRO_Blelly_35.6S", "35.6°S CSIRO", "#0284c7"),
        ("UGIB_OI_34.35S", "34.35°S OI/UGIB", "#ea580c"),
    ]
    bx0 = rx0 + 148
    bw = rw - 178
    max_km = 760.0
    for gi, (glabel, gkey) in enumerate(groups):
        gy = ry0 + 70 + gi * 78
        svg.append(f'<text x="{rx0+14}" y="{gy+28}" font-size="12" font-weight="700" fill="#1e293b">{esc(glabel)}</text>')
        for zi, (zk, zlbl, zcol) in enumerate(z_bars):
            m = se[gkey]["matches"][zk]["stokes_1.2pct"]
            med = m["median_dist_km"]
            mn = m["min_dist_km"]
            by = gy + zi * 20
            w_med = min(bw, med / max_km * bw)
            x_min = bx0 + min(bw, mn / max_km * bw)
            svg.append(f'<rect x="{bx0}" y="{by}" width="{w_med:.1f}" height="14" rx="2" fill="{zcol}" opacity="0.82"/>')
            svg.append(f'<circle cx="{x_min:.1f}" cy="{by+7}" r="3.5" fill="#0f172a" stroke="#ffffff" stroke-width="1"/>')
            pct_str = f" | {m['frac_within_100km']*100:.0f}%<100km" if m["frac_within_100km"] > 0 else ""
            svg.append(f'<text x="{bx0+w_med+5:.1f}" y="{by+11}" font-size="10.5" fill="#334155">{mn:.0f} / {med:.0f} km{pct_str}</text>')

    # X axis ticks for bar chart
    for km in (0, 200, 400, 600):
        tx = bx0 + km / max_km * bw
        svg.append(f'<line x1="{tx:.1f}" y1="{ry0+62}" x2="{tx:.1f}" y2="{ry0+296}" stroke="#cbd5e1" stroke-width="0.7" stroke-dasharray="3,3"/>')
        svg.append(f'<text x="{tx:.1f}" y="{ry0+308}" font-size="10" text-anchor="middle" fill="#64748b">{km} km</text>')

    # Right Panel Bottom: Empirical Physical Mechanism & 409 GDP Summary Card
    ry1, rh1 = 418, 304
    svg.append(f'<rect x="{rx0}" y="{ry1}" width="{rw}" height="{rh1}" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>')
    svg.append(f'<text x="{rx0+16}" y="{ry1+26}" font-size="14.5" font-weight="700" fill="#0f172a">物理機制實證：為何 36.25°S 命中 Pleiades，而 OI 34.4°S 東偏？</text>')

    ovh = res["oscar_vs_hycom_20140308"]
    bval = res["buoy_validation_summary"]
    emp = res["empirical_gdp_forward"]
    lines = [
        ("1. 2014-03實測流場分化（HYCOM + OSCAR + CCMP V3.1）", "#0f172a", True),
        (f"   • 36.25°S,91.2°E 處於中尺度海脊鞍點：HYCOM u={ovh['36.25S']['hycom_uv_ms'][0]:+.3f}, v={ovh['36.25S']['hycom_uv_ms'][1]:+.3f} m/s", "#334155", False),
        ("     粒子滯留於 36.0°S, 91.4°E 附近，向北擴散雲與 GA PHR_1 (min 28 km, 21.2% <100 km)", "#047857", False),
        ("     及 PHR_4 (min 86 km / Flaperon 73 km / 3%風壓 61 km) 高度吻合！", "#047857", False),
        (f"   • 34.35°S,93.7°E 受反氣旋渦旋牽引向東漂移：03-23質心漂至 34.1°S, 95.0°E，", "#c2410c", False),
        ("     反而不及36.25°S接近 90.5°–91.3°E 的 Pleiades 目標 (min 145–228 km, 0% <100 km)。", "#c2410c", False),
        ("2. 歷史 409 枚 NOAA GDP 實證浮標獨立交叉驗證（d+15 對比 PHR_4）", "#0f172a", True),
        (f"   • 36.25°S 周邊實測浮標 (n={emp['Phase3_Core_36.25S']['n_all']}, 2–4月n={emp['Phase3_Core_36.25S']['n_feb_apr']})：min 29.6 km / med 234.4 km", "#334155", False),
        (f"   • 34.35°S 周邊實測浮標 (n={emp['UGIB_OI_34.35S']['n_all']}, 2–4月n={emp['UGIB_OI_34.35S']['n_feb_apr']})：min 10.1 km / med 332.9 km", "#334155", False),
        ("3. 模型真實基準誤差 & 44°S 衛星群判決", "#0f172a", True),
        (f"   • 同期 9 枚 2014-03 實時 GDP 浮標 23 天回測中位誤差：145.7–171.0 km (~6–7 km/day)", "#334155", False),
        ("   • 44°S 早期衛星物件 (DG 03-16 / 高分 03-18 / 法國MRSA 03-23) 距所有弧線漂流雲", "#b91c1c", False),
        ("     620–1,084 km 且逆CCMP南風 (v=+5~7 m/s)，證實為南大洋背景雜物/誤報！", "#b91c1c", False),
    ]
    for idx_l, (txt, col, bold) in enumerate(lines):
        fw = "700" if bold else "400"
        svg.append(f'<text x="{rx0+16}" y="{ry1+52+idx_l*19}" font-size="11.5" font-weight="{fw}" fill="{col}">{esc(txt)}</text>')

    svg.append('</svg>')
    render_svg_to_png("\n".join(svg), "fig12_phase6_march2014_forward_drift.png", W, H)


def make_fig13(res, p3, p4):
    W, H = 1400, 760
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    svg.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

    svg.append('<text x="34" y="34" font-size="20" font-weight="700" fill="#0f172a">圖13｜階段6 心理／人為因素、外部團隊路線對質與 A/B/C 三大劇本綜合判決矩陣</text>')
    svg.append('<text x="34" y="56" font-size="12.5" fill="#475569">整合證據：MSIR 2018 飛行員/電氣紀錄、FS9 2014-02-02模擬軌跡、UGIB/Iannello/CSIRO/Blelly、OI 2018 &amp; 2025-26 已掃描區與階段1-5實測</text>')

    # Top-Left: Scenario A/B/C 5-pillar grouped comparison
    lx0, ly0, lw, lh = 34, 78, 650, 385
    svg.append(f'<rect x="{lx0}" y="{ly0}" width="{lw}" height="{lh}" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>')
    svg.append(f'<text x="{lx0+16}" y="{ly0+26}" font-size="14.5" font-weight="700" fill="#0f172a">三大劇本五維證據一致性評分（0.0 – 1.0，多維幾何聯合後驗）</text>')

    sc_list = [
        ("Scenario_A_Incapacitation_Core36", "劇本A：全員失能/幽靈機 (36.0-36.5°S)", "#64748b"),
        ("Scenario_B_Deliberate_Then_AP", "劇本B：人為轉向後AP巡航 (36.0-36.5°S)", "#059669"),
        ("Scenario_C_Active_Pilot_To_End", "劇本C：全程手控至終點 (34.2-34.5/35.6°S)", "#ea580c"),
    ]
    pillars = [
        ("1_Inmarsat_BTO_BFO", "Inmarsat 物理擬合"),
        ("2_Fuel_IGRA2_Endurance", "B777+IGRA2 燃油極限"),
        ("3_Behavioral_HumanFactors", "心理/行為/FS9一致性"),
        ("4_Drift_Mar2014_WIO2015", "2014-03與WIO漂流"),
        ("5_Search_Nondetection", "未被搜獲物理合理性"),
    ]
    bx0 = lx0 + 165
    bw = lw - 220
    for pi, (pk, plabel) in enumerate(pillars):
        py_base = ly0 + 54 + pi * 56
        svg.append(f'<text x="{lx0+16}" y="{py_base+24}" font-size="12" font-weight="700" fill="#1e293b">{esc(plabel)}</text>')
        for si, (sk, slbl, scol) in enumerate(sc_list):
            val = res["scenarios"][sk]["pillars"][pk]["score"]
            by = py_base + si * 15
            w_bar = val * bw
            svg.append(f'<rect x="{bx0}" y="{by}" width="{w_bar:.1f}" height="11" rx="2" fill="{scol}" opacity="0.88"/>')
            svg.append(f'<text x="{bx0+w_bar+6:.1f}" y="{by+10}" font-size="10.5" font-weight="700" fill="{scol}">{val:.2f}</text>')

    # Legend + Joint Odds Box at bottom of Top-Left
    ly_leg = ly0 + 340
    for si, (sk, slbl, scol) in enumerate(sc_list):
        odds = res["scenarios"][sk]["relative_odds_pct"]
        gm = res["scenarios"][sk]["geom_joint_score"]
        xx = lx0 + 16 + si * 212
        svg.append(f'<rect x="{xx}" y="{ly_leg}" width="12" height="12" rx="2" fill="{scol}"/>')
        svg.append(f'<text x="{xx+17}" y="{ly_leg+10}" font-size="11" font-weight="700" fill="#0f172a">{slbl.split("：")[0]}: 佔比 {odds:.1f}%</text>')
        svg.append(f'<text x="{xx+17}" y="{ly_leg+26}" font-size="10.5" fill="#475569">幾何均分 {gm:.3f}</text>')

    # Top-Right: Along-Arc Corridor Comparison (33.5S..38.0S vs Cross-Arc Offset -60..+60 NM)
    rx0, ry0, rw, rh = 708, 78, 658, 385
    svg.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>')
    svg.append(f'<text x="{rx0+16}" y="{ry0+26}" font-size="14.5" font-weight="700" fill="#0f172a">第7弧線各團隊熱點 vs 歷次掃描帶分布 (33.5°S – 38.0°S)</text>')
    svg.append(f'<text x="{rx0+16}" y="{ry0+45}" font-size="11.5" fill="#475569">橫軸：距第7弧線法向距離 (-60 ~ +60 NM)；縱軸：第7弧線交點緯度</text>')

    cx0, cy0, cw, ch = rx0 + 68, ry0 + 64, rw - 98, rh - 104
    svg.append(f'<rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="#ffffff" stroke="#cbd5e1"/>')

    def cpx(nm):
        return cx0 + (nm + 60.0) / 120.0 * cw

    def cpy(lat_s):  # lat_s positive south 33.5..38.0
        return cy0 + (lat_s - 33.5) / 4.5 * ch

    # Search coverage bands
    # 1. ATSB 2014-17 (+-25 NM, 35.2S..38.0S)
    svg.append(f'<rect x="{cpx(-25):.1f}" y="{cpy(35.2):.1f}" width="{cpx(25)-cpx(-25):.1f}" height="{cpy(38.0)-cpy(35.2):.1f}" fill="#94a3b8" opacity="0.22" stroke="#64748b" stroke-width="1"/>')
    svg.append(f'<text x="{cpx(-23):.1f}" y="{cpy(37.75):.1f}" font-size="10.5" font-weight="700" fill="#475569">ATSB 2014-17 (±25 NM 含漏檢與U2/U3 160 km²盲區)</text>')

    # 2. OI 2018 (+-25 NM, 33.5S..35.6S)
    svg.append(f'<rect x="{cpx(-25):.1f}" y="{cpy(33.5):.1f}" width="{cpx(25)-cpx(-25):.1f}" height="{cpy(35.6)-cpy(33.5):.1f}" fill="#fb923c" opacity="0.18" stroke="#ea580c" stroke-width="1" stroke-dasharray="4,3"/>')
    svg.append(f'<text x="{cpx(-23):.1f}" y="{cpy(33.92):.1f}" font-size="10.5" font-weight="700" fill="#c2410c">OI 2018 (±25 NM 已搜過)</text>')

    # 3. OI 2025-27 (+-40 NM, 33.6S..35.8S approx 15,000 km2 active zone)
    svg.append(f'<rect x="{cpx(-40):.1f}" y="{cpy(33.6):.1f}" width="{cpx(40)-cpx(-40):.1f}" height="{cpy(35.8)-cpy(33.6):.1f}" fill="none" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="6,3"/>')
    svg.append(f'<text x="{cpx(39):.1f}" y="{cpy(33.82):.1f}" font-size="10.5" font-weight="700" text-anchor="end" fill="#b91c1c">OI 2025-27 1.5萬km²合約區</text>')

    # 4. Our Phase 3-6 Core 36.0-36.5S (+-25 NM)
    svg.append(f'<rect x="{cpx(-28):.1f}" y="{cpy(36.0):.1f}" width="{cpx(28)-cpx(-28):.1f}" height="{cpy(36.5)-cpy(36.0):.1f}" fill="#10b981" opacity="0.28" stroke="#059669" stroke-width="2"/>')
    svg.append(f'<text x="{cpx(-26):.1f}" y="{cpy(36.28):.1f}" font-size="10.5" font-weight="700" text-anchor="start" fill="#065f46">36.0–36.5°S 核心帶</text>')

    # Grid lines
    for nm in (-40, -25, 0, 25, 40):
        x = cpx(nm)
        col = "#0f172a" if nm == 0 else "#e2e8f0"
        sw = "1.5" if nm == 0 else "0.8"
        svg.append(f'<line x1="{x:.1f}" y1="{cy0}" x2="{x:.1f}" y2="{cy0+ch}" stroke="{col}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{x:.1f}" y="{cy0+ch+16}" font-size="10.5" text-anchor="middle" fill="#64748b">{nm:+d} NM</text>')
    for ls in (34.0, 34.5, 35.0, 35.5, 36.0, 36.5, 37.0, 37.5, 38.0):
        y = cpy(ls)
        svg.append(f'<line x1="{cx0}" y1="{y:.1f}" x2="{cx0+cw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="0.8"/>')
        svg.append(f'<text x="{cx0-7}" y="{y+4:.1f}" font-size="10.5" text-anchor="end" fill="#64748b">{ls:.1f}°S</text>')

    # External points: (lat_s, nm, col, txt, dx, dy, anchor)
    pts_ext = [
        (34.234, 0.0, "#ea580c", "UGIB 2020 (34.23°S)", 8, 4, "start"),
        (34.53, 18.0, "#dc2626", "Iannello HPA (34.53°S, +18 NM陡坡)", 8, 4, "start"),
        (35.495, 16.0, "#b91c1c", "OI ROV 2026-01 (35.50°S)", -8, -5, "end"),
        (35.60, 33.0, "#0284c7", "CSIRO (35.6°S, 92.8°E)", 8, -4, "start"),
        (35.70, 44.0, "#7c3aed", "Marchand-Blelly (35.5–35.9°S, 93.0°E)", -8, 13, "end"),
        (36.25, 0.0, "#059669", "階段3-5 U2/U3雙盲區+高斜率核 (P=38.6%)", 8, 4, "start"),
        (37.50, 0.0, "#4f46e5", "南翼備案 37.5°S (S7/U5)", 8, 4, "start"),
    ]
    for ls, nm, col, txt, dx, dy, anc in pts_ext:
        x, y = cpx(nm), cpy(ls)
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" stroke="#ffffff" stroke-width="1.3"/>')
        svg.append(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" font-size="10" font-weight="700" text-anchor="{anc}" fill="{col}">{esc(txt)}</text>')

    # Bottom Confrontation Panel: Fatal Flaws & Decisive Bet
    bx_bot, by_bot, bw_bot, bh_bot = 34, 480, 1332, 256
    svg.append(f'<rect x="{bx_bot}" y="{by_bot}" width="{bw_bot}" height="{bh_bot}" rx="8" fill="#0f172a"/>')
    svg.append(f'<text x="{bx_bot+22}" y="{by_bot+30}" font-size="15.5" font-weight="700" fill="#f8fafc">階段6 終極對決與自我批判：兩大核心區的「致命弱點」與唯一突破性優先下注建議</text>')

    # Left subbox: 36.0-36.5S
    svg.append(f'<rect x="{bx_bot+20}" y="{by_bot+46}" width="636" height="192" rx="6" fill="#1e293b" stroke="#10b981" stroke-width="1.5"/>')
    svg.append(f'<text x="{bx_bot+36}" y="{by_bot+70}" font-size="13.5" font-weight="700" fill="#34d399">選項一：36.0°S–36.5°S 本研究物理最佳解（劇本B：人為轉向→AP飛至油盡，相對勝率 74.1%）</text>')
    l_txt = [
        "• 物理與漂流優勢：直飛 FL390 燃油精準於 00:11–00:19 雙發熄火；HYCOM+CCMP 實測證實 36.25°S 雲",
        "  21.2% 命中 GA Pleiades PHR_1 (<100 km) 並於 73 km 內觸及 PHR_4；WIO 409 GDP 抵達中位誤差 +45天。",
        "• 心理一致性：完美解釋 IGARI 精準斷訊、Penang 繞飛、18:25 SDU 重連及 2014-02-02 FS9 南印度洋測試，",
        "  且不需假設人員清醒等待 7 小時後再做複雜受控迫降（00:19:37 -2 Hz 急墜支持失控俯衝／襟翼收起）。",
        "• 致命弱點：ATSB 2014–17 已掃過 ±25 NM，須依賴 U2/U3 160 km² 盲區或 13.5–24.6% 陡坡/水聲雜訊漏檢。",
    ]
    for i, t in enumerate(l_txt):
        col = "#fca5a5" if "致命弱點" in t else "#e2e8f0"
        svg.append(f'<text x="{bx_bot+36}" y="{by_bot+96+i*25}" font-size="11.5" fill="{col}">{esc(t)}</text>')

    # Right subbox: 34.2-34.5S
    svg.append(f'<rect x="{bx_bot+676}" y="{by_bot+46}" width="636" height="192" rx="6" fill="#1e293b" stroke="#fb923c" stroke-width="1.5"/>')
    svg.append(f'<text x="{bx_bot+692}" y="{by_bot+70}" font-size="13.5" font-weight="700" fill="#fdba74">選項二：34.2°S–34.5°S OI 2025–27 北翼核心（劇本C：全程手控／額外繞飛，相對勝率 14.3%）</text>')
    r_txt = [
        "• 外部團隊理由：CSIRO 西澳零衝岸率極高、WIO 留尼旺中位誤差極精準 (-2天)、RNZAF 5809 較近 (138 km)，",
        "  加上 OI 2025–27 採 US$70M「找不到不收費」合約，商業上優先掃描「從未被 ATSB 完整覆蓋」的北段。",
        "• 致命弱點 (三重壓力測試顯示)：(1) 等速 M1 χ² 高達 105–131；(2) IGRA2 直飛油量於 00:19 短缺 690–884 kg，",
        "  必須額外依賴蘇門答臘盤旋耗油或 +2σ 樂觀油量；(3) 實測海流 03-23 東偏 95°E 反離 Pleiades PHR_4；",
        "  且 OI 2018 (±25 NM) 與 2025–26 (7,571 km²) 掃完大半仍無所獲，僅剩 Iannello 22° 陡坡 (30.5 km²) 或 ±70 NM 外緣。",
    ]
    for i, t in enumerate(r_txt):
        col = "#fca5a5" if "致命弱點" in t else "#e2e8f0"
        svg.append(f'<text x="{bx_bot+692}" y="{by_bot+96+i*25}" font-size="11.5" fill="{col}">{esc(t)}</text>')

    svg.append('</svg>')
    render_svg_to_png("\n".join(svg), "fig13_phase6_scenarios_and_oi_confrontation.png", W, H)


def main():
    res = json.load(open(os.path.join(BASE_DIR, "results/phase6_results.json")))
    tracks = json.load(open(os.path.join(BASE_DIR, "data/phase3_drifters/all_tracks_compact.json")))
    p3 = json.load(open(os.path.join(BASE_DIR, "results/stress_test3_results.json")))
    p4 = json.load(open(os.path.join(BASE_DIR, "results/phase4_results.json")))
    make_fig12(res, tracks)
    make_fig13(res, p3, p4)


if __name__ == "__main__":
    main()
