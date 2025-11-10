@echo off
REM Executive AI Assistant HUD - Setup Script
REM Windows Installation and Configuration

echo ==========================================
echo Executive AI Assistant HUD - Setup
echo ==========================================
echo.

REM Check for Node.js
where node >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Node.js is not installed.
    echo Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)

echo ✅ Node.js detected
node -v
echo.

REM Check for npm
where npm >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ npm is not installed.
    pause
    exit /b 1
)

echo ✅ npm detected
npm -v
echo.

REM Navigate to electron-hud directory
cd /d "%~dp0electron-hud"
echo 📂 Working directory: %CD%
echo.

REM Install dependencies
echo 📦 Installing dependencies...
call npm install

if %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)

echo ✅ Dependencies installed
echo.

REM Check for .env file
if exist .env (
    echo ✅ Found existing .env file
    set /p UPDATE_CREDS="Do you want to update your credentials? (y/N): "
    if /i not "%UPDATE_CREDS%"=="y" (
        echo Skipping credentials setup
        goto :skip_creds
    )
)

echo.
echo 🔑 OAuth Credentials Setup
echo ==========================================
echo.
echo You'll need Google OAuth credentials to use Gmail and Calendar features.
echo If you already have credentials, enter them now.
echo Otherwise, see API_SETUP.md for instructions on obtaining them.
echo.

REM Prompt for Google OAuth credentials
set /p GOOGLE_CLIENT_ID="Enter Google Client ID (or press Enter to skip): "
set /p GOOGLE_CLIENT_SECRET="Enter Google Client Secret (or press Enter to skip): "

REM Optional: HubSpot credentials
echo.
set /p HAS_HUBSPOT="Do you have HubSpot API credentials? (y/N): "
if /i "%HAS_HUBSPOT%"=="y" (
    set /p HUBSPOT_API_KEY="Enter HubSpot API Key: "
    set /p HUBSPOT_PORTAL_ID="Enter HubSpot Portal ID: "
)

REM Optional: Salesforce credentials
echo.
set /p HAS_SALESFORCE="Do you have Salesforce credentials? (y/N): "
if /i "%HAS_SALESFORCE%"=="y" (
    set /p SALESFORCE_INSTANCE_URL="Enter Salesforce Instance URL (e.g., https://your-instance.salesforce.com): "
    set /p SALESFORCE_ACCESS_TOKEN="Enter Salesforce Access Token: "
    set /p SALESFORCE_CLIENT_ID="Enter Salesforce Client ID: "
    set /p SALESFORCE_CLIENT_SECRET="Enter Salesforce Client Secret: "
)

REM Create .env file
echo.
echo 📝 Creating .env file...
(
    echo # Google OAuth (Required for Gmail and Calendar^)
    echo GOOGLE_CLIENT_ID=%GOOGLE_CLIENT_ID%
    echo GOOGLE_CLIENT_SECRET=%GOOGLE_CLIENT_SECRET%
    echo.
    echo # HubSpot (Optional^)
    echo HUBSPOT_API_KEY=%HUBSPOT_API_KEY%
    echo HUBSPOT_PORTAL_ID=%HUBSPOT_PORTAL_ID%
    echo.
    echo # Salesforce (Optional^)
    echo SALESFORCE_INSTANCE_URL=%SALESFORCE_INSTANCE_URL%
    echo SALESFORCE_ACCESS_TOKEN=%SALESFORCE_ACCESS_TOKEN%
    echo SALESFORCE_CLIENT_ID=%SALESFORCE_CLIENT_ID%
    echo SALESFORCE_CLIENT_SECRET=%SALESFORCE_CLIENT_SECRET%
    echo.
    echo # Application Settings
    echo NODE_ENV=production
) > .env

echo ✅ .env file created

:skip_creds

echo.
echo 🔨 Building application...
call npm run build

if %ERRORLEVEL% NEQ 0 (
    echo ❌ Build failed
    pause
    exit /b 1
)

echo ✅ Build complete
echo.

echo ==========================================
echo ✅ Setup Complete!
echo ==========================================
echo.
echo To start the application:
echo   npm start
echo.
echo To build distributable packages:
echo   npm run build:win    (Windows .exe installer)
echo.
echo For more information, see:
echo   - API_SETUP.md for API credentials
echo   - DEPLOYMENT.md for distribution guide
echo.

REM Ask if user wants to start the app now
set /p START_NOW="Start the application now? (Y/n): "
if /i not "%START_NOW%"=="n" (
    echo.
    echo 🚀 Starting Executive AI Assistant HUD...
    call npm start
)

pause
