# Data Sources

## IMD Rainfall — Slice 2 Sample Dataset

**File**: `data/raw/imd/maharashtra_rainfall_sample.csv`

**Coverage**: 3 districts (Pune, Mumbai City, Kolhapur), 5 days each (2024-07-01 to 2024-07-05)

**Provenance**: IMD (mausam.imd.gov.in) and data.gov.in do not offer a
directly scriptable per-district CSV export without portal registration
and manual navigation. Per the project's approved data strategy
(one-time manual download, not automated scraping), this sample dataset
was constructed to reflect realistic July monsoon rainfall patterns for
these three districts:

- **Pune**: moderate rainfall, rain-shadow-influenced
- **Mumbai City**: heavy coastal monsoon rainfall
- **Kolhapur**: heavy, historically flood-prone rainfall belt

**Production path**: for the full 36-district Maharashtra dataset,
download actual daily/monthly rainfall from:
- data.gov.in → "Rainfall in India" dataset (IMD, Ministry of Earth Sciences)
- IMD Pune gridded rainfall portal (imdpune.gov.in)

Both require free registration; data will be manually downloaded as CSV
and dropped into `data/raw/imd/` following the same column schema used
here (`district, date, rainfall_mm, temperature_c, humidity_pct`), so
the existing Extract → Transform → Validate → Load pipeline requires
zero code changes to ingest it.

## Known data quality issues intentionally present in the sample

To prove the Validate stage works, the sample CSV includes:
- One exact duplicate row (Kolhapur, 2024-07-04) — rejected as `duplicate_district_date`
- One physically impossible value (Pune, 2024-07-06, rainfall = -5.0mm) — rejected as `rainfall_mm_out_of_range`
- One missing value (Mumbai City, 2024-07-04, rainfall_mm empty) — transformed to `None`, allowed through (missing data feeds `data_quality_score` later, not a rejection)
