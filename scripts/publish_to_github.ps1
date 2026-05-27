<#
.SYNOPSIS
    Tu dong hoa quy trinh publish du an onevoice-ai len GitHub tu dau.

.DESCRIPTION
    Script nay se:
      1. Backup toan bo thu muc hien tai
      2. Kiem tra file > 50MB co the lam fail push
      3. Xoa .git cu va init repo moi
      4. Stage tat ca file (theo .gitignore)
      5. Verify khong co file lon nao bi stage
      6. Commit
      7. Hoi GitHub repo URL va push

    Yeu cau: git da cai dat. Khuyen nghi: gh CLI da login (gh auth login).

.EXAMPLE
    cd D:\AI_thucchien\VSF\onevoice-ai
    powershell -ExecutionPolicy Bypass -File scripts\publish_to_github.ps1
#>

[CmdletBinding()]
param(
    [string]$RemoteUrl = "",
    [string]$BranchName = "main",
    [string]$CommitMessage = "Initial commit: OneVoice AI Phase 1 (ASR benchmark)",
    [int]$LargeFileThresholdMB = 50,
    [int]$GitHubHardLimitMB = 100,
    [switch]$SkipBackup,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

# Auto-detect project root: script o scripts/, repo root la parent
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot  = Split-Path -Parent $scriptDir
Set-Location $repoRoot

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-OK {
    param([string]$Message)
    Write-Host "   [OK] $Message" -ForegroundColor Green
}

function Write-Warn {
    param([string]$Message)
    Write-Host "   [WARN] $Message" -ForegroundColor Yellow
}

function Write-Err {
    param([string]$Message)
    Write-Host "   [ERROR] $Message" -ForegroundColor Red
}

function Confirm-Continue {
    param([string]$Question)
    if ($Force) { return $true }
    $resp = Read-Host "$Question (y/N)"
    return ($resp -match '^[Yy]')
}

# ---------------------------------------------------------------------------
# Pre-flight
# ---------------------------------------------------------------------------
Write-Step "Pre-flight check"

$projectRoot = (Get-Location).Path
Write-Host "   Project: $projectRoot"

if (-not (Test-Path ".gitignore")) {
    Write-Err "Khong tim thay .gitignore. Hay chay script nay tu thu muc goc cua repo."
    exit 1
}

try {
    $gitVersion = git --version
    Write-OK "Git: $gitVersion"
} catch {
    Write-Err "Git chua duoc cai dat. Tai tu https://git-scm.com/download/win"
    exit 1
}

$ghAvailable = $false
try {
    $ghVersion = gh --version 2>$null | Select-Object -First 1
    if ($ghVersion) {
        Write-OK "GitHub CLI: $ghVersion"
        $ghAvailable = $true
    }
} catch {
    Write-Warn "GitHub CLI (gh) chua duoc cai dat. Push se can Personal Access Token."
}

# ---------------------------------------------------------------------------
# Step 1: Backup
# ---------------------------------------------------------------------------
if (-not $SkipBackup) {
    Write-Step "BUOC 1/7: Backup"

    $parent = Split-Path $projectRoot -Parent
    $name = Split-Path $projectRoot -Leaf
    $timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $backupPath = Join-Path $parent "$name-backup-$timestamp"

    Write-Host "   Backup -> $backupPath"

    if (-not (Confirm-Continue "Tien hanh backup?")) {
        Write-Warn "User huy backup."
        exit 0
    }

    # Robocopy nhanh hon xcopy va xu ly tot file dai
    # /MIR mirror, /XJ skip junctions, /NFL /NDL it noise
    # /XD loai tru cac thu muc nang/regeneratable de backup nhanh va nhe
    $rcArgs = @($projectRoot, $backupPath, "/MIR", "/XJ", "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS", "/NP",
                "/XD", ".venv", "venv", "env", "audio", "models", "dolly_audio_100_samples", ".cache", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache")
    & robocopy @rcArgs | Out-Null
    # Robocopy exit codes 0-7 are success
    if ($LASTEXITCODE -gt 7) {
        Write-Err "Backup that bai (robocopy exit $LASTEXITCODE)."
        exit 1
    }
    Write-OK "Backup xong: $backupPath"
} else {
    Write-Warn "BUOC 1/7: BO QUA backup (--SkipBackup)"
}

# ---------------------------------------------------------------------------
# Step 2: Check large files
# ---------------------------------------------------------------------------
Write-Step "BUOC 2/7: Kiem tra file lon (> ${LargeFileThresholdMB}MB)"

$largeFiles = Get-ChildItem -Path $projectRoot -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object {
        $_.Length -gt ($LargeFileThresholdMB * 1MB) -and
        $_.FullName -notmatch '\\\.git\\' -and
        $_.FullName -notmatch '\\\.venv\\' -and
        $_.FullName -notmatch '-backup-\d'
    } |
    Sort-Object Length -Descending

$blockingFiles = $largeFiles | Where-Object { $_.Length -gt ($GitHubHardLimitMB * 1MB) }

if ($largeFiles.Count -eq 0) {
    Write-OK "Khong co file nao > ${LargeFileThresholdMB}MB."
} else {
    Write-Host ""
    Write-Host "   File lon tim thay:"
    foreach ($f in $largeFiles) {
        $sizeMB = [math]::Round($f.Length / 1MB, 2)
        $rel = $f.FullName.Substring($projectRoot.Length + 1)
        $color = if ($f.Length -gt ($GitHubHardLimitMB * 1MB)) { "Red" } else { "Yellow" }
        Write-Host ("      {0,8:N2} MB  {1}" -f $sizeMB, $rel) -ForegroundColor $color
    }
    Write-Host ""

    if ($blockingFiles.Count -gt 0) {
        Write-Warn "Co $($blockingFiles.Count) file > ${GitHubHardLimitMB}MB se bi GitHub TU CHOI."
        Write-Warn "Cac file nay phai nam trong .gitignore truoc khi tiep tuc."
    } else {
        Write-Warn "Cac file 50-100MB se push duoc nhung GitHub se canh bao."
    }

    if (-not (Confirm-Continue "Tiep tuc?")) {
        Write-Host "User dung lai. Hay cap nhat .gitignore truoc."
        exit 0
    }
}

# ---------------------------------------------------------------------------
# Step 3: Reset git
# ---------------------------------------------------------------------------
Write-Step "BUOC 3/7: Reset git history"

if (Test-Path ".git") {
    Write-Warn "Se XOA .git folder hien tai (mat toan bo lich su commit cu)."
    # Luon hoi xac nhan o buoc nay, ke ca khi -Force, vi day la thao tac pha huy
    $resp = Read-Host "Xac nhan xoa .git? Go 'YES' (chu hoa) de tiep tuc"
    if ($resp -ne 'YES') {
        Write-Host "User huy. Khong xoa .git."
        exit 0
    }
    Remove-Item -Recurse -Force ".git"
    Write-OK "Da xoa .git cu."
}

git init | Out-Null
git branch -M $BranchName
Write-OK "git init xong (branch: $BranchName)."

# ---------------------------------------------------------------------------
# Step 4: Stage files
# ---------------------------------------------------------------------------
Write-Step "BUOC 4/7: Stage file (theo .gitignore)"

git add .

$stagedCount = (git ls-files | Measure-Object).Count
Write-OK "Da stage $stagedCount file."

# Verify khong co file lon bi stage
$stagedLarge = git ls-files | ForEach-Object {
    $full = Join-Path $projectRoot $_
    if (Test-Path $full) {
        $item = Get-Item $full
        if ($item.Length -gt ($GitHubHardLimitMB * 1MB)) {
            [PSCustomObject]@{
                Path = $_
                SizeMB = [math]::Round($item.Length / 1MB, 2)
            }
        }
    }
} | Where-Object { $_ -ne $null }

if ($stagedLarge -and $stagedLarge.Count -gt 0) {
    Write-Err "Co file > ${GitHubHardLimitMB}MB bi stage:"
    $stagedLarge | ForEach-Object { Write-Host ("      {0,8:N2} MB  {1}" -f $_.SizeMB, $_.Path) -ForegroundColor Red }
    Write-Err "Hay them cac pattern nay vao .gitignore va chay lai script."
    exit 1
}

# Verify khong co audio/model file bi stage
$badPatterns = '\.(wav|mp3|flac|m4a|ogg|opus|pt|pth|bin|safetensors|onnx|gguf|ckpt)$'
$badStaged = git ls-files | Where-Object { $_ -match $badPatterns }
if ($badStaged) {
    Write-Warn "Co file audio/model bi stage:"
    $badStaged | Select-Object -First 10 | ForEach-Object { Write-Host "      $_" -ForegroundColor Yellow }
    if (-not (Confirm-Continue "Van tiep tuc?")) { exit 0 }
}

# ---------------------------------------------------------------------------
# Step 5: Commit
# ---------------------------------------------------------------------------
Write-Step "BUOC 5/7: Commit"

# Bao dam co user.email/user.name
$userEmail = git config user.email
$userName = git config user.name
if (-not $userEmail) {
    $email = Read-Host "Nhap git user.email"
    git config user.email $email
}
if (-not $userName) {
    $name = Read-Host "Nhap git user.name"
    git config user.name $name
}

git commit -m $CommitMessage | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Err "Commit that bai."
    exit 1
}
Write-OK "Commit xong: $CommitMessage"

# ---------------------------------------------------------------------------
# Step 6: Setup remote
# ---------------------------------------------------------------------------
Write-Step "BUOC 6/7: Setup remote"

if (-not $RemoteUrl) {
    Write-Host ""
    Write-Host "   1. Vao https://github.com/new"
    Write-Host "   2. Tao repo TRONG (KHONG tick README/license/.gitignore)"
    Write-Host "   3. Copy URL HTTPS dang: https://github.com/<user>/<repo>.git"
    Write-Host ""
    $RemoteUrl = Read-Host "Paste URL repo GitHub vao day"
}

if (-not $RemoteUrl) {
    Write-Err "Khong co URL. Dung."
    exit 1
}

git remote add origin $RemoteUrl 2>$null
if ($LASTEXITCODE -ne 0) {
    git remote set-url origin $RemoteUrl
}
Write-OK "Remote: $RemoteUrl"

# ---------------------------------------------------------------------------
# Step 7: Push
# ---------------------------------------------------------------------------
Write-Step "BUOC 7/7: Push"

if ($ghAvailable) {
    $ghStatus = gh auth status 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Warn "gh chua login. Dang chay 'gh auth login'..."
        gh auth login
    } else {
        Write-OK "gh da login."
    }
    # gh auth setup-git de gh xu ly credential cho git
    gh auth setup-git 2>$null | Out-Null
}

Write-Host "   Pushing den $RemoteUrl ..."
git push -u origin $BranchName

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "==================================================" -ForegroundColor Green
    Write-Host " THANH CONG! Repo da duoc push len GitHub." -ForegroundColor Green
    Write-Host "==================================================" -ForegroundColor Green
    $webUrl = $RemoteUrl -replace '\.git$', ''
    Write-Host " Mo: $webUrl" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Err "Push that bai. Xem error message phia tren."
    Write-Host ""
    Write-Host "Cac nguyen nhan thuong gap:" -ForegroundColor Yellow
    Write-Host "  - Authentication: chay 'gh auth login' hoac dung Personal Access Token" -ForegroundColor Yellow
    Write-Host "  - File qua lon: kiem tra error message tim file vi pham" -ForegroundColor Yellow
    Write-Host "  - Repo da co commit: dung 'git push -f' (CAN THAN, ghi de)" -ForegroundColor Yellow
    exit 1
}
