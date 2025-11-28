@echo off
REM Batch script to run both automation scripts and create Excel files
REM 1. Flag missing values from TVAK, TVLK, TVLP files
REM 2. Run operation rules automation

setlocal enabledelayedexpansion

echo ==========================================
echo SAP Automation Tool - Combined Execution
echo ==========================================
echo.

REM Get the script directory
cd /d "%~dp0"

REM Step 1: Run missing values flagging
echo [STEP 1/2] Flagging rows with missing values...
echo Processing: TVAK, TVLK, TVLP files
echo.

python flag_missing_values.py
if errorlevel 1 (
    echo ERROR: Missing values flagging failed!
    exit /b 1
)

echo.
echo [SUCCESS] Step 1 completed!
echo.

REM Step 2: Run operation rules automation
echo [STEP 2/2] Running operation rules automation...
echo.

python -m src.automation.tools.run_operation_rules ^
    --excel "Copy of User_Access_Review_SAP.xlsx" ^
    --table "USR02=./USR02.xlsx" ^
    --table "AGR_USERS=./AGR_USERS.xlsx" ^
    --table "AGR_1251=./AGR_1251.xlsx" ^
    --table "AGR_DEFINE=./AGR_DEFINE.xlsx" ^
    --table "AGR_1252=./AGR_1252.xlsx" ^
    --table "STAD=./STAD.xlsx" ^
    --output-dir "./flagged_results"

if errorlevel 1 (
    echo ERROR: Operation rules automation failed!
    exit /b 1
)

echo.
echo [SUCCESS] Step 2 completed!
echo.
echo ==========================================
echo [COMPLETE] All automation tasks completed!
echo ==========================================
echo.
echo Output files are in: flagged_results\

