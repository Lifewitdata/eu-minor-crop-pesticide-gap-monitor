-- EU Minor Crop Acreage and Pesticide Gap Monitor: DuckDB SQL layer
-- Build the database first:  python build_outputs.py
-- Then open:                 duckdb data/processed/eu_minor_crops.duckdb
-- Tables: crop_panel, pesticide_panel, pesticide_intensity,
--         crop_mapping, data_coverage

-- 1) Acreage trend: EU total area by minor/major status and year
CREATE OR REPLACE VIEW v_acreage_trend AS
SELECT minor_major, year,
       SUM(area_ha) AS total_area_ha,
       COUNT(DISTINCT geo) AS countries_reporting
FROM crop_panel
WHERE area_ha > 0
GROUP BY minor_major, year
ORDER BY minor_major, year;

-- 2) Yield trend: median reported yield for field crops
--    (Eurostat reports yield_t_ha only for field crops in apro_cpsh1)
CREATE OR REPLACE VIEW v_yield_trend AS
SELECT crop_code, crop_name, minor_major, year,
       MEDIAN(yield_t_ha) AS median_yield_t_ha,
       COUNT(yield_t_ha) AS countries_reporting
FROM crop_panel
WHERE yield_t_ha IS NOT NULL
GROUP BY crop_code, crop_name, minor_major, year
ORDER BY crop_name, year;

-- 3) Pesticide intensity: kg active substance per crop hectare.
--    Total kg sums the six top pesticide groups; treated hectares are
--    NOT summed across groups (double-counting). Only area >= 1,000 ha
--    rows are used for a stable figure.
CREATE OR REPLACE VIEW v_pesticide_intensity AS
SELECT crop_code, crop_name, minor_major,
       COUNT(*) AS observations,
       MEDIAN(kg_per_crop_ha) AS median_kg_per_crop_ha,
       AVG(kg_per_crop_ha) AS mean_kg_per_crop_ha
FROM pesticide_intensity
WHERE kg_per_crop_ha IS NOT NULL AND area_ha >= 1000
GROUP BY crop_code, crop_name, minor_major
ORDER BY median_kg_per_crop_ha DESC;

-- 4) Coverage: weakest-reported crops in the latest full year
CREATE OR REPLACE VIEW v_coverage_latest AS
SELECT c.crop_code, m.crop_name, m.status_500k AS minor_major,
       c.year, c.countries_reporting_area, c.coverage_pct
FROM data_coverage c
JOIN crop_mapping m USING (crop_code)
WHERE c.year = 2023
ORDER BY c.coverage_pct ASC;

-- 5) Fastest acreage decline 2010 -> 2023 (EU total, 2010 area > 20,000 ha)
WITH eu AS (
    SELECT crop_code, crop_name, minor_major, year, SUM(area_ha) AS area_ha
    FROM crop_panel WHERE area_ha > 0
    GROUP BY crop_code, crop_name, minor_major, year
)
SELECT a.crop_name, a.minor_major, a.area_ha AS area_2010,
       b.area_ha AS area_2023,
       ROUND(100.0 * (b.area_ha / a.area_ha - 1), 1) AS change_pct
FROM eu a JOIN eu b USING (crop_code)
WHERE a.year = 2010 AND b.year = 2023 AND a.area_ha > 20000
ORDER BY change_pct ASC
LIMIT 15;

-- 6) Pesticide mix: total kg by pesticide group (all reported years;
--    reporting is sparse, so this is a mix share, not an EU total)
SELECT pesticide_group_name,
       SUM(kg_active_substance) AS total_kg,
       COUNT(*) AS observations
FROM pesticide_panel
GROUP BY pesticide_group_name
ORDER BY total_kg DESC;
