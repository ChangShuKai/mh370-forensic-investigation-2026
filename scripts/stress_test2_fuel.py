#!/usr/bin/env python3
"""
Phase 3 Stress Test 2:
B777-200ER (9M-MRO / Rolls-Royce Trent 892) Physics-Based Fuel Exhaustion Model
combined with IGRA2 measured upper-air temperature and wind soundings (2014-03-07/08).

Calibrated against:
  1) 9M-MRO ACARS takeoff (49,100 kg) -> 17:07:49 UTC remaining (43,800 kg, 5,300 kg burned in climb/TOC)
  2) KUL-PEK planned 5h34m mission burn (~37,200 kg total)
  3) B777-200ER/Trent 892 FCOM LRC & M0.84 cruise fuel-flow envelope.
"""
import json
import math
import time
import verify_mh370 as vm
import verify_posterior as vp
import igra_wind as iw

WF = iw.IGRA2WindField()

# 9M-MRO Reference Mass & Geometry (Boeing 777-200ER)
ZFW_KG = 174000.0
FUEL_TO_KG = 49100.0
FUEL_1707_KG = 43800.0  # ACARS DATA-2 at 17:07:49 UTC (t=61669s)
T_1642 = vm.t2s("16:41:43")
T_1707 = vm.t2s("17:07:49")
T_1721 = vm.t2s("17:21:04")
T_1822 = vm.t2s("18:22:12")
T_1941 = vp.OBS_T[2][0]
T_0011 = vp.OBS_T[7][0]
T_0019 = vp.OBS_T[8][0]

S_WING = 427.8      # m^2
G0 = 9.80665
AR_EFFECTIVE = 8.68
E_OSWALD = 0.825
K_INDUCED = 1.0 / (math.pi * AR_EFFECTIVE * E_OSWALD)  # ~0.04445
CD0 = 0.0156


def wave_drag_cd(mach, cl):
    """Smooth transonic drag-divergence rise above M_dd(C_L) for supercritical B777 wing."""
    m_dd = 0.832 - 0.10 * max(0.0, cl - 0.45)
    if mach <= m_dd:
        return 0.0
    dm = mach - m_dd
    return 0.42 * (dm ** 2.2)


def fuel_flow_kghr(mass_kg, fl, mach, temp_c, pda_pct=1.5, packs_off=False):
    """
    Physical Trent 892 total fuel flow (kg/hr) at given gross mass, flight level, Mach, OAT.
    TSFC_0 calibrated so KUL->PEK (5h34m) + 17:07-18:22 burn match Boeing 777-200ER/Trent 892 FCOM.
    """
    p_pa = iw.fl_to_pressure_hpa(fl) * 100.0
    t_k = temp_c + 273.15
    q = 0.7 * p_pa * mach * mach
    cl = (mass_kg * G0) / (q * S_WING)
    cd = CD0 + K_INDUCED * cl * cl + wave_drag_cd(mach, cl)
    drag_n = q * S_WING * cd

    # Trent 892 cruise TSFC ~ 15.2 mg/(N*s) = 0.0547 kg/(N*hr) at M0.82, T=218K
    tsfc_base = 0.0546 * math.sqrt(t_k / 218.0) * (1.0 + 0.35 * (mach - 0.82))
    ff = drag_n * tsfc_base
    ff *= (1.0 + pda_pct / 100.0)
    if packs_off:
        ff *= 0.985  # ~1.5% bleed-air off savings
    return ff


def lrc_mach_for_state(mass_kg, fl):
    """Approximate B777-200ER Long Range Cruise Mach vs weight and altitude (175-220t, FL350-FL410)."""
    # Optimal W/delta scales LRC Mach smoothly between ~0.838 (heavy/low) and ~0.790 (light/high)
    delta = iw.fl_to_pressure_hpa(fl) / 1013.25
    w_over_delta = (mass_kg / 1000.0) / delta  # ~ 800 to 1100
    m = 0.835 - 0.00011 * max(0.0, 950.0 - w_over_delta)
    return max(0.780, min(0.842, m))


def calibrate_and_verify():
    print("=== B777-200ER / Trent 892 Fuel Model Calibration Check ===")
    for mass in (215000.0, 195000.0, 180000.0):
        for fl in (350, 370, 390):
            for m in (0.80, 0.82, 0.84):
                t_c = iw.fl_to_isa_temp_c(fl) + 3.0
                ff = fuel_flow_kghr(mass, fl, m, t_c, pda_pct=1.5, packs_off=False)
                print(f"  W={mass/1000:.0f}t FL{fl} M{m:.2f} (ISA+3): FF={ff:.0f} kg/hr ({ff/2:.0f}/eng)")

    # Verify KUL-PEK 5h34m planned burn (0.43h climb 5300kg + 5.13h cruise FL350->390 M0.84):
    w = ZFW_KG + FUEL_1707_KG
    rem_pek = FUEL_1707_KG
    for min_i in range(308):  # 5.13h remaining
        fl = 350 if min_i < 120 else (370 if min_i < 240 else 390)
        ff = fuel_flow_kghr(w, fl, 0.84, iw.fl_to_isa_temp_c(fl) + 4.0, pda_pct=1.5)
        burn = ff / 60.0
        w -= burn
        rem_pek -= burn
    burned_pek = FUEL_TO_KG - rem_pek
    print(f"  Simulated KUL-PEK 5h34m burn (PDA=1.5%): {burned_pek:.0f} kg (MAS plan: 37,200 kg)")

    # Simulate 17:07:49 -> 18:22:12 (known radar leg: IGARI M0.84 -> KB M0.87 FL385 -> Penang M0.84 -> LR)
    w = ZFW_KG + FUEL_1707_KG
    fuel = FUEL_1707_KG
    # 17:07:49 - 17:21:04 (13.25 min at FL350 M0.84 near 6N 103E)
    # 17:21:04 - 17:52:00 (31 min climb/dash over KB FL385 M0.86-0.87 + climb cost ~350 kg)
    # 17:52:00 - 18:22:12 (30.2 min Malacca Strait FL350-360 M0.84)
    _, _, tc1, _, _, _ = WF.query(6.0, 102.5, T_1707, 350)
    ff1 = fuel_flow_kghr(w, 350, 0.84, tc1, pda_pct=1.5)
    b1 = ff1 * ((T_1721 - T_1707) / 3600.0)
    w -= b1; fuel -= b1

    _, _, tc2, _, _, _ = WF.query(6.1, 101.0, 63600.0, 385)
    ff2 = fuel_flow_kghr(w, 385, 0.865, tc2, pda_pct=1.5)
    b2 = ff2 * (1856.0 / 3600.0) + 320.0  # climb FL350->FL385 penalty
    w -= b2; fuel -= b2

    _, _, tc3, _, _, _ = WF.query(6.0, 98.0, 65400.0, 360)
    ff3 = fuel_flow_kghr(w, 360, 0.84, tc3, pda_pct=1.5)
    b3 = ff3 * ((T_1822 - (T_1721 + 1856.0)) / 3600.0)
    w -= b3; fuel -= b3
    print(f"  Fuel remaining at 18:22:12 LR fix: {fuel:.0f} kg (burned 17:07->18:22: {FUEL_1707_KG - fuel:.0f} kg)")
    return fuel


def simulate_route_fuel(lat_tgt, fuel_1822, fl_post, speed_mode, pda_pct=1.5, packs_off=False, pre1941_mode="direct"):
    """
    Simulate exact fuel burn from 18:22:12 LR to 00:19:29 UTC along the Inmarsat-consistent
    path reaching lat_tgt on the 7th Arc, using real IGRA2 temperatures and winds.
    """
    lon_end = vm.solve_arc_lon(T_0019, 18400, lat_tgt, fl_post * 0.03048)
    if lon_end is None:
        return None

    # Pre-19:41 segment (18:22:12 -> 19:41:03 = 78.85 min)
    w = ZFW_KG + fuel_1822
    fuel = fuel_1822

    # Choose 19:41 entry point along 2nd Arc consistent with corridor
    if pre1941_mode == "ugib_low":
        # UGIB style: N571 offset + descent FL250/FL100 around IGOGU-NOPEK-BEDAX + climb to fl_post
        lat1941 = 2.0
        lon1941 = vm.solve_arc_lon(T_1941, 11500, lat1941, fl_post * 0.03048)
        # 25 min cruise/descent M0.82 + 30 min low-alt FL150 M0.60 + 23.85 min climb/cruise to fl_post
        b_pre = (
            fuel_flow_kghr(w, 350, 0.83, -44.0, pda_pct, packs_off) * (25.0 / 60.0)
            + fuel_flow_kghr(w - 2500, 150, 0.58, -12.0, pda_pct, packs_off) * (30.0 / 60.0)
            + fuel_flow_kghr(w - 5500, fl_post, 0.82, -52.0, pda_pct, packs_off) * (23.85 / 60.0)
            + 480.0  # re-climb fuel penalty FL150 -> FL390
        )
    else:
        # Direct early turn (~18:28-18:39) onto SIO corridor without holding/loitering
        lat1941 = max(-1.5, min(0.3, -0.3 + 0.35 * (lat_tgt + 37.2)))
        lon1941 = vm.solve_arc_lon(T_1941, 11500, lat1941, fl_post * 0.03048)
        # Check physical reachability from LR in 78.85 min
        d_pre_km = vm.gc_dist_km(vp.LR[0], vp.LR[1], lat1941, lon1941)
        gs_pre_req = (d_pre_km / 1.852) / ((T_1941 - T_1822) / 3600.0)
        m_pre = max(0.75, min(0.86, gs_pre_req / 585.0))
        _, _, tc_p, _, _, _ = WF.query(3.0, 95.0, 68500.0, 360)
        b_pre = fuel_flow_kghr(w, 360, m_pre, tc_p, pda_pct, packs_off) * ((T_1941 - T_1822) / 3600.0)
        if fl_post > 360:
            b_pre += (fl_post - 360) * 8.5  # minor step-climb fuel penalty

    w -= b_pre
    fuel -= b_pre

    # Post-19:41 trajectory to reach (lat_tgt, lon_end) at T_0019 (4.6406 hr)
    d_post_km = vm.gc_dist_km(lat1941, lon1941, lat_tgt, lon_end)
    dt_post_hr = (T_0019 - T_1941) / 3600.0
    gs_req_kts = (d_post_km / 1.852) / dt_post_hr
    brg = vm.gc_bearing_deg(lat1941, lon1941, lat_tgt, lon_end)

    # First check what Mach is ACTUALLY required to cover d_post_km in 4.6406 hr against IGRA2 winds!
    lat, lon = lat1941, lon1941
    # Quick pass to find average wind effect along corridor
    th = math.radians(brg)
    tx, ty = math.sin(th), math.cos(th)

    # Integrate in 3-minute steps from 19:41:03 to 00:35:00 (past 00:19 to find exact flameout time!)
    n_steps_0019 = int(round((T_0019 - T_1941) / 120.0))
    dt_s = (T_0019 - T_1941) / n_steps_0019
    dt_hr = dt_s / 3600.0

    # If speed_mode == "required_gs", solve exact Mach at each step needed to achieve gs_req_kts
    # If speed_mode == "LRC", run autopilot LRC Mach and check both where it lands and remaining fuel!
    fuel_0011 = None
    fuel_0019 = None
    t_flameout = None
    lat_curr, lon_curr = lat1941, lon1941
    mach_hist = []

    for step in range(n_steps_0019 + 20):  # +40 min past 00:19 if still has fuel
        t_cur = T_1941 + step * dt_s
        u_kts, v_kts, temp_c, _, _, a_kts = WF.query(lat_curr, lon_curr, min(t_cur, T_0019), fl_post)
        cur_brg = vm.gc_bearing_deg(lat_curr, lon_curr, lat_tgt, lon_end) if (speed_mode == "required_gs" and step < n_steps_0019) else brg
        th = math.radians(cur_brg)
        tx, ty = math.sin(th), math.cos(th)
        w_par = u_kts * tx + v_kts * ty
        w_perp = u_kts * ty - v_kts * tx

        if speed_mode == "required_gs":
            tas_req = math.hypot(max(300.0, gs_req_kts - w_par), w_perp)
            mach = tas_req / a_kts
        elif speed_mode == "LRC":
            mach = lrc_mach_for_state(w, fl_post)
            tas_req = mach * a_kts
        else:
            mach = float(speed_mode)
            tas_req = mach * a_kts

        mach_hist.append(mach)
        gs_cur = math.sqrt(max(100.0, tas_req * tas_req - w_perp * w_perp)) + w_par
        ff = fuel_flow_kghr(w, fl_post, min(0.89, max(0.68, mach)), temp_c, pda_pct, packs_off)
        burn = ff * dt_hr

        if fuel > 0.0 and fuel - burn <= 0.0 and t_flameout is None:
            frac = fuel / burn
            t_flameout = t_cur + frac * dt_s

        fuel -= burn
        w = max(ZFW_KG, w - burn)

        if abs((t_cur + dt_s) - T_0011) < dt_s * 0.6 and fuel_0011 is None:
            fuel_0011 = fuel
        if step == n_steps_0019 - 1:
            fuel_0019 = fuel
            lat_0019, lon_0019 = lat_curr, lon_curr

        lat_curr, lon_curr, brg = vm.step_pos(lat_curr, lon_curr, cur_brg, gs_cur, dt_s, "lnav")

    return {
        "lat_tgt": lat_tgt,
        "fl": fl_post,
        "speed_mode": speed_mode,
        "gs_req_kts": round(gs_req_kts, 1),
        "mach_mean": round(sum(mach_hist[:n_steps_0019]) / n_steps_0019, 4),
        "mach_max": round(max(mach_hist[:n_steps_0019]), 4),
        "fuel_0011_kg": round(fuel_0011, 0) if fuel_0011 is not None else None,
        "fuel_0019_kg": round(fuel_0019, 0),
        "t_flameout_utc": vm.s2t(t_flameout) if hasattr(vm, "s2t") else f"{int(t_flameout//3600)%24:02d}:{int((t_flameout%3600)//60):02d}:{int(t_flameout%60):02d}" if t_flameout else ">00:59",
        "t_flameout_min_rel_001730": round((t_flameout - vm.t2s("00:17:30")) / 60.0, 1) if t_flameout else None,
        "lat_at_0019": round(lat_0019, 3),
    }


def main():
    fuel_1822 = calibrate_and_verify()

    print("\n=== Test A: Required-GS Fuel Balance Across 34.23S - 38.5S (Normal PDA=1.5%, Packs ON) ===")
    print(f"{'Lat':>7s} | {'FL':>4s} | {'GS_req':>6s} | {'Mach':>6s} | {'Rem@00:11':>9s} | {'Rem@00:19':>9s} | {'Flameout':>8s} | {'dt(00:17:30)':>12s} | Status")
    print("-" * 92)
    rows = []
    for lat_tgt in (-34.234, -34.5, -35.5, -36.5, -37.0, -37.5, -38.0, -38.5):
        for fl in (350, 390):
            pre_m = "ugib_low" if lat_tgt >= -34.6 else "direct"
            r = simulate_route_fuel(lat_tgt, fuel_1822, fl, "required_gs", pda_pct=1.5, packs_off=False, pre1941_mode=pre_m)
            # Also test direct early turn for 34.5S (if holding)
            dt_m = r["t_flameout_min_rel_001730"]
            if r["mach_max"] > 0.87:
                status = "EXCEEDS MMO (>0.87)"
            elif dt_m is not None and dt_m < -6.5:
                status = "STARVES EARLY (<00:11)"
            elif dt_m is not None and -6.5 <= dt_m <= 4.0:
                status = "EXACT FUEL WINDOW"
            else:
                status = "EXCESS FUEL (>00:21)"
            print(f"{lat_tgt:7.3f} | {fl:4d} | {r['gs_req_kts']:6.1f} | {r['mach_mean']:6.4f} | {r['fuel_0011_kg']:9.0f} | {r['fuel_0019_kg']:9.0f} | {r['t_flameout_utc']:>8s} | {str(dt_m):>12s} | {status}")
            rows.append({**r, "pda": 1.5, "packs_off": False, "status": status})

    print("\n=== Test B: Uncertainty Sensitivity (Packs OFF + PDA=0.0% vs PDA=+2.5%, Direct Early Turn) ===")
    sens = []
    for lat_tgt in (-34.234, -34.5, -36.5, -37.0, -37.5, -38.5):
        for fl, pda, po, label in [
            (390, 0.0, True, "Best-Range(FL390,PacksOff,0%PDA)"),
            (390, 1.5, False, "Nominal-High(FL390,PacksOn,1.5%PDA)"),
            (350, 1.5, False, "Nominal-Mid(FL350,PacksOn,1.5%PDA)"),
            (350, 2.5, False, "High-Drag(FL350,PacksOn,2.5%PDA)"),
        ]:
            r = simulate_route_fuel(lat_tgt, fuel_1822, fl, "required_gs", pda_pct=pda, packs_off=po, pre1941_mode="direct")
            dt_m = r["t_flameout_min_rel_001730"]
            print(f"  {lat_tgt:7.3f} | {label:35s} | M={r['mach_mean']:.4f} | Rem0019={r['fuel_0019_kg']:+6.0f} kg | FE={r['t_flameout_utc']} ({dt_m:+.1f}m)")
            sens.append({**r, "scenario": label, "pda": pda, "packs_off": po})

    print("\n=== Test C: True Autopilot LRC / M0.82 / M0.84 Reach from BEDAX (UGIB) vs Direct Turn ===")
    for name, pre_m, fl, spd in [
        ("UGIB BEDAX LRC FL390 (PacksOff,1.5%)", "ugib_low", 390, "LRC"),
        ("UGIB BEDAX LRC FL390 (PacksOn,1.5%)", "ugib_low", 390, "LRC"),
        ("Direct Early Turn LRC FL390 (PacksOn)", "direct", 390, "LRC"),
        ("Direct Early Turn M0.82 FL370 (PacksOn)", "direct", 370, 0.82),
        ("Direct Early Turn M0.84 FL350 (PacksOn)", "direct", 350, 0.84),
    ]:
        po = "PacksOff" in name
        r = simulate_route_fuel(-36.5, fuel_1822, fl, spd, pda_pct=1.5, packs_off=po, pre1941_mode=pre_m)
        print(f"  {name:42s} -> lat@00:19={r['lat_at_0019']:.2f}, Rem0019={r['fuel_0019_kg']:+.0f} kg, FE={r['t_flameout_utc']}")

    out_p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "stress_test2_results.json")
    with open(out_p, "w") as f:
        json.dump({"fuel_1822_kg": round(fuel_1822, 0), "grid": rows, "sensitivity": sens}, f, indent=2)
    print("\nSaved stress_test2_results.json")


if __name__ == "__main__":
    main()
