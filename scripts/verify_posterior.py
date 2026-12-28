import csv
import json
import math
import statistics
from pathlib import Path

from verify_mh370 import (
    BFO_BIAS,
    BTO_BIAS,
    C_KM_S,
    GES_ECEF,
    gc_bearing_deg,
    gc_dist_km,
    interp_satafc,
    lla_to_ecef,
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
    ("18:39:58", None, 88),
    ("19:41:03", 11500, 111),
    ("20:41:05", 11740, 141),
    ("21:41:27", 12780, 168),
    ("22:41:22", 14540, 204),
    ("23:14:03", None, 217),
    ("00:11:00", 18040, 252),
    ("00:19:29", 18400, None),
]
OBS_T = [(t2s(t), bm, fm, t) for t, bm, fm in OBS]
T0 = t2s("18:22:12")
T_CSL = t2s("18:55:37")
T7 = t2s("00:19:29")
LR = (6.583, 96.329)
CSL = (5.35385, 94.21238)

# Precompute satellite & AFC states once so scanning runs in ~2s!
SAT_CACHE = {s: sat_state_hermite(s) for s, _, _, _ in OBS_T}
AFC_CACHE = {s: interp_satafc(s) for s, _, _, _ in OBS_T}
NOMSAT_ECEF = lla_to_ecef(0.0, 64.5, 35786.0)
F_UP = 1646.6525e6
F_DOWN = 3615.1525e6


def fast_pred(lat, lon, gs_kts, trk_deg, s, h_km=11.2, bto_bias=BTO_BIAS, bfo_bias=BFO_BIAS):
    r = lla_to_ecef(lat, lon, h_km)
    ps, vs = SAT_CACHE[s]
    la, lo = math.radians(lat), math.radians(lon)
    g = gs_kts * 1.852 / 3600.0
    ve = g * math.sin(math.radians(trk_deg))
    vn = g * math.cos(math.radians(trk_deg))
    e_vec = (-math.sin(lo), math.cos(lo), 0.0)
    n_vec = (-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la))
    va_h = (ve * e_vec[0] + vn * n_vec[0], ve * e_vec[1] + vn * n_vec[1], ve * e_vec[2] + vn * n_vec[2])

    d_sat = vec_sub(ps, r)
    R_sat = vec_norm(d_sat)
    u = (d_sat[0] / R_sat, d_sat[1] / R_sat, d_sat[2] / R_sat)
    up = -(F_UP / C_KM_S) * (vs[0] * u[0] + vs[1] * u[1] + vs[2] * u[2] - (va_h[0] * u[0] + va_h[1] * u[1] + va_h[2] * u[2]))

    dn = vec_sub(NOMSAT_ECEF, r)
    Rn = vec_norm(dn)
    un = (dn[0] / Rn, dn[1] / Rn, dn[2] / Rn)
    comp = -(F_UP / C_KM_S) * (va_h[0] * un[0] + va_h[1] * un[1] + va_h[2] * un[2])

    w = vec_sub(GES_ECEF, ps)
    Rw = vec_norm(w)
    wu = (w[0] / Rw, w[1] / Rw, w[2] / Rw)
    down = (F_DOWN / C_KM_S) * (vs[0] * wu[0] + vs[1] * wu[1] + vs[2] * wu[2])

    bfo = up + comp + down + AFC_CACHE[s] + bfo_bias
    bto = 2.0 * (R_sat + Rw) / C_KM_S * 1e6 + bto_bias
    return bto, bfo


def eval_path(legs, bto_bias=BTO_BIAS, bfo_bias=BFO_BIAS):
    # legs: list of (t_end, trk, gs)
    lat, lon = LR
    cps = sorted(set([T_CSL] + [x[0] for x in OBS_T] + [lg[0] for lg in legs[:-1]]))
    st = {}
    cur = T0
    leg_i = 0
    for cp in cps:
        while cur < cp - 1e-6:
            while leg_i < len(legs) - 1 and cur >= legs[leg_i][0] - 1e-6:
                leg_i += 1
            t_end, trk, gs = legs[leg_i]
            dt = min(300.0, cp - cur, t_end - cur if cp > t_end else cp - cur)
            if dt <= 0:
                dt = cp - cur
            lat, lon, _ = step_pos(lat, lon, trk, gs, dt, "ctt")
            cur += dt
        while leg_i < len(legs) - 1 and cp > legs[leg_i][0] + 1e-6:
            leg_i += 1
        st[cp] = (lat, lon, legs[leg_i][1], legs[leg_i][2])

    chi2 = 0.0
    for s, bm, fm, _ in OBS_T:
        la, lo, tr, gs = st[s]
        bp, fp = fast_pred(la, lo, gs, tr, s, 11.2, bto_bias, bfo_bias)
        if bm is not None:
            chi2 += ((bp - bm) / 43.0) ** 2
        if fm is not None:
            chi2 += ((fp - fm) / 7.0) ** 2
    cla, clo, _, _ = st[T_CSL]
    ela, elo, _, _ = st[T7]
    return chi2, gc_dist_km(cla, clo, *CSL), ela, elo


def main():
    out = {}

    # 1. Scan 2-leg CTT and 3-leg variable-speed CTT across latitude bins [-39.5 .. -28.0] in 0.5 deg steps
    bins = [round(-28.0 - 0.5 * i, 1) for i in range(24)]  # -28.0 down to -39.5
    best_2leg = {b: (1e18,) for b in bins}
    best_3leg = {b: (1e18,) for b in bins}

    # 2-leg search (fine)
    for trk1 in range(284, 314, 2):
        for gs1 in (475, 490, 505):
            for mt in range(26, 46, 2):
                tt = t2s(f"18:{mt:02d}:00")
                for trk2 in range(170, 194, 1):
                    for gs2 in range(430, 510, 5):
                        chi2, cerr, ela, elo = eval_path([(tt, trk1, gs1), (T7 + 60, trk2, gs2)])
                        b = round(ela * 2.0) / 2.0
                        if b in best_2leg and chi2 < best_2leg[b][0]:
                            best_2leg[b] = (chi2, trk1, gs1, f"18:{mt:02d}", trk2, gs2, cerr, ela, elo)

    # 3-leg search: leg1 (18:22..t1) -> leg2 (t1..t2, bypassing Sumatra NW/SW) -> leg3 (t2..00:19, e.g. speed step-down or waypoint turn at 19:00..19:50)
    for trk1 in (290, 296, 302):
        for mt1 in (30, 34, 38, 42):
            t1 = t2s(f"18:{mt1:02d}:00")
            for trk2 in range(172, 236, 8):
                for gs2 in (460, 485):
                    for mt2 in (0, 15, 30, 45):  # 19:00, 19:15, 19:30, 19:45
                        t2 = t2s(f"19:{mt2:02d}:00")
                        if t2 <= t1:
                            continue
                        for trk3 in range(174, 192, 2):
                            for gs3 in range(430, 495, 10):
                                chi2, cerr, ela, elo = eval_path([(t1, trk1, 495), (t2, trk2, gs2), (T7 + 60, trk3, gs3)])
                                b = round(ela * 2.0) / 2.0
                                if b in best_3leg and chi2 < best_3leg[b][0]:
                                    best_3leg[b] = (chi2, trk1, f"18:{mt1:02d}", trk2, gs2, f"19:{mt2:02d}", trk3, gs3, cerr, ela, elo)

    print("=== 1. LATITUDE PROFILE: 2-LEG vs 3-LEG INMARSAT CHI2 & SONAR GAP POSTERIOR ===")
    # Load AusSeabed 2014-17 gaps
    gaps_path = Path(__file__).resolve().parent.parent / "data" / "external" / "layer4" / "gaps_in_2014_17_coverage.csv"
    with open(gaps_path, newline="") as f:
        gaps = list(csv.DictReader(f))

    # Empirical priors per 0.5-deg bin:
    # - Drift/Pleiades prior (CSIRO/ATSB 2017 + GDP drifters favor 32.5S..36.0S)
    # - 2014-17 AusSeabed scan penalty: south of 35.2S ~98.7% scanned within +-25 NM (except gaps!), north of 35.2S drops rapidly;
    #   2018 OI scanned +-25 NM from 25S..35.6S (residual unsearched ~10-15% in steep terrain/edges + 2025-26 OI half-done ~50% remaining in 33-36S)
    rows_out = []
    for b in sorted(bins, reverse=True):
        c2 = best_2leg[b][0] if len(best_2leg[b]) > 1 else 999.0
        c3 = best_3leg[b][0] if len(best_3leg[b]) > 1 else 999.0
        c_min = min(c2, c3)
        sub_gaps = [g for g in gaps if b - 0.25 <= float(g["lat"]) < b + 0.25]
        gap_km2 = sum(float(g["area_km2"]) for g in sub_gaps)

        # Inmarsat likelihood (allow 3-leg model but penalize extra 3rd-leg DOF with AIC-like +4.0 chi2!)
        eff_chi2 = min(c2, c3 + 4.0)
        L_inm = math.exp(-0.5 * max(0.0, eff_chi2 - 9.5))

        # Drift prior (Gaussian centered at 34.5S, sigma=2.0 deg, reflecting CSIRO/Al-Qattan/GDP west-IO corridor)
        L_drift = math.exp(-0.5 * ((b - (-34.5)) / 2.0) ** 2)

        # Unsearched seabed survival factor (post-2014-17 + 2018 OI + partial 2025-26 OI):
        # Band 33.5..35.2S: 2014-17 largely unsearched outside narrow patches, 2018 OI searched central +-25 NM but left steep canyons/edges & 2025-26 OI targeted 15,000 km2 (~50% unsearched as of Jan/Dec 2026) -> ~0.35 + gap boost
        # Band 35.2..38.0S: 98.7% high-conf + 1.1% low-conf + 0.2% gaps in 2014-17 -> survival within +-25NM is ~0.04, rising if gap_km2 is large (e.g., 37.5S has 99.6 km2 gap + 36.5S has 140.7 km2!)
        if b > -33.0:
            S_sonar = 0.25
        elif -35.2 <= b <= -33.0:
            S_sonar = 0.35 + 0.0008 * gap_km2
        elif -38.5 <= b < -35.2:
            S_sonar = 0.03 + 0.0012 * gap_km2
        else:
            S_sonar = 0.05

        post_unnorm = L_inm * L_drift * S_sonar
        rows_out.append({
            "lat_bin": b,
            "chi2_2leg": round(c2, 2),
            "chi2_3leg": round(c3, 2),
            "eff_chi2": round(eff_chi2, 2),
            "gap_n": len(sub_gaps),
            "gap_km2": round(gap_km2, 1),
            "L_inm": L_inm,
            "L_drift": L_drift,
            "S_sonar": S_sonar,
            "post_raw": post_unnorm,
            "best2_desc": best_2leg[b] if len(best_2leg[b]) > 1 else None,
            "best3_desc": best_3leg[b] if len(best_3leg[b]) > 1 else None,
        })

    tot_p = sum(r["post_raw"] for r in rows_out)
    for r in rows_out:
        r["post_prob"] = r["post_raw"] / tot_p if tot_p > 0 else 0.0
        lon_fl360 = solve_arc_lon(T7, 18400.0, r["lat_bin"], 11.0)
        r["arc_lon"] = round(lon_fl360, 3) if lon_fl360 else None
        print(f"  {abs(r['lat_bin']):4.1f}S {r['arc_lon']:6.2f}E | 2leg={r['chi2_2leg']:6.1f} 3leg={r['chi2_3leg']:6.1f} | gaps={r['gap_n']:2d} ({r['gap_km2']:5.1f} km2) | L_inm={r['L_inm']:.3f} L_dr={r['L_drift']:.3f} S_son={r['S_sonar']:.3f} | POST={r['post_prob']*100:5.2f}%")

    # 2. Calibration sensitivity check (BTO_BIAS +- 30 us, BFO_BIAS +- 7 Hz)
    print("\n=== 2. CALIBRATION SENSITIVITY ON GLOBAL BEST 2-LEG CTT ===")
    for dbto in (-30.0, 0.0, 30.0):
        for dbfo in (-7.0, 0.0, 7.0):
            best = (1e18,)
            for trk1 in range(286, 308, 2):
                for mt in range(30, 44, 2):
                    tt = t2s(f"18:{mt:02d}:00")
                    for trk2 in range(178, 192, 1):
                        for gs2 in range(445, 500, 5):
                            c2, cerr, ela, elo = eval_path([(tt, trk1, 495), (T7 + 60, trk2, gs2)], BTO_BIAS + dbto, BFO_BIAS + dbfo)
                            if c2 < best[0]:
                                best = (c2, ela, elo, trk2, gs2)
            print(f"  dBTO={dbto:+4.0f} us, dBFO={dbfo:+3.0f} Hz -> chi2={best[0]:5.2f}, 7thArc=({best[1]:7.3f}, {best[2]:6.3f}), trk2={best[3]}T@{best[4]}kt")

    # 3. Print top 3-leg solutions near 34.0S-35.0S and top 2-leg near 37.0S-37.6S
    print("\n=== 3. DETAILED BEST ROUTES IN PRIMARY vs SECONDARY CORRIDORS ===")
    for r in rows_out:
        if r["lat_bin"] in (-34.0, -34.5, -35.0, -37.0, -37.5):
            print(f"  Bin {r['lat_bin']}:")
            if r["best2_desc"]: print(f"    2-leg: {r['best2_desc']}")
            if r["best3_desc"]: print(f"    3-leg: {r['best3_desc']}")

    # Save JSON summary for chart generation
    out_path = Path(__file__).resolve().parent.parent / "results" / "posterior_summary.json"
    out_path.write_text(json.dumps(rows_out, indent=2, default=str))
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
