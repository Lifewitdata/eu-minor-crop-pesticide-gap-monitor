"""Build stakeholder outputs from the cached EUROSTAT CSVs.

Run after download_data.py:  python build_outputs.py
Creates:
  - reports/EU_Minor_Crop_Pesticide_Gap_Monitor.xlsx  (Excel workbook)
  - data/processed/eu_minor_crops.duckdb              (SQL layer)
  - figures/*.png                                     (report charts)
"""
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Patch
import pandas as pd
from openpyxl import load_workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
FIG = ROOT / "figures"
REP = ROOT / "reports"
FIG.mkdir(exist_ok=True)
REP.mkdir(exist_ok=True)

panel = pd.read_csv(DATA / "crop_panel.csv")
intensity = pd.read_csv(DATA / "pesticide_intensity.csv")
pesticide = pd.read_csv(DATA / "pesticide_panel.csv")
mapping = pd.read_csv(DATA / "crop_mapping.csv")
coverage = pd.read_csv(DATA / "data_coverage.csv")



def build_duckdb():
    db_path = DATA / "eu_minor_crops.duckdb"
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    for name, df in [("crop_panel", panel), ("pesticide_panel", pesticide),
                     ("pesticide_intensity", intensity),
                     ("crop_mapping", mapping), ("data_coverage", coverage)]:
        con.register("tmp_df", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    sql_lines = [ln for ln in (ROOT / "sql" / "queries.sql")
                 .read_text().splitlines()
                 if not ln.strip().startswith("--")]
    sql = "\n".join(sql_lines)
    for stmt in sql.split(";"):
        stmt = stmt.strip()
        # run the CREATE VIEW statements; plain SELECTs are for the reader
        if stmt.upper().lstrip("- ").startswith("CREATE") or \
                "CREATE OR REPLACE VIEW" in stmt.upper():
            con.execute(stmt)
    for view in ["v_acreage_trend", "v_yield_trend",
                 "v_pesticide_intensity", "v_coverage_latest"]:
        n = con.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
        print(view, n, "rows")
    con.close()
    print("duckdb ->", db_path)


def style_sheet(ws, title, subtitle, widths, freeze="A4"):
    ws["A1"] = title
    ws["A1"].font = Font(size=14, bold=True)
    ws["A2"] = subtitle
    ws["A2"].font = Font(size=10, italic=True, color="555555")
    ws.merge_cells(start_row=1, start_column=1, end_row=1,
                   end_column=max(len(widths), 2))
    ws.merge_cells(start_row=2, start_column=1, end_row=2,
                   end_column=max(len(widths), 2))
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = freeze
    header_fill = PatternFill("solid", fgColor="1F4E79")
    for cell in ws[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    ws.auto_filter.ref = ws.dimensions


def build_excel():
    path = REP / "EU_Minor_Crop_Pesticide_Gap_Monitor.xlsx"
    readme = pd.DataFrame({"Item": [
        "Project", "Crop data", "Pesticide data", "Minor/major rule",
        "Pesticide intensity", "Main caveat", "Access date"],
        "Detail": [
            "EU Minor Crop Acreage and Pesticide Gap Monitor",
            "EUROSTAT apro_cpsh1 (area, production, yield; EU standard humidity)",
            "EUROSTAT aei_pestuse (kg active substance, treated hectares)",
            "Minor if EU27 mean area 2019-2023 < 500,000 ha; sensitivity at 200,000 ha",
            "Total kg (six top groups summed) / crop area; treated ha not summed across groups",
            "Pesticide reporting is sparse; empty means not reported, not zero. No EUMUDA access.",
            pd.read_json(DATA / "download_log.json", typ="series")["accessed"]]})
    crop_sheet = panel.copy()
    crop_sheet["quality_flag"] = "ok"
    crop_sheet.loc[crop_sheet["area_ha"].isna(), "quality_flag"] = \
        "area not reported"
    crop_sheet.loc[crop_sheet["area_ha"] == 0, "quality_flag"] = \
        "area reported as 0.0 thousand ha (not grown or below rounding)"
    crop_sheet.loc[(crop_sheet["area_ha"] > 0)
                   & (crop_sheet["area_ha"] < 1000), "quality_flag"] = \
        "small area; implied yield not computed"
    by_crop = (intensity.dropna(subset=["kg_per_crop_ha"])
               .query("area_ha >= 1000")
               .groupby(["crop_code", "crop_name", "minor_major"],
                        as_index=False)
               .agg(observations=("kg_per_crop_ha", "count"),
                    median_kg_per_crop_ha=("kg_per_crop_ha", "median"),
                    mean_kg_per_crop_ha=("kg_per_crop_ha", "mean"))
               .sort_values("median_kg_per_crop_ha", ascending=False))
    cov_sheet = coverage.merge(
        mapping[["crop_code", "crop_name", "status_500k"]],
        on="crop_code", how="left")

    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        readme.to_excel(xl, sheet_name="Read me", index=False, startrow=2)
        mapping.to_excel(xl, sheet_name="Crop mapping", index=False,
                         startrow=2)
        crop_sheet.to_excel(xl, sheet_name="Crop panel", index=False,
                            startrow=2)
        intensity.to_excel(xl, sheet_name="Pesticide intensity",
                           index=False, startrow=2)
        by_crop.to_excel(xl, sheet_name="Intensity by crop", index=False,
                         startrow=2)
        cov_sheet.to_excel(xl, sheet_name="Data coverage", index=False,
                           startrow=2)

    wb = load_workbook(path)
    specs = {
        "Read me": ("Read me", "Sources, rule and caveats", [22, 110]),
        "Crop mapping": ("Crop mapping: minor / major classification",
                         "Rule: minor if EU27 mean area 2019-2023 < 500,000 ha",
                         [12, 42, 18, 24, 16, 14, 24, 60]),
        "Crop panel": ("Crop panel (apro_cpsh1)",
                       "One row per country-crop-year; quality_flag explains gaps",
                       [8, 16, 12, 40, 18, 12, 8, 14, 16, 12, 16, 55]),
        "Pesticide intensity": ("Pesticide intensity (aei_pestuse)",
                                "kg active substance per crop hectare; sparse reporting",
                                [8, 16, 12, 40, 18, 12, 8, 20, 14, 14, 12, 16, 55]),
        "Intensity by crop": ("Median pesticide intensity by crop",
                              "Area >= 1,000 ha observations only",
                              [12, 42, 12, 14, 22, 20]),
        "Data coverage": ("Data coverage",
                          "Share of 27 countries reporting area > 0",
                          [12, 8, 18, 24, 14, 42, 12]),
    }
    for sheet, (title, subtitle, widths) in specs.items():
        style_sheet(wb[sheet], title, subtitle, widths)
    ws = wb["Data coverage"]
    ws.conditional_formatting.add(
        f"E4:E{ws.max_row}",
        ColorScaleRule(start_type="num", start_value=20,
                       start_color="F8696B", end_type="num",
                       end_value=100, end_color="63BE7B"))
    ws = wb["Intensity by crop"]
    ws.conditional_formatting.add(
        f"E4:E{ws.max_row}",
        CellIsRule(operator="greaterThan", formula=["10"],
                   fill=PatternFill("solid", fgColor="FCE4E4")))
    for sheet in wb.sheetnames:
        wb[sheet].sheet_properties.pageSetUpPr.fitToPage = True
        wb[sheet].page_setup.orientation = "landscape"
        wb[sheet].page_setup.fitToWidth = 1
    wb.save(path)
    print("excel ->", path)


# ---- Figure palette -------------------------------------------------------
DEEP = "#14532d"
LEAF = "#22c55e"
TEAL = "#0ea5e9"
AMBER = "#f59e0b"
CORAL = "#ef4444"
INK = "#1f2937"
GREY = "#6b7280"


def _style_ax(ax, xlabel=None, ylabel=None, title=None):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#d1d5db")
    ax.tick_params(colors=INK, labelsize=10)
    ax.grid(axis="x", color="#e5e7eb", lw=0.8)
    ax.grid(axis="y", color="#e5e7eb", lw=0.8)
    ax.set_axisbelow(True)
    if xlabel:
        ax.set_xlabel(xlabel, color=INK, fontsize=11)
    if ylabel:
        ax.set_ylabel(ylabel, color=INK, fontsize=11)
    if title:
        ax.set_title(title, color=DEEP, fontsize=14, fontweight="bold",
                     loc="left", pad=12)


def _title_block(ax, title, subtitle):
    ax.text(0, 1.075, title, transform=ax.transAxes, color=DEEP,
            fontsize=15, fontweight="bold", va="bottom")
    ax.text(0, 1.015, subtitle, transform=ax.transAxes, color=GREY,
            fontsize=10.5, va="bottom")


def _hero():
    fig, ax = plt.subplots(figsize=(12, 4.2))
    fig.patch.set_facecolor(DEEP)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    grad = np.linspace(0, 1, 512).reshape(1, -1)
    cmap = LinearSegmentedColormap.from_list(
        "hero", [DEEP, "#166534", "#0f766e", TEAL])
    ax.imshow(grad, extent=[0, 12, 0, 4.2], aspect="auto",
              cmap=cmap, zorder=0)
    for x, y, r, a in [(10.8, 3.7, 1.5, 0.10), (11.6, 0.4, 1.1, 0.12),
                       (0.2, 4.1, 0.9, 0.08), (9.2, 4.2, 0.7, 0.10)]:
        ax.add_patch(plt.Circle((x, y), r, color="white", alpha=a, zorder=1))
    ax.text(0.55, 3.55, "EU Minor Crop Acreage", color="white",
            fontsize=27, fontweight="bold", va="center", zorder=3)
    ax.text(0.55, 3.02, "and Pesticide Gap Monitor", color="#bbf7d0",
            fontsize=27, fontweight="bold", va="center", zorder=3)
    ax.text(0.57, 2.42,
            "Real EUROSTAT data  |  apro_cpsh1 crop production  +  "
            "aei_pestuse pesticide use",
            color="white", fontsize=12.5, va="center", zorder=3)
    ax.text(0.57, 2.08,
            "Where is minor-crop acreage going, where is pesticide "
            "intensity high, and where is the data too weak to trust?",
            color="#e0f2fe", fontsize=11.5, va="center", zorder=3)
    counts = mapping["status_500k"].value_counts()
    cards = [
        (f"{panel['geo'].nunique()}", "EU countries"),
        (f"{len(mapping)} crops",
         f"{counts.get('minor', 0)} minor  ·  {counts.get('major', 0)} major"),
        (f"{len(panel):,}", "crop rows"),
        (f"{panel['year'].min()}-{panel['year'].max()}", "years covered"),
    ]
    for i, (value, label) in enumerate(cards):
        x = 0.55 + i * 2.82
        ax.add_patch(FancyBboxPatch(
            (x, 0.35), 2.55, 1.15,
            boxstyle="round,pad=0.02,rounding_size=0.14",
            facecolor="white", alpha=0.14, edgecolor="white",
            linewidth=1.1, zorder=2))
        ax.text(x + 1.275, 1.12, value, color="white", fontsize=19,
                fontweight="bold", ha="center", va="center", zorder=3)
        ax.text(x + 1.275, 0.68, label, color="#dcfce7", fontsize=10.5,
                ha="center", va="center", zorder=3)
    fig.tight_layout(pad=0.2)
    fig.savefig(FIG / "readme_hero.png", dpi=200, facecolor=DEEP)
    plt.close(fig)


def build_figures():
    plt.rcParams.update({"figure.dpi": 150, "font.family": "DejaVu Sans"})
    _hero()

    # Acreage trend: minor vs major, filled areas, endpoint labels
    trend = (panel[(panel["area_ha"] > 0) & (panel["year"] <= 2023)]
             .groupby(["minor_major", "year"])["area_ha"].sum()
             .unstack(0) / 1e6)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharex=True)
    fig.patch.set_facecolor("white")
    specs = [("minor", CORAL, "Minor crops"), ("major", LEAF, "Major crops")]
    for ax, (col, colour, label) in zip(axes, specs):
        y = trend[col]
        ax.fill_between(y.index, y.values, y.min() - (y.max() - y.min()) * 0.25,
                        color=colour, alpha=0.16, zorder=1)
        ax.plot(y.index, y.values, color=colour, lw=2.8, marker="o",
                ms=4.5, markerfacecolor="white", markeredgewidth=1.6, zorder=3)
        start, end = y.loc[2010], y.loc[2023]
        change = (end - start) / start * 100
        for year, val in [(2010, start), (2023, end)]:
            ax.annotate(f"{val:.2f} M ha", (year, val),
                        textcoords="offset points",
                        xytext=(0, 12 if col == "major" or year == 2010 else -20),
                        ha="left" if year == 2010 else "right", fontsize=10.5,
                        fontweight="bold", color=INK)
        ax.set_title(f"{label}: {start:.2f} \u2192 {end:.2f} M ha  "
                     f"({change:+.1f}%)",
                     color=DEEP, fontsize=13, fontweight="bold", loc="left")
        _style_ax(ax, ylabel="Million hectares")
        ax.set_xlim(2009.6, 2023.4)
        pad = (y.max() - y.min()) * 0.28 + 0.05
        ax.set_ylim(y.min() - pad, y.max() + pad)
    fig.suptitle("EU27 reported crop area, 2010-2023  (EUROSTAT apro_cpsh1)",
                 color=INK, fontsize=12, x=0.015, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(FIG / "acreage_trend.png", facecolor="white",
                bbox_inches="tight")
    plt.close(fig)

    # Diverging decline / growth for minor crops, README rules
    eu = (panel[(panel["area_ha"] > 0) & (panel["minor_major"] == "minor")]
          .groupby(["crop_name", "year"])["area_ha"].sum().unstack())
    eu = eu[~eu.index.str.contains("Olives|mushroom", case=False)]
    change = ((eu[2023] - eu[2010]) / eu[2010] * 100)[eu[2010] > 20_000]
    picked = pd.concat([change.nsmallest(8), change.nlargest(6)])
    picked = picked[~picked.index.duplicated()].sort_values()
    labels = [n.replace("Broad and field beans", "Broad & field beans")
              .replace("Courgettes and marrows", "Courgettes")
              for n in picked.index]
    colours = [CORAL if v < 0 else LEAF for v in picked.values]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    fig.patch.set_facecolor("white")
    bars = ax.barh(labels, picked.values, color=colours, height=0.62,
                   edgecolor="white")
    ax.axvline(0, color=INK, lw=1.2)
    for bar, val in zip(bars, picked.values):
        ax.text(val + (1.2 if val >= 0 else -1.2),
                bar.get_y() + bar.get_height() / 2, f"{val:+.1f}%",
                va="center", ha="left" if val >= 0 else "right",
                fontsize=10.5, fontweight="bold", color=INK)
    ax.set_xlim(picked.min() - 14, picked.max() + 13)
    _style_ax(ax, xlabel="Change in EU27 reported area, 2010 to 2023 (%)")
    _title_block(ax, "Minor crops: steepest declines and fastest growth",
                 "EU total, 2010 area above 20,000 ha; olives and "
                 "mushrooms excluded as reporting breaks")
    fig.tight_layout()
    fig.savefig(FIG / "decline_growth.png", facecolor="white",
                bbox_inches="tight")
    plt.close(fig)

    # Pesticide intensity by crop, colour by minor / major
    usable = intensity.dropna(subset=["kg_per_crop_ha"]).query(
        "area_ha >= 1000")
    by_crop = (usable.groupby(["crop_name", "minor_major"])
               ["kg_per_crop_ha"].agg(["median", "count"])
               .query("count >= 5").sort_values("median"))
    names = [n.replace("Peppers (capsicum)", "Peppers")
             .replace("Wheat and spelt", "Wheat")
             .replace("Grain maize and corn-cob-mix", "Grain maize")
             .replace("Rape and turnip rape seeds", "Rape seed")
             .replace("Potatoes (including seed potatoes)", "Potatoes")
             for n in by_crop.index.get_level_values(0)]
    colours = [CORAL if s == "minor" else TEAL
               for s in by_crop.index.get_level_values(1)]
    fig, ax = plt.subplots(figsize=(11, 9))
    fig.patch.set_facecolor("white")
    bars = ax.barh(names, by_crop["median"], color=colours, height=0.66,
                   edgecolor="white")
    for bar, val in zip(bars, by_crop["median"]):
        ax.text(val + 0.35, bar.get_y() + bar.get_height() / 2,
                f"{val:.2f}", va="center", fontsize=9.5, color=INK)
    ax.set_xlim(0, by_crop["median"].max() * 1.14)
    _style_ax(ax, xlabel="Median kg active substance per crop hectare")
    _title_block(ax, "Pesticide intensity by crop",
                 "Reported observations only, area >= 1,000 ha, "
                 "at least 5 observations per crop")
    ax.legend(handles=[Patch(color=CORAL, label="Minor crop"),
                       Patch(color=TEAL, label="Major crop")],
              loc="lower right", frameon=True, facecolor="white",
              edgecolor="#d1d5db", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIG / "pesticide_intensity_by_crop.png", facecolor="white",
                bbox_inches="tight")
    plt.close(fig)

    # Data coverage, filled area with endpoint labels
    cov = coverage[coverage["year"] <= 2023].groupby("year")[
        "coverage_pct"].mean()
    fig, ax = plt.subplots(figsize=(11, 4.4))
    fig.patch.set_facecolor("white")
    ax.fill_between(cov.index, cov.values, 55, color=TEAL, alpha=0.18,
                    zorder=1)
    ax.plot(cov.index, cov.values, color=TEAL, lw=2.8, marker="o", ms=4.5,
            markerfacecolor="white", markeredgewidth=1.6, zorder=3)
    for year in (2010, 2023):
        ax.annotate(f"{cov.loc[year]:.1f}%", (year, cov.loc[year]),
                    textcoords="offset points", xytext=(0, 12),
                    ha="center", fontsize=11, fontweight="bold", color=INK)
    ax.set_ylim(55, 78)
    ax.set_xlim(2009.6, 2023.4)
    _style_ax(ax, ylabel="Mean coverage (%)")
    _title_block(ax, "Data coverage is improving, but gaps remain",
                 "Share of EU27 countries reporting area above zero, "
                 "averaged over the 50 selected crops")
    fig.tight_layout()
    fig.savefig(FIG / "data_coverage.png", facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("figures ->", FIG)


if __name__ == "__main__":
    build_duckdb()
    build_excel()
    build_figures()
    print("all outputs built")
