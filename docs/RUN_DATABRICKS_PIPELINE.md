# 🚀 Run Complete Databricks Pipeline

**Purpose**: Generate prediction files by running the complete ML pipeline starting from your uploaded cholera data.

## ⚠️ **Why Start from Environmental Data Extraction?**

The Google Earth Engine (GEE) environmental data extraction **must be specific to the LGAs in your uploaded cholera dataset**. This is why the pipeline needs to:

1. 📋 **Read your cholera data** to identify which LGAs need environmental data
2. 🌍 **Extract environmental data** (weather, NDVI, etc.) from GEE for those specific LGAs  
3. 👥 **Get socioeconomic data** for those locations
4. 🔄 **Merge everything** together
5. 🤖 **Train models** and generate predictions

## ✅ **Automated Pipeline Execution**

Your Streamlit app now **automatically runs the complete Databricks pipeline** - no manual steps needed!

### **Step 1: Open Databricks Workspace**

Go to: **https://1233387161743825.5.gcp.databricks.com**

### **Step 2: Ensure Cluster is Running**

1. Click **Compute** in the left sidebar
2. Find cluster **`epidemia`**
3. If stopped, click **Start**
4. Wait for it to show **Running** status

### **Step 3: Use Streamlit to Run Pipeline Automatically**

**No manual notebook execution needed!** 

1. **Go to your Streamlit app**: http://localhost:8501
2. **Navigate to**: 🚀 Run Pipeline page
3. **Choose pipeline mode**:
   - ✅ **Full Pipeline** (recommended for new data): Extracts GEE data for your LGAs
   - ⏭️ **Skip Environmental**: Only if data already exists for your LGAs
4. **Click**: 🚀 Execute Complete Pipeline
5. **Watch progress**: Real-time monitoring with progress bars
6. **Wait for completion**: 45-70 minutes for full pipeline

#### **What the Automated Pipeline Runs:**

**Full Pipeline (5 notebooks):**
1. **GEE Environmental Extraction** → Gets weather/NDVI for your LGAs (~20-40 min)
2. **Socioeconomic Data** → Population/wealth data for your LGAs (~2-5 min)
3. **Merge All Data** → Combines cholera + environmental + socioeconomic (~5 min)
4. **Train & Predict** → ML training and predictions (~15 min)
5. **Generate PDF Report** → Maps and charts (~5 min)

**Skip Environmental (3 notebooks):**
- Starts from step 3 if environmental data already exists (~25 min total)

### **Step 4: Verify Files Created**

After all notebooks complete successfully:

1. **Return to your Streamlit app**
2. Go to **🚀 Run Pipeline** page
3. Click **🔄 Check Pipeline Status**
4. You should now see files listed:
   - ✅ future_predictions_12weeks.xlsx
   - ✅ cholera_predictions.xlsx  
   - ✅ model_results.csv

### **Step 5: Test Streamlit App**

1. **Refresh your Streamlit app** (F5)
2. Go to **📈 Results & Reports**
3. **Future Forecast tab** should now show data instead of errors
4. **Downloads tab** should show working download buttons

## 🎯 **Expected Results**

After running the pipeline:

- ✅ **Dashboard** shows real-time predictions
- ✅ **Future Forecast** displays 12-week predictions  
- ✅ **Model Performance** shows actual metrics
- ✅ **Downloads** work with real files from Unity Catalog
- ✅ **No more "Path does not exist" errors**

## ⏱️ **Time Required**

- **Notebook 1** (Merge): ~5 minutes
- **Notebook 2** (Train/Predict): ~10-15 minutes  
- **Notebook 3** (PDF Report): ~5 minutes
- **Total**: ~20-25 minutes

## 🔍 **Troubleshooting**

### If notebook fails:
1. Check cluster status (should be Running)
2. Look at error messages in failed cells
3. Re-run individual cells that failed
4. Ensure data exists in input_data volume

### If files still missing:
1. Check notebook outputs for error messages
2. Verify Unity Catalog permissions
3. Use Streamlit **Diagnostics** page to see what exists

### Common issues:
- **Cluster stopped**: Start the `epidemia` cluster first
- **Out of memory**: Cluster will auto-scale (2-5 workers)
- **Unity Catalog access**: Should work with your current setup

## 🎉 **Success Indicators**

You'll know it worked when:

1. **All notebook cells** show ✅ (no errors)
2. **Streamlit diagnostics** shows files in volumes
3. **Future Forecast** page displays data
4. **Download buttons** actually download files
5. **No more "PATH_NOT_FOUND" errors**

## 📞 **Next Steps**

After successful pipeline run:
1. **Test all Streamlit features** 
2. **Download predictions** for your analysis
3. **Use the PDF report** for presentations
4. **Set up scheduled runs** if needed

---

**🎯 The goal is to populate Unity Catalog with the prediction files so your Streamlit app can access real data instead of showing errors.**
