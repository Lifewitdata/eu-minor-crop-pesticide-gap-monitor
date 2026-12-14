"""Data-quality, mapping and metric tests.

Run from the project folder:  pytest -q
These tests read the cached EUROSTAT CSVs in data/processed/.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

DATA = Path(__file__).resolve().parents[1] / "data" / "processed"


@pytest.fixture(scope="module")
def panel():
    return pd.read_csv(DATA / "crop_panel.csv")


@pytest.fixture(scope="module")
def mapping():
    return pd.read_csv(DATA / "crop_mapping.csv")


@pytest.fixture(scope="module")
def intensity():
    return pd.read_csv(DATA / "pesticide_intensity.csv")


@pytest.fixture(scope="module")
def pesticide():
    return pd.read_csv(DATA / "pesticide_panel.csv")


def test_panel_shape_and_scope(panel):
    assert panel["geo"].nunique() == 27
    assert panel["crop_code"].nunique() == 50
    assert panel["year"].min() == 2010
    assert panel["year"].max() == 2024
    assert len(panel) > 15000


def test_no_duplicate_country_crop_year(panel):
    assert not panel.duplicated(["geo", "crop_code", "year"]).any()


def test_area_and_production_not_negative(panel):
    assert (panel["area_ha"].dropna() >= 0).all()
    assert (panel["production_t"].dropna() >= 0).all()


def test_mapping_covers_every_crop(panel, mapping):
    assert set(panel["crop_code"]) == set(mapping["crop_code"])
    assert mapping["status_500k"].isin(["minor", "major"]).all()
    assert (mapping["status_500k"] == "minor").sum() == 38
    assert (mapping["status_500k"] == "major").sum() == 12


def test_minor_major_rule_matches_threshold(mapping):
    expected = np.where(
        mapping["eu27_mean_area_ha_2019_2023"] < 500_000, "minor", "major")
    assert (mapping["status_500k"].values == expected).all()


def test_sensitivity_rule_matches_threshold(mapping):
    expected = np.where(
        mapping["eu27_mean_area_ha_2019_2023"] < 200_000, "minor", "major")
    assert (mapping["status_200k_sensitivity"].values == expected).all()


def test_panel_status_matches_mapping(panel, mapping):
    status = mapping.set_index("crop_code")["status_500k"]
    assert (panel["minor_major"] == panel["crop_code"].map(status)).all()


def test_implied_yield_only_for_large_area(panel):
    small = panel[panel["area_ha"] < 1000]
    assert small["implied_yield_t_ha"].isna().all()
    big = panel[(panel["area_ha"] >= 1000)
                & panel["production_t"].notna()]
    calc = big["production_t"] / big["area_ha"]
    assert np.allclose(big["implied_yield_t_ha"], calc, equal_nan=True)


def test_pesticide_groups_are_top_level_only(pesticide):
    assert set(pesticide["pesticide_group"]) <= {
        "F", "H", "I", "M", "PGR", "ZR"}
    assert (pesticide["kg_active_substance"].dropna() >= 0).all()


def test_intensity_metric_recomputes(intensity):
    usable = intensity.dropna(subset=["kg_per_crop_ha"])
    calc = (usable["total_kg_active_substance"] / usable["area_ha"])
    assert np.allclose(usable["kg_per_crop_ha"], calc)


def test_intensity_not_computed_for_tiny_area(intensity):
    tiny = intensity[intensity["area_ha"] < 100]
    assert tiny["kg_per_crop_ha"].isna().all()
    assert not np.isinf(intensity["kg_per_crop_ha"].dropna()).any()


def test_coverage_bounds():
    cov = pd.read_csv(DATA / "data_coverage.csv")
    assert cov["coverage_pct"].between(0, 100).all()
    assert (cov["countries_expected"] == 27).all()
