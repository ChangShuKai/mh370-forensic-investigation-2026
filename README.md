# MH370 失蹤案跨領域科學鑑識與定位驗證專案（2014–2026 六階段實證彙編）

本儲存庫完整收錄對馬來西亞航空 **MH370**（`9M-MRO` / Boeing 777-200ER）失蹤案所執行之 **第一至第六階段獨立原始數據驗證、極限壓力測試、漏檢工程拆解、真實感測器波形檢定與 2014 年 3 月實測海流順向漂流分析** 全部程式碼、實測觀測檔、統計輸出與完整報告。

> **核心研究原則**：不盲信二手媒體報導或既有結論，所有數值與曲線均直接從公開科學資料庫下載原始檔案並以獨立 Python 腳本反覆重算校準。

---

## 最終總結報告（雙版本 PDF ＋ 原始完整版）

- **大眾震撼視覺版（一般讀者首選｜11 頁，含深海藍封面、白話物理比喻與 16 張真實現場／衛星照）**：
  - PDF：[`reports/MH370_Public_Visual_Edition.pdf`](reports/MH370_Public_Visual_Edition.pdf) ｜ Markdown：[`reports/MH370_Public_Visual_Edition.md`](reports/MH370_Public_Visual_Edition.md)
- **工程鑑識完整版（Engineering Edition｜15 頁，完整保留公式推導、卡方/燃油/地形矩陣＋16 張實拍＋13 張圖表）**：
  - PDF：[`reports/MH370_Engineering_Edition.pdf`](reports/MH370_Engineering_Edition.pdf) ｜ Markdown：[`reports/MH370_Engineering_Edition.md`](reports/MH370_Engineering_Edition.md)
- **原始保留總結版（Original Preserved Edition｜13 頁）**：
  - PDF：[`reports/MH370_Final_Investigation_Report.pdf`](reports/MH370_Final_Investigation_Report.pdf) ｜ Markdown：[`reports/MH370_Final_Investigation_Report.md`](reports/MH370_Final_Investigation_Report.md)
- **致 Ocean Infinity 南側搜尋重定優先序提案（雙語正式說帖：英文主本 10 頁 ＋ 繁體中文完整翻譯 9 頁）**：
  - English PDF：[`reports/MH370_Ocean_Infinity_Southern_Search_Proposal_EN.pdf`](reports/MH370_Ocean_Infinity_Southern_Search_Proposal_EN.pdf) ｜ Markdown：[`reports/MH370_Ocean_Infinity_Southern_Search_Proposal_EN.md`](reports/MH370_Ocean_Infinity_Southern_Search_Proposal_EN.md)
  - 中文翻譯 PDF：[`reports/MH370_Ocean_Infinity_Southern_Search_Proposal_ZH.pdf`](reports/MH370_Ocean_Infinity_Southern_Search_Proposal_ZH.pdf) ｜ Markdown：[`reports/MH370_Ocean_Infinity_Southern_Search_Proposal_ZH.md`](reports/MH370_Ocean_Infinity_Southern_Search_Proposal_ZH.md)

---

## 核心結論：`36.0°S–36.5°S` vs `34.2°S–34.5°S`

| 比較維度 | 本研究首選核心：**`36.0°S–36.5°S, 90.8°E–91.5°E`**（劇本 B：人為轉向 → AP 飛至油盡） | 外部團隊北翼：**`34.2°S–34.5°S, 93.5°E–93.9°E`**（劇本 C：UGIB / Ocean Infinity） |
| :--- | :--- | :--- |
| **綜合五維相對勝率** | **`74.1%`**（幾何均分 `0.856`） | `14.3%`（幾何均分 `0.616`） |
| **Inmarsat BTO/BFO** | 無須額外繞飛即達全域極小（`M2 χ² = 6.23–7.04`）；吻合 `00:19:37` `-2 Hz`（`-14,913 fpm` / `-0.68g`）失控俯衝 | 無繞飛等速 `M1 χ² = 105.05–130.71`；必須依賴 `18:22–19:41` 蘇門答臘繞飛方可將 `M2/M3 χ²` 壓低至 `3.76–7.79` |
| **B777 + IGRA2 燃油** | `FL340–FL360` 直飛精準於 `00:16:37–00:19:49 UTC` 雙發熄火 | 直飛 `FL350` 於 `00:19` 短缺 `690–884 kg`（過早熄火）或須剩 `+1,023–2,023 kg`（除非前期低空耗油） |
| **2014-03 實測順向漂流** | `HYCOM+CCMP` 受高壓海脊鞍點滯留，**`21.2%` `<100 km` 命中 `GA Pleiades PHR_1-1`**，並於 `60.9–86.0 km` 觸及 `PHR_4` | 被東側渦旋與風場東推至 `34.11°S, 94.98°E`，對 `PHR_1/PHR_4` `<100 km` 命中率 **`0.0%`** |
| **長期 WIO 漂流 (409 GDP)** | 留尼旺中位 `553d`（`+45d`），校正無曳航傘表層風壓加速（縮短 45–90d）後吻合 `~500–510d` | 留尼旺中位 `506d`（誤差 `-2.0d`），長期曳航浮標基準最精準 |
| **未尋獲與搜尋覆蓋狀態** | ATSB `2014–17` 内含 `U2/U3/U4` 共 **`210.3 km²` 未掃縫隙**，且 **`59.59%` 由 DHJ 101 號冬季強浪掃描**（未經 OI 重掃） | OI `2018`（`±25 NM`）與 `2025–2026`（`7,571 km²`）掃描後仍零收穫，僅剩 `34.53°S, 93.84°E`（`30.5 km²`）或 `±70 NM` 外緣滑翔 |

![2014 年 3 月實測 HYCOM+CCMP 順向漂流與衛星／空中目擊物核對](figures/fig12_phase6_march2014_forward_drift.png)

![階段 6 心理因素、外部團隊對質與三大劇本綜合矩陣](figures/fig13_phase6_scenarios_and_oi_confrontation.png)

---

## 六階段調查架構與分期報告

| 階段 | 調查主題與關鍵驗證目標 | 獨立報告 | 主要腳本 |
| :---: | :--- | :--- | :--- |
| **Phase 1** | Inmarsat 699 筆原始信令艾米特插值重算、AES 水平補償修正、`18:22:12` 雷達投影校正與 2026 Suomi NPP VIIRS 光點實驗 | [`MH370_Forensic_Report.md`](reports/MH370_Forensic_Report.md) | [`verify_mh370.py`](scripts/verify_mh370.py), [`verify_extended.py`](scripts/verify_extended.py), [`verify_posterior.py`](scripts/verify_posterior.py) |
| **Phase 2** | 六大外部觀測網交叉驗偽：NASA MODIS Band 31、WSPRnet 全球實測、IGRA2 探空噴流、IMOS 6 kHz 水聽器、IRIS 地震、7 枚 2014 GDP | [`MH370_Forensic_Report.md`](reports/MH370_Forensic_Report.md) | [`verify_phase2.py`](scripts/verify_phase2.py), [`make_charts.py`](scripts/make_charts.py) |
| **Phase 3** | 極限壓力測試：`M1–M4` 變速/繞飛、B777-200ER/Trent 892 燃油積分、聲納漏檢率 `1.3%–30%` 掃描、409 枚歷史 GDP 浮標 | [`MH370_Forensic_Report_v2_Sensitivity.md`](reports/MH370_Forensic_Report_v2_Sensitivity.md) | [`igra_wind.py`](scripts/igra_wind.py), [`stress_test1_maneuver.py`](scripts/stress_test1_maneuver.py), [`stress_test2_fuel.py`](scripts/stress_test2_fuel.py), [`stress_test2b_inmarsat_fuel.py`](scripts/stress_test2b_inmarsat_fuel.py), [`stress_test3_sonar.py`](scripts/stress_test3_sonar.py), [`stress_test4_drifters.py`](scripts/stress_test4_drifters.py) |
| **Phase 4** | 未尋獲工程拆解：AusSeabed 150 m 測深斜率、5 m SSS 6,758 多邊形、DHJ `ProSAS-60` 冬季覆蓋與 `U1–U6` / `S1–S9` 優先重掃清單 | [`MH370_Forensic_Report_v3_NonDetection.md`](reports/MH370_Forensic_Report_v3_NonDetection.md) | [`phase4_analysis.py`](scripts/phase4_analysis.py), [`make_phase4_charts.py`](scripts/make_phase4_charts.py) |
| **Phase 5** | 實測原始波形與衛星矩陣：INTERMAGNET 1 Hz 地磁、IGS 30s GNSS-TEC、IRIS 20/40 Hz 地震與氣壓、GridSat-B1、MODIS 250 m、ATSB 661 AOI 與 Pleiades `Origin=5` | [`MH370_Forensic_Report_v4_RawSensors.md`](reports/MH370_Forensic_Report_v4_RawSensors.md) | [`phase5_mag_and_gnss.py`](scripts/phase5_mag_and_gnss.py), [`phase5_seis_infrasound.py`](scripts/phase5_seis_infrasound.py), [`phase5_sat_and_aoi.py`](scripts/phase5_sat_and_aoi.py), [`make_phase5_charts.py`](scripts/make_phase5_charts.py) |
| **Phase 6** | 飛行員心理/航電時序鑑識、外部團隊（OI/UGIB/CSIRO/Blelly）對質、`2014-03` HYCOM+OSCAR+CCMP 順向漂流總決戰 | [`MH370_Forensic_Report_v5_Synthesis.md`](reports/MH370_Forensic_Report_v5_Synthesis.md) | [`phase6_forward_drift_and_synthesis.py`](scripts/phase6_forward_drift_and_synthesis.py), [`make_phase6_charts.py`](scripts/make_phase6_charts.py) |

---

## 專案目錄結構

```text
.
├── README.md                  # 專案首頁索引與核心結論
├── .gitignore                 # 排除大於 10 MiB 之原始波形/測深網格與第三方克隆倉
├── reports/                   # Phase 1–6 各階段獨立報告 + 原始/工程版/大眾視覺版整合報告 (.md / .pdf)
├── figures/                   # 全系列 13 張定量分析圖表 (fig1 ~ fig13) + photos/ (16 張真實現場與衛星攝影)
├── scripts/                   # 全 20 支分析/繪圖腳本 + PDF 編譯腳本 (render_report_pdf.py)
├── results/                   # 全 14 份計算結果 JSON 輸出
└── data/
    ├── MANIFEST.md            # 所有原始觀測網址、大檔 (>10 MiB) SHA-256 校驗碼與重下載指引
    ├── external/              # Inmarsat 699 筆日誌、VIIRS 像素矩陣、ATSB 聲納覆蓋 CSV
    ├── phase2/                # WSPR、IGRA2 探空、IMOS 水聽器 .DAT、2014 GDP 浮標
    ├── phase3_drifters/       # 409 枚歷史 NOAA GDP 浮標日軌跡 (all_tracks_compact.json)
    ├── phase4/                # AusSeabed 5 m SSS / DHJ / GoP GeoJSON（GeoTIFF 大檔見 MANIFEST）
    ├── phase5/                # IGS CRINEX .14d.Z、GridSat-B1、MODIS（GeoCSV 與 1s 地磁見 MANIFEST）
    └── phase6/                # 2014-03 HYCOM + OSCAR 海流網格（CCMP 17 MB 風場見 MANIFEST）
```

---

## 如何重現實驗與繪圖

所有核心腳本僅需 **Python 3.10+ 標準函式庫**（`phase4_analysis.py` 與 `phase5_sat_and_aoi.py` 需 `Pillow`；圖表 PNG 渲染需 `google-chrome` 無頭模式）：

```bash
# 1. Phase 1-2：驗證 Inmarsat 15 點殘差、VIIRS 光點與 6 大外部觀測網
python3 scripts/verify_mh370.py
python3 scripts/verify_posterior.py
python3 scripts/verify_phase2.py

# 2. Phase 3：執行變速航跡、Trent 892 燃油極限與聯合貝氏後驗敏感度測試
python3 scripts/stress_test1_maneuver.py
python3 scripts/stress_test2_fuel.py
python3 scripts/stress_test2b_inmarsat_fuel.py
python3 scripts/stress_test3_sonar.py

# 3. Phase 6：執行 2014 年 3 月實測 HYCOM+OSCAR 海流漂流與多劇本對質（需補下載 data/phase6/ccmp_wind_201403.csv，見 data/MANIFEST.md）
python3 scripts/phase6_forward_drift_and_synthesis.py
python3 scripts/make_phase6_charts.py

# 4. 從 Markdown 同步編譯全系列 PDF（原始/工程版/大眾視覺版 + Ocean Infinity 英文/中文提案）
python3 scripts/render_report_pdf.py orig eng pub oi_en oi_zh
```

> **大型原始檔說明**：`data/phase4/bathy_*.tif`、`data/phase5/seis/*.geocsv`、`data/phase5/mag/*_1sec.txt` 與 `data/phase6/ccmp_wind_201403.csv` 因單檔或合計體積較大（共 `551.66 MB`）已於 `.gitignore` 排除，完整檔案大小、SHA-256 校驗碼與公開下載來源請見 [`data/MANIFEST.md`](data/MANIFEST.md)。
