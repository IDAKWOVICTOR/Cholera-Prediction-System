# Databricks notebook source
# MAGIC %md
# MAGIC # Merge Environmental, Socio-Economic, and Epidemiological Data
# MAGIC 
# MAGIC Creates a complete dataset ready for modeling by combining:
# MAGIC - Weekly environmental data from GEE
# MAGIC - Socioeconomic indicators (RWI, Population)
# MAGIC - Epidemiological case data
# MAGIC 
# MAGIC Adds features:
# MAGIC - Lagged cases (1, 2, 4 weeks)
# MAGIC - Rolling averages (4, 8 weeks)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup and Imports

# COMMAND ----------

import pandas as pd
import numpy as np
from pathlib import Path

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configure Databricks Paths

# COMMAND ----------

# Get catalog and schema from job configuration
catalog_name = spark.conf.get("catalog_name", "eha")
schema_name = spark.conf.get("schema_name", "cholera_prediction")

# Volume paths
input_volume = f"/Volumes/{catalog_name}/{schema_name}/input_data"
processed_volume = f"/Volumes/{catalog_name}/{schema_name}/processed_data"

# File paths
env_excel_dir = f"{processed_volume}/environmental_data_excel"
socio_data_path = f"{processed_volume}/environmental_data_excel/socioeconomic_data.xlsx"
epi_data_path = f"{input_volume}/Yobe State Cholera Line list (State Modified Template) 01122024.xlsx"

# Output paths
output_dir = f"{processed_volume}/merged_data"
dbutils.fs.mkdirs(output_dir)

print("="*80)
print("MERGING ALL DATA SOURCES")
print("="*80)
print(f"Catalog: {catalog_name}")
print(f"Schema: {schema_name}")
print(f"Output directory: {output_dir}")
print(f"Env excel dir: {env_excel_dir}")

# Debug: List all files in the input directories
print("\n" + "="*80)
print("DEBUG: LISTING INPUT DIRECTORIES")
print("="*80)
try:
    print(f"\nContents of {env_excel_dir}:")
    display(dbutils.fs.ls(env_excel_dir))
    
    print(f"\nContents of {input_volume}:")
    display(dbutils.fs.ls(input_volume))
    
    print(f"\nContents of {processed_volume}:")
    display(dbutils.fs.ls(processed_volume))
    
except Exception as e:
    print(f"Error listing directories: {e}")
    print("Continuing with merge process...")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Data Sources

# COMMAND ----------

# ===============================================================
# 1. Load Environmental Data (weekly) - required for accurate predictions
# ===============================================================
print("\n1. Loading environmental data...")

from pyspark.sql.utils import AnalysisException

catalog_name = "eha"
schema_name = "cholera_prediction"
table_name = "environmental_data"

try:
    full_table_name = f"{catalog_name}.{schema_name}.{table_name}"
    print(f"   🔍 Reading from Unity Catalog table: {full_table_name}")
    
    # Load directly from Databricks table
    df_env = spark.table(full_table_name)

    # Convert to pandas if needed for downstream processing
    df_env = df_env.toPandas()

    print(f"   ✅ Loaded {len(df_env)} environmental records successfully")
    print(f"   Columns: {list(df_env.columns)}")

except AnalysisException:
    print("   ❌ Environmental data table not found in Unity Catalog.")
    print(f"   Looked for: {full_table_name}")
    print("   ⚠️ Ensure Task 1 (extract_weekly_environmental_data) has been executed.")
    dbutils.notebook.exit("ENV_TABLE_NOT_FOUND")

except Exception as e:
    print(f"   ❌ Error loading environmental data: {e}")
    print(f"   ⚠️ Environmental data is required for accurate predictions")
    raise

# COMMAND ----------

# ===============================================================
# 2. Load Socioeconomic Data - supports contextual model features
# ===============================================================
print("\n" + "="*80)
print("2. LOADING SOCIOECONOMIC DATA")
print("="*80)

from pyspark.sql.utils import AnalysisException

catalog_name = "eha"
schema_name = "cholera_prediction"
table_name = "socioeconomic_data"

try:
    full_table_name = f"{catalog_name}.{schema_name}.{table_name}"
    print(f"   🔍 Reading from Unity Catalog table: {full_table_name}")

    # Load directly from Databricks table
    df_socio = spark.table(full_table_name)

    # Convert to pandas if needed for downstream operations
    df_socio = df_socio.toPandas()

    print(f"   ✅ Successfully loaded {len(df_socio)} socioeconomic records")
    print(f"   Columns: {list(df_socio.columns)}")
    print("   First few rows:")
    display(df_socio.head(2))

except AnalysisException:
    print("   ❌ Socioeconomic data table not found in Unity Catalog.")
    print(f"   Looked for: {full_table_name}")
    print("   ⚠️ Ensure that the socioeconomic data ingestion task completed successfully.")
    dbutils.notebook.exit("SOCIO_TABLE_NOT_FOUND")

except Exception as e:
    print(f"   ❌ ERROR in socioeconomic data loading: {e}")
    print("   ⚠️ Socioeconomic data is essential for model context enrichment.")
    raise


# COMMAND ----------

# Load epidemiological data
# Use the correct path for epidemiological data in Unity Catalog
epi_volume = f"/Volumes/{catalog_name}/{schema_name}/cholera_data/raw/epi"

print("\n3. Loading epidemiological data...")

# Try to detect the correct cholera line list Excel file
try:
    files_list = dbutils.fs.ls(epi_volume)
    epi_files = [f.name for f in files_list if f.name.lower().endswith(".xlsx")]
    cholera_files = [f for f in epi_files if "cholera" in f.lower() and "line" in f.lower()]
    
    if cholera_files:
        epi_data_path = f"{epi_volume}/{cholera_files[0]}"
        print(f"   ✅ Found epidemiological file: {cholera_files[0]}")
    else:
        # Fallback to the known file in the correct path
        epi_data_path = f"{epi_volume}/Yobe State Cholera Line list (State Modified Template) 01122024.xlsx"
        print(f"   ⚠️ Using fallback epidemiological file path")
        
except Exception as e:
    print(f"⚠️ Error listing files in {epi_volume}: {e}")
    # Fallback to the known file in the correct path
    epi_data_path = f"{epi_volume}/Yobe State Cholera Line list (State Modified Template) 01122024.xlsx"
    print(f"   Using fallback epidemiological file path")

# Load the Excel file from the Unity Catalog volume path  
try:
    print(f"\n📂 Loading epidemiological data from: {epi_data_path}")
    df_epi = pd.read_excel(epi_data_path)

    print(f"   ✅ Successfully loaded {len(df_epi)} records")
    print(f"   📊 Columns: {list(df_epi.columns)}")
    print("\nFirst few rows:")
    display(df_epi.head(2))

except Exception as e:
    print(f"❌ ERROR loading epidemiological data: {e}")
    print(f"Available files in epi volume:")
    try:
        display(dbutils.fs.ls(epi_volume))
    except:
        print("Could not list epi volume contents")
    print(f"Available files in input volume:")
    try:
        display(dbutils.fs.ls(input_volume))
    except:
        print("Could not list input volume contents")
    raise RuntimeError(f"Failed to load epidemiological data from {epi_data_path}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Epidemiological Data

# COMMAND ----------

# Find date and location columns in epi data
date_cols = [col for col in df_epi.columns if any(x in col.lower() for x in ['date', 'onset'])]
lga_cols = [col for col in df_epi.columns if 'lga' in col.lower()]

if date_cols:
    date_col = date_cols[0]
    print(f"Using date column: {date_col}")
    df_epi[date_col] = pd.to_datetime(df_epi[date_col], errors='coerce')
    df_epi = df_epi.dropna(subset=[date_col])
else:
    print("❌ ERROR: No date column found in epi data")
    dbutils.notebook.exit("NO_DATE_COLUMN")

if lga_cols:
    lga_col_epi = lga_cols[0]
    print(f"Using LGA column: {lga_col_epi}")
    df_epi[lga_col_epi] = df_epi[lga_col_epi].str.strip().str.title()
else:
    print("❌ ERROR: No LGA column found in epi data")
    dbutils.notebook.exit("NO_LGA_COLUMN")

# COMMAND ----------

# Create epi week and year
df_epi['year'] = df_epi[date_col].dt.isocalendar().year
df_epi['epi_week'] = df_epi[date_col].dt.isocalendar().week

print(f"\nEpi data date range:")
print(f"  Min: {df_epi[date_col].min()}")
print(f"  Max: {df_epi[date_col].max()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Aggregate Cases by Week

# COMMAND ----------

# Aggregate cases by LGA and epi week
print("\n4. Aggregating cases by LGA and epi week...")
cases_weekly = df_epi.groupby([lga_col_epi, 'year', 'epi_week']).size().reset_index(name='case_count')
cases_weekly.rename(columns={lga_col_epi: 'lga_name'}, inplace=True)
print(f"   ✅ {len(cases_weekly)} weekly case records")

# Show case distribution
print(f"\nCase distribution by LGA:")
case_summary = cases_weekly.groupby('lga_name')['case_count'].sum().sort_values(ascending=False)
print(case_summary)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Merge Datasets

# COMMAND ----------

import pandas as pd

# Merge datasets
print("\n5. Merging datasets...")

# Ensure environmental data includes year and epi_week for weekly alignment
if 'week_start' in df_env.columns:
    print("   🧭 Extracting 'year' and 'epi_week' from environmental 'week_start' column...")
    df_env['week_start'] = pd.to_datetime(df_env['week_start'], errors='coerce')
    df_env = df_env.dropna(subset=['week_start'])
    df_env['year'] = df_env['week_start'].dt.isocalendar().year
    df_env['epi_week'] = df_env['week_start'].dt.isocalendar().week
elif not all(col in df_env.columns for col in ['year', 'epi_week']):
    print("   ⚠️ No week_start column found. Checking if year and epi_week already exist...")
    if 'year' not in df_env.columns:
        df_env['year'] = 2024
    if 'epi_week' not in df_env.columns:
        df_env['epi_week'] = range(1, len(df_env) + 1)

# Debug: Check environmental data columns before merge
print(f"   🔍 Environmental data columns: {list(df_env.columns)}")
print(f"   🔍 Environmental data shape: {df_env.shape}")

# Merge environmental with socioeconomic data
print("   Merging environmental with socioeconomic data...")
df_merged = df_env.merge(
    df_socio[['lga_name', 'rwi_mean', 'rwi_std']],
    on='lga_name',
    how='left'
)
print(f"   ✅ Merged dataset (env + socio): {len(df_merged)} records")
print(f"   🔍 After env+socio merge columns: {list(df_merged.columns)}")

# Prepare epidemiological data
print("\n6. Preparing epidemiological data for merge...")

# Use the cases_weekly that was already created from df_epi
print("   📊 Using weekly case counts already aggregated...")
epi_weekly = cases_weekly.copy()

# Merge with epidemiological data (directly using epi_weekly)
print("\n7. Merging with epidemiological data (directly)...")
df_final = df_merged.merge(
    epi_weekly,
    on=['lga_name', 'year', 'epi_week'],
    how='left'
)

print(f"   📊 After merge - columns available: {list(df_final.columns)}")
print(f"   📊 After merge - shape: {df_final.shape}")

# Fill missing case counts with 0 (weeks with no reported cases)
df_final['case_count'] = df_final['case_count'].fillna(0).astype(int)

# Fill missing socioeconomic and population values
df_final['rwi_mean'] = df_final['rwi_mean'].fillna(df_final['rwi_mean'].mean())
df_final['rwi_std'] = df_final['rwi_std'].fillna(0)
if 'population_total' in df_final.columns:
    df_final['population_total'] = df_final['population_total'].fillna(200000)
else:
    df_final['population_total'] = 200000  # Default fallback

print(f"   ✅ Final merged dataset: {len(df_final)} records")
print(f"   Columns: {list(df_final.columns)}")

display(df_final.head(5))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Lagged Features

# COMMAND ----------

# Add lagged features (previous week's cases)
print("\n7. Creating lagged features...")
df_final = df_final.sort_values(['lga_name', 'year', 'epi_week'])

# Lagged cases
for lag in [1, 2, 4]:
    df_final[f'cases_lag_{lag}w'] = df_final.groupby('lga_name')['case_count'].shift(lag).fillna(0)

# Rolling averages
for window in [4, 8]:
    df_final[f'cases_rolling_{window}w'] = df_final.groupby('lga_name')['case_count'].transform(
        lambda x: x.rolling(window, min_periods=1).mean()
    )

print(f"   ✅ Added lagged and rolling features")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save Merged Dataset

# COMMAND ----------

# Save to Databricks volumes
output_excel = f"{output_dir}/cholera_merged_dataset.xlsx"
output_csv = f"{output_dir}/cholera_merged_dataset.csv"

# Ensure output directory exists
print("\n" + "="*80)
print("VERIFYING OUTPUT DIRECTORY")
print("="*80)
try:
    print(f"Creating/verifying output directory: {output_dir}")
    dbutils.fs.mkdirs(output_dir)
    print(f"Directory exists: {dbutils.fs.ls(output_dir)}")
except Exception as e:
    print(f"❌ ERROR creating output directory: {e}")
    print("Trying to create parent directory...")
    parent_dir = "/".join(output_dir.split("/")[:-1])
    dbutils.fs.mkdirs(parent_dir)
    dbutils.fs.mkdirs(output_dir)
    print(f"Created directory structure: {output_dir}")

print("\n" + "="*80)
print("FINAL MERGED DATASET")
print("="*80)
print(f"Total rows: {len(df_final)}")
print(f"Columns: {list(df_final.columns)}")
print("\nFirst few rows:")
display(df_final.head(3))

try:
    # Save using tempfile for Unity Catalog volumes (as shown in environmental extraction)
    import tempfile
    import os
    
    # Save CSV
    temp_csv = tempfile.NamedTemporaryFile(delete=False, suffix='.csv')
    temp_csv_path = temp_csv.name
    temp_csv.close()
    
    df_final.to_csv(temp_csv_path, index=False)
    dbutils.fs.cp(f"file://{temp_csv_path}", output_csv)
    os.remove(temp_csv_path)
    print(f"✅ Successfully saved CSV to: {output_csv}")
    
    # Save Excel
    temp_excel = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
    temp_excel_path = temp_excel.name
    temp_excel.close()
    
    df_final.to_excel(temp_excel_path, index=False)
    dbutils.fs.cp(f"file://{temp_excel_path}", output_excel)
    os.remove(temp_excel_path)
    print(f"✅ Successfully saved Excel to: {output_excel}")
    
except Exception as e:
    print(f"❌ Error saving files: {str(e)}")
    print(f"Output directory: {output_dir}")
    print("Directory contents:")
    try:
        print(dbutils.fs.ls(output_dir))
    except Exception as ls_error:
        print(f"Could not list directory: {ls_error}")
    raise

print("\n" + "="*70)
print("MERGE COMPLETE!")
print("="*70)
print(f"Output files:")
print(f"  Excel: {output_excel}")
print(f"  CSV: {output_csv}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Display Summary

# COMMAND ----------

print(f"\nDataset summary:")
print(f"  Total records: {len(df_final)}")
print(f"  LGAs: {df_final['lga_name'].nunique()}")

# Check for date columns and handle missing ones gracefully
date_info = "Date range not available"
if 'week_start' in df_final.columns and 'week_end' in df_final.columns:
    date_info = f"{df_final['week_start'].min()} to {df_final['week_end'].max()}"
elif 'date' in df_final.columns:
    date_info = f"{df_final['date'].min()} to {df_final['date'].max()}"
elif 'year' in df_final.columns and 'epi_week' in df_final.columns:
    min_year = df_final['year'].min()
    max_year = df_final['year'].max()
    min_week = df_final[df_final['year'] == min_year]['epi_week'].min()
    max_week = df_final[df_final['year'] == max_year]['epi_week'].max()
    date_info = f"Year {min_year} Week {min_week} to Year {max_year} Week {max_week}"

print(f"  Date range: {date_info}")
print(f"  Total cases: {df_final['case_count'].sum()}")
print(f"  Weeks with cases: {(df_final['case_count'] > 0).sum()}")
print(f"\nColumns ({len(df_final.columns)}):")
print(f"  {df_final.columns.tolist()}")

# Display first few records
print(f"\nFirst few records:")
display(df_final.head(10))

# Show case distribution
print(f"\nCase distribution by LGA:")
display(df_final.groupby('lga_name')['case_count'].sum().sort_values(ascending=False))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save to Delta Table (Optional)

# COMMAND ----------

# Optionally save as Delta table for better performance
# This enables SQL queries and better integration with Databricks

try:
    # Convert to Spark DataFrame
    spark_df = spark.createDataFrame(df_final)
    
    # Define Delta table path
    delta_table_name = f"{catalog_name}.{schema_name}.cholera_merged_data"
    
    # Write to Delta
    spark_df.write.format("delta").mode("overwrite").saveAsTable(delta_table_name)
    
    print(f"\n✅ Data also saved to Delta table: {delta_table_name}")
    print(f"   You can now query it using SQL:")
    print(f"   SELECT * FROM {delta_table_name}")
    
except Exception as e:
    print(f"\n⚠️  Could not save to Delta table: {e}")
    print(f"   File outputs are still available in volumes.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exit Successfully

# COMMAND ----------

dbutils.notebook.exit("SUCCESS")
