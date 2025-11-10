# Google Earth Engine Authentication on Databricks

This guide explains how to authenticate Google Earth Engine (GEE) on Databricks for the environmental data extraction.

## 📋 **Prerequisites**

- Google Cloud Project with Earth Engine API enabled
- Service Account with Earth Engine permissions
- Service Account JSON key file

---

## 🔧 **Step 1: Create GEE Service Account**

### **1.1 Go to Google Cloud Console**
https://console.cloud.google.com

### **1.2 Create/Select Project**
- Create a new project or select existing one
- Enable **Earth Engine API**
  - Go to **APIs & Services** → **Library**
  - Search for "Earth Engine API"
  - Click **Enable**

### **1.3 Create Service Account**
1. Go to **IAM & Admin** → **Service Accounts**
2. Click **Create Service Account**
3. Name: `databricks-gee-service`
4. Description: `Service account for Databricks GEE access`
5. Click **Create and Continue**

### **1.4 Grant Permissions**
- Skip role assignment for now (Earth Engine uses separate registration)
- Click **Done**

### **1.5 Create JSON Key**
1. Click on the created service account
2. Go to **Keys** tab
3. Click **Add Key** → **Create new key**
4. Select **JSON** format
5. Click **Create**
6. **Save the JSON file** (e.g., `gee-service-account.json`)

### **1.6 Register with Earth Engine**
1. Go to: https://signup.earthengine.google.com/
2. Sign in with Google account
3. Register the **service account email** (found in JSON file)
   - Email format: `databricks-gee-service@YOUR-PROJECT.iam.gserviceaccount.com`
4. Wait for approval (usually instant for Cloud projects)

---

## 📤 **Step 2: Upload Service Account Key to Databricks**

### **Option A: Using Databricks Secrets (Recommended)**

```bash
# Install Databricks CLI (if not installed)
pip install databricks-cli

# Configure CLI
databricks configure --token

# Create secret scope
databricks secrets create-scope --scope gee-secrets

# Store the entire JSON file as a secret
databricks secrets put --scope gee-secrets --key service-account-json --binary-file gee-service-account.json
```

### **Option B: Using DBFS FileStore**

```bash
# Upload service account JSON to DBFS
databricks fs cp gee-service-account.json dbfs:/FileStore/keys/gee-service-account.json
```

### **Option C: Using Unity Catalog Volume**

```bash
# Upload to Unity Catalog volume
databricks fs cp gee-service-account.json /Volumes/eha/cholera_prediction/input_data/gee-service-account.json
```

---

## 🔐 **Step 3: Update Databricks Notebook to Use Authentication**

The notebook (`00_extract_weekly_checkpoint.py`) now attempts default authentication first. If that fails, you can use one of these methods:

### **Method 1: Using Databricks Secrets**

Add this cell at the beginning of the notebook (after imports):

```python
# COMMAND ----------

# Authenticate with GEE using service account from Databricks Secrets
import json

# Get service account JSON from secrets
service_account_json = dbutils.secrets.get(scope="gee-secrets", key="service-account-json")
service_account_info = json.loads(service_account_json)

# Initialize Earth Engine with service account
credentials = ee.ServiceAccountCredentials(
    email=service_account_info['client_email'],
    key_data=service_account_json
)
ee.Initialize(credentials)

print("✅ GEE authenticated with service account")
```

### **Method 2: Using DBFS File**

```python
# COMMAND ----------

# Authenticate with GEE using service account from DBFS
service_account_key = "/dbfs/FileStore/keys/gee-service-account.json"

credentials = ee.ServiceAccountCredentials(
    email=None,
    key_file=service_account_key
)
ee.Initialize(credentials)

print("✅ GEE authenticated with service account")
```

### **Method 3: Using Unity Catalog Volume**

```python
# COMMAND ----------

# Authenticate with GEE using service account from Unity Catalog volume
import json
import tempfile
import os

# Copy from volume to temp location
volume_path = "/Volumes/eha/cholera_prediction/input_data/gee-service-account.json"
temp_key = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
temp_key_path = temp_key.name
temp_key.close()

dbutils.fs.cp(volume_path, f"file://{temp_key_path}")

# Initialize with service account
credentials = ee.ServiceAccountCredentials(
    email=None,
    key_file=temp_key_path
)
ee.Initialize(credentials)

# Clean up
os.remove(temp_key_path)

print("✅ GEE authenticated with service account")
```

---

## ✅ **Step 4: Test Authentication**

Add this test cell to verify GEE is working:

```python
# COMMAND ----------

# Test GEE access
print("Testing GEE access...")

# Try to access a simple image collection
chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
count = chirps.filterDate('2024-01-01', '2024-01-07').size().getInfo()

print(f"✅ GEE is working! Found {count} CHIRPS images for Jan 1-7, 2024")

# Test with Nigeria bounds
nigeria_bounds = ee.Geometry.Rectangle([2.6917, 4.2406, 14.5771, 13.8659])
precip = chirps.filterDate('2024-01-01', '2024-01-07').select('precipitation').mean()
precip_value = precip.reduceRegion(
    reducer=ee.Reducer.mean(),
    geometry=nigeria_bounds,
    scale=5000
).getInfo()

print(f"✅ Nigeria precipitation test: {precip_value}")
```

---

## 🚀 **Step 5: Deploy and Run**

```bash
# Deploy updated notebook
databricks bundle deploy -t dev

# Run the pipeline (Task 1 will now extract GEE data)
databricks bundle run cholera_prediction_pipeline -t dev
```

---

## ⚠️ **Important Notes**

1. **Service Account Email:** Keep it safe, it's in the JSON file
2. **JSON Key:** Never commit to Git! Add `*.json` to `.gitignore`
3. **Permissions:** Service account needs Earth Engine API access
4. **Quotas:** Earth Engine has usage quotas
   - If exceeded, extraction will slow down or fail
   - Consider running extraction during off-peak hours
5. **Runtime:** Expect **15-20 minutes per LGA**
   - For 17 LGAs in Yobe: ~5-6 hours total
   - Checkpoints allow resuming if interrupted

---

## 🔍 **Troubleshooting**

### **Error: "Earth Engine not initialized"**
- Verify service account JSON is uploaded correctly
- Check that service account is registered with Earth Engine
- Try the test cell above to verify authentication

### **Error: "User memory limit exceeded"**
- This is a GEE quota issue
- Reduce the number of weeks or LGAs processed at once
- Wait and retry (quotas reset daily)

### **Error: "Cannot access GEE service account"**
- Check Databricks secret scope name matches
- Verify file path if using DBFS or volumes
- Ensure JSON file was uploaded correctly

---

## 📊 **Expected Output**

After successful extraction, you'll have:

```
/Volumes/eha/cholera_prediction/processed_data/
├── environmental_data_excel/
│   └── environmental_weekly_data_20141031_to_20241130.xlsx
└── results/checkpoints/
    ├── checkpoint_Bade.xlsx
    ├── checkpoint_Bursari.xlsx
    ├── checkpoint_Damaturu.xlsx
    └── ...
```

The final Excel file will contain:
- **Columns:** lga_name, state_name, week_start, week_end, year, epi_week, elevation_mean, slope_mean, aspect_mean, precipitation_total, lst_day_mean, lst_night_mean, ndvi_mean
- **Rows:** ~530 weeks × N LGAs (10+ years of weekly data)
