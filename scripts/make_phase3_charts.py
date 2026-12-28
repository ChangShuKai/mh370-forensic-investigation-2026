#!/usr/bin/env python3
"""
Render 3 publication-grade Phase 3 SVG -> 2x PNG charts into the Artifact Directory
using pure Python SVG generation + headless Google Chrome.
"""
import json
import math
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART_DIR = os.path.join(BASE_DIR, "figures")
SCRATCH_DIR = "/tmp/mh370_chart_render"
os.makedirs(SCRATCH_DIR, exist_ok=True)


def render_svg_to_png(svg_str, png_name, w=1280, h=640):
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


def make_fig5():
    s1 = json.load(open(os.path.join(BASE_DIR, "results", "stress_test1_results.json")))
    s2 = json.load(open(os.path.join(BASE_DIR, "results", "stress_test2b_results.json")))["bins"]

    W, H = 1280, 640
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append('<text x="640" y="34" text-anchor="middle" font-size="20" font-weight="700" fill="#0f172a">Phase 3 Stress Tests 1 &amp; 2: Variable-Speed Maneuver χ² Collapse &amp; B777-200ER Fuel Exhaustion Envelope</text>')
    parts.append('<text x="640" y="56" text-anchor="middle" font-size="13" fill="#475569">IGRA2 Measured Upper-Air Winds/Temp (2014-03-07/08) + 9M-MRO Trent 892 Calibrated Fuel Model (49,100 kg @ KLIA)</text>')

    # --- LEFT PANEL: M1 vs M2 vs M3 chi^2 ---
    lx0, ly0, lw, lh = 75, 95, 520, 445
    parts.append(f'<rect x="{lx0}" y="{ly0}" width="{lw}" height="{lh}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    parts.append(f'<text x="{lx0+lw/2}" y="{ly0-12}" text-anchor="middle" font-size="15" font-weight="700" fill="#1e293b">A. 15-Point Inmarsat χ² Across Target Corridors (M1 → M3)</text>')

    targets = ["-34.234", "-34.5", "-35.5", "-36.5", "-37.0", "-37.5", "-38.5"]
    labels = ["34.23°S", "34.5°S", "35.5°S", "36.5°S", "37.0°S", "37.5°S", "38.5°S"]
    # Y-scale: log-like or broken/sqrt? Actually sqrt scale [0..140] shows BOTH 130.7 AND 3.5-17.2 crystal clearly!
    y_max_val = 140.0
    def ly_map(v):
        frac = math.sqrt(max(0.0, min(v, y_max_val)) / y_max_val)
        return ly0 + lh - 40 - frac * (lh - 70)

    for gv in (0, 5, 10, 20, 40, 80, 130):
        yy = ly_map(gv)
        parts.append(f'<line x1="{lx0+45}" y1="{yy:.1f}" x2="{lx0+lw-15}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{lx0+38}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#64748b">{gv}</text>')

    # Acceptable 95% chi^2 threshold (~15-18 for 10 DOF)
    y_thr = ly_map(16.9)
    parts.append(f'<line x1="{lx0+45}" y1="{y_thr:.1f}" x2="{lx0+lw-15}" y2="{y_thr:.1f}" stroke="#16a34a" stroke-dasharray="5,4" stroke-width="1.5"/>')
    parts.append(f'<text x="{lx0+lw-18}" y="{y_thr-20:.1f}" text-anchor="end" font-size="10.5" font-weight="600" fill="#15803d">95% DOF=9 Threshold (χ²≈16.9)</text>')
    parts.append(f'<text x="{lx0+16}" y="{ly0+lh/2}" transform="rotate(-90 {lx0+16},{ly0+lh/2})" text-anchor="middle" font-size="12" fill="#334155">15-Point Inmarsat χ² (√ scale)</text>')

    n_grp = len(targets)
    grp_w = (lw - 70) / n_grp
    colors = [("M1", "#dc2626", "M1: 2-Leg Const GS (Baseline)"),
              ("M2", "#2563eb", "M2: Pre-19:41 Maneuver + Wind/LRC"),
              ("M3", "#059669", "M3: 1-Step Speed/FL/Trk Relaxed")]
    for gi, (tk, lb) in enumerate(zip(targets, labels)):
        cx = lx0 + 50 + (gi + 0.5) * grp_w
        parts.append(f'<text x="{cx:.1f}" y="{ly0+lh-15}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1e293b">{lb}</text>')
        bw = grp_w * 0.25
        for mi, (mk, col, _) in enumerate(colors):
            val = s1[tk][mk]["chi2"]
            bx = cx + (mi - 1) * (bw + 2) - bw / 2
            by = ly_map(val)
            y0 = ly_map(0)
            bh = max(2.0, y0 - by)
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" opacity="0.88" rx="2"/>')
            parts.append(f'<text x="{bx+bw/2:.1f}" y="{by-4:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="{col}">{val:.1f}</text>')

    # Legend inside left panel top right
    leg_x, leg_y = lx0 + 255, ly0 + 18
    parts.append(f'<rect x="{leg_x}" y="{leg_y}" width="250" height="66" fill="#ffffff" stroke="#cbd5e1" rx="4" opacity="0.95"/>')
    for idx, (_, col, desc) in enumerate(colors):
        yy = leg_y + 16 + idx * 19
        parts.append(f'<rect x="{leg_x+10}" y="{yy-9}" width="12" height="12" fill="{col}" rx="2"/>')
        parts.append(f'<text x="{leg_x+28}" y="{yy+1}" font-size="11" fill="#1e293b">{esc(desc)}</text>')

    # --- RIGHT PANEL: Fuel Exhaustion Time vs Latitude ---
    rx0, ry0, rw, rh = 655, 95, 560, 445
    parts.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    parts.append(f'<text x="{rx0+rw/2}" y="{ry0-12}" text-anchor="middle" font-size="15" font-weight="700" fill="#1e293b">B. B777-200ER Predicted Fuel Exhaustion Time (UTC)</text>')

    # X axis: -28.0 to -39.5; Y axis: 00:05 to 00:55 UTC (minutes relative to 00:00 UTC: 5 to 55 min)
    def rx_map(lat):
        frac = (-28.0 - lat) / 11.5
        return rx0 + 55 + frac * (rw - 80)

    def ry_map(mins_after_0000):
        frac = (mins_after_0000 - 4.0) / 52.0
        return ry0 + rh - 40 - max(0.0, min(1.0, frac)) * (rh - 70)

    # Shaded target fuel exhaustion window: 00:11:00 to 00:21:00 (11 to 21 min)
    y_hi = ry_map(21.0)
    y_lo = ry_map(11.0)
    parts.append(f'<rect x="{rx0+55}" y="{y_hi:.1f}" width="{rw-80}" height="{y_lo-y_hi:.1f}" fill="#bbf7d0" opacity="0.55"/>')
    y_nom = ry_map(17.5)
    parts.append(f'<line x1="{rx0+55}" y1="{y_nom:.1f}" x2="{rx0+rw-25}" y2="{y_nom:.1f}" stroke="#15803d" stroke-width="1.8" stroke-dasharray="6,3"/>')
    parts.append(f'<text x="{rx0+62}" y="{y_lo+14:.1f}" font-size="10.5" font-weight="700" fill="#166534">Observed Exhaustion Window (00:11–00:19:29Z)</text>')

    for m_tick in (10, 20, 30, 40, 50):
        yy = ry_map(m_tick)
        parts.append(f'<line x1="{rx0+55}" y1="{yy:.1f}" x2="{rx0+rw-25}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{rx0+48}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#64748b">00:{m_tick:02d}</text>')
    for lt in (-28, -30, -32, -34, -36, -37, -38, -39):
        xx = rx_map(lt)
        parts.append(f'<line x1="{xx:.1f}" y1="{ry0+25}" x2="{xx:.1f}" y2="{ry0+rh-40}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ry0+rh-20}" text-anchor="middle" font-size="11" fill="#1e293b">{abs(lt)}°S</text>')

    parts.append(f'<text x="{rx0+16}" y="{ry0+rh/2}" transform="rotate(-90 {rx0+16},{ry0+rh/2})" text-anchor="middle" font-size="12" fill="#334155">Flameout Time (UTC on 2014-03-08)</text>')

    def fe_to_min(s):
        hh, mm, ss = [int(p) for p in s.split(":")]
        return hh * 60 + mm + ss / 60.0

    bins_sorted = sorted(s2.keys(), key=lambda k: -float(k))
    pts_dir, pts_any = [], []
    for kb in bins_sorted:
        b = float(kb)
        m_dir = fe_to_min(s2[kb]["best_direct"]["fe_utc"])
        m_any = fe_to_min(s2[kb]["best_any"]["fe_utc"])
        pts_dir.append((rx_map(b), ry_map(m_dir), b, s2[kb]["best_direct"]["mach"], m_dir))
        pts_any.append((rx_map(b), ry_map(m_any), b, s2[kb]["best_any"]["mach"], m_any))

    d_dir = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y, *_ in pts_dir)
    d_any = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y, *_ in pts_any)
    parts.append(f'<path d="{d_any}" fill="none" stroke="#f59e0b" stroke-width="2.5" stroke-dasharray="6,4"/>')
    parts.append(f'<path d="{d_dir}" fill="none" stroke="#1d4ed8" stroke-width="3"/>')
    for x, y, b, m, mv in pts_dir:
        col = "#dc2626" if m > 0.865 else "#1d4ed8"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{col}" stroke="#fff" stroke-width="1"/>')
    for x, y, b, m, mv in pts_any:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#d97706"/>')

    # Clean non-overlapping annotations
    parts.append(f'<text x="{rx_map(-34.5)+12:.1f}" y="{ry_map(31.0)-8:.1f}" text-anchor="start" font-size="10.5" font-weight="600" fill="#1d4ed8">34.5°S Direct: +1,023 kg (00:31Z)</text>')
    parts.append(f'<text x="{rx_map(-33.5):.1f}" y="{ry_map(13.5)+2:.1f}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#b45309">29m Sumatra Loiter: ~00:18Z</text>')
    parts.append(f'<text x="{rx_map(-37.5):.1f}" y="{ry_map(23.5):.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#15803d">36.0–38.5°S Direct Hits Window</text>')
    parts.append(f'<text x="{rx_map(-39.3)-8:.1f}" y="{ry_map(7.5):.1f}" text-anchor="end" font-size="10.5" font-weight="700" fill="#dc2626">≥39°S: Starves &amp; &gt;M0.87</text>')

    rleg_x, rleg_y = rx0 + 230, ry0 + 18
    parts.append(f'<rect x="{rleg_x}" y="{rleg_y}" width="315" height="52" fill="#ffffff" stroke="#cbd5e1" rx="4" opacity="0.95"/>')
    parts.append(f'<line x1="{rleg_x+10}" y1="{rleg_y+18}" x2="{rleg_x+36}" y2="{rleg_y+18}" stroke="#1d4ed8" stroke-width="3"/>')
    parts.append(f'<text x="{rleg_x+44}" y="{rleg_y+22}" font-size="11" fill="#1e293b">Direct Early Turn (No Holding, Nominal PDA)</text>')
    parts.append(f'<line x1="{rleg_x+10}" y1="{rleg_y+37}" x2="{rleg_x+36}" y2="{rleg_y+37}" stroke="#f59e0b" stroke-width="2.5" stroke-dasharray="6,4"/>')
    parts.append(f'<text x="{rleg_x+44}" y="{rleg_y+41}" font-size="11" fill="#1e293b">With Pre-19:41 FL150 Loiter + Packs-Off Allowed</text>')

    parts.append('<text x="640" y="612" text-anchor="middle" font-size="11.5" fill="#475569">Key Takeaway: Relaxing pre-19:41 maneuvers + winds removes the χ² gap at 34.5°S, yet direct fuel conservation strictly favors 36.0°S–38.5°S.</text>')
    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig5_maneuver_chi2_and_fuel.png", W, H)


def make_fig6():
    s3 = json.load(open(os.path.join(BASE_DIR, "results", "stress_test3_results.json")))
    exp1 = s3["exp1_sonar_only"]
    brk = s3["breakdown_pm15"]

    W, H = 1280, 640
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append('<text x="640" y="34" text-anchor="middle" font-size="20" font-weight="700" fill="#0f172a">Phase 3 Stress Test 3 &amp; Joint Convergence: Sonar Miss-Rate Sensitivity &amp; Posterior Shift</text>')
    parts.append('<text x="640" y="56" text-anchor="middle" font-size="13" fill="#475569">Left: Pure Sonar Miss-Rate Crossover on Phase 1-2 Baseline | Right: Full 4-Test Convergence Shift (37.48°S → 36.0°S–36.5°S)</text>')

    # --- LEFT PANEL: Experiment 1 Miss-Rate Sweep ---
    lx0, ly0, lw, lh = 75, 95, 520, 445
    parts.append(f'<rect x="{lx0}" y="{ly0}" width="{lw}" height="{lh}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    parts.append(f'<text x="{lx0+lw/2}" y="{ly0-12}" text-anchor="middle" font-size="15" font-weight="700" fill="#1e293b">A. Baseline Posterior vs Sonar Terrain Miss Rate (p_miss)</text>')

    pms = [0.013, 0.03, 0.05, 0.10, 0.15, 0.20, 0.30]
    def lx_map(pm):
        return lx0 + 55 + ((pm - 0.01) / 0.30) * (lw - 85)
    def ly_map(pct):
        return ly0 + lh - 40 - (pct / 55.0) * (lh - 70)

    for pt in (0, 10, 20, 30, 40, 50):
        yy = ly_map(pt)
        parts.append(f'<line x1="{lx0+55}" y1="{yy:.1f}" x2="{lx0+lw-30}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{lx0+48}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#64748b">{pt}%</text>')
    for pm in (0.013, 0.05, 0.10, 0.15, 0.20, 0.30):
        xx = lx_map(pm)
        parts.append(f'<line x1="{xx:.1f}" y1="{ly0+25}" x2="{xx:.1f}" y2="{ly0+lh-40}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ly0+lh-20}" text-anchor="middle" font-size="11" fill="#1e293b">{pm*100:.1f}%</text>')
    parts.append(f'<text x="{lx0+lw/2}" y="{ly0+lh-3}" text-anchor="middle" font-size="11.5" fill="#475569">Assumed Miss Rate inside Scanned Area (p_miss)</text>')
    parts.append(f'<text x="{lx0+16}" y="{ly0+lh/2}" transform="rotate(-90 {lx0+16},{ly0+lh/2})" text-anchor="middle" font-size="12" fill="#334155">Posterior Probability (%)</text>')

    series = [("-37.5", "#dc2626", "37.5°S (2014-17 Gap #4 Blind Spot)"),
              ("-37.0", "#1d4ed8", "37.0°S (Pure Inmarsat Minimum)"),
              ("-36.5", "#059669", "36.5°S (Gap #3 + 20.6° Cliff)")]
    for bkey, col, _ in series:
        pts = [(lx_map(pm), ly_map(exp1[f"{pm:.3f}"]["probs"][bkey] * 100.0)) for pm in pms]
        d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="3"/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{col}" stroke="#fff" stroke-width="1"/>')

    # Crossover annotation around 8.5%
    x_co = lx_map(0.085)
    parts.append(f'<line x1="{x_co:.1f}" y1="{ly0+30}" x2="{x_co:.1f}" y2="{ly0+lh-40}" stroke="#64748b" stroke-dasharray="4,4"/>')
    parts.append(f'<text x="{x_co+6:.1f}" y="{ly0+46}" font-size="11" font-weight="700" fill="#334155">Crossover ≈ 8.5% miss:</text>')
    parts.append(f'<text x="{x_co+6:.1f}" y="{ly0+62}" font-size="11" fill="#1d4ed8">37.0°S overtakes 37.5°S</text>')

    lleg_x, lleg_y = lx0 + 235, ly0 + 305
    parts.append(f'<rect x="{lleg_x}" y="{lleg_y}" width="265" height="66" fill="#ffffff" stroke="#cbd5e1" rx="4" opacity="0.95"/>')
    for idx, (_, col, desc) in enumerate(series):
        yy = lleg_y + 16 + idx * 19
        parts.append(f'<line x1="{lleg_x+10}" y1="{yy-4}" x2="{lleg_x+32}" y2="{yy-4}" stroke="{col}" stroke-width="3"/>')
        parts.append(f'<text x="{lleg_x+38}" y="{yy}" font-size="11" fill="#1e293b">{esc(desc)}</text>')

    # --- RIGHT PANEL: Posterior Comparison Across Latitudes ---
    rx0, ry0, rw, rh = 655, 95, 560, 445
    parts.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    parts.append(f'<text x="{rx0+rw/2}" y="{ry0-12}" text-anchor="middle" font-size="15" font-weight="700" fill="#1e293b">B. Posterior Shift: Baseline vs Phase 3 Stress-Tested (p_miss=15%)</text>')

    sub = [r for r in brk if -39.5 <= r["lat_bin"] <= -32.0]
    sub.sort(key=lambda r: -r["lat_bin"])  # -32.0 down to -39.5

    def rx2_map(lat):
        return rx0 + 55 + ((-32.0 - lat) / 7.5) * (rw - 80)
    def ry2_map(pct):
        return ry0 + rh - 40 - (pct / 52.0) * (rh - 70)

    for pt in (0, 10, 20, 30, 40, 50):
        yy = ry2_map(pt)
        parts.append(f'<line x1="{rx0+55}" y1="{yy:.1f}" x2="{rx0+rw-25}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{rx0+48}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#64748b">{pt}%</text>')
    for lt in (-32, -33, -34, -35, -36, -37, -38, -39):
        xx = rx2_map(lt)
        parts.append(f'<line x1="{xx:.1f}" y1="{ry0+25}" x2="{xx:.1f}" y2="{ry0+rh-40}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ry0+rh-20}" text-anchor="middle" font-size="11" fill="#1e293b">{abs(lt)}°S</text>')
    parts.append(f'<text x="{rx0+16}" y="{ry0+rh/2}" transform="rotate(-90 {rx0+16},{ry0+rh/2})" text-anchor="middle" font-size="12" fill="#334155">Posterior Probability (%)</text>')

    # Shaded new convergence band 35.5-36.5S
    x_s1, x_s2 = rx2_map(-35.25), rx2_map(-36.75)
    parts.append(f'<rect x="{x_s1:.1f}" y="{ry0+25}" width="{x_s2-x_s1:.1f}" height="{rh-65}" fill="#dbeafe" opacity="0.5"/>')

    curves = [
        ("P_base_3pct", "#94a3b8", "2,2", "Phase 1-2 Baseline (37.5°S = 47.0%)"),
        ("P_2A_pm15", "#059669", "", "Phase 3 Regime 2A (Direct Fuel, 36.0°S=27.4%)"),
        ("P_2B_pm15", "#f59e0b", "5,3", "Phase 3 Regime 2B (Detour Allowed, 2014-17)"),
        ("P_2C_pm15", "#1d4ed8", "", "Phase 3 Regime 2C (+OI 2018-26, 36.0°S=22.2%)"),
    ]
    for key, col, dash, _ in curves:
        pts = [(rx2_map(r["lat_bin"]), ry2_map(r[key] * 100.0)) for r in sub]
        d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        sw = "3.2" if key == "P_2C_pm15" else "2.2"
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}"{da}/>')
        if key in ("P_2C_pm15", "P_base_3pct"):
            for x, y in pts:
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{col}"/>')

    parts.append(f'<text x="{0.5*(x_s1+x_s2):.1f}" y="{ry2_map(30.5):.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#1e40af">New Core (46.4%)</text>')
    parts.append(f'<text x="{rx2_map(-37.5)+8:.1f}" y="{ry2_map(47.0)+4:.1f}" text-anchor="start" font-size="10.5" font-weight="600" fill="#475569">37.5°S Old Peak (47.0%)</text>')

    rleg_x, rleg_y = rx0 + 62, ry0 + 18
    parts.append(f'<rect x="{rleg_x}" y="{rleg_y}" width="295" height="86" fill="#ffffff" stroke="#cbd5e1" rx="4" opacity="0.95"/>')
    for idx, (_, col, dash, desc) in enumerate(curves):
        yy = rleg_y + 18 + idx * 19
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<line x1="{rleg_x+10}" y1="{yy-4}" x2="{rleg_x+34}" y2="{yy-4}" stroke="{col}" stroke-width="2.6"{da}/>')
        parts.append(f'<text x="{rleg_x+40}" y="{yy}" font-size="10.8" fill="#1e293b">{esc(desc)}</text>')

    parts.append('<text x="640" y="612" text-anchor="middle" font-size="11.5" fill="#475569">Key Takeaway: 37.48°S, 90.12°E drops from 47.0% to 7.4%; peak shifts to 36.0°S–36.5°S (90.8°–91.6°E, 10% unscanned + 20–28° slopes).</text>')
    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig6_sonar_miss_rate_and_shift.png", W, H)


def make_fig7():
    s4 = json.load(open(os.path.join(BASE_DIR, "results", "stress_test4_results.json")))
    iqr = json.load(open(os.path.join(BASE_DIR, "results", "stress_test4_iqr.json")))

    W, H = 1280, 640
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append('<text x="640" y="34" text-anchor="middle" font-size="20" font-weight="700" fill="#0f172a">Phase 3 Stress Test 4: 409 Historical NOAA GDP Drifters (2000–2025) Empirical Landfall Verification</text>')
    parts.append('<text x="640" y="56" text-anchor="middle" font-size="13" fill="#475569">Survival-Adjusted (≥300d active) Western Indian Ocean Arrival Rates &amp; Transit-Time IQR vs Confirmed MH370 Debris Dates</text>')

    bands = [
        ("28-32S_North", "28–32°S (N=269, S=160)", "#64748b"),
        ("34.5S_UGIB", "34.5°S Band (N=225, S=147)", "#f59e0b"),
        ("36.5S_Mid", "36.5°S Band (N=148, S=104)", "#1d4ed8"),
        ("37.5S_South", "37.5°S Band (N=198, S=136)", "#dc2626"),
    ]

    # --- LEFT PANEL: Arrival Probabilities ---
    lx0, ly0, lw, lh = 75, 95, 520, 445
    parts.append(f'<rect x="{lx0}" y="{ly0}" width="{lw}" height="{lh}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    parts.append(f'<text x="{lx0+lw/2}" y="{ly0-12}" text-anchor="middle" font-size="15" font-weight="700" fill="#1e293b">A. Survival-Adjusted Arrival Probability by Target Zone</text>')

    cats = [("WIO (<60°E)", "wio_surv_pct"), ("Réunion", "Reunion"), ("Madagascar", "Madagascar"), ("Tanzania", "Tanzania"), ("Mozambique", "Mozambique")]
    def ly_map(pct):
        return ly0 + lh - 45 - (pct / 68.0) * (lh - 75)

    for pt in (0, 15, 30, 45, 60):
        yy = ly_map(pt)
        parts.append(f'<line x1="{lx0+50}" y1="{yy:.1f}" x2="{lx0+lw-15}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{lx0+44}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#64748b">{pt}%</text>')
    parts.append(f'<text x="{lx0+16}" y="{ly0+lh/2}" transform="rotate(-90 {lx0+16},{ly0+lh/2})" text-anchor="middle" font-size="12" fill="#334155">Arrival Share among ≥300d Buoys (%)</text>')

    gw = (lw - 70) / len(cats)
    for ci, (clab, ckey) in enumerate(cats):
        cx = lx0 + 55 + (ci + 0.5) * gw
        parts.append(f'<text x="{cx:.1f}" y="{ly0+lh-18}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1e293b">{esc(clab)}</text>')
        bw = gw * 0.19
        for bi, (bk, _, col) in enumerate(bands):
            val = s4[bk][ckey] if ckey == "wio_surv_pct" else s4[bk]["targets"][ckey]["pct_surv"]
            bx = cx + (bi - 1.5) * (bw + 1.5) - bw / 2
            by = ly_map(val)
            bh = max(1.5, ly_map(0) - by)
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" opacity="0.88" rx="1.5"/>')
            if val >= 4.0:
                parts.append(f'<text x="{bx+bw/2:.1f}" y="{by-3:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" fill="{col}">{val:.0f}</text>')

    lleg_x, lleg_y = lx0 + 255, ly0 + 18
    parts.append(f'<rect x="{lleg_x}" y="{lleg_y}" width="248" height="84" fill="#ffffff" stroke="#cbd5e1" rx="4" opacity="0.95"/>')
    for idx, (_, blab, col) in enumerate(bands):
        yy = lleg_y + 17 + idx * 19
        parts.append(f'<rect x="{lleg_x+10}" y="{yy-9}" width="12" height="12" fill="{col}" rx="2"/>')
        parts.append(f'<text x="{lleg_x+28}" y="{yy+1}" font-size="11" fill="#1e293b">{esc(blab)}</text>')

    # --- RIGHT PANEL: Transit-Time IQR vs Actual Discovery Days ---
    rx0, ry0, rw, rh = 655, 95, 560, 445
    parts.append(f'<rect x="{rx0}" y="{ry0}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    parts.append(f'<text x="{rx0+rw/2}" y="{ry0-12}" text-anchor="middle" font-size="15" font-weight="700" fill="#1e293b">B. Transit Time IQR (p25–Med–p75) vs Actual Discovery Days</text>')

    def rx_map(days):
        return rx0 + 100 + (days / 1200.0) * (rw - 125)

    for dtick in (0, 250, 500, 750, 1000):
        xx = rx_map(dtick)
        parts.append(f'<line x1="{xx:.1f}" y1="{ry0+25}" x2="{xx:.1f}" y2="{ry0+rh-40}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ry0+rh-20}" text-anchor="middle" font-size="11" fill="#64748b">{dtick} d</text>')
    parts.append(f'<text x="{rx0+rw/2+35}" y="{ry0+rh-3}" text-anchor="middle" font-size="11.5" fill="#475569">Days After Crossing 7th Arc Band</text>')

    tgts = [("Reunion", 508, "Réunion (508d)"), ("Mozambique", 690, "Mozambique (690d)"), ("Madagascar", 821, "Madagascar (821d)"), ("Tanzania", 835, "Tanzania (835d)")]
    row_h = (rh - 80) / len(tgts)
    for ti, (tk, act_d, tlab) in enumerate(tgts):
        y_top = ry0 + 35 + ti * row_h
        if ti > 0:
            parts.append(f'<line x1="{rx0+15}" y1="{y_top-4}" x2="{rx0+rw-15}" y2="{y_top-4}" stroke="#cbd5e1" stroke-dasharray="3,3"/>')
        parts.append(f'<text x="{rx0+12}" y="{y_top + row_h*0.42:.1f}" font-size="11.5" font-weight="700" fill="#0f172a">{esc(tlab)}</text>')
        # Vertical dashed actual discovery marker inside this band
        xa = rx_map(act_d)
        parts.append(f'<line x1="{xa:.1f}" y1="{y_top}" x2="{xa:.1f}" y2="{y_top+row_h-10}" stroke="#16a34a" stroke-width="2.2" stroke-dasharray="5,3"/>')
        for bi, (bk, _, col) in enumerate(bands):
            st = iqr[bk][tk]["all"]
            if not st:
                continue
            yy = y_top + 12 + bi * 19
            x25, xm, x75 = rx_map(st["p25"]), rx_map(st["med"]), rx_map(st["p75"])
            parts.append(f'<line x1="{x25:.1f}" y1="{yy:.1f}" x2="{x75:.1f}" y2="{yy:.1f}" stroke="{col}" stroke-width="3.2"/>')
            parts.append(f'<circle cx="{xm:.1f}" cy="{yy:.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="1"/>')
            parts.append(f'<text x="{x75+6:.1f}" y="{yy+3.5:.1f}" font-size="9.5" fill="{col}" font-weight="600">{st["med"]:.0f}d</text>')

    parts.append('<text x="640" y="612" text-anchor="middle" font-size="11.5" fill="#475569">Green Dashed Lines = Actual Confirmed MH370 Discovery Dates | 34.5°S matches Réunion (506 vs 508d) best; 36.5°S (+45d) improves over 37.5°S (+99d).</text>')
    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig7_expanded_gdp_drifters.png", W, H)


if __name__ == "__main__":
    make_fig5()
    make_fig6()
    make_fig7()
