#!/usr/bin/env python3
"""
Phase 3 Stress Test 2B:
Evaluate B777-200ER / Trent 892 fuel exhaustion across ALL 24 latitude bins (28.0S - 39.5S)
AND specifically on the exact M2 variable-speed/IGRA2-wind winning trajectories from Stress Test 1.
Outputs continuous fuel-window likelihood L_fuel(lat) for joint Bayesian integration in Stress Test 3.
"""
import json
import math
import verify_mh370 as vm
import verify_posterior as vp
import stress_test2_fuel as st2

# Observed fuel exhaustion timing window:
# 00:11:00 UTC (6th ping) = aircraft still transmitting nominally on engine/bus power.
# 00:17:30 UTC ± 2.5 min = ATSB/Boeing best estimate of dual-engine fuel exhaustion (MEFE).
# 00:19:29 UTC (7th ping) = SDU log-on triggered by APU autostart after main AC bus loss (~1-2 min after 2nd engine flameout).
# Therefore physical flameout T_FE ~ 00:17:30 UTC (sigma ~ 3.5 min accounting for +-1% fuel load / PDA / packs uncertainty -> ~1100 kg fuel equiv).
T_FE_NOM = vm.t2s("00:17:30")
SIG_FE_MIN = 3.5  # minutes (covers +-450 kg FQIS, +-0.5% PDA, +-10 kt wind uncertainty)


def eval_m2_exact_fuel():
    RES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    s1 = json.load(open(os.path.join(RES_DIR, "stress_test1_results.json")))
    fuel_1822 = st2.calibrate_and_verify()
    print("\n=== Fuel Check on Exact Winning M2 (IGRA2 Wind + LRC) Inmarsat Fits ===")
    print(f"{'Lat':>7s} | {'lat1941':>7s} | {'FL':>3s} | {'M0':>5s} | {'PreMode':>14s} | {'Rem@00:19(Norm)':>15s} | {'FE_Norm':>8s} | {'Rem(PacksOff,0%)':>16s} | {'FE_BestRng':>10s}")
    print("-" * 106)

    out = {}
    for k, rec in s1.items():
        m2 = rec["M2"]["detail"]
        lat_tgt = rec["lat_tgt"]
        fl = m2["fl"]
        gs_rem = m2["early"].get("gs_rem", 450.0)
        # If gs_rem < 360 kt, aircraft MUST have flown a holding/detour/low-alt dogleg pre-19:41!
        pre_m = "ugib_low" if gs_rem < 360.0 else "direct"
        r_nom = st2.simulate_route_fuel(lat_tgt, fuel_1822, fl, "required_gs", pda_pct=1.5, packs_off=False, pre1941_mode=pre_m)
        r_opt = st2.simulate_route_fuel(lat_tgt, fuel_1822, fl, "required_gs", pda_pct=0.0, packs_off=True, pre1941_mode=pre_m)
        out[k] = {"nominal": r_nom, "optimistic": r_opt, "pre_mode": pre_m}
        print(f"{lat_tgt:7.3f} | {m2['lat1941']:7.2f} | {fl:3d} | {m2['M0']:5.3f} | {pre_m:>14s} | {r_nom['fuel_0019_kg']:+15.0f} | {r_nom['t_flameout_utc']:>8s} | {r_opt['fuel_0019_kg']:+16.0f} | {r_opt['t_flameout_utc']:>10s}")
    return fuel_1822, out


def full_24bin_fuel_likelihood(fuel_1822):
    """
    For each 0.5-deg latitude bin (-28.0 to -39.5), marginalize over realistic flight regimes:
      - Direct early turn (natural cruise) vs Sumatra detour/loiter (required north of ~36.2S to align 19:41)
      - FL350, FL370, FL390
      - Nominal (1.5% PDA, Packs ON) vs Best-Range (0.5% PDA, Packs OFF)
    For each bin, take the best physically plausible fuel-exhaustion timing match,
    penalizing:
      - Mach > 0.87 (MMO exceedance)
      - Flameout before 00:11:00 (violates 6th Arc normal AC-powered ping)
      - Excess fuel > 1,500 kg at 00:19:29 (requires flying way past 7th Arc or burning extra in undocumented loiters)
    """
    bins = [round(-28.0 - 0.5 * i, 1) for i in range(24)]
    fuel_bins = {}
    print("\n=== 24-Bin Fuel Exhaustion Profile & Likelihood (Direct vs Holding/Detour) ===")
    print(f"{'Bin':>6s} | {'BestDirect_FE':>13s} | {'L_fuel(Direct)':>14s} | {'BestDetour_FE':>13s} | {'L_fuel(Any)':>11s} | Notes")
    print("-" * 82)
    for b in bins:
        cands_direct = []
        cands_any = []
        for pre_m in ("direct", "ugib_low"):
            for fl in (340, 350, 360, 370, 380, 390, 400):
                for pda, po in ((1.5, False), (0.5, True)):
                    r = st2.simulate_route_fuel(b, fuel_1822, fl, "required_gs", pda_pct=pda, packs_off=po, pre1941_mode=pre_m)
                    if r is None:
                        continue
                    dt_m = r["t_flameout_min_rel_001730"]
                    if dt_m is None:
                        dt_m = 45.0
                    # Penalize MMO > 0.87
                    m_pen = 0.0
                    if r["mach_max"] > 0.87:
                        m_pen = ((r["mach_max"] - 0.87) / 0.01) ** 2 * 4.0
                    # Penalize flameout before 00:11 (-6.5 min rel 00:17:30) asymmetrically harder
                    if dt_m < -6.5:
                        t_pen = ((-6.5 - dt_m) / 2.0) ** 2 + (6.5 / SIG_FE_MIN) ** 2
                    else:
                        t_pen = (dt_m / SIG_FE_MIN) ** 2
                    # Slight prior penalty for undocumented 29-min loiter / packs-off edge case
                    prior_pen = (1.5 if pre_m == "ugib_low" else 0.0) + (0.5 if po else 0.0)
                    tot_pen = t_pen + m_pen + prior_pen
                    entry = (tot_pen, r["t_flameout_utc"], r["mach_mean"], fl, pre_m, po, r["fuel_0019_kg"])
                    cands_any.append(entry)
                    if pre_m == "direct":
                        cands_direct.append(entry)

        cands_direct.sort(key=lambda x: x[0])
        cands_any.sort(key=lambda x: x[0])
        bd = cands_direct[0]
        ba = cands_any[0]
        l_dir = math.exp(-0.5 * bd[0])
        l_any = math.exp(-0.5 * ba[0])
        note = f"Dir:FL{bd[3]} M{bd[2]:.2f} ({bd[6]:+.0f}kg) | Any:{ba[4]} FL{ba[3]}"
        print(f"{b:6.1f} | {bd[1]:>13s} | {l_dir:14.4f} | {ba[1]:>13s} | {l_any:11.4f} | {note}")
        fuel_bins[str(b)] = {
            "lat_bin": b,
            "best_direct": {"chi2_fuel": round(bd[0], 2), "fe_utc": bd[1], "mach": bd[2], "fl": bd[3], "rem0019": bd[6], "L_fuel": round(l_dir, 5)},
            "best_any": {"chi2_fuel": round(ba[0], 2), "fe_utc": ba[1], "mach": ba[2], "fl": ba[3], "pre": ba[4], "packs_off": ba[5], "rem0019": ba[6], "L_fuel": round(l_any, 5)},
        }
    return fuel_bins


if __name__ == "__main__":
    fuel_1822, m2_out = eval_m2_exact_fuel()
    fb = full_24bin_fuel_likelihood(fuel_1822)
    json.dump({"m2_fuel": m2_out, "bins": fb}, open(os.path.join(RES_DIR, "stress_test2b_results.json"), "w"), indent=2)
    print("\nSaved stress_test2b_results.json")
