# Quick Setup Guide for YOUR GCP Databricks Workspace

This guide uses your actual GCP Databricks credentials for quick setup.

## ⚡ Your Workspace Details

**Workspace URL:** `https://1233387161743825.5.gcp.databricks.com`  
**Workspace ID:** `1233387161743825`  
**SQL Warehouse Path:** `/sql/1.0/warehouses/b5575df557d1ad9b`  
**Existing Cluster:** `epidemia` (13.3 LTS ML, n2-highmem-4)

## 🔐 Authentication Setup

### Step 1: Configure Databricks CLI

```bash
# Install Databricks CLI
pip install databricks-cli

# Configure with your token
databricks configure --token
```

When prompted, enter:
- **Host:** `https://1233387161743825.5.gcp.databricks.com`
- **Token:** `YOUR_DATABRICKS_TOKEN_HERE` ⚠️ **KEEP THIS SECRET!**

> **Security Note:** Your token is already in this file. Do NOT commit this file to Git!

### Step 2: Verify Connection

```bash
# Test connection
databricks workspace ls /

# Should list your workspace folders
```

## 📁 Setup Unity Catalog

### Use Existing Catalog and Create Schema

You already have the **`eha`** catalog in Databricks. We'll just create a new schema for this project.

1. Go to your workspace: https://1233387161743825.5.gcp.databricks.com
2. Navigate to **Data** → **Catalogs** → **eha**
3. Create schema: `cholera_prediction`

Or use SQL:

```sql
-- Use existing 'eha' catalog (no need to create)
CREATE SCHEMA IF NOT EXISTS eha.cholera_prediction
COMMENT 'Cholera prediction system data and models';
```

## 🔑 Setup Google Earth Engine Secrets

Your notebooks need GEE credentials to download environmental data.

### Create Secret Scope

```bash
# Create GEE secret scope
databricks secrets create-scope gee
```

### Add GEE Credentials

Your GEE service account key is located at:
```
C:\Users\victor.idakwo\Documents\ehealth Africa\ehealth Africa\eHA GitHub\Mian Disease Modelling\Cholera_Prediction_System-main\keys\service_account.json
```

Add it to Databricks secrets:

```bash
# Add service account email
databricks secrets put-secret gee service_account_email
# When prompted, paste your GEE service account email

# Add service account key
databricks secrets put-secret gee service_account_key
# When prompted, paste the ENTIRE JSON content from:
# C:\Users\victor.idakwo\Documents\ehealth Africa\ehealth Africa\eHA GitHub\Mian Disease Modelling\Cholera_Prediction_System-main\keys\service_account.json
```

Or use PowerShell to read the file directly:

```powershell
# Read and add service account key automatically
$keyPath = "C:\Users\victor.idakwo\Documents\ehealth Africa\ehealth Africa\eHA GitHub\Mian Disease Modelling\Cholera_Prediction_System-main\keys\service_account.json"
$keyContent = Get-Content $keyPath -Raw
databricks secrets put-secret gee service_account_key --string-value $keyContent
```

## 📤 Upload Data to Volumes

> **⚠️ IMPORTANT:** Unity Catalog volumes use `/Volumes/` paths, **NOT** `dbfs:/Volumes/` paths!  
> See `UNITY_CATALOG_VS_DBFS.md` for detailed explanation.

### Option 1: Using Databricks CLI

```bash
# Set variables (Unity Catalog Volumes - NO dbfs:// prefix!)
$CATALOG = "eha"
$SCHEMA = "cholera_prediction"
$INPUT = "/Volumes/$CATALOG/$SCHEMA/input_data"

# Create volume first (via UI or SQL)
# Then upload files:

# Shapefiles
databricks fs cp Data/LGA.shp $INPUT/LGA.shp
databricks fs cp Data/LGA.shx $INPUT/LGA.shx
databricks fs cp Data/LGA.dbf $INPUT/LGA.dbf
databricks fs cp Data/LGA.prj $INPUT/LGA.prj

# Rasters (if you have them)
databricks fs cp Data/rwi.tif $INPUT/rwi.tif
databricks fs cp Data/nga_general_2020.tif $INPUT/nga_general_2020.tif

# Epidemiological data
databricks fs cp "Data/Yobe State Cholera Line list.xlsx" "$INPUT/Yobe State Cholera Line list.xlsx"
```

**Note:** Unity Catalog volumes use `/Volumes/` paths, NOT `dbfs:/Volumes/` paths!

### Option 2: Using Web UI

1. Go to **Data** → **Volumes**
2. Navigate to `ehealth_africa` → `cholera_prediction` → `input_data`
3. Click **Upload** and select files

## 🚀 Deploy the Pipeline

### Step 1: Validate Bundle

```bash
# Navigate to project directory
cd "c:/Users/victor.idakwo/Documents/ehealth Africa/ehealth Africa/eHA GitHub/Mian Disease Modelling/Cholera_Prediction_System-main"

# Validate configuration
databricks bundle validate -t dev
```

### Step 2: Deploy to Databricks

```bash
# Deploy the bundle
databricks bundle deploy -t dev
```

This will:
- ✅ Upload all notebooks to workspace
- ✅ Create the job `Cholera_Prediction_Pipeline_dev`
- ✅ Create Unity Catalog volumes
- ✅ Set up job clusters with your GCP settings

### Step 3: Verify Deployment

```bash
# Check deployed resources
databricks bundle summary -t dev

# List created jobs
databricks jobs list | grep Cholera
```

## ▶️ Run the Pipeline

### Option 1: Via Web UI (Recommended)

1. Go to **Workflows** in your workspace
2. Find `Cholera_Prediction_Pipeline_dev`
3. Click **Run Now**
4. Monitor progress in real-time

### Option 2: Via CLI

```bash
# Get job ID from deployment summary
databricks bundle summary -t dev

# Run the job (replace JOB_ID with actual ID)
databricks jobs run-now --job-id <JOB_ID>

# Monitor run status
databricks jobs runs list --job-id <JOB_ID> --limit 5
```

## 📊 Pipeline Tasks

The pipeline runs 6 tasks sequentially:

1. **download_gee_data** - Download static environmental rasters (~30-60 min)
2. **extract_environmental_data** - Extract weekly time series (~2 hours)
3. **extract_socioeconomic_data** - Extract RWI & population (~10 min)
4. **merge_all_data** - Merge datasets and create features (~10 min)
5. **train_predict_visualize** - Train models and predict (~30 min)
6. **generate_pdf_report** - Create PDF report (~20 min)

**Total Runtime:** ~4 hours for full pipeline

## 💡 Using Your Existing Cluster

Your workspace already has the **epidemia** cluster:
- Runtime: 13.3 LTS ML
- Worker: n2-highmem-4 (32 GB, 4 cores)
- Autoscaling: 2-5 workers
- Auto-termination: 15 minutes

To use this cluster instead of creating new ones:

1. Get cluster ID:
   ```bash
   databricks clusters list | grep epidemia
   ```

2. Edit `resources/cholera_pipeline_job.yml`:
   ```yaml
   # Comment out job_clusters section
   # Uncomment and update this line:
   existing_cluster_id: "your-epidemia-cluster-id-here"
   ```

3. Redeploy:
   ```bash
   databricks bundle deploy -t dev
   ```

## 📥 Download Results

After pipeline completes, download outputs:

```bash
# Unity Catalog volume path (NO dbfs:// prefix!)
$PRED = "/Volumes/eha/cholera_prediction/predictions"

# Download PDF report
databricks fs cp $PRED/Cholera_Prediction_Report_Complete.pdf ./report.pdf

# Download predictions
databricks fs cp $PRED/cholera_predictions.xlsx ./predictions.xlsx

# Download 12-week forecast
databricks fs cp $PRED/future_predictions_12weeks.xlsx ./forecast.xlsx

# Download maps
databricks fs cp $PRED/cholera_maps.png ./maps.png
```

## 🔔 Email Notifications

The job is configured to send emails to: `${workspace.current_user.userName}`

To add additional emails, edit `resources/cholera_pipeline_job.yml`:

```yaml
email_notifications:
  on_start:
    - ${workspace.current_user.userName}
    - additional.email@example.com
  on_success:
    - ${workspace.current_user.userName}
    - additional.email@example.com
  on_failure:
    - ${workspace.current_user.userName}
    - additional.email@example.com
```

## 📅 Schedule Configuration

Current schedule: **Weekly on Monday at 2 AM Lagos time**

To modify, edit `resources/cholera_pipeline_job.yml`:

```yaml
schedule:
  quartz_cron_expression: "0 0 2 ? * MON"  # Cron expression
  timezone_id: "Africa/Lagos"
  pause_status: UNPAUSED  # Set to PAUSED to disable
```

Cron examples:
- Daily at 2 AM: `"0 0 2 * * ?"`
- Every Monday: `"0 0 2 ? * MON"`
- First day of month: `"0 0 2 1 * ?"`

## 🛠️ Troubleshooting

### Bundle Validation Fails
```bash
# Check for YAML syntax errors
databricks bundle validate -t dev

# Common fixes:
# - Ensure databricks.yml has correct workspace URL
# - Check that all resource files exist
```

### GEE Authentication Fails
```bash
# Verify secrets are set
databricks secrets list --scope gee

# Should show:
# - service_account_email
# - service_account_key

# Re-add if missing
databricks secrets put-secret gee service_account_email
```

### Volumes Not Found
```sql
-- Create volumes via SQL (using existing 'eha' catalog)
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.input_data;
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.processed_data;
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.model_output;
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.predictions;
```

### Job Fails
1. Check logs in UI: **Workflows** → **Job** → **Failed Run** → **Logs**
2. Common issues:
   - Missing data in input_data volume
   - GEE secrets not configured
   - Cluster resource constraints

## 📚 Additional Resources

- **Full Deployment Guide:** `DATABRICKS_DEPLOYMENT_GUIDE.md`
- **Quick Reference:** `DATABRICKS_QUICKSTART.md`
- **Notebook Docs:** `databricks_notebooks/README.md`
- **Implementation Summary:** `DATABRICKS_IMPLEMENTATION_SUMMARY.md`

## ⚠️ Security Reminder

**This file contains your access token!**

1. **Do NOT commit this file to Git** (it's in `.gitignore`)
2. **Do NOT share this file** with others
3. **Rotate your token** if it's compromised:
   - Go to User Settings → Developer → Access Tokens
   - Revoke old token
   - Generate new token
   - Update `.databrickscfg`

## 🎯 Next Steps

1. ✅ Complete authentication setup
2. ✅ Create Unity Catalog and schema
3. ✅ Configure GEE secrets
4. ✅ Upload data to volumes
5. ✅ Deploy bundle to dev
6. ✅ Run pipeline manually (first time)
7. ✅ Verify outputs
8. ✅ Enable scheduled runs
9. ✅ Deploy to production (optional)

---

**Your workspace is ready to go!** 🚀

For questions, refer to the comprehensive documentation or contact the eHealth Africa Disease Modeling team.
