# Exact datasets used and Alabama county join tables

Prepared November 5, 2026. Intended destination: C:\Users\hnric\Box\Drug_State_Pedigree\Exact_Datasets_Used_2026-11-05. Current session could not write to that Box directory. This folder is the complete prepared copy to move there.

## Contents
- 01_Exact_Source_Files: 46 byte-identical original files used in the pedigree assessment/comparison. Original relative paths are preserved. An arrest file inside Healthcare remains law enforcement; see the manifest Domain column.
- 02_Assessment_References: baseline scored rubric workbook/report and latest independent audit/domain comparison outputs. These are reference products, not additional independent datasets.
- 03_County_Join: editable workbook, main 2019 CSV, separate undated/pooled enforcement CSV, field dictionary, cell evidence, FIPS crosswalk and schema.ini.
- Exact_Source_Manifest.csv: original paths, copy paths, domain assignments, county-table usage and SHA-256 fingerprints. Every copied source hash was verified.

## Join to your county map
1. Add Alabama_County_Comparison_2019.csv or the workbook County_2019 sheet as a table. Both have exactly 67 unique county rows and one header row.
2. Join map GEOID (five-character text) to table GEOID. If the map uses a numeric FIPS field, join to FIPS_NUM instead. Do not join FIPS_NUM to text GEOID.
3. Keep GEOID as text, including the leading 0. STATEFP and COUNTYFP are text too. schema.ini provides explicit CSV field types for software that supports it. Prefer the workbook if your CSV importer drops leading zeros.
4. Check that all 67 Alabama county polygons match once. FIPS keys establish a table join, not boundary-vintage or positional validation. No shapefile was supplied for a live join test.
5. Use status fields when mapping. Blank numeric values mean unavailable, suppressed or absent; they are not zero. NUMERIC and ZERO are observed values; SUPP_LT10 is explicit suppression; BLOCK_LT10 is a blank within a county-block threshold annotation; ABSENT is a missing county row. Rates have their own availability status.

## Arrest documentation note
The researcher states that the documentation calls these records arrests. This label is retained. Whether they count arrest events, charges or unique people remains unverified. D18 has a 2019 filename but no year field; D26 has an explicit 2019 column and a conflicting drug-deaths source label. Among overlapping numeric counties, D18 and D26 agree in 66 counties and disagree in 0. They must not be added together as independent measures. D18 lacks Hale County; D26 also has no numeric 2019 value for Hale. Both remain blank. No missing D18 value was filled from D26.

## Temporal and measurement limits
Main table YEAR=2019 is the target. arr_year_note exposes the provisional D18 date. D26 Population Adjusted values and the D28 prescription rate retain unverified units/denominators. Source death rates are per 100,000; EMS, ER, treatment and insured overdose rates use their recorded per-1,000 scale. Do not compare unlike rate scales or populations. No source rates were replaced and no new arrest/population rate was calculated. County attribution remains unresolved for several measures. Population, events, visits, claims, prescriptions, treatment measures and arrests are different constructs.

Enforcement_Undated_and_Pooled.csv is separately joinable, but D39 has no established year and D25 is labeled 2014-2019 only by filename with unit/averaging unresolved. They were not inserted into the 2019 table or summed across offense categories.

## FIPS reference
County names and five-character identifiers were checked against the U.S. Census Bureau reference: https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt (accessed November 5, 2026). This is a geographic key lookup, not a source of 2019 health/arrest values.
