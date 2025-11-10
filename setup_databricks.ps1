# Databricks Setup Script for Cholera Prediction System
# This script helps set up the Databricks Asset Bundle deployment

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  Databricks Asset Bundle Setup - Cholera Prediction System" -ForegroundColor Cyan
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host ""

# Function to check if a command exists
function Test-Command {
    param($Command)
    $null -ne (Get-Command $Command -ErrorAction SilentlyContinue)
}

# Step 1: Check Prerequisites
Write-Host "Step 1: Checking Prerequisites..." -ForegroundColor Yellow
Write-Host ""

# Check Python
if (Test-Command python) {
    $pythonVersion = python --version
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "❌ Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    exit 1
}

# Check pip
if (Test-Command pip) {
    Write-Host "✅ pip found" -ForegroundColor Green
} else {
    Write-Host "❌ pip not found. Please install pip." -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 2: Install Databricks CLI
Write-Host "Step 2: Installing Databricks CLI..." -ForegroundColor Yellow
Write-Host ""

try {
    pip install databricks-cli --upgrade
    Write-Host "✅ Databricks CLI installed successfully" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to install Databricks CLI: $_" -ForegroundColor Red
    exit 1
}

# Verify installation
if (Test-Command databricks) {
    $dbVersion = databricks --version
    Write-Host "✅ Databricks CLI version: $dbVersion" -ForegroundColor Green
} else {
    Write-Host "⚠️  Databricks CLI installed but not in PATH. You may need to restart your terminal." -ForegroundColor Yellow
}

Write-Host ""

# Step 3: Configure Authentication
Write-Host "Step 3: Configure Databricks Authentication" -ForegroundColor Yellow
Write-Host ""
Write-Host "You need to configure authentication to your Databricks workspace." -ForegroundColor White
Write-Host ""
Write-Host "Choose authentication method:" -ForegroundColor White
Write-Host "  1. Personal Access Token (Recommended for development)" -ForegroundColor White
Write-Host "  2. OAuth (Alternative method)" -ForegroundColor White
Write-Host "  3. Skip (I'll configure later)" -ForegroundColor White
Write-Host ""

$authChoice = Read-Host "Enter your choice (1, 2, or 3)"

switch ($authChoice) {
    "1" {
        Write-Host ""
        Write-Host "Personal Access Token Configuration:" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "1. Go to your Databricks workspace" -ForegroundColor White
        Write-Host "2. Click on your user profile (top right)" -ForegroundColor White
        Write-Host "3. Go to User Settings → Developer → Access Tokens" -ForegroundColor White
        Write-Host "4. Click 'Generate New Token'" -ForegroundColor White
        Write-Host "5. Copy the token (you won't see it again!)" -ForegroundColor White
        Write-Host ""
        
        $workspaceUrl = Read-Host "Enter your Databricks workspace URL (e.g., https://adb-123456.azuredatabricks.net)"
        $token = Read-Host "Enter your Personal Access Token" -AsSecureString
        
        # Convert SecureString to plain text for configuration
        $BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($token)
        $tokenPlain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
        
        # Configure Databricks CLI
        $env:DATABRICKS_HOST = $workspaceUrl
        $env:DATABRICKS_TOKEN = $tokenPlain
        
        # Create config file
        $configDir = "$env:USERPROFILE\.databrickscfg"
        @"
[DEFAULT]
host = $workspaceUrl
token = $tokenPlain
"@ | Out-File -FilePath $configDir -Encoding UTF8
        
        Write-Host "✅ Databricks CLI configured successfully" -ForegroundColor Green
        
        # Test connection
        Write-Host ""
        Write-Host "Testing connection..." -ForegroundColor Yellow
        try {
            databricks workspace ls /
            Write-Host "✅ Successfully connected to Databricks!" -ForegroundColor Green
        } catch {
            Write-Host "❌ Connection test failed. Please check your credentials." -ForegroundColor Red
        }
    }
    "2" {
        Write-Host ""
        Write-Host "OAuth Configuration:" -ForegroundColor Cyan
        Write-Host ""
        $workspaceUrl = Read-Host "Enter your Databricks workspace URL"
        
        try {
            databricks auth login --host $workspaceUrl
            Write-Host "✅ OAuth authentication configured" -ForegroundColor Green
        } catch {
            Write-Host "❌ OAuth configuration failed: $_" -ForegroundColor Red
        }
    }
    "3" {
        Write-Host "⏭️  Skipping authentication configuration" -ForegroundColor Yellow
        Write-Host "   You can configure later using: databricks configure --token" -ForegroundColor White
    }
    default {
        Write-Host "⚠️  Invalid choice. Skipping authentication." -ForegroundColor Yellow
    }
}

Write-Host ""

# Step 4: Update Configuration Files
Write-Host "Step 4: Update Configuration Files" -ForegroundColor Yellow
Write-Host ""
Write-Host "You need to update databricks.yml with your workspace details." -ForegroundColor White
Write-Host ""

$updateConfig = Read-Host "Do you want to update databricks.yml now? (y/n)"

if ($updateConfig -eq "y" -or $updateConfig -eq "Y") {
    Write-Host ""
    $workspaceId = Read-Host "Enter your Databricks workspace ID (from URL, e.g., adb-1234567890123456)"
    $catalogName = Read-Host "Enter Unity Catalog name (default: ehealth_africa, press Enter to use default)"
    $schemaName = Read-Host "Enter schema name (default: cholera_prediction, press Enter to use default)"
    
    if ([string]::IsNullOrWhiteSpace($catalogName)) { $catalogName = "ehealth_africa" }
    if ([string]::IsNullOrWhiteSpace($schemaName)) { $schemaName = "cholera_prediction" }
    
    # Update databricks.yml
    $databricksYml = Get-Content "databricks.yml" -Raw
    $databricksYml = $databricksYml -replace '<workspace-id>', $workspaceId
    $databricksYml = $databricksYml -replace 'default: ehealth_africa', "default: $catalogName"
    $databricksYml = $databricksYml -replace 'default: cholera_prediction', "default: $schemaName"
    $databricksYml | Set-Content "databricks.yml" -Encoding UTF8
    
    Write-Host "✅ Configuration files updated" -ForegroundColor Green
} else {
    Write-Host "⏭️  Skipping configuration update" -ForegroundColor Yellow
    Write-Host "   Please manually edit databricks.yml before deployment" -ForegroundColor White
}

Write-Host ""

# Step 5: Validate Bundle
Write-Host "Step 5: Validate Bundle" -ForegroundColor Yellow
Write-Host ""

$validate = Read-Host "Do you want to validate the bundle configuration? (y/n)"

if ($validate -eq "y" -or $validate -eq "Y") {
    Write-Host ""
    Write-Host "Validating bundle..." -ForegroundColor Cyan
    
    try {
        databricks bundle validate -t dev
        Write-Host "✅ Bundle validation successful!" -ForegroundColor Green
    } catch {
        Write-Host "❌ Bundle validation failed: $_" -ForegroundColor Red
        Write-Host "   Please review the errors and update your configuration." -ForegroundColor White
    }
}

Write-Host ""

# Step 6: Summary
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  Setup Summary" -ForegroundColor Cyan
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "✅ Prerequisites checked" -ForegroundColor Green
Write-Host "✅ Databricks CLI installed" -ForegroundColor Green

if ($authChoice -eq "3") {
    Write-Host "⚠️  Authentication not configured" -ForegroundColor Yellow
} else {
    Write-Host "✅ Authentication configured" -ForegroundColor Green
}

Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Review and update databricks.yml with your workspace details" -ForegroundColor White
Write-Host "2. Set up Unity Catalog and schema in your Databricks workspace" -ForegroundColor White
Write-Host "3. Configure Google Earth Engine secrets:" -ForegroundColor White
Write-Host "   databricks secrets create-scope gee" -ForegroundColor Gray
Write-Host "   databricks secrets put-secret gee service_account_email" -ForegroundColor Gray
Write-Host "   databricks secrets put-secret gee service_account_key" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Upload your data to Databricks volumes:" -ForegroundColor White
Write-Host "   - LGA shapefiles" -ForegroundColor Gray
Write-Host "   - RWI and population rasters" -ForegroundColor Gray
Write-Host "   - Epidemiological data" -ForegroundColor Gray
Write-Host ""
Write-Host "5. Deploy the bundle to development:" -ForegroundColor White
Write-Host "   databricks bundle deploy -t dev" -ForegroundColor Gray
Write-Host ""
Write-Host "6. Run the pipeline:" -ForegroundColor White
Write-Host "   - Via UI: Workflows → Cholera_Prediction_Pipeline_dev → Run Now" -ForegroundColor Gray
Write-Host "   - Via CLI: databricks jobs run-now --job-id <JOB_ID>" -ForegroundColor Gray
Write-Host ""
Write-Host "For detailed instructions, see DATABRICKS_DEPLOYMENT_GUIDE.md" -ForegroundColor Cyan
Write-Host ""
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host ""
