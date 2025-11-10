# Databricks Deployment Quick Start

Quick reference guide for deploying the Cholera Prediction System to Databricks.

## Prerequisites Checklist

- [ ] Databricks workspace access
- [ ] Databricks CLI installed (`pip install databricks-cli`)
- [ ] Personal Access Token (PAT) generated
- [ ] Unity Catalog and schema created
- [ ] Google Earth Engine service account credentials ready

## Quick Setup (5 Minutes)

### 1. Install Databricks CLI
```powershell
pip install databricks-cli
```

### 2. Authenticate
```bash
databricks configure --token
```
Enter your workspace URL and PAT when prompted.

### 3. Update Configuration
Edit `databricks.yml`:
- Replace `<workspace-id>` with your actual workspace ID
- Update `catalog_name` and `schema_name` if needed

### 4. Validate Bundle
```bash
databricks bundle validate -t dev
```

### 5. Deploy
```bash
databricks bundle deploy -t dev
```

## Upload Data (One-Time Setup)

> **⚠️ CRITICAL:** Unity Catalog uses `/Volumes/` paths, **NOT** `dbfs:/Volumes/`!  
> See `UNITY_CATALOG_VS_DBFS.md` for details.

### Using Databricks CLI
```bash
# Set variables (Unity Catalog - NO dbfs:// prefix!)
$CATALOG = "eha"
$SCHEMA = "cholera_prediction"
$INPUT_VOL = "/Volumes/$CATALOG/$SCHEMA/input_data"

# Upload shapefiles
databricks fs cp Data/LGA.shp $INPUT_VOL/LGA.shp
databricks fs cp Data/LGA.shx $INPUT_VOL/LGA.shx
databricks fs cp Data/LGA.dbf $INPUT_VOL/LGA.dbf
databricks fs cp Data/LGA.prj $INPUT_VOL/LGA.prj

# Upload rasters
databricks fs cp Data/rwi.tif $INPUT_VOL/rwi.tif
databricks fs cp Data/nga_general_2020.tif $INPUT_VOL/nga_general_2020.tif

# Upload epidemiological data
databricks fs cp "Data/Yobe State Cholera Line list.xlsx" "$INPUT_VOL/Yobe State Cholera Line list.xlsx"
```

### Using Databricks UI
1. Go to **Data** → **Volumes**
2. Navigate to `eha` → `cholera_prediction` → `input_data`
3. Click **Upload** and select files

## Configure GEE Secrets

```bash
# Create secret scope
databricks secrets create-scope gee

# Add service account email
databricks secrets put-secret gee service_account_email

# Add service account key (paste JSON content when prompted)
databricks secrets put-secret gee service_account_key
```

## Run the Pipeline

### Via UI
1. Go to **Workflows**
2. Find `Cholera_Prediction_Pipeline_dev`
3. Click **Run Now**

### Via CLI
```bash
# Get job ID
databricks bundle resources -t dev | grep job_id

# Run job
databricks jobs run-now --job-id <JOB_ID>
```

## Common Commands

### Bundle Management
```bash
# Validate configuration
databricks bundle validate -t dev

# Deploy to dev
databricks bundle deploy -t dev

# Deploy to prod
databricks bundle deploy -t prod

# View deployed resources
databricks bundle summary -t dev

# Destroy resources
databricks bundle destroy -t dev
```

### File Operations
```bash
# List files in volume (Unity Catalog)
databricks fs ls /Volumes/eha/cholera_prediction/input_data/

# Copy file to volume
databricks fs cp local_file.txt /Volumes/.../

# Copy file from volume
databricks fs cp /Volumes/.../file.txt ./local_file.txt

# Delete file
databricks fs rm /Volumes/.../file.txt

# Create directory
databricks fs mkdirs /Volumes/.../new_directory/
```

### Job Operations
```bash
# List all jobs
databricks jobs list

# Get job details
databricks jobs get --job-id <JOB_ID>

# Run job
databricks jobs run-now --job-id <JOB_ID>

# List recent runs
databricks jobs runs list --job-id <JOB_ID> --limit 10

# Get run details
databricks jobs runs get --run-id <RUN_ID>

# Cancel run
databricks jobs runs cancel --run-id <RUN_ID>
```

### Secret Management
```bash
# List secret scopes
databricks secrets list-scopes

# List secrets in scope
databricks secrets list --scope gee

# Create secret (interactive)
databricks secrets put-secret gee my_secret

# Delete secret
databricks secrets delete-secret gee my_secret
```

### Workspace Operations
```bash
# List workspace folders
databricks workspace ls /

# Export notebook
databricks workspace export /path/to/notebook ./local_notebook.py

# Import notebook
databricks workspace import ./local_notebook.py /path/to/notebook
```

## Download Outputs

```bash
# Download PDF report (Unity Catalog volumes)
databricks fs cp /Volumes/eha/cholera_prediction/predictions/Cholera_Prediction_Report_Complete.pdf ./report.pdf

# Download predictions
databricks fs cp /Volumes/eha/cholera_prediction/predictions/cholera_predictions.xlsx ./predictions.xlsx

# Download future forecasts
databricks fs cp /Volumes/eha/cholera_prediction/predictions/future_predictions_12weeks.xlsx ./forecast.xlsx
```

## Monitoring

### Check Job Status
```bash
# Via CLI
databricks jobs runs list --job-id <JOB_ID> --limit 1

# Via UI
Workflows → Cholera_Prediction_Pipeline_dev → Runs
```

### View Logs
```bash
# Get run output
databricks jobs runs get-output --run-id <RUN_ID>

# Via UI
Workflows → Job → Run → View Logs
```

## Troubleshooting

### Bundle Validation Fails
```bash
# Check YAML syntax
databricks bundle validate -t dev

# Common fixes:
# - Ensure proper indentation in YAML files
# - Replace all <workspace-id> placeholders
# - Check that resource files exist in resources/
```

### Authentication Fails
```bash
# Reconfigure authentication
databricks configure --token

# Test connection
databricks workspace ls /
```

### Job Fails
```bash
# View error details
databricks jobs runs get --run-id <RUN_ID>

# Check logs in UI
Workflows → Job → Failed Run → View Logs

# Common issues:
# - Missing data in volumes
# - GEE secrets not configured
# - Insufficient cluster resources
```

### Data Not Found
```bash
# Verify data exists
databricks fs ls dbfs:/Volumes/eha/cholera_prediction/input_data/

# Re-upload data
databricks fs cp Data/LGA.shp dbfs:/Volumes/eha/cholera_prediction/input_data/LGA.shp
```

## Environment Variables

Set these for easier command execution:

**PowerShell:**
```powershell
$env:DATABRICKS_HOST = "https://adb-<workspace-id>.azuredatabricks.net"
$env:DATABRICKS_TOKEN = "your-token-here"
```

**Bash:**
```bash
export DATABRICKS_HOST="https://adb-<workspace-id>.azuredatabricks.net"
export DATABRICKS_TOKEN="your-token-here"
```

## Update Workflow

### Making Changes
```bash
# 1. Edit files locally
# 2. Validate changes
databricks bundle validate -t dev

# 3. Deploy updates
databricks bundle deploy -t dev

# 4. Test in dev
databricks jobs run-now --job-id <DEV_JOB_ID>

# 5. Deploy to prod (after testing)
databricks bundle deploy -t prod
```

### Updating Job Schedule
Edit `resources/cholera_pipeline_job.yml`:
```yaml
schedule:
  quartz_cron_expression: "0 0 2 ? * MON"  # Cron expression
  timezone_id: "Africa/Lagos"
```

Then redeploy:
```bash
databricks bundle deploy -t dev
```

## Performance Tips

1. **Cluster Sizing**
   - Use autoscaling for variable workloads
   - Start with 2 workers, scale as needed
   - Set auto-termination to 30 minutes

2. **Data Management**
   - Use Delta tables for large datasets
   - Partition data by date/LGA
   - Cache frequently accessed data

3. **Cost Optimization**
   - Schedule jobs during off-peak hours
   - Use spot instances for dev/testing
   - Monitor cluster utilization

## Useful SQL Queries

Query data in Databricks SQL:

```sql
-- View merged data
SELECT * FROM eha.cholera_prediction.cholera_merged_data
LIMIT 100;

-- Case summary by LGA
SELECT lga_name, SUM(case_count) as total_cases
FROM eha.cholera_prediction.cholera_merged_data
GROUP BY lga_name
ORDER BY total_cases DESC;

-- Recent cases
SELECT lga_name, week_start, case_count
FROM eha.cholera_prediction.cholera_merged_data
WHERE case_count > 0
ORDER BY week_start DESC
LIMIT 50;
```

## Next Steps

1. ✅ Complete initial setup
2. ✅ Deploy to dev environment
3. ✅ Upload data to volumes
4. ✅ Configure GEE secrets
5. ✅ Run pipeline once manually
6. ✅ Verify outputs
7. ✅ Enable scheduled runs
8. ✅ Deploy to production

## Support Resources

- **Full Guide:** `DATABRICKS_DEPLOYMENT_GUIDE.md`
- **Notebook Docs:** `databricks_notebooks/README.md`
- **Databricks Docs:** https://docs.databricks.com/
- **DAB Docs:** https://docs.databricks.com/dev-tools/bundles/

## Version

**Cholera Prediction System - Databricks Asset Bundle v1.0**
