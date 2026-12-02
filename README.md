# SY26-27 CCR Partner Landscape

A Streamlit app for the School District of Philadelphia's College and Career Readiness Community of Practice (CCR CoP):
the partner programs that submitted data this year, not every District partner. It reads the shared SY2627 CCR Program
Data Google Sheet (cached for 10 minutes) and shows where CoP members overlap, which district high schools have no CoP
member listed, and who could coordinate with whom.

## Screens

Built for a partner meeting: each screen carries one message, in reading order, from the left-hand agenda.

1. Where the cohort operates: the city map, navy circles sized by organizations, amber where no CoP member is listed.
2. Where partners share schools: schools with two or more organizations, and the organization pairs that share the most schools.
3. Where the gaps are: schools where students report less access to college and career activities than the high school average across their whole likely range (a 95% Wilson interval), and district high schools with no CoP member listed (tinted amber), in one table that also marks schools that did not meet the survey's response threshold; then schools with one organization.
4. Your organization: pick a CoP member to see its schools against the cohort, who else is at each, shared partners, goal areas and submission status.

Clicking a map circle or a bar opens the school card. Styling follows the SDP Strategic Partnerships dashboard design system
(Arial, sentence case, navy text, one accent blue, amber only for Watch, no green); the office lockup is in `assets/`.

## Run it locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501.

On Windows, keep the project (or at least the virtual environment) on a short path such as `C:\dev\ccr-partner-landscape`.
Deep folder trees push pyarrow's DLL path past the Windows path limit and `st.dataframe` then fails to import it.

## Where the data comes from

| Data | Source | How it updates |
|---|---|---|
| Programs, Enrollment by School and Grade, Issues | The shared Google Sheet, read through its public CSV endpoint (the sheet must stay shared as "Anyone with the link") | Every 10 minutes while the app is open, or the **Refresh data now** button in the sidebar |
| District high school list and locations | `data/district_schools.json`, built from the City of Philadelphia's public list of schools (downloaded 2026-11-12), matched by ULCS code, the district's school ID number. Alternative schools (EOP, accelerated, justice and intervention programs) are in the file but excluded from every view, since their models and students differ from what CoP programs offer; see `EXCLUDED_SETTING_PREFIX` in `ccr_data.py` | Replace the file to update |
| School enrollment | The School District's 2025-2026 Enrollment & Demographics file, "All Grades" row per school, joined into `data/district_schools.json` by ULCS code on 2026-12-02 (the City list carried the same figures for every school but The LINC) | Replace the file and re-join |
| City boundary | `data/philly_boundary.json`, simplified from the same open data | Static |
| Students' reported access to college and career activities | `data/pses_ccr_sy2526.json`, built from the SY25-26 Philly School Experience Survey enrichment files (College & Career Readiness domain, item "Learn about jobs, college, or training after high school"), with item-level respondent counts | One survey per year; replace the file |

To point the app at a different sheet, set `sheet_id` in `.streamlit/secrets.toml`:

```toml
sheet_id = "1q7qPxJAIGQBtGbj31_jmAAo5Gb1ULTJzUYticiylM90"
```

## Known data repairs

- Philadelphia Academies, Inc. rows in the shared sheet are shifted one column left (the comma in the name was read as a
  column break). `ccr_data.py` shifts them back and recovers each school name from its ULCS code.
- Rows whose grade counts are all multiples of 5 are marked with an asterisk as likely planned group sizes rather than
  counts of actual students.
- In the city dataset, a duplicate Olney row was corrected when building `district_schools.json`; its implausible
  enrollment for The LINC was replaced by the District's own figure.

## Deploy

The app has no secrets and no database, so it runs anywhere Streamlit does. On
[Streamlit Community Cloud](https://streamlit.io/cloud): push this folder to a GitHub repository, create an app, and
point it at `app.py`. `requirements.txt` is picked up automatically.

## Test the data layer

```bash
python tests/test_data.py
```

The test builds the landscape from the CSV snapshots in `tests/fixtures` (saved from the sheet on 2026-11-12) and
checks the headline figures.
