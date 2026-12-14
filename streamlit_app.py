"""EU Minor Crop Acreage and Pesticide Gap Monitor - Streamlit dashboard.

Run from the project folder:  streamlit run streamlit_app.py
Data: real public EUROSTAT data cached in data/processed/ by download_data.py
(apro_cpsh1 crop production, aei_pestuse pesticide use). No synthetic data.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"

st.set_page_config(page_title="EU Minor Crop & Pesticide Gap Monitor",
                   layout="wide")


@st.cache_data
def load():
    panel = pd.read_csv(DATA / "crop_panel.csv")
    intensity = pd.read_csv(DATA / "pesticide_intensity.csv")
    coverage = pd.read_csv(DATA / "data_coverage.csv")
    mapping = pd.read_csv(DATA / "crop_mapping.csv")
    return panel, intensity, coverage, mapping


panel, intensity, coverage, mapping = load()

st.title("EU Minor Crop Acreage and Pesticide Gap Monitor")
st.caption(
    "Real public EUROSTAT data: apro_cpsh1 (crop area, production, yield) "
    "and aei_pestuse (pesticide use, kg active substance). Minor = EU27 "
    "mean area 2019-2023 below 500,000 ha. Pesticide collection is sparse "
    "(countries report in different years), so empty cells mean "
    "'not reported', not zero.")

# ---- filters -------------------------------------------------------------
with st.sidebar:
    st.header("Filters")
    status = st.multiselect("Minor / major", ["minor", "major"],
                            default=["minor", "major"])
    countries = st.multiselect(
        "Countries", sorted(panel["country"].unique()),
        default=sorted(panel["country"].unique()))
    crops = st.multiselect(
        "Crops", sorted(panel.loc[panel["minor_major"].isin(status),
                                   "crop_name"].unique()),
        default=sorted(panel.loc[panel["minor_major"].isin(status),
                                  "crop_name"].unique()))
    years = st.slider("Years", int(panel["year"].min()),
                      int(panel["year"].max()), (2010, 2023))

view = panel[panel["minor_major"].isin(status)
             & panel["country"].isin(countries)
             & panel["crop_name"].isin(crops)
             & panel["year"].between(years[0], years[1])]
iview = intensity[intensity["minor_major"].isin(status)
                  & intensity["country"].isin(countries)
                  & intensity["crop_name"].isin(crops)
                  & intensity["year"].between(years[0], years[1])]

# ---- KPIs ----------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Countries", view["country"].nunique())
c2.metric("Crops", view["crop_name"].nunique())
c3.metric("Area records (area > 0)", int((view["area_ha"] > 0).sum()))
c4.metric("Pesticide country-crop-years", len(iview))

tab_area, tab_yield, tab_pest, tab_3d, tab_cov, tab_map = st.tabs(
    ["Acreage", "Yield", "Pesticide intensity", "3D explorer",
     "Data coverage", "Crop mapping"])

STATUS_COLORS = {"minor": "#ef4444", "major": "#0ea5e9"}

with tab_area:
    trend = (view.groupby(["minor_major", "year"], as_index=False)
                 ["area_ha"].sum())
    st.plotly_chart(px.line(
        trend, x="year", y="area_ha", color="minor_major", markers=True,
        title="Total reported area by minor/major status (ha)"),
        width="stretch")
    latest = (view[view["year"] == years[1]]
              .groupby(["crop_name", "minor_major"], as_index=False)
              ["area_ha"].sum().sort_values("area_ha", ascending=False)
              .head(20))
    st.plotly_chart(px.bar(
        latest, x="area_ha", y="crop_name", color="minor_major",
        orientation="h",
        title=f"Largest crops in {years[1]} (ha, selected countries)"),
        width="stretch")
    st.dataframe(view.sort_values(["crop_name", "country", "year"]),
                 width="stretch")

with tab_yield:
    st.info("EUROSTAT reports yield (t/ha) only for field crops in "
            "apro_cpsh1. For vegetables and fruit use implied yield "
            "(production / area), computed only where area >= 1,000 ha.")
    y = view.dropna(subset=["yield_t_ha"])
    if len(y):
        yt = (y.groupby(["crop_name", "year"], as_index=False)
                ["yield_t_ha"].median())
        st.plotly_chart(px.line(
            yt, x="year", y="yield_t_ha", color="crop_name",
            title="Median reported yield by crop (t/ha)"),
            width="stretch")
    iy = view.dropna(subset=["implied_yield_t_ha"])
    if len(iy):
        box = (iy.groupby("crop_name")["implied_yield_t_ha"].median()
                 .sort_values(ascending=False).head(20).reset_index())
        st.plotly_chart(px.bar(
            box, x="implied_yield_t_ha", y="crop_name", orientation="h",
            title="Median implied yield, top 20 crops (t/ha)"),
            width="stretch")

with tab_pest:
    usable = iview.dropna(subset=["kg_per_crop_ha"])
    usable = usable[usable["area_ha"] >= 1000]
    st.warning(
        f"{len(iview)} pesticide country-crop-years in view; "
        f"{len(usable)} have crop area >= 1,000 ha for a stable "
        "kg-per-hectare figure. Intensity = total kg active substance "
        "(sum of the six top pesticide groups) / crop area. Treated "
        "hectares are not summed across groups, to avoid double-counting.")
    if len(usable):
        by_crop = (usable.groupby(["crop_name", "minor_major"],
                                  as_index=False)
                         .agg(median_kg_ha=("kg_per_crop_ha", "median"),
                              observations=("kg_per_crop_ha", "count"))
                         .query("observations >= 5")
                         .sort_values("median_kg_ha", ascending=False))
        st.plotly_chart(px.bar(
            by_crop, x="median_kg_ha", y="crop_name", color="minor_major",
            orientation="h",
            title="Median pesticide intensity by crop (kg active "
                  "substance per crop hectare, >=5 observations)"),
            width="stretch")
        st.plotly_chart(px.box(
            usable, x="minor_major", y="kg_per_crop_ha", log_y=True,
            title="Pesticide intensity distribution, minor vs major"),
            width="stretch")
    st.dataframe(iview.sort_values("kg_per_crop_ha", ascending=False),
                 width="stretch")

with tab_3d:
    st.subheader("3D explorer — drag to rotate, scroll to zoom")
    st.caption(
        "Each point is one reported country-crop-year with crop area "
        ">= 1,000 ha. Small area + high pesticide intensity points sit "
        "in the top-left region: that is the minor-use gap zone. "
        "Axes use log scale because area and intensity span a wide range.")
    merged = iview.merge(
        view[["geo", "crop_code", "year", "implied_yield_t_ha"]],
        on=["geo", "crop_code", "year"], how="left")
    points = merged.dropna(
        subset=["kg_per_crop_ha", "implied_yield_t_ha"])
    points = points[(points["area_ha"] >= 1000)
                    & (points["kg_per_crop_ha"] > 0)]
    if len(points):
        fig3d = px.scatter_3d(
            points, x="area_ha", y="implied_yield_t_ha",
            z="kg_per_crop_ha", color="minor_major",
            color_discrete_map=STATUS_COLORS,
            hover_name="crop_name",
            hover_data={"country": True, "year": True,
                        "area_ha": ":,.0f",
                        "implied_yield_t_ha": ":.1f",
                        "kg_per_crop_ha": ":.2f",
                        "minor_major": False},
            opacity=0.75,
            title="Area vs implied yield vs pesticide intensity "
                  "(one point = country-crop-year)",
            labels={"area_ha": "Crop area (ha, log)",
                    "implied_yield_t_ha": "Implied yield (t/ha)",
                    "kg_per_crop_ha": "Pesticide intensity (kg/ha, log)",
                    "minor_major": "Status"})
        fig3d.update_traces(marker=dict(size=4))
        fig3d.update_layout(
            height=650,
            scene=dict(xaxis=dict(type="log"),
                       zaxis=dict(type="log"),
                       camera=dict(eye=dict(x=1.6, y=-1.6, z=0.9))))
        st.plotly_chart(fig3d, width="stretch")
        st.caption(
            f"{len(points)} reported country-crop-years plotted. "
            "Red = minor crops, blue = major crops. Hover any point "
            "for country, crop and year.")
    else:
        st.info("No pesticide observations with implied yield in the "
                "current filter selection.")

    st.subheader("3D acreage surface — crop group x year")
    surface_data = (view[view["area_ha"] > 0]
                    .groupby(["crop_group", "year"])["area_ha"].sum()
                    .unstack(fill_value=0) / 1e6)
    if surface_data.shape[0] >= 2 and surface_data.shape[1] >= 2:
        surface = go.Figure(data=[go.Surface(
            z=surface_data.values,
            x=surface_data.columns,
            y=surface_data.index,
            colorscale="Viridis",
            colorbar=dict(title="Million ha"),
            hovertemplate="%{y}<br>Year %{x}<br>"
                          "%{z:.2f} million ha<extra></extra>")])
        surface.update_layout(
            title="Total reported area by crop group and year "
                  "(million hectares)",
            height=600,
            scene=dict(xaxis_title="Year",
                       yaxis_title="Crop group",
                       zaxis_title="Million hectares",
                       camera=dict(eye=dict(x=1.7, y=-1.4, z=0.8))))
        st.plotly_chart(surface, width="stretch")
        st.caption(
            "Peaks show where area is concentrated. Drag to rotate "
            "and compare crop groups across years.")


with tab_cov:
    cov = coverage.merge(mapping[["crop_code", "crop_name", "status_500k"]],
                         on="crop_code", how="left")
    cov = cov[cov["year"].between(years[0], years[1])]
    yearly = cov.groupby("year", as_index=False)["coverage_pct"].mean()
    st.plotly_chart(px.line(
        yearly, x="year", y="coverage_pct", markers=True,
        title="Mean share of EU27 countries reporting area > 0, "
              "averaged over selected crops (%)"),
        width="stretch")
    weak = (cov[cov["year"] == years[1]]
            .sort_values("coverage_pct").head(15))
    st.plotly_chart(px.bar(
        weak, x="coverage_pct", y="crop_name", orientation="h",
        title=f"Weakest area coverage in {years[1]} (% of 27 countries)"),
        width="stretch")
    st.dataframe(cov.sort_values(["crop_name", "year"]),
                 width="stretch")

with tab_map:
    st.dataframe(mapping, width="stretch")
    st.caption("Rule: minor if EU27 mean area 2019-2023 < 500,000 ha. "
               "Sensitivity column repeats the rule at 200,000 ha. "
               "MUCF minor status is set nationally and can differ "
               "by country; this is an EU-level proxy.")
