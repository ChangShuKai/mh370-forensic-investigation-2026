#!/usr/bin/env python3
"""
Phase 5 Part 3 & 4:
- NOAA NCEI GridSat-B1 (MTSAT-2 / FY-2E / Meteosat-7) raw 0.07-deg IRWIN (11 um), IRWVP (6.7 um), VSCHN (0.6 um)
  calibrated brightness temperature & spatial anomaly scan over Malacca (15Z/18Z/21Z) & 7th Arc (21Z/00Z/03Z/06Z).
- NASA GIBS 250m MODIS Terra & Aqua TrueColor mosaic (2014-03-08) over 34.875S-39.375S, 87.75E-94.5E:
  exact cloud cover fraction & clear-ocean glint/slick anomaly scan over 36.0-36.5S and 37.0-38.0S.
- ATSB 661 AOIs & GA Record 2017/13 (PLEIADES 1A 70 objects) spatial cross-check with Phase 4 blocks.
"""

import io
import json
import math
import os
import time
import urllib.request
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAT_DIR = os.path.join(BASE_DIR, "data/phase5/sat")
OUT_JSON = os.path.join(BASE_DIR, "results/phase5_sat_aoi_results.json")
os.makedirs(SAT_DIR, exist_ok=True)


def fetch_text(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", errors="replace")


def parse_opendap_ascii_1d(txt, varname):
    vals = []
    in_var = False
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith(varname + "[") or s.startswith(varname + ","):
            # Could be inline values on next line or same line
            in_var = True
            if "," in s and "[" in s and "]" in s and s.endswith("]"):
                continue
            continue
        if in_var:
            if not s or (not s[0].isdigit() and s[0] not in "-+."):
                if vals:
                    break
                continue
            for tok in s.split(","):
                tok = tok.strip()
                if tok:
                    vals.append(float(tok))
    return vals


def parse_opendap_ascii_grid(txt, varname):
    """Parse OPeNDAP .ascii Grid array section into dict[(r, c)] -> int/float."""
    rows = []
    in_block = False
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith(f"{varname}.{varname}["):
            in_block = True
            continue
        if in_block:
            if s.startswith(f"{varname}."):
                break
            if not s:
                continue
            # Format: [0][r], v0, v1, v2, ...
            if s.startswith("["):
                _, rest = s.split(",", 1)
                vals = [float(x.strip()) for x in rest.split(",") if x.strip()]
                rows.append(vals)
    return rows


def analyze_gridsat():
    print("=== Analyzing NOAA GridSat-B1 (MTSAT-2 / Meteosat-7 / FY-2E) ===")
    base_url = "https://www.ncei.noaa.gov/thredds/dodsC/cdr/gridsat/2014"
    ref_nc = f"{base_url}/GRIDSAT-B1.2014.03.08.00.v02r01.nc"
    lat_txt = fetch_text(f"{ref_nc}.ascii?lat[0:1:1999]")
    lon_txt = fetch_text(f"{ref_nc}.ascii?lon[0:1:5142]")
    lats = parse_opendap_ascii_1d(lat_txt, "lat")
    lons = parse_opendap_ascii_1d(lon_txt, "lon")
    print(f"  GridSat grid: n_lat={len(lats)} [{lats[0]:.2f}..{lats[-1]:.2f}], n_lon={len(lons)} [{lons[0]:.2f}..{lons[-1]:.2f}]")

    def idx_range(arr, vmin, vmax):
        idxs = [i for i, v in enumerate(arr) if vmin <= v <= vmax]
        return idxs[0], idxs[-1], arr[idxs[0]:idxs[-1] + 1]

    # Region 1: Malacca / Andaman Turn (-2 to +10 N, 92 to 105 E)
    r_turn0, r_turn1, turn_lats = idx_range(lats, -2.0, 10.0)
    c_turn0, c_turn1, turn_lons = idx_range(lons, 92.0, 105.0)
    # Region 2: 7th Arc Core & South (-41 to -30 S, 84 to 98 E)
    r_arc0, r_arc1, arc_lats = idx_range(lats, -41.0, -30.0)
    c_arc0, c_arc1, arc_lons = idx_range(lons, 84.0, 98.0)

    tasks = [
        ("2014.03.07.15", "turn", r_turn0, r_turn1, c_turn0, c_turn1, turn_lats, turn_lons),
        ("2014.03.07.18", "turn", r_turn0, r_turn1, c_turn0, c_turn1, turn_lats, turn_lons),
        ("2014.03.07.21", "turn", r_turn0, r_turn1, c_turn0, c_turn1, turn_lats, turn_lons),
        ("2014.03.07.21", "arc7", r_arc0, r_arc1, c_arc0, c_arc1, arc_lats, arc_lons),
        ("2014.03.08.00", "arc7", r_arc0, r_arc1, c_arc0, c_arc1, arc_lats, arc_lons),
        ("2014.03.08.03", "arc7", r_arc0, r_arc1, c_arc0, c_arc1, arc_lats, arc_lons),
        ("2014.03.08.06", "arc7", r_arc0, r_arc1, c_arc0, c_arc1, arc_lats, arc_lons),
    ]

    sat_out = {}
    for stamp, reg, r0, r1, c0, c1, sub_lats, sub_lons in tasks:
        fname = f"GRIDSAT-B1.{stamp}.v02r01.nc"
        q = f"{base_url}/{fname}.ascii?satname[0:0][0:4],irwin_cdr[0:0][{r0}:1:{r1}][{c0}:1:{c1}],irwvp[0:0][{r0}:1:{r1}][{c0}:1:{c1}],vschn[0:0][{r0}:1:{r1}][{c0}:1:{c1}],satid_ir[0:0][{r0}:1:{r1}][{c0}:1:{c1}]"
        raw_txt = fetch_text(q, timeout=45)
        with open(os.path.join(SAT_DIR, f"{fname}_{reg}.ascii"), "w") as f:
            f.write(raw_txt)

        # Parse satname list
        satnames = []
        for ln in raw_txt.splitlines():
            if ln.startswith("[0],"):
                satnames = [x.strip().strip('"') for x in ln.split(",", 1)[1].split(",")]
                break

        ir_raw = parse_opendap_ascii_grid(raw_txt, "irwin_cdr")
        wv_raw = parse_opendap_ascii_grid(raw_txt, "irwvp")
        vs_raw = parse_opendap_ascii_grid(raw_txt, "vschn")
        sid_raw = parse_opendap_ascii_grid(raw_txt, "satid_ir")

        nr, nc = len(ir_raw), len(ir_raw[0])
        # Convert to physical units: TB_K = raw * 0.01 + 200.0; fill = -31999 (< -30000)
        tb_ir = [[(ir_raw[r][c] * 0.01 + 200.0 if ir_raw[r][c] > -30000 else None) for c in range(nc)] for r in range(nr)]
        tb_wv = [[(wv_raw[r][c] * 0.01 + 200.0 if wv_raw[r][c] > -30000 else None) for c in range(nc)] for r in range(nr)]
        vis_r = [[(vs_raw[r][c] * 4e-5 + 1.0 if vs_raw[r][c] > -30000 else None) for c in range(nc)] for r in range(nr)]

        valid_ir = [tb_ir[r][c] for r in range(nr) for c in range(nc) if tb_ir[r][c] is not None]
        mean_ir = sum(valid_ir) / len(valid_ir)
        std_ir = math.sqrt(sum((v - mean_ir) ** 2 for v in valid_ir) / len(valid_ir))
        cold_cloud_pct = 100.0 * sum(1 for v in valid_ir if v < 260.0) / len(valid_ir)
        deep_conv_pct = 100.0 * sum(1 for v in valid_ir if v < 230.0) / len(valid_ir)

        # 3x3 spatial high-pass residual (local hotspot / local cold top z-score)
        res_vals = []
        best_warm = (-1.0, None, None, 0.0)
        best_cold = (999.0, None, None, 0.0)
        for r in range(1, nr - 1):
            for c in range(1, nc - 1):
                vc = tb_ir[r][c]
                if vc is None:
                    continue
                nbrs = [tb_ir[r + dr][c + dc] for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                        if (dr != 0 or dc != 0) and tb_ir[r + dr][c + dc] is not None]
                if len(nbrs) < 6:
                    continue
                loc_m = sum(nbrs) / len(nbrs)
                diff = vc - loc_m
                res_vals.append((diff, r, c, vc))
                if diff > best_warm[0]:
                    best_warm = (diff, sub_lats[r], sub_lons[c], vc)
                if diff < best_cold[0]:
                    best_cold = (diff, sub_lats[r], sub_lons[c], vc)

        rms_res = math.sqrt(sum(x[0] ** 2 for x in res_vals) / len(res_vals))
        warm_snr = best_warm[0] / rms_res
        cold_snr = abs(best_cold[0]) / rms_res

        # Core box specific stats for arc7: [-36.7, -35.8] x [90.5, 92.2]
        core_ir = []
        for r in range(nr):
            if -36.7 <= sub_lats[r] <= -35.8:
                for c in range(nc):
                    if 90.5 <= sub_lons[c] <= 92.2 and tb_ir[r][c] is not None:
                        core_ir.append(tb_ir[r][c])

        # Dominant source satellite ID
        sids = {}
        for r in range(nr):
            for c in range(nc):
                si = int(sid_raw[r][c])
                if 0 <= si < len(satnames):
                    nm = satnames[si]
                    sids[nm] = sids.get(nm, 0) + 1

        key = f"{stamp}_{reg}"
        sat_out[key] = {
            "file": fname,
            "region": reg,
            "grid_shape": [nr, nc],
            "sat_sources": sids,
            "ir11_mean_K": round(mean_ir, 2),
            "ir11_std_K": round(std_ir, 2),
            "ir11_min_K": round(min(valid_ir), 2),
            "ir11_max_K": round(max(valid_ir), 2),
            "cloud_lt260K_pct": round(cold_cloud_pct, 1),
            "deep_conv_lt230K_pct": round(deep_conv_pct, 1),
            "spatial_3x3_sigma_K": round(rms_res, 2),
            "max_warm_spike": {"dT_K": round(best_warm[0], 2), "snr": round(warm_snr, 2), "lat": round(best_warm[1], 2), "lon": round(best_warm[2], 2), "tb_K": round(best_warm[3], 2)},
            "max_cold_spike": {"dT_K": round(best_cold[0], 2), "snr": round(cold_snr, 2), "lat": round(best_cold[1], 2), "lon": round(best_cold[2], 2), "tb_K": round(best_cold[3], 2)},
            "core_358_367_ir_mean_K": round(sum(core_ir) / len(core_ir), 2) if core_ir else None,
            "core_358_367_ir_min_K": round(min(core_ir), 2) if core_ir else None,
            "core_358_367_cloud_lt260K_pct": round(100.0 * sum(1 for v in core_ir if v < 260.0) / len(core_ir), 1) if core_ir else None,
            "tb_grid_K": [[round(v, 1) if v is not None else None for v in row] for row in tb_ir],
            "lats": [round(x, 3) for x in sub_lats],
            "lons": [round(x, 3) for x in sub_lons],
        }
        print(f"  {key}: src={sids} IR_mean={mean_ir:.1f}K (std={std_ir:.1f}K), cloud={cold_cloud_pct:.1f}%, "
              f"3x3_sig={rms_res:.2f}K, warm_SNR={warm_snr:.2f} (dT={best_warm[0]:+.2f}K@{best_warm[1]:.2f},{best_warm[2]:.2f}), "
              f"core_cloud={sat_out[key]['core_358_367_cloud_lt260K_pct']}%")
    return sat_out


def analyze_gibs_modis():
    print("=== Downloading & Analyzing NASA GIBS 250m MODIS Terra/Aqua (2014-03-08) ===")
    # Level 8 in 250m CRS84: tile = 1.125 deg (512x512 px)
    # lon_min = -180 + col * 1.125, lat_max = 90 - row * 1.125
    # Target corridor: lon in [87.75, 94.50] -> col in [238..243] (6 cols)
    #                  lat in [-39.375, -34.875] -> row in [111..114] (4 rows)
    cols = list(range(238, 244))
    rows = list(range(111, 115))
    lon0 = -180.0 + cols[0] * 1.125   # 87.75
    lat0 = 90.0 - rows[0] * 1.125     # -34.875
    lon1 = lon0 + len(cols) * 1.125   # 94.50
    lat1 = lat0 - len(rows) * 1.125   # -39.375

    out = {}
    for layer, tag in [
        ("MODIS_Terra_CorrectedReflectance_TrueColor", "terra_20140308"),
        ("MODIS_Aqua_CorrectedReflectance_TrueColor", "aqua_20140308"),
    ]:
        mosaic = Image.new("RGB", (len(cols) * 512, len(rows) * 512), (0, 0, 0))
        ok_tiles = 0
        for ri, r in enumerate(rows):
            for ci, c in enumerate(cols):
                url = f"https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/{layer}/default/2014-03-08/250m/8/{r}/{c}.jpg"
                try:
                    data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
                    tile_im = Image.open(io.BytesIO(data)).convert("RGB")
                    mosaic.paste(tile_im, (ci * 512, ri * 512))
                    ok_tiles += 1
                except Exception as e:
                    print(f"  tile err {tag} r={r} c={c}: {e}")

        # Save downsampled preview mosaic + analyze core box [36.0-36.5S, 90.8-91.6E] and south box [37.0-38.0S, 88.4-90.0E]
        prev = mosaic.resize((1200, 800), Image.Resampling.BILINEAR)
        prev_path = os.path.join(SAT_DIR, f"gibs_{tag}_mosaic.png")
        prev.save(prev_path)

        # Sample pixels at stride 2 (~500m) for exact RGB/albedo/glint statistics
        w, h = mosaic.size
        px = mosaic.load()

        def box_stats(b_lat_s, b_lat_n, b_lon_w, b_lon_e):
            x_a = max(0, int((b_lon_w - lon0) / (lon1 - lon0) * w))
            x_b = min(w, int((b_lon_e - lon0) / (lon1 - lon0) * w))
            y_a = max(0, int((lat0 - b_lat_n) / (lat0 - lat1) * h))
            y_b = min(h, int((lat0 - b_lat_s) / (lat0 - lat1) * h))
            lums = []
            # Bright cloud threshold in 0..255 MODIS TrueColor ~ lum > 110 (dark ocean ~ 10-45, sunglint ~ 50-95)
            n_cloud = n_glint = n_dark = n_gap = 0
            for y in range(y_a, y_b, 2):
                for x in range(x_a, x_b, 2):
                    r_v, g_v, b_v = px[x, y]
                    lum = 0.299 * r_v + 0.587 * g_v + 0.114 * b_v
                    if r_v == 0 and g_v == 0 and b_v == 0:
                        n_gap += 1
                        continue
                    lums.append(lum)
                    if lum >= 115.0:
                        n_cloud += 1
                    elif lum >= 55.0:
                        n_glint += 1
                    else:
                        n_dark += 1
            n_tot = max(1, len(lums))
            mean_l = sum(lums) / n_tot if lums else 0.0
            std_l = math.sqrt(sum((v - mean_l) ** 2 for v in lums) / n_tot) if lums else 0.0
            return {
                "n_valid_px": len(lums),
                "n_orbit_gap_px": n_gap,
                "cloud_pct": round(100.0 * n_cloud / n_tot, 1),
                "glint_thin_cloud_pct": round(100.0 * n_glint / n_tot, 1),
                "clear_dark_ocean_pct": round(100.0 * n_dark / n_tot, 1),
                "mean_lum_0_255": round(mean_l, 1),
                "std_lum": round(std_l, 1),
            }

        core_s = box_stats(-36.5, -36.0, 90.8, 91.6)
        south_s = box_stats(-38.0, -37.0, 88.4, 90.0)
        full_s = box_stats(-39.0, -35.0, 88.0, 94.0)
        out[tag] = {
            "layer": layer,
            "tiles_fetched": ok_tiles,
            "bbox": [lon0, lat1, lon1, lat0],
            "mosaic_file": os.path.basename(prev_path),
            "core_360_365S": core_s,
            "south_370_380S": south_s,
            "corridor_350_390S": full_s,
        }
        print(f"  {tag}: tiles={ok_tiles}/24 | Core 36-36.5S: cloud={core_s['cloud_pct']}%, clear={core_s['clear_dark_ocean_pct']}%, gap={core_s['n_orbit_gap_px']} | "
              f"South 37-38S: cloud={south_s['cloud_pct']}%, clear={south_s['clear_dark_ocean_pct']}%")
    return out


def analyze_aoi_and_pleiades():
    print("=== Cross-checking ATSB 661 AOIs & GA Record 2017/13 (PLEIADES 1A 70 Objects) ===")
    # From GA Record 2017/13 (Tables 1-4) retrieved verbatim from ATSB:
    # 12 objects rated Origin=5 ("probably man-made") + 58 other objects (Total 70) on 23 March 2014 (15 days after crash)
    pleiades_manmade = [
        ("PHR_1-1", -35.20532, 90.457967, 39, 5),
        ("PHR_3-7", -34.55709, 90.456295, 60, 5),
        ("PHR_3-10", -34.59384, 90.493447, 28, 5),
        ("PHR_4-2", -34.45100, 91.355206, 70, 5),
        ("PHR_4-3", -34.45289, 91.354443, 23, 5),
        ("PHR_4-4", -34.45283, 91.355169, 43, 5),
        ("PHR_4-5", -34.45326, 91.355020, 28, 5),
        ("PHR_4-6", -34.45946, 91.364210, 25, 5),
        ("PHR_4-18", -34.49835, 91.306980, 69, 5),
        ("PHR_4-19", -34.50437, 91.305206, 41, 5),
        ("PHR_4-26", -34.54438, 91.304036, 49, 5),
        ("PHR_4-27", -34.54901, 91.292308, 39, 5),
    ]
    # Compute distance of PHR_4 cluster (~34.5S, 91.3E) to 7th Arc and to our New Core (36.25S, 91.25E)
    with open(os.path.join(BASE_DIR, "data/external/layer4/arc7_points.json")) as f:
        arc = json.load(f)["10.668"]
    def min_dist_arc_km(lat, lon):
        best = 1e9
        for alon, alat in arc:
            d = math.hypot((lon - alon) * 111.32 * math.cos(math.radians(lat)), (lat - alat) * 111.13)
            if d < best:
                best = d
        return best

    # Mean PHR_4 position: (-34.50S, 91.33E) -> 15-day drift to 34.5S, 91.3E from 36.25S, 91.25E = ~194 km North (~0.15 m/s = 0.29 kt northward drift!)
    phr4_lat = sum(x[1] for x in pleiades_manmade[3:]) / 9.0
    phr4_lon = sum(x[2] for x in pleiades_manmade[3:]) / 9.0
    d_arc_phr4 = min_dist_arc_km(phr4_lat, phr4_lon)
    d_to_core_km = math.hypot((phr4_lon - 91.25) * 111.32 * math.cos(math.radians(-35.4)), (phr4_lat - (-36.25)) * 111.13)
    req_drift_mps = (d_to_core_km * 1000.0) / (15.0 * 86400.0)

    return {
        "atsb_661_aoi_status": {
            "total_aois_identified": 661,
            "breakdown_as_of_dec2016": {"category_3": 605, "category_2": 39, "category_1": 2, "subtotal_dec2016": 646, "final_jan2017_total": 661},
            "investigated_optically_or_highres": 82,
            "uninvestigated_filtered_out": 579,
            "confirmed_shipwrecks": 4,
            "public_coordinates_available": False,
            "audit_note": "ATSB Final Report (3 Oct 2017) & AusSeabed WFS publish bathymetry/backscatter coverage and 4 shipwreck coordinates, NOT a coordinate table of the 579 uninvestigated Category 3 contacts. However, Geoscience Australia 2022 Review found 11 previously unflagged contacts in just 1 Go Phoenix northern block.",
        },
        "ga_record_2017_13_pleiades_23mar2014": {
            "total_objects": 70,
            "origin_5_probably_manmade": 12,
            "phr4_cluster_center": [round(phr4_lat, 4), round(phr4_lon, 4)],
            "phr4_dist_to_7th_arc_km": round(d_arc_phr4, 1),
            "phr4_dist_from_phase3_core_3625S_9125E_km": round(d_to_core_km, 1),
            "implied_15day_drift_speed_mps": round(req_drift_mps, 3),
            "objects": [{"id": x[0], "lat": x[1], "lon": x[2], "area_m2": x[3]} for x in pleiades_manmade],
        }
    }


def main():
    t0 = time.time()
    gs = analyze_gridsat()
    gibs = analyze_gibs_modis()
    aoi = analyze_aoi_and_pleiades()
    out = {
        "runtime_sec": round(time.time() - t0, 2),
        "gridsat_b1": gs,
        "gibs_modis_20140308": gibs,
        "aoi_and_pleiades": aoi,
    }
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=2)
    print("Saved", OUT_JSON, "in", out["runtime_sec"], "s")


if __name__ == "__main__":
    main()
