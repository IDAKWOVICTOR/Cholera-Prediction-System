# Databricks notebook source
# MAGIC %md
# MAGIC # Download Environmental Data from Google Earth Engine
# MAGIC 
# MAGIC Downloads static environmental rasters:
# MAGIC - **Elevation** (SRTM 30m)
# MAGIC - **Slope & Aspect** (derived from DEM)
# MAGIC - **Land Surface Temperature** (MODIS - mean)
# MAGIC - **NDVI** (MODIS - mean)
# MAGIC - **Precipitation** (CHIRPS - mean & total)
# MAGIC - **Land Use/Land Cover** (ESRI Sentinel-2 10m)
# MAGIC 
# MAGIC **Runtime:** ~30-60 minutes depending on area size

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup and Imports

# COMMAND ----------

import ee
import geemap
import geopandas as gpd
import pandas as pd
from pathlib import Path
import time
from datetime import datetime

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configure Databricks Paths

# COMMAND ----------

# Get catalog and schema
catalog_name = spark.conf.get("catalog_name", "eha")
schema_name = spark.conf.get("schema_name", "cholera_prediction")

# Volume paths
input_volume = f"/Volumes/{catalog_name}/{schema_name}/input_data"
processed_volume = f"/Volumes/{catalog_name}/{schema_name}/processed_data"

# Create environmental data directory
env_data_dir = f"{processed_volume}/environmental_data"
dbutils.fs.mkdirs(env_data_dir)

# File paths
shapefile_path = f"{input_volume}/LGA.shp"

# Widget for date range
dbutils.widgets.text("start_date", "2023-01-01", "Start Date")
dbutils.widgets.text("end_date", "2024-12-31", "End Date")
dbutils.widgets.text("lulc_year", "2023", "LULC Year")

start_date = dbutils.widgets.get("start_date")
end_date = dbutils.widgets.get("end_date")
lulc_year = int(dbutils.widgets.get("lulc_year"))

print("="*70)
print("DOWNLOAD ENVIRONMENTAL DATA FROM GEE")
print("="*70)
print(f"Date range: {start_date} to {end_date}")
print(f"LULC year: {lulc_year}")
print(f"Output directory: {env_data_dir}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Initialize Google Earth Engine

# COMMAND ----------

print("Authenticating Google Earth Engine...")

import tempfile
import os

try:
    # Service account location in Unity Catalog
    volume_path = "/Volumes/eha/cholera_prediction/input_data/service_account.json"
    
    # Copy from volume to temp location
    temp_key = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
    temp_key_path = temp_key.name
    temp_key.close()
    
    dbutils.fs.cp(volume_path, f"file://{temp_key_path}")
    
    # Initialize with service account
    credentials = ee.ServiceAccountCredentials(email=None, key_file=temp_key_path)
    ee.Initialize(credentials)
    
    # Clean up
    os.remove(temp_key_path)
    
    print("✅ GEE authenticated with service account from Unity Catalog")
    
except Exception as e:
    print(f"⚠️  Service account authentication failed: {e}")
    print("Attempting default initialization...")
    try:
        ee.Initialize()
        print("✅ GEE initialized with default authentication")
    except Exception as e2:
        print(f"❌ GEE initialization failed: {e2}")
        raise

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Study Area

# COMMAND ----------

print("\n1. Loading study area...")

# Load shapefile
gdf = gpd.read_file(shapefile_path)  # Unity Catalog volumes - no /dbfs prefix

# Standardize column names (handle lganame vs LGA_NAME variations)
if 'lganame' in gdf.columns:
    gdf.rename(columns={'lganame': 'LGA_NAME'}, inplace=True)
    print("   ✅ Standardized column: lganame → LGA_NAME")
if 'statename' in gdf.columns:
    gdf.rename(columns={'statename': 'STATE_NAME'}, inplace=True)

# Ensure WGS84 projection
if gdf.crs != "EPSG:4326":
    gdf = gdf.to_crs("EPSG:4326")
    print("   ⚠️  Reprojected to EPSG:4326 (WGS84)")

# Get bounding box
bounds = gdf.total_bounds  # [minx, miny, maxx, maxy]

# Create EE geometry
bbox = ee.Geometry.Rectangle([bounds[0], bounds[1], bounds[2], bounds[3]])

print(f"   ✅ Loaded {len(gdf)} LGAs")
print(f"   Bounds: {bounds}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Download Elevation Data (SRTM)

# COMMAND ----------

print("\n2. Downloading Elevation data (SRTM 30m)...")

# SRTM Digital Elevation Data 30m
elevation = ee.Image("USGS/SRTMGL1_003")
elevation_clipped = elevation.clip(bbox)

# Download to Unity Catalog volume
geemap.ee_export_image(
    elevation_clipped,
    filename=f"{env_data_dir}/elevation.tif",
    scale=30,
    region=bbox,
    file_per_band=False
)

print(f"   ✅ Elevation data saved: elevation.tif")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Calculate Slope and Aspect

# COMMAND ----------

print("\n3. Calculating Slope and Aspect from DEM...")

# Calculate slope (in degrees)
slope = ee.Terrain.slope(elevation).clip(bbox)

# Calculate aspect (in degrees)  
aspect = ee.Terrain.aspect(elevation).clip(bbox)

# Download slope
geemap.ee_export_image(
    slope,
    filename=f"{env_data_dir}/slope.tif",
    scale=30,
    region=bbox,
    file_per_band=False
)
print(f"   ✅ Slope data saved: slope.tif")

# Download aspect
geemap.ee_export_image(
    aspect,
    filename=f"{env_data_dir}/aspect.tif",
    scale=30,
    region=bbox,
    file_per_band=False
)
print(f"   ✅ Aspect data saved: aspect.tif")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Download Land Surface Temperature (MODIS)

# COMMAND ----------

print(f"\n4. Downloading Land Surface Temperature (MODIS) {start_date} to {end_date}...")

# MODIS Land Surface Temperature (MOD11A2 - 8-day composite)
lst = ee.ImageCollection('MODIS/061/MOD11A2') \
    .filterDate(start_date, end_date) \
    .filterBounds(bbox) \
    .select(['LST_Day_1km', 'LST_Night_1km'])

# Convert from Kelvin to Celsius
def convert_to_celsius(image):
    return image.multiply(0.02).subtract(273.15).copyProperties(image, ['system:time_start'])

lst_celsius = lst.map(convert_to_celsius)

# Calculate mean day and night LST
lst_day_mean = lst_celsius.select('LST_Day_1km').mean().clip(bbox)
lst_night_mean = lst_celsius.select('LST_Night_1km').mean().clip(bbox)

# Download day LST
geemap.ee_export_image(
    lst_day_mean,
    filename=f"{env_data_dir}/lst_day_mean.tif",
    scale=1000,
    region=bbox,
    file_per_band=False
)
print(f"   ✅ Day LST saved: lst_day_mean.tif")

# Download night LST
geemap.ee_export_image(
    lst_night_mean,
    filename=f"{env_data_dir}/lst_night_mean.tif",
    scale=1000,
    region=bbox,
    file_per_band=False
)
print(f"   ✅ Night LST saved: lst_night_mean.tif")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Download NDVI (MODIS)

# COMMAND ----------

print(f"\n5. Downloading NDVI (MODIS) {start_date} to {end_date}...")

# MODIS NDVI (MOD13A2 - 16-day composite)
ndvi = ee.ImageCollection('MODIS/061/MOD13A2') \
    .filterDate(start_date, end_date) \
    .filterBounds(bbox) \
    .select('NDVI')

# Scale NDVI values (multiply by 0.0001)
def scale_ndvi(image):
    return image.multiply(0.0001).copyProperties(image, ['system:time_start'])

ndvi_scaled = ndvi.map(scale_ndvi)
ndvi_mean = ndvi_scaled.mean().clip(bbox)

# Download
geemap.ee_export_image(
    ndvi_mean,
    filename=f"{env_data_dir}/ndvi_mean.tif",
    scale=1000,
    region=bbox,
    file_per_band=False
)

print(f"   ✅ NDVI data saved: ndvi_mean.tif")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Download Precipitation (CHIRPS)

# COMMAND ----------

print(f"\n6. Downloading Precipitation (CHIRPS) {start_date} to {end_date}...")

# CHIRPS Daily precipitation
precip = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
    .filterDate(start_date, end_date) \
    .filterBounds(bbox) \
    .select('precipitation')

# Calculate total and mean precipitation
precip_total = precip.sum().clip(bbox)
precip_mean = precip.mean().clip(bbox)

# Download total
geemap.ee_export_image(
    precip_total,
    filename=f"{env_data_dir}/precipitation_total.tif",
    scale=5566,
    region=bbox,
    file_per_band=False
)
print(f"   ✅ Total precipitation saved: precipitation_total.tif")

# Download mean
geemap.ee_export_image(
    precip_mean,
    filename=f"{env_data_dir}/precipitation_mean.tif",
    scale=5566,
    region=bbox,
    file_per_band=False
)
print(f"   ✅ Mean precipitation saved: precipitation_mean.tif")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Download Land Use/Land Cover (ESRI Sentinel-2)

# COMMAND ----------

print(f"\n7. Downloading ESRI Sentinel-2 Land Cover (10m) - {lulc_year}...")

try:
    lulc_collection = ee.ImageCollection("projects/sat-io/open-datasets/landcover/ESRI_Global-LULC_10m_TS")
    
    # Filter by year
    lulc_filtered = lulc_collection.filterDate(f'{lulc_year}-01-01', f'{lulc_year}-12-31')
    
    # Check if images exist
    count = lulc_filtered.size().getInfo()
    print(f"   Found {count} images for {lulc_year}")
    
    if count == 0:
        # Try previous years
        for alt_year in [2022, 2021, 2020]:
            print(f"   No data for {lulc_year}, trying {alt_year}...")
            lulc_filtered = lulc_collection.filterDate(f'{alt_year}-01-01', f'{alt_year}-12-31')
            count = lulc_filtered.size().getInfo()
            if count > 0:
                print(f"   Found {count} images for {alt_year}")
                lulc_year = alt_year
                break
    
    # Create mosaic
    lulc = lulc_filtered.mosaic().clip(bbox)
    
except Exception as e:
    print(f"   Error: {e}")
    print(f"   Using 2021 ESRI 10m Land Cover as fallback...")
    lulc = ee.ImageCollection("projects/sat-io/open-datasets/landcover/ESRI_Global-LULC_10m_TS") \
        .filterDate('2021-01-01', '2021-12-31') \
        .mosaic() \
        .clip(bbox)
    lulc_year = 2021

# Download
geemap.ee_export_image(
    lulc,
    filename=f"{env_data_dir}/lulc_esri_sentinel2.tif",
    scale=10,
    region=bbox,
    file_per_band=False
)

print(f"   ✅ ESRI Sentinel-2 LULC saved: lulc_esri_sentinel2.tif")
print(f"\n   Land Cover Classes:")
print(f"   1: Water, 2: Trees, 3: Grass, 4: Flooded Vegetation, 5: Crops")
print(f"   6: Shrub/Scrub, 7: Built Area, 8: Bare Ground, 9: Snow/Ice, 10: Clouds")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Summary

# COMMAND ----------

print("\n8. Creating data summary...")

summary = {
    'variable': ['elevation', 'slope', 'aspect', 'lst_day', 'lst_night', 
                'ndvi', 'precipitation_mean', 'precipitation_total', 'lulc'],
    'file': ['elevation.tif', 'slope.tif', 'aspect.tif', 'lst_day_mean.tif', 
            'lst_night_mean.tif', 'ndvi_mean.tif', 'precipitation_mean.tif',
            'precipitation_total.tif', 'lulc_esri_sentinel2.tif'],
    'source': ['SRTM', 'SRTM', 'SRTM', 'MODIS', 'MODIS', 'MODIS', 'CHIRPS', 'CHIRPS', 'ESRI Sentinel-2'],
    'resolution_m': [30, 30, 30, 1000, 1000, 1000, 5566, 5566, 10],
    'temporal_range': ['Static', 'Static', 'Static', f'{start_date} to {end_date}', 
                      f'{start_date} to {end_date}', f'{start_date} to {end_date}',
                      f'{start_date} to {end_date}', f'{start_date} to {end_date}', str(lulc_year)]
}

summary_df = pd.DataFrame(summary)
summary_df.to_csv(f"{env_data_dir}/data_summary.csv", index=False)

print("   ✅ Data summary saved: data_summary.csv")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Display Summary

# COMMAND ----------

print("\n" + "="*70)
print("ALL ENVIRONMENTAL DATA DOWNLOADED SUCCESSFULLY!")
print("="*70)
print(f"\nOutput directory: {env_data_dir}")
print(f"Files downloaded: {len(summary_df)}")

display(summary_df)

# List files in output directory
print(f"\nFiles in {env_data_dir}:")
files = dbutils.fs.ls(env_data_dir)
for file in files:
    size_mb = file.size / (1024 * 1024)
    print(f"   {file.name} ({size_mb:.2f} MB)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save to Delta Table (Optional)

# COMMAND ----------

try:
    # Save summary as Delta table
    spark_df = spark.createDataFrame(summary_df)
    delta_table_name = f"{catalog_name}.{schema_name}.environmental_data_summary"
    spark_df.write.format("delta").mode("overwrite").saveAsTable(delta_table_name)
    print(f"\n✅ Summary also saved to Delta table: {delta_table_name}")
except Exception as e:
    print(f"\n⚠️  Could not save to Delta table: {e}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exit Successfully

# COMMAND ----------

dbutils.notebook.exit("SUCCESS")
