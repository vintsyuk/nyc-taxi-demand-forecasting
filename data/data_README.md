# Data

This folder contains the source datasets and locally generated intermediate files used by the NYC Yellow Taxi demand forecasting project.

The raw trip and weather files are not committed to this repository because of their size. Download the source files from the official providers and place them in the folder structure below before running the preparation notebooks and scripts.

## 1. Expected folder structure

```text
data/
├── original_data_nyc_taxi/
│   ├── yellow_tripdata_2025-01.parquet
│   ├── yellow_tripdata_2025-02.parquet
│   ├── yellow_tripdata_2025-03.parquet
│   ├── yellow_tripdata_2025-04.parquet
│   ├── yellow_tripdata_2025-05.parquet
│   └── yellow_tripdata_2025-01_to_05_merged.parquet  # generated
│
├── original_data_weather/
│   ├── CPark_GHCNh_USW00094728_2025.psv
│   ├── JFK_GHCNh_USW00094789_2025.psv
│   ├── La_guard_GHCNh_USW00014732_2025.psv
│   ├── nyc_weather_hourly_2025_jan_may.csv            # generated
│   └── nyc_weather_hourly_2025_jan_may.parquet        # generated
│
├── taxi_zones/
│   ├── taxi_zone_lookup.csv
│   └── taxi_zones/
│       ├── taxi_zones.shp
│       ├── taxi_zones.shx
│       ├── taxi_zones.dbf
│       ├── taxi_zones.prj
│       └── taxi_zones.cpg
│
└── processed/
    └── # Optional intermediate datasets created during analysis
```

Keep all shapefile components (`.shp`, `.shx`, `.dbf`, `.prj`, and `.cpg`) together. The `.shp` file alone is not sufficient.

## 2. Source datasets

### NYC Yellow Taxi trip records

**Provider:** New York City Taxi and Limousine Commission (TLC)

**Period used:** January–May 2025

**Files required:** Five monthly Yellow Taxi trip-record files in Parquet format, one for each month from January through May 2025.

**Download:** [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

The project uses the pickup timestamp (`tpep_pickup_datetime`) and pickup taxi-zone identifier (`PULocationID`) to construct hourly citywide and borough-level demand. The original monthly files contain trip-level records; the project aggregates these records into hourly pickup counts for modelling.

### NOAA hourly weather observations

**Provider:** NOAA National Centers for Environmental Information (NCEI)

**Dataset:** Global Historical Climatology Network hourly (GHCNh)

**Period used:** January–May 2025

**Stations used:**
- Central Park — `USW00094728`
- John F. Kennedy International Airport (JFK) — `USW00094789`
- LaGuardia Airport — `USW00014732`

**Download and dataset information:** [NOAA GHCNh](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly)

The preparation notebook expects the three station files in pipe-separated (`.psv`) format. It extracts temperature, precipitation, wind speed and visibility, converts the observations to hourly values, and combines the stations into one weather dataset.

Hourly aggregation in the preparation notebook:
- Temperature, wind speed and visibility: hourly mean.
- Precipitation: hourly maximum.

The notebook creates a continuous hourly UTC index for the requested period. Missing temperature, wind-speed and visibility values are imputed using the mean of the corresponding station-specific column; missing precipitation values are filled with zero. The resulting dataset contains 12 station-specific weather columns (four variables for each of three stations).

**Timestamp and units note:** The preparation notebook parses NOAA's `DATE` field as UTC so the weather data can be aligned with the project's UTC demand index. Confirm this convention against the metadata for the exact downloaded NOAA product before reusing the workflow. Measurement units are retained as supplied by GHCNh; consult NOAA's element documentation before interpreting or converting values.

### Taxi-zone geography and lookup

The geographical analysis uses:
- `taxi_zone_lookup.csv` to map `LocationID` values to borough and zone names.
- The NYC taxi-zone shapefile to draw the zone polygons used in the maps.

These files are available through the TLC trip-record data resources: [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).

The lookup table and shapefile serve different purposes: the lookup provides readable zone and borough labels, while the shapefile provides the geographic boundaries. Keep their `LocationID` values available for joining.

## 3. Data preparation workflow

The project prepares the modelling inputs in two main steps.

| Step | Preparation file | Input | Output |
|---|---|---|---|
| 1 | `src/merge_yellow_taxi_files.py` | Five monthly Yellow Taxi Parquet files | `yellow_tripdata_2025-01_to_05_merged.parquet` |
| 2 | `notebooks/00_weather_data_preparation.ipynb` | Three NOAA station `.psv` files | `nyc_weather_hourly_2025_jan_may.csv` and `.parquet` |

The taxi merge script uses DuckDB to combine the five monthly files, align any differing schemas by column name, retain the trip records and columns, and sort the output by pickup datetime.

The weather preparation notebook processes each station separately, aggregates the selected measurements to hourly frequency, applies the documented missing-value treatment, and exports CSV and Parquet versions.

The modelling notebooks then use the prepared taxi and weather datasets. Weather and demand observations are aligned by their UTC hourly timestamps rather than by row position.

## 4. Running the preparation files

1. Download the five monthly Yellow Taxi Parquet files and place them in `data/original_data_nyc_taxi/`.
2. Run `src/merge_yellow_taxi_files.py` to generate the merged taxi Parquet file.
3. Download the three NOAA GHCNh station files and place them in `data/original_data_weather/`.
4. Run `notebooks/00_weather_data_preparation.ipynb` to generate the hourly weather CSV and Parquet files.
5. Keep the taxi-zone lookup and all shapefile components under `data/taxi_zones/`.
6. Run the modelling notebooks after confirming that their input paths point to these locations.

**Path configuration:** The preparation files may need their `DATA_DIR` and output paths adjusted to match this repository structure. In particular, the taxi merge script initially looks for its five monthly input files in the same directory as the script, while the weather notebook initially looks for its `.psv` files in its working directory. Update those paths after moving the files into the folders shown above.

## 5. Data and reproducibility notes

- Raw source files and large generated Parquet files are intentionally excluded from GitHub.
- The monthly taxi files can be downloaded again from TLC; the merged file is reproducible by running the taxi merge script.
- The hourly weather files can be regenerated from the three NOAA station files using the weather preparation notebook.
- Do not assume that a missing taxi record always means zero demand without checking the hourly time coverage and data completeness.
- The weather imputation and timestamp conventions described above are part of the current preparation workflow and should be considered when reproducing or extending the analysis.
