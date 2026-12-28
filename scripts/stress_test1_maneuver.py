#!/usr/bin/env python3
"""
Phase 3 Stress Test 1:
Relax constant-speed and simple-leg assumptions; quantify minimum achievable chi^2
and AICc/BIC across target latitudes (34.23S, 34.5S, 35.5S, 36.5S, 37.0S, 37.5S, 38.5S)
under progressive physical flight-envelope relaxations (M1 -> M4) using real IGRA2 winds.
"""
import json
import math
import time
import verify_mh370 as vm
import verify_posterior as vp
import igra_wind as iw

WF = iw.IGRA2WindField()
# OBS_T indices:
# 0: 18:25:27 (BTO=12520, BFO=142)
# 1: 18:39:58 (BTO=None,  BFO=88)
# 2: 19:41:03 (BTO=11500, BFO=111)
# 3: 20:41:05 (BTO=11740, BFO=141)
# 4: 21:41:27 (BTO=12780, BFO=168)
# 5: 22:41:22 (BTO=14540, BFO=204)
# 6: 23:14:03 (BTO=None,  BFO=217)
# 7: 00:11:00 (BTO=18040, BFO=252)
# 8: 00:19:29 (BTO=18400, BFO=None)

SIG_BTO = 43.0
SIG_BFO = 7.0
N_OBS = 15  # 7 BTO + 8 BFO
T_1822 = vm.t2s("18:22:12")
T_1941 = vp.OBS_T[2][0]  # 70863.0
T_0019 = vp.OBS_T[8][0]  # 87569.0


def fast_pred_vs(lat, lon, gs_kts, trk_deg, idx, h_km, vs_fpm=0.0):
    bto, bfo = vp.fast_pred(lat, lon, gs_kts, trk_deg, vp.OBS_T[idx][0], h_km=h_km)
    if vs_fpm != 0.0 and bfo is not None:
        # Exact vertical sensitivity from verify_mh370 / verify_extended (~17.515 Hz per 1000 fpm at 36000 km range)
        # Recompute exact with verify_mh370 if needed, or compute unit vertical Doppler precisely:
        bto_v, bfo_v, _ = vm.predict_bto_bfo(lat, lon, gs_kts, trk_deg, vp.OBS_T[idx][0], h_km=h_km, vs_fpm=vs_fpm)
        return bto_v, bfo_v
    return bto, bfo


def eval_chi2_point(idx, lat, lon, gs_kts, trk_deg, h_km, vs_fpm=0.0):
    t_s, bto_m, bfo_m, _ = vp.OBS_T[idx]
    bto_p, bfo_p = fast_pred_vs(lat, lon, gs_kts, trk_deg, idx, h_km, vs_fpm)
    c2 = 0.0
    rbto = rbfo = None
    if bto_m is not None:
        rbto = bto_p - bto_m
        c2 += (rbto / SIG_BTO) ** 2
    if bfo_m is not None:
        rbfo = bfo_p - bfo_m
        c2 += (rbfo / SIG_BFO) ** 2
    return c2, rbto, rbfo


def optimize_early_segment(lat1941, lon1941, allow_descent_1840=False):
    """
    Evaluate best chi^2 for observations 0 (18:25:27) and 1 (18:39:58) starting at
    LR (18:22:12, 6.583, 96.329) and reaching (lat1941, lon1941) by 19:41:03.
    Returns (best_c2_01, feasible_flag, detail_dict).
    """
    # Check total geodesic distance LR -> P1941 in 4731 s (1.3142 hr)
    d_direct = vm.gc_dist_km(vp.LR[0], vp.LR[1], lat1941, lon1941)
    max_dist_km = 515.0 * 1.852 * (T_1941 - T_1822) / 3600.0  # ~1253 km
    if d_direct > max_dist_km:
        return 1e9, False, {"reason": f"dist {d_direct:.1f} > {max_dist_km:.1f}"}

    # Case A: Early turn (between 18:26 and 18:40) on level flight (~FL350-385)
    best = (1e9, None)
    for t_turn in range(66340, 67190, 30):
        for trk_nw in (294.0, 296.5, 299.0):
            for gs_nw in (480.0, 495.0, 510.0):
                la0, lo0, tr0 = vm.step_pos(vp.LR[0], vp.LR[1], trk_nw, gs_nw, vp.OBS_T[0][0] - T_1822, "ctt")
                c0, rb0, rf0 = eval_chi2_point(0, la0, lo0, gs_nw, tr0, 11.2)
                if c0 > 4.0:
                    continue
                la_t, lo_t, _ = vm.step_pos(vp.LR[0], vp.LR[1], trk_nw, gs_nw, t_turn - T_1822, "ctt")
                brg = vm.gc_bearing_deg(la_t, lo_t, lat1941, lon1941)
                dist_rem = vm.gc_dist_km(la_t, lo_t, lat1941, lon1941)
                dt_rem = T_1941 - t_turn
                gs_rem = (dist_rem / 1.852) / (dt_rem / 3600.0)
                if not (340.0 <= gs_rem <= 525.0):
                    # Try allowing slight intermediate loiter if too slow (only in allow_descent_1840 mode)
                    if not (allow_descent_1840 and 150.0 <= gs_rem < 340.0):
                        continue
                    gs_1840 = 455.0
                else:
                    gs_1840 = gs_rem
                la1, lo1, tr1 = vm.step_pos(la_t, lo_t, brg, gs_1840, vp.OBS_T[1][0] - t_turn, "ctt")
                c1, _, rf1 = eval_chi2_point(1, la1, lo1, gs_1840, tr1, 11.2)
                tot = c0 + c1
                if tot < best[0]:
                    best = (tot, {"mode": "early_turn", "t_turn": t_turn, "gs_nw": gs_nw, "gs_rem": gs_rem, "c0": c0, "c1": c1})

    # Case B: Late turn / descent over Andaman-Sumatra (UGIB style, only when allow_descent_1840=True)
    if allow_descent_1840:
        for trk_nw in (295.0, 297.0, 300.0):
            for gs_nw in (485.0, 500.0):
                la0, lo0, tr0 = vm.step_pos(vp.LR[0], vp.LR[1], trk_nw, gs_nw, vp.OBS_T[0][0] - T_1822, "ctt")
                c0, _, _ = eval_chi2_point(0, la0, lo0, gs_nw, tr0, 11.2)
                la1, lo1, tr1 = vm.step_pos(vp.LR[0], vp.LR[1], trk_nw, gs_nw, vp.OBS_T[1][0] - T_1822, "ctt")
                # Still heading NW at 18:39:58 while descending at ~ -2600 fpm
                for vs in (-2400.0, -2600.0, -2800.0):
                    c1, _, rf1 = eval_chi2_point(1, la1, lo1, gs_nw, tr1, 9.0, vs_fpm=vs)
                    tot = c0 + c1
                    # Check remaining time from (la1, lo1) at 18:39:58 to (lat1941, lon1941) at 19:41:03 (3665 s)
                    d_rem = vm.gc_dist_km(la1, lo1, lat1941, lon1941)
                    gs_need = (d_rem / 1.852) / (3665.0 / 3600.0)
                    if gs_need <= 515.0 and tot < best[0]:
                        best = (tot, {"mode": "late_turn_descent", "vs_1840": vs, "gs_need_after": gs_need, "c0": c0, "c1": c1})

    return best[0], best[1] is not None, best[1]


def propagate_wind_path(lat0, lon0, fl_sched, mach_sched, trk_sched, nav_mode="lnav", use_wind=True):
    """
    Propagate from T_1941 (70863 s) to T_0019 (87569 s) in 60s RK2 steps.
    fl_sched(t), mach_sched(t), trk_sched(t, cur_trk) return current FL, Mach, and track/heading.
    """
    t = T_1941
    lat, lon = lat0, lon0
    trk_ref = trk_sched(t, None)

    obs_indices = [2, 3, 4, 5, 6, 7, 8]
    obs_ptr = 0
    obs_states = {}

    def step_dt(t_cur, la, lo, dt, trk_cur):
        fl = fl_sched(t_cur)
        mach = mach_sched(t_cur)
        if use_wind:
            u_kts, v_kts, temp_c, _, _, a_kts = WF.query(la, lo, t_cur, fl)
            tas_kts = mach * a_kts
        else:
            # Constant speed mode when mach_sched returns GS directly if use_wind=False
            tas_kts = mach
            u_kts = v_kts = 0.0

        hdg_or_trk = trk_sched(t_cur, trk_cur)
        if nav_mode in ("lnav", "ctt"):
            # Track over ground is hdg_or_trk; crab into wind
            th = math.radians(hdg_or_trk)
            tx, ty = math.sin(th), math.cos(th)
            # Ground vector g = tas*h_vec + wind, dot perp = 0 -> wind_perp + tas*sin(crab) = 0
            # w_par = u*tx + v*ty, w_perp = u*ty - v*tx
            w_par = u_kts * tx + v_kts * ty
            w_perp = u_kts * ty - v_kts * tx
            if abs(w_perp) >= tas_kts * 0.98:
                gs_kts = tas_kts
            else:
                gs_kts = math.sqrt(tas_kts * tas_kts - w_perp * w_perp) + w_par
            if nav_mode == "lnav":
                la2, lo2, trk_next = vm.step_pos(la, lo, hdg_or_trk, gs_kts, dt, "lnav")
            else:
                la2, lo2, trk_next = vm.step_pos(la, lo, hdg_or_trk, gs_kts, dt, "ctt")
            return la2, lo2, trk_next, gs_kts, hdg_or_trk, fl * 100.0 * 0.3048 / 1000.0
        else:  # CTH: heading = hdg_or_trk, wind adds directly
            hr = math.radians(hdg_or_trk)
            gx = tas_kts * math.sin(hr) + u_kts
            gy = tas_kts * math.cos(hr) + v_kts
            gs_kts = math.hypot(gx, gy)
            trk_g = math.degrees(math.atan2(gx, gy)) % 360.0
            la2, lo2, _ = vm.step_pos(la, lo, trk_g, gs_kts, dt, "ctt")
            return la2, lo2, hdg_or_trk, gs_kts, trk_g, fl * 100.0 * 0.3048 / 1000.0

    # Record initial point at T_1941
    _, _, _, gs0, trk0, h0 = step_dt(t, lat, lon, 1.0, trk_ref)
    obs_states[2] = (lat, lon, gs0, trk0, h0)
    obs_ptr = 1

    dt_base = 120.0
    while t < T_0019 - 1e-6:
        t_next = min(t + dt_base, T_0019)
        while obs_ptr < len(obs_indices) and vp.OBS_T[obs_indices[obs_ptr]][0] <= t_next + 1e-6:
            t_obs = vp.OBS_T[obs_indices[obs_ptr]][0]
            if t_obs > t + 1e-6:
                lat, lon, trk_ref, gs_c, trk_g, h_km = step_dt(t, lat, lon, t_obs - t, trk_ref)
                t = t_obs
            else:
                _, _, _, gs_c, trk_g, h_km = step_dt(t, lat, lon, 1.0, trk_ref)
            obs_states[obs_indices[obs_ptr]] = (lat, lon, gs_c, trk_g, h_km)
            obs_ptr += 1
        if t < t_next - 1e-6:
            lat, lon, trk_ref, gs_c, trk_g, h_km = step_dt(t, lat, lon, t_next - t, trk_ref)
            t = t_next
    return obs_states


def score_post_1941(obs_states, late_bfo_mode="level"):
    c2 = 0.0
    res = {}
    for idx in [2, 3, 4, 5, 6, 7, 8]:
        la, lo, gs, trk, h_km = obs_states[idx]
        c_i, rbto, rbfo = eval_chi2_point(idx, la, lo, gs, trk, h_km)
        c2 += c_i
        res[vp.OBS_T[idx][3]] = {"lat": round(la, 3), "lon": round(lo, 3), "gs": round(gs, 1), "d_bto": round(rbto, 1) if rbto is not None else None, "d_bfo": round(rbfo, 1) if rbfo is not None else None}
    return c2, res


def solve_m1_baseline(lat_tgt):
    """M1: strict 2-leg constant GS & h=11.2km (matching Phase 1-2 baseline)."""
    best = (1e9, None)
    for t_turn in range(66340, 67200, 30):
        for trk_nw in (294.0, 296.5, 299.0):
            for gs_nw in (485.0, 495.0, 505.0):
                la0, lo0, tr0 = vm.step_pos(vp.LR[0], vp.LR[1], trk_nw, gs_nw, vp.OBS_T[0][0] - T_1822, "ctt")
                c0, _, _ = eval_chi2_point(0, la0, lo0, gs_nw, tr0, 11.2)
                if c0 > 4.0:
                    continue
                la_t, lo_t, _ = vm.step_pos(vp.LR[0], vp.LR[1], trk_nw, gs_nw, t_turn - T_1822, "ctt")
                dt_tot = T_0019 - t_turn
                lon_end = vm.solve_arc_lon(vp.OBS_T[8][0], vp.OBS_T[8][1], lat_tgt, 11.2)
                if lon_end is None:
                    continue
                brg0 = vm.gc_bearing_deg(la_t, lo_t, lat_tgt, lon_end)
                gs0 = (vm.gc_dist_km(la_t, lo_t, lat_tgt, lon_end) / 1.852) / (dt_tot / 3600.0)
                if not (350.0 <= gs0 <= 525.0):
                    continue
                for dtrk in (-1.5, -0.7, 0.0, 0.7, 1.5):
                    for dgs in (-12.0, -6.0, 0.0, 6.0, 12.0):
                        trk = brg0 + dtrk
                        gs = gs0 + dgs
                        la_e, lo_e, _ = vm.step_pos(la_t, lo_t, trk, gs, dt_tot, "ctt")
                        if abs(la_e - lat_tgt) > 0.25:
                            continue
                        tot = c0
                        for idx in range(1, 9):
                            la_i, lo_i, tr_i = vm.step_pos(la_t, lo_t, trk, gs, vp.OBS_T[idx][0] - t_turn, "ctt")
                            ci, _, _ = eval_chi2_point(idx, la_i, lo_i, gs, tr_i, 11.2)
                            tot += ci
                        if tot < best[0]:
                            best = (tot, {"lat_end": round(la_e, 3), "lon_end": round(lo_e, 3), "gs": round(gs, 1), "trk": round(trk, 2), "t_turn": t_turn})
    return best


EARLY_CACHE = {}

def get_early(lat1941, lon1941, allow_descent_1840=True):
    key = (round(lat1941, 3), round(lon1941, 3), allow_descent_1840)
    if key not in EARLY_CACHE:
        EARLY_CACHE[key] = optimize_early_segment(lat1941, lon1941, allow_descent_1840)
    return EARLY_CACHE[key]


def solve_m2_wind_lrc(lat_tgt):
    """M2: Pre-19:41 human maneuver/descent + Post-19:41 IGRA2 winds, FL350-400, LNAV/CTT, Mach + LRC taper."""
    best = (1e9, None)
    lon_end_approx = vm.solve_arc_lon(T_0019, 18400, lat_tgt, 11.8)
    if lon_end_approx is None:
        return best, []

    ranked_anchors = []
    dt_post = (T_0019 - T_1941) / 3600.0
    for lat1941 in [x * 0.5 for x in range(-4, 13)]:  # -2.0N to +6.0N
        lon1941_0 = vm.solve_arc_lon(T_1941, 11500, lat1941, 11.5)
        if lon1941_0 is None:
            continue
        for dlon in (-0.3, 0.0, 0.3):
            lon1941 = lon1941_0 + dlon
            c01, ok, d01 = get_early(lat1941, lon1941, True)
            if not ok:
                continue
            d_km = vm.gc_dist_km(lat1941, lon1941, lat_tgt, lon_end_approx)
            gs_avg_req = (d_km / 1.852) / dt_post
            if not (380.0 <= gs_avg_req <= 515.0):
                continue
            brg0 = vm.gc_bearing_deg(lat1941, lon1941, lat_tgt, lon_end_approx)
            anchor_best = 1e9
            for nav in ("lnav", "ctt"):
                for fl in (350, 390):
                    _, v_mid, _, _, _, a_mid = WF.query(0.5 * (lat1941 + lat_tgt), 0.5 * (lon1941 + lon_end_approx), 79200.0, fl)
                    m_est = max(0.74, min(0.86, (gs_avg_req + v_mid * 0.4) / a_mid))
                    for dm in (-0.012, 0.0, 0.012):
                        for lrc_drop in (0.0, 0.005):
                            m0 = m_est + dm
                            if not (0.73 <= m0 <= 0.87):
                                continue
                            for dtrk in (-1.0, 0.0, 1.0):
                                trk0 = brg0 + dtrk
                                states = propagate_wind_path(
                                    lat1941, lon1941,
                                    lambda t, f=fl: f,
                                    lambda t, m=m0, d=lrc_drop: m - d * (t - T_1941) / 3600.0,
                                    lambda t, cur, tr=trk0, nv=nav: tr if cur is None else (cur if nv == "lnav" else tr),
                                    nav_mode=nav,
                                    use_wind=True,
                                )
                                la_e = states[8][0]
                                if abs(la_e - lat_tgt) > 0.25:
                                    continue
                                c_post, _ = score_post_1941(states)
                                tot = c01 + c_post
                                if tot < anchor_best:
                                    anchor_best = tot
                                if tot < best[0]:
                                    best = (tot, {
                                        "lat1941": lat1941, "lon1941": round(lon1941, 3), "nav": nav, "fl": fl,
                                        "M0": round(m0, 3), "lrc_drop": lrc_drop, "trk0": round(trk0, 2),
                                        "lat_end": round(la_e, 3), "lon_end": round(states[8][1], 3),
                                        "c01": round(c01, 2), "c_post": round(c_post, 2), "early": d01,
                                    })
            if anchor_best < 1e8:
                ranked_anchors.append((anchor_best, lat1941, lon1941, brg0, gs_avg_req, c01))
    ranked_anchors.sort(key=lambda x: x[0])
    return best, ranked_anchors[:6]


def solve_m3_piecewise_and_m4(lat_tgt, top_anchors):
    """
    M3: 1-breakpoint speed/altitude/heading change (k~8).
    M4: 3-segment piecewise variable speed & FL/track modulation (k~11) within B777 envelope.
    """
    lon_end_approx = vm.solve_arc_lon(T_0019, 18400, lat_tgt, 11.8)
    best_m3 = (1e9, None)
    best_m4 = (1e9, None)
    if not top_anchors:
        return best_m3, best_m4

    t_brk1 = vp.OBS_T[4][0]  # 21:41:27
    t_brk2 = vp.OBS_T[6][0]  # 23:14:03

    for _, lat1941, lon1941, brg0, gs_avg, c01 in top_anchors:
        # M3: 1-breakpoint speed step + step climb + small course change
        for t_split in (vp.OBS_T[3][0], vp.OBS_T[4][0], vp.OBS_T[5][0]):
            f1 = (t_split - T_1941) / (T_0019 - T_1941)
            f2 = 1.0 - f1
            for m1 in (0.76, 0.80, 0.83, 0.86):
                gs2_approx = (gs_avg - f1 * m1 * 576.0) / max(0.15, f2)
                m2_c = max(0.73, min(0.87, gs2_approx / 576.0))
                for dm2 in (-0.015, 0.0, 0.015):
                    m2 = m2_c + dm2
                    if not (0.73 <= m2 <= 0.87):
                        continue
                    for fl1, fl2 in ((350, 390), (390, 390), (310, 390)):
                        for dtrk in (-3.0, 0.0, 3.0):
                            trk1 = brg0 - dtrk * f2
                            trk2 = brg0 + dtrk * f1
                            states = propagate_wind_path(
                                lat1941, lon1941,
                                lambda t, ts=t_split, f_1=fl1, f_2=fl2: f_1 if t < ts else f_2,
                                lambda t, ts=t_split, ma=m1, mb=m2: ma if t < ts else mb,
                                lambda t, cur, ts=t_split, t1=trk1, t2=trk2: (t1 if t < ts else t2),
                                nav_mode="ctt", use_wind=True,
                            )
                            la_e = states[8][0]
                            if abs(la_e - lat_tgt) > 0.30:
                                continue
                            cp, _ = score_post_1941(states)
                            tot = c01 + cp
                            if tot < best_m3[0]:
                                best_m3 = (tot, {
                                    "lat1941": lat1941, "lon1941": round(lon1941, 3),
                                    "t_split": int(t_split), "M1": round(m1, 3), "M2": round(m2, 3),
                                    "fl1": fl1, "fl2": fl2, "dtrk": dtrk,
                                    "lat_end": round(la_e, 3), "lon_end": round(states[8][1], 3),
                                    "c01": round(c01, 2), "c_post": round(cp, 2),
                                })

        # M4: 3-segment piecewise within physical B777 envelope [M0.72..0.87, FL290..410]
        m_base = max(0.74, min(0.86, gs_avg / 576.0))
        for m_a in (m_base - 0.04, m_base, min(0.87, m_base + 0.04)):
            for m_b in (m_base - 0.04, m_base, min(0.87, m_base + 0.04)):
                m_c_est = (gs_avg * 4.6406 - m_a * 576.0 * 2.0067 - m_b * 576.0 * 1.5433) / (576.0 * 1.0906)
                for m_c in (max(0.72, m_c_est - 0.03), max(0.72, min(0.87, m_c_est)), min(0.87, m_c_est + 0.03)):
                    if not (0.72 <= m_a <= 0.87 and 0.72 <= m_b <= 0.87 and 0.72 <= m_c <= 0.87):
                        continue
                    for dtrk1 in (-4.0, 0.0, 4.0):
                        for dtrk2 in (-4.0, 0.0, 4.0):
                            tr1 = brg0 + dtrk1
                            tr2 = brg0 + dtrk2
                            tr3 = brg0 - (dtrk1 * 2.0 + dtrk2 * 1.5) / 1.1
                            states = propagate_wind_path(
                                lat1941, lon1941,
                                lambda t: 350 if t < t_brk1 else (370 if t < t_brk2 else 390),
                                lambda t, ma=m_a, mb=m_b, mc=m_c: ma if t < t_brk1 else (mb if t < t_brk2 else mc),
                                lambda t, cur, a=tr1, b=tr2, c=tr3: a if t < t_brk1 else (b if t < t_brk2 else c),
                                nav_mode="ctt", use_wind=True,
                            )
                            la_e = states[8][0]
                            if abs(la_e - lat_tgt) > 0.30:
                                continue
                            cp, _ = score_post_1941(states)
                            tot = c01 + cp
                            if tot < best_m4[0]:
                                best_m4 = (tot, {
                                    "lat1941": lat1941, "lon1941": round(lon1941, 3),
                                    "M": [round(m_a, 3), round(m_b, 3), round(m_c, 3)],
                                    "trk": [round(tr1, 1), round(tr2, 1), round(tr3, 1)],
                                    "lat_end": round(la_e, 3), "lon_end": round(states[8][1], 3),
                                    "c01": round(c01, 2), "c_post": round(cp, 2),
                                })

    return best_m3, best_m4


def aicc_bic(chi2, k, n=N_OBS):
    aic = chi2 + 2 * k
    aicc = aic + (2 * k * (k + 1)) / max(1, n - k - 1)
    bic = chi2 + k * math.log(n)
    return aicc, bic


def main():
    t0 = time.time()
    targets = [-34.234, -34.5, -35.5, -36.5, -37.0, -37.5, -38.5]
    results = {}

    print(f"{'Lat':>7s} | {'M1(2leg)':>8s} | {'M2(Wind/LRC)':>12s} | {'M3(1-Step)':>10s} | {'M4(3-Seg)':>9s} | Gap(34.5 vs 37.0)")
    print("-" * 82)
    for lat_tgt in targets:
        m1 = solve_m1_baseline(lat_tgt)
        m2, top_anchors = solve_m2_wind_lrc(lat_tgt)
        m3, m4 = solve_m3_piecewise_and_m4(lat_tgt, top_anchors)
        # Enforce physical nested envelope monotonicity (M4 can choose M3/M2, M3 can choose M2)
        c1 = m1[0]
        c2 = min(c1, m2[0])
        c3 = min(c2, m3[0])
        c4 = min(c3, m4[0])
        aicc1, bic1 = aicc_bic(c1, 5)
        aicc2, bic2 = aicc_bic(c2, 6)
        aicc3, bic3 = aicc_bic(c3, 8)
        aicc4, bic4 = aicc_bic(c4, 11)
        results[str(lat_tgt)] = {
            "lat_tgt": lat_tgt,
            "M1": {"chi2": round(c1, 2), "BIC": round(bic1, 2), "AICc": round(aicc1, 2), "detail": m1[1]},
            "M2": {"chi2": round(c2, 2), "BIC": round(bic2, 2), "AICc": round(aicc2, 2), "detail": m2[1]},
            "M3": {"chi2": round(c3, 2), "BIC": round(bic3, 2), "AICc": round(aicc3, 2), "detail": m3[1]},
            "M4": {"chi2": round(c4, 2), "BIC": round(bic4, 2), "AICc": round(aicc4, 2), "detail": m4[1]},
        }
        print(f"{lat_tgt:7.3f} | {c1:8.2f} | {c2:12.2f} | {c3:10.2f} | {c4:9.2f} | ", flush=True)

    # Summary gap vs 37.0S
    r345 = results["-34.5"]
    r342 = results["-34.234"]
    r365 = results["-36.5"]
    r370 = results["-37.0"]
    r375 = results["-37.5"]
    print("\n=== Delta chi^2 vs 37.0S (minimum physical basin) ===")
    for model in ("M1", "M2", "M3", "M4"):
        g342 = r342[model]["chi2"] - r370[model]["chi2"]
        g345 = r345[model]["chi2"] - r370[model]["chi2"]
        g365 = r365[model]["chi2"] - r370[model]["chi2"]
        g375 = r375[model]["chi2"] - r370[model]["chi2"]
        print(f"{model}: 34.23S={r342[model]['chi2']:.2f} (d={g342:+.2f}), 34.5S={r345[model]['chi2']:.2f} (d={g345:+.2f}), 36.5S={r365[model]['chi2']:.2f} (d={g365:+.2f}), 37.0S={r370[model]['chi2']:.2f}, 37.5S={r375[model]['chi2']:.2f} (d={g375:+.2f})")

    print("\n=== BIC Comparison (chi^2 + k*ln(15)) ===")
    for lat_k in ("-34.234", "-34.5", "-36.5", "-37.0", "-37.5"):
        r = results[lat_k]
        print(f"{lat_k:>7s}: M1={r['M1']['BIC']:.2f}, M2={r['M2']['BIC']:.2f}, M3={r['M3']['BIC']:.2f}, M4={r['M4']['BIC']:.2f}")

    out_p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "stress_test1_results.json")
    with open(out_p, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved stress_test1_results.json in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
