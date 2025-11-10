"""
Test Databricks Connection
Simple script to test if Databricks connection works
"""

from databricks import sql
import pandas as pd

# Connection details
DATABRICKS_SERVER_HOSTNAME = "1233387161743825.5.gcp.databricks.com"
DATABRICKS_HTTP_PATH = "/sql/1.0/warehouses/b5575df557d1ad9b"
DATABRICKS_TOKEN = "YOUR_DATABRICKS_TOKEN_HERE"  # Replace with your actual token

def test_connection():
    """Test basic connection"""
    print("Testing Databricks connection...")
    print(f"Workspace: https://{DATABRICKS_SERVER_HOSTNAME}")
    print(f"HTTP Path: {DATABRICKS_HTTP_PATH}")
    
    try:
        # Create connection
        connection = sql.connect(
            server_hostname=DATABRICKS_SERVER_HOSTNAME,
            http_path=DATABRICKS_HTTP_PATH,
            access_token=DATABRICKS_TOKEN
        )
        
        print("✅ Connection established successfully!")
        
        # Test simple query
        cursor = connection.cursor()
        cursor.execute("SELECT 1 as test")
        result = cursor.fetchone()
        
        print(f"✅ Query test successful: {result}")
        
        # Test catalog access
        try:
            cursor.execute("SHOW CATALOGS")
            catalogs = cursor.fetchall()
            print(f"✅ Available catalogs: {[cat[0] for cat in catalogs]}")
        except Exception as e:
            print(f"⚠️ Catalog query failed: {e}")
        
        # Test schema access
        try:
            cursor.execute("SHOW SCHEMAS IN eha")
            schemas = cursor.fetchall()
            print(f"✅ Schemas in 'eha': {[schema[0] for schema in schemas]}")
        except Exception as e:
            print(f"⚠️ Schema query failed: {e}")
        
        # Test table access
        try:
            cursor.execute("SHOW TABLES IN eha.cholera_prediction")
            tables = cursor.fetchall()
            print(f"✅ Tables in 'eha.cholera_prediction': {[table[1] for table in tables]}")
        except Exception as e:
            print(f"⚠️ Table query failed: {e}")
        
        connection.close()
        print("✅ Connection closed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\nPossible issues:")
        print("1. SQL Warehouse might be stopped - check Databricks console")
        print("2. Token might be expired")
        print("3. Network connectivity issues")
        return False

def test_data_query():
    """Test querying actual data"""
    print("\n" + "="*50)
    print("Testing data queries...")
    
    try:
        connection = sql.connect(
            server_hostname=DATABRICKS_SERVER_HOSTNAME,
            http_path=DATABRICKS_HTTP_PATH,
            access_token=DATABRICKS_TOKEN
        )
        
        cursor = connection.cursor()
        
        # Test main data table
        query = "SELECT COUNT(*) as record_count FROM eha.cholera_prediction.cholera_merged_data"
        cursor.execute(query)
        result = cursor.fetchone()
        print(f"✅ Data table record count: {result[0]}")
        
        # Test sample data
        query = "SELECT * FROM eha.cholera_prediction.cholera_merged_data LIMIT 3"
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        
        print(f"✅ Sample data columns: {columns}")
        print(f"✅ Sample rows: {len(rows)}")
        
        connection.close()
        return True
        
    except Exception as e:
        print(f"❌ Data query failed: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Databricks Connection Test")
    print("="*50)
    
    # Test basic connection
    connection_ok = test_connection()
    
    if connection_ok:
        # Test data queries
        test_data_query()
        print("\n🎉 All tests completed!")
    else:
        print("\n❌ Connection failed - fix connection issues first")
    
    input("\nPress Enter to exit...")
