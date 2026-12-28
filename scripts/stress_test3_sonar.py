#!/usr/bin/env python3
"""
Phase 3 Stress Test 3 & Joint Synthesis:
1) Evaluate Sonar Terrain Miss-Rate Sensitivity (p_miss = 1.3%, 3%, 5%, 10%, 15%, 20%, 30%,
   plus slope-dependent canyon/scarp miss rate from AusSeabed 2014-17 gap slopes & 40NM coverage).
2) Compute exact M2 (IGRA2 wind + LRC + pre-19:41 maneuver) chi^2 across all 24 bins (28.0S-39.5S).
3) Combine all 4 Phase 3 stress tests:
   - Regime A: Baseline Phase 1-2 Inmarsat + Drift + 2014-17 Sonar miss-rate sweep (isolating Sonar sensitivity).
   - Regime B: Phase 3 Stress-Tested Physics (M2 Inmarsat + B777 Fuel Exhaustion + Expanded Historical GDP Drift + Slope-Aware 2014-17 Sonar).
   - Regime C: Regime B + Post-2017 Ocean Infinity 2018-2026 Search Coverage Adjustment (north of 35.6S).
"""
import csv
import json
import math
import os
import time
import verify_posterior as vp
import stress_test1_maneuver as st1

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_or_compute_m2_24bins():
    cache = os.path.join(BASE_DIR, "results", "m2_24bins.json")
    if os.path.exists(cache):
        return json.load(open(cache))
    s1 = json.load(open(os.path.join(BASE_DIR, "results", "stress_test1_results.json")))
    bins = [round(-28.0 - 0.5 * i, 1) for i in range(24)]
    out = {}
    for b in bins:
        kb = str(b)
        if kb in s1:
            out[kb] = s1[kb]["M2"]["chi2"]
        else:
            m2, _ = st1.solve_m2_wind_lrc(b)
            out[kb] = round(m2[0], 2)
        print(f"  M2 bin {b:5.1f}: chi2={out[kb]:.2f}", flush=True)
    json.dump(out, open(cache, "w"), indent=2)
    return out


def load_coverage_and_gaps():
    cov_path = os.path.join(BASE_DIR, "data/external/layer4/coverage_profile.csv")
    gaps_path = os.path.join(BASE_DIR, "data/external/layer4/gaps_in_2014_17_coverage.csv")
    cov = {}
    with open(cov_path, newline="") as f:
        for r in csv.DictReader(f):
            c = float(r["lat_bin_centre"])
            bn = int(r["band_nm"])
            cov.setdefault(c, {})[bn] = float(r["covered_pct"]) / 100.0
    gaps = []
    with open(gaps_path, newline="") as f:
        for r in csv.DictReader(f):
            gaps.append({
                "area": float(r["area_km2"]),
                "lat": float(r["lat"]),
                "lon": float(r["lon"]),
                "dist": float(r["dist_from_arc_km (+SE / -NW)"]),
                "depth": float(r["depth_m"]),
                "slope": float(r["slope_deg"]),
            })
    return cov, gaps


def bin_coverage(b, cov, gaps):
    """Interpolate 25NM & 40NM 2014-17 coverage and compute gap area + slope metrics for 0.5-deg bin b."""
    # coverage_profile centres at -39.375, -39.125, ..., -32.375 (0.25 deg spacing)
    if b > -32.25:
        c25, c40 = 0.0, 0.0
    else:
        c_lo = cov.get(round(b - 0.125, 3), {}).get(25, 0.0)
        c_hi = cov.get(round(b + 0.125, 3), {}).get(25, 0.0)
        c25 = 0.5 * (c_lo + c_hi) if (c_lo + c_hi) > 0 else cov.get(round(b - 0.125, 3), {}).get(25, 0.0)
        c40_lo = cov.get(round(b - 0.125, 3), {}).get(40, 0.0)
        c40_hi = cov.get(round(b + 0.125, 3), {}).get(40, 0.0)
        c40 = 0.5 * (c40_lo + c40_hi)

    sub = [g for g in gaps if b - 0.25 <= g["lat"] < b + 0.25]
    gap_km2 = sum(g["area"] for g in sub)
    # Cross-arc Gaussian weighting (sigma = 25 km ~ 13.5 NM, meaning +-25NM captures 93%, 25-40NM captures ~7%)
    gap_weighted = sum(g["area"] * math.exp(-0.5 * (g["dist"] / 25.0) ** 2) for g in sub)
    max_slope = max((g["slope"] for g in sub), default=2.0)
    # Area-weighted mean slope of gaps (proxy for local bathymetric ruggedness)
    w_slope = sum(g["area"] * g["slope"] for g in sub) / gap_km2 if gap_km2 > 0 else 2.0
    # Steep terrain boost: Broken Ridge / Diamantina Zone (33.5-36.7S) & 37.8-38.5S have canyons >15-25 deg
    steep_frac = sum(g["area"] for g in sub if g["slope"] >= 10.0) / max(1.0, gap_km2) if gap_km2 > 0 else 0.0
    return {
        "c25": c25, "c40": c40,
        "gap_km2": gap_km2, "gap_weighted": gap_weighted,
        "max_slope": max_slope, "w_slope": w_slope, "steep_frac": steep_frac,
    }


def empirical_drift_prior(b, drifter_json):
    """
    Smooth empirical WIO arrival + timing likelihood across 28.0S - 39.5S anchored to
    Stress Test 4 historical NOAA GDP drifter statistics.
    """
    # Extract band survival-adjusted WIO arrival probabilities and Reunion timing fit
    # Band centers: 28-32S -> -30.0; 34.5S -> -34.0; 36.5S -> -36.25; 37.5S -> -38.0
    anchors = []
    band_centers = {
        "28-32S_North": -30.0,
        "34.5S_UGIB": -34.0,
        "36.5S_Mid": -36.25,
        "37.5S_South": -38.0,
    }
    for k, lat_c in band_centers.items():
        rec = drifter_json.get(k)
        if not rec or rec["n_active_300d_or_wio"] == 0:
            continue
        p_wio = rec["wio_surv_pct"] / 100.0
        # Also reward matching Reunion (~508d) + Mozambique/Madagascar/Tanzania hits
        reu = rec["targets"]["Reunion"]
        # Combine WIO reachability + Reunion/WIO coastal hit plausibility
        reu_rate = max(0.01, reu["pct_surv"] / 100.0)
        err_d = abs(reu["median_err_days"]) if reu["median_err_days"] is not None else 200.0
        t_score = math.exp(-0.5 * (err_d / 180.0) ** 2)
        score = max(0.02, p_wio * (0.5 + 0.5 * t_score) + 0.25 * reu_rate)
        anchors.append((lat_c, score))
    if not anchors:
        return math.exp(-0.5 * ((b - (-34.5)) / 2.2) ** 2)
    anchors.sort(key=lambda x: x[0])
    if b <= anchors[0][0]:
        return anchors[0][1]
    if b >= anchors[-1][0]:
        return anchors[-1][1]
    for i in range(len(anchors) - 1):
        x0, y0 = anchors[i]
        x1, y1 = anchors[i + 1]
        if x0 <= b <= x1:
            w = (b - x0) / (x1 - x0)
            return y0 * (1.0 - w) + y1 * w
    return 0.1


def run_sweep():
    base_rows = json.load(open(os.path.join(BASE_DIR, "results", "posterior_summary.json")))
    base_by_bin = {r["lat_bin"]: r for r in base_rows}
    m2_bins = load_or_compute_m2_24bins()
    fuel_data = json.load(open(os.path.join(BASE_DIR, "results", "stress_test2b_results.json")))["bins"]
    cov, gaps = load_coverage_and_gaps()

    drift_path = os.path.join(BASE_DIR, "results", "stress_test4_results.json")
    drifter_json = json.load(open(drift_path)) if os.path.exists(drift_path) else {}

    bins = sorted(base_by_bin.keys(), reverse=True)
    cov_info = {b: bin_coverage(b, cov, gaps) for b in bins}

    # --- Experiment 1: Isolate Sonar Miss-Rate Sensitivity on Phase 1-2 Baseline ---
    # Notice: verify_posterior.py had S_sonar = 0.03 + 0.0012 * gap_km2 in [-38.5, -35.2).
    # Here we systematically vary p_miss_2014_17 in {0.013, 0.03, 0.05, 0.10, 0.15, 0.20, 0.30}
    # using actual 2014-17 coverage fraction c25 and gap_km2!
    miss_rates = [0.013, 0.03, 0.05, 0.10, 0.15, 0.20, 0.30]
    exp1 = {}
    print("=== Experiment 1: Pure Sonar Miss-Rate Sweep (Baseline Phase 1-2 Inmarsat + Drift, 2014-17 Coverage) ===")
    print(f"{'p_miss':>7s} | {'PeakBin':>8s} | {'P(Peak)':>8s} | {'P(37.5S)':>8s} | {'P(37.0S)':>8s} | {'P(36.5S)':>8s} | {'P(34.5S)':>8s} | {'Top3 Bins'}")
    print("-" * 96)
    for pm in miss_rates:
        posts = {}
        for b in bins:
            r = base_by_bin[b]
            ci = cov_info[b]
            # Unscanned fraction in 25NM + gap fraction inside 40NM + scanned fraction * p_miss
            # Compare against verify_posterior style so 0.03 matches baseline behavior:
            if b > -33.0:
                s_son = 0.25 + 0.75 * (1.0 - ci["c25"]) * 0.2
            elif -35.2 <= b <= -33.0:
                s_son = 0.35 * (1.0 - ci["c25"]) + ci["c25"] * max(pm, 0.10) + 0.0008 * ci["gap_km2"]
            elif -38.5 <= b < -35.2:
                # 25NM band ~ 4200 km2; unscanned = (1 - c25) + gap boost, scanned = c25 * pm
                s_son = ci["c25"] * pm + max(0.0, 1.0 - ci["c25"]) * 0.5 + 0.0012 * ci["gap_km2"]
            else:
                s_son = ci["c25"] * pm + (1.0 - ci["c25"]) * 0.5
            posts[b] = r["L_inm"] * r["L_drift"] * s_son
        tot = sum(posts.values())
        probs = {b: posts[b] / tot for b in bins}
        ranked = sorted(probs.items(), key=lambda x: -x[1])
        pk_b, pk_p = ranked[0]
        top3 = ", ".join(f"{x[0]:.1f}:{x[1]*100:.1f}%" for x in ranked[:3])
        print(f"{pm*100:6.1f}% | {pk_b:8.1f} | {pk_p*100:7.2f}% | {probs[-37.5]*100:7.2f}% | {probs[-37.0]*100:7.2f}% | {probs[-36.5]*100:7.2f}% | {probs[-34.5]*100:7.2f}% | {top3}")
        exp1[f"{pm:.3f}"] = {"p_miss": pm, "peak_bin": pk_b, "probs": {str(b): round(probs[b], 5) for b in bins}}

    # --- Experiment 2: Full Phase 3 Joint Convergence Posterior (All 4 Stress Tests Integrated!) ---
    # Combines:
    #   L_inm_M2 = exp(-0.5 * max(0, chi2_M2 - min_chi2_M2))
    #   L_fuel   = stress_test2b (Direct vs Any including Sumatra detour with BIC-style prior)
    #   L_drift  = empirical_drift_prior from Stress Test 4 (409 NOAA GDP buoys!)
    #   S_sonar  = slope-aware sonar miss model across p_miss_base + OI 2018-26 adjustment!
    print("\n=== Experiment 2: Full Phase 3 Stress-Tested Joint Posterior (M2 Inmarsat + B777 Fuel + GDP Drift + Slope-Aware Sonar) ===")
    m2_min = min(m2_bins.values())
    print(f"Minimum M2 chi^2 = {m2_min:.2f}")

    exp2 = {}
    for regime, fuel_key, include_oi_2018 in [
        ("2A_DirectFuel_2014_17_Sonar", "best_direct", False),
        ("2B_DetourAllowed_2014_17_Sonar", "best_any", False),
        ("2C_DetourAllowed_With_OI2018_26", "best_any", True),
    ]:
        print(f"\n--- Regime {regime} ---")
        print(f"{'p_miss':>7s} | {'PeakBin':>8s} | {'P(Peak)':>8s} | {'P(37.5S)':>8s} | {'P(37.0S)':>8s} | {'P(36.5S)':>8s} | {'P(34.5S)':>8s} | {'Top3 Bins'}")
        print("-" * 96)
        exp2[regime] = {}
        for pm in miss_rates:
            posts = {}
            for b in bins:
                kb = str(b)
                c2_m2 = m2_bins[kb]
                l_inm = math.exp(-0.5 * max(0.0, c2_m2 - m2_min))
                l_fuel = fuel_data[kb][fuel_key]["L_fuel"]
                l_drift = empirical_drift_prior(b, drifter_json)
                ci = cov_info[b]

                # Slope-aware local miss rate multiplier: steep scarps (slope >= 12 deg, Broken Ridge/Diamantina)
                # have higher effective sonar shadow miss rate: up to 1.8x base pm!
                slope_mult = 1.0 + 0.04 * max(0.0, ci["max_slope"] - 5.0)
                eff_pm = min(0.65, pm * slope_mult)

                # Effective unscanned + cross-arc weighted gap survival inside 2014-17
                # Note: c25 is scanned fraction within +-25 NM; 2014-17 gaps weighted by cross-arc proximity
                s_14_17 = ci["c25"] * eff_pm + (1.0 - ci["c25"]) * 0.85 + 0.0010 * ci["gap_weighted"]
                if include_oi_2018:
                    # 2018 OI swept +-25 NM from 25S to 35.6S (~88% high-conf + ~12% steep canyon residual),
                    # and 2025-26 OI targeted 33-36S (~15,000 km2 partial sweep ~65% remaining in core)
                    if b >= -35.6:
                        s_son = min(s_14_17, 0.10 + eff_pm * 0.85) * 0.70 + 0.0005 * ci["gap_weighted"]
                    else:
                        s_son = s_14_17
                else:
                    s_son = s_14_17

                posts[b] = l_inm * l_fuel * l_drift * s_son
            tot = sum(posts.values()) or 1e-30
            probs = {b: posts[b] / tot for b in bins}
            ranked = sorted(probs.items(), key=lambda x: -x[1])
            pk_b, pk_p = ranked[0]
            top3 = ", ".join(f"{x[0]:.1f}:{x[1]*100:.1f}%" for x in ranked[:3])
            print(f"{pm*100:6.1f}% | {pk_b:8.1f} | {pk_p*100:7.2f}% | {probs[-37.5]*100:7.2f}% | {probs[-37.0]*100:7.2f}% | {probs[-36.5]*100:7.2f}% | {probs[-34.5]*100:7.2f}% | {top3}")
            exp2[regime][f"{pm:.3f}"] = {
                "p_miss": pm, "peak_bin": pk_b,
                "probs": {str(b): round(probs[b], 5) for b in bins},
                "ranked_top5": [(b, round(p, 5)) for b, p in ranked[:5]],
            }

    # Detailed 24-bin component breakdown at reference p_miss = 0.15 in Regime 2B & 2C
    breakdown = []
    for b in bins:
        kb = str(b)
        ci = cov_info[b]
        breakdown.append({
            "lat_bin": b,
            "arc_lon": base_by_bin[b]["arc_lon"],
            "chi2_baseline_eff": base_by_bin[b]["eff_chi2"],
            "chi2_M2_wind": m2_bins[kb],
            "L_fuel_direct": fuel_data[kb]["best_direct"]["L_fuel"],
            "L_fuel_any": fuel_data[kb]["best_any"]["L_fuel"],
            "L_drift_emp": round(empirical_drift_prior(b, drifter_json), 4),
            "c25_2014_17": round(ci["c25"], 3),
            "gap_km2": round(ci["gap_km2"], 1),
            "gap_weighted_km2": round(ci["gap_weighted"], 1),
            "max_slope_deg": round(ci["max_slope"], 1),
            "P_base_3pct": base_by_bin[b]["post_prob"],
            "P_2A_pm15": exp2["2A_DirectFuel_2014_17_Sonar"]["0.150"]["probs"][kb],
            "P_2B_pm15": exp2["2B_DetourAllowed_2014_17_Sonar"]["0.150"]["probs"][kb],
            "P_2C_pm15": exp2["2C_DetourAllowed_With_OI2018_26"]["0.150"]["probs"][kb],
        })

    out = {"exp1_sonar_only": exp1, "exp2_joint": exp2, "breakdown_pm15": breakdown}
    json.dump(out, open(os.path.join(BASE_DIR, "results", "stress_test3_results.json"), "w"), indent=2)
    print("\nSaved stress_test3_results.json")


if __name__ == "__main__":
    run_sweep()
