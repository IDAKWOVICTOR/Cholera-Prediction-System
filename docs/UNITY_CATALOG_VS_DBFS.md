# Unity Catalog vs DBFS - Important Path Differences

## ⚠️ Critical Information

When working with Databricks volumes, the path format differs depending on whether you're using **Unity Catalog** or traditional **DBFS**.

## Unity Catalog Volumes (What We Use)

**✅ Correct Path Format:**
```
/Volumes/{catalog_name}/{schema_name}/{volume_name}/path/to/file
```

**Example:**
```bash
# Correct for Unity Catalog (using existing 'eha' catalog)
/Volumes/eha/cholera_prediction/input_data/LGA.shp

# List files
databricks fs ls /Volumes/eha/cholera_prediction/input_data/

# Copy file
databricks fs cp local_file.txt /Volumes/eha/cholera_prediction/input_data/file.txt
```

## Traditional DBFS (NOT Used in This Project)

**❌ DO NOT USE:**
```
dbfs:/path/to/file
dbfs:/Volumes/...  # This is WRONG for Unity Catalog!
```

## Key Differences

| Feature | Unity Catalog Volumes | Traditional DBFS |
|---------|----------------------|------------------|
| **Path Prefix** | `/Volumes/` | `dbfs:/` |
| **Governance** | Full Unity Catalog governance | No governance |
| **Access Control** | Fine-grained permissions | Broad permissions |
| **Our Project** | ✅ **YES - We use this** | ❌ **NO - Don't use** |

## In Notebooks

### Reading Files in Unity Catalog

```python
# In Databricks notebooks (using existing 'eha' catalog)
catalog_name = "eha"
schema_name = "cholera_prediction"

# Volume path (NO dbfs:// prefix!)
input_volume = f"/Volumes/{catalog_name}/{schema_name}/input_data"

# For pandas/geopandas/rasterio (need /dbfs prefix for local file access)
shapefile_path = f"{input_volume}/LGA.shp"
local_path = shapefile_path.replace("/Volumes/", "/dbfs/Volumes/")
gdf = gpd.read_file(local_path)

# For Spark (use /Volumes directly)
df = spark.read.csv(f"{input_volume}/data.csv")
```

## Common Mistakes to Avoid

### ❌ Wrong:
```bash
# DO NOT USE dbfs:// with Unity Catalog!
dbfs:/Volumes/eha/cholera_prediction/input_data/file.txt
```

### ✅ Correct:
```bash
# Use /Volumes/ for Unity Catalog
/Volumes/eha/cholera_prediction/input_data/file.txt
```

## Why Unity Catalog?

1. **Better Security** - Fine-grained access control
2. **Governance** - Track who accessed what and when
3. **Multi-cloud** - Works across Azure, AWS, and GCP
4. **Centralized** - One catalog for all workspaces
5. **Future-proof** - Databricks' recommended approach

## Verification

To verify you're using Unity Catalog volumes correctly:

```bash
# List volumes (should work)
databricks fs ls /Volumes/eha/cholera_prediction/

# This should show: input_data, processed_data, model_output, predictions
```

If you get an error, check:
1. Unity Catalog is enabled in your workspace
2. Catalog and schema exist
3. Volumes are created
4. You have proper permissions

## In SQL

```sql
-- Create a volume
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.input_data;

-- List files in volume
LIST '/Volumes/eha/cholera_prediction/input_data/';

-- Read data
SELECT * FROM csv.`/Volumes/eha/cholera_prediction/input_data/data.csv`;
```

## Summary

**For this Cholera Prediction project:**

- ✅ **Always use:** `/Volumes/{catalog}/{schema}/{volume}/`
- ❌ **Never use:** `dbfs:/Volumes/...`
- 📝 **Remember:** Unity Catalog paths do NOT have the `dbfs://` prefix

---

**Updated:** October 29, 2025  
**Applies to:** All Databricks Asset Bundle documentation
