param(
    [string]$SourceUrl = $env:EJO_SOURCE_URL,
    [switch]$SkipStats
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$defaultCurrentUrl = "https://www.westlotto.de/wlinfo/WL_InfoService?gruppe=ErgebnisDownload&client=wldl&jahr_von=2022&jahr_bis=2035&spielart=EJ&format=csv&weiter=weiter"
$defaultHistoryUrl = "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/eurojackpot.zip"

function Write-Log {
    param(
        [string]$Message,
        [string]$LogPath
    )
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$timestamp] $Message"
    Write-Host $line
    Add-Content -Path $LogPath -Value $line
}

function Get-DownloadKindFromFile {
    param([string]$Path)

    $bytes = New-Object byte[] 8
    $fs = [System.IO.File]::OpenRead($Path)
    try {
        [void]$fs.Read($bytes, 0, 8)
    } finally {
        $fs.Dispose()
    }

    if ($bytes.Length -ge 4) {
        if ($bytes[0] -eq 0x50 -and $bytes[1] -eq 0x4B) {
            return "zip"
        }
        if ($bytes[0] -eq 0xD0 -and $bytes[1] -eq 0xCF -and $bytes[2] -eq 0x11 -and $bytes[3] -eq 0xE0) {
            return "excel"
        }
    }

    $sample = (Get-Content -LiteralPath $Path -TotalCount 3 -ErrorAction SilentlyContinue) -join "`n"
    if ([string]::IsNullOrWhiteSpace($sample)) {
        return "binary"
    }
    if ($sample -match "(?i)draw_date|datum|ziehungsdatum|main_1|euro_1|5\s+aus\s+50") {
        return "csv"
    }
    if ($sample -match ",|;" -and $sample -match "\n") {
        return "csv"
    }
    return "binary"
}

function Get-DownloadCandidateFile {
    param(
        [string]$Url,
        [string]$TempDir,
        [string]$LogPath,
        [string]$NamePrefix
    )

    $downloadName = "${NamePrefix}_$(Get-Date -Format 'yyyyMMdd_HHmmssfff')"
    $downloadPath = Join-Path $TempDir "$downloadName.bin"
    $response = Invoke-WebRequest -Uri $Url -OutFile $downloadPath
    if (-not (Test-Path -LiteralPath $downloadPath)) {
        throw "Download failed: no file created for URL $Url"
    }

    $contentType = ""
    if ($null -ne $response -and $null -ne $response.Headers) {
        $contentType = [string]$response.Headers["Content-Type"]
    }

    $downloadKind = "binary"
    if ($Url -match "(?i)\.zip(\?|$)" -or $contentType -match "(?i)zip") {
        $downloadKind = "zip"
    } elseif ($Url -match "(?i)\.csv(\?|$)" -or $contentType -match "(?i)csv|text/plain") {
        $downloadKind = "csv"
    } elseif ($Url -match "(?i)\.(xlsx|xls)(\?|$)" -or $contentType -match "(?i)spreadsheet|excel|officedocument") {
        $downloadKind = "excel"
    }

    if ($downloadKind -eq "binary") {
        $downloadKind = Get-DownloadKindFromFile -Path $downloadPath
    }

    $candidatePath = $downloadPath
    if ($downloadKind -eq "zip") {
        $zipPath = Join-Path $TempDir "$downloadName.zip"
        Move-Item -LiteralPath $downloadPath -Destination $zipPath -Force

        $extractDir = Join-Path $TempDir "${downloadName}_extracted"
        New-Item -ItemType Directory -Path $extractDir -Force | Out-Null
        Expand-Archive -LiteralPath $zipPath -DestinationPath $extractDir -Force

        $csvCandidates = @(Get-ChildItem -Path $extractDir -Recurse -File -Include *.csv | Sort-Object FullName)
        $excelCandidates = @(Get-ChildItem -Path $extractDir -Recurse -File -Include *.xlsx,*.xls | Sort-Object FullName)

        if ($csvCandidates.Count -gt 0) {
            $candidatePath = $csvCandidates[0].FullName
        } elseif ($excelCandidates.Count -gt 0) {
            $candidatePath = $excelCandidates[0].FullName
        } else {
            throw "ZIP archive from $Url does not contain CSV or Excel files."
        }

        Write-Log -Message "ZIP extracted from $Url; selected: $candidatePath" -LogPath $LogPath
    } else {
        Write-Log -Message "Downloaded file from $Url; selected: $candidatePath" -LogPath $LogPath
    }

    return $candidatePath
}

function Test-HasHistoricalCoverage {
    param([string]$CombinedPath)

    if (-not (Test-Path -LiteralPath $CombinedPath)) {
        return $false
    }

    $rows = Import-Csv -LiteralPath $CombinedPath
    foreach ($row in $rows) {
        if ($row.draw_date -match "^(\d{4})-\d{2}-\d{2}$") {
            $year = [int]$matches[1]
            if ($year -le 2021) {
                return $true
            }
        }
    }
    return $false
}

function Clear-TempArtifacts {
    param([string]$TempDir)
    if (Test-Path -LiteralPath $TempDir) {
        Remove-Item -LiteralPath $TempDir -Recurse -Force
    }
}

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location -Path $repoRoot

$reportsDir = Join-Path $repoRoot "reports"
$logsDir = Join-Path $reportsDir "logs"
$tempDir = Join-Path $repoRoot "data\raw\_tmp"
$rawDir = Join-Path $repoRoot "data\raw"
$backupDir = Join-Path $rawDir "backups"
$extractedDir = Join-Path $rawDir "extracted"
$logPath = Join-Path $logsDir "update_from_web.log"
$combinedRawPath = Join-Path $rawDir "eurojackpot_combined.csv"
$legacyCurrentRawPath = Join-Path $rawDir "westlotto_eurojackpot_2022_current_import_ready.csv"
$mergeScriptPath = Join-Path $repoRoot "tools\combine_westlotto_sources.py"

New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $pythonExe)) {
    $pythonExe = "python"
}

if ([string]::IsNullOrWhiteSpace($SourceUrl)) {
    $SourceUrl = $defaultCurrentUrl
}

$needHistoryDownload = -not (Test-HasHistoricalCoverage -CombinedPath $combinedRawPath)

Write-Log -Message "Starting unified web update. Current URL: $SourceUrl" -LogPath $logPath
Write-Log -Message "Historical backfill required: $needHistoryDownload" -LogPath $logPath

$currentCandidatePath = Get-DownloadCandidateFile -Url $SourceUrl -TempDir $tempDir -LogPath $logPath -NamePrefix "current"

$historyCandidatePath = ""
if ($needHistoryDownload) {
    Write-Log -Message "Downloading historical archive from $defaultHistoryUrl" -LogPath $logPath
    $historyCandidatePath = Get-DownloadCandidateFile -Url $defaultHistoryUrl -TempDir $tempDir -LogPath $logPath -NamePrefix "history"
}

$mergeArgs = @("tools/combine_westlotto_sources.py", "--current-file", $currentCandidatePath, "--output-file", $combinedRawPath)
if (Test-Path -LiteralPath $combinedRawPath) {
    $mergeArgs += @("--base-file", $combinedRawPath)
}
if (-not [string]::IsNullOrWhiteSpace($historyCandidatePath)) {
    $mergeArgs += @("--history-file", $historyCandidatePath)
}

Write-Log -Message "Merging sources into $combinedRawPath" -LogPath $logPath
& $pythonExe @mergeArgs
if ($LASTEXITCODE -ne 0) {
    throw "Merge step failed with exit code $LASTEXITCODE"
}

Write-Log -Message "Running ingest from combined CSV" -LogPath $logPath
& $pythonExe -m eurojackpotoracle ingest --source csv --file $combinedRawPath
if ($LASTEXITCODE -ne 0) {
    throw "Ingest failed with exit code $LASTEXITCODE"
}

if (-not $SkipStats) {
    Write-Log -Message "Running stats" -LogPath $logPath
    & $pythonExe -m eurojackpotoracle stats
    if ($LASTEXITCODE -ne 0) {
        throw "Stats failed with exit code $LASTEXITCODE"
    }
}

if (Test-Path -LiteralPath $legacyCurrentRawPath) {
    Remove-Item -LiteralPath $legacyCurrentRawPath -Force
    Write-Log -Message "Removed legacy raw file: $legacyCurrentRawPath" -LogPath $logPath
}

if (Test-Path -LiteralPath $backupDir) {
    Remove-Item -LiteralPath $backupDir -Recurse -Force
    Write-Log -Message "Removed backup artifacts: $backupDir" -LogPath $logPath
}

if (Test-Path -LiteralPath $extractedDir) {
    Remove-Item -LiteralPath $extractedDir -Recurse -Force
    Write-Log -Message "Removed extracted artifacts: $extractedDir" -LogPath $logPath
}

Clear-TempArtifacts -TempDir $tempDir
Write-Log -Message "Web update completed successfully." -LogPath $logPath
