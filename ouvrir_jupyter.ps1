$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$pythonProjet = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$pythonExistant = Join-Path $env:USERPROFILE '.venv\Scripts\python.exe'
if (Test-Path $pythonProjet) {
    $pythonChoisi = $pythonProjet
} elseif (Test-Path $pythonExistant) {
    $pythonChoisi = $pythonExistant
} else {
    throw 'Créer un environnement .venv selon le README.'
}
& $pythonChoisi -m jupyterlab 'Comptage.ipynb'
