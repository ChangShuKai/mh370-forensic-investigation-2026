# 原始觀測數據清單與大檔重建索引 (`data/MANIFEST.md`)

為確保 GitHub 推送穩定並遵守大檔管理最佳實務，本專案將所有 **第三方完整儲存庫克隆** 以及 **超過 10 MiB 的高頻／高解析原始下載檔** 列入 `.gitignore` 排除（總計排除約 **550+ MB** 原始波形與網格），並於本清單完整記錄每個檔案的精確位元組大小、`SHA-256` 校驗碼與公開原始下載來源；其餘小於 `10 MiB` 的實測觀測檔、派生網格（JSON/CSV/CRINEX/GridSat/MODIS/IMOS）及所有 14 份計算結果 JSON 均已直接納入版本控制，可立即可視化與復現絕大多數分析。

---

## 一、已列入 `.gitignore` 之大於 10 MiB 原始下載檔（含完整 SHA-256 校驗碼）

| 相對路徑 | 檔案大小 (Bytes / MB) | SHA-256 校驗碼 | 公開原始下載來源與查詢範圍 |
| :--- | :---: | :--- | :--- |
| `data/phase4/bathy_core_355_370.tif` | `18,874,931` (18.87 MB) | `9f069665959d251a181cf8fbc78de88d6f051fb6557deb17e89bb485f9f8ebe6` | AusSeabed MH370 150 m Bathymetry WMS/GeoTIFF Export (`https://portal.ga.gov.au/` / `https://www.ausseabed.gov.au/`) |
| `data/phase4/bathy_north_34_355.tif` | `20,972,099` (20.97 MB) | `9b333efa5bffaaa3a1d695d7db7526a954640a57c2f6adbcfdf32cf5d9fcc815` | AusSeabed MH370 150 m Bathymetry WMS/GeoTIFF Export (`https://portal.ga.gov.au/` / `https://www.ausseabed.gov.au/`) |
| `data/phase4/bathy_south_368_385.tif` | `33,555,107` (33.56 MB) | `b6913764ca225dbc84fa09c5ae78e3f2d4a94f6f978036d4ce6fcd4b89127a62` | AusSeabed MH370 150 m Bathymetry WMS/GeoTIFF Export (`https://portal.ga.gov.au/` / `https://www.ausseabed.gov.au/`) |
| `data/phase5/seis/AU_BLDU_--_BHZ_c1.geocsv` | `26,879,950` (26.88 MB) | `569d7fca00c8c93cef2d40edea25d9c48e232d2ff143e6a1ff242adc68d8d70d` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/AU_BLDU_--_BHZ_c2.geocsv` | `26,875,816` (26.88 MB) | `0aa961799b1b2e68867d96de706472a7e8e7b02a11d164696767e19340f1cff6` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/AU_GIRL_--_BHZ_c1.geocsv` | `26,909,289` (26.91 MB) | `4f8875215e401a3206bd33bd0375dbc63a3c4bd5a776e9e5720ffccf0f117903` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/AU_GIRL_--_BHZ_c2.geocsv` | `26,913,563` (26.91 MB) | `a34973bc11ee7bc59e396984eff32fc2504d9b31d6c3d31733f6165752eb5292` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/AU_KMBL_--_BHZ_c1.geocsv` | `4,524,007` (4.52 MB) | `575a951723d38c55044337bea22194f2ee96fa05fd17e4c50679121ba9ae93d5` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/AU_KMBL_--_BHZ_c2.geocsv` | `15,027,331` (15.03 MB) | `df4c1a157ad1a1d9497ad98f9ab2d0e1a69dd5ea6e9f49628d416f2cd3c4bf90` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/G_AIS_00_BHZ_c1.geocsv` | `13,854,524` (13.85 MB) | `2e53f6745281662f07e2b310e554822e3106f5de1ba68a128c34220ab3b73721` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/G_AIS_00_BHZ_c2.geocsv` | `13,860,845` (13.86 MB) | `93b06cf7292c29464871dd2d33b20ca9575a9f3536533a08f6fec9df594cd166` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/G_PAF_00_BHZ_c1.geocsv` | `13,873,843` (13.87 MB) | `e29e9ff523dab477969ac47a64ed6eedbc88246dac6ed236ca8a75cdeff0360c` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/G_PAF_00_BHZ_c2.geocsv` | `13,865,993` (13.87 MB) | `453bebce57e472a1a074f83cd2f6ff9794dcd289a4ab352dff38cb5e4290edb3` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/G_RER_00_LDI_c1.geocsv` | `694,928` (0.69 MB) | `f26f0c762a7ad9e9390d7a99db4559f1775c7b50332a15d5f06e4fbe46d381fa` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/G_RER_00_LDI_c2.geocsv` | `697,541` (0.70 MB) | `0a1b032922b6c84b5aef441b37193e18216ea39ea46ef1a9fe8eb542507aa705` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/II_COCO_10_BHZ_c1.geocsv` | `26,913,251` (26.91 MB) | `82fdde79a37a4ed69d7a18ba2ee42e23780d9991c182f2fc1982ebcca2d0ed42` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/II_COCO_10_BHZ_c2.geocsv` | `26,889,086` (26.89 MB) | `9f605f3855b6e8592e6c191d73537ee8de3b85043cd17c894c248571b74e287f` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/II_DGAR_10_BHZ_c1.geocsv` | `26,800,996` (26.80 MB) | `1fa979bae7168579777318ee5fe7dd33b9d84a37719e0120cc08cdae226a2152` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/II_DGAR_10_BHZ_c2.geocsv` | `26,788,153` (26.79 MB) | `ee2de58c1a4e69d2dcb851609e094321343b2c7db958e4296837fea29fcb42b8` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/IU_NWAO_00_BHZ_c1.geocsv` | `14,817,773` (14.82 MB) | `15cc8512e038e946510163d09cc083adb7853dbe94e5e2ec70ad0a0e694972b5` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/IU_NWAO_00_BHZ_c2.geocsv` | `14,843,469` (14.84 MB) | `af5cd89c2cabdf36d5a7bb0954d4c4926b946083fa5dcfc2d074c9880c328b27` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/IU_NWAO_30_LDO_c1.geocsv` | `718,859` (0.72 MB) | `5e55f71313ada308f0522f08df950f2de8d0c4cda4dba101428f44b733f154a6` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/IU_NWAO_30_LDO_c2.geocsv` | `716,723` (0.72 MB) | `118d069e9680927508792784a170d406fce6608df9c65eeb602ec4e68f21114a` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/MY_IPM_--_BHZ_c1.geocsv` | `13,245,270` (13.25 MB) | `e07d51088f88d3148cab97d54e85eb4b4d47ebe96fe8197f13b99618582a7346` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/MY_KUM_--_BHZ_c1.geocsv` | `13,427,167` (13.43 MB) | `f0918716f2f44de1b4166400cda3db91ed9232508d4974f2627f3d21d7485fe5` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/seis/PS_PSI_--_BHZ_c1.geocsv` | `13,472,991` (13.47 MB) | `abaaea2fbb8cf965280e5286151103604116867d444b1394627d451184b8e760` | IRIS/EarthScope FDSN `dataselect` GeoCSV (`https://service.iris.edu/fdsnws/dataselect/1/query`, `2014-03-07T16:00:00`–`2014-03-08T03:00:00`) |
| `data/phase5/mag/AMS_20140307_2d_1sec.txt` | `12,270,362` (12.27 MB) | `88b36719997014431e5575b14605f2098ea425e5aa07793b61b7c72fcccaf25d` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/CKI_20140307_2d_1sec.txt` | `12,270,362` (12.27 MB) | `9a00f985689db5eea1b329b7017e2f8fdf07259523be1d0d34a6f6ff9667015e` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/GNG_20140307_2d_1sec.txt` | `12,270,362` (12.27 MB) | `5dfb0ab74fd3cb90d8db8a316fec0472a472725432a60819e4ddaf75d20c627a` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/HYB_20140307_2d_1sec.txt` | `12,270,362` (12.27 MB) | `077dfbf370a961f64aa51825dd2baae2c60cbfad219dc61b314f5ad8b7382d96` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/KDU_20140307_2d_1sec.txt` | `12,270,362` (12.27 MB) | `a96214d7a2ccbdec0671b4fc7b0a9f57d083604fece5b9b764ecc2c6ed64f4ab` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/LRM_20140307_2d_1sec.txt` | `12,270,362` (12.27 MB) | `e35629acbf80c1a00659cf14eea1a0cc840c7cb5c3441f7df8f60718092ab247` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/PAF_20140307_2d_1sec.txt` | `12,270,859` (12.27 MB) | `f28d0905c9997fa706b660f65b48b7669e95c1cb28bc35ca6deb57bc843b21a3` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase5/mag/PHU_20140307_2d_1sec.txt` | `12,270,433` (12.27 MB) | `555257985867fba749cf5fe02bba8b033369895e5bae5abe9bd87a64d27d831a` | INTERMAGNET / BGS Edinburgh GIN IAGA-2002 1-second (`https://imag-data.bgs.ac.uk/GIN_V1/GINServices` / `intermagnet.org`, 2014-03-07/08) |
| `data/phase6/ccmp_wind_201403.csv` | `17,483,926` (17.48 MB) | `023eea7fe66defba16b93cf441de3e81fb9b5036a1b83f9d62507341ec960720` | NOAA CoastWatch ERDDAP RSS CCMP V3.1 6-hourly 10 m Wind (`https://coastwatch.pfeg.noaa.gov/erddap/tabledap/` / `erddap.aoml.noaa.gov`, `2014-03-08`–`2014-04-01`) |

**以上排除大檔共計 `35` 個，總體積 `551,660,895` bytes（`551.66 MB`）。**

---

## 二、第三方參考儲存庫（僅擷取必要輸入檔至 `data/external/`）

| 本機忽略目錄 | 上游 GitHub 來源 | 本專案已擷取並納入追蹤之核心輸入檔 (`data/external/`) |
| :--- | :--- | :--- |
| `MH370-wreckage-hunting/` | `https://github.com/larapurrcat/MH370-wreckage-hunting.git` | `mh370-pre-take-off.csv`, `mh370-post_take_off.csv`, `LICENSE-davetaz-mh370-data.txt`, `contract-terms.md`, `layer4/{arc7_points.json, coverage_profile.csv, gaps_in_2014_17_coverage.csv, keypoints.json}` |
| `mh370-atlas/` | `https://github.com/grp06/mh370-atlas.git` | `viirs/light-0.json` .. `viirs/light-5.json`, `viirs/replay.csv` |

---

## 三、已納入 Git 追蹤的核心實測數據目錄總覽

| 目錄 | 內容說明 | 主要公開資料來源 |
| :--- | :--- | :--- |
| `data/external/` | Inmarsat 起降前後 699 筆信令、`VIIRS` 原始 31×31 像素矩陣、ATSB 聲納覆蓋與盲區 CSV | MAS/Inmarsat 公開日誌、EOG Suomi NPP VBD、ATSB/AusSeabed |
| `data/phase2/` | WSPRnet 實測 7,013 筆、IGRA2 9 站探空剖面、IMOS 伯斯/斯科特礁 6 kHz `.DAT` 水聽器、2014 年 7–11 枚 GDP 浮標、IRIS `07–08Z` 初篩波形 | `db1.wspr.live`, NOAA NCEI IGRA2, AODN IMOS, NOAA OSMC ERDDAP, IRIS FDSN |
| `data/phase3_drifters/` | `all_tracks_compact.json`（2000–2025 年 409 枚經過第 7 弧之歷史 NOAA GDP 浮標軌跡） | `https://osmc.noaa.gov/erddap/tabledap/drifter_6hour_qc.csv` |
| `data/phase4/` | AusSeabed 2014–17 5 m 側掃聲納（6,758 多邊形 `sss_coverage.geojson`）、DHJ 101 / GO Phoenix `GeoJSON`、測試測深 `test_bathy.tif` (4.2 MB) | Geoscience Australia / AusSeabed WFS (`services.ga.gov.au`) |
| `data/phase5/gnss/` | IGS 8 站（`BAKO/COCO/DGAR/KARR/NTUS/PERT/XMIS/YAR2`）DOY 066–067 30 秒 Hatanaka CRINEX `.14d.Z` 與精密星曆 `.sp3.Z` | CDDIS / SOPAC Garner & BKG IGS Archive |
| `data/phase5/mag/` | 缺測 1s 站之 `1 min` IAGA-2002 補全檔（`CKI_20140307_2d_1min.txt`, `HYB_20140307_2d_1min.txt`） | INTERMAGNET Edinburgh GIN |
| `data/phase5/sat/` | GridSat-B1 7 筆 `IRWIN 11µm` ASCII 矩陣與 NASA GIBS 250 m Terra/Aqua 拼接影像 | `ncei.noaa.gov/thredds/dodsC/cdr/gridsat/2014`, `gibs.earthdata.nasa.gov` |
| `data/phase6/` | 2014 年 3 月逐日 NRL HYCOM+NCODA 1/12° 表層流場（`hycom_201403.csv`）、JPL OSCAR 15 m 流場（`oscar_201403.*`）、NCEP GDAS 風場 | NOAA ERDDAP (`nrlHycomGLBu008e910D_LonPM180`, `jplOscar_LonPM180`) |

### 重新下載受排除大檔之指令參考
- **IRIS/EarthScope 地震與氣壓 GeoCSV**：執行 `python3 scripts/phase5_seis_infrasound.py` 即可自動向 `service.iris.edu` 重新抓取 `data/phase5/seis/*.geocsv`。
- **NOAA GridSat-B1 / NASA GIBS**：執行 `python3 scripts/phase5_sat_and_aoi.py` 可自動抓取與重建 `data/phase5/sat/`。
- **409 枚 NOAA GDP 歷史浮標**：執行 `python3 scripts/stress_test4_drifters.py` 即可向 NOAA OSMC ERDDAP 重新抓取與快取。
