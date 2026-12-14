"""
Download real public EUROSTAT data for the EU Minor Crop Acreage and
Pesticide Gap Monitor.

Datasets (verified live against the Eurostat dissemination API):
  - apro_cpsh1  : Crop production in EU standard humidity
                  dimensions freq x crops x strucpro x geo x time
                  strucpro AR_THS_HA (thousand ha),
                           HPRD_HUMD_EU_THS_T (thousand tonnes),
                           YLD_HUMD_EU_T_HA (tonnes per ha)
  - aei_pestuse : Pesticide use in agriculture (the aei_pes family;
                  the bare code "aei_pes" returns 404, aei_pestuse is
                  the disseminated dataset)
                  dimensions freq x crops x pesticid x unit x geo x time
                  unit KG (kg active substance), HA (treated hectares)
                  pesticid top groups F, H, I, M, PGR, ZR

No synthetic data is created anywhere in this project. If Eurostat has
no value for a country-crop-year, the cell stays empty and is counted
in the coverage table.

Run:  python download_data.py
Writes CSVs into data/processed/ and a log into data/processed/download_log.json
"""
import itertools
import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests

BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

EU27 = ["BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR",
        "IT", "CY", "LV", "LT", "LU", "HU", "MT", "NL", "AT", "PL", "PT",
        "RO", "SI", "SK", "FI", "SE"]
YEARS = list(range(2010, 2025))

# Selected crops: code -> crop group. Minor-crop candidates (vegetables,
# fruit, hops, herbs/spices, mushrooms, pulses) plus major comparators.
# Final minor/major status is NOT asserted here; it is computed from
# EU27 mean area 2019-2023 in build_mapping() below.
CROPS = {
    # major comparators
    "C1100": "Cereals", "C1300": "Cereals", "C1500": "Cereals",
    "R1000": "Root crops", "R2000": "Root crops",
    "I1110": "Oilseeds", "I1120": "Oilseeds",
    "W1000": "Permanent crops", "F1110": "Fruit", "O1000": "Permanent crops",
    # minor-crop candidates
    "C2000": "Cereals", "P1100": "Pulses", "P1200": "Pulses",
    "P9000": "Pulses",  # incl. lentils/chickpeas; P9100/P9200 return no values
    "I3000": "Industrial crops", "I4000": "Industrial crops",
    "I5000": "Industrial crops",
    "V1100": "Vegetables", "V1200": "Vegetables", "V1300": "Vegetables",
    "V2100": "Vegetables", "V2300": "Vegetables", "V2500": "Vegetables",
    "V2600": "Vegetables", "V3100": "Vegetables", "V3200": "Vegetables",
    "V3410": "Vegetables", "V3420": "Vegetables", "V3600": "Vegetables",
    "V4100": "Vegetables", "V4210": "Vegetables", "V4500": "Vegetables",  # V4200 aggregate returns no values; V4210 = onions
    "V4600": "Vegetables", "V5100": "Vegetables", "V5200": "Vegetables",
    "S0000": "Fruit", "F1120": "Fruit", "F1210": "Fruit", "F1230": "Fruit",
    "F1240": "Fruit", "F1250": "Fruit", "F2200": "Fruit",
    "F3200": "Fruit", "F3300": "Fruit", "F4100": "Nuts", "F4200": "Nuts",
    "F4300": "Nuts", "T1000": "Citrus", "T3000": "Citrus",
    "U1000": "Mushrooms",
}
PEST_GROUPS = ["F", "H", "I", "M", "PGR", "ZR"]


def fetch(dataset, **params):
    """GET one JSON-stat response. Repeated params pass as lists."""
    query = {"format": "JSON", "lang": "EN"}
    query.update(params)
    r = requests.get(BASE + dataset, params=query, timeout=180)
    r.raise_for_status()
    return r.json(), r.url


def parse_jsonstat(payload):
    """Turn a JSON-stat 2.0 payload into a tidy DataFrame.

    The sparse `value` dict is keyed by a flat index where the last
    dimension varies fastest. Category labels are kept in *_label cols.
    """
    dims = payload["id"]
    sizes = payload["size"]
    cats, labels = [], {}
    for d in dims:
        cat = payload["dimension"][d]["category"]
        ordered = [None] * len(cat["index"])
        for code, pos in cat["index"].items():
            ordered[pos] = code
        cats.append(ordered)
        labels[d] = cat.get("label", {})
    rows = []
    for flat, value in payload.get("value", {}).items():
        idx, rem = int(flat), []
        for size in reversed(sizes):
            rem.append(idx % size)
            idx //= size
        coords = list(reversed(rem))
        row = {d: cats[i][coords[i]] for i, d in enumerate(dims)}
        row["value"] = value
        rows.append(row)
    df = pd.DataFrame(rows)
    for d in dims:
        if d in df.columns:
            df[d + "_label"] = df[d].map(labels[d])
    return df


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def download_crop_panel(log):
    frames = []
    for crop_batch in chunks(list(CROPS), 12):
        payload, url = fetch(
            "apro_cpsh1", crops=crop_batch,
            strucpro=["AR_THS_HA", "HPRD_HUMD_EU_THS_T", "YLD_HUMD_EU_T_HA"],
            geo=EU27 + ["EU27_2020"], time=[str(y) for y in YEARS])
        frames.append(parse_jsonstat(payload))
        log.append({"dataset": "apro_cpsh1", "url": url,
                    "rows": int(len(frames[-1])),
                    "updated": payload.get("updated")})
        print("apro_cpsh1", crop_batch[0], "...", len(frames[-1]), "rows")
    raw = pd.concat(frames, ignore_index=True)
    wide = raw.pivot_table(
        index=["geo", "geo_label", "crops", "crops_label", "time"],
        columns="strucpro", values="value", aggfunc="first").reset_index()
    wide = wide.rename(columns={
        "geo_label": "country", "crops": "crop_code",
        "crops_label": "crop_name", "time": "year",
        "AR_THS_HA": "area_thousand_ha",
        "HPRD_HUMD_EU_THS_T": "production_thousand_t",
        "YLD_HUMD_EU_T_HA": "yield_t_ha"})
    wide["year"] = wide["year"].astype(int)
    wide["area_ha"] = wide["area_thousand_ha"] * 1000
    wide["production_t"] = wide["production_thousand_t"] * 1000
    wide["crop_group"] = wide["crop_code"].map(CROPS)
    return wide


def download_pesticide_panel(log):
    frames = []
    for crop_batch in chunks(list(CROPS), 8):
        payload, url = fetch(
            "aei_pestuse", crops=crop_batch, pesticid=PEST_GROUPS,
            unit=["KG", "HA"], geo=EU27, time=[str(y) for y in YEARS])
        df = parse_jsonstat(payload)
        if len(df):
            frames.append(df)
        log.append({"dataset": "aei_pestuse", "url": url,
                    "rows": int(len(df)), "updated": payload.get("updated")})
        print("aei_pestuse", crop_batch[0], "...", len(df), "rows")
    if not frames:
        return pd.DataFrame()
    raw = pd.concat(frames, ignore_index=True)
    wide = raw.pivot_table(
        index=["geo", "geo_label", "crops", "crops_label", "pesticid",
               "pesticid_label", "time"],
        columns="unit", values="value", aggfunc="first").reset_index()
    wide = wide.rename(columns={
        "geo_label": "country", "crops": "crop_code",
        "crops_label": "crop_name", "pesticid": "pesticide_group",
        "pesticid_label": "pesticide_group_name", "time": "year",
        "KG": "kg_active_substance", "HA": "treated_ha"})
    wide["year"] = wide["year"].astype(int)
    wide["crop_group"] = wide["crop_code"].map(CROPS)
    return wide


def build_mapping(crop_wide):
    """Minor/major rule: EU27 mean area 2019-2023 below 500,000 ha = minor.
    Sensitivity column repeats the rule at 200,000 ha. This is an EU-level
    proxy; MUCF minor status is set nationally and can differ by country."""
    eu = crop_wide[(crop_wide["geo"] == "EU27_2020")
                   & (crop_wide["year"].between(2019, 2023))]
    agg = (eu.groupby(["crop_code", "crop_name", "crop_group"], as_index=False)
             .agg(eu27_mean_area_ha_2019_2023=("area_ha", "mean"),
                  eu27_years_reported=("area_ha", "count")))
    # crops with no EU aggregate fall back to summed country area
    missing = (set(CROPS) - set(agg["crop_code"])) | set(agg.loc[agg["eu27_mean_area_ha_2019_2023"].isna(), "crop_code"])
    agg = agg[~agg["crop_code"].isin(missing)]
    if missing:
        sub = crop_wide[(crop_wide["geo"] != "EU27_2020")
                        & (crop_wide["crop_code"].isin(missing))
                        & (crop_wide["year"].between(2019, 2023))]
        yearly = (sub.groupby(["crop_code", "crop_name", "crop_group", "year"],
                               as_index=False)["area_ha"].sum())
        fb = (yearly.groupby(["crop_code", "crop_name", "crop_group"],
                              as_index=False)
                    .agg(eu27_mean_area_ha_2019_2023=("area_ha", "mean"),
                         eu27_years_reported=("area_ha", "count")))
        agg = pd.concat([agg, fb], ignore_index=True)
    agg["status_500k"] = agg["eu27_mean_area_ha_2019_2023"].apply(
        lambda a: "minor" if pd.notna(a) and a < 500_000 else "major")
    agg["status_200k_sensitivity"] = agg["eu27_mean_area_ha_2019_2023"].apply(
        lambda a: "minor" if pd.notna(a) and a < 200_000 else "major")
    agg["classification_rule"] = (
        "minor if EU27 mean area 2019-2023 < 500,000 ha (apro_cpsh1); "
        "sensitivity at 200,000 ha")
    return agg.sort_values("eu27_mean_area_ha_2019_2023").reset_index(drop=True)


def main():
    log = []
    crop_wide = download_crop_panel(log)
    mapping = build_mapping(crop_wide)
    status = mapping.set_index("crop_code")["status_500k"].to_dict()

    panel = crop_wide[crop_wide["geo"] != "EU27_2020"].copy()
    panel["minor_major"] = panel["crop_code"].map(status)
    # Eurostat reports yield_t_ha only for field crops; implied yield
    # (production/area) is added only where area >= 1,000 ha, because
    # area rounding to thousand ha makes it unstable for tiny plantings
    panel["implied_yield_t_ha"] = panel["production_t"] / panel["area_ha"]
    panel.loc[panel["area_ha"] < 1000, "implied_yield_t_ha"] = pd.NA
    panel = panel[["geo", "country", "crop_code", "crop_name", "crop_group",
                   "minor_major", "year", "area_ha", "production_t",
                   "yield_t_ha", "implied_yield_t_ha"]].sort_values(
                       ["crop_code", "geo", "year"]).reset_index(drop=True)
    panel.to_csv(OUT / "crop_panel.csv", index=False)
    mapping.to_csv(OUT / "crop_mapping.csv", index=False)
    print("crop_panel", panel.shape, "mapping", mapping.shape)
    print(mapping[["crop_code", "crop_name",
                   "eu27_mean_area_ha_2019_2023", "status_500k"]].to_string())

    pest = download_pesticide_panel(log)
    if len(pest):
        pest["minor_major"] = pest["crop_code"].map(status)
        pest = pest.sort_values(
            ["crop_code", "geo", "year", "pesticide_group"]).reset_index(drop=True)
        pest.to_csv(OUT / "pesticide_panel.csv", index=False)
        print("pesticide_panel", pest.shape)
        print("pesticide years:", sorted(pest["year"].unique()))
        print("pesticide countries:", sorted(pest["geo"].unique()))
        print("pesticide crops:", sorted(pest["crop_code"].unique()))

        # Total kg across the six top groups. Treated hectares are NOT
        # summed across groups (same hectare can receive several groups,
        # so summing would double-count). Intensity uses crop area.
        totals = (pest.groupby(
            ["geo", "country", "crop_code", "crop_name", "crop_group",
             "minor_major", "year"], as_index=False)
            .agg(total_kg_active_substance=("kg_active_substance", "sum"),
                 pesticide_groups_reported=("kg_active_substance", "count")))
        intensity = totals.merge(
            panel[["geo", "crop_code", "year", "area_ha", "yield_t_ha"]],
            on=["geo", "crop_code", "year"], how="left")
        # area is reported in thousand ha, so tiny plantings round to
        # 0.0; intensity is only computed where area >= 100 ha
        intensity["kg_per_crop_ha"] = (
            intensity["total_kg_active_substance"] / intensity["area_ha"])
        small = intensity["area_ha"].isna() | (intensity["area_ha"] < 100)
        intensity.loc[small, "kg_per_crop_ha"] = pd.NA
        intensity["quality_flag"] = "ok"
        intensity.loc[intensity["area_ha"].isna(), "quality_flag"] = "no crop area reported"
        intensity.loc[intensity["area_ha"].notna() & (intensity["area_ha"] < 100),
                      "quality_flag"] = "area below 100 ha (rounding); intensity not computed"
        intensity.to_csv(OUT / "pesticide_intensity.csv", index=False)
        print("pesticide_intensity", intensity.shape)
    else:
        print("WARNING: no pesticide rows returned")

    # Coverage: share of the full country x crop x year grid reported
    grid = pd.DataFrame(list(itertools.product(EU27, list(CROPS), YEARS)),
                        columns=["geo", "crop_code", "year"])
    cov = grid.merge(panel[["geo", "crop_code", "year", "area_ha"]],
                     on=["geo", "crop_code", "year"], how="left")
    coverage = (cov.groupby(["crop_code", "year"], as_index=False)
                  .agg(countries_expected=("geo", "nunique"),
                       countries_reporting_area=("area_ha", lambda s: int((s > 0).sum()))))
    coverage["coverage_pct"] = (100 * coverage["countries_reporting_area"]
                                / coverage["countries_expected"]).round(1)
    coverage.to_csv(OUT / "data_coverage.csv", index=False)

    meta = {"accessed": str(date.today()),
            "datasets": ["apro_cpsh1", "aei_pestuse"],
            "eu27_countries": EU27, "years": YEARS,
            "crops_selected": list(CROPS), "requests": log}
    (OUT / "download_log.json").write_text(json.dumps(meta, indent=2))
    print("done ->", OUT)


if __name__ == "__main__":
    main()
