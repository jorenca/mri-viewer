poetry install

poetry run pyinstaller `
--onedir `
--noconsole `
--icon resources/app.ico `
--noconfirm `
--distpath . `
--collect-all rfc3987_syntax `
--collect-all napari `
--collect-all vispy `
--collect-all npe2 `
--name mri-3d-viewer-portable `
--add-data="resources/runtime:resources/runtime" `
main.py

$PROJECT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$BUILD_OUT_DIR = Join-Path $PROJECT_DIR "mri-3d-viewer-portable"
$VERSION_FILE = Join-Path $BUILD_OUT_DIR "version.txt"

poetry run poetry version --short | Out-File -Encoding UTF8 $VERSION_FILE
