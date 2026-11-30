# Whose Data Define the Drug Problem?

Code, data, and results for:

> Richardson, H. N. *Whose Data Define the Drug Problem? Enforcement Records, Public-Health Indicators, and Drug-Policy Resource Allocation in Alabama Counties.* Manuscript in preparation (co-authors to be confirmed).

This repository supports Paper 3 (State scale) of the dissertation *Geographic Approaches to Intelligence-Based Law Enforcement Resource Allocation Across Spatial Scales* (Richardson, The University of Alabama, 2027).

## What the study does

Using county data for Alabama in 2019, the study asks how the choice of data source shapes what counts as the drug problem and where resources would go:

1. **Data pedigree.** Each health and law-enforcement county data profile is scored with a data-pedigree rubric (provenance, definition, geography, time, completeness, and related dimensions; rubric v3.1), and a Pedigree Index and tier are assigned with robustness checks.
2. **Observability and divergence.** Suppression and missingness are mapped, enforcement records (drug arrests) are compared with health indicators (overdose deaths, emergency department visits, EMS responses, poison-center exposures, Medicaid/BCBSAL records, SUD treatment), and the gap between them is related to urban–rural and socioeconomic characteristics (Spearman correlations with Benjamini–Hochberg adjustment, empirical Bayes smoothing, Moran's I, and spatial error models).
3. **Same model, different lens.** A maximal covering location problem (MCLP) with a location set covering companion is solved under an enforcement lens (drug task forces, demand = arrests) and public-health lenses (treatment and overdose response, demand = ER visits or SUD treatment), for counts and rates, budgets of p = 1–13, and drive-time standards of 30, 45, and 60 minutes (252 scenarios, Gurobi 13.0.1). Existing networks (Alabama Drug Enforcement Task Force divisions and opioid treatment programs) are scored under both lenses.

## Repository layout

| Folder | Contents |
|---|---|
| `data/cdr_county_2019/` | County extracts for 2019 from the Alabama Drug Use Central Data Repository (arrests by drug type, overdose deaths, ER visits, EMS incidents, APIC exposures, Medicaid/BCBSAL measures, SUD treatment) |
| `data/cdr_multi_year/` | Multi-year county series used for context and stability checks |
| `data/census_context/` | ACS county covariates (poverty, income, education, unemployment, insurance, housing, race, age/sex, establishments) and the NCHS urban–rural classification |
| `data/facilities/` | Opioid treatment program list and Census-geocoded locations; 2019 N-SSATS Alabama profile values; ADETF regional division for each county |
| `data/frozen_set/` | Manifest, field dictionary, county FIPS table, and README for the frozen dataset used in the analysis (Nov 5, 2026) |
| `data/al_cenpop2020.csv` | 2020 Census centers of population for the 67 counties (demand points and candidate sites) |
| `pedigree/` | Pedigree rubric (v3.1) and scoring workbooks |
| `results/` | County join table (67 counties, GEOID), county-to-county drive-time OD matrix, pedigree scores and comparison, health–enforcement comparison, divergence correlates, MCLP/LSCP results, and the sensitivity-check log |
| `scripts/` | `State_Lens_Allocation.py` (MCLP/LSCP under each lens), `State_RQ3_Divergence_Correlates.py`, `Paper3_Sensitivity_Checks.py`, and map scripts in `scripts/maps/` |
| `figures/` | Manuscript figures |

## Data sources

All health and arrest county data come from the **Alabama Drug Use Central Data Repository (CDR)**, https://druguse.alabama.gov, which identifies the issuing agency for each dataset: CDC WONDER (deaths), CDC NSSP (ER visits), the Alabama Department of Public Health EMS database, the Alabama Poison Information Center (APIC), Alabama Medicaid and Blue Cross Blue Shield of Alabama, the Alabama Department of Mental Health (SUD treatment), and the Alabama Statistical Analysis Center (arrests). Small counts are suppressed at the source; suppression is treated explicitly in the analysis.

Other sources: U.S. Census Bureau American Community Survey 5-year estimates and 2020 centers of population; NCHS Urban–Rural Classification Scheme for Counties; SAMHSA 2019 N-SSATS Alabama State Profile; an opioid treatment program list geocoded with the Census Geocoder; county drive times from the ArcGIS Online origin–destination cost matrix service.

**Not included:** the 2023–2024 Alabama Drug Enforcement Task Force memorandum of understanding, which is not a public document. Only the county-to-division assignment needed to reproduce the analysis is provided; it describes regional boundaries, not agency participation, staffing, or activity.

## Reproducing the results

```bash
pip install -r requirements.txt
python scripts/State_RQ3_Divergence_Correlates.py
python scripts/State_Lens_Allocation.py        # requires gurobipy and a Gurobi license
python scripts/Paper3_Sensitivity_Checks.py
```

Run the scripts from the repository root. The drive-time matrix (`results/Alabama_County_OD_DriveTime.csv`) was generated in ArcGIS Online and is provided so that the allocation can be rerun without network access. The map scripts also expect Natural Earth boundaries and the TIGER/Line 2023 primary roads under `data/raw/`.

## Software

Python 3 with NumPy, pandas, SciPy, GeoPandas, statsmodels, PySAL (`libpysal`, `esda`, `spreg`), Matplotlib, and `gurobipy`; Gurobi 13.0.1; ArcGIS Online (OD cost matrix).

## License

Code is released under the MIT License (see `LICENSE`). Derived data, scores, results, and figures are released under CC BY 4.0. Source extracts remain subject to the terms of the issuing agencies and the CDR.

## Contact

Hailey N. Richardson, Laboratory for Location Science, Department of Geography and the Environment, The University of Alabama.
