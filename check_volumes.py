# Check and create required volumes and directories
import os
from pyspark.dbutils import DBUtils
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
dbutils = DBUtils(spark)

# Define the base volume path
catalog_name = "eha"
schema_name = "cholera_prediction"
base_volume = f"/Volumes/{catalog_name}/{schema_name}"

# Required subdirectories
required_dirs = [
    "input_data",
    "processed_data/environmental_data_excel",
    "processed_data/merged_data",
    "model_output",
    "predictions"
]

def check_or_create_dir(path):
    """Check if directory exists, create if it doesn't"""
    try:
        dbutils.fs.ls(path)
        print(f"✅ Found: {path}")
        return True
    except Exception as e:
        if "Path does not exist" in str(e) or "java.io.FileNotFoundException" in str(e):
            try:
                dbutils.fs.mkdirs(path)
                print(f"✅ Created: {path}")
                return True
            except Exception as create_error:
                print(f"❌ Failed to create {path}: {str(create_error)}")
                return False
        else:
            print(f"❌ Error accessing {path}: {str(e)}")
            return False

print("="*80)
print("CHECKING VOLUME STRUCTURE")
print("="*80)

# Check base volume
print(f"\nChecking base volume: {base_volume}")
volume_exists = check_or_create_dir(base_volume)

if not volume_exists:
    print("\n❌ Base volume does not exist. Please create it first using:")
    print(f"CREATE VOLUME IF NOT EXISTS {catalog_name}.{schema_name}.input_data;")
    print(f"CREATE VOLUME IF NOT EXISTS {catalog_name}.{schema_name}.processed_data;")
    print(f"CREATE VOLUME IF NOT EXISTS {catalog_name}.{schema_name}.model_output;")
    print(f"CREATE VOLUME IF NOT EXISTS {catalog_name}.{schema_name}.predictions;")
    print("\nRun these commands in a Databricks SQL notebook or SQL editor.")
else:
    # Check all required subdirectories
    print("\nChecking subdirectories...")
    all_dirs_exist = True
    
    for subdir in required_dirs:
        full_path = f"{base_volume}/{subdir}"
        if not check_or_create_dir(full_path):
            all_dirs_exist = False
    
    if all_dirs_exist:
        print("\n✅ All required directories exist and are accessible!")
        print("\nDirectory structure:")
        for subdir in required_dirs:
            print(f"- {base_volume}/{subdir}")
    else:
        print("\n❌ Some directories could not be created. Please check the errors above.")

# List all files in the volumes
print("\n" + "="*80)
print("CURRENT VOLUME CONTENTS")
print("="*80)

def list_volume_contents(path, indent=0):
    """Recursively list contents of a directory"""
    try:
        files = dbutils.fs.ls(path)
        for file in files:
            print("  " * indent + f"- {file.name}" + (" (dir)" if file.isDir() else f" - {file.size} bytes"))
            if file.isDir():
                list_volume_contents(file.path, indent + 1)
    except Exception as e:
        print("  " * indent + f"❌ Error listing {path}: {str(e)}")

print(f"\nContents of {base_volume}:")
list_volume_contents(base_volume)

# Check for required files
print("\n" + "="*80)
print("REQUIRED FILES CHECK")
print("="*80)

required_files = {
    f"{base_volume}/input_data/Yobe State Cholera Line list (State Modified Template) 01122024.xlsx": "Epidemiological data",
    f"{base_volume}/processed_data/environmental_data_excel/socioeconomic_data.xlsx": "Socioeconomic data"
}

all_files_exist = True
for file_path, description in required_files.items():
    try:
        dbutils.fs.ls(file_path)
        print(f"✅ Found: {file_path} ({description})")
    except Exception:
        print(f"❌ Missing: {file_path} ({description})")
        all_files_exist = False

if not all_files_exist:
    print("\n❌ Some required files are missing. Please upload them to the correct locations.")
else:
    print("\n✅ All required files are present!")
