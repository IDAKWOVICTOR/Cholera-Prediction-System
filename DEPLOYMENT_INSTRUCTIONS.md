# 🚀 Complete Deployment Guide

## 🔧 **LOCAL DEVELOPMENT**

### **Method 1: Environment Variable (Recommended)**

1. **Set environment variable:**
   ```bash
   # Windows
   set DATABRICKS_TOKEN=your_databricks_token_here
   
   # Mac/Linux  
   export DATABRICKS_TOKEN=your_databricks_token_here
   ```

2. **Run Streamlit:**
   ```bash
   cd streamlit_app
   streamlit run app_databricks_local.py
   ```

### **Method 2: Local Secrets File**

1. **Create secrets file:** `streamlit_app/.streamlit/secrets.toml`
   ```toml
   [databricks]
   server_hostname = "1233387161743825.5.gcp.databricks.com"
   http_path = "/sql/1.0/warehouses/b5575df557d1ad9b"
   access_token = "your_databricks_token_here"
   
   [unity_catalog]
   catalog_name = "eha"
   schema_name = "cholera_prediction"
   ```

2. **Run Streamlit:**
   ```bash
   cd streamlit_app
   streamlit run app_databricks_local.py
   ```

## ☁️ **STREAMLIT CLOUD DEPLOYMENT**

### **Step 1: Deploy App**

1. **Go to:** https://share.streamlit.io/deploy
2. **Repository:** `VictorIdakwo/Cholera-Prediction-System`
3. **Branch:** `main`
4. **Main file path:** `streamlit_app/app_databricks_local.py`
5. **Click "Deploy"**

### **Step 2: Configure Secrets**

In your Streamlit Cloud app dashboard:
1. **Settings** → **Secrets**
2. **Add this configuration:**

```toml
[databricks]
server_hostname = "1233387161743825.5.gcp.databricks.com"
http_path = "/sql/1.0/warehouses/b5575df557d1ad9b"
access_token = "YOUR_DATABRICKS_TOKEN_HERE"

[unity_catalog]
catalog_name = "eha"
schema_name = "cholera_prediction"
```

## 🔑 **Getting Your Databricks Token**

1. **Login to Databricks:** https://1233387161743825.5.gcp.databricks.com/
2. **Click your profile** (top right) → **User Settings**
3. **Go to "Developer"** → **Access tokens**
4. **Generate new token:**
   - Comment: "Streamlit App"
   - Lifetime: 90 days (or as needed)
5. **Copy the token** and use in setup above

## ✅ **Authentication Priority**

The app tries authentication methods in this order:
1. **Streamlit secrets** (for Streamlit Cloud)
2. **Environment variable** (for local dev)
3. **Hardcoded fallback** (disabled for security)

## 🔍 **Testing Authentication**

The app will show you exactly which method is being used:
- ✅ "Using Databricks token from Streamlit secrets"
- ✅ "Using Databricks token from environment variable"
- ❌ "No valid Databricks token found"

## 🐛 **Troubleshooting**

### **"No valid authentication settings"**
- **Local:** Check environment variable or secrets.toml
- **Cloud:** Check Streamlit Cloud secrets configuration

### **"Connection timeout"**
- Check if Databricks workspace is running
- Verify SQL Warehouse is available

### **"Permission denied"**
- Verify token has read access to Unity Catalog
- Check token hasn't expired

## 🎯 **Features Available After Setup**

Once authentication works:
- ✅ **Dashboard:** Real-time metrics from Databricks
- ✅ **Quick Stats:** Live data in sidebar
- ✅ **Future Forecast:** 12-week predictions
- ✅ **PDF Downloads:** Direct from Streamlit
- ✅ **Interactive Maps:** Choropleth visualization
- ✅ **Excel Handling:** File downloads and previews

## 🔒 **Security Notes**

- ✅ **No tokens in GitHub:** All sensitive data removed
- ✅ **Environment-based:** Different configs for local/cloud
- ✅ **Secure secrets:** Streamlit Cloud manages encryption
- ✅ **Token rotation:** Generate new tokens every 90 days

---

**🚀 Your Cholera Prediction System works seamlessly both locally and on Streamlit Cloud!**
