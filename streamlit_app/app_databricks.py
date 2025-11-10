"""
Enhanced Streamlit App with Databricks Integration
Real-time cholera predictions from Databricks SQL Warehouse
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import numpy as np

# Import Databricks connector
try:
    from databricks_connector import (
        get_latest_predictions,
        get_future_forecast,
        get_model_performance,
        get_historical_predictions,
        check_databricks_connection,
        get_data_summary
    )
    DATABRICKS_AVAILABLE = True
except ImportError as e:
    st.error(f"Databricks connector not available: {e}")
    DATABRICKS_AVAILABLE = False

st.set_page_config(
    page_title="Cholera Prediction System - Databricks",
    page_icon="🦠",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .status-success {
        color: #28a745;
    }
    .status-error {
        color: #dc3545;
    }
</style>
""", unsafe_allow_html=True)

# Header
col1, col2 = st.columns([1, 4])
with col1:
    try:
        st.image("eHA-logo.png", width=150)
    except:
        st.markdown("**eHealth Africa**")
with col2:
    st.markdown('<h1 class="main-header">🦠 Cholera Prediction System</h1>', unsafe_allow_html=True)
    st.markdown("**Powered by Databricks Unity Catalog** | Real-time predictions and analytics")

# Check Databricks connection
connection_status = False
if DATABRICKS_AVAILABLE:
    with st.spinner("Connecting to Databricks..."):
        connection_status = check_databricks_connection()
    
    if connection_status:
        st.success("✅ Connected to Databricks SQL Warehouse")
    else:
        st.error("❌ Cannot connect to Databricks. Please check credentials.")
        st.info("💡 The app will work with local data if available.")
else:
    st.warning("⚠️ Databricks integration not available. Running in local mode.")

# Sidebar Navigation
with st.sidebar:
    st.title("🧭 Navigation")
    
    if connection_status:
        st.success("🔗 Databricks Connected")
    else:
        st.error("🔌 Offline Mode")
    
    page = st.radio("Select Page:", [
        "📊 Real-time Dashboard",
        "🔮 Future Forecast",
        "📈 Model Performance",
        "🗺️ Geographic Analysis",
        "📋 Data Summary",
        "⚙️ System Status"
    ])
    
    # Refresh button
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()

# Main content based on selected page
if page == "📊 Real-time Dashboard":
    st.header("Real-time Cholera Predictions Dashboard")
    
    if connection_status:
        try:
            with st.spinner("Loading data from Databricks Unity Catalog..."):
                df = get_latest_predictions()
            
            if df.empty:
                st.warning("No prediction data available in Unity Catalog.")
            else:
                # Key metrics
                col1, col2, col3, col4 = st.columns(4)
                
                total_cases = int(df['case_count'].sum())
                unique_lgas = df['lga_name'].nunique()
                latest_year = df['year'].max()
                latest_week = df[df['year'] == latest_year]['epi_week'].max()
                high_risk_weeks = (df['case_count'] > 10).sum()
                
                with col1:
                    st.metric("Total Cases", total_cases)
                with col2:
                    st.metric("LGAs Monitored", unique_lgas)
                with col3:
                    st.metric("Latest Period", f"{latest_year}-W{latest_week}")
                with col4:
                    st.metric("High Risk Weeks", high_risk_weeks)
                
                # Time series analysis
                st.subheader("📈 Weekly Case Trends")
                
                # Create weekly aggregation
                df['period'] = df['year'].astype(str) + '-W' + df['epi_week'].astype(str)
                weekly_cases = df.groupby(['year', 'epi_week', 'period'])['case_count'].sum().reset_index()
                
                fig_time = px.line(weekly_cases, x='period', y='case_count',
                                  title="Weekly Cholera Cases Over Time",
                                  labels={'case_count': 'Total Cases', 'period': 'Week Period'})
                fig_time.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig_time, use_container_width=True)
                
                # LGA Analysis
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("🏘️ Cases by LGA")
                    lga_totals = df.groupby('lga_name')['case_count'].sum().sort_values(ascending=False).head(10)
                    fig_lga = px.bar(x=lga_totals.index, y=lga_totals.values,
                                    title="Top 10 LGAs by Total Cases",
                                    labels={'x': 'LGA', 'y': 'Total Cases'})
                    fig_lga.update_layout(xaxis_tickangle=-45)
                    st.plotly_chart(fig_lga, use_container_width=True)
                
                with col2:
                    st.subheader("📊 Risk Distribution")
                    risk_counts = pd.cut(df['case_count'], bins=[0, 1, 5, 10, float('inf')], 
                                        labels=['No Cases', 'Low (1-5)', 'Medium (6-10)', 'High (>10)']).value_counts()
                    fig_risk = px.pie(values=risk_counts.values, names=risk_counts.index,
                                     title="Risk Level Distribution")
                    st.plotly_chart(fig_risk, use_container_width=True)
                
                # Recent data table
                st.subheader("📋 Recent Data")
                recent_data = df.nlargest(10, ['year', 'epi_week'])[['lga_name', 'year', 'epi_week', 'case_count']]
                st.dataframe(recent_data, use_container_width=True)
        
        except Exception as e:
            st.error(f"Error loading dashboard data: {e}")
    else:
        st.info("Connect to Databricks to see real-time predictions.")

elif page == "🔮 Future Forecast":
    st.header("12-Week Future Forecast")
    
    if connection_status:
        try:
            with st.spinner("Loading forecast from Databricks..."):
                forecast_df = get_future_forecast()
            
            if forecast_df.empty:
                st.warning("No forecast data available.")
            else:
                # Summary metrics
                total_predicted = forecast_df['predicted_cases'].sum()
                high_risk_areas = len(forecast_df[forecast_df['risk_category'] == 'High Risk'])
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Predicted Cases", f"{total_predicted:.0f}")
                with col2:
                    st.metric("High Risk Areas", high_risk_areas)
                with col3:
                    avg_risk = forecast_df['predicted_cases'].mean()
                    st.metric("Average Risk Level", f"{avg_risk:.1f}")
                
                # Forecast by LGA
                st.subheader("🎯 Predictions by LGA")
                lga_forecast = forecast_df.groupby('lga_name')['predicted_cases'].sum().sort_values(ascending=False)
                
                fig_forecast = px.bar(x=lga_forecast.index, y=lga_forecast.values,
                                     title="12-Week Forecast by LGA",
                                     labels={'x': 'LGA', 'y': 'Predicted Cases'})
                fig_forecast.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig_forecast, use_container_width=True)
                
                # Risk category breakdown
                if 'risk_category' in forecast_df.columns:
                    st.subheader("⚠️ Risk Category Analysis")
                    risk_summary = forecast_df.groupby(['lga_name', 'risk_category'])['predicted_cases'].sum().reset_index()
                    
                    fig_risk = px.bar(risk_summary, x='lga_name', y='predicted_cases', 
                                     color='risk_category', title="Forecast by LGA and Risk Level")
                    fig_risk.update_layout(xaxis_tickangle=-45)
                    st.plotly_chart(fig_risk, use_container_width=True)
                
                # Detailed forecast table
                st.subheader("📊 Detailed Forecast")
                st.dataframe(forecast_df, use_container_width=True)
        
        except Exception as e:
            st.error(f"Error loading forecast data: {e}")
    else:
        st.info("Connect to Databricks to see future forecasts.")

elif page == "📈 Model Performance":
    st.header("Model Performance Metrics")
    
    if connection_status:
        try:
            with st.spinner("Loading model performance from Databricks..."):
                performance_df = get_model_performance()
            
            if performance_df.empty:
                st.warning("No model performance data available.")
            else:
                # Best model highlight
                best_idx = performance_df['Test R²'].idxmax()
                best_model = performance_df.iloc[best_idx]
                
                st.success(f"🏆 **Best Model:** {best_model['Model']} with R² = {best_model['Test R²']:.4f}")
                
                # Performance metrics table
                st.subheader("📊 All Model Results")
                st.dataframe(performance_df, use_container_width=True)
                
                # Performance comparison chart
                if len(performance_df) > 1:
                    st.subheader("📈 Model Comparison")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        fig_r2 = px.bar(performance_df, x='Model', y='Test R²',
                                       title="R² Score Comparison")
                        fig_r2.update_layout(xaxis_tickangle=-45)
                        st.plotly_chart(fig_r2, use_container_width=True)
                    
                    with col2:
                        fig_rmse = px.bar(performance_df, x='Model', y='RMSE',
                                         title="RMSE Comparison")
                        fig_rmse.update_layout(xaxis_tickangle=-45)
                        st.plotly_chart(fig_rmse, use_container_width=True)
        
        except Exception as e:
            st.error(f"Error loading model performance: {e}")
    else:
        st.info("Connect to Databricks to see model performance metrics.")

elif page == "🗺️ Geographic Analysis":
    st.header("Geographic Distribution Analysis")
    st.info("🚧 Interactive maps coming soon! This will show choropleth maps of case distribution.")
    
    if connection_status:
        try:
            with st.spinner("Loading geographic data..."):
                df = get_latest_predictions()
            
            if not df.empty:
                # Geographic summary table
                st.subheader("📍 Cases by Geographic Area")
                geo_summary = df.groupby('lga_name').agg({
                    'case_count': 'sum',
                    'year': 'count'
                }).rename(columns={'year': 'data_points'}).sort_values('case_count', ascending=False)
                
                st.dataframe(geo_summary, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading geographic data: {e}")

elif page == "📋 Data Summary":
    st.header("Data Summary and Statistics")
    
    if connection_status:
        try:
            with st.spinner("Loading data summary..."):
                summary_df = get_data_summary()
            
            if not summary_df.empty:
                summary = summary_df.iloc[0]
                
                # Overview metrics
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Records", f"{summary['total_records']:,}")
                with col2:
                    st.metric("Unique LGAs", summary['unique_lgas'])
                with col3:
                    st.metric("Total Cases", f"{summary['total_cases']:,}")
                
                # Time period
                st.info(f"📅 **Data Period:** {summary['min_year']} - {summary['max_year']}")
                
                # Detailed data exploration
                full_data = get_latest_predictions()
                if not full_data.empty:
                    st.subheader("📊 Data Distribution")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Cases by Year:**")
                        yearly_cases = full_data.groupby('year')['case_count'].sum()
                        st.bar_chart(yearly_cases)
                    
                    with col2:
                        st.write("**LGA Coverage:**")
                        lga_coverage = full_data.groupby('lga_name').size().sort_values(ascending=False).head(10)
                        st.bar_chart(lga_coverage)
        
        except Exception as e:
            st.error(f"Error loading data summary: {e}")

elif page == "⚙️ System Status":
    st.header("System Status and Diagnostics")
    
    # Connection status
    st.subheader("🔗 Connection Status")
    if DATABRICKS_AVAILABLE:
        if connection_status:
            st.success("✅ Databricks SQL Warehouse: Connected")
        else:
            st.error("❌ Databricks SQL Warehouse: Connection Failed")
    else:
        st.warning("⚠️ Databricks connector not installed")
    
    # System info
    st.subheader("💻 System Information")
    st.info(f"**Streamlit Version:** {st.__version__}")
    st.info(f"**Python Version:** {st.runtime.runtime.python_version}")
    st.info(f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test queries
    if connection_status:
        st.subheader("🧪 Test Queries")
        
        if st.button("Test Unity Catalog Connection"):
            try:
                test_df = get_latest_predictions()
                if test_df.empty:
                    st.warning("Connection successful but no data returned")
                else:
                    st.success(f"✅ Successfully retrieved {len(test_df)} records")
                    st.dataframe(test_df.head(), use_container_width=True)
            except Exception as e:
                st.error(f"Test failed: {e}")

# Footer
st.markdown("---")
st.markdown("**eHealth Africa - Disease Modelling Unit** | Powered by Databricks Unity Catalog")
st.markdown("*Real-time cholera prediction and surveillance system*")
