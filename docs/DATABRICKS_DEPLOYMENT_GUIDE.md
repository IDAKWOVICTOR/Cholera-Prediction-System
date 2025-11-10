# Databricks Asset Bundle Deployment Guide
# Cholera Prediction System - Yobe State, Nigeria

This guide explains how to deploy the Cholera Prediction System to Databricks using Databricks Asset Bundles (DAB).

## Overview

Databricks Asset Bundle (DAB) is a deployment framework that allows you to:
- ✅ Deploy jobs, notebooks, and workflows to Databricks
- ✅ Manage multiple environments (dev, prod)
- ✅ Version control your Databricks resources
- ✅ Automate deployment with CI/CD pipelines
- ✅ Track resources and dependencies

## Prerequisites

1. **Databricks Workspace**
   - Access to an Azure Databricks workspace
   - Workspace URL (e.g., `https://adb-1234567890123456.azuredatabricks.net`)

2. **Databricks CLI**
   - Install the Databricks CLI v0.200.0 or higher
   - [Installation Guide](https://docs.databricks.com/dev-tools/cli/install.html)

3. **Unity Catalog** (Optional but Recommended)
   - Catalog created (e.g., `eha`)
   - Schema created (e.g., `cholera_prediction`)

4. **Authentication**
   - Personal Access Token (PAT) or OAuth
   - Service Principal (for production)

## Installation

### 1. Install Databricks CLI

**Windows (PowerShell):**
```powershell
# Using pip
pip install databricks-cli

# Verify installation
databricks --version
```

**Linux/Mac:**
```bash
# Using pip
pip install databricks-cli

# Or using Homebrew (Mac)
brew tap databricks/tap
brew install databricks

# Verify installation
databricks --version
```

### 2. Configure Authentication

**Option A: Using Personal Access Token (Development)**

1. Generate a PAT in Databricks:
   - Go to User Settings → Developer → Access Tokens
   - Click "Generate New Token"
   - Copy the token (you won't see it again!)

2. Configure the CLI:
```bash
databricks configure --token
```
   - Enter your Databricks workspace URL
   - Enter your access token

**Option B: Using OAuth (Recommended)**

```bash
databricks auth login --host https://adb-<workspace-id>.azuredatabricks.net
```

**Option C: Using Service Principal (Production)**

Create a service principal in Azure AD and configure:
```bash
databricks configure --token
# Use service principal token
```

### 3. Verify Connection

```bash
databricks workspace ls /
```

If this returns a list of workspace folders, you're connected!

## Project Structure

```
cholera_prediction_system/
├── databricks.yml                      # Main bundle configuration
├── resources/
│   ├── cholera_pipeline_job.yml       # Job definition
│   └── volumes.yml                     # Unity Catalog volumes
├── databricks_notebooks/              # Databricks notebooks
│   ├── 00_extract_weekly_checkpoint.py
│   ├── 01_extract_socioeconomic_data.py
│   ├── 02_merge_all_data.py
│   ├── 03_train_predict_visualize.py
│   └── 04_generate_pdf_report.py
├── Data/                              # Input data
├── requirements.txt                   # Python dependencies
└── DATABRICKS_DEPLOYMENT_GUIDE.md    # This file
```

## Configuration

### 1. Update databricks.yml

Edit `databricks.yml` and replace placeholders:

```yaml
workspace:
  host: https://adb-YOUR-WORKSPACE-ID.azuredatabricks.net  # Your workspace URL
```

### 2. Configure Variables

Set variables in `databricks.yml` or override during deployment:

- `catalog_name`: Unity Catalog name (default: `eha`)
- `schema_name`: Schema name (default: `cholera_prediction`)
- `cluster_node_type`: VM type (default: `Standard_DS3_v2`)
- `num_workers`: Number of workers (default: `2`)

### 3. Set Up Unity Catalog (Optional)

If using Unity Catalog, create the catalog and schema:

```sql
-- In Databricks SQL editor
CREATE CATALOG IF NOT EXISTS eha;
CREATE SCHEMA IF NOT EXISTS eha.cholera_prediction;
```

### 4. Set Up Google Earth Engine Credentials

Store GEE service account credentials in Databricks secrets:

```bash
# Create secret scope
databricks secrets create-scope gee

# Add service account email
databricks secrets put-secret gee service_account_email --string-value "your-service-account@project.iam.gserviceaccount.com"

# Add service account key (JSON content)
databricks secrets put-secret gee service_account_key --string-value "$(cat keys/service_account.json)"
```

## Deployment

### Development Deployment

1. **Validate the bundle:**
```bash
databricks bundle validate -t dev
```

2. **Deploy to development:**
```bash
databricks bundle deploy -t dev
```

This will:
- Upload notebooks to workspace
- Create the job definition
- Create Unity Catalog volumes (if configured)
- Set up job clusters

3. **View deployed resources:**
```bash
databricks bundle summary -t dev
```

### Production Deployment

1. **Update production configuration** in `databricks.yml`:
```yaml
targets:
  prod:
    mode: production
    workspace:
      host: https://adb-PROD-WORKSPACE-ID.azuredatabricks.net
```

2. **Deploy to production:**
```bash
databricks bundle deploy -t prod
```

3. **Verify deployment:**
```bash
databricks bundle summary -t prod
```

## Upload Data to Volumes

Before running the pipeline, upload your data to Databricks volumes:

### Using Databricks CLI

```bash
# Unity Catalog volumes (NO dbfs:// prefix!)
# Verify data exists (Unity Catalog)
databricks fs ls /Volumes/eha/cholera_prediction/input_data/

# Re-upload data
databricks fs cp Data/LGA.shp /Volumes/eha/cholera_prediction/input_data/LGA.shpx
databricks fs cp Data/LGA.dbf /Volumes/eha/cholera_prediction/input_data/LGA.dbf
databricks fs cp Data/LGA.prj /Volumes/eha/cholera_prediction/input_data/LGA.prj

# Upload rasters
databricks fs cp Data/rwi.tif /Volumes/eha/cholera_prediction/input_data/rwi.tif
databricks fs cp Data/nga_general_2020.tif /Volumes/eha/cholera_prediction/input_data/nga_general_2020.tif

# Upload epidemiological data
databricks fs cp "Data/Yobe State Cholera Line list.xlsx" /Volumes/eha/cholera_prediction/input_data/"Yobe State Cholera Line list.xlsx"
```

### Using Databricks UI

1. Navigate to **Data** → **Volumes**
2. Browse to your catalog and schema
3. Select the `input_data` volume
4. Click **Upload** and select files

## Running the Pipeline

### Manual Execution

1. **Via Databricks UI:**
   - Navigate to **Workflows**
   - Find `Cholera_Prediction_Pipeline_dev` (or `_prod`)
   - Click **Run Now**

2. **Via CLI:**
```bash
# Get job ID
databricks bundle resources -t dev | grep job_id

# Run job
databricks jobs run-now --job-id <JOB_ID>
```

### Scheduled Execution

The pipeline is configured to run weekly (Monday at 2 AM Lagos time).

To modify the schedule, edit `resources/cholera_pipeline_job.yml`:

```yaml
schedule:
  quartz_cron_expression: "0 0 2 ? * MON"  # Monday at 2 AM
  timezone_id: "Africa/Lagos"
```

Then redeploy:
```bash
databricks bundle deploy -t dev
```

### Monitoring

Monitor job runs:

1. **Via UI:**
   - Navigate to **Workflows**
   - Click on the pipeline job
   - View run history and logs

2. **Via CLI:**
```bash
# List recent runs
databricks jobs runs list --job-id <JOB_ID> --limit 10

# Get run details
databricks jobs runs get --run-id <RUN_ID>
```

## Accessing Outputs

After a successful run, outputs are available in:

```
/Volumes/eha/cholera_prediction/predictions/
├── Cholera_Prediction_Report_Complete.pdf
├── cholera_predictions.xlsx
├── future_predictions_12weeks.xlsx
├── cholera_maps.png
└── analysis_charts.png
```

**Download outputs:**

```bash
# Using CLI (Unity Catalog volumes)
databricks fs cp /Volumes/eha/cholera_prediction/predictions/Cholera_Prediction_Report_Complete.pdf ./Cholera_Report.pdf

# Or use the Databricks UI
```

## Troubleshooting

### Bundle Validation Fails

**Error:** "Invalid bundle configuration"

**Solution:**
- Check YAML syntax in `databricks.yml` and resource files
- Ensure all required fields are populated
- Run: `databricks bundle validate -t dev`

### Job Fails to Run

**Error:** "Cluster creation failed"

**Solution:**
- Verify cluster node type is available in your workspace
- Check if you have sufficient quota for VMs
- Try a smaller node type (e.g., `Standard_DS2_v2`)

### GEE Authentication Fails

**Error:** "Failed to authenticate with Google Earth Engine"

**Solution:**
- Verify GEE secrets are set correctly
- Check service account has proper permissions
- Test GEE authentication in a notebook:
```python
import ee
ee.Initialize()
```

### Volume Access Denied

**Error:** "Permission denied: /Volumes/..."

**Solution:**
- Verify Unity Catalog is enabled
- Check you have CREATE/READ/WRITE permissions on catalog/schema
- Ensure volumes are created: `databricks bundle deploy -t dev`

### Data Not Found

**Error:** "FileNotFoundError: Data/LGA.shp"

**Solution:**
- Upload data to correct volume path
- Verify paths in notebooks match volume structure
- Use: `databricks fs ls dbfs:/Volumes/eha/cholera_prediction/input_data/`

## CI/CD Integration

### GitHub Actions

Create `.github/workflows/databricks-deploy.yml`:

```yaml
name: Deploy to Databricks

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install Databricks CLI
        run: pip install databricks-cli
      
      - name: Configure Databricks
        env:
          DATABRICKS_HOST: ${{ secrets.DATABRICKS_HOST }}
          DATABRICKS_TOKEN: ${{ secrets.DATABRICKS_TOKEN }}
        run: |
          echo "$DATABRICKS_HOST" > ~/.databrickscfg
          echo "$DATABRICKS_TOKEN" >> ~/.databrickscfg
      
      - name: Deploy Bundle
        run: databricks bundle deploy -t prod
```

### Azure DevOps

Similar pipeline can be configured in Azure DevOps with Databricks tasks.

## Best Practices

1. **Version Control**
   - Commit `databricks.yml` and resource files to Git
   - Use branches for development
   - Tag releases for production deployments

2. **Environment Separation**
   - Keep dev and prod in separate workspaces
   - Use service principals for prod
   - Test thoroughly in dev before prod deployment

3. **Data Management**
   - Use Unity Catalog volumes for data storage
   - Back up data regularly
   - Version your datasets

4. **Monitoring**
   - Set up email notifications (configured in job YAML)
   - Monitor job run times
   - Review logs regularly

5. **Cost Optimization**
   - Use autoscaling clusters
   - Set auto-termination timeouts
   - Choose appropriate VM sizes
   - Schedule jobs during off-peak hours

## Updating the Pipeline

To update notebooks or configuration:

1. **Make changes locally:**
   - Edit notebooks in `databricks_notebooks/`
   - Update configuration in `resources/`

2. **Validate changes:**
```bash
databricks bundle validate -t dev
```

3. **Deploy updates:**
```bash
databricks bundle deploy -t dev
```

4. **Test in development:**
   - Run the job manually
   - Verify outputs

5. **Deploy to production:**
```bash
databricks bundle deploy -t prod
```

## Cleanup

To remove deployed resources:

```bash
# Development
databricks bundle destroy -t dev

# Production
databricks bundle destroy -t prod
```

**Warning:** This will delete all deployed resources including jobs and notebooks in the workspace.

## Support

For issues or questions:
- Check Databricks documentation: https://docs.databricks.com/
- Review DAB documentation: https://docs.databricks.com/dev-tools/bundles/
- Contact eHealth Africa Disease Modeling team

## Additional Resources

- [Databricks Asset Bundles Documentation](https://docs.databricks.com/dev-tools/bundles/)
- [Databricks CLI Reference](https://docs.databricks.com/dev-tools/cli/)
- [Unity Catalog Documentation](https://docs.databricks.com/data-governance/unity-catalog/)
- [Google Earth Engine Authentication](https://developers.google.com/earth-engine/guides/service_account)

## Version History

**v1.0 (2025-10-29)**
- Initial Databricks Asset Bundle implementation
- Automated pipeline deployment
- Unity Catalog integration
- Multi-environment support (dev/prod)
