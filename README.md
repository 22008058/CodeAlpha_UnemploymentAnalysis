# India Unemployment Analysis (May 2019 – June 2020)

## Overview

This project explores unemployment trends across India between May 2019 and
June 2020, with particular attention to labour-market changes during the
COVID-19 lockdown period.

The Python analysis cleans the included dataset, compares rural and urban
unemployment, examines state-level differences, and visualises changes over
time.

## Objectives

- Analyse national unemployment trends over time.
- Compare rural and urban unemployment rates.
- Examine state-level unemployment differences.
- Investigate changes in employment during the first COVID-19 lockdown.
- Identify missing observations and potential data anomalies.

## Technologies

- Python
- Pandas
- NumPy
- Matplotlib

## Project structure

```text
Unemployment-Analysis/
├── Unemployment in India.csv
├── outputs/
│   ├── 01_national_trend.png
│   ├── 02_state_impact.png
│   ├── 03_state_heatmap.png
│   ├── 04_precovid_months.png
│   └── state_covid_impact.csv
├── unemployment_analysis.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Setup

Use Python 3.9 or newer, then install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Run

From the project directory, run:

```powershell
python unemployment_analysis.py
```

By default, the script reads `Unemployment in India.csv` beside the script and
writes results to `outputs/`. You can optionally provide a CSV path and an
output directory:

```powershell
python unemployment_analysis.py "path\to\data.csv" "path\to\results"
```

## Key findings

- The dataset contains 740 usable records after 28 blank rows were removed.
- The analysis covers 28 states and 14 months, from May 2019 to June 2020.
- The national unemployment rate increased from 8.7% in March 2020 to 24.2% in
  April 2020.
- Estimated employment declined from 390.9 million in March 2020 to 269.4
  million in April 2020.
- In May 2020, the unemployment rate was 25.9% in urban areas and 22.6% in
  rural areas.
- National employment and unemployment indicators showed partial recovery by
  June 2020.

## Visualisations

1. [National unemployment and employment trends](outputs/01_national_trend.png)
2. [State-level unemployment impact](outputs/02_state_impact.png)
3. [Monthly unemployment heatmap](outputs/03_state_heatmap.png)
4. [Pre-COVID monthly variation](outputs/04_precovid_months.png)

The analysis also writes state-level comparison data to
`outputs/state_covid_impact.csv`.

## Reading the charts and data limitations

- The lockdown began on 25 March 2020. The marker is shown against monthly
  observations, so March is not a full-month lockdown observation.
- State comparisons use the April–May average only when both months are
  available. Chandigarh has neither month, and Jammu & Kashmir is missing
  April; both are excluded from that comparison.
- Puducherry's reported April–May average is about 75.4%, followed by 4.6% in
  June. Its March–June area-level source observations are printed by the script.
  Treat this abrupt, unverified spike cautiously and validate the source
  before interpreting it; it should not be generalized to other states.
- The heatmap's colour scale is capped at 50%; higher values share the cap
  colour. This cap affects the heatmap colours, not the state comparison or
  exported CSV values.
- The pre-COVID chart covers ten months and describes monthly variation only;
  it does not establish a recurring seasonal pattern.
- State-area monthly series have missing observations, so analyses that do not
  require complete coverage may use the available observations.

## Conclusion

The analysis shows a sharp deterioration in India's labour-market indicators
between March and April 2020, followed by partial recovery by June. The results
also demonstrate the importance of checking missing data and unusual
observations before drawing conclusions from regional comparisons.

## Author

**Phumlani Mbatha**

BSc Computer Science and Mathematics
