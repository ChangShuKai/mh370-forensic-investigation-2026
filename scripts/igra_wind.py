#!/usr/bin/env python3
"""
IGRA2 v2 Radiosonde Wind & Temperature Field Interpolator for 2014-03-07/08 UTC.
Uses exact fixed-width IGRA2 v2 column offsets to extract pressure, geopotential
height, temperature, wind direction, and wind speed across Indian Ocean stations.
"""
import glob
import math
import os
from datetime import datetime, timezone

PHASE2_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "phase2")


def parse_igra_int(s):
    s = s.strip()
    if not s:
        return None
    v = int(s)
    return None if v in (-9999, -8888) else v


def load_all_soundings(data_dir=PHASE2_DIR):
    soundings = []
    for path in sorted(glob.glob(os.path.join(data_dir, "igra_*.txt"))):
        cur = None
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("#"):
                    parts = line[1:].split()
                    # e.g. ASM00094610 2014 03 07 00 2315 130 ... -319275 1159764
                    stid = parts[0]
                    yr, mo, dy, hr = int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4])
                    rel = parts[5]
                    lat = int(parts[-2]) / 1e4
                    lon = int(parts[-1]) / 1e4
                    dt = datetime(yr, mo, dy, hr, 0, 0, tzinfo=timezone.utc)
                    # time relative to 2014-03-08 00:00:00 UTC in seconds
                    t_rel_00z = (dt - datetime(2014, 3, 8, 0, 0, 0, tzinfo=timezone.utc)).total_seconds()
                    # If release time is 23xx on previous day, effective balloon aloft time near cruise is ~ +0.5 hr after release
                    cur = {
                        "id": stid,
                        "dt": dt,
                        "t_s": t_rel_00z + 86400.0,  # seconds since 2014-03-07 00:00 UTC (so 00Z on Mar 8 = 86400)
                        "lat": lat,
                        "lon": lon,
                        "levels": [],  # (press_hpa, gph_m, temp_c, u_kts, v_kts)
                    }
                    soundings.append(cur)
                elif cur is not None and len(line) >= 48:
                    press = parse_igra_int(line[9:15])
                    gph = parse_igra_int(line[16:21])
                    temp10 = parse_igra_int(line[22:27])
                    wdir = parse_igra_int(line[40:45])
                    wspd10 = parse_igra_int(line[46:51])
                    if press is None or (temp10 is None and wdir is None):
                        continue
                    p_hpa = press / 100.0
                    if not (70.0 <= p_hpa <= 1050.0):
                        continue
                    temp_c = temp10 / 10.0 if temp10 is not None else None
                    u_kts = v_kts = None
                    if wdir is not None and wspd10 is not None and 0 <= wdir <= 360:
                        spd_kts = (wspd10 / 10.0) * 1.94384449
                        # Meteorological wind direction: FROM wdir degrees clockwise from North
                        # Velocity vector (u=East, v=North): u = -spd*sin(wdir), v = -spd*cos(wdir)
                        rad = math.radians(wdir)
                        u_kts = -spd_kts * math.sin(rad)
                        v_kts = -spd_kts * math.cos(rad)
                    cur["levels"].append((p_hpa, gph, temp_c, u_kts, v_kts))
        # Sort each sounding's levels by decreasing pressure (surface -> upper)
    valid = []
    for s in soundings:
        s["levels"].sort(key=lambda r: -r[0])
        if any(r[3] is not None and r[0] <= 300.0 for r in s["levels"]):
            valid.append(s)
    return valid


def fl_to_pressure_hpa(fl_hundred_ft):
    """Standard ICAO pressure altitude (100s ft) to static pressure (hPa)."""
    h_m = fl_hundred_ft * 100.0 * 0.3048
    if h_m <= 11000.0:
        T = 288.15 - 0.0065 * h_m
        return 1013.25 * (T / 288.15) ** 5.255877
    else:
        p11 = 226.3206
        return p11 * math.exp(-0.000157688 * (h_m - 11000.0))


def fl_to_isa_temp_c(fl_hundred_ft):
    h_m = fl_hundred_ft * 100.0 * 0.3048
    if h_m <= 11000.0:
        return 15.0 - 6.5 * (h_m / 1000.0)
    return -56.5


def interp_sounding_at_p(sounding, target_p_hpa):
    """Interpolate (temp_c, u_kts, v_kts, gph_m) vs log(p) for a single sounding."""
    lv_t = [(math.log(r[0]), r[2]) for r in sounding["levels"] if r[2] is not None]
    lv_w = [(math.log(r[0]), r[3], r[4]) for r in sounding["levels"] if r[3] is not None]
    lv_z = [(math.log(r[0]), r[1]) for r in sounding["levels"] if r[1] is not None]
    lp = math.log(target_p_hpa)

    def interp_1d(pts, idx=1):
        if not pts:
            return None
        # pts sorted by decreasing p -> decreasing log(p), so reverse to increasing log(p)
        pts_s = sorted(pts, key=lambda x: x[0])
        if lp <= pts_s[0][0]:
            return pts_s[0][idx]
        if lp >= pts_s[-1][0]:
            return pts_s[-1][idx]
        for i in range(len(pts_s) - 1):
            x0, x1 = pts_s[i][0], pts_s[i + 1][0]
            if x0 <= lp <= x1:
                w = (lp - x0) / (x1 - x0) if x1 > x0 else 0.0
                return pts_s[i][idx] * (1.0 - w) + pts_s[i + 1][idx] * w
        return None

    return (
        interp_1d(lv_t, 1),
        interp_1d(lv_w, 1),
        interp_1d(lv_w, 2),
        interp_1d(lv_z, 1),
    )


class IGRA2WindField:
    def __init__(self, data_dir=PHASE2_DIR):
        self.soundings = load_all_soundings(data_dir)
        # Keep only soundings with upper-air winds in 2014-03-07 12Z .. 2014-03-08 12Z
        # (t_s from 43200 to 129600)
        self.soundings = [s for s in self.soundings if 40000 <= s["t_s"] <= 135000]
        self._grid_cache = {}

    def summary(self):
        by_id = {}
        for s in self.soundings:
            by_id.setdefault(s["id"], []).append((s["dt"].strftime("%d %HZ"), s["lat"], s["lon"], len(s["levels"])))
        return by_id

    def query(self, lat, lon, t_s, fl=370.0):
        """
        Return (u_kts, v_kts, temp_c, isa_dev_c, gph_m, tas_mach1_kts) at (lat, lon, t_s, fl).
        Uses cached 1-deg lat / 2-hr / exact-FL grid interpolation for fast simulation.
        """
        key = (round(lat * 2.0) / 2.0, round(lon / 2.0) * 2.0, round(t_s / 3600.0) * 3600.0, int(round(fl)))
        cached = self._grid_cache.get(key)
        if cached is not None:
            return cached
        lat_q, lon_q, t_q, fl_q = key
        p_hpa = fl_to_pressure_hpa(fl_q)
        isa_t = fl_to_isa_temp_c(fl_q)

        w_sum_w = 0.0
        u_acc = v_acc = 0.0
        t_sum_w = 0.0
        t_acc = 0.0
        z_sum_w = 0.0
        z_acc = 0.0

        for s in self.soundings:
            dlat = (lat_q - s["lat"]) * 111.12
            dlon = (lon_q - s["lon"]) * 111.12 * math.cos(math.radians(0.5 * (lat_q + s["lat"]))) * 0.35
            dt_km = abs(t_q - s["t_s"]) / 3600.0 * 45.0
            d2 = dlat * dlat + dlon * dlon + dt_km * dt_km + 150.0 * 150.0
            wt = 1.0 / (d2 * d2)
            tc, uk, vk, zm = interp_sounding_at_p(s, p_hpa)
            if uk is not None and vk is not None:
                u_acc += wt * uk
                v_acc += wt * vk
                w_sum_w += wt
            if tc is not None:
                t_acc += wt * tc
                t_sum_w += wt
            if zm is not None:
                z_acc += wt * zm
                z_sum_w += wt

        u_kts = u_acc / w_sum_w if w_sum_w > 0 else 0.0
        v_kts = v_acc / w_sum_w if w_sum_w > 0 else 0.0
        temp_c = t_acc / t_sum_w if t_sum_w > 0 else isa_t
        gph_m = z_acc / z_sum_w if z_sum_w > 0 else fl_q * 100.0 * 0.3048
        a_kts = 38.967854 * math.sqrt(temp_c + 273.15)
        res = (u_kts, v_kts, temp_c, temp_c - isa_t, gph_m, a_kts)
        self._grid_cache[key] = res
        return res


if __name__ == "__main__":
    wf = IGRA2WindField()
    print("Stations loaded:", {k: len(v) for k, v in wf.summary().items()})
    for fl in [350, 370, 390]:
        print(f"\n--- Profile at FL{fl} (p={fl_to_pressure_hpa(fl):.1f} hPa, ISA={fl_to_isa_temp_c(fl):.1f}C) at 22:00Z ---")
        for lat, lon in [(5.0, 95.0), (-5.0, 94.0), (-15.0, 93.5), (-25.0, 92.5), (-34.5, 93.7), (-37.5, 90.0)]:
            u, v, tc, isad, zm, a = wf.query(lat, lon, 79200.0, fl)
            spd = math.hypot(u, v)
            print(f"  ({lat:6.1f}, {lon:5.1f}): T={tc:5.1f}C (ISA{isad:+4.1f}), wind=(u={u:+5.1f}, v={v:+5.1f}) kts [{spd:4.1f} kt], a={a:5.1f} kt (M0.82 TAS={0.82*a:5.1f} kt)")
