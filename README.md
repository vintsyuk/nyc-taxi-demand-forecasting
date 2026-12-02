# NYC Yellow Taxi Demand Forecasting

**Hourly demand forecasting, borough-level analysis, and operational fleet planning using New York City Yellow Taxi data.**

This project investigates a practical question: **how does taxi pickup demand change over time and across New York City, and how can historical patterns be translated into an estimate of the fleet capacity required for a given hour?**

The work combines time-series analysis, statistical modelling, gradient-boosted machine learning, weather integration, and geospatial visualisation. It moves from a citywide demand forecast to five borough-specific forecasts and finally to an operational interpretation of predicted demand.

---

## Project at a glance

| Component | Approach |
|---|---|
| Study period | January–May 2025 |
| Demand measure | Number of Yellow Taxi pickups per hour |
| Geographic levels | New York City and five boroughs |
| Statistical benchmark | SARIMAX |
| Main machine-learning model | XGBoost |
| External features | Hourly weather observations from Central Park, JFK and LaGuardia |
| Forecasting approach | Chronological evaluation; six-hour rolling-origin recursive forecasts for XGBoost |
| Spatial analysis | Taxi-zone and borough-level maps |
| Operational application | Estimated taxis required per hour |

The five boroughs analysed are Manhattan, Brooklyn, Queens, the Bronx, and Staten Island. Staten Island is retained for completeness, but its results are interpreted cautiously because its Yellow Taxi pickup volume is extremely small relative to the other boroughs.

## 1. Why this problem is more than forecasting a total

A citywide pickup total can hide substantial differences in where and when demand occurs. A forecast may be useful at the city level while still being less informative for decisions about where vehicles should be available.

This project therefore approaches the problem at three connected levels:

1. **Citywide demand:** establish the overall hourly demand pattern and build a forecasting benchmark.
2. **Geographical demand:** examine how pickups are distributed across taxi zones and boroughs.
3. **Operational interpretation:** translate borough-level pickup forecasts into an indicative number of taxis required for a selected hour.

The distinction matters: predicting the number of rides is not the same as predicting the number of vehicles needed. The latter requires an operating-capacity assumption, which is made explicit in the fleet-planning section.

## 2. Data

The analysis uses NYC Taxi and Limousine Commission (TLC) Yellow Taxi trip records for January through May 2025. Pickup timestamps and pickup location identifiers are used to construct the demand series.

The geographic analysis uses the TLC taxi-zone lookup table and taxi-zone boundary shapefile. The lookup table connects `PULocationID` to a zone and borough; the shapefile supplies the corresponding geographic boundaries.

Hourly weather observations are integrated from three stations:

- Central Park
- John F. Kennedy International Airport (JFK)
- LaGuardia Airport

The borough-level experiment assigns one of these stations to each borough using a practical, manually selected approximation:

| Borough | Assigned station |
|---|---|
| Manhattan | Central Park |
| Bronx | LaGuardia |
| Brooklyn | JFK |
| Queens | LaGuardia |
| Staten Island | Central Park |

These assignments are modelling choices, not a measured guarantee that a station perfectly represents weather throughout its borough.

**Data access and local file setup:** see [`data/README.md`](data/README.md). The original trip files are large and are not stored in this repository.

## 3. Data preparation and time handling

Trip records are aggregated into hourly pickup counts. For geographical analysis, each pickup is mapped from `PULocationID` to its borough or taxi zone.

Time handling is important in this dataset. Source pickup timestamps represent New York local time, while the modelling workflow uses a continuous UTC hourly index to align demand and weather observations. Calendar variables are derived in `America/New_York` local time so that hour-of-day and weekday patterns reflect the local operating day.

This distinction also matters around daylight-saving transitions: local clock time can skip an hour or repeat an hour, whereas the UTC timeline remains continuous. The workflow preserves a common hourly index to avoid aligning weather and demand by row position or mixing local and UTC timestamps.

Hours without recorded pickups are represented as zero in the constructed hourly series. This is an analytical assumption: it treats an absent hourly pickup record as zero observed demand, rather than as evidence of a source-data outage.

## 4. Citywide modelling

### SARIMAX benchmark

A Seasonal Autoregressive Integrated Moving Average model with exogenous structure (SARIMAX) is used as the statistical time-series benchmark. It provides a conventional approach to forecasting hourly taxi demand by modelling temporal dependencies and recurring seasonal patterns.

The selected specification is:

`SARIMAX(2, 0, 1)(1, 1, 1, 24)`

The model incorporates:
- Autoregressive terms to capture relationships with previous observations.
- A moving-average component to account for past forecast errors.
- Seasonal terms with a 24-hour period to represent daily demand patterns.
- Seasonal differencing to account for recurring hourly patterns.

SARIMAX provides a statistical reference point for assessing the feature-based machine-learning approach.

### XGBoost

XGBoost is used to model nonlinear relationships between recent demand, recurring calendar patterns, and weather conditions.

Demand-derived predictors include:

- Recent hourly lags, including daily and weekly seasonal lags.
- Rolling averages and rolling variability measures.
- Exponentially weighted moving averages.
- Calendar features such as hour, month, weekend status, and weekday indicators.
- Weather variables.

Demand-based features are constructed using past observations only, including a one-period shift before rolling calculations, to reduce the risk of target leakage.

The selected citywide XGBoost configuration uses 900 estimators, a learning rate of 0.05, maximum tree depth of 7, minimum child weight of 3, and row/column subsampling of 0.8. The model is fitted using a chronological split rather than a random train/test split.

### Forecast evaluation protocol

The final XGBoost evaluation uses a **six-hour rolling-origin recursive procedure**. Within each six-hour block, the model predicts hour by hour; predictions within that block are used to construct later lag and rolling features. At the end of the block, the observed demand for those six hours is added to the history before the next block is forecast.

This represents a periodically updated operational forecast. It is not one uninterrupted recursive forecast across the entire test period.

The SARIMAX benchmark, by contrast, was evaluated as a continuous forecast from a fixed origin over the test horizon. Because the update protocols differ, the results should be interpreted as a comparison of the implemented forecasting approaches, rather than a perfectly controlled comparison in which only the algorithm changes.

### Citywide model performance

![Comparison chart](outputs/pred_comparison_chart.png)

Both models are evaluated on the **same 721 hourly test timestamps**.

| Metric | SARIMAX | XGBoost |
|---|---:|---:|
| Test observations | 721 | 721 |
| MAE (pickups/hour) | 1,248.44 | 538.74 |
| RMSE (pickups/hour) | 1,620.67 | 762.13 |
| R² | Not reported | 0.9465 |

Additional SARIMAX error statistics:
- Mean error (bias): +540.15 pickups/hour.
- Median absolute error: 1,010.97 pickups/hour.
- Maximum absolute error: 5,569.14 pickups/hour.

The results show that XGBoost achieved substantially lower prediction errors in this experiment. Its ability to incorporate lagged demand, calendar information and weather variables provides a more flexible representation of the demand patterns observed in the dataset.

Although both models use the same test timestamps, their forecasting update protocols differ. This should be considered when interpreting the performance difference.

These figures describe the specific held-out period and forecasting protocols used in this experiment; they should not be interpreted as a guarantee of future performance.

## 5. Borough-level modelling

The geographical extension aggregates pickup demand into five separate hourly series, one for each borough. A separate XGBoost model is trained for each borough rather than using one pooled model with borough identity as an input.

This allows each model to learn borough-specific demand scale and temporal patterns. The same general feature-engineering approach is applied: historical demand lags, rolling statistics, exponentially weighted averages, calendar variables, and the weather variables from the borough's assigned station.

The borough models are evaluated on a chronological holdout with 2,764 training observations and 691 test observations per borough.

### Borough-level test results

The table reports the station-specific weather experiment. MAE and RMSE are measured in pickups per hour; percentage metrics are relative measures.

| Borough | MAE | RMSE | NMAE | NRMSE | WAPE | sMAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Manhattan | 562.02 | 832.95 | 10.74% | 15.91% | 10.74% | 12.93% | 92.31% |
| Queens | 83.70 | 116.64 | 13.54% | 18.87% | 13.54% | 16.98% | 85.39% |
| Brooklyn | 44.32 | 59.15 | 17.93% | 23.93% | 17.93% | 19.60% | 76.71% |
| Bronx | 12.08 | 16.72 | 23.00% | 31.84% | 23.00% | 25.90% | 63.79% |
| Staten Island | 0.69 | 1.02 | 99.28% | 146.71% | 99.28% | 148.48% | 10.39% |

The boroughs differ substantially in both demand volume and forecast performance. Manhattan has the strongest fit by R² in this experiment. Performance is weaker in the lower-volume boroughs, particularly the Bronx and Staten Island.

Staten Island requires special care. Its very low pickup volume means that percentage errors can become extremely large even when the absolute error is small. Its metrics should not be read as directly comparable to Manhattan's, and the results do not support strong operational conclusions for that borough.

### Weather is tested, not assumed to help

Weather is included because it may help explain demand variation, but more localised weather data does not automatically improve a forecast. A station may not represent the conditions across an entire borough, and weather may add little predictive information once recent demand and calendar patterns are known.

The station assignments are therefore treated as an experimental feature design, not as proof that the selected station is optimal. The weather data used here are historical observations. A live forecasting system would need weather forecasts available at the time a taxi-demand prediction is made.

## 6. From predicted pickups to estimated taxi capacity

To make the forecast easier to interpret operationally, the borough-level prediction demonstration converts hourly pickups into an indicative fleet requirement.

The current scenario uses these assumptions:

- One taxi can complete **8 rides per hour**.
- A **5% reserve** is added to the forecast fleet estimate.
- Fleet counts are rounded up to whole vehicles.

The calculations are:

### Actual taxis required

`ceil(Actual pickups / 8)`

### Forecast taxis to dispatch

`ceil((Predicted pickups / 8) × 1.05)`

The `ceil()` function rounds the result up to the next whole vehicle. The 1.05 multiplier adds a 5% reserve to the forecast fleet estimate.

The notebook compares the estimated fleet requirement based on actual demand with the forecast-based dispatch estimate for a selected date and hour. The maps use a shared colour scale to make the two views easier to compare.

**These values are scenario-based capacity estimates, not measured dispatch requirements.** The assumption of eight rides per taxi per hour is simplified. Real fleet planning also depends on trip duration, travel time, traffic, vehicle availability, driver shifts, pickup locations, empty repositioning trips, and uneven demand within each borough. A 5% reserve adds a fixed buffer; it does not correct systematic model underprediction.

## 7. Geospatial analysis

Taxi-zone boundaries are joined to pickup counts using `LocationID`. The project visualises the spatial distribution of pickups and how demand varies by month. Borough-level maps then present the operational fleet estimates for a selected hour.

These maps complement the time-series models: they show where demand is concentrated, while the forecasting models estimate how much demand may occur over time.

The airport zone EWR is outside the five-borough study geography and is excluded from five-borough borough-level maps and models.
pickup_demand_by_taxi_zone.png

![Pickup Demand by Taxi Zone](outputs/pickup_demand_by_taxi_zone.png)

## 8. Key findings

- Citywide hourly taxi demand contains strong temporal structure that can be represented using historical lags, rolling demand statistics, and calendar variables.
- XGBoost provides a useful nonlinear forecasting approach when recent demand history and external features are combined.
- Demand scale and forecast performance vary considerably across boroughs; one citywide performance score would conceal this variation.
- Manhattan accounts for the dominant share of Yellow Taxi pickups in the study data, while Staten Island has very limited Yellow Taxi activity.
- Borough-specific weather assignments are not guaranteed to improve accuracy. Their value must be assessed empirically.
- Translating pickups into a fleet estimate makes the output more business-oriented, but the result depends heavily on the assumed rides-per-taxi capacity.

## 9. Limitations and possible extensions

This project is a retrospective analysis of a five-month period, not a deployed real-time dispatch system. Its results may not generalise to other seasons, unusual events, long-term changes in travel behaviour, or future operating conditions.

Other limitations include:

- The borough models use one assigned weather station per borough, which may not capture within-borough weather variation.
- Historical observed weather is used in the retrospective experiment; operational forecasting would require weather forecasts.
- The six-hour rolling update protocol assumes actual demand becomes available at each block boundary.
- The taxi-capacity calculation uses a simplified fixed rides-per-hour assumption and does not model trip-level duration or vehicle movement.
- Staten Island's low Yellow Taxi volume makes its percentage metrics unstable and limits the strength of conclusions.
- Borough aggregation hides variation between individual taxi zones.

Potential extensions include testing a longer historical period, comparing weather sources using a consistent validation design, developing zone-level forecasts, and replacing the fixed fleet-capacity assumption with estimates based on trip duration and vehicle utilisation.

## 10. Repository structure

```text
nyc-taxi-demand-forecasting/
│
├── README.md
├── requirements.txt
├── .gitignore
│
├── notebooks/
│   ├── 01_citywide_demand_forecasting.ipynb
│   └── 02_borough_level_forecasting.ipynb
│
├── data/
│   └── README.md
│
├── outputs/
│
└── reports/
```

The notebooks contain the analysis and modelling workflow. The `data/README.md` explains how to obtain and place the source datasets. Visual outputs and the final report are stored separately from the notebooks.

## Tools and libraries

The project uses Python and its data-science ecosystem, including:

- `pandas` and `numpy` for data preparation and numerical operations.
- `scikit-learn` for preprocessing and evaluation metrics.
- `statsmodels` for SARIMAX.
- `xgboost` for gradient-boosted regression.
- `GeoPandas` and `Shapely` for geographic data processing.
- `Matplotlib` for visualisation.
- `Jupyter Notebook` for the analysis workflow.

See [`requirements.txt`](requirements.txt) for the project environment.

---

**Project focus:** forecasting is the analytical core; the geographical and fleet-planning sections connect model outputs to a practical question about where taxi capacity may be needed.
