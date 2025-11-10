# Unity Catalog Configuration - Using Existing 'eha' Catalog

## ✅ Important: We Use Your Existing Catalog

The cholera prediction system is configured to use your **existing `eha` catalog** in Databricks. You do **NOT** need to create a new catalog.

## 📋 Configuration Summary

### Existing Resources (Already in Your Workspace)
- ✅ **Catalog:** `eha` (existing - no action needed)
- ✅ **SQL Warehouse:** `/sql/1.0/warehouses/b5575df557d1ad9b`
- ✅ **Cluster:** `epidemia` (n2-highmem-4, 13.3 LTS ML)

### Resources to Create
- 🆕 **Schema:** `cholera_prediction` (within `eha` catalog)
- 🆕 **Volumes:** 4 volumes for data storage

## 🔧 Setup Steps

### 1. Create Schema Only

You only need to create the schema within your existing `eha` catalog:

```sql
-- In Databricks SQL Workspace
CREATE SCHEMA IF NOT EXISTS eha.cholera_prediction
COMMENT 'Cholera prediction system data and models';
```

### 2. Create Volumes (4 total)

```sql
-- Create volumes within eha.cholera_prediction schema
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.input_data
COMMENT 'Input data: shapefiles, rasters, Excel files';

CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.processed_data
COMMENT 'Processed/intermediate data and checkpoints';

CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.model_output
COMMENT 'Trained models, scalers, and performance metrics';

CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.predictions
COMMENT 'Prediction results, maps, charts, and PDF reports';
```

### 3. Verify Setup

```sql
-- List schemas in eha catalog
SHOW SCHEMAS IN eha;

-- List volumes in cholera_prediction schema
SHOW VOLUMES IN eha.cholera_prediction;
```

Expected output:
```
Schema: cholera_prediction

Volumes:
- input_data
- processed_data
- model_output
- predictions
```

## 📁 Volume Structure

```
eha                                    ← Existing catalog (NO CHANGE)
└── cholera_prediction                 ← New schema (CREATE THIS)
    ├── input_data/                    ← New volume
    │   ├── LGA.shp
    │   ├── rwi.tif
    │   ├── nga_general_2020.tif
    │   └── Cholera Line list.xlsx
    │
    ├── processed_data/                ← New volume
    │   ├── environmental_data/
    │   ├── environmental_data_excel/
    │   ├── merged_data/
    │   └── results/checkpoints/
    │
    ├── model_output/                  ← New volume
    │   ├── best_model.pkl
    │   ├── scaler.pkl
    │   └── model_results.csv
    │
    └── predictions/                   ← New volume
        ├── Cholera_Prediction_Report_Complete.pdf
        ├── cholera_predictions.xlsx
        ├── future_predictions_12weeks.xlsx
        ├── cholera_maps.png
        └── analysis_charts.png
```

## 🛠️ Configuration Files

### databricks.yml
```yaml
variables:
  catalog_name:
    description: Unity Catalog name (using existing catalog)
    default: eha  # ← Uses your existing catalog
  
  schema_name:
    description: Schema name for cholera prediction
    default: cholera_prediction
```

### Streamlit Configuration
`streamlit_app/.streamlit/secrets.toml`:
```toml
[unity_catalog]
catalog_name = "eha"  # ← Uses your existing catalog
schema_name = "cholera_prediction"
```

## 📝 Example Paths

All paths use the `eha` catalog:

### Unity Catalog Paths (NO dbfs:// prefix!)
```bash
# Correct format
/Volumes/eha/cholera_prediction/input_data/LGA.shp
/Volumes/eha/cholera_prediction/predictions/report.pdf

# Wrong format (don't use)
dbfs:/Volumes/eha/...  # ❌ WRONG
```

### SQL Queries
```sql
-- Query merged data
SELECT * FROM eha.cholera_prediction.cholera_merged_data
LIMIT 100;

-- Read files from volumes
SELECT * FROM csv.`/Volumes/eha/cholera_prediction/predictions/future_predictions_12weeks.csv`;
```

### Databricks CLI Commands
```bash
# List files
databricks fs ls /Volumes/eha/cholera_prediction/input_data/

# Upload file
databricks fs cp local_file.xlsx /Volumes/eha/cholera_prediction/input_data/

# Download file
databricks fs cp /Volumes/eha/cholera_prediction/predictions/report.pdf ./report.pdf
```

## 🔐 Permissions

Ensure you have the following permissions on the `eha` catalog:

```sql
-- Check your permissions
SHOW GRANT ON CATALOG eha;

-- Required permissions:
-- - USE CATALOG (to access)
-- - USE SCHEMA (to use schemas)
-- - CREATE SCHEMA (to create cholera_prediction schema)
-- - CREATE VOLUME (to create volumes)
-- - READ/WRITE VOLUME (to read/write data)
```

If you don't have permissions, ask your Databricks admin to grant:
```sql
GRANT USE CATALOG ON CATALOG eha TO `your-email@domain.com`;
GRANT CREATE SCHEMA ON CATALOG eha TO `your-email@domain.com`;
```

## ✅ Verification Checklist

Before deploying the Databricks Asset Bundle:

- [ ] Confirmed `eha` catalog exists (it does!)
- [ ] Created `cholera_prediction` schema in `eha` catalog
- [ ] Created 4 volumes: input_data, processed_data, model_output, predictions
- [ ] Verified you have appropriate permissions
- [ ] Updated `databricks.yml` (already set to use `eha`)
- [ ] Tested path access: `databricks fs ls /Volumes/eha/cholera_prediction/`

## 🚀 Quick Test

Test your catalog setup:

```sql
-- 1. Verify catalog exists
SHOW CATALOGS LIKE 'eha';

-- 2. Create test schema (if not exists)
CREATE SCHEMA IF NOT EXISTS eha.cholera_prediction;

-- 3. Create test volume
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.input_data;

-- 4. List volumes
SHOW VOLUMES IN eha.cholera_prediction;
```

If all commands succeed, you're ready to deploy! ✅

## 📚 Related Documentation

- **`databricks.yml`** - Uses `eha` catalog in default configuration
- **`SETUP_YOUR_DATABRICKS.md`** - Step-by-step setup using `eha`
- **`UNITY_CATALOG_VS_DBFS.md`** - Path format guide (all examples use `eha`)
- **`STREAMLIT_DATABRICKS_INTEGRATION.md`** - Streamlit configured for `eha`

## 💡 Why We Use Your Existing Catalog

**Benefits:**
1. ✅ No need to create and manage a new catalog
2. ✅ Uses your existing governance and permissions
3. ✅ Keeps all eHealth Africa data in one catalog
4. ✅ Simpler organization and management
5. ✅ Faster setup - only create schema and volumes

**What We Added:**
- Just 1 schema: `cholera_prediction`
- Just 4 volumes for data/models/predictions
- Everything organized under your existing `eha` catalog

---

**Summary:** We're using your existing **`eha`** catalog. You only need to create a new **`cholera_prediction`** schema and 4 volumes. No catalog creation required! 🎯
