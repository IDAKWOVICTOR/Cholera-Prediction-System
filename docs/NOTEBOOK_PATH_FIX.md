# 🔧 Fix Notebook Path Errors - Quick Solution

## ❌ **The Problem**
The pipeline fails with: `Unable to access the notebook "/databricks_notebooks/00_extract_weekly_checkpoint"`

This means the notebook paths in the Streamlit app don't match the actual locations in your Databricks workspace.

## ✅ **Quick Fix - Find Correct Paths**

### **Step 1: Use Streamlit Diagnostics**

1. **Run your Streamlit app**: `streamlit run app_databricks_local.py`
2. **Go to**: 🔍 Diagnostics page 
3. **Click**: "🔍 Find Pipeline Notebooks"
4. **Note down the actual paths** that are found

### **Step 2: Manual Check in Databricks**

1. **Go to**: https://1233387161743825.5.gcp.databricks.com
2. **Navigate**: Workspace → Browse folders
3. **Look for notebooks** with these names:
   - `00_extract_weekly_checkpoint` (or similar)
   - `01_extract_socioeconomic_data` 
   - `02_merge_all_data`
   - `03_train_predict_visualize`
   - `04_generate_pdf_report`

4. **Note the full paths**, e.g.:
   - `/Users/victor.idakwo@ehealthnigeria.org/00_extract_weekly_checkpoint`
   - `/Shared/cholera_pipeline/02_merge_all_data`
   - etc.

### **Step 3: Quick Manual Pipeline Run (Immediate Solution)**

Since the automated pipeline has path issues, **run the notebooks manually for now**:

1. **Open Databricks workspace**
2. **Start cluster** `epidemia` 
3. **Run notebooks in order** (attach each to `epidemia` cluster):

   **Full Pipeline:**
   1. Find and run `00_extract_weekly_checkpoint` (~20-40 min)
   2. Find and run `01_extract_socioeconomic_data` (~2-5 min)
   3. Find and run `02_merge_all_data` (~5 min)
   4. Find and run `03_train_predict_visualize` (~15 min)
   5. Find and run `04_generate_pdf_report` (~5 min)

   **Skip Environmental (faster):**
   1. Find and run `02_merge_all_data` (~5 min)
   2. Find and run `03_train_predict_visualize` (~15 min)
   3. Find and run `04_generate_pdf_report` (~5 min)

4. **After completion**: Refresh your Streamlit app → files will appear

## 🎯 **Common Notebook Locations**

The notebooks are likely in one of these locations:

- `/Users/victor.idakwo@ehealthnigeria.org/[notebook_name]`
- `/Shared/[folder_name]/[notebook_name]`
- `/[notebook_name]` (root level)
- `/cholera_pipeline/[notebook_name]`
- `/databricks_notebooks/[notebook_name]` (less likely)

## 🔄 **Future Fix**

Once you find the correct paths, I can update the Streamlit code to use them automatically.

## 🎉 **Expected Result**

After running the notebooks manually:

✅ Files will be created in Unity Catalog:
- `/Volumes/eha/cholera_prediction/predictions/future_predictions_12weeks.xlsx`
- `/Volumes/eha/cholera_prediction/predictions/cholera_predictions.xlsx`
- `/Volumes/eha/cholera_prediction/model_output/model_results.csv`
- `/Volumes/eha/cholera_prediction/predictions/Cholera_Prediction_Report_Complete.pdf`

✅ Streamlit app will work:
- 🔮 Future Forecast will show data
- 📥 Downloads will work
- 📊 Dashboard will display predictions

---

**💡 This will solve your immediate "file not found" errors while we fix the automated path detection.**
