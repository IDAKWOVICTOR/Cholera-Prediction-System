# Databricks notebook source
# MAGIC %md
# MAGIC # Generate PDF Report
# MAGIC 
# MAGIC Creates a comprehensive PDF report with:
# MAGIC - Executive summary
# MAGIC - Choropleth maps
# MAGIC - Analysis charts
# MAGIC - Model performance tables
# MAGIC - Future predictions
# MAGIC - Recommendations
# MAGIC 
# MAGIC **Runtime:** ~10-20 minutes

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup and Imports

# COMMAND ----------

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Set visualization style
sns.set_style("whitegrid")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configure Databricks Paths

# COMMAND ----------

# Get parameters
dbutils.widgets.text("output_catalog", "eha", "Output Catalog")
dbutils.widgets.text("output_schema", "cholera_prediction", "Output Schema")

catalog_name = dbutils.widgets.get("output_catalog")
schema_name = dbutils.widgets.get("output_schema")

# Volume paths
input_volume = f"/Volumes/{catalog_name}/{schema_name}/input_data"
processed_volume = f"/Volumes/{catalog_name}/{schema_name}/processed_data"
model_volume = f"/Volumes/{catalog_name}/{schema_name}/model_output"
predictions_volume = f"/Volumes/{catalog_name}/{schema_name}/predictions"

print("="*70)
print("GENERATE PDF REPORT")
print("="*70)
print(f"Catalog: {catalog_name}")
print(f"Schema: {schema_name}")
print(f"Predictions volume: {predictions_volume}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Data

# COMMAND ----------

print("\n1. Loading prediction results...")

# Load predictions from Unity Catalog volumes
df_predictions = pd.read_excel(f"{predictions_volume}/cholera_predictions.xlsx")
df_future = pd.read_excel(f"{predictions_volume}/future_predictions_12weeks.xlsx")
df_model_results = pd.read_csv(f"{model_volume}/model_results.csv")

print(f"   ✅ Loaded {len(df_predictions)} historical predictions")
print(f"   ✅ Loaded {len(df_future)} future predictions")
print(f"   ✅ Loaded {len(df_model_results)} model results")

# Load shapefile for maps
try:
    gdf = gpd.read_file(f"{input_volume}/LGA.shp")
    
    # Standardize column names (handle lganame vs LGA_NAME variations)
    if 'lganame' in gdf.columns:
        gdf.rename(columns={'lganame': 'LGA_NAME'}, inplace=True)
        print("   ✅ Standardized column: lganame → LGA_NAME")
    if 'statename' in gdf.columns:
        gdf.rename(columns={'statename': 'STATE_NAME'}, inplace=True)
    
    print(f"   ✅ Loaded shapefile with {len(gdf)} LGAs")
except Exception as e:
    print(f"   ⚠️  Could not load shapefile: {e}")
    gdf = None

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Choropleth Maps

# COMMAND ----------

print("\n2. Creating choropleth maps...")

if gdf is not None:
    # Aggregate predictions by LGA
    lga_actual = df_predictions.groupby('lga_name')['case_count'].sum().reset_index()
    lga_predicted = df_predictions.groupby('lga_name')['predicted_cases'].sum().reset_index()
    
    # Merge with geodataframe - LEFT JOIN from shapefile to show ALL LGAs
    gdf_actual = gdf.merge(lga_actual, left_on='LGA_NAME', right_on='lga_name', how='left')
    gdf_predicted = gdf.merge(lga_predicted, left_on='LGA_NAME', right_on='lga_name', how='left')
    
    # Fill NaN values with 0 for LGAs without data
    gdf_actual['case_count'] = gdf_actual['case_count'].fillna(0)
    gdf_predicted['predicted_cases'] = gdf_predicted['predicted_cases'].fillna(0)
    
    # Create maps with better styling
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))
    
    # Actual cases map
    gdf_actual.plot(column='case_count', ax=axes[0], legend=True, 
                    cmap='YlOrRd', edgecolor='gray', linewidth=0.3,
                    legend_kwds={'label': 'Total Cases', 'shrink': 0.8},
                    missing_kwds={'color': 'white', 'edgecolor': 'lightgray', 'linewidth': 0.3})
    axes[0].set_title('Actual Cholera Cases by LGA\n(White = No Data/Zero Cases)', fontsize=12, fontweight='bold', pad=20)
    axes[0].axis('off')
    
    # Add text annotation for context
    axes[0].text(0.02, 0.02, f'Study LGAs: {df_predictions["lga_name"].nunique()}\nTotal LGAs shown: {len(gdf)}', 
                transform=axes[0].transAxes, fontsize=9, verticalalignment='bottom',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    # Predicted cases map
    gdf_predicted.plot(column='predicted_cases', ax=axes[1], legend=True,
                      cmap='YlOrRd', edgecolor='gray', linewidth=0.3,
                      legend_kwds={'label': 'Predicted Cases', 'shrink': 0.8},
                      missing_kwds={'color': 'white', 'edgecolor': 'lightgray', 'linewidth': 0.3})
    axes[1].set_title('Predicted Cholera Cases by LGA\n(White = No Data/Zero Cases)', fontsize=12, fontweight='bold', pad=20)
    axes[1].axis('off')
    
    # Add text annotation for context
    axes[1].text(0.02, 0.02, f'Study LGAs: {df_predictions["lga_name"].nunique()}\nTotal LGAs shown: {len(gdf)}', 
                transform=axes[1].transAxes, fontsize=9, verticalalignment='bottom',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    # Add overall title
    fig.suptitle('Cholera Cases Distribution - Yobe State, Nigeria', fontsize=16, fontweight='bold', y=0.95)
    
    plt.tight_layout()
    
    # Save to temp file first, then copy to volume
    import tempfile
    import os
    temp_map = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
    temp_map_path = temp_map.name
    temp_map.close()
    plt.savefig(temp_map_path, dpi=300, bbox_inches='tight')
    dbutils.fs.cp(f"file://{temp_map_path}", f"{predictions_volume}/cholera_maps.png")
    os.remove(temp_map_path)
    
    print(f"   Maps saved: cholera_maps.png")
    
    # Create a summary of LGA coverage
    study_lgas = set(df_predictions['lga_name'].unique())
    all_lgas = set(gdf['LGA_NAME'].unique())
    
    print(f"   Map Coverage Summary:")
    print(f"      - Total LGAs in shapefile: {len(all_lgas)}")
    print(f"      - LGAs with cholera data: {len(study_lgas)}")
    print(f"      - LGAs without data (shown in white): {len(all_lgas - study_lgas)}")
    
    if len(all_lgas - study_lgas) > 0:
        print(f"      - LGAs without data: {', '.join(sorted(all_lgas - study_lgas))}")
    
    # Create an additional risk map if we have good data
    if len(study_lgas) > 1:
        print(f"   Creating risk level map...")
        
        # Calculate risk levels
        gdf_risk = gdf_actual.copy()
        gdf_risk['risk_level'] = 'No Data'
        
        # Define risk thresholds based on actual data
        if gdf_risk['case_count'].max() > 0:
            q75 = gdf_risk['case_count'].quantile(0.75)
            q50 = gdf_risk['case_count'].quantile(0.50) 
            q25 = gdf_risk['case_count'].quantile(0.25)
            
            gdf_risk.loc[gdf_risk['case_count'] == 0, 'risk_level'] = 'No Cases'
            gdf_risk.loc[(gdf_risk['case_count'] > 0) & (gdf_risk['case_count'] <= q25), 'risk_level'] = 'Low Risk'
            gdf_risk.loc[(gdf_risk['case_count'] > q25) & (gdf_risk['case_count'] <= q50), 'risk_level'] = 'Medium Risk'
            gdf_risk.loc[(gdf_risk['case_count'] > q50) & (gdf_risk['case_count'] <= q75), 'risk_level'] = 'High Risk'
            gdf_risk.loc[gdf_risk['case_count'] > q75, 'risk_level'] = 'Very High Risk'
            
            # Create risk level color map
            risk_colors = {'No Data': 'white', 'No Cases': '#f0f0f0', 'Low Risk': '#fee5d9', 
                          'Medium Risk': '#fcae91', 'High Risk': '#fb6a4a', 'Very High Risk': '#cb181d'}
            
            # Create categorical risk map
            gdf_risk['color'] = gdf_risk['risk_level'].map(risk_colors)
            print(f"      Risk levels calculated using quartile thresholds")
    
    display(fig)
    plt.close()
else:
    print("   Skipping maps (shapefile not available)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Generate PDF Report

# COMMAND ----------

print("\n3. Generating PDF report...")

# PDF filename - write to temp location first
import tempfile
import os

temp_pdf = tempfile.NamedTemporaryFile(mode='wb', suffix='.pdf', delete=False)
pdf_temp_path = temp_pdf.name
temp_pdf.close()

# Create PDF
doc = SimpleDocTemplate(pdf_temp_path, pagesize=A4,
                       rightMargin=72, leftMargin=72,
                       topMargin=72, bottomMargin=18)

# Container for PDF elements
story = []

# Styles
styles = getSampleStyleSheet()
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Heading1'],
    fontSize=24,
    textColor=colors.HexColor('#003366'),
    spaceAfter=30,
    alignment=TA_CENTER,
    fontName='Helvetica-Bold'
)

heading_style = ParagraphStyle(
    'CustomHeading',
    parent=styles['Heading2'],
    fontSize=16,
    textColor=colors.HexColor('#003366'),
    spaceAfter=12,
    spaceBefore=12,
    fontName='Helvetica-Bold'
)

# Title Page
story.append(Spacer(1, 2*inch))
story.append(Paragraph("Cholera Prediction Report", title_style))
story.append(Spacer(1, 0.3*inch))
story.append(Paragraph("Yobe State, Nigeria", styles['Title']))
story.append(Spacer(1, 0.3*inch))
story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", styles['Normal']))
story.append(Spacer(1, 0.2*inch))
story.append(Paragraph("eHealth Africa - Disease Modelling Unit", styles['Normal']))
story.append(PageBreak())

# Executive Summary
story.append(Paragraph("Executive Summary", heading_style))
story.append(Spacer(1, 12))

# Handle date range display gracefully for PDF report
study_period = "Study period not available"
if 'week_start' in df_predictions.columns and 'week_end' in df_predictions.columns:
    study_period = f"{df_predictions['week_start'].min()} to {df_predictions['week_end'].max()}"
elif 'date' in df_predictions.columns:
    study_period = f"{df_predictions['date'].min()} to {df_predictions['date'].max()}"
elif 'year' in df_predictions.columns and 'epi_week' in df_predictions.columns:
    min_year = df_predictions['year'].min()
    max_year = df_predictions['year'].max()
    study_period = f"Year {min_year} to Year {max_year}"

summary_text = f"""
This report presents the results of a machine learning-based cholera prediction system for Yobe State, Nigeria. 
The system analyzes historical epidemiological data combined with environmental and socioeconomic factors to 
predict cholera outbreaks and generate future forecasts.

<b>Key Findings:</b>
• Total historical cases analyzed: {df_predictions['case_count'].sum():.0f}
• Study period: {study_period}
• Number of LGAs: {df_predictions['lga_name'].nunique()}
• Best performing model: {df_model_results.loc[df_model_results['Test R²'].idxmax(), 'Model']}
• Model accuracy (R²): {df_model_results['Test R²'].max():.3f}
• 12-week forecast: {df_future['predicted_cases'].sum():.0f} predicted cases
"""

story.append(Paragraph(summary_text, styles['BodyText']))
story.append(PageBreak())

# Model Performance
story.append(Paragraph("Model Performance", heading_style))
story.append(Spacer(1, 12))

# Create model performance table
model_data = [['Model', 'Train R²', 'Test R²', 'RMSE', 'MAE']]
for _, row in df_model_results.iterrows():
    model_data.append([
        row['Model'],
        f"{row['Train R²']:.3f}",
        f"{row['Test R²']:.3f}",
        f"{row['RMSE']:.3f}",
        f"{row['MAE']:.3f}"
    ])

model_table = Table(model_data, colWidths=[2.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
model_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 12),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.black)
]))
story.append(model_table)
story.append(PageBreak())

# Maps (if available)
if gdf is not None:
    story.append(Paragraph("Geographic Distribution Maps", heading_style))
    story.append(Spacer(1, 12))
    
    # Add explanatory text
    map_explanation = """
    The choropleth maps below show the geographic distribution of cholera cases across all Local Government Areas (LGAs) 
    in the study region. White areas indicate LGAs with no data or zero cases, while colored areas show the intensity 
    of cholera cases using a color scale from light (few cases) to dark red (many cases).
    
    This geographic context helps identify spatial patterns and clusters of cholera transmission, which is crucial 
    for targeted intervention planning and resource allocation.
    """
    story.append(Paragraph(map_explanation, styles['BodyText']))
    story.append(Spacer(1, 12))
    
    try:
        maps_img = Image(f"{predictions_volume}/cholera_maps.png", width=7*inch, height=4*inch)
        story.append(maps_img)
        story.append(Spacer(1, 6))
        
        # Add map legend explanation
        legend_text = f"""
        <b>Map Legend:</b><br/>
        • <b>White areas:</b> LGAs with no cholera data or zero cases<br/>
        • <b>Light to dark red:</b> Increasing number of cholera cases<br/>
        • <b>Gray borders:</b> LGA boundaries for geographic reference<br/>
        • <b>Total LGAs shown:</b> All LGAs in the study region<br/>
        • <b>Data coverage:</b> Study includes {df_predictions['lga_name'].nunique()} LGAs with cholera data
        """
        story.append(Paragraph(legend_text, styles['BodyText']))
        
    except Exception as e:
        story.append(Paragraph(f"Maps not available: {str(e)}", styles['Normal']))
    
    story.append(PageBreak())

# Charts
story.append(Paragraph("Analysis Charts", heading_style))
story.append(Spacer(1, 12))

try:
    charts_img = Image(f"{predictions_volume}/analysis_charts.png", width=6.5*inch, height=6.5*inch)
    story.append(charts_img)
except:
    story.append(Paragraph("Charts not available", styles['Normal']))

story.append(PageBreak())

# Future Predictions Summary
story.append(Paragraph("12-Week Future Forecast", heading_style))
story.append(Spacer(1, 12))

# Group future predictions by LGA
future_summary = df_future.groupby('lga_name')['predicted_cases'].sum().sort_values(ascending=False).reset_index()
future_summary.columns = ['LGA', 'Predicted Cases (12 weeks)']

# Create table
future_data = [['LGA', 'Predicted Cases', 'Risk Level']]
for _, row in future_summary.iterrows():
    total_cases = row['Predicted Cases (12 weeks)']
    if total_cases < 20:
        risk = 'Low'
    elif total_cases < 60:
        risk = 'Medium'
    elif total_cases < 120:
        risk = 'High'
    else:
        risk = 'Very High'
    
    future_data.append([
        row['LGA'],
        f"{total_cases:.0f}",
        risk
    ])

future_table = Table(future_data, colWidths=[3*inch, 2*inch, 1.5*inch])
future_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 12),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.black)
]))
story.append(future_table)
story.append(PageBreak())

# Recommendations
story.append(Paragraph("Recommendations", heading_style))
story.append(Spacer(1, 12))

recommendations = """
Based on the analysis and predictions, the following recommendations are made:

<b>1. Immediate Interventions:</b>
• Focus resources on LGAs classified as "High" or "Very High" risk
• Strengthen surveillance systems in high-risk areas
• Pre-position medical supplies and personnel

<b>2. Preventive Measures:</b>
• Improve water, sanitation, and hygiene (WASH) infrastructure
• Conduct public health education campaigns
• Ensure adequate chlorination of water sources

<b>3. Monitoring and Evaluation:</b>
• Continue weekly case reporting
• Update predictions monthly with new data
• Track intervention effectiveness

<b>4. Data Collection:</b>
• Maintain consistent epidemiological data collection
• Consider adding additional environmental variables
• Validate predictions against actual outcomes
"""

story.append(Paragraph(recommendations, styles['BodyText']))

# Build PDF
doc.build(story)

# Copy to Unity Catalog volume
pdf_filename = f"{predictions_volume}/Cholera_Prediction_Report_Complete.pdf"
dbutils.fs.cp(f"file://{pdf_temp_path}", pdf_filename)
os.remove(pdf_temp_path)

print(f"   ✅ PDF report generated: {pdf_filename}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary

# COMMAND ----------

print("\n" + "="*70)
print("PDF REPORT GENERATION COMPLETE!")
print("="*70)
print(f"\nOutput File:")
print(f"  {predictions_volume}/Cholera_Prediction_Report_Complete.pdf")

print(f"\nReport Contents:")
print(f"  • Title page with project information")
print(f"  • Executive summary with key findings")
print(f"  • Model performance comparison table")
print(f"  • Choropleth maps (actual vs predicted)")
print(f"  • Analysis charts (time series, forecasts)")
print(f"  • 12-week future forecast by LGA")
print(f"  • Recommendations for action")

print(f"\nTo download the report:")
print(f"  databricks fs cp {predictions_volume}/Cholera_Prediction_Report_Complete.pdf ./report.pdf")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exit Successfully

# COMMAND ----------

dbutils.notebook.exit("SUCCESS")
