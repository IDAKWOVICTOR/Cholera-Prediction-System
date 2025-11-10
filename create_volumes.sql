-- Create Schema and Volumes for Cholera Prediction System
-- Run this in Databricks SQL Workspace or Notebook

-- Step 1: Create schema (if not exists)
CREATE SCHEMA IF NOT EXISTS eha.cholera_prediction
COMMENT 'Cholera prediction system data and models';

-- Step 2: Create all 4 required volumes
CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.input_data
COMMENT 'Input data: shapefiles, rasters, Excel files';

CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.processed_data
COMMENT 'Processed/intermediate data and checkpoints';

CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.model_output
COMMENT 'Trained models, scalers, and performance metrics';

CREATE VOLUME IF NOT EXISTS eha.cholera_prediction.predictions
COMMENT 'Prediction results, maps, charts, and PDF reports';

-- Step 3: Verify volumes were created
SHOW VOLUMES IN eha.cholera_prediction;
