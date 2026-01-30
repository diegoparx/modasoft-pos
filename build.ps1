# Script de Compilación Automatizada para ModaSoft POS
# Ejecutar: .\build.ps1

Write-Host "=== Compilando ModaSoft POS ===" -ForegroundColor Cyan

# 1. Limpiar builds anteriores
Write-Host "`n[1/4] Limpiando builds anteriores..." -ForegroundColor Yellow
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "Output") { Remove-Item -Recurse -Force "Output" }

# 2. Compilar con PyInstaller
Write-Host "`n[2/4] Compilando con PyInstaller..." -ForegroundColor Yellow
pyinstaller --onedir --windowed --name ModaSoftPOS --icon=icono.ico main.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "`n❌ Error al compilar con PyInstaller" -ForegroundColor Red
    exit 1
}

# 3. Copiar base de datos de ejemplo (si no existe)
Write-Host "`n[3/4] Copiando archivo de base de datos..." -ForegroundColor Yellow
if (Test-Path "tienda_ropa.db") {
    Copy-Item "tienda_ropa.db" "dist\ModaSoftPOS\" -Force
} else {
    Write-Host "⚠️  Advertencia: No se encontró tienda_ropa.db" -ForegroundColor Yellow
}

# 4. Crear instalador con Inno Setup
Write-Host "`n[4/4] Creando instalador con Inno Setup..." -ForegroundColor Yellow

# Ruta de Inno Setup (ajustar si es necesario)
$InnoSetupPath = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

if (Test-Path $InnoSetupPath) {
    & $InnoSetupPath "setup.iss"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n✅ Compilación completada exitosamente!" -ForegroundColor Green
        Write-Host "`nInstalador generado en: Output\ModaSoftPOS_Setup_v1.0.0.exe" -ForegroundColor Cyan
    } else {
        Write-Host "`n❌ Error al crear instalador con Inno Setup" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "`n⚠️  Inno Setup no encontrado en: $InnoSetupPath" -ForegroundColor Red
    Write-Host "Descárgalo desde: https://jrsoftware.org/isdl.php" -ForegroundColor Yellow
    exit 1
}

Write-Host "`n=== Proceso Terminado ===" -ForegroundColor Cyan
