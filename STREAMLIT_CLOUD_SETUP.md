# 🚀 Streamlit Cloud Deployment Guide

## 🔧 **Setting Up Secrets for Streamlit Cloud**

### **Step 1: Deploy to Streamlit Cloud**

1. **Go to**: https://share.streamlit.io/
2. **Connect your GitHub account**
3. **Select repository**: `VictorIdakwo/Cholera_Prediction_System`
4. **Main file path**: `streamlit_app/app_databricks_local.py`
5. **Click "Deploy"**

### **Step 2: Configure Secrets**

In your Streamlit Cloud dashboard:

1. **Go to your app** → **Settings** → **Secrets**
2. **Paste this configuration** (replace with your actual values):

```toml
[databricks]
server_hostname = "1233387161743825.5.gcp.databricks.com"
http_path = "/sql/1.0/warehouses/b5575df557d1ad9b"
access_token = "YOUR_DATABRICKS_TOKEN_HERE"

[unity_catalog]
catalog_name = "eha"
schema_name = "cholera_prediction"
```

### **Step 3: Get Your Databricks Token**

1. **Login to Databricks**: https://1233387161743825.5.gcp.databricks.com/
2. **Click your profile** (top right) → **User Settings**
3. **Go to "Developer"** → **Access tokens**
4. **Generate new token**:
   - Comment: "Streamlit App"
   - Lifetime: 90 days (or as needed)
5. **Copy the token** and paste it in Streamlit Cloud secrets

### **Step 4: Test the Deployment**

After setting secrets:
1. **Streamlit will restart** automatically
2. **Check connection** in the sidebar
3. **Should see**: "✅ Connected to Databricks"
4. **Test features**:
   - Dashboard should load data
   - Quick Stats should show numbers
   - Future Forecast should display predictions

## 🔒 **Security Best Practices**

### **Never commit secrets to Git:**
- ✅ Tokens are in Streamlit Cloud secrets (secure)
- ✅ `secrets.toml` is in `.gitignore` 
- ✅ All hardcoded tokens removed from code

### **Token Management:**
- **Rotate tokens** every 90 days
- **Use minimal permissions** (only what the app needs)
- **Monitor usage** in Databricks console

## 🐛 **Troubleshooting**

### **"Failed to connect to Databricks"**
- **Check token**: Make sure it's correct in secrets
- **Check workspace**: Ensure Databricks workspace is running
- **Check SQL Warehouse**: Ensure compute is available

### **"No forecast data available"**
- **Run pipeline first**: Execute notebooks in Databricks
- **Check file paths**: Verify Excel files exist in volumes
- **Check permissions**: Ensure token has read access to Unity Catalog

### **App crashes on startup**
- **Check logs** in Streamlit Cloud dashboard
- **Verify secrets format**: Must be valid TOML syntax
- **Check imports**: All required packages in requirements.txt

## 🎯 **Expected URL Structure**

Your deployed app will be available at:
**https://your-app-name.streamlit.app/**

## 📱 **Features That Will Work**

Once properly configured:
- ✅ **Dashboard**: Real-time data from Databricks
- ✅ **Upload Data**: File upload for new datasets  
- ✅ **Run Pipeline**: Trigger Databricks jobs (if configured)
- ✅ **Results & Reports**: View predictions and download PDFs
- ✅ **Interactive Maps**: Choropleth visualization
- ✅ **Quick Stats**: Sidebar metrics from live data

---

**🚀 Your Cholera Prediction System will be live on Streamlit Cloud with secure Databricks integration!**
