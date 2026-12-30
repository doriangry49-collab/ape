# APE ArchFrame Günlük Büyüme ve B2B Paketi Çalıştırıcısı (Windows Task Scheduler)
# Her gün 09:30'da weekly-report üretir ve sıradaki 5 yeni B2B erişim paketini Telegram'a iletir.
# Gizli anahtar veya token değeri loglanmaz.

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$RootDir = "C:\Users\Thea-Aria\ .gemini\antigravity\scratch\ec2-file-explorer"
$PythonExe = Join-Path $RootDir "ape_repo\.venv\Scripts\python.exe"
$RegistryYaml = Join-Path $RootDir "ape_repo\ventures_growth.yaml"
$LogFile = Join-Path $RootDir "emlak-ai-operasyon\data\daily_growth.log"

$LogDir = Split-Path -Parent $LogFile
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

function Write-GrowthLog([string]$Message) {
    $Stamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    Add-Content -Path $LogFile -Value "[$Stamp] $Message" -Encoding UTF8
}

Set-Location $RootDir
Write-GrowthLog "=== BASLADI: APE ArchFrame Gunluk Buyume ve B2B (09:30) ==="

$WeeklyOut = & $PythonExe -m ape.cli growth weekly-report --registry $RegistryYaml 2>&1
$WeeklyExit = $LASTEXITCODE
Write-GrowthLog "weekly-report exit=$WeeklyExit"
($WeeklyOut | Out-String).Trim() | Add-Content -Path $LogFile -Encoding UTF8

$B2BOut = & $PythonExe -m ape.cli growth b2b-batch --venture archframe --limit 5 --send-telegram --registry $RegistryYaml 2>&1
$B2BExit = $LASTEXITCODE
Write-GrowthLog "b2b-batch exit=$B2BExit"
($B2BOut | Out-String).Trim() | Add-Content -Path $LogFile -Encoding UTF8

if ($WeeklyExit -ne 0 -or $B2BExit -ne 0) {
    Write-GrowthLog "HATA: Bir veya daha fazla adim sifir disi cikis kodu verdi."
    exit 1
}

Write-GrowthLog "=== TAMAMLANDI: OK ==="
exit 0
