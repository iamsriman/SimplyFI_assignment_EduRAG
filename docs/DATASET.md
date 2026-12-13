# Historical AISHE data

The supplied CSVs correspond to seven tables in the [Measure of India AISHE download guide](https://measure.thisindianlife.today/guides/aishe/#download). The guide identifies the Ministry of Education, Department of Higher Education, via MoSPI eSankhyiki. Its five survey rounds match the five April 1 dates in each local file. April 1, 2017 maps to 2017-18 and April 1, 2021 maps to 2021-22. The first column is a date and each other column names a series. There is no year column to unpivot separately. These are historical figures. The files contain no embedded source URL, license or independently verifiable download timestamp. The guide is the cited provenance, and local SHA-256 values in [the manifest](../reports/ingestion.json) identify the actual bytes.

| File under data/raw | Series | Raw rows | Cells | Blank | Repeated | Unique accepted | Dimensions and units |
|---|---:|---:|---:|---:|---:|---:|---|
| aishe-states-enrolment.csv | 999 | 5 | 4,995 | 128 | 0 | 4,867 | Estimated enrolments by level and gender |
| aishe-states-institutions.csv | 71 | 5 | 355 | 5 | 0 | 350 | Universities and colleges, counts |
| aishe-states-ger.csv | 408 | 5 | 2,040 | 30 | 0 | 2,010 | Gross enrolment ratio as percentage by category and gender, gender parity index by category |
| aishe-states-teachers.csv | 777 | 5 | 3,885 | 61 | 0 | 3,824 | Teacher counts by rank and gender |
| aishe-ptr.csv | 222 | 5 | 1,110 | 24 | 0 | 1,086 | Pupils per teacher by institutional scope and attendance mode |
| aishe-states-social.csv | 444 | 5 | 2,220 | 24 | 549 | 1,647 | Estimated enrolments by social category and gender |
| aishe-headline.csv | 7 | 5 | 35 | 0 | 35 | 0 | National counts, GER, GPI and PTR already in detail tables |
| **Total** | **2,928** | **35** | **14,640** | **272** | **584** | **13,784** | **94.153% unique acceptance** |

The six detailed files each reference 37 geography labels including All India. Some state-series combinations do not have columns. Blank cells have a separate missing status. All inputs decoded as UTF-8. Date and series text are retained, values parse as decimal numerics, and missing fields remain missing. Enrolments count registrations and can include fractional estimates. The GER denominator is the population aged 18–23. GPI is an index. PTR is a rate. Neither is a percentage.

## Audit trail

The canonical key contains indicator, geography, year and all applicable subgroup dimensions. The loader maps national headlines to their detailed totals. All-categories social enrolments repeat the all-levels counts. Identical facts retain a link to the accepted ID in [the exception ledger](../reports/quarantine.json). Missing measurements are excluded from both indexes. Numeric zero remains a measurement. This run found zero conflicting keys, malformed numbers or invalid metadata. The independent audit identified 42 large ratios and 41 gender-total discrepancies. These are inspection flags. Published values were preserved, including rounding differences. No automatic repairs were made.

Source rows and series columns use one-based CSV coordinates including the header and date column. The ID a1-6-53 is the institutions table, row 6, column 53. Its Kerala college count is 1463 in 2021-22. Raw names and values, including the middle-dot geography separator, remain inspectable. ID prefixes are defined by the fixed FILES order, independent of directory order.

The guide’s [attribution notes](https://measure.thisindianlife.today/guides/aishe/) distinguish its text and charts from source datasets, which retain upstream terms. No separate grant for public redistribution was established. Keep the supplied data private to the assignment and check the source terms before sharing externally.
