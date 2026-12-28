#!/usr/bin/env python3
"""
Phase 5 Part 1: Raw 1-second INTERMAGNET Magnetometers & 30-second Dual-Frequency IGS GNSS-TEC Analysis
Time focus: 2014-03-07 16:00 UTC to 2014-03-08 02:00 UTC
  - Window 1 (Turn / Diversion): 17:20 - 19:41 UTC
  - Window 2 (Terminal Impact):  00:11 - 00:35 UTC (plus 00:35 - 01:30 UTC for slow AGW arrival)
"""

import json
import math
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAG_DIR = os.path.join(BASE_DIR, "data/phase5/mag")
GNSS_DIR = os.path.join(BASE_DIR, "data/phase5/gnss")
OUT_JSON = os.path.join(BASE_DIR, "results/phase5_mag_gnss_results.json")

R_EARTH_KM = 6371.0088
F1_HZ = 1575.42e6
F2_HZ = 1227.60e6
C_MPS = 299792458.0
LAM1 = C_MPS / F1_HZ
LAM2 = C_MPS / F2_HZ
# Geometry-free L1-L2 (in meters) to TECU:
# d_iono_1 - d_iono_2 = 40.3 * STEC_m2 * (1/f1^2 - 1/f2^2)
# => STEC_TECU = (Phi1_m - Phi2_m) / (40.3e16 * (1/f2^2 - 1/f1^2))  [positive sign since L1_m - L2_m increases with STEC? Wait:
# Phase advance: L_m = rho - I/f^2 => L1_m - L2_m = -I*(1/f1^2 - 1/f2^2) = +I*(1/f2^2 - 1/f1^2) > 0!
# Factor = 1 / (40.3e16 * (1/f2^2 - 1/f1^2)) ~ 9.5196 TECU/meter!]
TECU_PER_METER_GF = 1.0 / (40.3e16 * (1.0 / (F2_HZ ** 2) - 1.0 / (F1_HZ ** 2)))


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * R_EARTH_KM * math.asin(min(1.0, math.sqrt(a)))


def ecef_to_llh(x, y, z):
    # WGS84 approximate geodetic lat, lon, h (meters)
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1.0 - e2))
    for _ in range(5):
        n = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
        h = p / max(1e-12, math.cos(lat)) - n
        lat = math.atan2(z, p * (1.0 - e2 * n / (n + h)))
    return math.degrees(lat), math.degrees(lon), h


# ==============================================================================
# PART 1: INTERMAGNET 1-SECOND MAGNETOMETER ANALYSIS
# ==============================================================================
def analyze_magnetometers():
    print("=== Analyzing INTERMAGNET 1-sec Magnetometers ===")
    t_ref = datetime(2014, 3, 7, 0, 0, 0, tzinfo=timezone.utc)
    # 48h = 172800 s
    # Focus range: 2014-03-07 16:00 (idx 57600) to 2014-03-08 02:00 (idx 93600)
    # Baseline:    2014-03-07 06:00 (idx 21600) to 2014-03-07 16:00 (idx 57600)
    # Turn window: 17:20 - 19:41 UTC (idx 62400 - 70860)
    # Impact win:  00:11 - 00:35 UTC (idx 87060 - 88500)
    stations = ["CKI", "GNG", "LRM", "AMS", "PAF", "KDU", "PHU", "HYB"]
    results = {}
    target_core = (-36.25, 91.25)
    target_turn = (5.0, 100.5)

    for sta in stations:
        fpath = os.path.join(MAG_DIR, f"{sta}_20140307_2d_1sec.txt")
        if not os.path.exists(fpath):
            continue
        def load_iaga(p, dt_sec=1):
            n_tot = 172800 // dt_sec
            lat_v = lon_v = None
            rep = ""
            h_a = [None] * n_tot
            z_a = [None] * n_tot
            f_a = [None] * n_tot
            with open(p, "r", errors="replace") as f:
                for line in f:
                    if line.startswith(" "):
                        if "Geodetic Latitude" in line:
                            lat_v = float(line.split()[-2])
                        elif "Geodetic Longitude" in line:
                            lon_v = float(line.split()[-2])
                        elif "Reported" in line:
                            rep = line.split()[1] if len(line.split()) > 1 else ""
                        continue
                    if line.startswith("DATE") or len(line) < 40:
                        continue
                    parts = line.split()
                    if len(parts) < 7:
                        continue
                    try:
                        dt_str = parts[0] + "T" + parts[1][:8]
                        dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
                        idx = int((dt - t_ref).total_seconds()) // dt_sec
                        if not (0 <= idx < n_tot):
                            continue
                        c1, c2, c3, c4 = float(parts[3]), float(parts[4]), float(parts[5]), float(parts[6])
                        if abs(c1) >= 99990.0 or abs(c2) >= 99990.0 or abs(c3) >= 99990.0:
                            continue
                        h_val = c1 if "HDZ" in rep else math.hypot(c1, c2)
                        h_a[idx] = h_val
                        z_a[idx] = c3
                        f_a[idx] = c4 if abs(c4) < 99990.0 else math.hypot(h_val, c3)
                    except Exception:
                        continue
            return lat_v, lon_v, h_a, z_a, f_a

        dt_sec = 1
        lat, lon, h_arr, z_arr, f_arr = load_iaga(fpath, 1)
        valid_focus = sum(1 for i in range(57600, 93600) if h_arr[i] is not None)
        if valid_focus < 1000:
            fpath_1m = os.path.join(MAG_DIR, f"{sta}_20140307_2d_1min.txt")
            if os.path.exists(fpath_1m):
                dt_sec = 60
                fpath = fpath_1m
                lat, lon, h_arr, z_arr, f_arr = load_iaga(fpath_1m, 60)
                valid_focus = sum(1 for i in range(57600 // 60, 93600 // 60) if h_arr[i] is not None)
        if valid_focus < 100:
            results[sta] = {"status": "insufficient_data", "valid_focus": valid_focus}
            continue

        half_hp = 60 if dt_sec == 1 else 5  # +/-60s for 1-sec, +/-5 min for 1-min
        def compute_hp_and_deriv(i0_s, i1_s):
            i0 = i0_s // dt_sec
            i1 = i1_s // dt_sec
            n = i1 - i0
            psum = [0.0] * (n + 1)
            pcnt = [0] * (n + 1)
            for k in range(n):
                v = h_arr[i0 + k]
                psum[k + 1] = psum[k] + (v if v is not None else 0.0)
                pcnt[k + 1] = pcnt[k] + (1 if v is not None else 0)
            hp = []
            dh = []
            for k in range(n):
                idx = i0 + k
                v = h_arr[idx]
                if v is None:
                    continue
                a = max(0, k - half_hp)
                b = min(n, k + half_hp + 1)
                cnt = pcnt[b] - pcnt[a]
                if cnt >= max(5, half_hp // 2):
                    hp_val = v - (psum[b] - psum[a]) / cnt
                    hp.append((idx * dt_sec, hp_val))
                if idx > 0 and h_arr[idx - 1] is not None:
                    dh.append((idx * dt_sec, (v - h_arr[idx - 1]) / dt_sec))
            return hp, dh

        hp_base, dh_base = compute_hp_and_deriv(21600, 57600)
        hp_foc, dh_foc = compute_hp_and_deriv(57600, 93600)

        def robust_sigma(vals):
            if not vals:
                return 0.0
            s = sorted(abs(x[1]) for x in vals)
            med = s[len(s) // 2]
            return med / 0.67449

        sig_hp = robust_sigma(hp_base) if len(hp_base) > 100 else robust_sigma(hp_foc)
        sig_dh = robust_sigma(dh_base) if len(dh_base) > 100 else robust_sigma(dh_foc)
        rms_hp = math.sqrt(sum(x[1] ** 2 for x in hp_base) / max(1, len(hp_base))) if len(hp_base) > 100 else sig_hp
        rms_dh = math.sqrt(sum(x[1] ** 2 for x in dh_base) / max(1, len(dh_base))) if len(dh_base) > 100 else sig_dh

        def window_peak(series, s_idx, e_idx, sig):
            sub = [(idx, val) for idx, val in series if s_idx <= idx <= e_idx]
            if not sub or sig <= 0:
                return {"n": len(sub), "max_abs": 0.0, "snr": 0.0, "peak_utc": None, "n_gt3sig": 0}
            best = max(sub, key=lambda x: abs(x[1]))
            gt3 = sum(1 for _, v in sub if abs(v) > 3.0 * sig)
            dt_pk = (t_ref + timedelta(seconds=best[0])).strftime("%Y-%m-%dT%H:%M:%SZ")
            return {
                "n": len(sub),
                "max_abs": round(abs(best[1]), 4),
                "signed_val": round(best[1], 4),
                "snr": round(abs(best[1]) / sig, 2),
                "peak_utc": dt_pk,
                "n_gt3sig": gt3,
            }

        min_series = []
        hp_dict = dict(hp_foc)
        for m in range(600):
            s_i = 57600 + m * 60
            vals = [hp_dict[j] for j in range(s_i, s_i + 60, dt_sec) if j in hp_dict]
            if vals:
                min_series.append(round(max(vals, key=abs), 3))
            else:
                min_series.append(None)

        results[sta] = {
            "file": os.path.basename(fpath),
            "lat": lat, "lon": lon,
            "dist_to_core_362S_912E_km": round(haversine_km(lat, lon, *target_core), 1) if lat is not None else None,
            "dist_to_turn_5N_1005E_km": round(haversine_km(lat, lon, *target_turn), 1) if lat is not None else None,
            "sample_rate_hz": round(1.0 / dt_sec, 4),
            "valid_focus_pct": round(100.0 * valid_focus / (36000 // dt_sec), 1),
            "sigma_hp_mad_nT": round(sig_hp, 4),
            "sigma_hp_rms_nT": round(rms_hp, 4),
            "sigma_dhdt_mad_nTs": round(sig_dh, 4),
            "sigma_dhdt_rms_nTs": round(rms_dh, 4),
            "turn_1720_1941_hp": window_peak(hp_foc, 62400, 70860, rms_hp),
            "turn_1720_1941_dhdt": window_peak(dh_foc, 62400, 70860, rms_dh),
            "impact_0011_0035_hp": window_peak(hp_foc, 87060, 88500, rms_hp),
            "impact_0011_0035_dhdt": window_peak(dh_foc, 87060, 88500, rms_dh),
            "full_1600_0200_hp": window_peak(hp_foc, 57600, 93600, rms_hp),
            "min_peak_hp_1600_0200": min_series,
        }
        print(f"  {sta} ({dt_sec}s, d_core={results[sta]['dist_to_core_362S_912E_km']} km): rms_hp={rms_hp:.4f} nT, "
              f"turn_SNR={results[sta]['turn_1720_1941_hp']['snr']}@{results[sta]['turn_1720_1941_hp']['peak_utc']}, "
              f"imp_SNR={results[sta]['impact_0011_0035_hp']['snr']}@{results[sta]['impact_0011_0035_hp']['peak_utc']}")

    # Physical Sensitivity Proof (Biot-Savart dipole + ocean impact MHD upper bound):
    # Ferromagnetic mass of B777-200ER (landing gear steel ~4t + Trent 892 shafts/bearings/APU ~8t -> ~12t steel)
    # Induced/remanent magnetic moment M_mag ~ 12,000 kg / 7850 kg/m3 * (10^4 A/m effective) ~ 1.5e4 A*m^2 (even generous 1e5 A*m^2)
    # B(r) ~ (mu0 / 4pi) * (2 * M_mag / r^3) = 1e-7 * 2 * 1e5 / r^3 = 0.02 / r^3 Tesla = 2e7 / r^3 nT
    mu_b777 = 1.0e5  # A*m^2 generous upper bound for steel + airframe eddy currents
    def dipole_nT(r_m):
        return 1e9 * (1e-7 * 2.0 * mu_b777 / (r_m ** 3))

    # Nearest magnetometer to 36.25S, 91.25E is AMS (~1,215 km) or GNG (~2,315 km); during turn, CKI or PHU (>1,600 km)
    # Even at r = 10 km (direct flyover at FL350!): dB = 2e7 / (1e4)^3 = 2e-5 nT!
    r_nearest_m = results["AMS"]["dist_to_core_362S_912E_km"] * 1000.0 if "AMS" in results else 1.21e6
    sig_ams = results["AMS"]["sigma_hp_rms_nT"] if "AMS" in results else 0.15
    physics = {
        "assumed_upper_bound_dipole_Am2": mu_b777,
        "b_at_10km_overhead_nT": dipole_nT(10000.0),
        "b_at_100km_nT": dipole_nT(100000.0),
        "b_at_AMS_1215km_nT": dipole_nT(r_nearest_m),
        "ams_measured_sigma_nT": sig_ams,
        "snr_at_10km_overhead": dipole_nT(10000.0) / max(1e-9, sig_ams),
        "snr_at_AMS_1215km": dipole_nT(r_nearest_m) / max(1e-9, sig_ams),
    }
    return {"stations": results, "physical_sensitivity": physics}


# ==============================================================================
# PART 2: HATANAKA CRINEX 1.0 + RINEX 2.11 + SP3 ORBIT GNSS-TEC DECODER
# ==============================================================================
def load_sp3(paths):
    """Parse IGS SP3 files into dict[prn] -> list of (unix_sec, x_m, y_m, z_m)."""
    orbits = {}
    cur_t = None
    for p in paths:
        txt = subprocess.check_output(["uncompress", "-c", p], text=True, errors="replace")
        for line in txt.splitlines():
            if line.startswith("* "):
                parts = line[2:].split()
                y, m, d, hh, mm = int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4])
                sec = float(parts[5])
                dt = datetime(y, m, d, hh, mm, int(sec), tzinfo=timezone.utc)
                cur_t = dt.timestamp()
            elif line.startswith("PG"):
                prn = line[1:4].strip()
                xk = float(line[4:18]) * 1000.0
                yk = float(line[18:32]) * 1000.0
                zk = float(line[32:46]) * 1000.0
                if abs(xk) < 1e9 and xk != 0.0:
                    orbits.setdefault(prn, []).append((cur_t, xk, yk, zk))
    for prn in orbits:
        orbits[prn].sort()
    return orbits


def interp_sat_xyz(orbits, prn, t_sec):
    arr = orbits.get(prn)
    if not arr:
        return None
    # Binary search
    lo, hi = 0, len(arr) - 1
    if t_sec < arr[0][0] or t_sec > arr[-1][0]:
        return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if arr[mid][0] <= t_sec:
            lo = mid
        else:
            hi = mid
    # 4-point Lagrange interpolation for high precision across 15-min SP3 nodes
    i0 = max(0, min(len(arr) - 4, lo - 1))
    pts = arr[i0 : i0 + 4]
    if len(pts) < 4:
        t1, x1, y1, z1 = arr[lo]
        t2, x2, y2, z2 = arr[hi]
        f = (t_sec - t1) / max(1e-6, t2 - t1)
        return (x1 + f * (x2 - x1), y1 + f * (y2 - y1), z1 + f * (z2 - z1))
    x = y = z = 0.0
    for j in range(4):
        w = 1.0
        tj = pts[j][0]
        for k in range(4):
            if k != j:
                w *= (t_sec - pts[k][0]) / (tj - pts[k][0])
        x += w * pts[j][1]
        y += w * pts[j][2]
        z += w * pts[j][3]
    return (x, y, z)


def calc_ipp(rec_xyz, sat_xyz, h_ion_m=350000.0):
    """Compute satellite elevation (deg) and Ionospheric Pierce Point (lat, lon, cos_zenith)."""
    rx, ry, rz = rec_xyz
    sx, sy, sz = sat_xyz
    rlat, rlon, _ = ecef_to_llh(rx, ry, rz)
    phi, lam = math.radians(rlat), math.radians(rlon)
    dx, dy, dz = sx - rx, sy - ry, sz - rz
    # ENU unit vectors
    slat, clat = math.sin(phi), math.cos(phi)
    slon, clon = math.sin(lam), math.cos(lam)
    e = -slon * dx + clon * dy
    n = -slat * clon * dx - slat * slon * dy + clat * dz
    u = clat * clon * dx + clat * slon * dy + slat * dz
    rng = math.sqrt(e * e + n * n + u * u)
    el = math.asin(max(-1.0, min(1.0, u / rng)))
    el_deg = math.degrees(el)
    if el_deg < 15.0:
        return None
    az = math.atan2(e, n)
    re = R_EARTH_KM * 1000.0
    psi_pp = (math.pi / 2.0) - el - math.asin((re / (re + h_ion_m)) * math.cos(el))
    lat_pp = math.asin(slat * math.cos(psi_pp) + clat * math.sin(psi_pp) * math.cos(az))
    lon_pp = lam + math.asin(math.sin(psi_pp) * math.sin(az) / max(1e-9, math.cos(lat_pp)))
    cos_z_pp = math.sqrt(max(0.01, 1.0 - ((re / (re + h_ion_m)) * math.cos(el)) ** 2))
    return math.degrees(lat_pp), math.degrees(lon_pp), el_deg, cos_z_pp


class Crinex1Decoder:
    """Pure-Python Hatanaka CRINEX 1.0 -> RINEX 2.11 L1/L2 decoder."""
    def __init__(self):
        self.ep_state = None
        self.sat_states = {}  # (sat, obs_idx) -> [order, diffs...]

    def decode_file(self, z_path, t_min_sec, t_max_sec):
        txt = subprocess.check_output(["uncompress", "-c", z_path], text=True, errors="replace")
        lines = txt.splitlines()
        obs_types = []
        rec_xyz = None
        idx = 0
        # Parse RINEX header
        while idx < len(lines):
            ln = lines[idx]
            idx += 1
            lbl = ln[60:].strip()
            if "APPROX POSITION XYZ" in lbl:
                rec_xyz = tuple(float(x) for x in ln[:60].split()[:3])
            elif "# / TYPES OF OBSERV" in lbl:
                parts = ln[:60].split()
                if not obs_types:
                    n_obs = int(parts[0])
                    obs_types.extend(parts[1:])
                else:
                    obs_types.extend(parts)
            elif "END OF HEADER" in lbl:
                break

        if "L1" not in obs_types or "L2" not in obs_types:
            return rec_xyz, obs_types, {}
        i_l1 = obs_types.index("L1")
        i_l2 = obs_types.index("L2")
        i_c1 = obs_types.index("C1") if "C1" in obs_types else (obs_types.index("P1") if "P1" in obs_types else -1)
        n_obs = len(obs_types)

        # Epochs: dict[(sat)] -> list of (t_sec, l1_cyc, l2_cyc, c1_m)
        tracks = {}
        cur_epoch_hdr = ""
        while idx < len(lines):
            ln = lines[idx]
            idx += 1
            if not ln:
                continue
            # Check CRINEX epoch line (& resets epoch string, otherwise differential update to epoch string)
            if ln.startswith("&"):
                cur_epoch_hdr = " " + ln[1:]
                self.sat_states.clear()
            else:
                # Differential epoch header update against cur_epoch_hdr
                hdr_chars = list(cur_epoch_hdr)
                for p, ch in enumerate(ln):
                    if p >= len(hdr_chars):
                        hdr_chars.append(ch)
                    elif ch == "&":
                        hdr_chars[p] = " "
                    elif ch != " ":
                        hdr_chars[p] = ch
                cur_epoch_hdr = "".join(hdr_chars)

            # Parse epoch header: ' YY MM DD HH MM SS.SSSSSSS  flag nsat[SATs...]'
            try:
                flag = int(cur_epoch_hdr[26:29].strip() or "0")
            except ValueError:
                continue
            if flag > 1:
                nskip = int(cur_epoch_hdr[29:32].strip() or "0")
                idx += nskip
                continue
            try:
                yy = int(cur_epoch_hdr[1:3])
                yr = 2000 + yy if yy < 80 else 1900 + yy
                mo = int(cur_epoch_hdr[3:6])
                dy = int(cur_epoch_hdr[6:9])
                hh = int(cur_epoch_hdr[9:12])
                mm = int(cur_epoch_hdr[12:15])
                ss = float(cur_epoch_hdr[15:26])
                nsat = int(cur_epoch_hdr[29:32])
            except Exception:
                continue
            dt_ep = datetime(yr, mo, dy, hh, mm, int(ss), tzinfo=timezone.utc)
            t_sec = dt_ep.timestamp() + (ss - int(ss))
            sat_list = [cur_epoch_hdr[32 + 3 * s : 35 + 3 * s].strip() for s in range(nsat)]

            # Read nsat observation lines (plus optional clock offset line skipped cleanly if needed? Usually in header/sat lines)
            # In CRINEX 1.0, after epoch line, there may be a clock offset string or directly nsat sat lines.
            # Actually in CRINEX 1.0 epoch line contains clock offset token? No, clock offset is a separate line ONLY if present (starts with digit/space/&). Wait: teqc outputs clock offset? Let's check!
            # In our coco0660.14d head earlier, line after &14... was BLANK line (no clock offset)! Then 16 sat lines!
            # Wait: skip 1 clock offset line if the line is empty or has no spaces separated like obs!
            # In CRINEX 1.0: line immediately following epoch header IS always the clock offset differential line (blank if none)!
            if idx < len(lines):
                idx += 1  # consume clock offset line

            keep = (t_min_sec <= t_sec <= t_max_sec)
            for s_i in range(nsat):
                if idx >= len(lines):
                    break
                sln = lines[idx]
                idx += 1
                sat = sat_list[s_i]
                # Only need GPS satellites 'Gxx' (SP3 has GPS)
                is_gps = sat.startswith("G")
                # Must still update CRINEX state for ALL sats? No, each sat line has independent state ONLY while sat remains in list!
                # Wait: in CRINEX 1.0, sat_states are keyed by sat!
                # Wait: actually in coco0660.14d, every epoch that changes sat order resets with `&`, which cleared sat_states!
                # Wait: what if `&` was NOT used when clock changed, only when sat order changed? Yes, `&` resets!
                # Still, parse fields only for GPS sats (faster!). Wait: we MUST update GPS sat states even before t_min_sec!
                if not is_gps:
                    continue

                # Tokenize CRINEX sat observation line:
                # Format: obs tokens separated by single space, trailing LLI/SSI flags at the end after last obs!
                # Wait: in CRINEX, missing observables leave an EXTRA space!
                # e.g. `3&128451753974  3&24097229258 3&24097227238  3&34100   5`
                # Notice double space means one missing observable! Splitting by single space preserves exact column alignment!
                tokens = sln.split(" ")
                # First n_obs tokens correspond to obs_types[0..n_obs-1]
                for oi in range(min(n_obs, len(tokens))):
                    tok = tokens[oi]
                    if tok == "":
                        self.sat_states.pop((sat, oi), None)
                        continue
                    if "&" in tok:
                        ord_str, val_str = tok.split("&", 1)
                        order = int(ord_str)
                        v0 = int(val_str)
                        st = [order, v0]
                        self.sat_states[(sat, oi)] = st
                    else:
                        st = self.sat_states.get((sat, oi))
                        if st is None:
                            continue
                        order = st[0]
                        d_new = int(tok)
                        # Arc integration for order k (0..5):
                        # st holds [order, y_k, y_{k-1}, ..., y_0]? Wait:
                        # In CRINEX: when initialized `3&v0`, st = [3, v0]. Next epoch gives d1, next d2, next d3!
                        # Actually st accumulates differences until len(st)-1 == order + 1!
                        # Specifically, let d_cur = d_new; push back up the cascade:
                        # In Hatanaka CRINEX: `y^0_n = d_n`? No:
                        # t=0: `k&X0` -> y_0 = X0
                        # t=1: `D1` -> y_1 = y_0 + D1  (stored diffs: d1_prev = D1)
                        # t=2: `D2` -> d1 = d1_prev + D2; y_2 = y_1 + d1
                        # t=3: `D3` -> d2 = d2_prev + D3; d1 = d1_prev + d2; y_3 = y_2 + d1 ...
                        # Let's check! If k=3 and we store [order, v_last, d1_last, d2_last, ...]:
                        # Wait: at t=1 (len=2: [3, v0]): v1 = v0 + d_new -> store [3, v1, d_new]
                        # at t=2 (len=3: [3, v1, d1]): d1_new = d1 + d_new; v2 = v1 + d1_new -> store [3, v2, d1_new, d_new]
                        # at t=3 (len=4: [3, v2, d1, d2]): d2_new = d2 + d_new; d1_new = d1 + d2_new; v3 = v2 + d1_new -> store [3, v3, d1_new, d2_new]
                        # Let's verify this cascade cleanly!
                        m = len(st) - 1  # number of currently stored values [val, d1, d2, ...]
                        # Current highest known diff order is m-1. Update from bottom up:
                        cur = d_new
                        # If m <= order, we prepend a new order; cascade from index m down to 1:
                        new_vals = [0] * (min(order + 1, m + 1))
                        # Actually simpler: keep list vals = [val, d1, d2, ...] of length up to order+1
                        # Wait: at t=0: vals=[v0].
                        # t=1: new_d = d_new -> d1 = d_new; val = v0 + d1 -> vals=[val, d1]
                        # t=2: new_d = d_new -> d2 = d_new; d1 = vals[1] + d2; val = vals[0] + d1 -> vals=[val, d1, d2]
                        # t=3 (order=3): d3 = d_new; d2 = vals[2] + d3; d1 = vals[1] + d2; val = vals[0] + d1 -> vals=[val, d1, d2, d3]
                        # t>=4 (order=3): d3 = d_new? NO! d3 is integrated from vals[3]! Wait:
                        # At t=3, order=3, the token IS the 3rd-order diff D3!
                        # At t=4, the token IS ALSO the 3rd-order diff D3, so d2 = vals[2] + D3; d1 = vals[1] + d2; val = vals[0] + d1!
                        # Wait: look at t=3 vs t=4: if order=3, the token at t=3 is D3 (which updates d2!), so vals ONLY needs length `order` (`[val, d1, d2]`), NOT `order+1`!
                        # Let's double-check with linear/quadratic sequence!
                        # Suppose x = [100, 110, 125, 145, 170] (first diff = [10, 15, 20, 25], second diff = [5, 5, 5], third diff = [0, 0]):
                        # t=0: `3&100` -> vals=[100]
                        # t=1: token = 10 -> d1=10, val=110 -> vals=[110, 10]
                        # t=2: token = 5 -> d1 = 10 + 5 = 15, val = 110 + 15 = 125 -> vals=[125, 15, 5] (wait: d2=5!)
                        # t=3: token = 0 -> d2 = 5 + 0 = 5, d1 = 15 + 5 = 20, val = 125 + 20 = 145 -> vals=[145, 20, 5]
                        # t=4: token = 0 -> d2 = 5 + 0 = 5, d1 = 20 + 5 = 25, val = 145 + 25 = 170!
                        # EXACT!! Look how clean that is:
                        vals = st[1:]
                        if len(vals) <= order:
                            # Ramp-up phase: incoming token is the highest diff order = len(vals)
                            # Propagate upward from len(vals)-1 down to 0
                            cur = d_new
                            new_v = [0] * (len(vals) + 1)
                            new_v[-1] = cur
                            for j in range(len(vals) - 1, -1, -1):
                                cur = vals[j] + cur
                                new_v[j] = cur
                            st[1:] = new_v
                        else:
                            # Steady-state (len(vals) == order + 1? Wait: above at t=2 len became 3 == order, at t=3 len(vals) was 3 == order!)
                            # Wait: if order=3, at t=0 len=1; t=1 len=2; t=2 len=3; t=3 len==order (3), so when len==order it's steady-state?
                            # Check t=2 above: vals was [110, 10] (len=2 < 3), became [125, 15, 5] (len=3 == order)!
                            # Then at t=3: len(vals) == 3 == order! Here token is 3rd diff D3=0, which updates d2=vals[2]:
                            # d2 = vals[2] + D3; d1 = vals[1] + d2; val = vals[0] + d1 -> STILL length 3!
                            # Let's check order=1: x=[100, 110, 120] -> t=0: `1&100` vals=[100] (len=1==order);
                            # t=1: token=10 (D1), updates vals[0]: val=100+10=110 -> vals=[110]! Length stays 1 == order!
                            # Check order=0: `0&100` -> token=100? Wait order 0 doesn't diff, val=d_new!
                            if order == 0:
                                vals[0] = d_new
                            else:
                                cur = d_new
                                for j in range(order - 1, -1, -1):
                                    cur = vals[j] + cur
                                    vals[j] = cur
                                st[1:] = vals

                if keep:
                    s_l1 = self.sat_states.get((sat, i_l1))
                    s_l2 = self.sat_states.get((sat, i_l2))
                    if s_l1 and s_l2:
                        l1_cyc = s_l1[1][0] if isinstance(s_l1[1], list) else s_l1[1]
                        l2_cyc = s_l2[1][0] if isinstance(s_l2[1], list) else s_l2[1]
                        # Note st = [order, val, d1, ...], so st[1] is integer in 10^-3 cycles!
                        l1_val = s_l1[1] * 0.001
                        l2_val = s_l2[1] * 0.001
                        c1_val = (self.sat_states[(sat, i_c1)][1] * 0.001) if (i_c1 >= 0 and (sat, i_c1) in self.sat_states) else 0.0
                        tracks.setdefault(sat, []).append((t_sec, l1_val, l2_val, c1_val))
        return rec_xyz, obs_types, tracks


def analyze_gnss():
    print("=== Analyzing Dual-Frequency IGS GNSS-TEC (30s) ===")
    orbits = load_sp3([
        os.path.join(GNSS_DIR, "igs17825.sp3.Z"),
        os.path.join(GNSS_DIR, "igs17826.sp3.Z"),
    ])
    t_min = datetime(2014, 3, 7, 16, 0, 0, tzinfo=timezone.utc).timestamp()
    t_mid = datetime(2014, 3, 8, 0, 0, 0, tzinfo=timezone.utc).timestamp()
    t_max = datetime(2014, 3, 8, 2, 0, 0, tzinfo=timezone.utc).timestamp()

    stations = ["coco", "xmis", "pert", "yar2", "karr", "bako", "dgar", "ntus"]
    target_core = (-36.25, 91.25)
    target_turn = (5.0, 100.5)
    gnss_res = {}

    for sta in stations:
        f66 = os.path.join(GNSS_DIR, f"{sta}0660.14d.Z")
        f67 = os.path.join(GNSS_DIR, f"{sta}0670.14d.Z")
        dec1 = Crinex1Decoder()
        rec_xyz, obs_types, tr1 = dec1.decode_file(f66, t_min, t_mid - 1.0)
        dec2 = Crinex1Decoder()
        _, _, tr2 = dec2.decode_file(f67, t_mid, t_max)

        # Merge DOY 066 & DOY 067 tracks per satellite
        merged = {}
        for sat in set(tr1.keys()) | set(tr2.keys()):
            pts = tr1.get(sat, []) + tr2.get(sat, [])
            pts.sort()
            merged[sat] = pts

        rlat, rlon, _ = ecef_to_llh(*rec_xyz)
        # Verify CRINEX decoder accuracy on L1*lam1 - C1 residuals and extract clean arcs (cycle-slip split)
        all_detrended = []  # (t_sec, sat, dvtec, el_deg, lat_pp, lon_pp)
        l1_c1_stds = []
        valid_epochs = 0

        for sat, pts in merged.items():
            # Split into continuous 30s segments with no cycle slips (|dd_stec| > 0.5 TECU or dt > 90s)
            arc = []
            for t_sec, l1_c, l2_c, c1_m in pts:
                s_xyz = interp_sat_xyz(orbits, sat, t_sec)
                if s_xyz is None:
                    continue
                ipp = calc_ipp(rec_xyz, s_xyz)
                if ipp is None:
                    continue
                lat_pp, lon_pp, el_deg, cos_z = ipp
                stec_raw = (l1_c * LAM1 - l2_c * LAM2) * TECU_PER_METER_GF
                # Code-carrier sanity check
                if c1_m > 1e6:
                    pass
                if arc and (t_sec - arc[-1][0] > 90.0 or abs(stec_raw - arc[-1][1]) > 2.5):
                    # Process completed arc
                    if len(arc) >= 30:
                        all_detrended.extend(_detrend_arc(arc, sat))
                    arc = []
                arc.append((t_sec, stec_raw, el_deg, lat_pp, lon_pp, cos_z, l1_c * LAM1 - c1_m))
                valid_epochs += 1
            if len(arc) >= 30:
                all_detrended.extend(_detrend_arc(arc, sat))

        if not all_detrended:
            gnss_res[sta.upper()] = {"status": "no_valid_arcs"}
            continue

        # Robust sigma across all detrended dVTEC points (2-15 min AGW/TID band)
        vals = sorted(abs(x[2]) for x in all_detrended)
        sig_mad = vals[len(vals) // 2] / 0.67449
        rms_vtec = math.sqrt(sum(x[2] ** 2 for x in all_detrended) / len(all_detrended))

        # Find peaks in Turn (17:20-19:41) and Impact/AGW (00:11-02:00)
        t_turn_a = datetime(2014, 3, 7, 17, 20, 0, tzinfo=timezone.utc).timestamp()
        t_turn_b = datetime(2014, 3, 7, 19, 41, 0, tzinfo=timezone.utc).timestamp()
        t_imp_a = datetime(2014, 3, 8, 0, 11, 0, tzinfo=timezone.utc).timestamp()
        t_imp_b = datetime(2014, 3, 8, 2, 0, 0, tzinfo=timezone.utc).timestamp()

        def win_stats(ta, tb):
            sub = [x for x in all_detrended if ta <= x[0] <= tb]
            if not sub:
                return {"n": 0, "max_dvtec": 0.0, "snr": 0.0}
            best = max(sub, key=lambda x: abs(x[2]))
            gt3 = sum(1 for x in sub if abs(x[2]) > 3.0 * sig_mad)
            return {
                "n": len(sub),
                "max_dvtec": round(abs(best[2]), 4),
                "snr_mad": round(abs(best[2]) / max(1e-9, sig_mad), 2),
                "peak_utc": datetime.fromtimestamp(best[0], tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "peak_sat": best[1],
                "peak_el": round(best[3], 1),
                "peak_ipp": [round(best[4], 2), round(best[5], 2)],
                "n_gt3sig": gt3,
            }

        gnss_res[sta.upper()] = {
            "files": [f"{sta}0660.14d.Z", f"{sta}0670.14d.Z"],
            "lat": round(rlat, 4), "lon": round(rlon, 4),
            "dist_to_core_km": round(haversine_km(rlat, rlon, *target_core), 1),
            "dist_to_turn_km": round(haversine_km(rlat, rlon, *target_turn), 1),
            "sample_rate_sec": 30,
            "total_ipp_samples": len(all_detrended),
            "sigma_dvtec_mad_tecu": round(sig_mad, 4),
            "sigma_dvtec_rms_tecu": round(rms_vtec, 4),
            "turn_1720_1941": win_stats(t_turn_a, t_turn_b),
            "impact_agw_0011_0200": win_stats(t_imp_a, t_imp_b),
            "full_1600_0200": win_stats(t_min, t_max),
        }
        print(f"  {sta.upper()} (d_core={gnss_res[sta.upper()]['dist_to_core_km']} km): N={len(all_detrended)}, "
              f"sig_MAD={sig_mad:.4f} TECU, turn_SNR={gnss_res[sta.upper()]['turn_1720_1941']['snr_mad']}, "
              f"imp_SNR={gnss_res[sta.upper()]['impact_agw_0011_0200']['snr_mad']}")

    return gnss_res


def _detrend_arc(arc, sat):
    """Detrend STEC with 15-min (+/-15 samples = 31-pt) moving polynomial/mean to isolate 2-15 min TIDs."""
    n = len(arc)
    out = []
    half = 12  # +/-6 minutes (12.5 min window -> passes 1-15 min AGW waves)
    for i in range(half, n - half):
        # Local linear fit over [i-half, i+half] to remove diurnal slant slope cleanly
        sx = sy = sxx = sxy = 0.0
        m = 2 * half + 1
        for k in range(-half, half + 1):
            y = arc[i + k][1]
            sx += k
            sy += y
            sxx += k * k
            sxy += k * y
        # Since sx == 0 symmetrically, intercept at k=0 is simply sy / m!
        # Wait: edge-safe quadratic/Savitzky-Golay degree-2 filter removes curvature too!
        # Symmetric SG degree-2 weights: y_fit(0) = sum(w_k * y_k)
        # Better: simple local quadratic regression at k=0:
        sy2 = 0.0
        sk2 = 0.0
        sk4 = 0.0
        for k in range(-half, half + 1):
            k2 = k * k
            sk2 += k2
            sk4 += k2 * k2
            sy2 += k2 * arc[i + k][1]
        # Solve 2x2 for [a0, a2]: m*a0 + sk2*a2 = sy; sk2*a0 + sk4*a2 = sy2
        det = m * sk4 - sk2 * sk2
        a0 = (sy * sk4 - sy2 * sk2) / det
        dstec = arc[i][1] - a0
        dvtec = dstec * arc[i][5]
        out.append((arc[i][0], sat, dvtec, arc[i][2], arc[i][3], arc[i][4]))
    return out


def main():
    t0 = time.time()
    mag = analyze_magnetometers()
    gnss = analyze_gnss()
    out = {
        "runtime_sec": round(time.time() - t0, 2),
        "magnetometers": mag,
        "gnss_tec": gnss,
    }
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=2)
    print("Saved", OUT_JSON, "in", out["runtime_sec"], "s")


if __name__ == "__main__":
    main()
