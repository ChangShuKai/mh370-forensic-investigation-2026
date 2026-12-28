import csv
import math
import re
import statistics
import struct
from pathlib import Path

from verify_mh370 import gc_bearing_deg, gc_dist_km, predict_bto_bfo, step_pos, t2s

P2 = Path(__file__).resolve().parent.parent / "data" / "phase2"


def dist_to_gc_segment_km(lat_p, lon_p, lat1, lon1, lat2, lon2):
    R = 6371.0
    d13 = gc_dist_km(lat1, lon1, lat_p, lon_p) / R
    th13 = math.radians(gc_bearing_deg(lat1, lon1, lat_p, lon_p))
    th12 = math.radians(gc_bearing_deg(lat1, lon1, lat2, lon2))
    xt = math.asin(max(-1.0, min(1.0, math.sin(d13) * math.sin(th13 - th12))))
    at = math.acos(max(-1.0, min(1.0, math.cos(d13) / max(1e-9, math.cos(xt)))))
    d12 = gc_dist_km(lat1, lon1, lat2, lon2) / R
    if math.cos(th13 - th12) < 0 or at > d12:
        return min(gc_dist_km(lat1, lon1, lat_p, lon_p), gc_dist_km(lat2, lon2, lat_p, lon_p))
    return abs(xt) * R


def check_wspr():
    print("=== P2-1. EMPIRICAL WSPR AUDIT (phase2_data/wspr_io_20140307_08.tsv) ===")
    lam14 = 299792458.0 / 14.0956e6
    rf = math.sqrt(lam14 * 1500e3 * 1500e3 / 3000e3)
    area_f = math.pi * rf * rf
    print(f"14 MHz Fresnel area (3000 km mid-path): {area_f:.2e} m^2 vs B777 RCS (~300 m^2) => ratio={300.0/area_f:.2e}")
    with open(P2 / "wspr_io_20140307_08.tsv", newline="") as f:
        spots = list(csv.DictReader(f, delimiter="\t"))
    print(f"Local Indian Ocean/Aus/Asia spots (18h window): {len(spots)}")
    for lbl, tla, tlo in [("Godfrey 29.128S 99.934E", -29.128, 99.934), ("UGIB 34.23S 93.78E", -34.23, 93.78), ("CSL 5.354N 94.212E", 5.354, 94.212)]:
        fl, ct = [], []
        for r in spots:
            la1, lo1, la2, lo2 = float(r["tx_lat"]), float(r["tx_lon"]), float(r["rx_lat"]), float(r["rx_lon"])
            if la1 == la2 and lo1 == lo2:
                continue
            if dist_to_gc_segment_km(tla, tlo, la1, lo1, la2, lo2) <= 100.0:
                hr = int(r["time"][11:13])
                day = int(r["time"][8:10])
                rec = (int(r["snr"]), abs(int(r["drift"])))
                if (day == 7 and hr >= 18) or (day == 8 and hr < 1):
                    fl.append(rec)
                else:
                    ct.append(rec)
        print(f"  <=100km of {lbl:24s}: flight={len(fl)} spots, control={len(ct)} spots")
        if fl and ct:
            print(f"    Flight SNR std={statistics.pstdev([x[0] for x in fl]):.1f} dB, |drift|={statistics.mean([x[1] for x in fl]):.2f} Hz vs Control std={statistics.pstdev([x[0] for x in ct]):.1f} dB, |drift|={statistics.mean([x[1] for x in ct]):.2f} Hz")


def check_igra_and_autopilot():
    print("\n=== P2-2. IGRA2 UPPER-AIR WINDS & AUTOPILOT STEERING TEST ===")
    wind_nodes = [
        (6.0, -18.8, -6.8),
        (-12.2, -18.3, -2.6),
        (-22.2, 15.0, 5.5),
        (-31.9, 75.3, -10.6),
        (-34.9, 79.9, -29.1),
        (-38.0, 75.0, -25.0),
    ]

    def get_wind(lat):
        if lat >= wind_nodes[0][0]:
            return wind_nodes[0][1], wind_nodes[0][2]
        if lat <= wind_nodes[-1][0]:
            return wind_nodes[-1][1], wind_nodes[-1][2]
        for i in range(len(wind_nodes) - 1):
            la0, u0, v0 = wind_nodes[i]
            la1, u1, v1 = wind_nodes[i + 1]
            if la1 <= lat <= la0:
                f = (lat - la0) / (la1 - la0)
                return u0 + f * (u1 - u0), v0 + f * (v1 - v0)
        return 0.0, 0.0

    def mag_decl(lat):
        return -1.0 - 0.16 * max(0.0, 5.0 - lat) - 0.0065 * max(0.0, 5.0 - lat) ** 2

    obs = [
        ("18:25:27", 12520, 142), ("18:39:58", None, 88),
        ("19:41:03", 11500, 111), ("20:41:05", 11740, 141),
        ("21:41:27", 12780, 168), ("22:41:22", 14540, 204),
        ("23:14:03", None, 217), ("00:11:00", 18040, 252),
        ("00:19:29", 18400, None),
    ]
    obs_t = [(t2s(t), bm, fm) for t, bm, fm in obs]
    t0, t_csl, t7 = t2s("18:22:12"), t2s("18:55:37"), t2s("00:19:29")
    lr, csl = (6.583, 96.329), (5.35385, 94.21238)

    for nav in ("CTT", "CMT", "CTH", "CMH"):
        best = (1e18,)
        for trk1 in (290, 294, 298, 302):
            for m_turn in range(28, 48, 4):
                t_turn = t2s(f"18:{m_turn:02d}:00")
                for ang2 in range(172, 206, 2):
                    for tas2 in range(455, 500, 10):
                        lat, lon = lr
                        cps = sorted(set([t_turn, t_csl] + [x[0] for x in obs_t]))
                        st, cur = {}, t0
                        for cp in cps:
                            while cur < cp - 1e-6:
                                dt = min(180.0, cp - cur)
                                if cur < t_turn - 1e-6:
                                    lat, lon, _ = step_pos(lat, lon, trk1, 495.0, dt, "ctt")
                                    trk_c, gs_c = trk1, 495.0
                                else:
                                    wu, wv = get_wind(lat)
                                    if nav in ("CTT", "CMT"):
                                        trk_c = (ang2 + (mag_decl(lat) if nav == "CMT" else 0.0)) % 360.0
                                        hr = math.radians(trk_c)
                                        gs_c = math.sqrt(max(100.0, tas2**2 - (wu*math.cos(hr) - wv*math.sin(hr))**2)) + wu*math.sin(hr) + wv*math.cos(hr)
                                    else:
                                        ht = (ang2 + (mag_decl(lat) if nav == "CMH" else 0.0)) % 360.0
                                        hr = math.radians(ht)
                                        ve, vn = tas2 * math.sin(hr) + wu, tas2 * math.cos(hr) + wv
                                        gs_c = math.hypot(ve, vn)
                                        trk_c = (math.degrees(math.atan2(ve, vn)) + 360.0) % 360.0
                                    lat, lon, _ = step_pos(lat, lon, trk_c, gs_c, dt, "ctt")
                                cur += dt
                            st[cp] = (lat, lon, trk_c, gs_c)
                        chi2 = 0.0
                        for s, bm, fm in obs_t:
                            la, lo, tr, gs = st[s]
                            bp, fp, _ = predict_bto_bfo(la, lo, gs, tr, s, h_km=11.0)
                            if bm is not None: chi2 += ((bp - bm) / 43.0) ** 2
                            if fm is not None: chi2 += ((fp - fm) / 7.0) ** 2
                        if chi2 < best[0]:
                            cla, clo, _, _ = st[t_csl]
                            ela, elo, _, _ = st[t7]
                            best = (chi2, trk1, m_turn, ang2, tas2, gc_dist_km(cla, clo, *csl), ela, elo)
        print(f"  {nav}: best chi2={best[0]:6.2f} | leg1={best[1]}T->18:{best[2]:02d} ang2={best[3]}@TAS{best[4]}kt | CSL_err={best[5]:5.1f}km | 7thArc=({best[6]:7.3f}, {best[7]:6.3f})")


def check_imos_and_drifters():
    print("\n=== P2-3. IMOS PERTH CANYON (PAPCA/3376) & SCOTT REEF (PAKIM/3250) RAW .DAT ===")
    for fn in sorted((P2 / "imos").glob("*.DAT")):
        raw = fn.read_bytes()
        pos, hdr = 0, []
        for _ in range(5):
            nl = raw.find(b"\n", pos)
            hdr.append(raw[pos:nl].decode("ascii", "ignore").rstrip("\r"))
            pos = nl + 1
        rm_idx = raw.rfind(b"Record Marker")
        footer = raw[rm_idx:].decode("ascii", "ignore").splitlines()
        m_r = re.search(r"Sample Rate\s+([\d.]+)\s+Duration\s+([\d.]+)", hdr[2])
        fs_raw, s_len = float(m_r.group(1)), float(m_r.group(2))
        ch_en = int(hdr[3][12]) + int(hdr[3][17]) + int(hdr[4][12]) + int(hdr[4][17])
        fs = fs_raw / ch_en
        t_str = re.search(r"(\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2})", " | ".join(footer[:5])).group(1)
        print(f"  {fn.name}: start={t_str} UTC, fs={fs:.0f} Hz, dur={s_len:.0f} s, ch={ch_en}")

    print("\n=== P2-4. NOAA GDP REAL DRIFTERS (phase2_data/gdp_*.csv) ===")
    for fn in sorted(P2.glob("gdp_*.csv")):
        pts = [ln.split(",") for ln in fn.read_text().splitlines() if ln.strip()]
        if not pts:
            continue
        la0, lo0 = float(pts[0][1]), float(pts[0][2])
        la1, lo1 = float(pts[-1][1]), float(pts[-1][2])
        min_lo = min(float(x[2]) for x in pts)
        wio = [x for x in pts if -26 <= float(x[1]) <= -12 and 40 <= float(x[2]) <= 68]
        tag = f"REACHED W.IO {wio[0][0][:10]}" if wio else f"min_lon={min_lo:.1f}E"
        print(f"  {fn.stem[4:]:16s}: {pts[0][0][:10]} ({la0:6.2f},{lo0:6.2f}) -> {pts[-1][0][:10]} ({la1:6.2f},{lo1:6.2f}) | {tag}")


if __name__ == "__main__":
    check_wspr()
    check_igra_and_autopilot()
    check_imos_and_drifters()
