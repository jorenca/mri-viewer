# ------------------------------
# Build portable Python project (PowerShell)
# ------------------------------

# Stop on errors
$ErrorActionPreference = "Stop"

# Step 1: Define paths
$PROJECT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$BUILD_OUT_DIR = Join-Path $PROJECT_DIR "mri-3d-viewer-portable"
$VENV_DIR = Join-Path $BUILD_OUT_DIR "bundled-venv"

Write-Host "Building into $BUILD_OUT_DIR"

# Step 2: Create build folder
if (-Not (Test-Path $BUILD_OUT_DIR)) {
    New-Item -ItemType Directory -Path $BUILD_OUT_DIR | Out-Null
}

# Step 3: Create a virtual environment using copies
Write-Host "Creating virtual environment at $VENV_DIR..."
python -m venv $VENV_DIR --copies

# Step 4: Define Python executable
$PythonExe = Join-Path $VENV_DIR "Scripts\python.exe"

# Step 5: Activate the venv for the current session
# In PowerShell, you don't strictly need to "activate"; just use the python.exe path
Write-Host "Python executable: $PythonExe"

# Step 6: Export dependencies from Poetry to requirements.txt (plugin required)
$RequirementsFile = Join-Path $BUILD_OUT_DIR "requirements.txt"
Write-Host "Exporting dependencies from Poetry to $RequirementsFile..."
poetry export --without=dev -f requirements.txt --without-hashes --output $RequirementsFile

# Step 8: Install the current project in copy mode
Write-Host "Installing current project in copy mode..."
& $PythonExe -m pip install $PROJECT_DIR

# Step 9: Copy static files
$STATIC_DIR = Join-Path $PROJECT_DIR "static"
if (Test-Path $STATIC_DIR) {
    Write-Host "Copying static files..."
    Copy-Item -Path (Join-Path $STATIC_DIR "*") -Destination $BUILD_OUT_DIR -Recurse -Force
}

Write-Host "Build complete! Portable folder ready at $BUILD_OUT_DIR"