# NYC 311 Summary Report

- **Input file:** `NYC_311.csv`
- **Total records analyzed:** 57417
- **Duplicate Unique IDs:** 0
- **Malformed timestamps:** 0
- **Negative closure durations:** 53
- **Status cross-check:** 57417 == 57417

## Status Breakdown
- Closed: 52428
- Open: 2596
- Missing: 0
- Other: 2393

## Daily Counts
- 2026-10-27: 11734
- 2026-10-28: 11834
- 2026-10-29: 11448
- 2026-10-30: 11412
- 2026-10-31: 10989

## Top 5 Complaint Types
- Illegal Parking: 10317
- Noise - Residential: 6057
- HEAT/HOT WATER: 4188
- Blocked Driveway: 2960
- Noise - Street/Sidewalk: 2513

## Top 5 Responding Agencies
- NYPD: 26491
- HPD: 12852
- DSNY: 4662
- DOT: 3613
- DEP: 3058

## Closure Time Statistics (Hours)
- Valid pairs: 52873 | Mean: 81.31 | Median: 5.36 | Std: 180.51 | P90: 239.88 | Min: 0.00 | Max: 1231.07

## Median Closure Time by Borough (Hours)
- Unspecified: 50.07 (n=30)
- BRONX: 14.33 (n=9780)
- STATEN ISLAND: 7.88 (n=1955)
- MANHATTAN: 5.26 (n=11698)
- BROOKLYN: 4.46 (n=17370)
- QUEENS: 4.01 (n=12040)

## Sample Records (First 10 for Manual Verification)
| Unique Key | Agency | Complaint Type | Borough | Status | Closure (h) |
|---|---|---|---|---|---|
| 70956912 | NYPD | Noise - Residential | BROOKLYN | Closed | 0.74 |
| 70964868 | HPD | HEAT/HOT WATER | MANHATTAN | Closed | 33.31 |
| 70966136 | NYPD | Noise - Residential | MANHATTAN | Closed | 1.57 |
| 70964782 | HPD | PAINT/PLASTER | MANHATTAN | Closed | 537.97 |
| 70964601 | NYPD | Noise - Residential | BROOKLYN | Closed | 0.06 |
| 70956934 | NYPD | Illegal Parking | BROOKLYN | Closed | 42.29 |
| 70964437 | NYPD | Noise - Commercial | BROOKLYN | Closed | 0.61 |
| 70964548 | NYPD | Noise - Residential | BROOKLYN | Closed | 1.10 |
| 70959142 | NYPD | Blocked Driveway | QUEENS | Closed | 42.24 |
| 70965788 | NYPD | Noise - Street/Sidewalk | BRONX | Closed | 0.34 |
