param(
    [ValidateSet("activar", "desactivar", "estado")]
    [string]$Accion = "estado"
)

$raiz = Split-Path -Parent $PSScriptRoot
$pythonw = Join-Path $raiz ".venv\Scripts\pythonw.exe"
$main = Join-Path $raiz "main.py"
$enlace = Join-Path ([Environment]::GetFolderPath("Startup")) "Luka.lnk"

switch ($Accion) {
    "activar" {
        if (-not (Test-Path $pythonw)) {
            Write-Host "No encuentro $pythonw"
            Write-Host "Ejecuta primero scripts\instalar.bat"
            exit 1
        }
        $shell = New-Object -ComObject WScript.Shell
        $acceso = $shell.CreateShortcut($enlace)
        $acceso.TargetPath = $pythonw
        $acceso.Arguments = '"' + $main + '" --arranque'
        $acceso.WorkingDirectory = $raiz
        $acceso.Description = "Luka, asistente de escritorio"
        $acceso.Save()
        Write-Host "Listo: Luka arrancara al iniciar sesion en Windows."
        Write-Host "Acceso directo creado en: $enlace"
    }
    "desactivar" {
        if (Test-Path $enlace) {
            Remove-Item $enlace
            Write-Host "Arranque automatico desactivado."
        } else {
            Write-Host "El arranque automatico no estaba activado."
        }
    }
    "estado" {
        if (Test-Path $enlace) { Write-Host "Arranque automatico: ACTIVADO" } else { Write-Host "Arranque automatico: desactivado" }
    }
}
