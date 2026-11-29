# Creates the Device Hub shortcuts (desktop + start with Windows in the tray).
# Run it from the program folder:
#     powershell -ExecutionPolicy Bypass -File .\instalar.ps1
# Option: -SemInicializacao  (don't start with Windows)
param([switch]$SemInicializacao)
$ErrorActionPreference = 'Stop'
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $pasta 'central_de_dispositivos.pyw'

$py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
    $p = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
    if ($p) { $py = Join-Path (Split-Path $p) 'pythonw.exe' }
}
if (-not $py -or -not (Test-Path $py)) { throw 'Python 3.10+ not found. Install it from https://www.python.org and tick "Add to PATH".' }
if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) {
    Write-Warning 'git not found: the program works, but the update button does not. Install it with: winget install Git.Git'
}

# create the icon if it doesn't exist yet
$ico = Join-Path $pasta 'central\icone.ico'
if (-not (Test-Path $ico)) {
    $env:CD_PASTA = $pasta
    & (Join-Path (Split-Path $py) 'python.exe') -I -c "import os, sys; sys.path.insert(0, os.environ['CD_PASTA']); from central import icone; icone.gerar()"
}

# shortcuts from older versions (Portuguese name) are replaced
$nomes = @('Device Hub.lnk', 'Central de Dispositivos.lnk')
$locais = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Startup'))
foreach ($l in $locais) { foreach ($n in $nomes) { Remove-Item (Join-Path $l $n) -ErrorAction SilentlyContinue } }

$atalhos = @(@{ Caminho = Join-Path $locais[0] $nomes[0]; Args = "`"$app`"" })
if (-not $SemInicializacao) {
    $atalhos += @{ Caminho = Join-Path $locais[1] $nomes[0]; Args = "`"$app`" --minimizado" }
}
$sh = New-Object -ComObject WScript.Shell
foreach ($a in $atalhos) {
    $l = $sh.CreateShortcut($a.Caminho)
    $l.TargetPath = $py
    $l.Arguments = $a.Args
    $l.WorkingDirectory = $pasta
    $l.IconLocation = "$ico,0"
    $l.Description = 'Controllers, sound and monitors in one place'
    $l.Save()
    Write-Host "Shortcut created: $($a.Caminho)"
}
Write-Host 'Done. Open it with the "Device Hub" shortcut on the desktop.'
