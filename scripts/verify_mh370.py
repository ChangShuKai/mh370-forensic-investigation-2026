import csv
import json
import math
import statistics
from pathlib import Path

# Constants (WGS-84, Speed of Light, Inmarsat Classic Aero IOR frequencies)
C_KM_S = 299792.458
WGS84_A = 6378.137
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)
R_EARTH_MEAN = 6371.0

F_UP = 1646.6525e6    # Hz (AES -> Satellite L-band)
F_DOWN = 3615.1525e6  # Hz (Satellite -> Perth GES C-band)

GES_ECEF = (-2368.8, 4881.1, -3342.0)   # Perth GES (Ashton et al. 2015 Table 2)
KLIA_ECEF = (-1293.0, 6238.3, 303.5)    # KLIA (Ashton et al. 2015 Table 2)
KLIA_LLA = (2.7456, 101.7099, 0.021)

# Ashton et al. (2015) Table 4: Inmarsat-3 F1 (IOR) ECEF position (km) & velocity (km/s)
SAT_TABLE4 = [
    ("16:30:00", 18122.9, 38080.0,  828.5, 0.00216, -0.00107,  0.06390),
    ("16:45:00", 18124.8, 38079.0,  884.2, 0.00212, -0.00114,  0.05980),
    ("16:55:00", 18126.1, 38078.3,  919.2, 0.00209, -0.00118,  0.05693),
    ("17:05:00", 18127.3, 38077.6,  952.5, 0.00206, -0.00120,  0.05395),
    ("18:25:00", 18136.7, 38071.8, 1148.5, 0.00188, -0.00117,  0.02690),
    ("19:40:00", 18145.1, 38067.0, 1206.3, 0.00189, -0.00092, -0.00148),
    ("20:40:00", 18152.1, 38064.0, 1159.7, 0.00200, -0.00077, -0.02422),
    ("21:40:00", 18159.5, 38061.3, 1033.8, 0.00212, -0.00076, -0.04531),
    ("22:40:00", 18167.2, 38058.3,  837.2, 0.00211, -0.00096, -0.06331),
    ("00:10:00", 18177.5, 38051.7,  440.0, 0.00160, -0.00151, -0.08188),
    ("00:20:00", 18178.4, 38050.8,  390.5, 0.00150, -0.00158, -0.08321),
]
# Pre-takeoff points from Ashton Table 2 (16:00 - 16:30)
SAT_PRE = [
    ("16:00:00", 18118.9, 38081.8, 706.7),
    ("16:05:00", 18119.6, 38081.5, 727.9),
    ("16:10:00", 18120.3, 38081.2, 748.7),
    ("16:15:00", 18120.9, 38080.9, 769.2),
    ("16:20:00", 18121.6, 38080.6, 789.4),
    ("16:25:00", 18122.2, 38080.3, 809.1),
    ("16:30:00", 18122.9, 38080.0, 828.5),
]

# Satellite thermal + Perth GES AFC combined offset (Hz) digitized from Ashton et al. (2015) / DSTG
SATAFC_PTS = [
    ("16:00:00", 30.0),
    ("16:30:00", 29.0),
    ("16:42:31", 27.0),
    ("16:55:53", 26.0),
    ("17:07:19", 24.0),
    ("18:25:27", 11.0),
    ("18:39:58", 8.0),
    ("19:41:03", -1.0),
    ("20:41:05", -1.0),
    ("21:41:27", -18.0),
    ("22:41:22", -29.0),
    ("23:14:00", -33.0),
    ("00:11:00", -38.0),
    ("00:19:29", -38.0),
]


def t2s(hms: str) -> float:
    h, m, s = [float(x) for x in hms.split(":")]
    if h < 12:
        h += 24.0
    return h * 3600.0 + m * 60.0 + s


def parse_csv_time(tstr: str) -> float:
    # Format: "7/03/2014 16:41:52.907" or "8/03/2014 00:10:59.928"
    date_part, hms = tstr.strip().split(" ")
    day = int(date_part.split("/")[0])
    h, m, s = [float(x) for x in hms.split(":")]
    if day == 8:
        h += 24.0
    return h * 3600.0 + m * 60.0 + s


def lla_to_ecef(lat: float, lon: float, h_km: float = 0.0):
    la, lo = math.radians(lat), math.radians(lon)
    N = WGS84_A / math.sqrt(1.0 - WGS84_E2 * math.sin(la) ** 2)
    return (
        (N + h_km) * math.cos(la) * math.cos(lo),
        (N + h_km) * math.cos(la) * math.sin(lo),
        (N * (1.0 - WGS84_E2) + h_km) * math.sin(la),
    )


def ecef_to_lla(x: float, y: float, z: float):
    lon = math.degrees(math.atan2(y, x))
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1.0 - WGS84_E2))
    for _ in range(8):
        N = WGS84_A / math.sqrt(1.0 - WGS84_E2 * math.sin(lat) ** 2)
        h = p / math.cos(lat) - N
        lat = math.atan2(z, p * (1.0 - WGS84_E2 * N / (N + h)))
    N = WGS84_A / math.sqrt(1.0 - WGS84_E2 * math.sin(lat) ** 2)
    h = p / math.cos(lat) - N
    return math.degrees(lat), lon, h


def vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vec_norm(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def sat_state_hermite(s: float):
    pts = [(t2s(r[0]), (r[1], r[2], r[3]), (r[4], r[5], r[6])) for r in SAT_TABLE4]
    if s <= pts[0][0]:
        # Extrapolate using SAT_PRE for 16:00-16:30
        pre = [(t2s(r[0]), (r[1], r[2], r[3])) for r in SAT_PRE]
        for i in range(len(pre) - 1):
            t0, p0 = pre[i]
            t1, p1 = pre[i + 1]
            if t0 <= s <= t1:
                u = (s - t0) / (t1 - t0)
                p = tuple(p0[k] + u * (p1[k] - p0[k]) for k in range(3))
                v = tuple((p1[k] - p0[k]) / (t1 - t0) for k in range(3))
                return p, v
        return pts[0][1], pts[0][2]
    if s >= pts[-1][0]:
        return pts[-1][1], pts[-1][2]
    for i in range(len(pts) - 1):
        t0, p0, v0 = pts[i]
        t1, p1, v1 = pts[i + 1]
        if t0 <= s <= t1:
            dt = t1 - t0
            u = (s - t0) / dt
            u2, u3 = u * u, u * u * u
            h00 = 2 * u3 - 3 * u2 + 1
            h10 = u3 - 2 * u2 + u
            h01 = -2 * u3 + 3 * u2
            h11 = u3 - u2
            p = tuple(h00 * p0[k] + h10 * dt * v0[k] + h01 * p1[k] + h11 * dt * v1[k] for k in range(3))
            dh00 = (6 * u2 - 6 * u) / dt
            dh10 = 3 * u2 - 4 * u + 1
            dh01 = (-6 * u2 + 6 * u) / dt
            dh11 = 3 * u2 - 2 * u
            v = tuple(dh00 * p0[k] + dh10 * v0[k] + dh01 * p1[k] + dh11 * v1[k] for k in range(3))
            return p, v


def sat_state_linear(s: float):
    pts = [(t2s(r[0]), (r[1], r[2], r[3]), (r[4], r[5], r[6])) for r in SAT_TABLE4]
    if s <= pts[0][0]:
        return pts[0][1], pts[0][2]
    if s >= pts[-1][0]:
        return pts[-1][1], pts[-1][2]
    for i in range(len(pts) - 1):
        t0, p0, v0 = pts[i]
        t1, p1, v1 = pts[i + 1]
        if t0 <= s <= t1:
            u = (s - t0) / (t1 - t0)
            p = tuple(p0[k] + u * (p1[k] - p0[k]) for k in range(3))
            v = tuple(v0[k] + u * (v1[k] - v0[k]) for k in range(3))
            return p, v


def interp_satafc(s: float) -> float:
    pts = [(t2s(t), hz) for t, hz in SATAFC_PTS]
    if s <= pts[0][0]:
        return pts[0][1]
    if s >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        t0, y0 = pts[i]
        t1, y1 = pts[i + 1]
        if t0 <= s <= t1:
            return y0 + (y1 - y0) * (s - t0) / (t1 - t0)


def gc_dist_km(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2.0 * R_EARTH_MEAN * math.asin(min(1.0, math.sqrt(a)))


def gc_bearing_deg(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(math.radians, (lat1, lon1, lat2, lon2))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def step_pos(lat, lon, trk_deg, gs_kts, dt_s, mode="ctt"):
    d = gs_kts * 1.852 / 3600.0 * dt_s / R_EARTH_MEAN
    la = math.radians(lat)
    lo = math.radians(lon)
    t = math.radians(trk_deg)
    if mode == "ctt":  # loxodrome / constant true track
        la2 = la + d * math.cos(t)
        lo2 = lo + d * math.sin(t) / math.cos(0.5 * (la + la2))
        return math.degrees(la2), math.degrees(lo2), trk_deg
    # great circle
    la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(t))
    lo2 = lo + math.atan2(math.sin(t) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
    back = gc_bearing_deg(math.degrees(la2), math.degrees(lo2), lat, lon)
    return math.degrees(la2), math.degrees(lo2), (back + 180.0) % 360.0


NOMSAT_ECEF = lla_to_ecef(0.0, 64.5, 35786.0)
BTO_BIAS = -495679.0
BFO_BIAS = 150.0


def predict_bto_bfo(lat, lon, gs_kts, trk_deg, s, h_km=10.668, vs_fpm=0.0, use_hermite=True):
    r = lla_to_ecef(lat, lon, h_km)
    ps, vs = sat_state_hermite(s) if use_hermite else sat_state_linear(s)
    la, lo = math.radians(lat), math.radians(lon)
    g = gs_kts * 1.852 / 3600.0
    ve = g * math.sin(math.radians(trk_deg))
    vn = g * math.cos(math.radians(trk_deg))
    vu = vs_fpm * 0.3048 / 60.0 / 1000.0
    e_vec = (-math.sin(lo), math.cos(lo), 0.0)
    n_vec = (-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la))
    u_vec = (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
    va = tuple(ve * e_vec[k] + vn * n_vec[k] + vu * u_vec[k] for k in range(3))

    d_sat = vec_sub(ps, r)
    R_sat = vec_norm(d_sat)
    u = tuple(d_sat[k] / R_sat for k in range(3))
    up = -(F_UP / C_KM_S) * vec_dot(vec_sub(vs, va), u)

    dn = vec_sub(NOMSAT_ECEF, r)
    Rn = vec_norm(dn)
    un = tuple(dn[k] / Rn for k in range(3))
    va_horiz = tuple(ve * e_vec[k] + vn * n_vec[k] for k in range(3))
    comp = -(F_UP / C_KM_S) * vec_dot(va_horiz, un)

    w = vec_sub(GES_ECEF, ps)
    Rw = vec_norm(w)
    wu = tuple(w[k] / Rw for k in range(3))
    down = (F_DOWN / C_KM_S) * vec_dot(vs, wu)

    satafc = interp_satafc(s)
    bfo = up + comp + down + satafc + BFO_BIAS
    bto = 2.0 * (R_sat + Rw) / C_KM_S * 1e6 + BTO_BIAS
    return bto, bfo, R_sat


def solve_arc_lon(s, bto_us, lat, h_km=10.668, lon_min=65.0, lon_max=120.0):
    ps, _ = sat_state_hermite(s)
    R_ges = vec_norm(vec_sub(ps, GES_ECEF))
    R_target = C_KM_S * (bto_us - BTO_BIAS) * 1e-6 / 2.0 - R_ges

    def f(lon):
        return vec_norm(vec_sub(lla_to_ecef(lat, lon, h_km), ps)) - R_target

    f0, f1 = f(lon_min), f(lon_max)
    if f0 * f1 > 0:
        return None
    a, b = lon_min, lon_max
    for _ in range(60):
        m = 0.5 * (a + b)
        if f(a) * f(m) <= 0:
            b = m
        else:
            a = m
    return 0.5 * (a + b)


def distance_to_arc7(lat, lon, h_km=10.668):
    s7 = t2s("00:19:29.416")
    ps, _ = sat_state_hermite(s7)
    R_ges = vec_norm(vec_sub(ps, GES_ECEF))
    R_target = C_KM_S * (18400.0 - BTO_BIAS) * 1e-6 / 2.0 - R_ges
    R_pt = vec_norm(vec_sub(lla_to_ecef(lat, lon, h_km), ps))
    # Approximate radial distance from arc surface projected to ground
    # Exact min surface distance along ellipsoid by scanning lat/lon nearby
    best_d = 1e9
    best_pt = None
    for dlat in [i * 0.05 for i in range(-120, 121)]:
        la = lat + dlat
        if -85 < la < 85:
            # Find both east and west branch if needed; here east of sub-satellite point (lon > 64.5)
            lo_e = solve_arc_lon(s7, 18400.0, la, h_km, 64.5, 130.0)
            if lo_e is not None:
                d = gc_dist_km(lat, lon, la, lo_e)
                if d < best_d:
                    best_d = d
                    best_pt = (la, lo_e)
    return R_pt - R_target, best_d, best_pt


def main():
    base = Path(__file__).resolve().parent.parent / "data" / "external"
    atlas_field = Path(__file__).resolve().parent.parent / "data" / "external" / "viirs"

    print("=== 1. PRE-TAKEOFF INMARSAT CALIBRATION (RAW CSV) ===")
    r1200_biases = []
    t1200_biases = []
    pre_bfos_settled = []
    with open(base / "mh370-pre-take-off.csv", newline="") as f:
        for row in csv.DictReader(f):
            bto = row["Burst Timing Offset (microseconds) BTO"].strip()
            bfo = row["Burst Frequency Offset (Hz) BFO"].strip()
            ch = row["Channel Name"].strip()
            if bto and bfo:
                s = parse_csv_time(row["Time"])
                ps, vs = sat_state_hermite(s)
                path_km = 2.0 * (vec_norm(vec_sub(ps, GES_ECEF)) + vec_norm(vec_sub(ps, KLIA_ECEF)))
                delay_us = path_km / C_KM_S * 1e6
                bias = float(bto) - delay_us
                if "R1200" in ch:
                    r1200_biases.append(bias)
                    if s > t2s("16:00:35"):
                        pre_bfos_settled.append(float(bfo))
                elif "T1200" in ch:
                    t1200_biases.append(bias)
    print(f"R1200 rows: n={len(r1200_biases)}, mean bias={statistics.mean(r1200_biases):.1f} us (std={statistics.stdev(r1200_biases):.1f} us), Ashton=-495679.0 us")
    print(f"T1200 rows: n={len(t1200_biases)}, mean bias={statistics.mean(t1200_biases):.1f} us (offset vs R1200={statistics.mean(r1200_biases)-statistics.mean(t1200_biases):.1f} us)")
    print(f"Pre-takeoff settled R1200 BFOs (>16:00:35): n={len(pre_bfos_settled)}, mean={statistics.mean(pre_bfos_settled):.2f} Hz (min={min(pre_bfos_settled)}, max={max(pre_bfos_settled)})")
    _, bfo_klia, _ = predict_bto_bfo(KLIA_LLA[0], KLIA_LLA[1], 0.0, 0.0, t2s("16:30:00"), h_km=0.021)
    print(f"Predicted BFO at KLIA (16:30:00, stationary, bias=150 Hz): {bfo_klia:.2f} Hz (measured=88 Hz)")

    print("\n=== 2. POST-TAKEOFF RAW INMARSAT LOGS & INTERPOLATION CHECK ===")
    # Check linear vs Hermite satellite interpolation error on 7th arc
    s7 = t2s("00:19:29.416")
    p_herm, _ = sat_state_hermite(s7)
    p_lin, _ = sat_state_linear(s7)
    print(f"Sat pos diff (Hermite vs Linear) at 00:19:29: {vec_norm(vec_sub(p_herm, p_lin)):.3f} km")
    # Compare 7th arc at 34.23S & 37.4S for FL350 (10.668 km), FL380 (11.582 km), Sea Level (0 km)
    for lat_test in [-34.23, -37.4]:
        lo_0 = solve_arc_lon(s7, 18400.0, lat_test, 0.0)
        lo_350 = solve_arc_lon(s7, 18400.0, lat_test, 10.668)
        lo_380 = solve_arc_lon(s7, 18400.0, lat_test, 11.582)
        shift_km = gc_dist_km(lat_test, lo_0, lat_test, lo_380)
        print(f"7th Arc at {abs(lat_test):.2f}S: sea-level lon={lo_0:.4f}E, FL350={lo_350:.4f}E, FL380={lo_380:.4f}E (0m vs FL380 shift={shift_km:.2f} km)")

    # Parse post-takeoff log summary of key pings
    with open(base / "mh370-post_take_off.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    print(f"Total post-takeoff signalling rows: {len(rows)}")

    # Known flight check at 17:07:19 UTC (shortly before IGARI, ~5.27N 102.79E, 468 kts, track 25T, FL350)
    bto_1707, bfo_1707, _ = predict_bto_bfo(5.27, 102.79, 468.0, 25.0, t2s("17:07:19"), 10.668)
    print(f"Known-flight check (17:07:19, 5.27N 102.79E, 468kt, 25T): pred BTO={bto_1707:.0f} us (meas 15660), pred BFO={bfo_1707:.1f} Hz (meas 132)")

    print("\n=== 3. SUOMI NPP VIIRS PIXEL & PARALLAX VERIFICATION (DEC 2026) ===")
    for idx, label in [(0, "CSL (5.369N 94.129E)"), (1, "Second Light (4.735N 94.319E)")]:
        d = json.loads((atlas_field / f"light-{idx}.json").read_text())
        vals = [v for v in d["values"] if v is not None]
        # 31x31 grid, index 15*31 + 15 = 480 is center; exclude central 7x7 (rows 12..18, cols 12..18)
        annulus = []
        for r_i in range(31):
            for c_i in range(31):
                if not (12 <= r_i <= 18 and 12 <= c_i <= 18):
                    v = d["values"][r_i * 31 + c_i]
                    if v is not None:
                        annulus.append(v)
        bg = statistics.median(annulus)
        mad = statistics.median([abs(x - bg) for x in annulus])
        sigma = 1.4826 * mad
        peak = d["peak"]
        excess = peak - bg
        snr = excess / sigma
        print(f"{label} [RP2 gridded]: peak={peak:.4f}, bg={bg:.4f}, noise_sigma={sigma:.4f}, excess={excess:.4f}, SNR={snr:.2f} sigma")

    # 3D Parallax verification for CSL
    # Sea-level CSL: 5.36855N, 94.12915E; Sat zenith = 37.4 deg, Sat azimuth = 98 deg true
    # Ray from ground point toward satellite: elevation = 52.6 deg, azimuth = 98 deg
    # Wait: if satellite is at azimuth 98 deg (East-Southeast) from ground, an aircraft at altitude h
    # along that line-of-sight is displaced TOWARD the satellite (azimuth 98 deg) by h * tan(37.4 deg)!
    csl_lat0, csl_lon0 = 5.36855, 94.12915
    for fl, h_ft in [("FL350", 35000), ("FL380", 38000), ("FL400", 40000)]:
        h_km = h_ft * 0.3048 / 1000.0
        horiz_km = h_km * math.tan(math.radians(37.4))
        # Displace along 98 deg true (toward satellite)
        d_rad = horiz_km / R_EARTH_MEAN
        az = math.radians(98.0)
        la1, lo1 = math.radians(csl_lat0), math.radians(csl_lon0)
        la2 = math.asin(math.sin(la1) * math.cos(d_rad) + math.cos(la1) * math.sin(d_rad) * math.cos(az))
        lo2 = lo1 + math.atan2(math.sin(az) * math.sin(d_rad) * math.cos(la1), math.cos(d_rad) - math.sin(la1) * math.sin(la2))
        print(f"Parallax at {fl} ({h_km:.3f} km): shift={horiz_km:.2f} km -> ({math.degrees(la2):.5f}N, {math.degrees(lo2):.5f}E) [Ulich-Bodin FL380: 5.35385N, 94.21238E]")

    print("\n=== 4. KINEMATICS & FULL 13-POINT INMARSAT FIT (TESTING RADAR FIX & CSL) ===")
    # Compare Iannello Dec 2026 radar fix (6.583N, 96.329E) vs suomi_light_test.py's (6.80N, 96.40E)
    lr_iannello = (6.583, 96.329)
    lr_lara = (6.80, 96.40)
    csl_fl380 = (5.35385, 94.21238)
    dt_lr_csl = (t2s("18:55:37") - t2s("18:22:12")) / 3600.0
    d_ic = gc_dist_km(*lr_iannello, *csl_fl380)
    d_lc = gc_dist_km(*lr_lara, *csl_fl380)
    print(f"18:22:12 -> 18:55:37 ({dt_lr_csl*60:.2f} min):")
    print(f"  From Iannello radar fix (6.583N,96.329E) to CSL: {d_ic:.1f} km ({d_ic/1.852:.1f} NM) -> straight-line {d_ic/1.852/dt_lr_csl:.0f} kt")
    print(f"  From suomi_light_test (6.80N,96.40E) to CSL:   {d_lc:.1f} km ({d_lc/1.852:.1f} NM) -> straight-line {d_lc/1.852/dt_lr_csl:.0f} kt")
    print(f"  Diff between the two 18:22:12 radar points: {gc_dist_km(*lr_iannello, *lr_lara):.1f} km ({gc_dist_km(*lr_iannello, *lr_lara)/1.852:.1f} NM)")

    # Test explicit 2-leg path starting at Iannello's 18:22:12 fix (6.583N, 96.329E):
    # Leg 1: fly NW along N571 / parallel offset (trk1 ~296-305T) at gs1 until t_turn
    # Leg 2: fly southward on constant true track (CTT) or great circle (GC) at gs2
    # Evaluate ALL 13 Inmarsat data points:
    # BTOs: 18:25:27 (12520), 19:41:03 (11500), 20:41:05 (11740), 21:41:27 (12780), 22:41:22 (14540), 00:11:00 (18040), 00:19:29 (18400)
    # BFOs: 18:25:27 (142), 18:39:58 (88), 19:41:03 (111), 20:41:05 (141), 21:41:27 (168), 22:41:22 (204), 23:14:03 (217), 00:11:00 (252)
    SIG_BTO = 43.0
    SIG_BFO = 7.0
    OBS = [
        ("18:25:27", 12520, 142),
        ("18:39:58", None,  88),
        ("19:41:03", 11500, 111),
        ("20:41:05", 11740, 141),
        ("21:41:27", 12780, 168),
        ("22:41:22", 14540, 204),
        ("23:14:03", None,  217),
        ("00:11:00", 18040, 252),
        ("00:19:29", 18400, None),  # 182 Hz excluded due to descent
    ]
    OBS_TIMES = [(t2s(t), bto, bfo, t) for t, bto, bfo in OBS]

    def eval_two_leg(trk1, gs1, t_turn_str, trk2, gs2, mode="ctt", h_km=11.582):
        t_start = t2s("18:22:12")
        t_turn = t2s(t_turn_str)
        t_csl = t2s("18:55:37")
        lat, lon = lr_iannello
        trk = trk1
        # Integrate to checkpoints
        checkpoints = sorted(set([t_turn, t_csl] + [x[0] for x in OBS_TIMES]))
        state = {}
        cur_t = t_start
        for cp in checkpoints:
            while cur_t < cp - 1e-6:
                dt = min(120.0, cp - cur_t)
                if cur_t < t_turn - 1e-6:
                    lat, lon, trk = step_pos(lat, lon, trk1, gs1, dt, "gc")
                else:
                    if abs(cur_t - t_turn) < 1e-6 or trk == trk1:
                        trk = trk2
                    lat, lon, trk = step_pos(lat, lon, trk, gs2, dt, mode)
                cur_t += dt
            state[cp] = (lat, lon, trk if cur_t >= t_turn else trk1)

        chi2 = 0.0
        n_pts = 0
        details = []
        for s, bto_m, bfo_m, tstr in OBS_TIMES:
            la, lo, tr = state[s]
            gs_cur = gs1 if s < t_turn else gs2
            bto_p, bfo_p, _ = predict_bto_bfo(la, lo, gs_cur, tr, s, h_km=h_km)
            if bto_m is not None:
                chi2 += ((bto_p - bto_m) / SIG_BTO) ** 2
                n_pts += 1
            if bfo_m is not None:
                chi2 += ((bfo_p - bfo_m) / SIG_BFO) ** 2
                n_pts += 1
            details.append((tstr, la, lo, tr, bto_m, bto_p, bfo_m, bfo_p))
        csl_la, csl_lo, _ = state[t_csl]
        csl_err_km = gc_dist_km(csl_la, csl_lo, *csl_fl380)
        end_la, end_lo, _ = state[t2s("00:19:29")]
        return chi2, n_pts, csl_err_km, end_la, end_lo, details

    # Grid search around NW offset + Final Major Turn -> South (CTT)
    best_unconstrained = (1e18,)
    best_csl = (1e18,)
    best_csl_15 = (1e18,)
    for trk1 in range(294, 316, 2):
        for gs1 in range(470, 515, 10):
            for t_turn_min in range(34, 48, 2):
                t_turn_str = f"18:{t_turn_min:02d}:00"
                for trk2 in range(174, 194, 1):
                    for gs2 in range(450, 515, 5):
                        chi2, n_pts, csl_err, end_la, end_lo, _ = eval_two_leg(trk1, gs1, t_turn_str, trk2, gs2, "ctt")
                        if chi2 < best_unconstrained[0]:
                            best_unconstrained = (chi2, n_pts, trk1, gs1, t_turn_str, trk2, gs2, csl_err, end_la, end_lo)
                        if csl_err <= 5.0 and chi2 < best_csl[0]:
                            best_csl = (chi2, n_pts, trk1, gs1, t_turn_str, trk2, gs2, csl_err, end_la, end_lo)
                        if csl_err <= 15.0 and chi2 < best_csl_15[0]:
                            best_csl_15 = (chi2, n_pts, trk1, gs1, t_turn_str, trk2, gs2, csl_err, end_la, end_lo)

    print("\nBest 2-leg CTT fit WITHOUT CSL constraint (15 Inmarsat measurements):")
    if len(best_unconstrained) > 1:
        print(f"  chi2={best_unconstrained[0]:.2f} (n={best_unconstrained[1]}), leg1={best_unconstrained[2]}T@{best_unconstrained[3]}kt, turn={best_unconstrained[4]}, leg2={best_unconstrained[5]}T@{best_unconstrained[6]}kt")
        print(f"  -> dist from CSL={best_unconstrained[7]:.1f} km, 7th Arc crossing=({best_unconstrained[8]:.3f}, {best_unconstrained[9]:.3f})")

    chosen_csl = best_csl if len(best_csl) > 1 else best_csl_15
    thresh = "5 km" if len(best_csl) > 1 else "15 km"
    print(f"Best 2-leg CTT fit PASSING WITHIN {thresh} OF CSL (15 Inmarsat measurements):")
    if len(chosen_csl) > 1:
        print(f"  chi2={chosen_csl[0]:.2f} (n={chosen_csl[1]}), leg1={chosen_csl[2]}T@{chosen_csl[3]}kt, turn={chosen_csl[4]}, leg2={chosen_csl[5]}T@{chosen_csl[6]}kt")
        print(f"  -> dist from CSL={chosen_csl[7]:.1f} km, 7th Arc crossing=({chosen_csl[8]:.3f}, {chosen_csl[9]:.3f})")

        # Print per-ping residuals for chosen_csl
        _, _, _, _, _, details_csl = eval_two_leg(chosen_csl[2], chosen_csl[3], chosen_csl[4], chosen_csl[5], chosen_csl[6], "ctt")
        print("  Per-ping residuals for CSL-constrained CTT route:")
        for tstr, la, lo, tr, bm, bp, fm, fp in details_csl:
            bto_s = f"{bp:.0f} (obs {bm}, err {bp-bm:+.0f} us)" if bm is not None else "-"
            bfo_s = f"{fp:.1f} (obs {fm}, err {fp-fm:+.1f} Hz)" if fm is not None else f"{fp:.1f} (obs 182 [descent])"
            print(f"    {tstr} ({la:6.2f}, {lo:6.2f}): BTO {bto_s} | BFO {bfo_s}")
    else:
        print("  No route within 15 km of CSL found in grid.")

    print("\n=== 5. QUANTITATIVE TEST OF ALL COMPETING LOCATIONS VS 7TH ARC & HYDROACOUSTICS ===")
    # CTBTO H01W (Cape Leeuwin): ~34.4S, 115.1E (or H01W array ~34.89S, 114.13E? Let's check exact H01W ~34.89S 114.13E vs HA01 34.4S 115.1E)
    H01W_APPROX = (-34.89, 114.14)  # Cape Leeuwin hydrophone triplet (~100 km SW of Cape Leeuwin)
    candidates = [
        ("UGIB 2020 / OI 2025-26 Center", -34.23, 93.78),
        ("Iannello Unscanned Patch", -34.53, 93.84),
        ("CSIRO 2017 Pleiades Drift", -35.60, 92.80),
        ("Blelly & Marchand (2023)", -35.70, 93.00),
        ("Ulich & Bodin Dec 2026 (CSL)", -37.40, 89.50),
        ("Godfrey WSPR (2023+)", -29.128, 99.934),
        ("Godfrey WSPR (2021)", -33.177, 95.30),
        ("Vincent Lyne PL Hole (~33S, 100.3E)", -33.00, 100.30),
        ("Ed Anderson Java Acoustic", -8.36, 107.92),
        ("Maldives / Chagos Site U01", 1.266, 73.228),
    ]
    for name, la, lo in candidates:
        dr_10, min_d_10, near_pt = distance_to_arc7(la, lo, 10.0)
        _, min_d_0, _ = distance_to_arc7(la, lo, 0.0)
        dist_h01 = gc_dist_km(la, lo, *H01W_APPROX)
        brg_from_h01 = gc_bearing_deg(*H01W_APPROX, la, lo)
        # Water travel time at 1.48 km/s; if impact at 00:19:30, arrival time at H01W:
        t_arr = t2s("00:19:30") + dist_h01 / 1.48
        hh = int(t_arr // 3600) % 24
        mm = int((t_arr % 3600) // 60)
        ss = t_arr % 60
        print(f"{name:34s} ({la:7.3f}, {lo:7.3f}) -> dist to 7th Arc (10km): {min_d_10:7.1f} km | (0km): {min_d_0:7.1f} km | H01W: {dist_h01:6.0f} km @ {brg_from_h01:5.1f}T (arr ~{hh:02d}:{mm:02d}:{ss:02.0f}Z)")

    # Check Northern vs Southern BFO directly at 00:11:00 UTC!
    print("\n=== 6. NORTHERN VS SOUTHERN CORRIDOR BFO CHECK AT 00:11:00 UTC ===")
    s6 = t2s("00:11:00")
    for label, lat_n, trk in [("Northern Corridor (Kazakhstan/NW)", 42.0, 325.0), ("Southern Corridor (34S, 180T)", -33.0, 180.0), ("Southern Corridor (37S, 186T)", -36.0, 186.0)]:
        lo_6 = solve_arc_lon(s6, 18040.0, lat_n, 10.668, 60.0, 110.0)
        if lo_6 is not None:
            _, bfo_6, _ = predict_bto_bfo(lat_n, lo_6, 475.0, trk, s6, 10.668)
            print(f"  {label:38s}: 6th Arc=({lat_n:5.1f}, {lo_6:6.2f}) -> pred BFO={bfo_6:6.1f} Hz vs observed 252 Hz (err={bfo_6-252:+.1f} Hz)")


if __name__ == "__main__":
    main()
