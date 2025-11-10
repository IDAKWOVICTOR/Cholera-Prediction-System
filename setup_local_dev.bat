@echo off
echo 🔧 SETTING UP LOCAL DEVELOPMENT
echo ================================

echo.
echo 💡 OPTION 1: Environment Variable (Recommended for local dev)
echo.
echo Run this command in your terminal:
echo.
echo     set DATABRICKS_TOKEN=your_databricks_token_here
echo.
echo Then run Streamlit:
echo     cd streamlit_app
echo     streamlit run app_databricks_local.py
echo.

echo.
echo 💡 OPTION 2: Create secrets.toml file
echo.
echo Create file: streamlit_app\.streamlit\secrets.toml
echo.
echo With content:
echo [databricks]
echo access_token = "your_databricks_token_here"
echo.

echo.
echo 🔑 TO GET YOUR DATABRICKS TOKEN:
echo.
echo 1. Login to: https://1233387161743825.5.gcp.databricks.com/
echo 2. Click your profile ^(top right^) → User Settings
echo 3. Go to "Developer" → Access tokens
echo 4. Generate new token
echo 5. Copy and use in setup above
echo.

echo.
echo ☁️ FOR STREAMLIT CLOUD:
echo.
echo 1. Deploy from: https://share.streamlit.io/
echo 2. Repository: VictorIdakwo/Cholera-Prediction-System
echo 3. Main file: streamlit_app/app_databricks_local.py
echo 4. Add secrets in app settings
echo.

pause
