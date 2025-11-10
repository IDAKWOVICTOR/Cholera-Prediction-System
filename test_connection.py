#!/usr/bin/env python3
"""
Simple connection test to diagnose Databricks issues
"""

from databricks import sql
import sys

# Connection details
DATABRICKS_SERVER_HOSTNAME = "1233387161743825.5.gcp.databricks.com"
DATABRICKS_HTTP_PATH = "/sql/1.0/warehouses/b5575df557d1ad9b"
DATABRICKS_TOKEN = "YOUR_DATABRICKS_TOKEN_HERE"  # Replace with your actual token

def test_connection():
    print("TESTING DATABRICKS CONNECTION")
    print("=" * 40)
    print(f"Host: {DATABRICKS_SERVER_HOSTNAME}")
    print(f"Path: {DATABRICKS_HTTP_PATH}")
    print(f"Token: {DATABRICKS_TOKEN[:20]}...")
    print()
    
    try:
        print("1. Creating connection...")
        connection = sql.connect(
            server_hostname=DATABRICKS_SERVER_HOSTNAME,
            http_path=DATABRICKS_HTTP_PATH,
            access_token=DATABRICKS_TOKEN
        )
        print("   SUCCESS: Connection created")
        
        print("2. Creating cursor...")
        cursor = connection.cursor()
        print("   SUCCESS: Cursor created")
        
        print("3. Testing simple query...")
        cursor.execute("SELECT 1 as test")
        result = cursor.fetchone()
        print(f"   SUCCESS: Query result = {result}")
        
        print("4. Testing Unity Catalog access...")
        cursor.execute("SHOW CATALOGS")
        catalogs = cursor.fetchall()
        print(f"   SUCCESS: Found {len(catalogs)} catalogs")
        for cat in catalogs:
            print(f"     - {cat}")
            
        cursor.close()
        connection.close()
        
        print("\n" + "=" * 40)
        print("CONNECTION TEST PASSED!")
        print("Databricks is working correctly.")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        print(f"Error type: {type(e).__name__}")
        
        # Check specific error types
        error_str = str(e).lower()
        if "timeout" in error_str:
            print("DIAGNOSIS: Connection timeout - SQL Warehouse might be sleeping")
            print("SOLUTION: Start the SQL Warehouse in Databricks workspace")
        elif "unauthorized" in error_str or "403" in error_str:
            print("DIAGNOSIS: Authentication failed - token might be invalid")
            print("SOLUTION: Generate new token in Databricks")
        elif "not found" in error_str or "404" in error_str:
            print("DIAGNOSIS: Warehouse not found - check HTTP path")
        else:
            print("DIAGNOSIS: Unknown error - check network and Databricks status")
        
        print("\n" + "=" * 40)
        print("CONNECTION TEST FAILED!")
        return False
    
    return True

if __name__ == "__main__":
    test_connection()
