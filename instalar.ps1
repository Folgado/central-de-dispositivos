# Cria os atalhos da Central de Dispositivos (área de trabalho + iniciar com o Windows na bandeja).
# Rode de dentro da pasta do programa:
#     powershell -ExecutionPolicy Bypass -File .\instalar.ps1
# Opção: -SemInicializacao  (não inicia junto com o Windows)
param([switch]$SemInicializacao)
$ErrorActionPreference = 'Stop'
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $pasta 'central_de_dispositivos.pyw'

$py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
    $p = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
    if ($p) { $py = Join-Path (Split-Path $p) 'pythonw.exe' }
}
if (-not $py -or -not (Test-Path $py)) { throw 'Python 3.10+ nao encontrado. Instale em https://www.python.org e marque "Add to PATH".' }
if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) {
    Write-Warning 'git nao encontrado: o programa funciona, mas o botao de atualizar nao. Instale com: winget install Git.Git'
}

# gera o icone se ainda nao existir
$ico = Join-Path $pasta 'central\icone.ico'
if (-not (Test-Path $ico)) {
    & (Join-Path (Split-Path $py) 'python.exe') -c "import sys; sys.path.insert(0, r'$pasta'); from central import icone; icone.gerar()"
}

$nome = 'Central de Dispositivos.lnk'
$atalhos = @(@{ Caminho = Join-Path ([Environment]::GetFolderPath('Desktop')) $nome; Args = "`"$app`"" })
if (-not $SemInicializacao) {
    $atalhos += @{ Caminho = Join-Path ([Environment]::GetFolderPath('Startup')) $nome; Args = "`"$app`" --minimizado" }
}
$sh = New-Object -ComObject WScript.Shell
foreach ($a in $atalhos) {
    $l = $sh.CreateShortcut($a.Caminho)
    $l.TargetPath = $py
    $l.Arguments = $a.Args
    $l.WorkingDirectory = $pasta
    $l.IconLocation = "$ico,0"
    $l.Description = 'Controles, som e monitores num lugar so'
    $l.Save()
    Write-Host "Atalho criado: $($a.Caminho)"
}
Write-Host 'Pronto. Abra pelo atalho "Central de Dispositivos" na area de trabalho.'
