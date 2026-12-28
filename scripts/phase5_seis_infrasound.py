#!/usr/bin/env python3
"""
Phase 5 Part 2: Raw IRIS/EarthScope Seismic & Microbarograph Waveform Analysis
Downloads full GeoCSV waveforms (2014-03-07 16:00 UTC - 2014-03-08 03:00 UTC),
converts counts to physical units (m/s or Pa), computes exact P-wave (6.5 km/s),
T-phase (1.48 km/s), and Infrasound (310-340 m/s) arrival windows from 36.25S, 91.25E,
and measures empirical background sigma, peak amplitude, and SNR.
"""

import json
import math
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEIS_DIR = os.path.join(BASE_DIR, "data/phase5/seis")
OUT_JSON = os.path.join(BASE_DIR, "results/phase5_seis_results.json")
os.makedirs(SEIS_DIR, exist_ok=True)

R_EARTH_KM = 6371.0088
CORE_LAT, CORE_LON = -36.25, 91.25
TURN_LAT, TURN_LON = 5.0, 100.5
T_IMPACT = datetime(2014, 3, 8, 0, 19, 45, tzinfo=timezone.utc).timestamp()


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * R_EARTH_KM * math.asin(min(1.0, math.sqrt(a)))


def fetch_station_meta():
    url = (
        "https://service.iris.edu/fdsnws/station/1/query?"
        "minlat=-52&maxlat=10&minlon=45&maxlon=135"
        "&starttime=2014-03-07T16:00:00&endtime=2014-03-08T03:00:00"
        "&channel=BHZ,LDO,LDI&format=text&level=channel"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="replace")
    meta = {}
    for ln in txt.splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        p = ln.split("|")
        if len(p) < 15:
            continue
        net, sta, loc, cha = p[0], p[1], (p[2] or "--"), p[3]
        lat, lon = float(p[4]), float(p[5])
        scale = float(p[11]) if p[11] else 1.0
        units = p[13]
        srate = float(p[14]) if p[14] else 20.0
        meta[(net, sta, loc, cha)] = {
            "lat": lat, "lon": lon, "scale": scale, "units": units, "srate": srate,
            "sensor": p[10]
        }
    return meta


def download_geocsv(net, sta, loc, cha, t0_str, t1_str, out_path):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
        return True
    url = (
        f"https://service.iris.edu/fdsnws/dataselect/1/query?"
        f"net={net}&sta={sta}&loc={loc}&cha={cha}"
        f"&starttime={t0_str}&endtime={t1_str}&format=geocsv"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            if resp.status != 200:
                return False
            data = resp.read()
            if len(data) < 200:
                return False
            with open(out_path, "wb") as f:
                f.write(data)
        return True
    except Exception as e:
        print(f"  warn download {net}.{sta}.{loc}.{cha} ({t0_str}): {e}")
        return False


def parse_geocsv(path, scale):
    """Parse IRIS GeoCSV into (times_epoch_sec, physical_vals) handles multi-segment GeoCSV."""
    times = []
    vals = []
    srate = None
    t_cur = None
    inv_scale = 1.0 / scale if scale and scale != 0 else 1.0
    # Wait: GeoCSV can have explicit ISO timestamps per line OR single-column sample list with sample_rate_hz & start_time!
    with open(path, "r", errors="replace") as f:
        for ln in f:
            if ln.startswith("#"):
                if "sample_rate_hz:" in ln:
                    try:
                        srate = float(ln.split(":", 1)[1].strip())
                    except Exception:
                        pass
                elif "start_time:" in ln:
                    try:
                        ts = ln.split(":", 1)[1].strip().replace("Z", "+00:00")
                        t_cur = datetime.fromisoformat(ts).timestamp()
                    except Exception:
                        pass
                continue
            s = ln.strip()
            if not s or s.startswith("Time") or s.startswith("Sample"):
                continue
            if "," in s:
                t_str, v_str = s.split(",", 1)
                try:
                    if "T" in t_str:
                        t_s = datetime.fromisoformat(t_str.replace("Z", "+00:00")).timestamp()
                    else:
                        t_s = float(t_str)
                    times.append(t_s)
                    vals.append(float(v_str) * inv_scale)
                except Exception:
                    continue
            else:
                if t_cur is not None and srate:
                    try:
                        vals.append(float(s) * inv_scale)
                        times.append(t_cur)
                        t_cur += 1.0 / srate
                    except Exception:
                        continue
    return times, vals, srate


def bandpass_simple(vals, srate, f_lo, f_hi):
    """Fast O(N) zero-phase-like moving-average high-pass + low-pass cascade in pure Python."""
    n = len(vals)
    if n < 20:
        return vals
    # 1. Remove slow baseline (high-pass via moving average of width W_hp ~ srate / f_lo)
    w_hp = max(3, int(round(srate / f_lo)))
    half_hp = w_hp // 2
    ps = [0.0] * (n + 1)
    for i, v in enumerate(vals):
        ps[i + 1] = ps[i] + v
    hp = [0.0] * n
    for i in range(n):
        a = max(0, i - half_hp)
        b = min(n, i + half_hp + 1)
        hp[i] = vals[i] - (ps[b] - ps[a]) / (b - a)

    # 2. Low-pass smoothing (moving average of width W_lp ~ 0.44 * srate / f_hi)
    w_lp = max(1, int(round(0.44 * srate / f_hi)))
    if w_lp <= 1:
        return hp
    half_lp = w_lp // 2
    ps2 = [0.0] * (n + 1)
    for i, v in enumerate(hp):
        ps2[i + 1] = ps2[i] + v
    bp = [0.0] * n
    for i in range(n):
        a = max(0, i - half_lp)
        b = min(n, i + half_lp + 1)
        bp[i] = (ps2[b] - ps2[a]) / (b - a)
    return bp


def main():
    t0 = time.time()
    meta = fetch_station_meta()

    targets = [
        # Barometers / Microbarographs
        ("IU", "NWAO", "30", "LDO", "baro"),
        ("G",  "RER",  "00", "LDI", "baro"),
        ("G",  "RODM", "00", "LDO", "baro"),
        # Southern Indian Ocean + WA Seismic (20-40 Hz)
        ("G",  "AIS",  "00", "BHZ", "seis"),
        ("G",  "PAF",  "00", "BHZ", "seis"),
        ("II", "COCO", "10", "BHZ", "seis"),
        ("II", "DGAR", "10", "BHZ", "seis"),
        ("IU", "NWAO", "00", "BHZ", "seis"),
        ("AU", "BLDU", "--", "BHZ", "seis"),
        ("AU", "KMBL", "--", "BHZ", "seis"),
        ("AU", "GIRL", "--", "BHZ", "seis"),
        # Malacca Strait / Penang / Sumatra Seismic
        ("MY", "KUM",  "--", "BHZ", "seis_turn"),
        ("MY", "IPM",  "--", "BHZ", "seis_turn"),
        ("PS", "PSI",  "--", "BHZ", "seis_turn"),
    ]

    # Download in 2 chunks to stay fast and avoid timeout
    chunks_full = [
        ("2014-03-07T16:00:00", "2014-03-07T21:30:00", "c1"),
        ("2014-03-07T21:30:00", "2014-03-08T03:00:00", "c2"),
    ]
    chunks_turn = [
        ("2014-03-07T16:00:00", "2014-03-07T21:30:00", "c1"),
    ]

    results = {}
    for net, sta, loc, cha, kind in targets:
        m = meta.get((net, sta, loc, cha))
        if not m:
            print(f"Missing meta for {net}.{sta}.{loc}.{cha}")
            continue
        # Handle missing scale on barometers (LDO/LDI often raw Pa or counts/Pa)
        scale = m["scale"] if m["scale"] > 0 else 1.0
        srate = m["srate"]
        lat, lon = m["lat"], m["lon"]
        d_core = haversine_km(lat, lon, CORE_LAT, CORE_LON)
        d_turn = haversine_km(lat, lon, TURN_LAT, TURN_LON)

        chunks = chunks_turn if kind == "seis_turn" else chunks_full
        all_t = []
        all_v = []
        files = []
        for ts, te, tag in chunks:
            fn = f"{net}_{sta}_{loc}_{cha}_{tag}.geocsv"
            fp = os.path.join(SEIS_DIR, fn)
            ok = download_geocsv(net, sta, loc, cha, ts, te, fp)
            if ok:
                t_c, v_c, sr_c = parse_geocsv(fp, scale)
                if sr_c:
                    srate = sr_c
                all_t.extend(t_c)
                all_v.extend(v_c)
                files.append(fn)

        if len(all_v) < 100:
            results[f"{net}.{sta}.{cha}"] = {"status": "no_data"}
            continue

        # Sort just in case
        paired = sorted(zip(all_t, all_v), key=lambda x: x[0])
        times = [p[0] for p in paired]
        vals = [p[1] for p in paired]

        # Bandpass filter
        if kind == "baro":
            # Infrasound/microbarom band 0.005 Hz - 0.35 Hz (or raw high-pass > 0.005 Hz)
            bp = bandpass_simple(vals, srate, 0.005, min(0.45 * srate, 0.4))
            unit = m["units"] or "Pa"
        else:
            # Seismic body/T-phase band: 0.5 - 5.0 Hz
            bp = bandpass_simple(vals, srate, 0.5, min(0.45 * srate, 5.0))
            unit = "m/s"

        # Background baseline sigma (16:00 - 17:15 UTC or median absolute deviation across full record)
        t_base_end = datetime(2014, 3, 7, 17, 15, 0, tzinfo=timezone.utc).timestamp()
        base_vals = [abs(bp[i]) for i in range(len(times)) if times[i] <= t_base_end]
        if len(base_vals) < 100:
            base_vals = [abs(x) for x in bp]
        base_sorted = sorted(base_vals)
        sig_mad = base_sorted[len(base_sorted) // 2] / 0.67449
        rms_base = math.sqrt(sum(v * v for v in base_vals) / len(base_vals))
        sig_use = max(sig_mad, 1e-18)

        def check_win(ta, tb):
            best_i = None
            best_abs = -1.0
            n = 0
            gt3 = 0
            for i, ts in enumerate(times):
                if ta <= ts <= tb:
                    n += 1
                    av = abs(bp[i])
                    if av > 3.0 * sig_use:
                        gt3 += 1
                    if av > best_abs:
                        best_abs = av
                        best_i = i
            if best_i is None:
                return {"n": 0, "max_abs": 0.0, "snr_mad": 0.0, "peak_utc": None, "n_gt3sig": 0}
            return {
                "n": n,
                "max_abs": best_abs,
                "snr_mad": round(best_abs / sig_use, 2),
                "snr_rms": round(best_abs / max(1e-18, rms_base), 2),
                "peak_utc": datetime.fromtimestamp(times[best_i], tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-4] + "Z",
                "n_gt3sig": gt3,
            }

        # Exact theoretical arrival windows from Core (36.25S, 91.25E @ 00:19:45 UTC):
        # P-wave (6.5 km/s) -> +5 min window
        t_p0 = T_IMPACT + d_core / 6.8 - 60.0
        t_p1 = T_IMPACT + d_core / 5.5 + 180.0
        # T-phase (1.48 km/s) -> +/- 4 min window
        t_t0 = T_IMPACT + d_core / 1.52 - 180.0
        t_t1 = T_IMPACT + d_core / 1.44 + 240.0
        # Infrasound (310 - 340 m/s)
        t_inf0 = T_IMPACT + (d_core * 1000.0) / 345.0 - 300.0
        t_inf1 = T_IMPACT + (d_core * 1000.0) / 305.0 + 300.0

        # Turn window (17:20 - 19:41 UTC)
        t_turn0 = datetime(2014, 3, 7, 17, 20, 0, tzinfo=timezone.utc).timestamp()
        t_turn1 = datetime(2014, 3, 7, 19, 41, 0, tzinfo=timezone.utc).timestamp()

        # 30-second envelope summary (max abs per 30s bin across 16:00-03:00 = 1320 bins) for plotting
        t_start_16 = datetime(2014, 3, 7, 16, 0, 0, tzinfo=timezone.utc).timestamp()
        env_30s = [None] * 1320
        for i, ts in enumerate(times):
            b = int((ts - t_start_16) / 30.0)
            if 0 <= b < 1320:
                av = abs(bp[i])
                if env_30s[b] is None or av > env_30s[b]:
                    env_30s[b] = av

        key = f"{net}.{sta}.{cha}"
        entry = {
            "files": files,
            "lat": lat, "lon": lon,
            "sensor": m["sensor"],
            "sample_rate_hz": srate,
            "units": unit,
            "dist_core_km": round(d_core, 1),
            "dist_turn_km": round(d_turn, 1),
            "n_samples": len(vals),
            "sigma_mad": sig_use,
            "sigma_rms": rms_base,
            "turn_1720_1941": check_win(t_turn0, t_turn1),
            "full_window": check_win(times[0], times[-1]),
            "env_30s_max": env_30s,
        }
        if kind != "seis_turn":
            entry["p_wave_window"] = {
                "utc_range": [datetime.fromtimestamp(t_p0, tz=timezone.utc).strftime("%H:%M:%S"),
                              datetime.fromtimestamp(t_p1, tz=timezone.utc).strftime("%H:%M:%S")],
                **check_win(t_p0, t_p1),
            }
            entry["t_phase_window"] = {
                "utc_range": [datetime.fromtimestamp(t_t0, tz=timezone.utc).strftime("%H:%M:%S"),
                              datetime.fromtimestamp(t_t1, tz=timezone.utc).strftime("%H:%M:%S")],
                **check_win(t_t0, t_t1),
            }
            entry["infrasound_window"] = {
                "utc_range": [datetime.fromtimestamp(t_inf0, tz=timezone.utc).strftime("%H:%M:%S"),
                              datetime.fromtimestamp(t_inf1, tz=timezone.utc).strftime("%H:%M:%S")],
                **check_win(t_inf0, t_inf1),
            }
        results[key] = entry
        p_snr = entry.get("p_wave_window", {}).get("snr_mad", "-")
        t_snr = entry.get("t_phase_window", {}).get("snr_mad", "-")
        i_snr = entry.get("infrasound_window", {}).get("snr_mad", "-")
        print(f"  {key} ({srate}Hz, d_core={d_core:.0f}km): sig={sig_use:.3e} {unit}, "
              f"P_SNR={p_snr}, T_SNR={t_snr}, Inf_SNR={i_snr}, Turn_SNR={entry['turn_1720_1941']['snr_mad']}")

    with open(OUT_JSON, "w") as f:
        json.dump({"runtime_sec": round(time.time() - t0, 2), "stations": results}, f, indent=2)
    print("Saved", OUT_JSON, "in", round(time.time() - t0, 2), "s")


if __name__ == "__main__":
    main()
