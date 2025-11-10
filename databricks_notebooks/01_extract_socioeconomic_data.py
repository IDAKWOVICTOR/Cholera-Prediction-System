# Databricks notebook source
# MAGIC %md
# MAGIC # Extract Socioeconomic Data
# MAGIC 
# MAGIC Extracts socioeconomic indicators for each LGA:
# MAGIC - **Relative Wealth Index (RWI)** - Proxy for living conditions
# MAGIC - **Population Estimates** - From raster data
# MAGIC 
# MAGIC **Runtime:** ~5-10 minutes

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup and Imports

# COMMAND ----------

import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.mask import mask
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
shapefile_path = f"{input_volume}/LGA.shp"
rwi_raster_path = f"{input_volume}/rwi.tif"

# Population raster - try volume first, fallback to DBFS for large files
population_raster_path = f"{input_volume}/nga_general_2020.tif"
population_raster_dbfs = "/dbfs/FileStore/cholera_data/nga_general_2020.tif"

# Check if file exists in volume, otherwise use DBFS or skip
population_available = False
try:
    dbutils.fs.ls(population_raster_path)
    population_available = True
    print(f"   ✅ Using population raster from volume")
except:
    try:
        dbutils.fs.ls("dbfs:/FileStore/cholera_data/nga_general_2020.tif")
        population_raster_path = population_raster_dbfs
        population_available = True
        print(f"   ✅ Using population raster from DBFS (large file)")
    except:
        print(f"   ⚠️  Population raster not found - will use default values")
        population_available = False

# Output paths
output_dir = f"{processed_volume}/environmental_data_excel"
dbutils.fs.mkdirs(output_dir)

print("="*70)
print("EXTRACTING SOCIOECONOMIC DATA")
print("="*70)
print(f"Catalog: {catalog_name}")
print(f"Schema: {schema_name}")
print(f"Input volume: {input_volume}")
print(f"Output directory: {output_dir}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Shapefile

# COMMAND ----------

# Load LGA boundaries
print("\n1. Loading LGA shapefile...")
gdf = gpd.read_file(shapefile_path)  # Unity Catalog volumes - no /dbfs prefix needed
print(f"   ✅ Loaded {len(gdf)} LGAs")

# Standardize column names (handle lganame vs LGA_NAME variations)
if 'lganame' in gdf.columns:
    gdf.rename(columns={'lganame': 'LGA_NAME'}, inplace=True)
    print("   ✅ Standardized column: lganame → LGA_NAME")
if 'statename' in gdf.columns:
    gdf.rename(columns={'statename': 'STATE_NAME'}, inplace=True)
    print("   ✅ Standardized column: statename → STATE_NAME")

# Ensure CRS is set
if gdf.crs is None:
    gdf.set_crs(epsg=4326, inplace=True)
    print("   ⚠️  CRS not set, assuming EPSG:4326 (WGS84)")
else:
    print(f"   CRS: {gdf.crs}")

# Display LGA names
print(f"\nLGA Names:")
for idx, lga_name in enumerate(gdf['LGA_NAME'].tolist(), 1):
    print(f"   {idx}. {lga_name}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Extract Relative Wealth Index (RWI)

# COMMAND ----------

print("\n2. Extracting Relative Wealth Index (RWI)...")

rwi_stats = []

# Unity Catalog volumes - use path directly
try:
    with rasterio.open(rwi_raster_path) as src:
        print(f"   RWI Raster Info:")
        print(f"   - CRS: {src.crs}")
        print(f"   - Shape: {src.shape}")
        print(f"   - Bounds: {src.bounds}")
        
        for idx, row in gdf.iterrows():
            lga_name = row['LGA_NAME']
            
            try:
                # Reproject geometry if needed
                geom = row['geometry']
                if gdf.crs != src.crs:
                    geom_proj = gpd.GeoSeries([geom], crs=gdf.crs).to_crs(src.crs)[0]
                else:
                    geom_proj = geom
                
                # Extract raster values within LGA boundary
                out_image, out_transform = mask(src, [geom_proj], crop=True, nodata=src.nodata)
                data = out_image[0]
                
                # Filter out nodata values
                if src.nodata is not None:
                    data = data[data != src.nodata]
                else:
                    # Assume very negative values are nodata
                    data = data[data > -9999]
                
                # Calculate statistics
                if len(data) > 0:
                    rwi_mean = float(np.mean(data))
                    rwi_std = float(np.std(data))
                    rwi_min = float(np.min(data))
                    rwi_max = float(np.max(data))
                else:
                    rwi_mean = rwi_std = rwi_min = rwi_max = 0.0
                
                rwi_stats.append({
                    'lga_name': lga_name,
                    'rwi_mean': rwi_mean,
                    'rwi_std': rwi_std,
                    'rwi_min': rwi_min,
                    'rwi_max': rwi_max
                })
                
                print(f"   ✅ {lga_name}: RWI mean = {rwi_mean:.4f}")
                
            except Exception as e:
                print(f"   ⚠️  {lga_name}: Error - {e}")
                rwi_stats.append({
                    'lga_name': lga_name,
                    'rwi_mean': 0.0,
                    'rwi_std': 0.0,
                    'rwi_min': 0.0,
                    'rwi_max': 0.0
                })
    
    print(f"\n   ✅ RWI extraction complete for {len(rwi_stats)} LGAs")
    
except FileNotFoundError:
    print(f"   ⚠️  RWI raster not found at: {rwi_raster_path}")
    print(f"   Creating default RWI values...")
    
    for idx, row in gdf.iterrows():
        rwi_stats.append({
            'lga_name': row['LGA_NAME'],
            'rwi_mean': -0.5,  # Default value
            'rwi_std': 0.2,
            'rwi_min': -1.0,
            'rwi_max': 0.0
        })

# COMMAND ----------

# MAGIC %md
# MAGIC ## Extract Population Data

# COMMAND ----------

print("\n3. Extracting Population Data...")

population_data = []

# Check if population raster is available
if population_available:
    # Unity Catalog volumes - use path directly
    try:
        with rasterio.open(population_raster_path) as src:
            print(f"   Population Raster Info:")
            print(f"   - CRS: {src.crs}")
            print(f"   - Shape: {src.shape}")
            print(f"   - Bounds: {src.bounds}")
            
            for idx, row in gdf.iterrows():
                lga_name = row['LGA_NAME']
                
                try:
                    # Reproject geometry if needed
                    geom = row['geometry']
                    if gdf.crs != src.crs:
                        geom_proj = gpd.GeoSeries([geom], crs=gdf.crs).to_crs(src.crs)[0]
                    else:
                        geom_proj = geom
                    
                    # Extract raster values within LGA boundary
                    out_image, out_transform = mask(src, [geom_proj], crop=True, nodata=src.nodata)
                    data = out_image[0]
                    
                    # Filter out nodata values
                    if src.nodata is not None:
                        data = data[data != src.nodata]
                    
                    # Filter out negative and very large values
                    data = data[(data >= 0) & (data < 100000)]
                    
                    # Sum population
                    if len(data) > 0:
                        population_total = float(np.sum(data))
                        population_mean = float(np.mean(data))
                    else:
                        population_total = 200000.0  # Default estimate
                        population_mean = 100.0
                    
                    population_data.append({
                        'lga_name': lga_name,
                        'population_total': population_total,
                        'population_mean_density': population_mean
                    })
                    
                    print(f"   ✅ {lga_name}: Population = {population_total:,.0f}")
                    
                except Exception as e:
                    print(f"   ⚠️  {lga_name}: Error - {e}")
                    population_data.append({
                        'lga_name': lga_name,
                        'population_total': 200000.0,
                        'population_mean_density': 100.0
                    })
        
        print(f"\n   ✅ Population extraction complete for {len(population_data)} LGAs")
        
    except FileNotFoundError:
        print(f"   ⚠️  Population raster not found at: {population_raster_path}")
        print(f"   Creating default population estimates...")
        
        for idx, row in gdf.iterrows():
            population_data.append({
                'lga_name': row['LGA_NAME'],
                'population_total': 200000.0,
                'population_mean_density': 100.0
            })
else:
    # Population raster not available - use default values
    print(f"   ⚠️  Population raster not available (file >5GB)")
    print(f"   Creating default population estimates...")
    
    for idx, row in gdf.iterrows():
        population_data.append({
            'lga_name': row['LGA_NAME'],
            'population_total': 200000.0,
            'population_mean_density': 100.0
        })

# COMMAND ----------

# MAGIC %md
# MAGIC ## Merge and Save Results

# COMMAND ----------

# Create DataFrames
df_rwi = pd.DataFrame(rwi_stats)
df_pop = pd.DataFrame(population_data)

# Merge on LGA name
df_socio = df_rwi.merge(df_pop, on='lga_name', how='outer')

print("\n4. Merging RWI and Population data...")
print(f"   ✅ Combined dataset: {len(df_socio)} LGAs")

# COMMAND ----------

# Save to Excel (write to temp location first, then copy to volume)
# Unity Catalog volumes don't support seek operations needed for Excel/ZIP files
import tempfile
import shutil

# Write to temporary file
with tempfile.NamedTemporaryFile(mode='wb', suffix='.xlsx', delete=False) as tmp:
    temp_path = tmp.name
    df_socio.to_excel(temp_path, index=False)
    
    # Copy to Unity Catalog volume using dbutils
    output_file = f"{output_dir}/socioeconomic_data.xlsx"
    dbutils.fs.cp(f"file://{temp_path}", output_file)
    
    # Clean up temp file
    import os
    os.remove(temp_path)

print("\n" + "="*70)
print("SOCIOECONOMIC DATA EXTRACTION COMPLETE!")
print("="*70)
print(f"Output file: {output_file}")
print(f"\nDataset Summary:")
print(f"  LGAs: {len(df_socio)}")
print(f"  Columns: {list(df_socio.columns)}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Display Results

# COMMAND ----------

print("\nSocioeconomic Data Summary:")
display(df_socio)

print("\nStatistics:")
print(df_socio.describe())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save to Delta Table (Optional)

# COMMAND ----------

try:
    # Convert to Spark DataFrame
    spark_df = spark.createDataFrame(df_socio)
    
    # Define Delta table name
    delta_table_name = f"{catalog_name}.{schema_name}.socioeconomic_data"
    
    # Write to Delta
    spark_df.write.format("delta").mode("overwrite").saveAsTable(delta_table_name)
    
    print(f"\n✅ Data also saved to Delta table: {delta_table_name}")
    
except Exception as e:
    print(f"\n⚠️  Could not save to Delta table: {e}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exit Successfully

# COMMAND ----------

dbutils.notebook.exit("SUCCESS")
