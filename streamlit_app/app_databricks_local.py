"""
Cholera Prediction System - Streamlit Web Application (Databricks Connected)
Interactive dashboard for cholera outbreak prediction - exactly like local app but with Databricks
"""

import streamlit as st
import pandas as pd
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
from datetime import datetime, timedelta
import base64
import json

# Import Databricks connector
try:
    from databricks_connector import (
        get_latest_predictions,
        get_future_forecast,
        get_model_performance,
        get_historical_predictions,
        check_databricks_connection,
        query_databricks
    )
    DATABRICKS_AVAILABLE = True
except ImportError:
    DATABRICKS_AVAILABLE = False
    st.error("Databricks connector not available!")

# Import pipeline runner for local functionality
try:
    from pipeline_runner import (
        run_script,
        check_prerequisites,
        get_predictions_file,
        get_future_predictions_file,
        get_pdf_report_file,
        get_epi_data_file,
        get_shapefile,
        save_uploaded_data,
        PARENT_DIR,
        DATA_DIR,
        PREDICTIONS_DIR
    )
    LOCAL_AVAILABLE = True
except ImportError:
    LOCAL_AVAILABLE = False

# For compatibility
if LOCAL_AVAILABLE:
    parent_dir = PARENT_DIR

# Page configuration
st.set_page_config(
    page_title="Cholera Prediction System - Nigeria (Databricks)",
    page_icon="🦠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: bold;
        color: #1f77b4;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3cd;
        border: 1px solid #ffeeba;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def main():
    """Main application"""
    
    # Header with logo
    col1, col2, col3 = st.columns([1, 4, 1])
    with col1:
        try:
            st.image("eHA-logo.png", width=150)
        except:
            st.markdown("**eHealth Africa**")
    with col2:
        st.markdown('<h1 class="main-header">🦠 Cholera Prediction System</h1>', unsafe_allow_html=True)
    with col3:
        # Connection status indicator
        if DATABRICKS_AVAILABLE:
            with st.spinner(""):
                is_connected = check_databricks_connection()
            if is_connected:
                st.success("🔗 Databricks Connected")
            else:
                st.error("🔌 Connection Failed")
        else:
            st.error("❌ No Databricks")
    
    st.markdown("**Interactive Dashboard for Cholera Outbreak Prediction in Nigeria (Databricks Powered)**")
    
    # Sidebar
    with st.sidebar:
        try:
            st.image("eHA-logo.png", use_container_width=True)
        except:
            st.markdown("**eHealth Africa**")
        st.title("Navigation")
        
        page = st.radio(
            "Select Page:",
            ["📊 Dashboard", "📤 Upload Data", "🚀 Run Pipeline", "📈 Results & Reports", "🔍 Diagnostics", "ℹ️ About"]
        )
        
        st.markdown("---")
        st.markdown("### Quick Stats")
        
        # Load quick stats from Databricks
        if DATABRICKS_AVAILABLE and check_databricks_connection():
            try:
                from databricks_connector import get_quick_stats
                
                with st.spinner("Loading stats..."):
                    stats = get_quick_stats()
                
                if "error" not in stats:
                    st.metric("Total Cases", f"{int(stats['total_cases']):,}")
                    st.metric("LGAs Affected", int(stats['unique_lgas']))
                else:
                    st.info(f"📊 No prediction data yet")
                    st.caption("Run the pipeline to generate stats")
            except Exception as e:
                st.info("📊 Connect to see stats")
                st.caption(f"Error: {str(e)[:50]}...")
        else:
            st.info("Connect to Databricks to see stats")
        
        # Refresh button
        if st.button("🔄 Refresh Data"):
            st.cache_data.clear()
            st.rerun()
    
    # Route to pages
    if page == "📊 Dashboard":
        show_dashboard()
    elif page == "📤 Upload Data":
        show_upload_page()
    elif page == "🚀 Run Pipeline":
        show_pipeline_page()
    elif page == "📈 Results & Reports":
        show_results_page()
    elif page == "🔍 Diagnostics":
        show_diagnostics_page()
    elif page == "ℹ️ About":
        show_about_page()

def show_dashboard():
    """Dashboard page - exactly like original but using Databricks data"""
    st.header("📊 Dashboard Overview")
    
    if not DATABRICKS_AVAILABLE or not check_databricks_connection():
        st.error("⚠️ Cannot connect to Databricks. Please check your connection.")
        st.info("**Connection Details:**")
        st.code("""
        Workspace: https://1233387161743825.5.gcp.databricks.com
        HTTP Path: /sql/1.0/warehouses/b5575df557d1ad9b
        Compute: epidemia (13.3 LTS ML)
        """)
        return
    
    # Load data from Databricks
    with st.spinner("Loading data from Databricks Unity Catalog..."):
        df_pred = get_latest_predictions()
    
    if df_pred.empty:
        st.warning("⚠️ No predictions available in Databricks. Please run the pipeline first.")
        if st.button("Go to Pipeline"):
            st.session_state.page = "🚀 Run Pipeline"
            st.rerun()
        return
    
    # Show debug info about loaded data
    with st.expander("🔍 Debug: Loaded Data Info"):
        st.write(f"**Data shape:** {df_pred.shape}")
        st.write(f"**Columns:** {list(df_pred.columns)}")
        if not df_pred.empty:
            st.write("**Sample data:**")
            st.dataframe(df_pred.head(3))
    
    # Metrics row with flexible column detection
    col1, col2, col3, col4 = st.columns(4)
    
    # Find prediction columns
    pred_cols = [col for col in df_pred.columns if any(word in col.lower() for word in ['predict', 'forecast'])]
    case_cols = [col for col in df_pred.columns if 'case' in col.lower() and 'predict' not in col.lower()]
    lga_cols = [col for col in df_pred.columns if any(word in col.lower() for word in ['lga', 'location', 'area'])]
    
    with col1:
        if pred_cols and pd.api.types.is_numeric_dtype(df_pred[pred_cols[0]]):
            predicted_total = df_pred[pred_cols[0]].sum()
            st.metric("Total Predicted Cases", f"{predicted_total:.0f}")
            st.caption(f"Using: {pred_cols[0]}")
        else:
            st.metric("Total Predicted Cases", "N/A")
            st.caption("No prediction column found")
            
    with col2:
        if case_cols and pd.api.types.is_numeric_dtype(df_pred[case_cols[0]]):
            actual_total = df_pred[case_cols[0]].sum()
            st.metric("Total Actual Cases", f"{actual_total:.0f}")
            st.caption(f"Using: {case_cols[0]}")
        else:
            st.metric("Total Actual Cases", "N/A")
            st.caption("No case column found")
            
    with col3:
        # Count high values as high risk
        if pred_cols and pd.api.types.is_numeric_dtype(df_pred[pred_cols[0]]):
            high_threshold = df_pred[pred_cols[0]].quantile(0.8)  # Top 20%
            high_risk = (df_pred[pred_cols[0]] > high_threshold).sum()
            st.metric("High Risk Periods", high_risk)
            st.caption(f"Above {high_threshold:.1f}")
        else:
            st.metric("High Risk Periods", "N/A")
            
    with col4:
        if lga_cols:
            lgas = df_pred[lga_cols[0]].nunique()
            st.metric("LGAs Covered", lgas)
            st.caption(f"Using: {lga_cols[0]}")
        else:
            st.metric("LGAs Covered", "N/A")
    
    # Interactive Map - same as original
    st.subheader("🗺️ Interactive Choropleth Map")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.info("💡 **Map Controls:** Click & drag to pan | Scroll to zoom | Hover for details")
    with col2:
        map_style = st.selectbox("Map Style:", ["Light", "Dark", "Street", "Satellite"], index=0)
    with col3:
        st.metric("LGAs Displayed", df_pred['lga_name'].nunique())
    
    show_interactive_map(df_pred, map_style)
    
    # Time series - same as original
    st.subheader("📈 Cases Over Time")
    show_time_series(df_pred)
    
    # Risk distribution - same as original
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📊 Risk Distribution")
        show_risk_distribution(df_pred)
    with col2:
        st.subheader("🏘️ Cases by LGA")
        show_lga_distribution(df_pred)

def show_interactive_map(df_pred, map_style="Light"):
    """Interactive choropleth map - exactly same as original"""
    try:
        # Map style mapping
        style_map = {
            "Light": "carto-positron",
            "Dark": "carto-darkmatter", 
            "Street": "open-street-map",
            "Satellite": "satellite-streets"
        }
        
        mapbox_style = style_map.get(map_style, "carto-positron")
        
        # Load shapefile - try to get from local first
        if LOCAL_AVAILABLE:
            shapefile = get_shapefile()
        else:
            # Fallback to hardcoded path
            shapefile = Path("../Data/LGA.shp")
        
        if not shapefile.exists():
            st.error(f"Shapefile not found: {shapefile}")
            st.info("Place LGA.shp file in the Data folder")
            return
            
        gdf = gpd.read_file(shapefile)
        
        # Find LGA column
        lga_cols = [col for col in gdf.columns if 'lga' in col.lower()]
        if not lga_cols:
            st.error("No LGA column found in shapefile")
            return
            
        lga_col = lga_cols[0]
        gdf[lga_col] = gdf[lga_col].str.strip().str.title()
        
        # Aggregate predictions by LGA
        prediction_col = 'predicted_cases' if 'predicted_cases' in df_pred.columns else 'case_count'
        lga_summary = df_pred.groupby('lga_name').agg({
            'case_count': 'sum',
            prediction_col: 'sum'
        }).reset_index()
        
        # Merge with shapefile
        gdf = gdf.merge(lga_summary, left_on=lga_col, right_on='lga_name', how='left')
        
        # Fill NaN values
        gdf[prediction_col] = gdf[prediction_col].fillna(0)
        gdf['case_count'] = gdf['case_count'].fillna(0)
        
        # Convert to WGS84
        if gdf.crs is None:
            st.warning("Shapefile has no CRS, assuming WGS84")
            gdf = gdf.set_crs(epsg=4326)
        elif gdf.crs.to_epsg() != 4326:
            gdf = gdf.to_crs(epsg=4326)
        
        # Get center point
        centroid = gdf.geometry.unary_union.centroid
        center_lat = centroid.y
        center_lon = centroid.x
        
        # Create GeoJSON format for Plotly
        geojson = json.loads(gdf.to_json())
        
        # Create custom color scale
        colorscale = [
            [0, '#ffffcc'],      # Very light yellow (0 cases)
            [0.1, '#ffeda0'],    # Light yellow
            [0.2, '#fed976'],    # Yellow
            [0.3, '#feb24c'],    # Light orange
            [0.5, '#fd8d3c'],    # Orange
            [0.7, '#fc4e2a'],    # Red-orange
            [0.85, '#e31a1c'],   # Red
            [1, '#bd0026']       # Dark red (highest cases)
        ]
        
        # Prepare hover text
        hover_text = []
        for idx, row in gdf.iterrows():
            text = f"<b>{row[lga_col]}</b><br>"
            text += f"Predicted Cases: {row[prediction_col]:.1f}<br>"
            text += f"Actual Cases: {row['case_count']:.0f}<br>"
            text += f"<extra></extra>"
            hover_text.append(text)
        
        # Create choropleth
        fig = go.Figure(go.Choroplethmapbox(
            geojson=geojson,
            locations=gdf.index,
            z=gdf[prediction_col],
            colorscale=colorscale,
            text=gdf[lga_col],
            hovertext=hover_text,
            hovertemplate='%{hovertext}',
            marker_opacity=0.8,
            marker_line_width=2,
            marker_line_color='rgba(255, 255, 255, 0.9)',
            showscale=True,
            colorbar=dict(
                title=dict(
                    text="Predicted<br>Cases",
                    font=dict(size=14, color='#333')
                ),
                thickness=20,
                len=0.7,
                bgcolor='rgba(255, 255, 255, 0.8)',
                borderwidth=1,
                bordercolor='#ccc',
                tickfont=dict(size=12),
                x=1.02
            )
        ))
        
        fig.update_layout(
            mapbox=dict(
                style=mapbox_style,
                center=dict(lat=center_lat, lon=center_lon),
                zoom=6
            ),
            height=600,
            margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error creating map: {e}")
        st.info("Make sure shapefile is available and properly formatted")

def show_time_series(df_pred):
    """Time series chart"""
    try:
        # Handle different date column possibilities
        if 'year' in df_pred.columns and 'epi_week' in df_pred.columns:
            # Create period column
            df_pred['period'] = df_pred['year'].astype(str) + '-W' + df_pred['epi_week'].astype(str)
            time_col = 'period'
        elif 'week_start' in df_pred.columns:
            time_col = 'week_start'
            df_pred[time_col] = pd.to_datetime(df_pred[time_col])
        else:
            st.info("Time series not available - missing date columns")
            return
        
        # Aggregate by time
        case_col = 'case_count' if 'case_count' in df_pred.columns else 'predicted_cases'
        time_series = df_pred.groupby(time_col)[case_col].sum().reset_index()
        
        fig = px.line(
            time_series,
            x=time_col,
            y=case_col,
            markers=True,
            title="Cases Over Time"
        )
        
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error creating time series: {e}")

def show_risk_distribution(df_pred):
    """Risk distribution chart"""
    try:
        if 'risk_category' in df_pred.columns:
            risk_counts = df_pred['risk_category'].value_counts()
        else:
            # Create risk categories from case counts
            df_pred['risk_level'] = pd.cut(
                df_pred['case_count'],
                bins=[0, 1, 5, 10, float('inf')],
                labels=['No Cases', 'Low', 'Medium', 'High']
            )
            risk_counts = df_pred['risk_level'].value_counts()
        
        fig = px.pie(
            values=risk_counts.values,
            names=risk_counts.index,
            title="Risk Distribution"
        )
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error creating risk chart: {e}")

def show_lga_distribution(df_pred):
    """LGA distribution chart"""
    try:
        case_col = 'case_count' if 'case_count' in df_pred.columns else 'predicted_cases'
        lga_cases = df_pred.groupby('lga_name')[case_col].sum().sort_values(ascending=False).head(10)
        
        fig = px.bar(
            x=lga_cases.values,
            y=lga_cases.index,
            orientation='h',
            title="Top 10 LGAs by Cases"
        )
        
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error creating LGA chart: {e}")

def show_upload_page():
    """Upload data page - connects to Databricks"""
    st.header("📤 Upload Data to Databricks")
    
    st.info("Upload new cholera case data that will be processed and stored in Databricks Unity Catalog")
    
    uploaded_file = st.file_uploader(
        "Choose Excel file with cholera cases",
        type=['xlsx', 'xls'],
        help="Upload epidemiological data in Excel format"
    )
    
    if uploaded_file:
        try:
            df = pd.read_excel(uploaded_file)
            
            st.success(f"✅ File loaded: {len(df)} records")
            st.dataframe(df.head(), use_container_width=True)
            
            # Show column mapping
            st.subheader("Column Mapping")
            st.info("Verify these columns match your data structure:")
            
            col1, col2 = st.columns(2)
            with col1:
                st.write("**Expected Columns:**")
                st.write("- LGA Name")
                st.write("- Date/Week")
                st.write("- Case Count")
            with col2:
                st.write("**Your Columns:**")
                for col in df.columns:
                    st.write(f"- {col}")
            
            if st.button("📤 Upload to Databricks", type="primary"):
                with st.spinner("Uploading to Databricks Unity Catalog..."):
                    try:
                        # Here you would implement upload to Databricks
                        from databricks_connector import upload_data_to_unity_catalog
                        
                        result = upload_data_to_unity_catalog(df)
                        
                        if result.get("success"):
                            st.success("✅ Data uploaded successfully to Unity Catalog!")
                            st.info("Data is now available for processing in Databricks")
                            
                            # Option to run pipeline immediately
                            st.markdown("---")
                            st.subheader("🚀 Run Pipeline with New Data")
                            
                            st.info("""
                            **Why run the complete pipeline?**
                            
                            Your uploaded cholera data contains specific LGAs that need:
                            1. 🌍 **Environmental data extraction** from Google Earth Engine for those LGAs
                            2. 👥 **Socioeconomic data** for those specific locations  
                            3. 🔄 **Data merging** with your new cholera cases
                            4. 🤖 **Model training** on the complete dataset
                            5. 📊 **Prediction generation** and report creation
                            """)
                            
                            if st.button("🚀 Execute Pipeline Now", type="secondary"):
                                st.info("Redirecting to pipeline execution...")
                                st.switch_page("🚀 Run Pipeline")
                        else:
                            st.error(f"Upload failed: {result.get('error')}")
                            
                    except Exception as e:
                        st.error(f"Upload failed: {e}")
                        
        except Exception as e:
            st.error(f"Error reading file: {e}")

def show_pipeline_page():
    """Pipeline execution page - actually runs Databricks notebooks"""
    st.header("🚀 Run Pipeline on Databricks")
    
    if not DATABRICKS_AVAILABLE or not check_databricks_connection():
        st.error("❌ Cannot connect to Databricks")
        return
    
    st.info("Execute the cholera prediction pipeline using Databricks Jobs with serverless compute")
    
    # Import required functions
    from databricks_connector import (
        explore_unity_catalog, 
        run_sequential_pipeline,
        get_databricks_jobs,
        find_pipeline_job
    )
    
    # Check current status
    catalog_info = explore_unity_catalog()
    
    # Show what's missing
    missing_files = []
    prediction_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/predictions', [])
    model_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/model_output', [])
    
    if not any('future_predictions' in f for f in prediction_files):
        missing_files.append("future_predictions_12weeks")
    if not any('model_results' in f for f in model_files):
        missing_files.append("model_results")
    if not any('cholera_predictions' in f for f in prediction_files):
        missing_files.append("cholera_predictions")
    
    # Status display
    col1, col2 = st.columns([2, 1])
    with col1:
        if missing_files:
            st.warning(f"⚠️ Missing files: {', '.join(missing_files)}")
        else:
            st.success("✅ All prediction files exist!")
    
    with col2:
        # Check job status
        try:
            pipeline_job = find_pipeline_job()
            if pipeline_job:
                job_name = pipeline_job.get("settings", {}).get("name", "Unknown")
                st.success(f"✅ Pipeline job found: {job_name}")
            else:
                st.warning("⚠️ No pipeline job found (will use first available)")
        except:
            st.warning("⚠️ Cannot check job status")
    
    st.markdown("---")
    
    # Main execution section
    st.subheader("🎯 Automated Pipeline Execution")
    
    # Pipeline configuration
    st.subheader("⚙️ Pipeline Configuration")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        skip_environmental = st.checkbox(
            "⏭️ Skip Environmental Data Extraction (GEE)", 
            value=False,
            help="Check this if environmental data already exists for your LGAs. Uncheck for new LGAs or updated date ranges."
        )
        
        if skip_environmental:
            st.info("🔄 Will start from data merging (faster, ~10 minutes)")
        else:
            st.warning("🌍 Will extract GEE data for LGAs in your uploaded data (slower, ~30-60 minutes)")
    
    with col2:
        st.metric("Expected Runtime", 
                 "~10 min" if skip_environmental else "~30-60 min")
    
    # Show complete pipeline steps
    st.write("**Complete Pipeline Steps:**")
    
    all_pipeline_steps = [
        ("Extract Environmental Data (GEE)", "databricks_notebooks/00_extract_weekly_checkpoint", "Gets weather, NDVI, etc. from Google Earth Engine for your LGAs"),
        ("Extract Socioeconomic Data", "databricks_notebooks/01_extract_socioeconomic_data", "Gets population, wealth index for your LGAs"),
        ("Merge All Data", "databricks_notebooks/02_merge_all_data", "Combines cholera + environmental + socioeconomic data"),
        ("Train Models & Predict", "databricks_notebooks/03_train_predict_visualize", "ML training and prediction generation"),
        ("Generate PDF Report", "databricks_notebooks/04_generate_pdf_report", "Creates final PDF with maps and charts")
    ]
    
    # Show which steps will run
    start_index = 2 if skip_environmental else 0
    pipeline_steps = all_pipeline_steps[start_index:]
    
    st.write("**Steps that will be executed:**")
    
    for i, (step_name, notebook, description) in enumerate(pipeline_steps):
        col1, col2, col3 = st.columns([3, 2, 1])
        
        with col1:
            st.write(f"**{i+1}. {step_name}**")
            st.caption(description)
        
        with col2:
            st.code(notebook.split('/')[-1])
        
        with col3:
            if st.button(f"▶️ Run", key=f"run_step_{i}"):
                # Execute single notebook
                with st.spinner(f"Executing {step_name}..."):
                    result = run_databricks_notebook(notebook)
                    
                    if result.get("success"):
                        st.success(f"✅ {step_name} started!")
                        st.info(f"Job ID: {result.get('run_id')}")
                        st.info("Check status below or refresh page for updates")
                    else:
                        st.error(f"❌ Failed to start {step_name}")
                        st.error(f"Error: {result.get('error')}")
    
    st.markdown("---")
    
    # Complete pipeline execution
    st.subheader("🚀 Complete Pipeline Execution")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.write("**Execute all selected notebooks sequentially with real-time monitoring**")
        if skip_environmental:
            st.info("Will run 3 notebooks starting from data merging (faster)")
        else:
            st.warning("Will run all 5 notebooks including GEE extraction for your LGAs (comprehensive)")
        
        # Important note about LGA dependency
        if not skip_environmental:
            st.info("🌍 **GEE Extraction**: Environmental data will be extracted specifically for the LGAs present in your uploaded cholera dataset")
        
        # Pipeline execution button
        if st.button("🚀 Execute Complete Pipeline", type="primary", use_container_width=True):
            # Initialize session state for pipeline execution
            if 'pipeline_running' not in st.session_state:
                st.session_state.pipeline_running = True
                st.session_state.pipeline_results = []
            
            # Progress containers
            progress_container = st.container()
            status_container = st.container()
            
            with progress_container:
                progress_bar = st.progress(0)
                status_text = st.empty()
            
            def update_progress(message, progress):
                status_text.text(message)
                progress_bar.progress(progress)
            
            # Execute pipeline with skip_environmental parameter
            with st.spinner("Executing complete pipeline..."):
                results = run_sequential_pipeline(
                    progress_callback=update_progress,
                    skip_environmental=skip_environmental
                )
            
            st.session_state.pipeline_running = False
            st.session_state.pipeline_results = results
            
            # Display results
            with status_container:
                st.subheader("📊 Pipeline Execution Results")
                
                all_success = all(r.get("success", False) for r in results)
                
                if all_success:
                    st.success("🎉 Pipeline completed successfully!")
                    st.balloons()
                else:
                    st.error("❌ Pipeline failed")
                
                # Show detailed results
                for result in results:
                    step_name = result.get("step", "Unknown")
                    status = result.get("status", "unknown")
                    
                    if result.get("success"):
                        st.success(f"✅ **{step_name}**: {status}")
                        if result.get("run_page_url"):
                            st.markdown(f"[View Job Details]({result.get('run_page_url')})")
                    else:
                        st.error(f"❌ **{step_name}**: {status}")
                        if result.get("error"):
                            st.error(f"Error: {result.get('error')}")
                        if result.get("run_page_url"):
                            st.markdown(f"[View Job Details]({result.get('run_page_url')})")
                
                # Show final status
                if all_success:
                    st.success("🔄 **Refresh the app to see generated files in Results & Reports**")
    
    with col2:
        if skip_environmental:
            st.write("**Expected Runtime (Skip GEE):**")
            st.write("• Merge Data: ~5 min")
            st.write("• Train & Predict: ~15 min")  
            st.write("• Generate Report: ~5 min")
            st.write("**Total: ~25 minutes**")
        else:
            st.write("**Expected Runtime (Full Pipeline):**")
            st.write("• GEE Extraction: ~20-40 min")
            st.write("• Socioeconomic: ~2-5 min")
            st.write("• Merge Data: ~5 min")
            st.write("• Train & Predict: ~15 min")
            st.write("• Generate Report: ~5 min")
            st.write("**Total: ~45-70 minutes**")
        
        st.write("**What gets created:**")
        st.write("• Environmental data for your LGAs")
        st.write("• Merged dataset")
        st.write("• Prediction files")
        st.write("• Model results")
        st.write("• PDF report with maps")
    
    # Status checking section
    st.markdown("---")
    st.subheader("🔍 Current Status")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔄 Refresh File Status"):
            with st.spinner("Checking Unity Catalog..."):
                catalog_info = explore_unity_catalog()
                prediction_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/predictions', [])
                model_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/model_output', [])
                
                st.write("**📊 Prediction Files:**")
                if prediction_files:
                    for f in prediction_files:
                        st.write(f"✅ {f}")
                else:
                    st.write("❌ No files found")
                
                st.write("**🤖 Model Files:**")
                if model_files:
                    for f in model_files:
                        st.write(f"✅ {f}")
                else:
                    st.write("❌ No files found")
    
    with col2:
        st.write("**💡 Quick Actions:**")
        
        if st.button("📊 Open Databricks Jobs"):
            st.markdown("[Databricks Jobs Console](https://1233387161743825.5.gcp.databricks.com/#job)")
            
        if st.button("🖥️ View Cluster Status"):
            st.markdown("[Compute Clusters](https://1233387161743825.5.gcp.databricks.com/#setting/clusters)")
            
        if st.button("📈 Go to Results"):
            st.info("Switch to 'Results & Reports' tab to see pipeline outputs")

def show_results_page():
    """Results and reports page - from Databricks"""
    st.header("📈 Results & Reports from Databricks")
    
    if not DATABRICKS_AVAILABLE or not check_databricks_connection():
        st.error("❌ Cannot connect to Databricks")
        return
    
    # Tabs for different result types
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Model Performance", "🔮 Future Forecast", "📄 PDF Report", "📥 Downloads"])
    
    with tab1:
        show_model_performance()
    
    with tab2:
        show_future_predictions()
    
    with tab3:
        show_pdf_report_databricks()
    
    with tab4:
        show_downloads_databricks()

def show_model_performance():
    """Model performance from Databricks"""
    st.subheader("📊 Model Performance Metrics")
    
    try:
        with st.spinner("Loading model performance from Databricks..."):
            performance_df = get_model_performance()
        
        if performance_df.empty:
            st.warning("No model performance data available")
            return
        
        # Display performance table
        st.dataframe(performance_df, use_container_width=True)
        
        # Best model highlight - handle different column names
        r2_cols = [col for col in performance_df.columns if 'r²' in col.lower() or 'r2' in col.lower()]
        model_cols = [col for col in performance_df.columns if 'model' in col.lower()]
        
        if r2_cols and model_cols:
            best_idx = performance_df[r2_cols[0]].idxmax()
            best_model = performance_df.iloc[best_idx]
            st.success(f"🏆 **Best Model:** {best_model[model_cols[0]]} with {r2_cols[0]} = {best_model[r2_cols[0]]:.4f}")
        else:
            st.info("Model performance data structure not recognized - showing raw data above")
        
    except Exception as e:
        st.error(f"Error loading model performance: {e}")

def show_future_predictions():
    """Future predictions from Databricks"""
    st.subheader("🔮 12-Week Future Forecast")
    
    try:
        with st.spinner("Loading forecast from Databricks..."):
            df_future = get_future_forecast()
        
        if df_future.empty:
            st.warning("No forecast data available")
            st.info("💡 Check the 🔍 Diagnostics page to see what files were actually created by the pipeline")
            return
        
        # Show what we found
        st.success(f"✅ Loaded forecast data: {len(df_future)} rows, {len(df_future.columns)} columns")
        
        # Debug: Show available columns
        with st.expander("🔍 Debug: Available Columns"):
            st.write("**Columns in forecast data:**")
            for col in df_future.columns:
                st.write(f"- {col} (type: {df_future[col].dtype})")
        
        # Find the prediction column (flexible naming)
        prediction_cols = [col for col in df_future.columns if any(word in col.lower() for word in ['predict', 'forecast', 'cases'])]
        if prediction_cols:
            pred_col = prediction_cols[0]  # Use first prediction column found
            st.info(f"Using prediction column: **{pred_col}**")
        else:
            # If no clear prediction column, use first numeric column
            numeric_cols = df_future.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                pred_col = numeric_cols[0]
                st.warning(f"No prediction column found, using: **{pred_col}**")
            else:
                st.error("No numeric columns found for predictions")
                st.dataframe(df_future)
                return
        
        # Summary metrics
        try:
            total_predicted = df_future[pred_col].sum()
            st.metric("Total Predicted Cases (12 weeks)", f"{total_predicted:.0f}")
        except:
            st.error(f"Could not calculate sum for column: {pred_col}")
        
        # Chart - try to find date/time columns
        date_cols = [col for col in df_future.columns if any(word in col.lower() for word in ['date', 'week', 'time'])]
        lga_cols = [col for col in df_future.columns if any(word in col.lower() for word in ['lga', 'location', 'area', 'region'])]
        
        if date_cols and lga_cols:
            try:
                # Convert date column if needed
                if df_future[date_cols[0]].dtype == 'object':
                    df_future[date_cols[0]] = pd.to_datetime(df_future[date_cols[0]], errors='coerce')
                
                fig = px.line(
                    df_future,
                    x=date_cols[0],
                    y=pred_col,
                    color=lga_cols[0],
                    markers=True,
                    title=f"Forecast: {pred_col} by {lga_cols[0]}"
                )
                
                st.plotly_chart(fig, use_container_width=True)
            except Exception as e:
                st.warning(f"Could not create chart: {e}")
                # Fallback: simple line chart
                try:
                    st.line_chart(df_future[pred_col])
                except:
                    pass
        
        # Data table
        st.subheader("📊 Forecast Data")
        st.dataframe(df_future, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error loading forecast: {e}")
        st.info("💡 Check the 🔍 Diagnostics page to see what files exist")

def show_pdf_report_databricks():
    """PDF report from Databricks"""
    st.subheader("📄 PDF Report")
    st.info("PDF reports are generated and stored in Databricks Unity Catalog volumes")
    
    # Import PDF functions
    from databricks_connector import get_pdf_reports, download_pdf_from_databricks, download_pdf_alternative, check_pdf_file_existence
    
    with st.spinner("Checking for PDF reports..."):
        try:
            pdf_files = get_pdf_reports()
            
            if pdf_files:
                st.success(f"Found {len(pdf_files)} PDF report(s)")
                
                for pdf_file in pdf_files:
                    st.write(f"📄 **{pdf_file}**")
                    
                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col1:
                        st.code(f"/Volumes/eha/cholera_prediction/predictions/{pdf_file}")
                    
                    with col2:
                        if st.button(f"📥 Download PDF", key=f"download_pdf_{pdf_file}"):
                            with st.spinner(f"Downloading {pdf_file}..."):
                                try:
                                    # First check if file exists
                                    st.info("Checking if PDF file exists...")
                                    file_exists = check_pdf_file_existence(pdf_file)
                                    
                                    if not file_exists:
                                        st.error(f"PDF file not found: {pdf_file}")
                                        st.info("💡 The PDF file doesn't exist. Re-run the pipeline to generate it.")
                                        return
                                    
                                    st.success("PDF file exists! Attempting download...")
                                    
                                    # Try main download method
                                    pdf_content = download_pdf_from_databricks(pdf_file)
                                    
                                    # If main method fails, try alternative
                                    if not pdf_content:
                                        st.info("Trying alternative download method...")
                                        pdf_content = download_pdf_alternative(pdf_file)
                                    
                                    if pdf_content and len(pdf_content) > 0:
                                        st.download_button(
                                            label=f"💾 Save {pdf_file}",
                                            data=pdf_content,
                                            file_name=pdf_file,
                                            mime="application/pdf"
                                        )
                                        st.success(f"✅ PDF ready for download! ({len(pdf_content)} bytes)")
                                    else:
                                        st.error("Failed to download PDF - file may not exist or be empty")
                                        st.info(f"💡 **Troubleshooting steps:**")
                                        st.info(f"1. Check if PDF was created by running the pipeline again")
                                        st.info(f"2. Verify file exists in Databricks workspace")
                                        st.info(f"3. Use 'View in Databricks' as alternative")
                                        st.code(f"/Volumes/eha/cholera_prediction/predictions/{pdf_file}")
                                        
                                        # Show debug info
                                        with st.expander("🔍 Debug Information"):
                                            st.write("**Expected file location:**")
                                            st.code(f"/Volumes/eha/cholera_prediction/predictions/{pdf_file}")
                                            st.write("**Check this location in Databricks workspace**")
                                            st.write("**If file doesn't exist, re-run notebook 04_generate_pdf_report**")
                                            
                                except Exception as e:
                                    st.error(f"Error downloading PDF: {e}")
                                    st.info(f"💡 Try using the 'View in Databricks' option instead")
                    
                    with col3:
                        if st.button(f"🔗 View in Databricks", key=f"view_pdf_{pdf_file}"):
                            databricks_url = f"https://1233387161743825.5.gcp.databricks.com/#files/Volumes/eha/cholera_prediction/predictions/{pdf_file}"
                            st.markdown(f"[Open PDF Report]({databricks_url})")
                            
                st.info("💡 Use 'Download PDF' to save directly to your computer or 'View in Databricks' to open in browser")
                
            else:
                st.warning("No PDF reports found. Run the pipeline to generate reports.")
                
        except Exception as e:
            st.error(f"Error checking PDF reports: {e}")

def show_diagnostics_page():
    """Diagnostics page to explore what exists in Unity Catalog"""
    st.header("🔍 Unity Catalog Diagnostics")
    
    if not DATABRICKS_AVAILABLE or not check_databricks_connection():
        st.error("❌ Cannot connect to Databricks")
        return
    
    st.info("This page shows what actually exists in your Unity Catalog to help debug data access issues.")
    
    # Import the explore function
    from databricks_connector import explore_unity_catalog
    
    with st.spinner("Exploring Unity Catalog..."):
        catalog_info = explore_unity_catalog()
    
    # Display results
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🗂️ Catalogs")
        if catalog_info['catalogs']:
            for catalog in catalog_info['catalogs']:
                st.write(f"✅ {catalog}")
        else:
            st.write("❌ No catalogs found")
        
        st.subheader("📋 Schemas in 'eha'")
        if catalog_info['schemas']:
            for schema in catalog_info['schemas']:
                st.write(f"✅ {schema}")
        else:
            st.write("❌ No schemas found in 'eha'")
    
    with col2:
        st.subheader("📊 Tables in 'eha.cholera_prediction'")
        if catalog_info['tables']:
            for table in catalog_info['tables']:
                st.write(f"✅ {table}")
        else:
            st.write("❌ No tables found")
        
        st.subheader("💾 Volumes in 'eha.cholera_prediction'")
        if catalog_info['volumes']:
            for volume in catalog_info['volumes']:
                st.write(f"✅ {volume}")
        else:
            st.write("❌ No volumes found")
    
    # Volume files
    st.subheader("📁 Files in Volumes")
    for path, files in catalog_info['volume_files'].items():
        with st.expander(f"📂 {path}"):
            if files:
                for file in files:
                    st.write(f"📄 {file}")
            else:
                st.write("❌ No files found or path doesn't exist")
    
    # Test queries
    st.subheader("🧪 Test Queries")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Test Main Data Table"):
            try:
                result = query_databricks("SELECT COUNT(*) as count FROM eha.cholera_prediction.cholera_merged_data")
                if not result.empty:
                    st.success(f"✅ Found {result.iloc[0]['count']} records")
                else:
                    st.warning("⚠️ Query returned empty result")
            except Exception as e:
                st.error(f"❌ Query failed: {e}")
    
    with col2:
        if st.button("Show Table Schema"):
            try:
                result = query_databricks("DESCRIBE eha.cholera_prediction.cholera_merged_data")
                if not result.empty:
                    st.success("✅ Table schema:")
                    st.dataframe(result)
                else:
                    st.warning("⚠️ No schema info returned")
            except Exception as e:
                st.error(f"❌ Schema query failed: {e}")
    
    # Manual query box
    st.subheader("🔧 Manual Query")
    manual_query = st.text_area(
        "Enter SQL Query:",
        value="SELECT * FROM eha.cholera_prediction.cholera_merged_data LIMIT 5",
        height=100
    )
        
    if st.button("🔍 Execute Query"):
        if manual_query.strip():
            with st.spinner("Executing query..."):
                try:
                    result = query_databricks(manual_query)
                    if not result.empty:
                        st.success(f"✅ Query executed successfully! ({len(result)} rows)")
                        st.dataframe(result)
                    else:
                        st.warning("⚠️ Query returned empty result")
                except Exception as e:
                    st.error(f"❌ Query failed: {e}")
    
    # Jobs Discovery  
    st.markdown("---")
    st.subheader("🔧 Databricks Jobs Discovery")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        if st.button("🔍 Find Databricks Jobs"):
            with st.spinner("Searching for Databricks jobs/workflows..."):
                try:
                    from databricks_connector import get_databricks_jobs, find_pipeline_job
                    
                    # Get all jobs
                    all_jobs = get_databricks_jobs()
                    st.write(f"**Found {len(all_jobs)} total jobs in workspace**")
                    
                    # Show all jobs
                    if all_jobs:
                        st.write("**Available Jobs/Workflows:**")
                        for job in all_jobs:
                            job_name = job.get("settings", {}).get("name", "Unnamed Job")
                            job_id = job.get("job_id", "Unknown")
                            st.code(f"ID: {job_id} | Name: {job_name}")
                    
                    # Try to find pipeline job
                    st.write("**Looking for pipeline job:**")
                    pipeline_job = find_pipeline_job()
                    
                    if pipeline_job:
                        job_name = pipeline_job.get("settings", {}).get("name", "Unknown")
                        job_id = pipeline_job.get("job_id", "Unknown")
                        st.success(f"✅ **Pipeline Job Found**: `{job_name}` (ID: {job_id})")
                        
                        # Show job details
                        settings = pipeline_job.get("settings", {})
                        st.write(f"**Compute**: {settings.get('new_cluster', {}).get('spark_version', 'Serverless')}")
                        st.write(f"**Tasks**: {len(settings.get('tasks', []))}")
                        
                    else:
                        st.error(f"❌ **Pipeline Job**: Not found with keywords 'cholera', 'pipeline', 'workflow'")
                        if all_jobs:
                            st.info("💡 Will use the first available job as fallback")
                            
                except Exception as e:
                    st.error(f"Failed to search jobs: {e}")
    
    with col2:
        st.write("**Expected job types:**")
        st.write("✅ **Asset Bundle Jobs** - Created by `databricks bundle deploy`")
        st.write("✅ **Workflow Jobs** - Multi-task pipelines") 
        st.write("✅ **Serverless Compute** - No cluster management needed")
        
        st.info("💡 Jobs are better than individual notebooks - they use serverless compute and handle dependencies automatically.")

def show_downloads_databricks():
    """Downloads from Databricks"""
    st.subheader("📥 Download Files from Databricks")
    
    # Import download function
    from databricks_connector import download_file_from_unity_catalog, explore_unity_catalog
    
    # Check what files exist
    st.info("Files created by the pipeline are stored in Databricks Unity Catalog volumes")
    
    with st.spinner("Checking available files..."):
        catalog_info = explore_unity_catalog()
    
    prediction_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/predictions', [])
    model_files = catalog_info['volume_files'].get('/Volumes/eha/cholera_prediction/model_output', [])
    
    # Download sections
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**📊 Prediction Files**")
        
        # Future forecast (check for both CSV and Excel files)
        future_files = [f for f in prediction_files if 'future_predictions' in f and (f.endswith('.csv') or f.endswith('.xlsx'))]
        if future_files:
            for file in future_files:
                file_path = f"/Volumes/eha/cholera_prediction/predictions/{file}"
                if st.button(f"📥 {file}", key=f"download_future_{file}"):
                    with st.spinner(f"Downloading {file}..."):
                        try:
                            if file.endswith('.csv'):
                                df = download_file_from_unity_catalog(file_path)
                                if df is not None and not df.empty:
                                    csv = df.to_csv(index=False)
                                    st.download_button(
                                        label=f"💾 Download {file}",
                                        data=csv,
                                        file_name=file,
                                        mime="text/csv"
                                    )
                                    st.success(f"✅ {file} ready for download!")
                                else:
                                    st.error("Failed to load file data")
                            elif file.endswith('.xlsx'):
                                try:
                                    df = download_file_from_unity_catalog(file_path)
                                    if df is not None and not df.empty:
                                        # Convert Excel to CSV for download
                                        csv = df.to_csv(index=False)
                                        csv_filename = file.replace('.xlsx', '.csv')
                                        st.download_button(
                                            label=f"💾 Download as CSV",
                                            data=csv,
                                            file_name=csv_filename,
                                            mime="text/csv"
                                        )
                                        st.success(f"✅ Excel file converted to CSV for download!")
                                        st.info(f"📊 Data preview: {len(df)} rows, {len(df.columns)} columns")
                                        
                                        # Show sample data
                                        with st.expander("📊 Preview Data"):
                                            st.dataframe(df.head(5))
                                    else:
                                        st.error("Failed to load Excel file - file may be empty or corrupted")
                                        st.info(f"💡 Try viewing the file directly in Databricks:")
                                        st.code(file_path)
                                except Exception as e:
                                    st.error(f"Failed to load Excel file: {e}")
                                    st.info(f"💡 Check the console for detailed error messages")
                            else:
                                # For PDF files, provide direct Databricks link
                                st.info("💡 **PDF files**: Download directly from Databricks")
                                databricks_url = f"https://1233387161743825.5.gcp.databricks.com/#files{file_path}"
                                st.markdown(f"[📥 Open {file} in Databricks]({databricks_url})")
                        except Exception as e:
                            st.error(f"Download failed: {e}")
        else:
            st.info("❌ No future prediction files found")
            st.write("Run the pipeline first to generate files")
        
        # Historical predictions
        pred_files = [f for f in prediction_files if 'cholera_predictions' in f and 'future' not in f]
        if pred_files:
            for file in pred_files:
                file_path = f"/Volumes/eha/cholera_prediction/predictions/{file}"
                if st.button(f"📥 {file}", key=f"download_pred_{file}"):
                    with st.spinner(f"Downloading {file}..."):
                        try:
                            if file.endswith('.csv'):
                                df = download_file_from_unity_catalog(file_path)
                                if df is not None and not df.empty:
                                    csv = df.to_csv(index=False)
                                    st.download_button(
                                        label=f"💾 Download {file}",
                                        data=csv,
                                        file_name=file,
                                        mime="text/csv"
                                    )
                                    st.success(f"✅ {file} ready for download!")
                                else:
                                    st.error("Failed to load file data")
                        except Exception as e:
                            st.error(f"Download failed: {e}")
    
    with col2:
        st.write("**🤖 Model Files**")
        
        # Model results
        result_files = [f for f in model_files if 'model_results' in f]
        if result_files:
            for file in result_files:
                file_path = f"/Volumes/eha/cholera_prediction/model_output/{file}"
                if st.button(f"📥 {file}", key=f"download_model_{file}"):
                    with st.spinner(f"Downloading {file}..."):
                        try:
                            df = download_file_from_unity_catalog(file_path)
                            if df is not None and not df.empty:
                                csv = df.to_csv(index=False)
                                st.download_button(
                                    label=f"💾 Download {file}",
                                    data=csv,
                                    file_name=file,
                                    mime="text/csv"
                                )
                                st.success(f"✅ {file} ready for download!")
                            else:
                                st.error("Failed to load file data")
                        except Exception as e:
                            st.error(f"Download failed: {e}")
        else:
            st.info("❌ No model result files found")
            st.write("Run the pipeline first to generate files")
    
    # Main dataset download
    st.markdown("---")
    st.write("**📋 Main Dataset**")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.write("**Complete Cholera Dataset** from Unity Catalog table")
        st.write("Table: `eha.cholera_prediction.cholera_merged_data`")
    with col2:
        if st.button("📥 Download Dataset", key="download_main"):
            with st.spinner("Querying Unity Catalog table..."):
                try:
                    df = get_latest_predictions()
                    if not df.empty:
                        csv = df.to_csv(index=False)
                        st.download_button(
                            label="💾 Download Complete Dataset",
                            data=csv,
                            file_name="cholera_merged_dataset.csv",
                            mime="text/csv"
                        )
                        st.success(f"✅ Dataset ready! ({len(df)} records)")
                    else:
                        st.error("No data found in main table")
                except Exception as e:
                    st.error(f"Download failed: {e}")
    
    # Instructions
    st.markdown("---")
    st.info("""
    **📝 Download Instructions:**
    1. Click the download button for the file you want
    2. Wait for processing (may take a few seconds)
    3. Click the final download button when it appears
    4. Files are downloaded as CSV format from Unity Catalog
    
    **⚠️ Note**: Excel files require the pipeline to generate CSV copies for download
    """)

def show_about_page():
    """About page"""
    st.header("ℹ️ About the Cholera Prediction System (Databricks)")
    
    st.markdown("""
    ## Overview
    
    This system uses machine learning on **Databricks** to predict cholera outbreaks in Nigeria
    by integrating:
    
    - **Epidemiological Data**: Cholera case records
    - **Environmental Data**: Weather, climate, vegetation from Google Earth Engine
    - **Socioeconomic Data**: Wealth index and population
    
    ## Databricks Infrastructure
    
    - **Workspace**: https://1233387161743825.5.gcp.databricks.com
    - **Compute**: epidemia (n2-highmem-4, 32GB RAM, 4 cores)
    - **Runtime**: 13.3 LTS ML (Apache Spark 3.4.1)
    - **Storage**: Unity Catalog (eha.cholera_prediction)
    - **Scaling**: 2-5 workers with autoscaling
    
    ## System Capabilities
    
    ✅ Real-time predictions from Databricks SQL Warehouse  
    ✅ 12-week future forecasts  
    ✅ Interactive maps and charts  
    ✅ Unity Catalog data management  
    ✅ Scalable ML pipeline execution  
    
    ## How to Use
    
    1. **Upload Data**: Add new cholera case records to Unity Catalog
    2. **Run Pipeline**: Execute notebooks on Databricks compute cluster  
    3. **View Results**: Real-time dashboards from SQL Warehouse
    4. **Download**: Reports and predictions from Unity Catalog volumes
    
    ## Contact
    
    **eHealth Africa - Disease Modelling Unit**  
    Databricks Integration Version (2025)
    
    ---
    
    ### Data Sources
    
    - Google Earth Engine (Environmental data)
    - Unity Catalog (Data storage and management)
    - Databricks ML Runtime (Model training and inference)
    - SQL Warehouse (Real-time data access)
    """)

if __name__ == "__main__":
    main()
