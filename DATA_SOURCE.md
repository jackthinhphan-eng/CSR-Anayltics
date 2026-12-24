# Data Source

## Dataset
- **Name:** 311 Service Requests from 2020 to Present
- **Publisher:** NYC Open Data
- **Dataset ID:** erm2-nwe9
- **Link:** https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9/about_data

## Portal filters used
| Field | Condition |
|---|---|
| Created Date | from [START DATE] to [END DATE] |
| Borough | [borough name, or "no filter"] |
| Other filters | [list them, or "none"] |

## Export
- **Format:** CSV
- **File:** `data/NYC_311.csv`

The dataset is updated daily, so a new export with the same filters may give slightly different results.
The CSV is not committed to Git because of its size. To reproduce, apply the filters above, export as CSV and save it to `data/NYC_311.csv`.

## Screenshot of the filters