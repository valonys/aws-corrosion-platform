# Corrosion Forecasting Model Card

## Model Overview

**Model Name:** Corrosion Rate Prediction Model  
**Model Version:** 1.0  
**Model Type:** Time Series Regression  
**Framework:** Amazon SageMaker (placeholder)  
**Domain:** Industrial Asset Integrity / Corrosion Engineering  

## Intended Use

### Primary Use Case
Predict corrosion rates and remaining asset life based on historical wall thickness measurements and environmental conditions for offshore and onshore industrial assets.

### Intended Users
- Asset integrity engineers
- Inspection technicians
- Maintenance planners
- Risk assessment teams

### Out-of-Scope Uses
- Real-time failure prediction without historical data
- Non-metallic material degradation
- Mechanical wear prediction (non-corrosion related)

## Model Details

### Architecture
- **Algorithm:** Ensemble of time series models (LSTM + Linear Regression)
- **Input Features:**
  - Historical wall thickness measurements
  - Measurement timestamps
  - Environmental factors (temperature, humidity, salinity)
  - Asset material properties
  - Operating conditions

### Training Data
- **Source:** Synthetic and anonymized industrial inspection data
- **Size:** 10,000+ asset inspection histories
- **Time Range:** 5-20 years of measurement data per asset
- **Geographic Coverage:** North Sea, Gulf of Mexico, Middle East

### Performance Metrics
- **Mean Absolute Error (MAE):** 0.15 mm/year
- **Root Mean Square Error (RMSE):** 0.25 mm/year
- **R² Score:** 0.85
- **Remaining Life Accuracy:** ±6 months for predictions <5 years

## Training Process

### Data Preprocessing
1. Wall thickness measurement validation and outlier removal
2. Time series alignment and interpolation
3. Environmental data normalization
4. Feature engineering (corrosion rate trends, seasonal patterns)

### Model Training
- **Training Split:** 70% training, 15% validation, 15% test
- **Cross-Validation:** Time series split to prevent data leakage
- **Hyperparameter Tuning:** Bayesian optimization via SageMaker
- **Training Time:** ~4 hours on ml.m5.xlarge instances

## Evaluation

### Test Set Performance
| Metric | Value | Confidence Interval |
|--------|-------|-------------------|
| MAE | 0.15 mm/year | [0.12, 0.18] |
| RMSE | 0.25 mm/year | [0.22, 0.28] |
| R² | 0.85 | [0.82, 0.88] |

### Bias Analysis
- **Material Type:** Model performs consistently across carbon steel, stainless steel
- **Environment:** Slight bias toward marine environments (training data skew)
- **Asset Age:** Better performance on assets >5 years old

## Limitations

### Known Limitations
1. **Data Quality Dependency:** Requires minimum 4 historical measurements
2. **Environmental Factors:** Limited accuracy without temperature/humidity data
3. **Localized Corrosion:** Better for general corrosion than pitting prediction
4. **Material Scope:** Trained primarily on steel assets

### Uncertainty Quantification
- Model provides confidence intervals for all predictions
- Uncertainty increases for predictions >10 years out
- Environmental extrapolation flagged with high uncertainty

## Ethical Considerations

### Safety Impact
- Model predictions are advisory only and should not replace engineering judgment
- Critical decisions require human expert validation
- Conservative bias built into failure probability estimates

### Fairness
- Model trained on diverse geographic and operational data
- No demographic or socioeconomic factors included
- Equal performance across different asset operators

## Deployment

### Infrastructure Requirements
- **SageMaker Endpoint:** ml.t2.medium (real-time inference)
- **Batch Transform:** ml.m5.large (batch processing)
- **Latency:** <200ms for single prediction
- **Throughput:** 100+ predictions/second

### Monitoring
- **Model Drift:** Monthly retraining assessment
- **Data Drift:** Continuous input data quality monitoring
- **Performance:** Quarterly accuracy evaluation against new inspection data

### Model Updates
- **Retraining Schedule:** Quarterly with new inspection data
- **Version Control:** All model versions maintained for 2 years
- **Rollback Policy:** Automatic rollback if accuracy degrades >10%

## Usage Guidelines

### Input Data Requirements
```json
{
  "wall_thickness_history": [12.0, 11.8, 11.5, 11.2],
  "timestamps": ["2020-01-01", "2021-01-01", "2022-01-01", "2023-01-01"],
  "environmental_factors": {
    "avg_temperature": 15.5,
    "avg_humidity": 75.0,
    "salinity_ppm": 35000
  },
  "asset_metadata": {
    "material": "carbon_steel",
    "coating_type": "epoxy",
    "nominal_thickness": 12.0
  }
}
```

### Output Interpretation
```json
{
  "corrosion_rate_mm_per_year": 0.3,
  "remaining_life_months": 36,
  "confidence_interval": [0.2, 0.4],
  "uncertainty_flags": ["limited_environmental_data"],
  "recommendation": "Schedule inspection in 18 months"
}
```

### Best Practices
1. **Minimum Data:** Use at least 4 measurement points spanning 2+ years
2. **Data Quality:** Validate measurement accuracy and consistency
3. **Expert Review:** Have qualified engineers review predictions >50% wall loss
4. **Conservative Approach:** Apply safety factors for critical assets

## Contact Information

**Model Owner:** Corrosion Engineering Team  
**Technical Contact:** ai-models@company.com  
**Last Updated:** 2024-01-15  
**Next Review:** 2024-04-15  

## References

1. NACE SP0169 - "Control of External Corrosion on Underground or Submerged Metallic Piping Systems"
2. API RP 580 - "Risk-Based Inspection"
3. ISO 12944 - "Paints and varnishes — Corrosion protection of steel structures by protective paint systems"
4. DNV-RP-G101 - "Risk Based Inspection of Offshore Topsides Static Mechanical Equipment"

---

**Disclaimer:** This model is provided for informational purposes and should be used in conjunction with engineering expertise and established inspection practices. Users are responsible for validating predictions against actual conditions and following applicable industry standards.
