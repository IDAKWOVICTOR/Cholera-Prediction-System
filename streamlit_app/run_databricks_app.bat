@echo off
echo ======================================================================
echo Cholera Prediction System - Databricks Connected Web Application
echo ======================================================================
echo.
echo Starting Databricks-connected application...
echo The app will open in your browser at http://localhost:8501
echo.
echo Databricks Connection:
echo   Workspace: https://1233387161743825.5.gcp.databricks.com
echo   Compute: epidemia (13.3 LTS ML)
echo   HTTP Path: /sql/1.0/warehouses/b5575df557d1ad9b
echo.
echo Press Ctrl+C to stop the server
echo ======================================================================
echo.

streamlit run app_databricks_local.py
