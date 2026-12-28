#!/usr/bin/env python3
"""
Render Phase 5 publication-grade empirical sensor verification figures:
- fig10_phase5_mag_and_gnss_waveforms.png
- fig11_phase5_seis_sat_and_pleiades.png
"""

import base64
import io
import json
import math
import os
import subprocess
from datetime import datetime, timezone
from PIL import Image, ImageDraw

from phase5_mag_and_gnss import Crinex1Decoder, load_sp3, interp_sat_xyz, calc_ipp, LAM1, LAM2, TECU_PER_METER_GF, _detrend_arc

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


def make_fig10():
    mg = json.load(open(os.path.join(BASE_DIR, "results/phase5_mag_gnss_results.json")))
    mags = mg["magnetometers"]["stations"]
    gnss = mg["gnss_tec"]

    # Extract 1-sec magnetometer zoom 00:19:40 - 00:20:30 UTC (detrended around 00:19:40 mean)
    def load_mag_zoom(sta):
        pts = []
        with open(os.path.join(BASE_DIR, f"data/phase5/mag/{sta}_20140307_2d_1sec.txt")) as f:
            for ln in f:
                if ln.startswith("2014-03-08 00:19:4") or ln.startswith("2014-03-08 00:19:5") or ln.startswith("2014-03-08 00:20:"):
                    parts = ln.split()
                    sec = int(parts[1][3:5]) * 60 + int(parts[1][6:8])  # 19:40 = 1180 .. 20:30 = 1230
                    if 1180 <= sec <= 1230:
                        x, y = float(parts[3]), float(parts[4])
                        if abs(x) < 99990 and abs(y) < 99990:
                            pts.append((sec - 1180, math.hypot(x, y)))
        if not pts:
            return []
        m = sum(v for _, v in pts[:15]) / min(15, len(pts))
        return [(t, v - m) for t, v in pts]

    zoom_lrm = load_mag_zoom("LRM")
    zoom_kdu = load_mag_zoom("KDU")
    zoom_phu = load_mag_zoom("PHU")
    zoom_ams = load_mag_zoom("AMS")

    # Extract GNSS dVTEC arcs: NTUS G04 (17:45-19:35 UTC) vs YAR2 G12 (23:55-01:35 UTC) vs PERT G26 (23:55-01:35 UTC)
    orbits = load_sp3([os.path.join(BASE_DIR, "data/phase5/gnss/igs17825.sp3.Z"),
                       os.path.join(BASE_DIR, "data/phase5/gnss/igs17826.sp3.Z")])

    def get_dvtec_trace(sta, doy, sat, ta_s, tb_s):
        ta = datetime.fromisoformat(ta_s).timestamp()
        tb = datetime.fromisoformat(tb_s).timestamp()
        dec = Crinex1Decoder()
        rec_xyz, _, tr = dec.decode_file(os.path.join(BASE_DIR, f"data/phase5/gnss/{sta}{doy}0.14d.Z"), ta - 900, tb + 900)
        pts = tr.get(sat, [])
        arc = []
        for t_s, l1, l2, _ in pts:
            sz = interp_sat_xyz(orbits, sat, t_s)
            if not sz: continue
            ipp = calc_ipp(rec_xyz, sz)
            if not ipp: continue
            stec = (l1 * LAM1 - l2 * LAM2) * TECU_PER_METER_GF
            if arc and (t_s - arc[-1][0] > 90 or abs(stec - arc[-1][1]) > 2.5):
                arc = []
            arc.append((t_s, stec, ipp[2], ipp[0], ipp[1], ipp[3], 0))
        dt = _detrend_arc(arc, sat)
        return [((x[0] - ta) / 60.0, x[2]) for x in dt if ta <= x[0] <= tb]

    tr_ntus_g04 = get_dvtec_trace("ntus", "066", "G04", "2014-03-07T17:45:00+00:00", "2014-03-07T19:35:00+00:00")
    tr_pert_g26 = get_dvtec_trace("pert", "067", "G26", "2014-03-08T00:00:00+00:00", "2014-03-08T01:30:00+00:00")
    tr_yar2_g12 = get_dvtec_trace("yar2", "067", "G12", "2014-03-08T00:00:00+00:00", "2014-03-08T01:30:00+00:00")

    W, H = 1400, 760
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append('<text x="36" y="34" font-size="20" font-weight="700" fill="#0f172a">Phase 5 實測原始波形（一）：INTERMAGNET 1 Hz 地磁脈衝與 IGS 30 秒雙頻 GNSS-TEC</text>')
    parts.append('<text x="36" y="56" font-size="12.5" fill="#475569">時間區間：2014-03-07 16:00 – 2014-03-08 02:00 UTC ｜ 涵蓋 17:20–19:41 轉折期與 00:11–00:35 終端撞擊期</text>')

    # Panel A (Top Left): 10-hour Magnetometer stacked envelopes (AMS, GNG, LRM, KDU, PHU)
    ax, ay, aw, ah = 66, 94, 780, 290
    parts.append(f'<text x="{ax}" y="{ay-11}" font-size="13.5" font-weight="700" fill="#1e293b">(A) 1 Hz 地磁水平分量 ΔH 實測序列（16:00–02:00 UTC）與跨洲同步 Pi2 微脈動</text>')
    parts.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#f8fafc" stroke="#cbd5e1"/>')
    px0, py0, pw, ph = ax + 68, ay + 18, aw - 88, ah - 48
    # Highlight Turn and Impact windows
    xt1 = px0 + (80 / 600.0) * pw
    xt2 = px0 + (221 / 600.0) * pw
    xi1 = px0 + (491 / 600.0) * pw
    xi2 = px0 + (515 / 600.0) * pw
    parts.append(f'<rect x="{xt1:.1f}" y="{py0}" width="{xt2-xt1:.1f}" height="{ph}" fill="#fef3c7" fill-opacity="0.75"/>')
    parts.append(f'<rect x="{xi1:.1f}" y="{py0}" width="{xi2-xi1:.1f}" height="{ph}" fill="#fee2e2" fill-opacity="0.85"/>')
    parts.append(f'<text x="{(xt1+xt2)/2:.1f}" y="{py0+13}" font-size="9.5" text-anchor="middle" font-weight="700" fill="#92400e">17:20–19:41 轉折</text>')
    parts.append(f'<text x="{(xi1+xi2)/2:.1f}" y="{py0+13}" font-size="9.5" text-anchor="middle" font-weight="700" fill="#991b1b">00:19 撞擊</text>')

    for hr_i in range(0, 11, 2):
        xx = px0 + (hr_i * 60 / 600.0) * pw
        parts.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0+ph}" stroke="#e2e8f0"/>')
        lbl_h = (16 + hr_i) % 24
        parts.append(f'<text x="{xx:.1f}" y="{py0+ph+15}" font-size="10" text-anchor="middle" fill="#475569">{lbl_h:02d}:00</text>')

    sta_list = [
        ("AMS", "AMS (1,226km)", "#0284c7"),
        ("GNG", "GNG (2,318km)", "#2563eb"),
        ("LRM", "LRM (2,699km)", "#7c3aed"),
        ("KDU", "KDU (4,871km)", "#059669"),
        ("PHU", "PHU (6,554km)", "#dc2626"),
    ]
    lane_h = ph / len(sta_list)
    for si, (sk, slbl, scol) in enumerate(sta_list):
        ymid = py0 + (si + 0.5) * lane_h
        parts.append(f'<line x1="{px0}" y1="{ymid:.1f}" x2="{px0+pw}" y2="{ymid:.1f}" stroke="#cbd5e1" stroke-dasharray="2,3"/>')
        parts.append(f'<text x="{px0-6}" y="{ymid+3:.1f}" font-size="9.5" font-weight="600" text-anchor="end" fill="{scol}">{slbl}</text>')
        arr = mags[sk]["min_peak_hp_1600_0200"]
        pts_m = []
        for m_i, val in enumerate(arr):
            if val is None: continue
            xx = px0 + (m_i / 600.0) * pw
            yy = ymid - max(-1.2, min(1.2, val)) / 1.4 * (lane_h * 0.44)
            pts_m.append(f"{xx:.1f},{yy:.1f}")
        parts.append(f'<polyline points="{" ".join(pts_m)}" fill="none" stroke="{scol}" stroke-width="1.2"/>')

    # Panel B (Top Right): 1-sec synchronous zoom at 00:20:08Z + Biot-Savart sensitivity box
    bx, by, bw, bh = 885, 94, 480, 290
    parts.append(f'<text x="{bx}" y="{by-11}" font-size="13.5" font-weight="700" fill="#1e293b">(B) 00:19:40–00:20:30 秒級同步檢定（否證局部機骸訊號）</text>')
    parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#f8fafc" stroke="#cbd5e1"/>')
    zx0, zy0, zw, zh = bx + 48, by + 20, bw - 68, bh - 110
    for ynt in [-0.4, 0.0, 0.4, 0.8]:
        yy = zy0 + zh - ((ynt + 0.5) / 1.4) * zh
        parts.append(f'<line x1="{zx0}" y1="{yy:.1f}" x2="{zx0+zw}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{zx0-6}" y="{yy+3.5:.1f}" font-size="9.5" text-anchor="end" fill="#475569">{ynt:+.1f} nT</text>')
    for ts_s, tlbl in [(0, "00:19:40"), (15, "00:19:55"), (28, "00:20:08"), (40, "00:20:20"), (50, "00:20:30")]:
        xx = zx0 + (ts_s / 50.0) * zw
        parts.append(f'<line x1="{xx:.1f}" y1="{zy0}" x2="{xx:.1f}" y2="{zy0+zh}" stroke="{"#dc2626" if ts_s==28 else "#e2e8f0"}" stroke-dasharray="{"4,3" if ts_s==28 else "none"}"/>')
        parts.append(f'<text x="{xx:.1f}" y="{zy0+zh+14}" font-size="9.5" text-anchor="middle" fill="#334155">{tlbl}</text>')

    for zdata, zcol, zlbl in [(zoom_ams, "#0284c7", "AMS 1,226km"), (zoom_lrm, "#7c3aed", "LRM 2,699km"), (zoom_kdu, "#059669", "KDU 4,871km"), (zoom_phu, "#dc2626", "PHU 6,554km")]:
        zpts = [f"{zx0 + (t/50.0)*zw:.1f},{zy0 + zh - ((max(-0.45,min(0.85,v))+0.5)/1.4)*zh:.1f}" for t, v in zdata]
        parts.append(f'<polyline points="{" ".join(zpts)}" fill="none" stroke="{zcol}" stroke-width="1.8"/>')

    # Legend in Panel B
    lx_z = zx0 + 8
    for i, (_, zcol, zlbl) in enumerate([(zoom_ams, "#0284c7", "AMS (近場, 1.8σ)"), (zoom_lrm, "#7c3aed", "LRM (4.8σ)"), (zoom_kdu, "#059669", "KDU (4.9σ)"), (zoom_phu, "#dc2626", "PHU 越南 (4.9σ)")]):
        parts.append(f'<line x1="{lx_z + (i%2)*195}" y1="{zy0+10+(i//2)*14}" x2="{lx_z + (i%2)*195 + 14}" y2="{zy0+10+(i//2)*14}" stroke="{zcol}" stroke-width="2.2"/>')
        parts.append(f'<text x="{lx_z + (i%2)*195 + 18}" y="{zy0+13.5+(i//2)*14}" font-size="9.5" fill="#1e293b">{zlbl}</text>')

    # Biot-Savart Sensitivity Box at bottom of Panel B
    parts.append(f'<rect x="{bx+12}" y="{by+bh-74}" width="{bw-24}" height="64" fill="#fff1f2" stroke="#fda4af" rx="4"/>')
    parts.append(f'<text x="{bx+22}" y="{by+bh-55}" font-size="11" font-weight="700" fill="#9f1239">物理靈敏度否證（Biot-Savart 偶極上限 M = 10⁵ A·m²）：</text>')
    parts.append(f'<text x="{bx+22}" y="{by+bh-38}" font-size="10.2" fill="#1e293b">• 正上方 10 km：ΔB = 2.0×10⁻⁵ nT（僅為 AMS 雜訊 0.1605 nT 的 0.012%）</text>')
    parts.append(f'<text x="{bx+22}" y="{by+bh-21}" font-size="10.2" fill="#1e293b">• AMS 實距 1,226 km：ΔB = 1.09×10⁻¹¹ nT（低於雜訊 10 個數量級）；00:20:08 係越-澳同步 Pi2</text>')

    # Panel C (Bottom Left): GNSS-TEC Comparison (Mid-lat PERT/YAR2 quiet vs Equatorial NTUS Plasma Bubble)
    cx, cy, cw, ch = 66, 434, 780, 290
    parts.append(f'<text x="{cx}" y="{cy-11}" font-size="13.5" font-weight="700" fill="#1e293b">(C) 30 秒雙頻 GNSS ΔvTEC 波形對比：西澳中緯度（撞擊期平靜）vs 赤道電離層氣泡（EPB）</text>')
    parts.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" fill="#f8fafc" stroke="#cbd5e1"/>')
    gx0, gy0, gw, gh = cx + 56, cy + 20, cw - 80, ch - 52
    for yt in [-2.0, -1.0, 0.0, 1.0, 2.0]:
        yy = gy0 + gh - ((yt + 2.4) / 4.8) * gh
        parts.append(f'<line x1="{gx0}" y1="{yy:.1f}" x2="{gx0+gw}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{gx0-6}" y="{yy+3.5:.1f}" font-size="9.5" text-anchor="end" fill="#475569">{yt:+.1f}</text>')
    parts.append(f'<text x="{cx+16}" y="{gy0+gh/2:.1f}" font-size="10" text-anchor="middle" transform="rotate(-90 {cx+16},{gy0+gh/2:.1f})" fill="#334155">ΔvTEC (TECU)</text>')

    for mt in range(0, 111, 20):
        xx = gx0 + (mt / 110.0) * gw
        parts.append(f'<line x1="{xx:.1f}" y1="{gy0}" x2="{xx:.1f}" y2="{gy0+gh}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{xx:.1f}" y="{gy0+gh+15}" font-size="9.5" text-anchor="middle" fill="#475569">+{mt} min</text>')
    parts.append(f'<text x="{gx0+gw/2:.1f}" y="{gy0+gh+30}" font-size="10" text-anchor="middle" fill="#334155">相對於各窗起點時間（NTUS: 17:45 UTC 起；PERT/YAR2: 00:00 UTC 起）</text>')

    def plot_tec(tr, col, sw):
        pts_s = [f"{gx0 + (m/110.0)*gw:.1f},{gy0 + gh - ((max(-2.3,min(2.3,v))+2.4)/4.8)*gh:.1f}" for m, v in tr if 0 <= m <= 110]
        parts.append(f'<polyline points="{" ".join(pts_s)}" fill="none" stroke="{col}" stroke-width="{sw}"/>')

    plot_tec(tr_ntus_g04, "#ea580c", 1.7)
    plot_tec(tr_pert_g26, "#0284c7", 2.0)
    plot_tec(tr_yar2_g12, "#059669", 2.0)

    parts.append(f'<rect x="{gx0+10}" y="{gy0+6}" width="375" height="50" fill="#ffffff" fill-opacity="0.92" stroke="#cbd5e1" rx="3"/>')
    parts.append(f'<line x1="{gx0+18}" y1="{gy0+18}" x2="{gx0+34}" y2="{gy0+18}" stroke="#ea580c" stroke-width="2.2"/><text x="{gx0+40}" y="{gy0+21.5}" font-size="9.8" fill="#1e293b">NTUS (新加坡 1.3°N) G04 19:02Z：±2.20 TECU 午夜赤道氣泡</text>')
    parts.append(f'<line x1="{gx0+18}" y1="{gy0+33}" x2="{gx0+34}" y2="{gy0+33}" stroke="#0284c7" stroke-width="2.2"/><text x="{gx0+40}" y="{gy0+36.5}" font-size="9.8" fill="#1e293b">PERT (伯斯 31.8°S) G26 00:00–01:30Z：σ=0.012 TECU (撞擊期平靜)</text>')
    parts.append(f'<line x1="{gx0+18}" y1="{gy0+48}" x2="{gx0+34}" y2="{gy0+48}" stroke="#059669" stroke-width="2.2"/><text x="{gx0+40}" y="{gy0+51.5}" font-size="9.8" fill="#1e293b">YAR2 (西澳 29.0°S) G12 00:00–01:30Z：σ=0.008 TECU (極平靜)</text>')

    # Panel D (Bottom Right): GNSS 8-station summary table
    dx, dy, dw, dh = 885, 434, 480, 290
    parts.append(f'<text x="{dx}" y="{dy-11}" font-size="13.5" font-weight="700" fill="#1e293b">(D) 8 座 IGS GNSS 測站 ΔvTEC 統計與 AGW 物理否證</text>')
    parts.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="{dh}" fill="#f8fafc" stroke="#cbd5e1" rx="4"/>')
    th_cols = ["測站", "距主帶", "σ_MAD", "轉折期峰值", "撞擊窗峰值", "物理判讀"]
    tx_c = [10, 56, 118, 175, 275, 370]
    for htxt, xoff in zip(th_cols, tx_c):
        parts.append(f'<text x="{dx+xoff}" y="{dy+22}" font-size="10" font-weight="700" fill="#0f172a">{htxt}</text>')
    parts.append(f'<line x1="{dx+8}" y1="{dy+28}" x2="{dx+dw-8}" y2="{dy+28}" stroke="#cbd5e1"/>')
    g_order = ["PERT", "YAR2", "COCO", "KARR", "XMIS", "BAKO", "DGAR", "NTUS"]
    for gi, gk in enumerate(g_order):
        gv = gnss[gk]
        ry = dy + 47 + gi * 23
        if gi % 2 == 1:
            parts.append(f'<rect x="{dx+4}" y="{ry-13}" width="{dw-8}" height="20" fill="#f1f5f9"/>')
        interp = "中緯平靜" if gv["turn_1720_1941"]["snr_mad"] < 15 else "午夜赤道氣泡"
        vals = [
            gk, f"{gv['dist_to_core_km']:.0f}km", f"{gv['sigma_dvtec_mad_tecu']:.3f}",
            f"{gv['turn_1720_1941']['max_dvtec']:.2f} ({gv['turn_1720_1941']['snr_mad']:.0f}σ)",
            f"{gv['impact_agw_0011_0200']['max_dvtec']:.3f} ({gv['impact_agw_0011_0200']['snr_mad']:.1f}σ)",
            interp
        ]
        for vtxt, xoff in zip(vals, tx_c):
            col_v = "#c2410c" if ("赤道" in vtxt) else "#1e293b"
            parts.append(f'<text x="{dx+xoff}" y="{ry}" font-size="9.5" fill="{col_v}">{esc(vtxt)}</text>')

    parts.append(f'<text x="{dx+12}" y="{dy+dh-28}" font-size="9.8" fill="#334155">• 撞擊聲重波 (AGW) 閾值需 >10¹²–10¹³ J (千噸 TNT)，6.11 GJ 飛機僅達 ~10⁸ J 氣壓偶合，</text>')
    parts.append(f'<text x="{dx+12}" y="{dy+dh-13}" font-size="9.8" fill="#334155">  低於電離層可測門檻 4 個數量級；西澳 3 站撞擊窗最大僅 0.036–0.074 TECU (日出梯度)。</text>')

    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig10_phase5_mag_and_gnss_waveforms.png", W, H)


def make_fig11():
    seis = json.load(open(os.path.join(BASE_DIR, "results/phase5_seis_results.json")))["stations"]
    sat = json.load(open(os.path.join(BASE_DIR, "results/phase5_sat_aoi_results.json")))

    W, H = 1400, 760
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    parts.append('<text x="36" y="34" font-size="20" font-weight="700" fill="#0f172a">Phase 5 實測原始波形（二）：IRIS 微震／氣壓波形、GridSat 紅外矩陣與 250 m MODIS／PLEIADES</text>')
    parts.append('<text x="36" y="56" font-size="12.5" fill="#475569">整合 14 座 IRIS 測站 0.5–5 Hz 包絡、NOAA GridSat-B1 11 µm 亮溫、NASA 250 m MODIS Aqua 與 GA PLEIADES 1A 漂流校對</text>')

    # Panel A (Top Left): IRIS Seismic & Barograph Envelopes (Normalized by sigma_mad!)
    ax, ay, aw, ah = 62, 94, 640, 285
    parts.append(f'<text x="{ax}" y="{ay-11}" font-size="13.5" font-weight="700" fill="#1e293b">(A) IRIS 原始地震與微壓包絡（SNR 倍數，含 16:14Z 蘇門答臘 M5.3 基準校準）</text>')
    parts.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#f8fafc" stroke="#cbd5e1"/>')
    px0, py0, pw, ph = ax + 68, ay + 18, aw - 84, ah - 48

    # Highlight 16:15Z M5.3 quake, 17:20-19:41 turn, 00:20-01:35 P/T/Inf
    for x_a_m, x_b_m, col_bg, lbl_bg in [(14, 28, "#dbeafe", "M5.3地震"), (80, 221, "#fef3c7", "17:20-19:41 轉折"), (499, 575, "#fee2e2", "00:19-01:35 到達窗")]:
        xx1 = px0 + (x_a_m / 660.0) * pw
        xx2 = px0 + (x_b_m / 660.0) * pw
        parts.append(f'<rect x="{xx1:.1f}" y="{py0}" width="{xx2-xx1:.1f}" height="{ph}" fill="{col_bg}" fill-opacity="0.8"/>')
        parts.append(f'<text x="{(xx1+xx2)/2:.1f}" y="{py0+12}" font-size="9" text-anchor="middle" font-weight="700" fill="#334155">{lbl_bg}</text>')

    for h_i in range(0, 12, 2):
        xx = px0 + (h_i * 60 / 660.0) * pw
        parts.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0+ph}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py0+ph+15}" font-size="9.5" text-anchor="middle" fill="#475569">{(16+h_i)%24:02d}:00</text>')

    seis_lanes = [
        ("G.AIS.BHZ", "G.AIS (1,226km)", "#0284c7", 8.0),
        ("II.COCO.BHZ", "II.COCO (2,733km)", "#2563eb", 10.0),
        ("IU.NWAO.BHZ", "IU.NWAO (2,400km)", "#059669", 8.0),
        ("IU.NWAO.LDO", "NWAO.LDO (氣壓)", "#7c3aed", 16.0),
        ("PS.PSI.BHZ", "PS.PSI (蘇門答臘)", "#dc2626", 40.0),
    ]
    lh = ph / len(seis_lanes)
    for si, (sk, slbl, scol, cap_snr) in enumerate(seis_lanes):
        ybot = py0 + (si + 0.92) * lh
        parts.append(f'<line x1="{px0}" y1="{ybot:.1f}" x2="{px0+pw}" y2="{ybot:.1f}" stroke="#cbd5e1"/>')
        parts.append(f'<text x="{px0-6}" y="{ybot - lh*0.35:.1f}" font-size="9.2" font-weight="600" text-anchor="end" fill="{scol}">{slbl}</text>')
        sv = seis[sk]
        sig = sv["sigma_mad"]
        env = sv["env_30s_max"]
        pts_e = []
        for bi, val in enumerate(env):
            if val is None: continue
            snr = min(cap_snr, val / sig)
            xx = px0 + (bi / 1320.0) * pw
            yy = ybot - (snr / cap_snr) * (lh * 0.80)
            pts_e.append(f"{xx:.1f},{yy:.1f}")
        parts.append(f'<polyline points="{" ".join(pts_e)}" fill="none" stroke="{scol}" stroke-width="1.2"/>')

    # Panel B (Top Right): GridSat-B1 11um IR map at 2014-03-08 00:00Z
    gs0 = sat["gridsat_b1"]["2014.03.08.00_arc7"]
    tb_grid = gs0["tb_grid_K"]
    gs_lats = gs0["lats"]
    gs_lons = gs0["lons"]
    nr, nc = len(tb_grid), len(tb_grid[0])
    img_gs = Image.new("RGB", (nc, nr))
    px_gs = img_gs.load()
    for r in range(nr):
        # r=0 is -41S (bottom), r=nr-1 is -30S (top) -> flip vertically for image y=0 top!
        for c in range(nc):
            v = tb_grid[nr - 1 - r][c]
            if v is None:
                px_gs[c, r] = (30, 41, 59)
            else:
                # Colorscale 260K (bright white-blue cloud) -> 295K (dark navy clear warm ocean)
                t = max(0.0, min(1.0, (v - 262.0) / 30.0))
                rr = int(240 * (1 - t) + 15 * t)
                gg = int(248 * (1 - t) + 45 * t)
                bb = int(255 * (1 - t) + 110 * t)
                px_gs[c, r] = (rr, gg, bb)
    buf_gs = io.BytesIO()
    img_gs.resize((520, 250), Image.Resampling.NEAREST).save(buf_gs, format="PNG")
    b64_gs = base64.b64encode(buf_gs.getvalue()).decode("ascii")

    bx, by, bw, bh = 745, 94, 615, 285
    parts.append(f'<text x="{bx}" y="{by-11}" font-size="13.5" font-weight="700" fill="#1e293b">(B) NOAA GridSat-B1 11 µm 亮溫矩陣（00:00 UTC，MTSAT-1R/Meteosat-7）</text>')
    parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#f8fafc" stroke="#cbd5e1"/>')
    mx_g, my_g, mw_g, mh_g = bx + 42, by + 16, 420, 240
    parts.append(f'<image x="{mx_g}" y="{my_g}" width="{mw_g}" height="{mh_g}" href="data:image/png;base64,{b64_gs}" preserveAspectRatio="none"/>')

    # Overlay 7th Arc & Core box on GridSat
    arc_pts = json.load(open(os.path.join(BASE_DIR, "data/external/layer4/arc7_points.json")))["10.668"]
    glon_min, glon_max = gs_lons[0], gs_lons[-1]
    glat_min, glat_max = gs_lats[0], gs_lats[-1]
    def gpx(lo, la):
        return mx_g + (lo - glon_min) / (glon_max - glon_min) * mw_g, my_g + (glat_max - la) / (glat_max - glat_min) * mh_g
    apoly = [f"{gpx(lo,la)[0]:.1f},{gpx(lo,la)[1]:.1f}" for lo, la in arc_pts if glat_min <= la <= glat_max and glon_min <= lo <= glon_max]
    parts.append(f'<polyline points="{" ".join(apoly)}" fill="none" stroke="#facc15" stroke-width="2.2"/>')
    cx1, cy1 = gpx(90.5, -35.8)
    cx2, cy2 = gpx(92.2, -36.7)
    parts.append(f'<rect x="{cx1:.1f}" y="{cy1:.1f}" width="{cx2-cx1:.1f}" height="{cy2-cy1:.1f}" fill="none" stroke="#ef4444" stroke-width="2"/>')
    parts.append(f'<rect x="{mx_g}" y="{my_g}" width="{mw_g}" height="{mh_g}" fill="none" stroke="#334155"/>')

    # GridSat stats sidebar
    sx_g = mx_g + mw_g + 12
    parts.append(f'<text x="{sx_g}" y="{my_g+18}" font-size="10.5" font-weight="700" fill="#0f172a">00:00 UTC 實測統計：</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+36}" font-size="9.8" fill="#334155">平均亮溫：{gs0["ir11_mean_K"]} K</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+52}" font-size="9.8" fill="#334155">區間極值：{gs0["ir11_min_K"]}–{gs0["ir11_max_K"]} K</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+68}" font-size="9.8" fill="#334155">3×3 空間 σ：{gs0["spatial_3x3_sigma_K"]} K</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+84}" font-size="9.8" fill="#334155">高層深對流：0.0% (&lt;230 K)</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+100}" font-size="9.8" fill="#b91c1c">核心帶無異常熱源／凝結尾</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+124}" font-size="9.5" fill="#475569">色階：淺藍白 = 262 K (層積雲)</text>')
    parts.append(f'<text x="{sx_g}" y="{my_g+139}" font-size="9.5" fill="#475569">深藍 = 293 K (晴空海面)</text>')
    parts.append(f'<text x="{mx_g+mw_g/2:.1f}" y="{my_g+mh_g+14}" font-size="9.5" text-anchor="middle" fill="#334155">84°E – 98°E ｜ 紅框 = 核心帶 35.8°S–36.7°S ｜ 黃線 = 第 7 弧線</text>')

    # Panel C (Bottom Left): NASA GIBS 250m MODIS Aqua Mosaic + PLEIADES 1A 23-Mar-2014 cluster vector
    im_aq = Image.open(os.path.join(BASE_DIR, "data/phase5/sat/gibs_aqua_20140308_mosaic.png"))
    buf_aq = io.BytesIO()
    im_aq.save(buf_aq, format="PNG")
    b64_aq = base64.b64encode(buf_aq.getvalue()).decode("ascii")

    cx, cy, cw, ch = 62, 424, 580, 304
    parts.append(f'<text x="{cx}" y="{cy-11}" font-size="13.5" font-weight="700" fill="#1e293b">(C) NASA 250 m MODIS Aqua（03-08 白晝）與 3/23 PLEIADES 浮物漂移向量</text>')
    parts.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" fill="#f8fafc" stroke="#cbd5e1"/>')
    mx_a, my_a, mw_a, mh_a = cx + 42, cy + 12, 390, 260
    # Aqua mosaic bbox = [87.75, -39.375, 94.50, -34.875] -> wait! PLEIADES PHR_4 is at -34.49S (slightly north of -34.875)!
    # Let's map inside [-39.375, -34.875] and mark northward vector arrow pointing to -34.49S, 91.33E!
    parts.append(f'<image x="{mx_a}" y="{my_a}" width="{mw_a}" height="{mh_a}" href="data:image/png;base64,{b64_aq}" preserveAspectRatio="none"/>')
    alon0, alon1 = 87.75, 94.50
    alat0, alat1 = -39.375, -34.875
    def apx(lo, la):
        return mx_a + (lo - alon0) / (alon1 - alon0) * mw_a, my_a + (alat1 - la) / (alat1 - alat0) * mh_a
    aq_arc = [f"{apx(lo,la)[0]:.1f},{apx(lo,la)[1]:.1f}" for lo, la in arc_pts if alat0 <= la <= alat1 and alon0 <= lo <= alon1]
    parts.append(f'<polyline points="{" ".join(aq_arc)}" fill="none" stroke="#22d3ee" stroke-width="2.4"/>')
    # Core 36.0-36.5S box
    x1a, y1a = apx(90.8, -36.0)
    x2a, y2a = apx(91.6, -36.5)
    parts.append(f'<rect x="{x1a:.1f}" y="{y1a:.1f}" width="{x2a-x1a:.1f}" height="{y2a-y1a:.1f}" fill="none" stroke="#ef4444" stroke-width="2.4"/>')
    # Drift arrow from Core (91.25, -36.25) toward PHR_4 (91.33, -34.49 -> top edge)
    xc0, yc0 = apx(91.25, -36.25)
    xtp, ytp = apx(91.33, -34.90)
    parts.append(f'<line x1="{xc0:.1f}" y1="{yc0:.1f}" x2="{xtp:.1f}" y2="{ytp:.1f}" stroke="#facc15" stroke-width="2.4" stroke-dasharray="5,3"/>')
    parts.append(f'<circle cx="{xc0:.1f}" cy="{yc0:.1f}" r="4.5" fill="#ef4444" stroke="#ffffff" stroke-width="1.2"/>')
    parts.append(f'<text x="{xtp+6:.1f}" y="{ytp+12:.1f}" font-size="9.5" font-weight="700" fill="#fef08a" stroke="#0f172a" stroke-width="2.2" paint-order="stroke">↑ 往 3/23 PHR_4 (34.49°S, +196km)</text>')

    sx_a = mx_a + mw_a + 10
    parts.append(f'<text x="{sx_a}" y="{my_a+18}" font-size="10" font-weight="700" fill="#0f172a">36.0–36.5°S 雲況：</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+34}" font-size="9.5" fill="#334155">• Terra: 雲 77.8% / 晴 8.1%</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+49}" font-size="9.5" fill="#334155">• Aqua: 雲 58.5% / 晴 24.7%</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+74}" font-size="10" font-weight="700" fill="#0f172a">GA 2017/13 交叉驗證：</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+90}" font-size="9.5" fill="#334155">• 3/23 PLEIADES 檢出 70 物</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+105}" font-size="9.5" fill="#334155">• PHR_4 (9件疑似人造):</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+120}" font-size="9.5" fill="#334155">  34.49°S, 91.33°E</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+135}" font-size="9.5" fill="#0284c7">• 自 36.25°S 15天漂移</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+150}" font-size="9.5" fill="#0284c7">  196.3 km = 0.151 m/s</text>')
    parts.append(f'<text x="{sx_a}" y="{my_a+165}" font-size="9.5" fill="#475569">  (吻合真實黑潮邊緣流)</text>')

    # Panel D (Bottom Right): Complete Phase 5 Multi-Sensor Forensic Summary Table
    dx, dy, dw, dh = 665, 424, 695, 304
    parts.append(f'<text x="{dx}" y="{cy-11}" font-size="13.5" font-weight="700" fill="#1e293b">(D) 第五階段五大原始感測器實測總表（全數具精確檔案、取樣率、σ 與 SNR）</text>')
    parts.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="{dh}" fill="#f8fafc" stroke="#cbd5e1" rx="4"/>')
    cols_d = ["感測網 / 測站", "取樣率", "實測背景 σ", "目標窗峰值 & SNR", "真偽交叉判定"]
    xd = [12, 165, 228, 338, 495]
    for htxt, xoff in zip(cols_d, xd):
        parts.append(f'<text x="{dx+xoff}" y="{dy+22}" font-size="10" font-weight="700" fill="#0f172a">{htxt}</text>')
    parts.append(f'<line x1="{dx+8}" y1="{dy+28}" x2="{dx+dw-8}" y2="{dy+28}" stroke="#cbd5e1"/>')
    rows_d = [
        ("INTERMAGNET AMS (1,226km)", "1 Hz", "0.1605 nT", "0.30 nT (1.84σ)", "無異常 (Biot-Savart 10⁻¹¹ nT)"),
        ("INTERMAGNET LRM/KDU/PHU", "1 Hz", "0.08–0.11 nT", "0.38–0.54 nT (4.9σ)", "00:20:08Z 越-澳零延遲全球 Pi2"),
        ("IGS GNSS PERT/YAR2 (西澳)", "30 s", "0.008–0.012 TECU", "0.036–0.074 (4.5–6.3σ)", "無 AGW (日出梯度；門檻低 10⁴×)"),
        ("IGS GNSS NTUS/BAKO/DGAR", "30 s", "0.016–0.032 TECU", "1.14–2.20 (70–73σ)", "午夜赤道電離層氣泡 (EPB)"),
        ("IRIS 地震 G.AIS (1,226km)", "20 Hz", "1.40×10⁻⁶ m/s", "P:3.8σ / T:3.2σ / Inf:3.3σ", "無撞擊訊號 (校準: 16:15Z M5.3=127σ)"),
        ("IRIS 微壓 IU.NWAO.LDO", "1 Hz", "8.29 Pa", "02:22Z (10.2σ)", "08–10AM 太陽對流邊界層風壓"),
        ("CTBTO 次聲 I04H/I06H BDF", "20 Hz", "HTTP 204 未公開", "FDSN 波形受限未釋出", "無法由公開 IRIS 擷取原始波"),
        ("GridSat-B1 11µm + MODIS", "8km / 250m", "0.60 K (3×3)", "核心 00Z: 262–293 K", "低層海面層積雲 59–78%，無熱點"),
        ("ATSB 661 AOIs & PLEIADES", "5m / 0.5m", "605 Cat3+39+2", "579 未複查座標未公開", "3/23 PHR_4 符 0.15 m/s 北漂"),
    ]
    for ri, row_v in enumerate(rows_d):
        ry = dy + 47 + ri * 28
        if ri % 2 == 1:
            parts.append(f'<rect x="{dx+4}" y="{ry-14}" width="{dw-8}" height="24" fill="#f1f5f9"/>')
        for vtxt, xoff in zip(row_v, xd):
            parts.append(f'<text x="{dx+xoff}" y="{ry}" font-size="9.3" fill="#1e293b">{esc(vtxt)}</text>')

    parts.append('</svg>')
    render_svg_to_png("\n".join(parts), "fig11_phase5_seis_sat_and_pleiades.png", W, H)


if __name__ == "__main__":
    make_fig10()
    make_fig11()
