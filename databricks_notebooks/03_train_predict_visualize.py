# Databricks notebook source
# MAGIC %md
# MAGIC # Train Models, Make Predictions, and Create Visualizations
# MAGIC 
# MAGIC This notebook:
# MAGIC 1. Trains multiple ML models (Random Forest, Gradient Boosting, Ridge, Lasso)
# MAGIC 2. Evaluates model performance
# MAGIC 3. Generates predictions (historical + 12-week forecast)
# MAGIC 4. Creates visualizations (maps and charts)
# MAGIC 
# MAGIC **Runtime:** ~20-30 minutes

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup and Imports

# COMMAND ----------

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge, Lasso
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
import joblib
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Set visualization style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configure Databricks Paths

# COMMAND ----------

# Get catalog and schema from job configuration
catalog_name = spark.conf.get("catalog_name", "eha")
schema_name = spark.conf.get("schema_name", "cholera_prediction")

# Volume paths
processed_volume = f"/Volumes/{catalog_name}/{schema_name}/processed_data"
model_volume = f"/Volumes/{catalog_name}/{schema_name}/model_output"
predictions_volume = f"/Volumes/{catalog_name}/{schema_name}/predictions"

# Create output directories
dbutils.fs.mkdirs(model_volume)
dbutils.fs.mkdirs(predictions_volume)

# File paths
merged_data_path = f"{processed_volume}/merged_data/cholera_merged_dataset.csv"

print("="*70)
print("TRAIN MODELS, PREDICT, AND VISUALIZE")
print("="*70)
print(f"Catalog: {catalog_name}")
print(f"Schema: {schema_name}")
print(f"Model output: {model_volume}")
print(f"Predictions output: {predictions_volume}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Merged Dataset

# COMMAND ----------

print("\n1. Loading merged dataset...")
df = pd.read_csv(merged_data_path)  # Unity Catalog volumes
print(f"   ✅ Loaded {len(df)} records")
print(f"   Columns: {list(df.columns)}")

# Display available columns to help debug feature matching
print(f"\n   Available columns in dataset:")
for i, col in enumerate(df.columns, 1):
    print(f"      {i:2d}. {col}")

# Display basic info
print(f"\nDataset Info:")
print(f"  LGAs: {df['lga_name'].nunique()}")

# Handle date range display gracefully
date_info = "Date range not available"
if 'week_start' in df.columns and 'week_end' in df.columns:
    date_info = f"{df['week_start'].min()} to {df['week_end'].max()}"
elif 'date' in df.columns:
    date_info = f"{df['date'].min()} to {df['date'].max()}"
elif 'year' in df.columns and 'epi_week' in df.columns:
    min_year = df['year'].min()
    max_year = df['year'].max()
    date_info = f"Year {min_year} to Year {max_year}"

print(f"  Date range: {date_info}")
print(f"  Total cases: {df['case_count'].sum()}")

display(df.head())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Prepare Features

# COMMAND ----------

print("\n2. Preparing features for modeling...")

# Define feature columns (updated to match actual data from environmental extraction)
feature_cols = [
    'precipitation_total', 'lst_day_mean', 'lst_night_mean',
    'ndvi_mean', 'elevation_mean', 'slope_mean', 'aspect_mean',
    'rwi_mean', 'population_total',
    'cases_lag_1w', 'cases_lag_2w', 'cases_lag_4w',
    'cases_rolling_4w', 'cases_rolling_8w',
    'epi_week', 'year'
]

# Check which features exist
available_features = [col for col in feature_cols if col in df.columns]
missing_features = [col for col in feature_cols if col not in df.columns]

if missing_features:
    print(f"   ⚠️  Missing features: {missing_features}")
    print(f"   🔍 Available columns that might be alternatives:")
    
    # Suggest alternatives for common missing features
    for missing in missing_features:
        if 'precipitation' in missing:
            alt_cols = [col for col in df.columns if 'precip' in col.lower()]
            if alt_cols:
                print(f"      - For '{missing}': Found {alt_cols}")
        elif 'ndwi' in missing.lower():
            print(f"      - '{missing}': NDWI not available in environmental data extraction")
    
    # Filter out unavailable features
    print(f"   📝 Proceeding with {len(available_features)} available features")

print(f"   ✅ Using {len(available_features)} features:")
for feat in available_features:
    print(f"      - {feat}")

# Prepare X and y
X = df[available_features].copy()
y = df['case_count'].copy()

# Handle missing values
print(f"   📊 Checking for missing values...")
missing_counts = X.isnull().sum()
if missing_counts.sum() > 0:
    print(f"   ⚠️  Found missing values:")
    for col, count in missing_counts[missing_counts > 0].items():
        print(f"      - {col}: {count} missing values")
    
    X = X.fillna(X.mean())
    print(f"   ✅ Filled missing values with column means")
else:
    print(f"   ✅ No missing values found")

print(f"\n   Feature matrix shape: {X.shape}")
print(f"   Target variable shape: {y.shape}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Split Data (Temporal Split)

# COMMAND ----------

print("\n3. Splitting data (80/20 temporal split)...")

# Sort by date to ensure temporal split
df_sorted = df.sort_values(['year', 'epi_week'])
split_idx = int(len(df_sorted) * 0.8)

train_indices = df_sorted.index[:split_idx]
test_indices = df_sorted.index[split_idx:]

X_train = X.loc[train_indices]
X_test = X.loc[test_indices]
y_train = y.loc[train_indices]
y_test = y.loc[test_indices]

print(f"   ✅ Training set: {len(X_train)} records")
print(f"   ✅ Test set: {len(X_test)} records")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Scale Features

# COMMAND ----------

print("\n4. Scaling features...")

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print(f"   ✅ Features scaled using StandardScaler")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Train Models

# COMMAND ----------

print("\n5. Training multiple models...")

models = {
    'Random Forest': RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
    'Gradient Boosting': GradientBoostingRegressor(n_estimators=100, random_state=42),
    'Ridge Regression': Ridge(alpha=1.0, random_state=42),
    'Lasso Regression': Lasso(alpha=0.1, random_state=42)
}

results = []
trained_models = {}

for name, model in models.items():
    print(f"\n   Training {name}...")
    
    # Train model
    model.fit(X_train_scaled, y_train)
    
    # Predictions
    y_train_pred = model.predict(X_train_scaled)
    y_test_pred = model.predict(X_test_scaled)
    
    # Metrics
    train_r2 = r2_score(y_train, y_train_pred)
    test_r2 = r2_score(y_test, y_test_pred)
    test_rmse = np.sqrt(mean_squared_error(y_test, y_test_pred))
    test_mae = mean_absolute_error(y_test, y_test_pred)
    
    # Cross-validation
    cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring='r2')
    cv_mean = cv_scores.mean()
    
    results.append({
        'Model': name,
        'Train R²': train_r2,
        'Test R²': test_r2,
        'RMSE': test_rmse,
        'MAE': test_mae,
        'CV R² (mean)': cv_mean
    })
    
    trained_models[name] = model
    
    print(f"      ✅ Test R² = {test_r2:.3f}, RMSE = {test_rmse:.3f}, MAE = {test_mae:.3f}")
    print(f"      📊 CV R² = {cv_mean:.3f} (±{cv_scores.std():.3f})")

# Create results DataFrame
df_results = pd.DataFrame(results)
print("\n   Model Performance Summary:")
display(df_results)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Select Best Model

# COMMAND ----------

# Select best model based on Test R²
best_model_name = df_results.loc[df_results['Test R²'].idxmax(), 'Model']
best_model = trained_models[best_model_name]

print(f"\n6. Best Model: {best_model_name}")
print(f"   Test R² = {df_results.loc[df_results['Model'] == best_model_name, 'Test R²'].values[0]:.3f}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Generate Historical Predictions

# COMMAND ----------

print("\n7. Generating historical predictions...")

# Scale all data
X_all_scaled = scaler.transform(X)

# Predict
df['predicted_cases'] = best_model.predict(X_all_scaled)
df['predicted_cases'] = df['predicted_cases'].clip(lower=0)  # No negative predictions

# Calculate residuals
df['residual'] = df['case_count'] - df['predicted_cases']

print(f"   ✅ Predictions generated for {len(df)} records")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Generate 12-Week Future Forecast

# COMMAND ----------

print("\n8. Generating 12-week future forecast...")

# Get latest data point for each LGA
latest_data = df.sort_values(['lga_name', 'year', 'epi_week']).groupby('lga_name').tail(1)

future_predictions = []

for lga in df['lga_name'].unique():
    lga_data = df[df['lga_name'] == lga].sort_values(['year', 'epi_week'])
    last_row = lga_data.iloc[-1].copy()
    
    for week_ahead in range(1, 13):  # 12 weeks
        # Create future feature vector
        future_features = last_row[available_features].copy()
        
        # Update temporal features
        future_week = last_row['epi_week'] + week_ahead
        future_year = last_row['year']
        
        if future_week > 52:
            future_week = future_week - 52
            future_year += 1
        
        future_features['epi_week'] = future_week
        future_features['year'] = future_year
        
        # Update lagged features (use predicted values)
        if week_ahead == 1:
            if 'cases_lag_1w' in future_features.index:
                future_features['cases_lag_1w'] = last_row['case_count']
        else:
            # Use previous prediction for lag features
            if 'cases_lag_1w' in future_features.index and len(future_predictions) > 0:
                future_features['cases_lag_1w'] = future_predictions[-1]['predicted_cases']
            if 'cases_lag_2w' in future_features.index and len(future_predictions) > 1:
                future_features['cases_lag_2w'] = future_predictions[-2]['predicted_cases']
        
        # Scale and predict
        future_features_scaled = scaler.transform([future_features.values])
        pred = best_model.predict(future_features_scaled)[0]
        pred = max(0, pred)  # No negative predictions
        
        # Categorize risk
        if pred < 5:
            risk = 'Low'
        elif pred < 15:
            risk = 'Medium'
        elif pred < 30:
            risk = 'High'
        else:
            risk = 'Very High'
        
        future_predictions.append({
            'lga_name': lga,
            'week_number': week_ahead,
            'year': future_year,
            'epi_week': future_week,
            'predicted_cases': pred,
            'risk_category': risk
        })

df_future = pd.DataFrame(future_predictions)

print(f"   ✅ Future forecast generated: {len(df_future)} predictions")
print(f"   LGAs: {df_future['lga_name'].nunique()}")
print(f"   Weeks ahead: 12")

display(df_future.head(20))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save Models and Results

# COMMAND ----------

print("\n9. Saving models and predictions...")

# Save best model and results using tempfile for Unity Catalog volumes
import tempfile
import os

# Save best model
temp_model = tempfile.NamedTemporaryFile(delete=False, suffix='.pkl')
temp_model_path = temp_model.name
temp_model.close()
joblib.dump(best_model, temp_model_path)
dbutils.fs.cp(f"file://{temp_model_path}", f"{model_volume}/best_model.pkl")
os.remove(temp_model_path)

# Save scaler
temp_scaler = tempfile.NamedTemporaryFile(delete=False, suffix='.pkl')
temp_scaler_path = temp_scaler.name
temp_scaler.close()
joblib.dump(scaler, temp_scaler_path)
dbutils.fs.cp(f"file://{temp_scaler_path}", f"{model_volume}/scaler.pkl")
os.remove(temp_scaler_path)

# Save model results CSV
temp_results = tempfile.NamedTemporaryFile(delete=False, suffix='.csv')
temp_results_path = temp_results.name
temp_results.close()
df_results.to_csv(temp_results_path, index=False)
dbutils.fs.cp(f"file://{temp_results_path}", f"{model_volume}/model_results.csv")
os.remove(temp_results_path)

# Save historical predictions
temp_pred = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
temp_pred_path = temp_pred.name
temp_pred.close()
df.to_excel(temp_pred_path, index=False)
dbutils.fs.cp(f"file://{temp_pred_path}", f"{predictions_volume}/cholera_predictions.xlsx")
os.remove(temp_pred_path)

# Save future predictions
temp_future = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
temp_future_path = temp_future.name
temp_future.close()
df_future.to_excel(temp_future_path, index=False)
dbutils.fs.cp(f"file://{temp_future_path}", f"{predictions_volume}/future_predictions_12weeks.xlsx")
os.remove(temp_future_path)

print(f"   ✅ Models saved to: {model_volume}")
print(f"   ✅ Predictions saved to: {predictions_volume}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Visualizations

# COMMAND ----------

print("\n10. Creating visualizations...")

# Create analysis charts
fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# Model comparison
axes[0, 0].barh(df_results['Model'], df_results['Test R²'])
axes[0, 0].set_xlabel('Test R²')
axes[0, 0].set_title('Model Performance Comparison')
axes[0, 0].set_xlim(0, 1)

# Actual vs Predicted (test set) - need to get predictions for best model
y_test_pred_best = best_model.predict(X_test_scaled)
axes[0, 1].scatter(y_test, y_test_pred_best, alpha=0.5)
axes[0, 1].plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
axes[0, 1].set_xlabel('Actual Cases')
axes[0, 1].set_ylabel('Predicted Cases')
axes[0, 1].set_title(f'{best_model_name} - Actual vs Predicted')

# Time series of cases
weekly_cases = df.groupby(['year', 'epi_week'])['case_count'].sum().reset_index()
weekly_pred = df.groupby(['year', 'epi_week'])['predicted_cases'].sum().reset_index()
axes[1, 0].plot(range(len(weekly_cases)), weekly_cases['case_count'], label='Actual', linewidth=2)
axes[1, 0].plot(range(len(weekly_pred)), weekly_pred['predicted_cases'], label='Predicted', linewidth=2, alpha=0.7)
axes[1, 0].set_xlabel('Week Index')
axes[1, 0].set_ylabel('Total Cases')
axes[1, 0].set_title('Time Series: Actual vs Predicted Cases')
axes[1, 0].legend()

# Future forecast by LGA
future_summary = df_future.groupby('lga_name')['predicted_cases'].sum().sort_values(ascending=False)
axes[1, 1].barh(future_summary.index, future_summary.values)
axes[1, 1].set_xlabel('Total Predicted Cases (12 weeks)')
axes[1, 1].set_title('12-Week Forecast by LGA')

plt.tight_layout()

# Save charts using tempfile for Unity Catalog volumes
temp_chart = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
temp_chart_path = temp_chart.name
temp_chart.close()
plt.savefig(temp_chart_path, dpi=300, bbox_inches='tight')
dbutils.fs.cp(f"file://{temp_chart_path}", f"{predictions_volume}/analysis_charts.png")
os.remove(temp_chart_path)

print(f"   ✅ Charts saved: analysis_charts.png")

# Display
display(fig)
plt.close()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary Statistics

# COMMAND ----------

print("\n" + "="*70)
print("MODELING AND PREDICTION COMPLETE!")
print("="*70)

print(f"\nBest Model: {best_model_name}")
print(f"\nModel Performance:")
best_results = df_results[df_results['Model'] == best_model_name].iloc[0]
for col in df_results.columns:
    if col != 'Model':
        print(f"  {col}: {best_results[col]:.4f}")

print(f"\nHistorical Predictions:")
print(f"  Total records: {len(df)}")

# Handle date range display gracefully in summary
date_range_summary = "Date range not available"
if 'week_start' in df.columns and 'week_end' in df.columns:
    date_range_summary = f"{df['week_start'].min()} to {df['week_end'].max()}"
elif 'date' in df.columns:
    date_range_summary = f"{df['date'].min()} to {df['date'].max()}"
elif 'year' in df.columns and 'epi_week' in df.columns:
    min_year = df['year'].min()
    max_year = df['year'].max()
    date_range_summary = f"Year {min_year} to Year {max_year}"

print(f"  Date range: {date_range_summary}")
print(f"  Total actual cases: {df['case_count'].sum()}")
print(f"  Total predicted cases: {df['predicted_cases'].sum():.0f}")

print(f"\nFuture Forecast (12 weeks):")
print(f"  Total predictions: {len(df_future)}")
print(f"  Total predicted cases: {df_future['predicted_cases'].sum():.0f}")
print(f"\n  Risk Distribution:")
risk_dist = df_future['risk_category'].value_counts()
for risk, count in risk_dist.items():
    print(f"    {risk}: {count} LGA-weeks")

print(f"\nOutput Files:")
print(f"  Model: {model_volume}/best_model.pkl")
print(f"  Scaler: {model_volume}/scaler.pkl")
print(f"  Results: {model_volume}/model_results.csv")
print(f"  Predictions: {predictions_volume}/cholera_predictions.xlsx")
print(f"  Forecast: {predictions_volume}/future_predictions_12weeks.xlsx")
print(f"  Charts: {predictions_volume}/analysis_charts.png")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exit Successfully

# COMMAND ----------

dbutils.notebook.exit("SUCCESS")
