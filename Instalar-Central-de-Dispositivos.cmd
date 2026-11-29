<# :
@echo off
rem Instalador da Central de Dispositivos. De dois cliques neste arquivo.
rem (Arquivo hibrido: o cmd so chama o PowerShell, que executa o restante deste mesmo arquivo.)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$f='%~f0'; iex ([IO.File]::ReadAllText($f))"
echo.
pause
exit /b
#>

# ---------------------------------------------------------------------------
# Instalador da Central de Dispositivos
#  1. instala Python e Git pelo winget, se faltarem (pede confirmacao antes)
#  2. baixa (ou atualiza) o programa do GitHub
#  3. cria os atalhos (area de trabalho + iniciar com o Windows) e abre o programa
# Variaveis opcionais: CD_REPO (outro repositorio, ex.: um fork), CD_DESTINO (outra pasta), CD_SEM_ATALHOS=1
# ---------------------------------------------------------------------------
$ErrorActionPreference = 'Stop'
$Repo    = if ($env:CD_REPO) { $env:CD_REPO } else { 'https://github.com/Folgado/central-de-dispositivos.git' }
$Destino = if ($env:CD_DESTINO) { $env:CD_DESTINO } else { Join-Path $env:LOCALAPPDATA 'Programs\CentralDeDispositivos' }

function Passo($t) { Write-Host ''; Write-Host "==> $t" -ForegroundColor Cyan }
function Ok($t)    { Write-Host "    OK: $t" -ForegroundColor Green }
function Falha($t) { Write-Host ''; Write-Host "ERRO: $t" -ForegroundColor Red; exit 1 }

function Recarregar-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Achar-Python {
    foreach ($c in @('pythonw.exe', 'python.exe')) {
        $p = (Get-Command $c -ErrorAction SilentlyContinue).Source
        if ($p -and $p -notmatch 'WindowsApps') {
            $w = Join-Path (Split-Path $p) 'pythonw.exe'
            if (Test-Path $w) {
                $v = & (Join-Path (Split-Path $p) 'python.exe') -c "import sys;print(sys.version_info>=(3,10))" 2>$null
                if ($v -eq 'True') { return $w }
            }
        }
    }
    foreach ($d in Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*", "$env:ProgramFiles\Python3*", 'C:\Python3*' -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending) {
        $w = Join-Path $d.FullName 'pythonw.exe'
        if (Test-Path $w) { return $w }
    }
    return $null
}

function Instalar-Winget($id, $nome) {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        Falha "$nome nao esta instalado e o winget nao existe neste PC. Instale $nome manualmente e rode este instalador de novo."
    }
    $r = Read-Host "    $nome nao foi encontrado. Instalar agora pelo winget? (S/N)"
    if ($r -notmatch '^[sSyY]') { Falha "$nome e necessario. Instale e rode o instalador de novo." }
    winget install --id $id -e --source winget --accept-package-agreements --accept-source-agreements --silent | Out-Host
    Recarregar-Path
}

Write-Host 'Instalador da Central de Dispositivos' -ForegroundColor White
Write-Host "Repositorio: $Repo"
Write-Host "Destino:     $Destino"

Passo 'Python 3.10+'
$py = Achar-Python
if (-not $py) { Instalar-Winget 'Python.Python.3.13' 'Python'; $py = Achar-Python }
if (-not $py) { Falha 'Nao encontrei o Python depois da instalacao. Reinicie o PC e rode o instalador de novo.' }
Ok $py

Passo 'Git (usado para baixar e atualizar o programa)'
$git = (Get-Command git.exe -ErrorAction SilentlyContinue).Source
if (-not $git) {
    Instalar-Winget 'Git.Git' 'Git'
    $git = (Get-Command git.exe -ErrorAction SilentlyContinue).Source
    if (-not $git -and (Test-Path "$env:ProgramFiles\Git\cmd\git.exe")) { $git = "$env:ProgramFiles\Git\cmd\git.exe" }
}
if (-not $git) { Falha 'Nao encontrei o Git depois da instalacao. Reinicie o PC e rode o instalador de novo.' }
Ok $git

Passo 'Baixando o programa'
if (Test-Path (Join-Path $Destino '.git')) {
    Write-Host '    Ja instalado: atualizando...'
    & $git -C $Destino pull --ff-only
    if ($LASTEXITCODE -ne 0) { Falha 'Nao consegui atualizar. Veja a mensagem acima.' }
} else {
    if ((Test-Path $Destino) -and (Get-ChildItem $Destino -Force | Select-Object -First 1)) {
        Falha "A pasta $Destino ja existe e nao esta vazia. Apague-a ou escolha outra (CD_DESTINO) e rode de novo."
    }
    & $git clone $Repo $Destino
    if ($LASTEXITCODE -ne 0) { Falha 'Nao consegui baixar o repositorio (sem internet ou sem acesso a ele).' }
}
Ok $Destino

if ($env:CD_SEM_ATALHOS) {
    Passo 'Atalhos: pulados (CD_SEM_ATALHOS definido)'
} else {
    Passo 'Criando atalhos'
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Destino 'instalar.ps1')
    if ($LASTEXITCODE -ne 0) { Falha 'Nao consegui criar os atalhos.' }
    Passo 'Abrindo o programa'
    Start-Process $py -ArgumentList "`"$(Join-Path $Destino 'central_de_dispositivos.pyw')`"" -WorkingDirectory $Destino
}

Write-Host ''
Write-Host 'Pronto! Use o atalho "Central de Dispositivos" na area de trabalho.' -ForegroundColor Green
Write-Host 'Para atualizar depois, use o botao "Atualizar programa" dentro dele.'
