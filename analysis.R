# EU Minor Crop Acreage and Pesticide Gap Monitor -------------------------
# R / ggplot2 reproduction of the key charts, written in RStudio style.
# Data: real public EUROSTAT data cached by download_data.py
#   apro_cpsh1  = crop area / production / yield
#   aei_pestuse = pesticide use (kg active substance, treated ha)
# Run from the project folder in RStudio: source("analysis.R")
# Packages needed: dplyr, ggplot2, readr, scales, tidyr

library(dplyr)
library(ggplot2)
library(readr)
library(scales)

# ---- Load data -----------------------------------------------------------

crop_panel <- read_csv("data/processed/crop_panel.csv",
                       show_col_types = FALSE)
intensity <- read_csv("data/processed/pesticide_intensity.csv",
                      show_col_types = FALSE)
mapping <- read_csv("data/processed/crop_mapping.csv",
                    show_col_types = FALSE)

cat("==============================================================\n")
cat("EU Minor Crop Acreage and Pesticide Gap Monitor (R / ggplot2)\n")
cat("==============================================================\n")
cat(sprintf("Crop panel rows      : %s\n",
            format(nrow(crop_panel), big.mark = ",")))
cat(sprintf("Countries            : %d\n",
            n_distinct(crop_panel$country)))
cat(sprintf("Crops                : %d (%d minor, %d major)\n",
            nrow(mapping),
            sum(mapping$status_500k == "minor"),
            sum(mapping$status_500k == "major")))
cat(sprintf("Pesticide obs.       : %s country-crop-years\n",
            format(nrow(intensity), big.mark = ",")))

dir.create("figures", showWarnings = FALSE)

# ---- Chart 1: acreage trend by minor / major -----------------------------

acreage_trend <- crop_panel |>
  filter(area_ha > 0, year <= 2023) |>
  group_by(minor_major, year) |>
  summarise(total_area_ha = sum(area_ha), .groups = "drop")

p1 <- ggplot(acreage_trend,
             aes(x = year, y = total_area_ha / 1e6,
                 colour = minor_major)) +
  geom_line(linewidth = 1) +
  geom_point(size = 1.6) +
  facet_wrap(~minor_major, scales = "free_y") +
  scale_y_continuous(labels = label_number(suffix = " M ha")) +
  labs(title = "Reported crop area in the EU27, minor vs major crops",
       subtitle = "Minor = EU27 mean area 2019-2023 below 500,000 ha",
       x = NULL, y = "Total reported area", colour = NULL) +
  theme_minimal(base_size = 12) +
  theme(legend.position = "none")

ggsave("figures/r_acreage_trend.png", p1, width = 9, height = 4.5,
       dpi = 200)
print(p1)

# ---- Chart 2: fastest acreage decline 2010 to 2023 -----------------------

eu_area <- crop_panel |>
  filter(area_ha > 0) |>
  group_by(crop_code, crop_name, minor_major, year) |>
  summarise(area_ha = sum(area_ha), .groups = "drop")

decline <- eu_area |>
  filter(year %in% c(2010, 2023)) |>
  tidyr::pivot_wider(names_from = year, values_from = area_ha,
                     names_prefix = "area_") |>
  filter(area_2010 > 20000) |>
  mutate(change_pct = 100 * (area_2023 / area_2010 - 1)) |>
  arrange(change_pct) |>
  slice_head(n = 12)

cat("\nFastest acreage decline 2010 -> 2023 (EU total):\n")
print(decline |>
        select(crop_name, minor_major, area_2010, area_2023,
               change_pct) |>
        mutate(change_pct = round(change_pct, 1)))

p2 <- ggplot(decline,
             aes(x = change_pct,
                 y = reorder(crop_name, change_pct),
                 fill = minor_major)) +
  geom_col() +
  geom_vline(xintercept = 0, colour = "grey40") +
  labs(title = "Fastest acreage decline, 2010 to 2023",
       subtitle = "EU27 total reported area; 2010 area above 20,000 ha",
       x = "Change (%)", y = NULL, fill = NULL) +
  theme_minimal(base_size = 12)

ggsave("figures/r_acreage_decline.png", p2, width = 9, height = 5,
       dpi = 200)
print(p2)

# ---- Chart 3: pesticide intensity by crop --------------------------------
# Intensity = total kg active substance (six top groups summed) divided
# by crop area. Treated hectares are not summed across groups, because
# the same hectare can receive several groups. Area >= 1,000 ha only,
# for a stable figure. Pesticide reporting is sparse: countries report
# in different years, so this is a median of reported observations,
# not an EU average for one year.

intensity_by_crop <- intensity |>
  filter(!is.na(kg_per_crop_ha), area_ha >= 1000) |>
  group_by(crop_name, minor_major) |>
  summarise(observations = n(),
            median_kg_ha = median(kg_per_crop_ha),
            .groups = "drop") |>
  filter(observations >= 5) |>
  arrange(desc(median_kg_ha))

cat("\nMedian pesticide intensity (kg active substance per crop ha):\n")
print(intensity_by_crop |> mutate(median_kg_ha = round(median_kg_ha, 2)))

p3 <- ggplot(intensity_by_crop,
             aes(x = median_kg_ha,
                 y = reorder(crop_name, median_kg_ha),
                 fill = minor_major)) +
  geom_col() +
  labs(title = "Pesticide intensity by crop",
       subtitle = paste("Median kg active substance per crop hectare;",
                        "reported observations only, area >= 1,000 ha"),
       x = "Median kg per crop hectare", y = NULL, fill = NULL) +
  theme_minimal(base_size = 12)

ggsave("figures/r_pesticide_intensity.png", p3, width = 9, height = 7,
       dpi = 200)
print(p3)

# ---- Chart 4: minor vs major intensity distribution ----------------------

usable <- intensity |>
  filter(!is.na(kg_per_crop_ha), area_ha >= 1000)

cat(sprintf(
  "\nMedian intensity, minor crops: %.2f kg/ha (n = %d)\n",
  median(usable$kg_per_crop_ha[usable$minor_major == "minor"]),
  sum(usable$minor_major == "minor")))
cat(sprintf(
  "Median intensity, major crops: %.2f kg/ha (n = %d)\n",
  median(usable$kg_per_crop_ha[usable$minor_major == "major"]),
  sum(usable$minor_major == "major")))

p4 <- ggplot(usable, aes(x = minor_major, y = kg_per_crop_ha,
                         fill = minor_major)) +
  geom_boxplot(outlier.alpha = 0.35) +
  scale_y_log10(labels = label_number()) +
  labs(title = "Pesticide intensity: minor vs major crops",
       subtitle = "Each point is one reported country-crop-year",
       x = NULL, y = "kg active substance per crop hectare (log scale)",
       fill = NULL) +
  theme_minimal(base_size = 12) +
  theme(legend.position = "none")

ggsave("figures/r_intensity_minor_major.png", p4, width = 7, height = 5,
       dpi = 200)
print(p4)

cat("\nDone. Charts saved in figures/ with the r_ prefix.\n")
