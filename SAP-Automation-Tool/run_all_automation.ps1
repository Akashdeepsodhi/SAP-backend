# PowerShell script to run both automation scripts and create Excel files
# 1. Flag missing values from TVAK, TVLK, TVLP files
# 2. Run operation rules automation

param(
    [string]$OperationExcel = "Copy of User_Access_Review_SAP.xlsx",
    [string]$OutputDir = "./flagged_results",
    [switch]$ShowEmpty,
    [switch]$NoExcel
)

$ErrorActionPreference = "Stop"

# Get the script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "SAP Automation Tool - Combined Execution" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Run missing values flagging
Write-Host "[STEP 1/2] Flagging rows with missing values..." -ForegroundColor Yellow
Write-Host "Processing: TVAK, TVLK, TVLP files" -ForegroundColor Gray
Write-Host ""

try {
    python flag_missing_values.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Missing values flagging failed!" -ForegroundColor Red
        exit 1
    }
    Write-Host ""
    Write-Host "[SUCCESS] Step 1 completed!" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "ERROR: Failed to run missing values flagging: $_" -ForegroundColor Red
    exit 1
}

# Step 2: Run operation rules automation
Write-Host "[STEP 2/2] Running operation rules automation..." -ForegroundColor Yellow
Write-Host "Operation Excel: $OperationExcel" -ForegroundColor Gray
Write-Host "Output Directory: $OutputDir" -ForegroundColor Gray
Write-Host ""

# Build the command arguments
$cmdArgs = @(
    "-m", "src.automation.tools.run_operation_rules",
    "--excel", $OperationExcel,
    "--table", "USR02=./USR02.xlsx",
    "--table", "AGR_USERS=./AGR_USERS.xlsx",
    "--table", "AGR_1251=./AGR_1251.xlsx",
    "--table", "AGR_DEFINE=./AGR_DEFINE.xlsx",
    "--table", "AGR_1252=./AGR_1252.xlsx",
    "--table", "STAD=./STAD.xlsx",
    "--output-dir", $OutputDir
)

if ($ShowEmpty) {
    $cmdArgs += "--show-empty"
}

if ($NoExcel) {
    $cmdArgs += "--no-excel"
}

try {
    python $cmdArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Operation rules automation failed!" -ForegroundColor Red
        exit 1
    }
    Write-Host ""
    Write-Host "[SUCCESS] Step 2 completed!" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Failed to run operation rules: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "[COMPLETE] All automation tasks completed!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Output files are in: $OutputDir" -ForegroundColor Yellow

