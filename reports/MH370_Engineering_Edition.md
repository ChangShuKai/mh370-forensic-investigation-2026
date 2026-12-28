# 馬來西亞航空 MH370 失蹤案跨領域科學鑑識工程報告（Engineering Edition｜含實拍現場與感測器圖輯）

> [!IMPORTANT]
> **工程版最終收斂判決（Phases 1–6 物理、海洋動力與搜尋工程全系統整合）**
>
> - **首選最可能殘骸區（劇本 B：人為刻意轉向後高空減壓交由自動駕駛巡航至雙發熄火，綜合五維勝率 `74.1%`）**：**`36.0°S–36.5°S, 90.8°E–91.5°E`**（弧心參考點 `36.25°S, 91.18°E`；延伸優先重掃帶 `35.8°S–36.7°S, 90.6°E–92.0°E`）。
> - **次要條件北翼區（劇本 C：UGIB / Ocean Infinity 2025–2027 作業焦點，綜合勝率 `14.3%`）**：**`34.2°S–34.5°S, 93.5°E–93.9°E`**（高度依賴 `18:22–19:41` 蘇門答臘低空盤旋消耗 ~800–1,500 kg 燃油，且經 OI `2018` 與 `2025–2026-01` 完成 `7,571 km²` 仍無所獲）。
> - **本工程版特色**：完整保留六階段數學推導、卡方殘差、Trent 892 燃油積分、150 m $\cos\phi$ 地形斜率遮蔽函數、`U1–U6`／`S1–S9` 重掃座標表、原始波形 SNR，並全面嵌入 **16 幀實地拍攝與衛星真實影像**（`9M-MRO` 實機、B777 襟副翼 `657BB`、ATSB *Dong Hai Jiu 101* / *Fugro Discovery* / *EdgeTech DT-1* / *Bluefin-21* / `ProSAS-60` 實測聲納與 3D 地形、NASA MODIS / Suomi NPP、NOAA GDP 浮標）與 **13 張定量分析圖表**。

---

## 目錄

- [一、涉案航機與跨階段工程收斂總覽](#一涉案航機與跨階段工程收斂總覽)
- [二、Phase 1：Inmarsat 衛星信令精算修正與 Suomi NPP VIIRS 光點實驗](#二phase-1inmarsat-衛星信令精算修正與-suomi-npp-viirs-光點實驗)
- [三、Phase 2：六大外部公開觀測網實測交叉驗偽](#三phase-2六大外部公開觀測網實測交叉驗偽)
- [四、Phase 3：四大極限壓力測試與主峰北移收斂（37.48°S → 36.0°S–36.5°S）](#四phase-3四大極限壓力測試與主峰北移收斂3748s--360s365s)
- [五、Phase 4：未尋獲工程拆解（聲納陰影、6.11 GJ 碎裂、SE 零覆蓋與 DHJ 101 LPD）](#五phase-4未尋獲工程拆解聲納陰影611-gj-碎裂se-零覆蓋與-dhj-101-lpd)
- [六、Phase 5：2014-03-07/08 真實感測器原始波形與衛星矩陣清查](#六phase-52014-03-0708-真實感測器原始波形與衛星矩陣清查)
- [七、Phase 6：航電心理時序、外部團隊對質與 2014-03 HYCOM 順向漂流總決戰](#七phase-6航電心理時序外部團隊對質與-2014-03-hycom-順向漂流總決戰)
- [八、終極工程優先序與高投報率驗證建議](#八終極工程優先序與高投報率驗證建議)
- [附錄：實拍照片授權來源清單與程式／數據索引](#附錄實拍照片授權來源清單與程式數據索引)

---

## 一、涉案航機與跨階段工程收斂總覽

![涉案航機 9M-MRO（馬來西亞航空 Boeing 777-2H6ER）起飛前真實攝影紀錄](../figures/photos/01_9M_MRO_aircraft.jpg)

![2014 年 4 月 1 日集結於伯斯機場執行南印度洋搜尋之美國海軍 P-8A Poseidon 與澳洲皇家空軍 E-7A Wedgetail](../figures/photos/02_P8A_E7A_Perth_2014.jpg)

本專案對波音 `777-2H6ER`（註冊編號 `9M-MRO`，配備兩具 Rolls-Royce `Trent 892` 渦扇引擎）進行六階段獨立原始數據檢定，嚴格隔離未經證實之媒體推論：

| 階段 | 獨立輸入觀測網與原始檔規模 | 收斂位置與後驗變化 | 核心工程／物理修正 |
| :---: | :--- | :--- | :--- |
| **Phase 1** | Inmarsat 699 筆信令、Suomi NPP VIIRS `31×31` 矩陣與 182 晚重播 | `37.48°S, 90.12°E` (`47.01%`) | 修正 AES 僅水平地速補償（`17.51–17.52 Hz / 1,000 fpm`）、`18:22:12` 雷達投影（校正 `25.4 km`）及 `00:19:37` `-14,913 fpm`（`-0.68g`）失控急墜。 |
| **Phase 2** | MODIS Band 31、WSPRnet 13,406 筆、IGRA2 9 站、IMOS 6 kHz `.DAT`、IRIS、7 枚 GDP | 維持 `37.48°S`（確認 `CTT` 模式） | 證偽 WSPR（500 km 內 0 條鏈路、費涅爾比值 `5.99×10⁻⁶`）；實測 `84.9 kt` 西風噴流淘汰 `CTH/CMT/CMH`；揭露伯斯水聽器 `00:40–00:50Z` 休眠空白。 |
| **Phase 3** | `M1–M4` 變速模型、B777 燃油積分、聲納漏檢掃描（1.3%–30%）、409 枚 GDP | **北移至 `36.0°S–36.5°S`** (`38.6%–58.3%`) | `M2` 抹平 `34.5°S` 卡方差距（`105.05→7.79`），但直飛燃油剩 `+1,023 kg`；聲納漏檢 `≥8.5%` 淘汰 `37.48°S`；風壓校正後 GDP 吻合 `36.5°S`。 |
| **Phase 4** | AusSeabed 150 m GeoTIFF、5 m SSS（6,758 多邊形）、DHJ/GoP `GeoJSON` | 鎖定 **`U1–U6` 與 `S1–S9`** 靶區 | 揭示主峰 `59.59%` 由 DHJ `ProSAS-60` 冬季掃描（LPD 佔未尋獲主因 `37.2%`），且東南緣 `+38.8 至 +46.2 km` 呈 `0.0%` 零覆蓋帶。 |
| **Phase 5** | INTERMAGNET 1 Hz、IGS 30s CRINEX、IRIS 20/40 Hz、GridSat-B1、MODIS 250 m | `0` 反證 + `PHR_4` 空間閉合 | 實證所有表觀 `>3σ`（至 `194.8σ`）為 Pi2 脈動、赤道 EPB、M5.3 地震與階躍重啟；確認 `579` 個三類聲納點座標未公開。 |
| **Phase 6** | MSIR 2018 航電/FS9、外部團隊（OI/UGIB/CSIRO/Blelly）、2014-03 HYCOM+CCMP | **定錨 `36.0°S–36.5°S`（劇本 B `74.1%`）** | 實測 2014-03 流場使 `36.25°S` 漂流雲 `21.2% <100 km` 命中 `GA Pleiades PHR_1` 並觸及 `PHR_4`，而 `34.35°S` 東偏 `95°E` 完全錯失。 |

---

## 二、Phase 1：Inmarsat 衛星信令精算修正與 Suomi NPP VIIRS 光點實驗

### 2.1 三次艾米特軌道插值與三大基準模型糾正
直接解算 [`mh370-pre-take-off.csv`](../data/external/mh370-pre-take-off.csv)（$n=54$，KLIA 停機坪 R1200 平均 BTO 偏差 `-495,677.9 µs`, $\sigma=30.0\text{ }\mu\text{s}$，與 Ashton et al. 2015 僅差 `1.1 µs`）與 [`mh370-post_take_off.csv`](../data/external/mh370-post_take_off.csv)（699 筆信令），並實作三次艾米特（Cubic Hermite）衛星位置／速度插值（[`verify_mh370.py`](../scripts/verify_mh370.py)）：
1. **糾正 AES 垂直速度預補償**：B777 AES 僅以水平地速分量進行都卜勒預補償（`va_horiz`），不補償垂直分量 $v_z$，導致第 7 弧線上垂直速率對 BFO 的靈敏度達 **`17.51–17.52 Hz / 1,000 fpm`**（已知 `16:30Z` 地面預測 `84.64 Hz` vs 實測 `88 Hz`，`17:07:19Z` 預測 `130.7 Hz` vs 實測 `132 Hz`）。
2. **糾正 `18:22:12 UTC` 軍方雷達最後點**：修正至 Iannello N571 投影 `(6.583°N, 96.329°E)`，改正舊公開腳本 `(6.80°N, 96.40°E)` 的 **`25.4 km`（13.7 NM）** 偏移。
3. **補齊全 15 點觀測與高度幾何差**：納入 `18:25:27`、`18:39:58`、`23:14:03` 觀測值；計入 `0 m` 與 `FL380` 高度差異在第 7 弧線產生 **`13.29–15.50 km`** 徑向偏移。

### 2.2 Suomi NPP VIIRS 光點（CSL）與 `00:19 UTC` 螺旋俯衝物理

![NASA Suomi NPP 衛星實機與 VIIRS 可見光紅外輻射儀觀測載台](../figures/photos/12_Suomi_NPP_Satellite.jpg)

![VIIRS DNB 原始像素與 00:19 UTC 垂直急墜反演](../figures/fig3_viirs_and_descent_physics.png)

* **VIIRS CSL（`18:55:37Z`, `5.36855°N, 94.12915°E`）定量檢定**：由 [`light-0.json`](../data/external/viirs/light-0.json) 測得峰值 `0.9336`、背景 `0.2356`（$\sigma=0.0583$, SNR `11.98σ`）；按天頂角 `37.4°`、方位 `98°` 修正 `FL380` 視差移位 `8.86 km` 至 `(5.35746°N, 94.20836°E)`。雖 `300°T@490kt → 18:38 → 186°T@480kt` 兩段 `CTT` 可得 `χ²=14.52`，但 EOG `VBD v23` 將其標為 **`QF 3 "blurry"`（銳利度 `0.30 < 0.40`）**，同夜 300 km 內有 **15 個**同級光點且 182 晚重播晴夜偽陽性率達 **`19/112 = 17.0%`**，無法作為唯一航跡證據。
* **終端急墜動力學**：`00:19:29.416 UTC`（`182 Hz`）對應下降率 **`-4,402 fpm`（`-22.36 m/s`）**；8 秒後 `00:19:37.443 UTC`（`-2 Hz`）加速至 **`-14,913 fpm`（`-75.76 m/s`）**，平均向下加速度 **`-6.65 m/s²`（`~0.68 g`）**，直接證實無控螺旋俯衝。

![第 7 弧線 Inmarsat 殘差剖面與 Phase 1-2 基準貝氏後驗](../figures/fig1_inmarsat_posterior_7th_arc.png)

---

## 三、Phase 2：六大外部公開觀測網實測交叉驗偽

| 觀測網（2014-03-07/08 UTC） | 實測檔案與空間／物理尺度檢定 | 定量驗證結果與結論 |
| :--- | :--- | :--- |
| **NASA GIBS 1 km MODIS Band 31** | 解碼 PNG 磚與 0.6 K 刻度 XML | `19:10Z` CSL 現場亮溫 **`297.3–297.9 K`**、Second Light `295.4–296.0 K`，確認當時海面晴空無雲。 |
| **全球 WSPR (`db1.wspr.live`) + GFZ Kp** | 14 MHz 費涅爾區 `5.01×10⁷ m²` vs B777 `300 m²`（`5.99×10⁻⁶`）；`Kp=0.33–0.67` | [`wspr_io_20140307_08.tsv`](../data/phase2/wspr_io_20140307_08.tsv)（7,013 筆）＋ `00:00–00:40Z` 全球 6,393 筆：**Godfrey `29.13°S, 99.93°E` 500 km 內鏈路為 `0` 條**，徹底證偽。 |
| **NOAA IGRA2 高空探空** | 實測 `200 hPa`：科科斯 `19 kt` → 伯斯 **`83 kt`** → 阿爾巴尼 **`84.9 kt`** | 4 種自動駕駛模式中**僅 `CTT` 等真航跡（`χ²=30.77`）與噴流剖面相容**，排除 `CTH (130.4)`、`CMT (199.4)`、`CMH (828.2)`。 |
| **澳洲 IMOS 水聽器 (`6,000 Hz`)** | 解碼伯斯峽谷 `PAPCA/3376` 與斯科特礁 `PAKIM/3250` 共 6 份 `.DAT` | 伯斯站採每 15 分錄 5 分間歇排程，**`00:40–00:50Z` 與 `01:10–01:20Z` 為休眠空白**（恰好掩蓋第 7 弧理論 SOFAR 到達窗）。 |
| **IRIS 初篩地震 (`>2 Hz`)** | 檢驗 `MY.KUM`、`II.COCO`、`AU.XMIS`、`G.PAF` | `MY.KUM` 以 `16.3x` 捕捉蘇門答臘 $M_w 2.7$（證明靈敏度），`00:15–01:05Z` 無遠距強 T 相。 |
| **NOAA GDP 浮標（2014 年 7 枚）** | 15 m 曳航浮標實測軌跡 | 6 枚滯留 `83°E–106°E` 海盆渦旋，僅 `300234060756420` 經 `33.75°S` 西行抵 `65.5°E`。 |

![第二階段四大外部觀測網交叉檢核結果](../figures/fig4_phase2_multisensor_audit.png)

![MH370 第 7 弧線、聲納盲區與 2014 年實體漂流浮標地圖](../figures/fig2_corridor_map_and_gaps.png)

---

## 四、Phase 3：四大極限壓力測試與主峰北移收斂（`37.48°S` → `36.0°S–36.5°S`）

### 4.1 變速軌跡（`M1–M4`）與 B777-200ER / Trent 892 燃油積分
透過 [`stress_test1_maneuver.py`](../scripts/stress_test1_maneuver.py)、[`stress_test2_fuel.py`](../scripts/stress_test2_fuel.py) 與 [`stress_test2b_inmarsat_fuel.py`](../scripts/stress_test2b_inmarsat_fuel.py) 實測：

| 目標緯度帶 | M1 基準 $\chi^2$ | M2（IGRA2 風場＋前期機動）$\chi^2$ / BIC | M3（中段單次階躍）$\chi^2$ | `Direct` 直飛於 `00:19:29` 剩油／熄火 UTC | 物理判定 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`34.234°S` (UGIB)** | `130.71` | **`7.02`** / `23.27` | `4.26` | 需 `18:32–19:41` 直線均速 `232.8 kt`（含 25–29 分盤旋）；`M2 FL350` 缺油 **`-690 kg`**（`00:11:54` 熄火） | 仰賴前段低空繞飛與 `+2σ`/關引氣。 |
| **`34.5°S` (UGIB/OI)** | `105.05` | **`7.79`** / `24.04` | **`3.76`** | 直飛 `FL340` 剩 **`+1,023 kg`**（`00:31:00` 熄火）；`M2 FL350` 缺油 **`-884 kg`** | 同上（`L_fuel Direct=0.0006` vs `Any=0.4535`）。 |
| **`36.0°S`** | `21.70` | **`6.33`** | — | 精準 **`00:19:49`（`+32 kg`）**，$L_{\text{fuel}}=0.8058$ | **無須繞飛即吻合熄火窗**。 |
| **`36.5°S`** | `14.38` | **`7.04`** / `23.29` | **`3.47`** | 精準 **`00:16:37`（`-270 kg`）**，$L_{\text{fuel}}=0.9675$ | **Inmarsat `M3` 最低殘差＋高燃油吻合**。 |
| **`37.0°S`** | `15.02` | `7.70` / `23.95` | `3.57` | **`00:17:39`（`-172 kg`）**，$L_{\text{fuel}}=0.9984$（最高） | 直飛物理極佳，但已掃覆蓋率極高。 |
| **`37.5°S`** | `17.24` | `7.72` / `23.96` | `3.71` | **`00:18:45`（`-69 kg`）**，$L_{\text{fuel}}=0.9333$ | 原基準峰受低漏檢假設過度放大。 |

![Phase 3 壓力測試一與二：變速軌跡卡方收斂與燃油極限](../figures/fig5_maneuver_chi2_and_fuel.png)

### 4.2 聲納地形漏檢率敏感度與 409 枚 NOAA GDP 漂流實證

![NOAA 全球表面漂流浮標（GDP）與水下 15 米曳航傘（Drogue）實體構造攝影](../figures/photos/11_NOAA_GDP_Drifter_Buoys.jpg)

![Boeing 777 右翼襟副翼（Part No. 657 BB）於空中實機位置攝影（留尼旺尋獲同型構件）](../figures/photos/15_B777_Flaperon_657BB.jpg)

* **聲納漏檢率臨界反轉（[`stress_test3_sonar.py`](../scripts/stress_test3_sonar.py)）**：僅調整 2014–17 年已掃區漏檢率 $p_{\text{miss}}$，在 **`p_miss ≈ 8.5%`** 時純物理極值 `37.0°S` 即反超 `37.5°S`；整合 4 項測試＋斜率漏檢＋**OI 2018–26 覆蓋修正**（`Regime 2C`, $p_{\text{miss}}=15\%$）後，後驗主峰北移 `140–170 km` 鎖定 **`36.0°S`（`22.18%`）＋`36.5°S`（`16.38%`）＝ `38.56%`（含 `35.5°S` 共 `46.41%`；無繞飛 `Regime 2A` 達 `58.33%`）**，舊主峰 `37.5°S` 降至 `7.35%–9.09%`。
* **409 枚歷史 NOAA GDP 浮標統計（[`stress_test4_drifters.py`](../scripts/stress_test4_drifters.py)）**：以留尼旺 `508d`、莫三比克 `690d`、馬達加斯加 `821d`、坦尚尼亞 `835d` 為實測基準：`34.5°S` 留尼旺中位 **`506.0d`（`-2.0d`）**、莫三比克 `735.0d`（`+45.0d`）；`36.5°S` 為 `553.0d`（`+45.0d`）與 `863.0d`（`+173.0d`）——但對照上方實拍圖（GDP 浮標配有 **15 m 水下曳航傘**，而真實 B777 襟副翼 `657BB` 漂浮於極淺表層），計入無曳航傘受東南信風加速 `5%–12%`（45–90 天）後，**`36.5°S` 抵達時程完全吻合留尼旺與莫三比克發現窗**，而 `37.5°S`（`607d / 963d`）仍顯著偏慢。

![Phase 3 壓力測試三：聲納漏檢率掃描與聯合後驗主峰北移](../figures/fig6_sonar_miss_rate_and_shift.png)

![Phase 3 壓力測試四：409 枚歷史 NOAA GDP 浮標抵達西印度洋實證統計](../figures/fig7_expanded_gdp_drifters.png)

---

## 五、Phase 4：未尋獲工程拆解（聲納陰影、6.11 GJ 碎裂、SE 零覆蓋與 DHJ 101 LPD）

### 5.1 深海搜尋現場實拍證據與四大物理／作業失敗機制

![ATSB 搜尋船 Fugro Discovery 甲板上準備佈放之 EdgeTech DT-1「龍太子號（Dragon Prince）」深拖側掃聲納拖曳體](../figures/photos/04_EdgeTech_DT1_Dragon_Prince.jpg)

![Fugro Discovery 聲納控制室內部實景：工程師即時監看 EdgeTech 瀑布圖並人工調控拖曳體離底高度以閃避海底斷崖](../figures/photos/13_Fugro_Control_Shack.jpg)

![中國救撈「東海救 101 號」於新加坡動員安裝 ProSAS-60 合成孔徑聲納絞車系統實拍](../figures/photos/05_DongHaiJiu101_ProSAS.jpg)

![2016 年「東海救 101 號」於西澳弗里曼特爾港整補出航執行南印度洋 MH370 聲納掃描實拍](../figures/photos/06_DongHaiJiu101_Fremantle.jpg)

![Fugro Discovery 於南半球冬季南印度洋咆哮西風帶遭遇巨浪沖刷甲板之真實作業海況（ATSB 官方攝影）](../figures/photos/07_Fugro_Discovery_Rough_Seas.jpg)

![ATSB 實測 3D 海底地形測深視窗：顯示搜索帶內崎嶇海脊與斷崖峽谷實景](../figures/photos/08_ATSB_3D_Bathymetry.jpg)

![ATSB 2015 年 12 月尋獲之 19 世紀鐵殼沉船 Category 1 高解析側掃聲納影像（對比大型完整船體清晰陰影）](../figures/photos/14_ATSB_Shipwreck_Dec2015.jpg)

![Phoenix/ATSB ProSAS-60 合成孔徑聲納「Category 3 異常接觸點」實測影像（碎片狀岩塊與背景雜訊極難區分）](../figures/photos/09_ProSAS_Cat3_Contact.jpg)

![Fugro Contact FE0116 30 m 低空複掃實測聲納圖：顯示天底（Nadir）盲區與斜坡散落接觸點辨識難度](../figures/photos/10_Sonar_Resurvey_FE0116.jpg)

對 AusSeabed 150 m 測深網格（$\cos\phi$ 校正於 36.5°S 實距 `120.6 m`）與 `5 m` SSS 6,758 多邊形執行逐像素分析（[`phase4_analysis.py`](../scripts/phase4_analysis.py)）：
1. **聲納幾何陰影與超陡斷崖（`3.81%` 加權漏檢）**：在 $\theta_{\perp} > \arctan(H/y)$（DT-1 拖高 $H \approx 100\text{ m}$、斜距半寬 $750\text{ m}$）幾何條件下，背向拖魚 $>8^\circ\text{–}10^\circ$ 斷崖即生成 100% 聲學陰影。新核心帶 `35.8°S–36.7°S` 已掃 `16,649.0 km²` 內實測 **`1,524.7 km²`（`9.16%`）斜率 `>10°`** 與 **`594.3 km²`（`3.57%`）斜率 `>15°`**（8 鄰域極值達 `7.39%`），最大局部坡度達 `45.4°–49.0°`；迎向岩壁另產生強散射疊掩飽和（Layover）。
2. **`6.11 GJ` 極速碎裂與 `661 → 82` 人工濾除（`4.80%`）**：以落地質量 `167,500 kg`、入海速度 `270 m/s` 計，撞擊動能達 **`6.11 GJ`（1.46 噸 TNT 當量，AF447 的 `7.17 倍`）**。兩具引擎核心（`3.5×5.0 m`）於 5 m 馬賽克僅占 `1–2` 像素且沉降 `4,000 m` 擴散 `150–1,100 m`、貫入軟泥 `0.5–2.5 m`。ATSB 共標記 `661` 個異常目標（AOI），僅對 `82` 個（`12.4%`）進行 AUV／光學複查，餘 **`579` 個（`87.6%`）** 在電腦端被判為石塊或雜訊濾除（如上方 `Category 3` 實測聲納圖）。
3. **±25 NM 西北偏移與東南 `0.0%` 零覆蓋帶（無滑翔 `0.29%`／微滑翔 `13.02%`）**：主峰 `36.0°S–36.5°S` 在 `±18 NM` 內覆蓋率 `99.98%`，但在 `+36.2 km` 驟降至 `57.1%`，**於 `+38.8 至 +46.2 km` 東南帶完全歸零（`0.0%`）**，形成 `855.0 km²`（全核心帶 `1,539.8 km²`）未掃帶。
4. **東海救 101 號（DHJ `ProSAS-60`）冬浪作業降級（`5.28%`）**：主峰 `36.0°S–36.5°S` 高達 **`59.59%` 面積由 DHJ 101 號掃描**（新核心 `55.81%`、南翼 `49.89%`），其在 2016 年冬季惡劣海況被迫線上收纜 `600 m` 易致 SAS 散焦；對照 GA 2022 複查同款 `ProSAS-60` 單一區塊即揪出 **`72.79 km²` 瑕疵（含 `48.91 km²` LPD 與 `11` 個漏報接觸點）**，且 OI `2018` 與 `2025–26` 從未重掃 `35.8°S–38.0°S`。

* **兩組終局情境因果佔比**：無滑翔失控直墜（綜合漏檢 **`13.5%`**）依序為 **LPD / DHJ 作業降級 (`37.2%`) > 撞擊碎裂濾除 (`33.8%`) > 陡坡陰影 (`26.9%`) > 跨弧逃逸 (`2.1%`)**；含短暫滑翔（綜合 **`24.6%`**）則為 **SE 零覆蓋帶逃逸 (`48.4%`) > LPD (`19.6%`) > 碎裂濾除 (`17.8%`) > 陡坡陰影 (`14.2%`)**。

![Phase 4 海床斜率、聲納覆蓋與 DHJ 空間診斷](../figures/fig8_bathy_slope_and_sss_coverage.png)

![Phase 4 跨弧覆蓋缺口、因果佔比與優先重掃矩陣](../figures/fig9_nondetection_mechanisms_and_targets.png)

### 5.2 具體優先補掃／重掃座標清單（[`phase4_results.json`](../results/phase4_results.json)）

| 類別／代號 | 緯度區間 | 經度區間 | 距第 7 弧 | 未掃面積 / DHJ 佔比 | 最大坡度 / 估計漏檢 | 工程優先理由 |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **U1 (未掃)** | `35.9°S–36.0°S` | `92.2°E–92.3°E` | `+37.5 km` | `63.6 km²` (`62.5%`) | `30.9°` | 36.0°S 主峰東南零覆蓋帶首端（綜合分 `0.617`） |
| **U2 (未掃)** | `35.7°S–35.8°S` | `92.5°E–92.6°E` | `+39.0 km` | **`81.3 km²`** (`80.6%`) | `24.8°` | 主峰北緣大型 SE 缺口（`0.613`） |
| **U3 (未掃)** | `36.2°S–36.3°S` | `91.8°E–91.9°E` | `+38.9 km` | **`78.7 km²`** (`79.1%`) | `32.3°` | **正對主峰中心 `36.25°S`** 之 SE 零覆蓋帶（`0.604`） |
| **U4 (未掃)** | `36.1°S–36.2°S` | `91.9°E–92.0°E` | `+36.4 km` | **`50.3 km²`** (`50.3%`) | `16.2°` | 與 U2/U3 連成 **`210.3 km²`** SE 未掃走廊 |
| **Gap #3 / #8** | `36.67°S` / `36.46°S` | `91.57°E` / `91.94°E` | `+57.6 / +61.8 km` | `140.7` / `23.2 km²` | `2.0°` / **`20.6°`** | 官方既有大型平行與陡坡縫隙 |
| **S1 (重掃)** | `35.7°S–35.8°S` | `92.2°E–92.3°E` | `+21.1 km` | DHJ `79.5%` | **`45.4°`** / **`13.4%`** | 全走廊可疑漏檢總分第 1（`1.122`） |
| **S5 (重掃)** | `35.6°S–35.7°S` | `92.2°E–92.3°E` | `+12.9 km` | DHJ `100.0%` | **`43.9°`** / **`16.0%`** | 近三成陡坡 (`>10°`) 且全為 DHJ 掃描 |
| **S6 (重掃)** | `36.2°S–36.3°S` | `91.5°E–91.6°E` | `+21.5 km` | DHJ `100.0%` | `36.9°` / `10.9%` | 正處 `36.0°–36.5°S` 主峰心臟帶 |
| **S2/S4/S9** | `36.8°S–37.8°S` | `88.7°E–90.3°E` | `-13.3 至 -1.1 km` | DHJ `100.0%` | 最高 **`49.0°`** / `12.2–16.7%` | 南翼正壓第 7 弧之超陡玄武岩斷崖帶 |

![澳洲海軍 Ocean Shield 號海上吊放 Bluefin-21 自主水下載具（AUV）執行 MH370 深海復掃任務實拍](../figures/photos/03_Ocean_Shield_Bluefin21_AUV.jpg)

---

## 六、Phase 5：2014-03-07/08 真實感測器原始波形與衛星矩陣清查

![2014 年 3 月 8 日 NASA MODIS Aqua 250 m 真彩色衛星實拍馬航第 7 弧線核心海域（34.875°S–39.375°S, 87.75°E–94.5°E）](../figures/photos/16_NASA_MODIS_Aqua_20140308.png)

解碼 INTERMAGNET 8 站（[`phase5_mag_and_gnss.py`](../scripts/phase5_mag_and_gnss.py)）、IGS 8 站 30s CRINEX、IRIS 12 軌 `20/40 Hz` GeoCSV（[`phase5_seis_infrasound.py`](../scripts/phase5_seis_infrasound.py)）及 GridSat-B1 / MODIS 48 圖磚 / Pleiades 1A（[`phase5_sat_and_aoi.py`](../scripts/phase5_sat_and_aoi.py)）：

| 觀測網 / 測站 | 實測背景 $\sigma$ | 目標窗極值與 SNR | 物理敏感度極限與跨站驗偽結論 |
| :--- | :--- | :--- | :--- |
| **INTERMAGNET `AMS` (`1 Hz`)** | `0.1605 nT` | 撞擊窗 `0.2955 nT` (`1.84σ`) | 純平靜；Biot-Savart $B(r)=\frac{\mu_0}{4\pi}\frac{2M}{r^3}$ 於 `1,215 km` 僅 `1.09×10⁻¹¹ nT`（低 10 數量級）。 |
| **INTERMAGNET `LRM/KDU/PHU`** | `0.078–0.112 nT` | `4.83–4.93σ` @ `00:20:05–10Z` | **跨洲 6,554 km 零延遲同步**：屬全球 Pi2/Pc3 磁層微脈動。 |
| **IGS GNSS-TEC (`YAR2/PERT/NTUS/BAKO/DGAR`)** | `0.0079–0.0316 TECU` | 西澳 `3.79–6.25σ` @ `00:17Z`<br>低緯 `29.0–72.7σ` | 西澳屬 08:17 AWST 日出梯度；低緯跨 `3,000 km` 屬赤道電離層氣泡（EPB）；`6.11 GJ` 上行耦合僅 `~10⁸ J`（距 `10¹²–10¹³ J` 門檻差 4–6 數量級）。 |
| **IRIS `G.AIS` + `AU.KMBL` + `IU.NWAO.LDO`** | `1.395e-6 m/s` / `8.291 Pa` | `AIS`: `3.22–3.76σ`; `KMBL`: `194.83σ`; `NWAO.LDO`: `10.24–19.23σ` | 同管線以 **`127.32σ`** 捕獲 16:14Z 蘇門答臘 $M_{wb} 5.3$ 地震；`KMBL` 實為 `00:01:00.59Z` 斷檔重啟階躍；`NWAO.LDO` 為日出對流風壓；CTBTO `I04/I06/I07AU` 回傳 **`HTTP 204`** 未開放。 |
| **GridSat-B1 `11µm` & MODIS `250 m`** | `0.60 K` / 灰階 `58–70` | 核心 00Z `280.65–282.01 K` (0% `<230K`) | 上圖 MODIS 實拍證實核心帶遭 Terra **`77.8%`** / Aqua **`58.5%`** 層積雲遮蔽（晴空僅 `8.1%–24.7%`），無熱斑或油膜視窗。 |
| **ATSB `661` AOI & `GA 2017/13` Pleiades** | `579` 未複查座標未公開 | `PHR_4` 9 件 `Origin=5` (`34.49°S, 91.33°E`) | `PHR_4` 恰位於 `36.25°S, 91.25°E` 北偏東 `196.3 km`（15 天平均 `0.151 m/s`）。 |

![Phase 5 實測原始波形一：INTERMAGNET 地磁與 IGS GNSS-TEC](../figures/fig10_phase5_mag_and_gnss_waveforms.png)

![Phase 5 實測原始波形二：IRIS 微震、GridSat 紅外與 MODIS/PLEIADES](../figures/fig11_phase5_seis_sat_and_pleiades.png)

---

## 七、Phase 6：航電心理時序、外部團隊對質與 2014-03 HYCOM 順向漂流總決戰

1. **心理與航電時序一致性**：MSIR 2018 證實機長醫療／財務無異狀，但 `MK25` 硬碟還原 **`2014-02-02` `FS9` 南印度洋航線**（載油吻合 MH150）；實測 `17:19–17:21` IGARI FIR 交接切斷應答機／ACARS、繞飛檳城後於 **`18:22:12` 脫離軍用雷達 3 分鐘（`18:25:27`）主動復電 SDU 匯流排**，支持「人為刻意轉向＋高空減壓制服全機後轉 AP 消逝（劇本 B）」；反而最後 `00:19:37` `-2 Hz` 急墜與 ATSB 襟翼收起互咬壓痕同時否定了「全程手飛受控迫降（Marchand & Blelly）」。
2. **2014 年 3 月實測 `HYCOM + OSCAR + CCMP V3.1` 順向漂流（[`phase6_forward_drift_and_synthesis.py`](../scripts/phase6_forward_drift_and_synthesis.py)）**：
   - 經 9 枚 2014 年 3 月實時 GDP 浮標 23 天檢驗，中位誤差 `145.7–171.0 km`。
   - **關鍵海洋動力分化**：`36.25°S, 91.18°E` 處於反氣旋海脊鞍點（HYCOM `u=-0.007, v=-0.019 m/s`），漂流雲在 `03-23` 滯留於 `36.04°S, 91.42°E` 並向北扇形擴散，**以 `28.0 km`（`21.2%` `<100 km`）包覆 `GA Pleiades PHR_1-1`**、並以 `60.9–86.0 km` 觸及 `PHR_4`（9 件人造物）與 `77.3 km` 觸及 `PHR_3`；反之 **`34.35°S`（UGIB/OI）被東向牽引至 `34.11°S, 94.98°E`**，距 Pleiades 拉遠至 `367–458 km`（**`0.0%` `<100 km`**）；而所有 `44°S` 早期衛星發現（DigitalGlobe / 高分一號 / 法國 MRSA）在三月南風下皆偏離 `620–1,254 km`（`0%` 命中），徹底證偽。

![2014 年 3 月實測 HYCOM+CCMP 順向漂流場與衛星空中目擊物核對](../figures/fig12_phase6_march2014_forward_drift.png)

![階段 6 心理因素、外部團隊路線對質與三大劇本綜合判決矩陣](../figures/fig13_phase6_scenarios_and_oi_confrontation.png)

| 比較劇本 | 主力落點 | 1. Inmarsat | 2. IGRA2 燃油 | 3. 心理航電 | 4. 漂流閉合 | 5. 未搜獲合理性 | 幾何均分 / **勝率** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **劇本 A：全員失能幽靈機** | `36.0–36.5°S` | `0.90` | `0.88` | `0.15` | `0.84` | `0.72` | `0.591` (**`11.6%`**) |
| **劇本 B：人為轉向後交 AP** | **`36.0–36.5°S`** | **`0.92`** | **`0.90`** | **`0.88`** | **`0.84`** | **`0.75`** | **`0.856` (`74.1%`)** |
| **劇本 C：全程人工／滑翔** | `34.2–34.5°S` | `0.74` | `0.42` | `0.78` | `0.76` | `0.48` | `0.616` (**`14.3%`**) |

---

## 八、終極工程優先序與高投報率驗證建議

1. **優先驗證首選：`36.0°S–36.5°S, 90.8°E–91.5°E`（延伸 `35.8°S–36.7°S`）**：無須任何事後低空繞飛或極限滑翔假設即可同時滿足五維證據。當務之急為 **(a)** 調閱 ATSB `35.7°S–36.6°S` 既有原始聲納瀑布圖（含 `579` 個未複查三類點與 `DHJ-101` 低品質測線 `S1/S3/S5/S6`）進行現代 AI 目標偵測重判；**(b)** 派遣 AUV 以 `30–40 m` 低空雙向交叉測線補掃 `U1–U6`（核心 **`U2/U3/U4 = 210.3 km²`**）與 **`Gap #3/#8`**。
2. **自然排除對照組**：Ocean Infinity *Armada 86-05* 自 `2026-12-06` 重啟掃描合約剩餘 **`7,428.54 km²`**（期限 `2027-06-30`），將自然替北翼 `33°–36°S`（含 Iannello `34.53°S, 93.84°E`）完成最終覆蓋裁決。

---

## 附錄：實拍照片授權來源清單與程式／數據索引

| 圖檔名稱 (`figures/photos/`) | 實拍內容說明 | 原始出處與作者 | 授權條款 |
| :--- | :--- | :--- | :--- |
| `01_9M_MRO_aircraft.jpg` | 涉案航機 `9M-MRO`（B777-2H6ER）實機照 | Wikimedia Commons / Kentaro Iemoto | `CC BY-SA 2.0` |
| `02_P8A_E7A_Perth_2014.jpg` | 2014-04-01 伯斯機場 P-8A 與 RAAF E-7A | U.S. Navy / MCC Keith DeVinney | `Public domain` |
| `03_Ocean_Shield_Bluefin21_AUV.jpg` | *Ocean Shield* 海上吊放 `Bluefin-21` AUV | U.S. Navy | `Public domain` |
| `04_EdgeTech_DT1_Dragon_Prince.jpg` | *Fugro Discovery* 甲板 `EdgeTech DT-1` 深拖魚 | ATSB / ABIS Chris Beerens, RAN | `CC BY 4.0` |
| `05_DongHaiJiu101_ProSAS.jpg` | 東海救 101 號新加坡安裝 `ProSAS` 聲納絞車 | ATSB / Evan Tanner | `CC BY 4.0` |
| `06_DongHaiJiu101_Fremantle.jpg` | 2016 年東海救 101 號出航弗里曼特爾港 | Wikimedia Commons / Bahnfrend | `CC BY-SA 4.0` |
| `07_Fugro_Discovery_Rough_Seas.jpg` | *Fugro Discovery* 南印度洋冬季強浪實景 | ATSB / ABIS Chris Beerens, RAN | `CC BY 4.0` |
| `08_ATSB_3D_Bathymetry.jpg` | ATSB 搜尋帶實測 3D 海床地形側視視窗 | ATSB / ABIS Chris Beerens, RAN | `CC BY 4.0` |
| `09_ProSAS_Cat3_Contact.jpg` | `ProSAS-60` 合成孔徑聲納 `Category 3` 接觸點 | ATSB / Phoenix International | `CC BY 4.0` |
| `10_Sonar_Resurvey_FE0116.jpg` | Fugro `FE0116` `30 m` 高度復掃與天底盲區 | ATSB / Fugro | `CC BY 4.0` |
| `11_NOAA_GDP_Drifter_Buoys.jpg` | NOAA GDP 表面浮標與 15 m 水下曳航傘 | NOAA AOML | `Public domain` |
| `12_Suomi_NPP_Satellite.jpg` | Suomi NPP 氣象輻射衛星與 VIIRS 載台 | NASA SVS / Ryan Zuber | `Public domain` |
| `13_Fugro_Control_Shack.jpg` | *Fugro Discovery* 聲納控制室與瀑布圖監控 | ATSB / ABIS Chris Beerens, RAN | `CC BY 4.0` |
| `14_ATSB_Shipwreck_Dec2015.jpg` | 2015-12 尋獲之 `Category 1` 沉船高解析聲納 | Australian Transport Safety Bureau | `CC BY 4.0` |
| `15_B777_Flaperon_657BB.jpg` | 波音 777 右翼襟副翼（Part `657 BB`）位置實拍 | Wikimedia Commons / Bruce C. Cooper | `Public domain` |
| `16_NASA_MODIS_Aqua_20140308.png` | 2014-03-08 第 7 弧線 `250 m` MODIS 真彩色實拍 | NASA EOSDIS GIBS (本案拼接) | `Public domain` |

- **全套腳本與原始數據索引**：所有計算腳本位於 [`scripts/`](../scripts/)，輸出 JSON 位於 [`results/`](../results/)，完整下載 URL 與 SHA-256 校驗索引見 [`data/MANIFEST.md`](../data/MANIFEST.md)。
