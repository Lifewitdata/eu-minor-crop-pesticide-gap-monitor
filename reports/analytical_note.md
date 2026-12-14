# Analytical Note: EU Minor Crop Acreage and Pesticide Intensity

**Prepared for:** stakeholder discussion (MUCF-style minor-use work)
**Data:** EUROSTAT `apro_cpsh1` (crop production, EU standard humidity)
and `aei_pestuse` (pesticide use), accessed 2026-12-14
**Scope:** EU27, 50 selected crops, 2010-2024 (trends to 2023)

## Summary

Minor crops in this monitor are the 38 of 50 selected crops whose EU27
mean area 2019-2023 is below 500,000 ha. Their total reported area fell
from 4.56 million ha in 2010 to 4.26 million ha in 2023 (-6.6%), while
the 12 major comparator crops grew from 64.08 to 67.01 million ha
(+4.6%). Pesticide intensity is materially higher on minor crops:
median 3.21 kg active substance per crop hectare against 1.70 kg/ha on
major crops. The combination — small, shrinking or concentrated
acreage with high plant-protection intensity — is where minor-use gaps
bite hardest, and it is visible crop by crop in the data.

## Findings

**1. The minor-crop decline is late, not steady.** The linear trend in
total minor area is not significant (p = 0.86); area rose through much
of the 2010s and fell in 2022-2023. Stakeholders should watch the next
two reporting years before treating the decline as structural, but the
endpoint gap against major crops is real.

**2. Declines concentrate in specific crops.** Tobacco (-65.9%),
peaches (-29.5%), oranges (-28.8%), rice (-26.3%), cucumbers (-24.6%),
cabbages (-23.7%), strawberries (-22.2%) and pears (-21.5%) lost the
most EU area between 2010 and 2023. Garlic (+43.4%), hazelnuts
(+35.9%), kiwis (+31.2%), courgettes (+26.6%) and asparagus (+21.2%)
grew, as did pulses. Two series — olives and mushrooms — contain
reporting breaks and are excluded from these headlines.

**3. High intensity sits on minor fruit and hops.** Median intensity
(at least 5 reported country-crop-years, area at least 1,000 ha):
pears 19.51 kg/ha, peppers 17.81, grapes 15.76, apples 13.00, cherries
12.03, hops 11.12, apricots 9.04. Cereals and pulses sit below
1.2 kg/ha. The minor-vs-major difference is statistically clear
(Mann-Whitney p = 7.8e-09) and intensity falls weakly as plantings get
bigger (Spearman rho = -0.11, p = 0.006). No causal reading is offered:
pest pressure, crop biology and reporting practice all sit inside
these numbers.

**4. Concentration multiplies gap risk.** One country holds 70.1% of
EU hazelnut area (Italy), 67.7% of raspberries (Poland), 67.0% of hops
(Germany) and 60.2% of rice (Italy) in 2023. A single national
authorisation gap in those countries is an EU-level supply problem.

**5. Similar crops cluster cleanly.** K-Means over size, trend,
intensity and coverage separates a small high-intensity fruit cluster
(peppers, pears, cherries, apples, grapes) from large low-intensity
field crops and mid-size vegetables. Cluster neighbours are a practical
starting point for extrapolation discussions, subject to expert review.

## Data-quality caveats

- Pesticide reporting is sparse and staggered by country: 873
  country-crop-years spread over 2010-2024, with no single EU year.
  Intensity figures are medians over reported observations (592 usable
  at area at least 1,000 ha), always with counts.
- Area is reported in thousand hectares; tiny plantings round to 0.0.
  Intensity is suppressed below 100 ha and implied yield below
  1,000 ha.
- Mean area coverage improved from 61.7% (2010) to 72.4% (2023) of
  countries per crop, but climate-bound crops are legitimately
  reported by few countries.
- Minor/major status is an EU-level area proxy. Six crops (including
  apples at 482,804 ha) change status at a 200,000 ha threshold, and
  MUCF's national classification can differ from both.
- Public EUROSTAT data only. EUMUDA and national gap inventories were
  not accessed.

## Recommendations

1. Prioritise gap work where high intensity meets small or concentrated
   acreage: pears, peppers, cherries, hops and apples first.
2. Treat tobacco, peaches, oranges and rice as structural-decline
   watches; confirm with 2024-2025 data before long-horizon decisions.
3. Publish observation counts beside every intensity figure and map,
   and flag the olive and mushroom series breaks in any reuse.
4. Replace the EU-level minor/major proxy with national MUCF status
   when EUMUDA or national inventories are available, and re-run the
   same pipeline — the mapping table is built for that swap.
5. Keep the forecast baseline discipline: on 2020-2023 a naive
   forecast (MAE 0.121 M ha) beat a linear trend (0.207 M ha) for
   total minor area, so outlooks should be published as bands with the
   baseline shown.
