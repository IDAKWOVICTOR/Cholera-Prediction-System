"""
Databricks SQL Connector for Streamlit App
Connects to Databricks SQL Warehouse to query Unity Catalog data
"""

from databricks import sql
import pandas as pd
import streamlit as st
import os

# Your Databricks connection details
DATABRICKS_SERVER_HOSTNAME = "1233387161743825.5.gcp.databricks.com"
DATABRICKS_HTTP_PATH = "/sql/1.0/warehouses/b5575df557d1ad9b"
DATABRICKS_TOKEN = None  # Set via environment variable or secrets.toml

def get_databricks_token():
    """Get Databricks token with multiple fallback methods"""
    token = None
    
    # Method 1: Try Streamlit secrets (for Streamlit Cloud)
    try:
        token = st.secrets["databricks"]["access_token"]
        if token and token != "YOUR_DATABRICKS_TOKEN_HERE":
            print("✅ Using Databricks token from Streamlit secrets")
            return token
    except (KeyError, FileNotFoundError):
        pass
    
    # Method 2: Try environment variable (for local development)
    try:
        token = os.environ.get("DATABRICKS_TOKEN")
        if token:
            print("✅ Using Databricks token from environment variable")
            return token
    except:
        pass
    
    # Method 3: Try hardcoded fallback (should be None for security)
    if DATABRICKS_TOKEN and DATABRICKS_TOKEN != "YOUR_DATABRICKS_TOKEN_HERE":
        print("⚠️ Using hardcoded Databricks token")
        return DATABRICKS_TOKEN
    
    # Method 4: Show helpful error message
    print("❌ No valid Databricks token found")
    return None

def get_databricks_connection():
    """Create connection to Databricks SQL Warehouse"""
    try:
        token = get_databricks_token()
        connection = sql.connect(
            server_hostname=DATABRICKS_SERVER_HOSTNAME,
            http_path=DATABRICKS_HTTP_PATH,
            access_token=token
        )
        return connection
    except Exception as e:
        st.error(f"Failed to connect to Databricks: {e}")
        return None

def query_databricks(query):
    """Execute SQL query on Databricks and return results as DataFrame"""
    conn = None
    try:
        conn = get_databricks_connection()
        if not conn:
            return pd.DataFrame()
        
        cursor = conn.cursor()
        cursor.execute(query)
        
        # Fetch results
        columns = [desc[0] for desc in cursor.description]
        data = cursor.fetchall()
        
        # Convert to DataFrame
        df = pd.DataFrame(data, columns=columns)
        return df
    except Exception as e:
        st.error(f"Query failed: {e}")
        return pd.DataFrame()
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass

def get_latest_predictions():
    """Get latest cholera predictions from Unity Catalog volumes (Excel files)"""
    try:
        # Try to get predictions from the actual Excel files created by the pipeline
        prediction_paths = [
            "/Volumes/eha/cholera_prediction/predictions/cholera_predictions.xlsx",
            "/Volumes/eha/cholera_prediction/predictions/future_predictions_12weeks.xlsx"
        ]
        
        for path in prediction_paths:
            try:
                print(f"Trying to load predictions from: {path}")
                df = read_excel_from_databricks(path)
                if not df.empty:
                    print(f"Successfully loaded dashboard data from {path}: {len(df)} rows")
                    return df
            except Exception as e:
                print(f"Could not load from {path}: {e}")
                continue
        
        # Fallback: try Delta table (in case it exists)
        try:
            print("Trying Delta table fallback...")
            query = """
            SELECT * FROM eha.cholera_prediction.cholera_merged_data
            ORDER BY year DESC, epi_week DESC
            LIMIT 1000
            """
            result = query_databricks(query)
            if not result.empty:
                print(f"Loaded from Delta table: {len(result)} rows")
                return result
        except Exception as e:
            print(f"Delta table query failed: {e}")
        
        print("No prediction data found for dashboard")
        return pd.DataFrame()
        
    except Exception as e:
        print(f"Error getting latest predictions: {e}")
        return pd.DataFrame()

def get_quick_stats():
    """Get quick stats from prediction data for sidebar"""
    try:
        # Get the latest predictions
        df = get_latest_predictions()
        
        if df.empty:
            return {"total_cases": 0, "unique_lgas": 0, "error": "No data available"}
        
        # Calculate stats based on available columns
        stats = {}
        
        # Look for case count columns (flexible naming)
        case_cols = [col for col in df.columns if any(word in col.lower() for word in ['case', 'predicted', 'cases'])]
        if case_cols:
            # Use first available case column
            case_col = case_cols[0]
            stats["total_cases"] = df[case_col].sum() if pd.api.types.is_numeric_dtype(df[case_col]) else 0
        else:
            stats["total_cases"] = 0
            
        # Look for LGA columns
        lga_cols = [col for col in df.columns if any(word in col.lower() for word in ['lga', 'location', 'area'])]
        if lga_cols:
            stats["unique_lgas"] = df[lga_cols[0]].nunique()
        else:
            stats["unique_lgas"] = 0
            
        print(f"Quick stats calculated: {stats}")
        return stats
        
    except Exception as e:
        print(f"Error calculating quick stats: {e}")
        return {"total_cases": 0, "unique_lgas": 0, "error": str(e)}

def read_excel_from_databricks(file_path):
    """Read Excel file from Databricks using the Files API"""
    import requests
    import pandas as pd
    import io
    
    try:
        # Get the access token
        token = get_databricks_token()
        if not token:
            print("Failed to get Databricks token for Excel reading")
            return pd.DataFrame()
        
        # Use the Files API to download the Excel file
        base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.0"
        
        print(f"Reading Excel file from: {file_path}")
        
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # Use the files API to download
        response = requests.get(
            f"{base_url}/fs/files{file_path}",
            headers=headers,
            timeout=60  # Longer timeout for Excel files
        )
        
        print(f"Excel download response status: {response.status_code}")
        
        if response.status_code == 200:
            print(f"Downloaded Excel file: {len(response.content)} bytes")
            # Read Excel from bytes
            excel_bytes = io.BytesIO(response.content)
            df = pd.read_excel(excel_bytes, engine='openpyxl')
            print(f"Successfully parsed Excel: {len(df)} rows, {len(df.columns)} columns")
            return df
        elif response.status_code == 404:
            print(f"Excel file not found: {file_path}")
            return pd.DataFrame()
        else:
            print(f"Failed to download Excel file: HTTP {response.status_code}")
            print(f"Response text: {response.text[:200]}")
            return pd.DataFrame()
            
    except Exception as e:
        print(f"Error reading Excel from Databricks: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame()

def get_future_forecast():
    """Get 12-week future forecast from Unity Catalog volumes"""
    
    # First check what files actually exist
    try:
        catalog_info = explore_unity_catalog()
        prediction_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/predictions', [])
        model_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/model_output', [])
        
        print(f"Available prediction files: {prediction_files}")
        print(f"Available model files: {model_files}")
        
    except Exception as e:
        print(f"Could not explore Unity Catalog: {e}")
        prediction_files = []
        model_files = []
    
    # Based on the notebooks, files are saved as EXCEL files, not CSV
    # Try the actual file paths created by the notebooks
    
    # First try Excel files (the actual format created by notebooks)
    excel_paths = [
        "/Volumes/eha/cholera_prediction/predictions/future_predictions_12weeks.xlsx",
        "/Volumes/eha/cholera_prediction/predictions/cholera_predictions.xlsx"
    ]
    
    for path in excel_paths:
        try:
            print(f"Trying Excel file: {path}")
            result = read_excel_from_databricks(path)
            if not result.empty:
                print(f"Found forecast data in Excel: {path}")
                return result
        except Exception as e:
            print(f"Excel read failed: {path} - {e}")
            continue
    
    # Try any Excel files that contain prediction keywords
    all_files = prediction_files + model_files
    for file in all_files:
        if file.endswith('.xlsx') and any(keyword in file.lower() for keyword in ['prediction', 'forecast', 'future', 'cholera']):
            try:
                print(f"Found Excel file: {file}")
                # Try predictions folder first
                if file in prediction_files:
                    full_path = f"/Volumes/eha/cholera_prediction/predictions/{file}"
                else:
                    full_path = f"/Volumes/eha/cholera_prediction/model_output/{file}"
                
                result = read_excel_from_databricks(full_path)
                if not result.empty:
                    print(f"Found forecast data in Excel: {full_path}")
                    return result
                    
            except Exception as e:
                print(f"Excel file read failed: {file} - {e}")
                continue
    
    # Try CSV files (in case some are also created)
    csv_paths = [
        "/Volumes/eha/cholera_prediction/predictions/future_predictions_12weeks.csv",
        "/Volumes/eha/cholera_prediction/predictions/cholera_predictions.csv",
        "/Volumes/eha/cholera_prediction/model_output/model_results.csv"
    ]
    
    for path in csv_paths:
        try:
            query = f"SELECT * FROM csv.`{path}`"
            result = query_databricks(query)
            if not result.empty:
                print(f"Found forecast data in CSV: {path}")
                return result
        except Exception as e:
            continue  # Don't print errors for paths that don't exist
    
    print("No forecast data found in any expected location")
    return pd.DataFrame()

def get_model_performance():
    """Get model performance metrics from Unity Catalog volumes"""
    # Try different possible paths and formats
    possible_paths = [
        "/Volumes/eha/cholera_prediction/model_output/model_results.csv",
        "/Volumes/eha/cholera_prediction/predictions/model_results.csv",
        "/Volumes/eha/cholera_prediction/processed_data/model_results.csv"
    ]
    
    for path in possible_paths:
        try:
            query = f"SELECT * FROM csv.`{path}`"
            result = query_databricks(query)
            if not result.empty:
                return result
        except:
            try:
                # Try delta format
                query = f"SELECT * FROM delta.`{path}`"
                result = query_databricks(query)
                if not result.empty:
                    return result
            except:
                continue
    
    # If no files found, return empty DataFrame
    return pd.DataFrame()

def get_historical_predictions():
    """Get historical predictions with actual vs predicted comparison"""
    query = """
    SELECT * FROM csv.`/Volumes/eha/cholera_prediction/predictions/cholera_predictions.csv`
    """
    return query_databricks(query)

def check_databricks_connection():
    """Test if we can connect to Databricks with detailed feedback"""
    try:
        token = get_databricks_token()
        if not token:
            st.error("❌ No valid authentication settings!")
            st.info("💡 **Setup Instructions:**")
            with st.expander("🔧 Local Development"):
                st.code("""
# Option 1: Environment Variable
export DATABRICKS_TOKEN="your_token_here"

# Option 2: Create secrets.toml
# File: streamlit_app/.streamlit/secrets.toml
[databricks]
access_token = "your_token_here"
                """)
            with st.expander("☁️ Streamlit Cloud"):
                st.code("""
# In Streamlit Cloud Dashboard:
# Settings > Secrets > Add:

[databricks]
server_hostname = "1233387161743825.5.gcp.databricks.com"
http_path = "/sql/1.0/warehouses/b5575df557d1ad9b"
access_token = "your_token_here"

[unity_catalog]
catalog_name = "eha"
schema_name = "cholera_prediction"
                """)
            return False
            
        conn = get_databricks_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            if result:
                print("✅ Databricks connection successful")
                return True
    except Exception as e:
        st.error(f"❌ Connection failed: {str(e)}")
        print(f"Connection test failed: {e}")
        return False
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass

def list_available_tables():
    """List available tables in the schema"""
    query = """
    SHOW TABLES IN eha.cholera_prediction
    """
    return query_databricks(query)

def get_data_summary():
    """Get summary statistics of the merged dataset"""
    query = """
    SELECT 
        COUNT(*) as total_records,
        COUNT(DISTINCT lga_name) as unique_lgas,
        SUM(case_count) as total_cases,
        MIN(year) as min_year,
        MAX(year) as max_year
    FROM eha.cholera_prediction.cholera_merged_data
    """
    return query_databricks(query)

def explore_unity_catalog():
    """Explore what actually exists in Unity Catalog"""
    results = {}
    
    # Check catalogs
    try:
        catalogs = query_databricks("SHOW CATALOGS")
        results['catalogs'] = catalogs['catalog'].tolist() if 'catalog' in catalogs.columns else []
    except:
        results['catalogs'] = []
    
    # Check schemas in eha
    try:
        schemas = query_databricks("SHOW SCHEMAS IN eha")
        results['schemas'] = schemas['namespace'].tolist() if 'namespace' in schemas.columns else []
    except:
        results['schemas'] = []
    
    # Check tables in cholera_prediction
    try:
        tables = query_databricks("SHOW TABLES IN eha.cholera_prediction")
        results['tables'] = tables['tableName'].tolist() if 'tableName' in tables.columns else []
    except:
        results['tables'] = []
    
    # Check volumes
    try:
        volumes = query_databricks("SHOW VOLUMES IN eha.cholera_prediction")
        results['volumes'] = volumes['volume_name'].tolist() if 'volume_name' in volumes.columns else []
    except:
        results['volumes'] = []
    
    # List files in volumes if they exist
    volume_paths = [
        "/Volumes/eha/cholera_prediction/input_data",
        "/Volumes/eha/cholera_prediction/processed_data", 
        "/Volumes/eha/cholera_prediction/model_output",
        "/Volumes/eha/cholera_prediction/predictions"
    ]
    
    results['volume_files'] = {}
    for path in volume_paths:
        try:
            files = query_databricks(f"LIST '{path}/'")
            if not files.empty and 'path' in files.columns:
                results['volume_files'][path] = files['path'].tolist()
        except:
            results['volume_files'][path] = []
    
    return results

def run_databricks_notebook(notebook_path, cluster_id=None):
    """Run a Databricks notebook via REST API"""
    import requests
    import time
    
    # Get the access token
    token = get_databricks_token()
    
    # API endpoint
    base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.1"
    
    # Headers
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # If no cluster_id provided, try to find the epidemia cluster
    if not cluster_id:
        cluster_id = get_cluster_id("epidemia")
        if not cluster_id:
            raise Exception("Could not find 'epidemia' cluster")
    
    # Payload for running notebook
    payload = {
        "run_name": f"Streamlit Pipeline - {notebook_path}",
        "existing_cluster_id": cluster_id,
        "notebook_task": {
            "notebook_path": f"/{notebook_path}",
            "source": "WORKSPACE"
        },
        "timeout_seconds": 3600,  # 1 hour timeout
        "libraries": []
    }
    
    try:
        # Submit the job
        response = requests.post(
            f"{base_url}/jobs/runs/submit",
            json=payload,
            headers=headers
        )
        response.raise_for_status()
        
        result = response.json()
        return {
            "run_id": result["run_id"],
            "status": "SUBMITTED",
            "success": True
        }
        
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": str(e),
            "status": "FAILED"
        }

def check_databricks_job_status(run_id):
    """Check the status of a Databricks job via REST API"""
    import requests
    
    # Get the access token
    token = get_databricks_token()
    
    # API endpoint
    base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.1"
    
    # Headers
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        # Get job status
        response = requests.get(
            f"{base_url}/jobs/runs/get",
            params={"run_id": run_id},
            headers=headers
        )
        response.raise_for_status()
        
        result = response.json()
        return {
            "success": True,
            "state": result.get("state", {}),
            "run_page_url": result.get("run_page_url", ""),
            "start_time": result.get("start_time", ""),
            "end_time": result.get("end_time", "")
        }
        
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": str(e)
        }

def get_cluster_id(cluster_name="epidemia"):
    """Get cluster ID by name"""
    import requests
    
    # Get the access token
    token = get_databricks_token()
    
    # API endpoint
    base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.0"
    
    # Headers
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        # List clusters
        response = requests.get(
            f"{base_url}/clusters/list",
            headers=headers
        )
        response.raise_for_status()
        
        result = response.json()
        clusters = result.get("clusters", [])
        
        # Find cluster by name
        for cluster in clusters:
            if cluster.get("cluster_name") == cluster_name:
                return cluster.get("cluster_id")
        
        return None
        
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to get cluster ID: {e}")
        return None

def trigger_complete_pipeline():
    """Trigger the complete cholera prediction pipeline on Databricks"""
    notebooks = [
        "databricks_notebooks/02_merge_all_data",
        "databricks_notebooks/03_train_predict_visualize", 
        "databricks_notebooks/04_generate_pdf_report"
    ]
    
    results = []
    for notebook in notebooks:
        try:
            result = run_databricks_notebook(notebook)
            if result.get("success"):
                results.append({
                    "notebook": notebook,
                    "status": "submitted",
                    "run_id": result.get("run_id"),
                    "success": True
                })
            else:
                results.append({
                    "notebook": notebook,
                    "status": "failed",
                    "error": result.get("error", "Unknown error"),
                    "success": False
                })
        except Exception as e:
            results.append({
                "notebook": notebook,
                "status": "failed",
                "error": str(e),
                "success": False
            })
    
    return results

def upload_data_to_unity_catalog(df, table_name="eha.cholera_prediction.cholera_raw_data"):
    """Upload dataframe to Unity Catalog table"""
    try:
        # For now, we'll save as a temporary table and let the merge notebook handle it
        # This would require more complex implementation with Delta Lake writes
        
        # Convert DataFrame to SQL INSERT statements or use COPY INTO
        # This is simplified - in production you'd use Delta Lake APIs
        
        st.info("Data upload to Unity Catalog requires Delta Lake integration")
        st.info("For now, the notebooks will process existing data in Unity Catalog")
        
        return {"success": True, "message": "Data prepared for processing"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}

def get_databricks_jobs():
    """Get list of jobs in the workspace"""
    import requests
    
    token = get_databricks_token()
    base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.1"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(f"{base_url}/jobs/list", headers=headers)
        response.raise_for_status()
        
        result = response.json()
        return result.get("jobs", [])
        
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to get jobs: {e}")
        return []

def find_pipeline_job():
    """Find the cholera pipeline job/workflow"""
    jobs = get_databricks_jobs()
    
    # Look for jobs that might be the pipeline
    pipeline_keywords = ["cholera", "pipeline", "complete", "workflow"]
    
    for job in jobs:
        job_name = job.get("settings", {}).get("name", "").lower()
        if any(keyword in job_name for keyword in pipeline_keywords):
            return job
    
    # If no specific pipeline job found, return the first job
    return jobs[0] if jobs else None

def run_databricks_job(job_id, parameters=None):
    """Run a Databricks job using serverless compute"""
    import requests
    
    token = get_databricks_token()
    base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.1"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Payload for running job
    payload = {
        "job_id": job_id,
        "notebook_params": parameters or {}
    }
    
    try:
        response = requests.post(
            f"{base_url}/jobs/run-now",
            json=payload,
            headers=headers
        )
        response.raise_for_status()
        
        result = response.json()
        return {
            "run_id": result["run_id"],
            "status": "SUBMITTED",
            "success": True
        }
        
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": str(e),
            "status": "FAILED"
        }

def run_sequential_pipeline(progress_callback=None, skip_environmental=False):
    """Run the complete pipeline using Databricks Jobs API"""
    import time
    
    if progress_callback:
        progress_callback("Finding Databricks jobs...", 0)
    
    # Find the pipeline job/workflow
    pipeline_job = find_pipeline_job()
    
    if not pipeline_job:
        return [{"step": "Error", "status": "failed", "error": "No pipeline job found in workspace", "success": False}]
    
    job_id = pipeline_job.get("job_id")
    job_name = pipeline_job.get("settings", {}).get("name", "Unknown Job")
    
    if progress_callback:
        progress_callback(f"Running job: {job_name}", 0.1)
    
    # Run the job with parameters
    parameters = {
        "skip_environmental": "true" if skip_environmental else "false"
    }
    
    result = run_databricks_job(job_id, parameters)
    
    if not result.get("success"):
        return [{"step": "Job Execution", "status": "failed", "error": result.get("error"), "success": False}]
    
    run_id = result.get("run_id")
    
    if progress_callback:
        progress_callback(f"Job started: {job_name} (Run ID: {run_id})", 0.2)
    
    # Monitor job execution
    timeout = 3600  # 1 hour timeout
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        status_result = check_databricks_job_status(run_id)
        
        if not status_result.get("success"):
            return [{
                "step": "Job Monitoring",
                "status": "failed",
                "error": f"Failed to check status: {status_result.get('error')}",
                "success": False
            }]
        
        state = status_result.get("state", {})
        life_cycle_state = state.get("life_cycle_state")
        result_state = state.get("result_state")
        
        if progress_callback:
            progress_callback(f"Job status: {life_cycle_state}", 0.5)
        
        if life_cycle_state == "TERMINATED":
            if result_state == "SUCCESS":
                return [{
                    "step": f"Complete Pipeline ({job_name})",
                    "status": "completed",
                    "run_id": run_id,
                    "success": True,
                    "run_page_url": status_result.get("run_page_url"),
                    "job_name": job_name
                }]
            else:
                return [{
                    "step": f"Complete Pipeline ({job_name})",
                    "status": "failed",
                    "error": f"Job failed with result: {result_state}",
                    "success": False,
                    "run_page_url": status_result.get("run_page_url"),
                    "job_name": job_name
                }]
        
        # Wait before next check
        time.sleep(15)
    
    # Timeout reached
    return [{
        "step": f"Complete Pipeline ({job_name})",
        "status": "timeout", 
        "error": f"Job timed out after {timeout} seconds",
        "success": False,
        "job_name": job_name
    }]

def get_pdf_reports():
    """Get list of available PDF reports"""
    try:
        catalog_info = explore_unity_catalog()
        prediction_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/predictions', [])
        
        # Look for PDF files
        pdf_files = [f for f in prediction_files if f.endswith('.pdf')]
        
        return pdf_files
    except Exception as e:
        print(f"Error getting PDF reports: {e}")
        return []

def check_pdf_file_existence(pdf_filename):
    """Check if PDF file exists using SQL LIST command"""
    try:
        # Handle both full paths and just filenames
        if pdf_filename.startswith("/Volumes/"):
            file_path = pdf_filename
        else:
            file_path = f"/Volumes/eha/cholera_prediction/predictions/{pdf_filename}"
            
        print(f"Checking if PDF exists: {file_path}")
        
        # Try to list the file
        list_query = f"LIST '{file_path}'"
        result = query_databricks(list_query)
        
        if not result.empty:
            print(f"PDF file exists: {len(result)} entries found")
            print(f"File details: {result}")
            return True
        else:
            print(f"PDF file not found via LIST command")
            return False
            
    except Exception as e:
        print(f"Error checking PDF existence: {e}")
        return False

def download_pdf_alternative(pdf_filename):
    """Alternative PDF download using SQL COPY INTO approach"""
    import tempfile
    import os
    
    try:
        print(f"Trying alternative PDF download for: {pdf_filename}")
        
        # Create a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_path = tmp_file.name
            
        # Try to use Databricks to copy the file
        # Handle both full paths and just filenames
        if pdf_filename.startswith("/Volumes/"):
            file_path = pdf_filename  # Already a full path
        else:
            file_path = f"/Volumes/eha/cholera_prediction/predictions/{pdf_filename}"  # Just filename
        
        try:
            # This approach might work if the file exists
            query = f"""
            COPY (SELECT * FROM delta.`{file_path}`) 
            TO '{tmp_path}' 
            WITH (FORMAT = 'PARQUET')
            """
            # Actually, let's just check if file exists first
            list_query = f"LIST '{file_path}'"
            result = query_databricks(list_query)
            print(f"File listing result: {result}")
            
            if not result.empty:
                print(f"File exists in volume")
                return None  # For now, we'll use the main method
            else:
                print(f"File not found in volume listing")
                return None
                
        except Exception as e:
            print(f"Alternative method failed: {e}")
            return None
            
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                
    except Exception as e:
        print(f"Error in alternative PDF download: {e}")
        return None

def download_pdf_from_databricks(pdf_filename):
    """Download PDF file content from Databricks"""
    import requests
    
    try:
        # Get the access token
        token = get_databricks_token()
        if not token:
            print("Failed to get Databricks token")
            return None
        
        # Use the Files API to download the PDF
        base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.0"
        
        # Handle both full paths and just filenames
        if pdf_filename.startswith("/Volumes/"):
            file_path = pdf_filename  # Already a full path
        else:
            file_path = f"/Volumes/eha/cholera_prediction/predictions/{pdf_filename}"  # Just filename
        
        print(f"Downloading PDF from: {file_path}")
        print(f"PDF filename parameter: {pdf_filename}")
        
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # Try multiple API endpoints for file download
        endpoints_to_try = [
            f"{base_url}/fs/files{file_path}",
            f"{base_url}/fs/download{file_path}",
            f"https://{DATABRICKS_SERVER_HOSTNAME}/files{file_path}"
        ]
        
        response = None
        successful_endpoint = None
        
        for endpoint in endpoints_to_try:
            try:
                print(f"Trying endpoint: {endpoint}")
                response = requests.get(endpoint, headers=headers, timeout=30)
                print(f"Response status: {response.status_code}")
                
                if response.status_code == 200:
                    successful_endpoint = endpoint
                    break
                elif response.status_code == 404:
                    print(f"File not found at this endpoint")
                    continue
                else:
                    print(f"HTTP {response.status_code}: {response.text[:100]}")
                    continue
                    
            except Exception as e:
                print(f"Endpoint failed: {e}")
                continue
        
        if successful_endpoint and response and response.status_code == 200:
            print(f"Successfully downloaded PDF from {successful_endpoint}: {len(response.content)} bytes")
            return response.content
        else:
            print(f"Failed to download PDF from all endpoints")
            print(f"File path attempted: {file_path}")
            return None
            
    except Exception as e:
        print(f"Error downloading PDF: {e}")
        import traceback
        traceback.print_exc()
        return None

def download_file_from_unity_catalog(file_path):
    """Download a file from Unity Catalog volume"""
    try:
        if file_path.endswith('.csv'):
            query = f"SELECT * FROM csv.`{file_path}`"
            df = query_databricks(query)
            return df
            
        elif file_path.endswith('.xlsx'):
            print(f"Reading Excel file: {file_path}")
            try:
                df = read_excel_from_databricks(file_path)
                if df is not None and not df.empty:
                    print(f"Successfully loaded Excel file: {len(df)} rows, {len(df.columns)} columns")
                    return df
                else:
                    print(f"Excel file is empty or None")
                    return None
            except Exception as e:
                print(f"Error reading Excel file {file_path}: {e}")
                import traceback
                traceback.print_exc()
                return None
            
        elif file_path.endswith('.pdf'):
            st.info("PDF files handled separately")
            st.info(f"File location: {file_path}")
            return None
            
        else:
            st.error("Unsupported file type for download")
            return None
        
    except Exception as e:
        st.error(f"Download failed: {e}")
        return None

def get_workspace_notebooks():
    """Get list of notebooks in the workspace"""
    import requests
    
    # Get the access token
    token = get_databricks_token()
    
    # API endpoint
    base_url = f"https://{DATABRICKS_SERVER_HOSTNAME}/api/2.0"
    
    # Headers
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        # List workspace contents recursively to find notebooks
        notebooks = []
        paths_to_check = ["/", "/Shared", "/Users"]
        
        for path in paths_to_check:
            try:
                response = requests.get(
                    f"{base_url}/workspace/list",
                    params={"path": path},
                    headers=headers
                )
                if response.status_code == 200:
                    result = response.json()
                    objects = result.get("objects", [])
                    
                    for obj in objects:
                        if obj.get("object_type") == "NOTEBOOK":
                            notebooks.append(obj)
                        elif obj.get("object_type") == "DIRECTORY":
                            # Check subdirectories for notebook files
                            try:
                                sub_response = requests.get(
                                    f"{base_url}/workspace/list",
                                    params={"path": obj.get("path")},
                                    headers=headers
                                )
                                if sub_response.status_code == 200:
                                    sub_result = sub_response.json()
                                    sub_objects = sub_result.get("objects", [])
                                    for sub_obj in sub_objects:
                                        if sub_obj.get("object_type") == "NOTEBOOK":
                                            notebooks.append(sub_obj)
                            except:
                                continue
            except:
                continue
        
        return notebooks
        
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to get workspace notebooks: {e}")
        return []

def find_notebook_by_name(notebook_name):
    """Find notebook by name in workspace"""
    notebooks = get_workspace_notebooks()
    
    # Look for notebooks containing the name
    matches = []
    for notebook in notebooks:
        path = notebook.get("path", "")
        name = path.split('/')[-1].lower()
        if notebook_name.lower() in name or notebook_name.lower().replace('_', ' ') in name:
            matches.append(path)
    
    return matches

def get_correct_notebook_paths():
    """Get the correct paths for pipeline notebooks"""
    notebook_names = [
        "extract_weekly_checkpoint",
        "extract_socioeconomic", 
        "merge_all_data",
        "train_predict_visualize",
        "generate_pdf_report"
    ]
    
    paths = {}
    for name in notebook_names:
        matches = find_notebook_by_name(name)
        if matches:
            paths[name] = matches[0]  # Use first match
        else:
            paths[name] = None
    
    return paths
