# Databricks Notebooks - Cholera Prediction System

This directory contains Databricks notebooks for the Cholera Prediction pipeline. These notebooks are deployed to Databricks as part of the Asset Bundle.

## Notebooks

### 02_download_gee_data.py (NEW)
**Purpose:** Download static environmental rasters from Google Earth Engine

**Inputs:**
- LGA shapefile from input volume
- GEE service account credentials from Databricks secrets

**Outputs:**
- Elevation, slope, aspect (SRTM 30m)
- Land Surface Temperature day/night (MODIS 1km)
- NDVI (MODIS 1km)
- Precipitation mean/total (CHIRPS ~5km)
- Land Use/Land Cover (ESRI Sentinel-2 10m)

**Runtime:** ~30-60 minutes

**Parameters:**
- `start_date`: Start date for temporal data (default: "2023-01-01")
- `end_date`: End date for temporal data (default: "2024-12-31")
- `lulc_year`: Year for LULC data (default: "2023")

---

### 00_extract_weekly_checkpoint.py
**Purpose:** Extract weekly environmental data from Google Earth Engine

**Inputs:**
- LGA shapefile from input volume
- GEE service account credentials from Databricks secrets

**Outputs:**
- `environmental_weekly_data_20141031_to_20241130.xlsx`
- Weekly time-series data (3,156 records)

**Runtime:** ~15-20 minutes per LGA

**Parameters:**
- `skip_if_exists`: Set to "true" to skip if data already exists

---

### 01_extract_socioeconomic_data.py
**Purpose:** Extract socioeconomic indicators (RWI, Population)

**Inputs:**
- RWI raster (`rwi.tif`)
- Population raster (`nga_general_2020.tif`)
- LGA shapefile

**Outputs:**
- `socioeconomic_data.xlsx`
- RWI and population statistics per LGA

**Runtime:** ~5-10 minutes

---

### 02_merge_all_data.py
**Purpose:** Merge environmental, socioeconomic, and epidemiological data

**Inputs:**
- Environmental data Excel
- Socioeconomic data Excel
- Cholera line list Excel

**Outputs:**
- `cholera_merged_dataset.xlsx`
- `cholera_merged_dataset.csv`
- Delta table: `{catalog}.{schema}.cholera_merged_data`

**Features Created:**
- Lagged cases (1, 2, 4 weeks)
- Rolling averages (4, 8 weeks)
- Temporal indicators

**Runtime:** ~5-10 minutes

---

### 03_train_predict_visualize.py
**Purpose:** Train ML models and generate predictions

**Models Trained:**
- Random Forest
- Gradient Boosting
- Ridge Regression (Best model)
- Lasso Regression

**Outputs:**
- Trained models (`.pkl` files)
- Historical predictions
- 12-week future forecasts
- Choropleth maps
- Analysis charts

**Runtime:** ~20-30 minutes

---

### 04_generate_pdf_report.py
**Purpose:** Generate comprehensive PDF report

**Outputs:**
- `Cholera_Prediction_Report_Complete.pdf`
- Professional 9-page report with:
  - Executive summary
  - Maps and charts
  - Model performance
  - Future predictions
  - Recommendations

**Runtime:** ~10-20 minutes

---

## Running Notebooks

### Via Databricks Job (Recommended)
The notebooks are orchestrated by the `Cholera_Prediction_Pipeline` job, which runs them sequentially with proper dependencies.

### Manual Execution
You can also run notebooks individually:

1. Navigate to Workspace in Databricks
2. Go to the notebook location
3. Attach to a cluster
4. Click "Run All"

**Note:** Ensure data dependencies are met when running manually.

## Data Flow

```
Input Data (Volumes)
    ↓
02_download_gee_data → Static Environmental Rasters (SRTM, MODIS, CHIRPS, LULC)
    ↓
00_extract_weekly_checkpoint → Weekly Environmental Time Series
    ↓
01_extract_socioeconomic_data → Socioeconomic Data (RWI, Population)
    ↓
02_merge_all_data → Merged Dataset with Features
    ↓
03_train_predict_visualize → Trained Models + Predictions
    ↓
04_generate_pdf_report → Final PDF Report
```

## Volume Paths

All notebooks use Unity Catalog volumes for data storage:

```
/Volumes/{catalog}/{schema}/
├── input_data/           # Input files (shapefiles, rasters, Excel)
├── processed_data/       # Intermediate outputs
│   ├── environmental_data_excel/
│   ├── merged_data/
│   └── results/checkpoints/
├── model_output/         # Trained models
└── predictions/          # Final outputs and reports
```

## Configuration

Notebooks read configuration from Spark context:
- `catalog_name`: Unity Catalog name
- `schema_name`: Schema name

These are set in the job configuration (`resources/cholera_pipeline_job.yml`).

## Dependencies

All notebooks require:
- Python 3.8+
- Libraries specified in `requirements.txt`
- Additional libraries installed via job configuration

### Google Earth Engine
Notebook `00_extract_weekly_checkpoint` requires:
- GEE service account credentials in Databricks secrets
- Secret scope: `gee`
- Keys: `service_account_email`, `service_account_key`

## Troubleshooting

### Import Errors
If you get import errors, ensure all required libraries are installed:
- Check job cluster configuration
- Verify library installation in job tasks

### Path Errors
If you get path errors:
- Verify volumes are created
- Check Unity Catalog permissions
- Ensure data is uploaded to correct volume paths

### GEE Authentication
If GEE authentication fails:
- Verify secrets are set correctly
- Check service account permissions
- Test with: `ee.Initialize()`

## Development

### Creating New Notebooks

1. Create notebook in `databricks_notebooks/` directory
2. Use Databricks magic commands for markdown:
   ```python
   # MAGIC %md
   # MAGIC # Your Title
   ```
3. Use `dbutils` for Databricks-specific operations
4. Use volumes for data storage
5. Add to job configuration if needed

### Testing

Test notebooks locally before deployment:
1. Convert to regular Python script
2. Mock `dbutils` and `spark` objects
3. Run with local data

### Deployment

Notebooks are deployed automatically with the bundle:
```bash
databricks bundle deploy -t dev
```

## Best Practices

1. **Use Magic Commands**
   - `%md` for markdown documentation
   - `%sql` for SQL queries
   - `%fs` for filesystem operations

2. **Error Handling**
   - Use try-except blocks
   - Provide informative error messages
   - Exit with status: `dbutils.notebook.exit("STATUS")`

3. **Logging**
   - Use print statements for progress
   - Use `display()` for DataFrames
   - Log important metrics

4. **Data Paths**
   - Always use volume paths
   - Use `/dbfs/Volumes/...` for pandas/file operations
   - Use `/Volumes/...` for Spark operations

5. **Performance**
   - Use Spark DataFrames for large datasets
   - Cache frequently used data
   - Optimize cluster size for workload

## Additional Resources

- [Databricks Notebooks Documentation](https://docs.databricks.com/notebooks/)
- [Magic Commands Reference](https://docs.databricks.com/notebooks/notebooks-code.html#magic-commands)
- [Unity Catalog Volumes](https://docs.databricks.com/data-governance/unity-catalog/volumes.html)
- [dbutils Reference](https://docs.databricks.com/dev-tools/databricks-utils.html)
