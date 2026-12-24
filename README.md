# City Service Request Analytics (NYC 311)

Offline analysis of NYC 311 service requests: what was reported, which agencies handled the requests and how closure times vary. See `DATA_SOURCE.md` for the data slice.

## Setup (Windows, Python 3.11+)
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Put the exported CSV at `data/NYC_311.csv`.

## Run
From the project root:
```
python src/analysis_plots.py --input data/NYC_311.csv --output-dir outputs
```

### Filtering examples
A separate output folder keeps the full results from being overwritten.
```
python src/analysis_plots.py --input data/NYC_311.csv --output-dir outputs/hpd --agency HPD
python src/analysis_plots.py --input data/NYC_311.csv --output-dir outputs/noise --complaint-type Noise
```
Other options: `--start-date`, `--end-date` (YYYY-MM-DD), `--limit`, `--cap-hours` (histogram cap, default 200).

## Outputs
- `csv/summary_report.md`: summary report
- `csv/summary_metrics.csv`: counts by complaint type, agency, borough, day and status
- `csv/data_quality_issues.csv`: duplicate IDs, malformed timestamps, negative closure times
- `csv/closure_by_borough.csv`: median closure time by borough
- `plots/`: charts (PNG)

## Code structure
| File | Role |
|---|---|
| `src/models.py` | `ServiceRequest` class and closure time calculation |
| `src/loader.py` | CSV reading, date parsing, malformed timestamp logging |
| `src/analysis_oop.py` | Filtering, quality checks, statistics, exports |
| `src/analysis_plots.py` | Charts and main entry point |

## Limitations
- Closure times only include requests with a valid closed date, so boroughs with many open requests may look faster than they are.
- Timestamps have no time zone. Requests spanning a daylight saving change can be off by one hour.