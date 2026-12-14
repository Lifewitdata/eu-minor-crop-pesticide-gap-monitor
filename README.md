<p align="center">
  <img src="figures/readme_hero.png" alt="EU Minor Crop Acreage and Pesticide Gap Monitor" width="100%">
</p>

<h1 align="center">🌱 EU Minor Crop Acreage and Pesticide Gap Monitor</h1>

<p align="center">
  <b>Real EUROSTAT crop and pesticide data, connected into one clean, auditable monitor</b><br>
  Built around the Minor Uses Coordination Facility (MUCF) problem
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/R-ggplot2-276DC3?style=for-the-badge&logo=r&logoColor=white" alt="R ggplot2">
  <img src="https://img.shields.io/badge/SQL-DuckDB-0ea5e9?style=for-the-badge" alt="SQL DuckDB">
  <img src="https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/Excel-openpyxl-217346?style=for-the-badge" alt="Excel">
  <img src="https://img.shields.io/badge/EUROSTAT-Real%20data-14532d?style=for-the-badge" alt="EUROSTAT real data">
  <img src="https://img.shields.io/badge/Notebook-85%20cells-22c55e?style=for-the-badge" alt="85-cell notebook">
  <img src="https://img.shields.io/badge/Tests-12%20passed-16a34a?style=for-the-badge" alt="12 tests passed">
</p>

<p align="center">
  <a href="#-key-findings">Key findings</a> ·
  <a href="#-charts">Charts</a> ·
  <a href="#-data-sources">Data sources</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-how-to-run">How to run</a> ·
  <a href="#-honest-limits">Honest limits</a>
</p>

---

## 📌 At a glance

| 🌍 Countries | 🌾 Crops | 🧾 Crop rows | 📅 Years | 🧪 Pesticide records | ✅ Tests |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **27 EU** | **50** (38 minor, 12 major) | **19,981** | **2010-2024** | **873** country-crop-years | **12 passed** |

- **13,968** crop rows report area above zero.
- Pesticide panel: **3,413** country-group rows collapsing to **873**
  country-crop-years, **592** of them usable for a stable kg-per-hectare
  figure (crop area at least 1,000 ha).
- No synthetic data anywhere. Public EUROSTAT data only.

---

## 🎯 The problem

Minor crops are grown on small areas, but they matter: vegetables, fruit,
hops, herbs and other specialty crops support growers, diets and rural
incomes. Their data is scattered across European Member States with
different crop names and units, and pesticide-use reporting is sparse.

That creates three questions a stakeholder cannot answer from raw tables:

1. 📉 **Where is minor-crop acreage going?**
2. 🧪 **Where is pesticide intensity high while acreage is small?** That is
   exactly where a minor-use gap hurts most.
3. 🔍 **Where is the data too weak to trust?**

This project connects EUROSTAT crop production and pesticide use into one
monitor that answers all three, with quality flags instead of hidden gaps.

---

## 🔑 Key findings

| Finding | Number |
|---|---|
| 🔴 Minor crop area, 2010 → 2023 | **4.56 → 4.26 million ha (-6.6%)** |
| 🟢 Major crop area, 2010 → 2023 | **64.08 → 67.01 million ha (+4.6%)** |
| 🧪 Median pesticide intensity, minor crops | **3.21 kg/ha** (n = 316) |
| 🧪 Median pesticide intensity, major crops | **1.70 kg/ha** (n = 276) |
| 📊 Statistical test | Mann-Whitney U = 55,348, **p = 7.8e-09** |
| 🔍 Mean data coverage, 2010 → 2023 | **61.7% → 72.4%** of countries per crop |

> **Endpoint is not the same as trend.** The minor-crop linear trend itself
> is not significant (slope +0.002 M ha/year, p = 0.86) because the fall is
> concentrated in 2022-2023. This project reports endpoint and trend
> separately, instead of selling a cleaner story than the data supports.

### 🧪 Pesticide intensity: minor vs major

```text
Minor crops  ████████████████████  3.21 kg/ha   (n = 316)
Major crops  ███████████           1.70 kg/ha   (n = 276)
```

Highest median intensity by crop (at least 5 observations):
**pears 19.51 kg/ha, peppers 17.81, grapes 15.76, apples 13.00,
cherries 12.03, hops 11.12**.
Lowest: **barley 0.54, wheat 0.68, grain maize 0.95**.

### 📍 Concentration is a gap risk

When one country holds most of a crop, one national problem becomes an
EU problem. Top-country share of EU area in 2023:

| Crop | Top country | Share of EU area |
|---|---|---:|
| 🌰 Hazelnuts | Italy | **70.1%** |
| 🍓 Raspberries | Poland | **67.7%** |
| 🍺 Hops | Germany | **67.0%** |
| 🍚 Rice | Italy | **60.2%** |

### 🧩 Two modelling checks, reported honestly

- **Clustering (K-Means, k = 4, 42 crops with complete features)** finds a
  small high-intensity fruit cluster — peppers, pears, cherries, apples,
  grapes — separate from large low-intensity field crops and mid-size
  vegetables.
- **Forecast honesty check:** for total minor-crop area, a naive last-value
  forecast (MAE **0.121 M ha** on 2020-2023) beats a linear trend
  (MAE **0.207 M ha**). The notebook publishes the baseline next to the
  model instead of hiding it.

---

## 📊 Charts

### Minor area ends lower, major area ends higher

<img src="figures/acreage_trend.png" alt="Minor vs major crop area trend" width="100%">

*Takeaway: minor crops lost 6.6% of reported area from 2010 to 2023 while
major crops gained 4.6% — but the minor fall is concentrated in 2022-2023,
so the linear trend is not significant (p = 0.86).*

### Which minor crops are shrinking, which are growing?

<img src="figures/decline_growth.png" alt="Steepest declines and fastest growth" width="100%">

*Takeaway: tobacco (-65.9%), peaches (-29.5%), oranges (-28.8%) and rice
(-26.3%) lead the declines; broad and field beans (+43.7%) and garlic
(+43.4%) lead growth. EU total, 2010 area above 20,000 ha; olives and
mushrooms are excluded as reporting breaks.*

Full clean lists, 2010-2023 — declines: tobacco -65.9%, peaches -29.5%,
oranges -28.8%, rice -26.3%, cucumbers -24.6%, cabbages -23.7%,
strawberries -22.2%, pears -21.5%. Growth: broad and field beans +43.7%,
garlic +43.4%, hazelnuts +35.9%, kiwis +31.2%, courgettes +26.6%,
asparagus +21.2%.

### Pesticide intensity is highest on fruit and hops

<img src="figures/pesticide_intensity_by_crop.png" alt="Pesticide intensity by crop" width="100%">

*Takeaway: the top of the chart is dominated by minor fruit crops and
hops. Intensity is a median over reported observations only — empty means
not reported, never zero.*

### Coverage improves, gaps remain

<img src="figures/data_coverage.png" alt="Data coverage trend" width="100%">

*Takeaway: mean coverage rose from 61.7% (2010) to 72.4% (2023), but more
than a quarter of country-crop combinations still do not report area.
67 year-on-year area jumps above 50% were flagged; olives (roughly
doubling 2012-2015) and mushrooms (sharp drop after 2010) show reporting
breaks and are excluded from trend headlines.*

---

## 🗄️ Data sources

Real public EUROSTAT data only, accessed **2026-12-14** via the Eurostat
dissemination API (`ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/`).

| Dataset | What it is | Dimensions used |
|---|---|---|
| 🌾 `apro_cpsh1` | Crop production in EU standard humidity | crops × strucpro (area thousand ha, production thousand t, yield t/ha) × geo × time |
| 🧪 `aei_pestuse` | Pesticide use in agriculture (aei_pes family; the bare code `aei_pes` returns 404) | crops × pesticid (top groups F, H, I, M, PGR, ZR) × unit (KG, HA) × geo × time |

`download_data.py` refreshes everything and writes
`data/processed/download_log.json` with the exact request URLs. Processed
CSVs are cached in `data/processed/`, so the notebook and dashboard run
offline after download.

<details>
<summary><b>Crop selection notes (from live verification)</b></summary>

50 non-overlapping crops — vegetables, fruit, nuts, citrus, hops, tobacco,
aromatic/medicinal/culinary plants, mushrooms, pulses and rice as
minor-crop candidates, plus wheat, barley, grain maize, potatoes, sugar
beet, rape, sunflower, grapes, apples, olives, almonds and field peas as
comparators.

Two live-data notes: lentils (`P9100`) and chickpeas (`P9200`) return no
values in `apro_cpsh1`, so `P9000` (other dry pulses including lentils and
chickpeas) is used; the onions aggregate `V4200` returns no values, so
`V4210` (onions) is used.

</details>

---

## 🏷️ Minor / major rule

MUCF minor status is set nationally and can differ by country. For an
EU-level monitor this project uses one transparent proxy:

> [!IMPORTANT]
> **Minor** if EU27 mean area 2019-2023 is below **500,000 ha**
> (`apro_cpsh1`), otherwise **major**.
> Result: **38 minor crops, 12 major crops.**

`data/processed/crop_mapping.csv` holds the area behind every decision.

**Sensitivity check:** at a 200,000 ha threshold, 6 crops change status —
tomatoes, aromatic/medicinal/culinary plants, oranges, rice, broad and
field beans, and apples (482,804 ha, minor under the main rule). Almonds
(755,578 ha) and field peas (809,430 ha) classify as major under the rule
even though they feel like specialty crops. The rule is reported, not bent.

---

## 🔄 How it works

```mermaid
flowchart LR
    A["🌐 EUROSTAT API<br/>apro_cpsh1 + aei_pestuse"] --> B["🧹 Harmonise<br/>crop mapping, units,<br/>quality flags"]
    B --> C["✅ Quality checks<br/>coverage, jumps,<br/>reporting breaks"]
    C --> D["📓 Notebook<br/>85 cells, statistics,<br/>clustering, forecast"]
    C --> E["🗄️ SQL DuckDB<br/>trend and intensity views"]
    C --> F["📗 Excel workbook<br/>stakeholder sheets"]
    C --> G["📊 Streamlit dashboard<br/>country / crop / year filters"]
    C --> H["📈 R ggplot2<br/>chart reproduction"]
    style A fill:#14532d,color:#ffffff
    style B fill:#22c55e,color:#ffffff
    style C fill:#f59e0b,color:#ffffff
    style D fill:#0ea5e9,color:#ffffff
    style E fill:#0ea5e9,color:#ffffff
    style F fill:#217346,color:#ffffff
    style G fill:#ef4444,color:#ffffff
    style H fill:#276DC3,color:#ffffff
```

<details>
<summary><b>Methods in detail</b></summary>

Python downloads and harmonises both datasets (JSON-stat parsing, unit
conversion, crop mapping, quality flags). Intensity is total kg active
substance summed over the six top pesticide groups, divided by crop area;
treated hectares are never summed across groups because the same hectare
can receive several groups. Implied yield (production / area) is computed
only where area is at least 1,000 ha, and intensity is suppressed below
100 ha, because area rounding to thousand hectares makes ratios unstable
for tiny plantings.

Analysis: coverage and anomaly checks, CAGR and linear-trend tests
(SciPy), Mann-Whitney and Spearman tests, K-Means clustering
(scikit-learn), and a baseline-compared forecast. R reproduces the key
charts in ggplot2 (packages needed: `dplyr`, `ggplot2`, `readr`, `scales`,
`tidyr`). DuckDB SQL views cover acreage trend, yield trend, intensity and
coverage. Excel outputs are built from the same CSVs.

</details>

---

## ▶️ How to run

**VS Code on Windows:**

```powershell
# 1. Unzip the project and open the folder in VS Code (File > Open Folder)
# 2. Open a terminal (Terminal > New Terminal), then:
py -3.12 -m venv venv312
venv312\Scripts\activate
pip install -r requirements.txt
```

3. Select the `venv312` interpreter in VS Code
   (Ctrl+Shift+P > "Python: Select Interpreter").
4. Open `eu_minor_crop_pesticide_gap_monitor.ipynb` and **Run All**.
   It reads the cached CSVs, so it works offline.
5. Dashboard:

```powershell
python -m streamlit run streamlit_app.py
```

6. Rebuild Excel / DuckDB / figures: `python build_outputs.py`
7. Refresh from Eurostat (needs internet): `python download_data.py`,
   then `python build_outputs.py` again.
8. Tests: `python -m pytest tests -q` (12 tests: data quality, mapping
   coverage, metric recomputation).
9. R charts: open `analysis.R` in RStudio, install `dplyr`, `ggplot2`,
   `readr`, `scales`, `tidyr`, then Source the file. Charts land in
   `figures/` with the `r_` prefix.
10. SQL: open `data/processed/eu_minor_crops.duckdb` with DuckDB and run
    `sql/queries.sql`.

<details>
<summary><b>Repository structure</b></summary>

```text
eu-minor-crop-pesticide-gap-monitor/
  eu_minor_crop_pesticide_gap_monitor.ipynb   85-cell executed notebook
  download_data.py        Eurostat download + harmonisation
  build_outputs.py        Excel, DuckDB, figures
  streamlit_app.py        dashboard (filters, acreage/yield/intensity/coverage)
  analysis.R              RStudio-style ggplot2 reproduction
  sql/queries.sql         DuckDB views and queries
  reports/
    analytical_note.md    stakeholder position note
    analytical_note.pdf   same note as PDF
    EU_Minor_Crop_Pesticide_Gap_Monitor.xlsx
  data/processed/         cached CSVs, DuckDB, download log
  figures/                hero banner + report charts (PNG)
  tests/test_data_quality.py
  requirements.txt
```

</details>

---

## ⚠️ Honest limits

> [!WARNING]
> This project demonstrates the MUCF workflow on public data. It does not
> replace MUCF's own sources.

- **Public EUROSTAT data only.** No EUMUDA records and no national
  minor-use gap inventories were accessed.
- **Minor/major status is an EU-level area proxy**, not MUCF's national
  classification.
- **Pesticide reporting is sparse and staggered:** countries report in
  different years, so there is no single EU pesticide year. All intensity
  figures are medians over reported country-crop-years with observation
  counts shown, never EU averages for one year.
- **Area rounding** (thousand ha) creates 0.0 values for tiny plantings;
  ratios are suppressed below stated area thresholds.
- **Olives and mushrooms contain reporting breaks;** flagged, not
  headlined.
- **No causal claims.** Intensity, yield and area associations reflect pest
  pressure, crop biology, prices and reporting practice together.

---

<p align="center">
  <b>Isfaque Ansari</b> · Data Analyst<br>
  <a href="https://github.com/Lifewitdata">GitHub: Lifewitdata</a> ·
  <a href="https://www.linkedin.com/in/isfaque-ansari-">LinkedIn: isfaque-ansari-</a>
</p>

<p align="center">
  <i>Data: EUROSTAT apro_cpsh1 and aei_pestuse, accessed 2026-12-14. Every number above is computed from the cached CSVs in this repository.</i>
</p>
