# APE CatalogFrame Studio Günlük Büyüme ve B2B Paketi Çalıştırıcısı (Windows Task Scheduler)
# 5 Ocak 2027'den itibaren 7 günlük doğrulama süresince her gün 09:30'da
# weekly-report üretir ve sıradaki 10 yeni CatalogFrame B2B paketini Telegram'a iletir.
# Gizli anahtar veya token değeri loglanmaz.

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$RootDir = "C:\Users\Thea-Aria\ .gemini\antigravity\scratch\ec2-file-explorer"
$PythonExe = Join-Path $RootDir "ape_repo\.venv\Scripts\python.exe"
$RegistryYaml = Join-Path $RootDir "ape_repo\ventures_growth.yaml"
$LogFile = Join-Path $RootDir "ape_repo\docs\units\003-catalogframe\data\daily_growth.log"

$LogDir = Split-Path -Parent $LogFile
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

function Write-CFLog([string]$Message) {
    $Stamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    Add-Content -Path $LogFile -Value "[$Stamp] $Message" -Encoding UTF8
}

Set-Location $RootDir
Write-CFLog "=== BASLADI: APE CatalogFrame Gunluk 09:30 ==="

$WeeklyOut = & $PythonExe -m ape.cli growth weekly-report --registry $RegistryYaml 2>&1
$WeeklyExit = $LASTEXITCODE
Write-CFLog "weekly-report exit=$WeeklyExit"
($WeeklyOut | Out-String).Trim() | Add-Content -Path $LogFile -Encoding UTF8

$PyCode = @'
import json
from pathlib import Path
from ape.growth.b2b_outreach import prepare_b2b_batch
from ape.growth.registry import VentureGrowthRegistry

reg = VentureGrowthRegistry(Path("ape_repo/ventures_growth.yaml"))
profile = reg.get("catalogframe")
res = prepare_b2b_batch(
    profile,
    csv_path=profile.workspace_dir / "crm" / "top50_mobilya_dekor_sablon.csv",
    limit=10,
    scan_xray=False,
    send_telegram=True,
    demo_path="/#demo",
    utm_campaign="catalogframe_top50_live",
    brand_name="CatalogFrame Studio",
    portfolio_context="ürün kataloğunuz",
    value_prop=(
        "ham atölye veya stüdyo ürün fotoğraflarında ölçü, doku ve etiket bütünlüğünü "
        "koruyarak tutarlı yaşam alanı ve katalog sahneleri üretir."
    ),
    pricing_line=(
        "Başlangıç paketi 40 sahne (990 TL) ile aylık taahhüt olmadan denenebilir. "
        "Dilerseniz tek bir ürün fotoğrafınız için ücretsiz deneme hazırlayabiliriz."
    ),
    email_subject_template="{office} — Ürün Fotoğraflarında Katalog Sahneleme Örneği",
)
print(json.dumps({k: v for k, v in res.items() if k != "items"}, ensure_ascii=False, indent=2))
'@

$B2BOut = $PyCode | & $PythonExe - 2>&1
$B2BExit = $LASTEXITCODE
Write-CFLog "catalogframe b2b-batch exit=$B2BExit"
($B2BOut | Out-String).Trim() | Add-Content -Path $LogFile -Encoding UTF8

if ($WeeklyExit -ne 0 -or $B2BExit -ne 0) {
    Write-CFLog "HATA: Bir veya daha fazla adim sifir disi cikis kodu verdi."
    exit 1
}

Write-CFLog "=== TAMAMLANDI: OK ==="
exit 0
