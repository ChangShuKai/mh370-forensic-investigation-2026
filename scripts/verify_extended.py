import csv
import math
from pathlib import Path

from verify_mh370 import (
    BTO_BIAS,
    BFO_BIAS,
    C_KM_S,
    GES_ECEF,
    distance_to_arc7,
    gc_bearing_deg,
    gc_dist_km,
    interp_satafc,
    lla_to_ecef,
    parse_csv_time,
    predict_bto_bfo,
    sat_state_hermite,
    solve_arc_lon,
    step_pos,
    t2s,
    vec_norm,
    vec_sub,
)

OBS = [
    ("18:25:27", 12520, 142),
    ("18:39:58", None,  88),
    ("19:41:03", 11500, 111),
    ("20:41:05", 11740, 141),
    ("21:41:27", 12780, 168),
    ("22:41:22", 14540, 204),
    ("23:14:03", None,  217),
    ("00:11:00", 18040, 252),
    ("00:19:29", 18400, None),
]


def main():
    base = Path(__file__).resolve().parent.parent / "data" / "external"

    print("=== A. RAW POST-TAKEOFF KEY PING ROWS (mh370-post_take_off.csv) ===")
    target_prefixes = (
        "7/03/2014 16:41:5", "7/03/2014 16:42:3", "7/03/2014 16:55:5", "7/03/2014 17:07:1",
        "7/03/2014 18:25:27", "7/03/2014 18:27:", "7/03/2014 18:28:",
        "7/03/2014 18:39:5", "7/03/2014 18:40:",
        "7/03/2014 19:41:0", "7/03/2014 20:41:0", "7/03/2014 21:41:2",
        "7/03/2014 22:41:2", "7/03/2014 23:13:5", "7/03/2014 23:14:",
        "8/03/2014 00:10:5", "8/03/2014 00:11:", "8/03/2014 00:19:", "8/03/2014 01:15:", "8/03/2014 01:16:"
    )
    with open(base / "mh370-post_take_off.csv", newline="") as f:
        reader = csv.DictReader(f)
        su_col = next((k for k in (reader.fieldnames or []) if "Unit" in k or "Message" in k or "Type" in k), None)
        print("  CSV columns:", reader.fieldnames)
        for row in reader:
            t = row["Time"].strip()
            bto = row["Burst Timing Offset (microseconds) BTO"].strip()
            bfo = row["Burst Frequency Offset (Hz) BFO"].strip()
            ch = row["Channel Name"].strip()
            su = row[su_col].strip() if su_col else ""
            if any(t.startswith(p) for p in target_prefixes) and (bto or bfo or "Log-on" in su or "Call" in su):
                print(f"  {t:23s} | {ch:16s} | BTO={bto:7s} | BFO={bfo:5s} | {su[:45]}")

    print("\n=== B. FULL ROUTE SEARCH (t_turn 18:24..18:56, BOTH CTT & GC, COMPARING 34.2S vs 37.4S) ===")
    lr = (6.583, 96.329)
    csl_fl380 = (5.35385, 94.21238)
    obs_times = [(t2s(t), bto, bfo, t) for t, bto, bfo in OBS]
    t_start = t2s("18:22:12")
    t_csl = t2s("18:55:37")
    t7 = t2s("00:19:29")

    # Precompute satellite & afc states for OBS timestamps once for speed!
    sat_cache = {s: sat_state_hermite(s) for s, _, _, _ in obs_times}

    def fast_eval(trk1, gs1, t_turn_s, trk2, gs2, mode="ctt", h_km=11.582):
        lat, lon = lr
        trk = trk1
        checkpoints = sorted(set([t_turn_s, t_csl] + [x[0] for x in obs_times]))
        state = {}
        cur_t = t_start
        switched = False
        for cp in checkpoints:
            while cur_t < cp - 1e-6:
                dt = min(180.0, cp - cur_t)
                if cur_t < t_turn_s - 1e-6:
                    lat, lon, trk = step_pos(lat, lon, trk1, gs1, dt, "gc")
                else:
                    if not switched:
                        trk = trk2
                        switched = True
                    lat, lon, trk = step_pos(lat, lon, trk, gs2, dt, mode)
                cur_t += dt
            state[cp] = (lat, lon, trk if switched else trk1)

        chi2 = 0.0
        for s, bto_m, bfo_m, _ in obs_times:
            la, lo, tr = state[s]
            gs_cur = gs1 if s < t_turn_s else gs2
            bto_p, bfo_p, _ = predict_bto_bfo(la, lo, gs_cur, tr, s, h_km=h_km)
            if bto_m is not None:
                chi2 += ((bto_p - bto_m) / 43.0) ** 2
            if bfo_m is not None:
                chi2 += ((bfo_p - bfo_m) / 7.0) ** 2
        csl_la, csl_lo, _ = state[t_csl]
        csl_err = gc_dist_km(csl_la, csl_lo, *csl_fl380)
        end_la, end_lo, _ = state[t7]
        return chi2, csl_err, end_la, end_lo

    for mode in ("ctt", "gc"):
        best_all = (1e18,)
        best_north35 = (1e18,)   # lat > -35.5 (e.g. UGIB/OI 34.2S corridor)
        best_south36 = (1e18,)   # lat <= -36.5 (Ulich-Bodin 37.4S corridor)
        best_csl = (1e18,)       # within 10 km of CSL
        for trk1 in range(288, 316, 4):
            for gs1 in (475, 490, 505):
                for m_turn in range(24, 56, 3):
                    t_turn_s = t2s(f"18:{m_turn:02d}:00")
                    for trk2 in range(168, 194, 2):
                        for gs2 in range(410, 515, 10):
                            chi2, csl_err, ela, elo = fast_eval(trk1, gs1, t_turn_s, trk2, gs2, mode)
                            rec = (chi2, trk1, gs1, f"18:{m_turn:02d}", trk2, gs2, csl_err, ela, elo)
                            if chi2 < best_all[0]:
                                best_all = rec
                            if ela > -35.5 and chi2 < best_north35[0]:
                                best_north35 = rec
                            if ela <= -36.5 and chi2 < best_south36[0]:
                                best_south36 = rec
                            if csl_err <= 10.0 and chi2 < best_csl[0]:
                                best_csl = rec
        print(f"Mode={mode.upper()}:")
        for lbl, r in [("Global Best", best_all), ("Lat > -35.5S (OI corridor)", best_north35), ("Lat <= -36.5S (CSL corridor)", best_south36), ("CSL <= 10 km", best_csl)]:
            if len(r) > 1:
                print(f"  {lbl:28s}: chi2={r[0]:6.2f} | leg1={r[1]}T@{r[2]}kt -> {r[3]} -> leg2={r[4]}T@{r[5]}kt | CSL_err={r[6]:5.1f} km | 7thArc=({r[7]:7.3f}, {r[8]:6.3f})")

    print("\n=== C. 00:19:29 (182 Hz) & 00:19:37 (-2 Hz) DESCENT VERTICAL SPEED SOLVER ===")
    # Evaluate BFO at (-34.23, 93.88) and (-37.40, 89.39) across vertical speeds
    for label, lat, lon, trk in [("OI 34.23S", -34.23, 93.88, 180.0), ("CSL 37.40S", -37.40, 89.39, 186.0)]:
        print(f"  {label} (obs 00:19:29=182 Hz, 00:19:37=-2 Hz):")
        for gs in (400.0, 475.0):
            _, bfo0, _ = predict_bto_bfo(lat, lon, gs, trk, t2s("00:19:29.416"), h_km=10.668, vs_fpm=0.0)
            _, bfo_1k, _ = predict_bto_bfo(lat, lon, gs, trk, t2s("00:19:29.416"), h_km=10.668, vs_fpm=-1000.0)
            sens = (bfo_1k - bfo0) / (-1000.0) # Hz per +1 fpm (positive: descent -1000 fpm lowers BFO)
            vs_29 = (182.0 - bfo0) / sens
            _, bfo0_37, _ = predict_bto_bfo(lat, lon, gs, trk, t2s("00:19:37.443"), h_km=9.5, vs_fpm=0.0)
            _, bfo_1k_37, _ = predict_bto_bfo(lat, lon, gs, trk, t2s("00:19:37.443"), h_km=9.5, vs_fpm=-1000.0)
            sens_37 = (bfo_1k_37 - bfo0_37) / (-1000.0)
            vs_37 = (-2.0 - bfo0_37) / sens_37
            print(f"    gs={gs:.0f}kt -> level BFO={bfo0:.1f} Hz | sens={sens*1000:.2f} Hz/1000fpm | 182Hz => {vs_29:+.0f} fpm | -2Hz => {vs_37:+.0f} fpm")

    print("\n=== D. ED ANDERSON JAVA HYPOTHESIS (-8.36S, 107.92E) BFO FALSIFICATION ===")
    d_java = gc_dist_km(6.583, 96.329, -8.36, 107.92)
    brg_java = gc_bearing_deg(6.583, 96.329, -8.36, 107.92)
    gs_java = d_java / 1.852 / ((t2s("00:19:29") - t2s("18:22:12")) / 3600.0)
    print(f"  Direct distance to Java: {d_java:.1f} km, bearing={brg_java:.1f}T, required avg GS={gs_java:.1f} kt")
    for s_obs, bm, fm, tstr in obs_times:
        if tstr in ("19:41:03", "20:41:05", "21:41:27", "22:41:22", "00:11:00"):
            frac = (s_obs - t_start) / (t7 - t_start)
            la = 6.583 + frac * (-8.36 - 6.583)
            lo = 96.329 + frac * (107.92 - 96.329)
            bp, fp, _ = predict_bto_bfo(la, lo, gs_java, brg_java, s_obs, 10.668)
            print(f"    {tstr} ({la:5.2f}, {lo:6.2f}): pred BTO={bp:.0f} (obs {bm}, err {bp-bm:+.0f} us) | pred BFO={fp:.1f} (obs {fm}, err {fp-fm:+.1f} Hz)")

    print("\n=== E. 2014-17 AUSSEABED SONAR GAPS BY LATITUDE & CORRIDOR ===")
    gaps_file = base / "layer4" / "gaps_in_2014_17_coverage.csv"
    with open(gaps_file, newline="") as f:
        gaps = list(csv.DictReader(f))
    off_col = "dist_from_arc_km (+SE / -NW)"
    bands = [
        ("33.5S - 35.0S (UGIB / Iannello)", -35.0, -33.5),
        ("35.0S - 36.5S (CSIRO / Blelly)", -36.5, -35.0),
        ("36.5S - 38.0S (Ulich-Bodin CSL)", -38.0, -36.5),
        ("38.0S - 39.5S (Far South)", -39.5, -38.0),
    ]
    for lbl, lo_lat, hi_lat in bands:
        sub = [g for g in gaps if lo_lat <= float(g["lat"]) < hi_lat]
        tot_area = sum(float(g["area_km2"]) for g in sub)
        top3 = sorted(sub, key=lambda x: float(x["area_km2"]), reverse=True)[:3]
        t3s = ", ".join(f"({g['lat']},{g['lon']}: {g['area_km2']}km2, {g[off_col]}km)" for g in top3)
        print(f"  {lbl:34s}: n={len(sub):3d}, total={tot_area:6.1f} km2 | top: {t3s}")


if __name__ == "__main__":
    main()
