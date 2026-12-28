#!/usr/bin/env python3
"""
Phase 3 Stress Test 4:
Expand NOAA Global Drifter Program (GDP drifter_6hour_qc) empirical historical analysis
across ALL historical buoys passing near the 7th Arc bands (2000-2025):
  - Band A (34.5S / UGIB zone): 32.0S - 35.5S, 88E - 98E (near 7th Arc)
  - Band B (36.5S / mid-southern zone): 35.5S - 37.0S, 86E - 95E
  - Band C (37.5S / 37.0-39.0S primary convergence zone): 37.0S - 39.2S, 83E - 93E
  - Optional Band N (28.0S - 32.0S northern 7th Arc control): 28.0S - 32.0S, 94E - 103E

Measures empirical probability of reaching Western Indian Ocean (WIO) coastal zones
and compares transit-time distributions against confirmed MH370 debris discoveries:
  - Reunion Island (2015-07-29, 508 days)
  - Mozambique (2015-12-27 / 2016-02-27, ~660-721 days)
  - Tanzania / Pemba (2016-06-20, 835 days)
  - Madagascar (2016-06-06, ~821 days)
"""
import concurrent.futures
import csv
import io
import json
import math
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "data", "phase3_drifters")
os.makedirs(OUT_DIR, exist_ok=True)
ERDDAP = "https://osmc.noaa.gov/erddap/tabledap/drifter_6hour_qc.csv"

# Reference MH370 confirmed coastal arrival targets (lat, lon, radius_km, actual_days, label)
MH370_TARGETS = {
    "Reunion": (-21.1, 55.5, 350.0, 508, "Réunion Flaperon (508d, 2015-07-29)"),
    "Mozambique": (-21.5, 35.5, 450.0, 690, "Mozambique (659-721d, Dec 2015-Feb 2016)"),
    "Madagascar": (-16.5, 50.0, 450.0, 821, "E. Madagascar (821d, Jun 2016)"),
    "Tanzania": (-5.2, 39.8, 400.0, 835, "Pemba, Tanzania (835d, 2016-06-20)"),
    "SouthAfrica": (-33.5, 27.0, 450.0, 654, "Mossel Bay / S. Africa (654-745d)"),
}


def gc_km(la1, lo1, la2, lo2):
    r = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def fetch_url(url, timeout=45):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_band_ids(name, lat_min, lat_max, lon_min, lon_max):
    cache_path = os.path.join(OUT_DIR, f"ids_{name}.json")
    if os.path.exists(cache_path):
        return json.load(open(cache_path))

    ids = set()
    # Split into 5-year windows so ERDDAP never times out
    windows = [
        ("2000-01-01T00:00:00Z", "2006-01-01T00:00:00Z"),
        ("2006-01-01T00:00:00Z", "2012-01-01T00:00:00Z"),
        ("2012-01-01T00:00:00Z", "2018-01-01T00:00:00Z"),
        ("2018-01-01T00:00:00Z", "2025-12-31T00:00:00Z"),
    ]
    for t0, t1 in windows:
        q = (
            f"ID&latitude>={lat_min}&latitude<={lat_max}"
            f"&longitude>={lon_min}&longitude<={lon_max}"
            f"&time>={t0}&time<{t1}&distinct()"
        )
        url = f"{ERDDAP}?{urllib.parse.quote(q, safe='&=(),:')}"
        try:
            txt = fetch_url(url, timeout=45)
            lines = [l.strip() for l in txt.splitlines()[2:] if l.strip()]
            ids.update(lines)
        except Exception as e:
            print(f"  warn {name} {t0[:4]}: {e}", flush=True)
    res = sorted(ids)
    json.dump(res, open(cache_path, "w"))
    return res


def fetch_drifter_batch(batch_ids):
    """Fetch 1-point-per-day (or full 6h) track for a batch of up to 12 drifter IDs."""
    pat = "|".join(batch_ids)
    q = f'ID,time,latitude,longitude&ID=~"({pat})"'
    url = f"{ERDDAP}?{urllib.parse.quote(q, safe='&=(),~')}"
    txt = fetch_url(url, timeout=60)
    rows = []
    rd = csv.reader(io.StringIO(txt))
    hdr = next(rd, None)
    units = next(rd, None)
    for r in rd:
        if len(r) < 4:
            continue
        try:
            bid = r[0].strip()
            t_s = datetime.fromisoformat(r[1].replace("Z", "+00:00")).timestamp()
            la = float(r[2])
            lo = float(r[3])
            if -70 <= la <= 40 and -30 <= lo <= 160:
                rows.append((bid, t_s, la, lo))
        except Exception:
            continue
    return rows


def load_all_tracks(all_ids):
    track_cache = os.path.join(OUT_DIR, "all_tracks_compact.json")
    if os.path.exists(track_cache):
        return json.load(open(track_cache))

    batches = [all_ids[i:i + 12] for i in range(0, len(all_ids), 12)]
    print(f"Downloading {len(all_ids)} unique drifters in {len(batches)} batches...", flush=True)
    tracks = {}

    def worker(b):
        for attempt in range(2):
            try:
                return fetch_drifter_batch(b)
            except Exception as e:
                if attempt == 1:
                    print(f"  batch failed {b[:2]}: {e}", flush=True)
                    return []
                time.sleep(1.0)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for i, rows in enumerate(ex.map(worker, batches)):
            for bid, t_s, la, lo in rows:
                tracks.setdefault(bid, []).append((t_s, la, lo))
            if (i + 1) % 10 == 0 or i + 1 == len(batches):
                print(f"  batches {i+1}/{len(batches)} done (tracks={len(tracks)})", flush=True)

    # Sort and downsample to 1 point per 24h to keep JSON fast & compact (~5 MB)
    compact = {}
    for bid, pts in tracks.items():
        pts.sort(key=lambda x: x[0])
        daily = []
        last_t = -1e18
        for t_s, la, lo in pts:
            if t_s - last_t >= 86000.0:
                daily.append((round(t_s / 86400.0, 2), round(la, 3), round(lo, 3)))
                last_t = t_s
        if len(daily) >= 5:
            compact[bid] = daily
    json.dump(compact, open(track_cache, "w"))
    return compact


def analyze_band(band_name, lat_min, lat_max, lon_min, lon_max, tracks):
    """
    For every drifter crossing inside the band box near the 7th Arc, start tracking from
    the first entry into the box (requiring >= 120 days of remaining battery/transmission life
    or tracking all trajectories forward up to 1300 days, and also filtering out short-lived
    <=90d buoys that died mid-ocean from battery/loss to avoid survival bias!).
    """
    results = []
    for bid, pts in tracks.items():
        t_enter = None
        enter_idx = None
        for idx, (d, la, lo) in enumerate(pts):
            if lat_min <= la <= lat_max and lon_min <= lo <= lon_max:
                t_enter = d
                enter_idx = idx
                break
        if t_enter is None:
            continue

        t_end = pts[-1][0]
        lon_end = pts[-1][2]
        obs_days = t_end - t_enter

        # Check longitude & target hits after t_enter (up to 1350 days)
        reached_wio = False  # Crossed west of 60E (Mascarene / WIO basin)
        t_cross_60e = None
        min_lon = 999.0
        hits = {}

        for d, la, lo in pts[enter_idx:]:
            dt = d - t_enter
            if dt > 1350:
                break
            if lo < min_lon:
                min_lon = lo
            if lo <= 60.0 and not reached_wio:
                reached_wio = True
                t_cross_60e = dt
            for tname, (tla, tlo, rad_km, _, _) in MH370_TARGETS.items():
                if tname not in hits:
                    dist = gc_km(la, lo, tla, tlo)
                    if dist <= rad_km:
                        hits[tname] = round(dt, 1)

        # Distinguish genuine survival: did the buoy stay alive >= 365 days OR reach WIO OR die early in EIO?
        active_1yr = (obs_days >= 365.0) or reached_wio
        active_300d = (obs_days >= 300.0) or reached_wio
        results.append({
            "id": bid,
            "t_enter_lat": pts[enter_idx][1],
            "t_enter_lon": pts[enter_idx][2],
            "obs_days": round(obs_days, 1),
            "min_lon": round(min_lon, 2),
            "reached_wio": reached_wio,
            "t_cross_60e": round(t_cross_60e, 1) if t_cross_60e is not None else None,
            "active_1yr": active_1yr,
            "active_300d": active_300d,
            "hits": hits,
            "month_enter": datetime.fromtimestamp(t_enter * 86400.0, tz=timezone.utc).month,
        })
    return results


def summarize_band(name, res):
    n_tot = len(res)
    surv = [r for r in res if r["active_300d"]]
    n_surv = len(surv)
    n_wio_all = sum(1 for r in res if r["reached_wio"])
    n_wio_surv = sum(1 for r in surv if r["reached_wio"])

    # Also check southern-hemisphere late summer/autumn departures (Feb-May) vs all year
    feb_may = [r for r in surv if r["month_enter"] in (2, 3, 4, 5)]
    n_fm_wio = sum(1 for r in feb_may if r["reached_wio"])

    out = {
        "band": name,
        "n_total": n_tot,
        "n_active_300d_or_wio": n_surv,
        "wio_all_count": n_wio_all,
        "wio_all_pct": round(100.0 * n_wio_all / max(1, n_tot), 1),
        "wio_surv_pct": round(100.0 * n_wio_surv / max(1, n_surv), 1),
        "feb_may_n": len(feb_may),
        "feb_may_wio_pct": round(100.0 * n_fm_wio / max(1, len(feb_may)), 1),
        "targets": {},
    }
    for tname, (_, _, _, actual_d, _) in MH370_TARGETS.items():
        times = sorted(r["hits"][tname] for r in res if tname in r["hits"])
        errs = [round(t - actual_d, 1) for t in times]
        med_t = times[len(times) // 2] if times else None
        out["targets"][tname] = {
            "count": len(times),
            "pct_all": round(100.0 * len(times) / max(1, n_tot), 1),
            "pct_surv": round(100.0 * len(times) / max(1, n_surv), 1),
            "actual_days": actual_d,
            "median_days": med_t,
            "median_err_days": round(med_t - actual_d, 1) if med_t is not None else None,
            "min_days": times[0] if times else None,
            "max_days": times[-1] if times else None,
            "times_sample": times[:15],
        }
    return out


def main():
    t0 = time.time()
    # Narrow 7th Arc band boxes (±1.5 deg lon around 7th Arc + neighboring source swath)
    bands = [
        ("28-32S_North", -32.0, -28.0, 94.0, 103.5),
        ("34.5S_UGIB", -35.5, -32.0, 89.5, 97.5),
        ("36.5S_Mid", -37.0, -35.5, 87.5, 94.5),
        ("37.5S_South", -39.2, -37.0, 83.5, 92.5),
    ]
    all_ids = set()
    band_ids = {}
    for bname, la0, la1, lo0, lo1 in bands:
        ids = fetch_band_ids(bname, la0, la1, lo0, lo1)
        band_ids[bname] = ids
        all_ids.update(ids)
        print(f"Band {bname:14s}: {len(ids):3d} unique IDs", flush=True)

    tracks = load_all_tracks(sorted(all_ids))
    print(f"Loaded {len(tracks)} compact daily tracks in {time.time()-t0:.1f}s\n", flush=True)

    summaries = {}
    for bname, la0, la1, lo0, lo1 in bands:
        res = analyze_band(bname, la0, la1, lo0, lo1, tracks)
        s = summarize_band(bname, res)
        summaries[bname] = s
        print(f"=== {bname} (N_tot={s['n_total']}, N_surv300d={s['n_active_300d_or_wio']}) ===")
        print(f"  Reached WIO (<60E): {s['wio_all_count']}/{s['n_total']} ({s['wio_all_pct']}% raw, {s['wio_surv_pct']}% surv-adj) | Feb-May={s['feb_may_wio_pct']}% (n={s['feb_may_n']})")
        for tname, td in s["targets"].items():
            print(f"    {tname:12s}: {td['count']:2d} hits ({td['pct_surv']:4.1f}% surv) | actual={td['actual_days']}d | med={td['median_days']}d (err={td['median_err_days']}d) | range={td['min_days']}..{td['max_days']}d")

    with open(os.path.join(REPO_ROOT, "results", "stress_test4_results.json"), "w") as f:
        json.dump(summaries, f, indent=2)
    print(f"\nSaved stress_test4_results.json in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
