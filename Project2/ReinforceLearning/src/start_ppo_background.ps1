param(
    [string]$ResumeCheckpoint = "",

    [int]$Timesteps = 1000,
    [string]$SaveDir = "",
    [int]$CheckpointInterval = 500,
    [int]$TargetCp = 4,
    [string]$Device = "cuda"
)

$ErrorActionPreference = "Stop"

$srcDir = $PSScriptRoot
$reinforcementDir = Split-Path -Parent $srcDir
$checkpointPath = $null
if (-not [string]::IsNullOrWhiteSpace($ResumeCheckpoint)) {
    $checkpointPath = (Resolve-Path -LiteralPath $ResumeCheckpoint).Path
}
if ([string]::IsNullOrWhiteSpace($SaveDir)) {
    $SaveDir = Join-Path $reinforcementDir "checkpoints\ppo_background"
}
$canonicalSaveDir = [IO.Path]::GetFullPath($SaveDir)
New-Item -ItemType Directory -Path $canonicalSaveDir -Force | Out-Null

$statePath = Join-Path $canonicalSaveDir "background_training.json"
if (Test-Path -LiteralPath $statePath) {
    $oldState = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    if (Get-Process -Id $oldState.process_id -ErrorAction SilentlyContinue) {
        throw "Training is already running with PID $($oldState.process_id)."
    }
}

$logDir = Join-Path $reinforcementDir "log"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$stdoutPath = Join-Path $logDir "ppo_background_${stamp}.out.log"
$stderrPath = Join-Path $logDir "ppo_background_${stamp}.err.log"

$python = (Get-Command python).Source
$trainScript = Join-Path $srcDir "train_ppo.py"
$arguments = @(
    "`"$trainScript`"",
    "--backend", "fixedmgba",
    "--timesteps", "$Timesteps",
    "--save-dir", "`"$canonicalSaveDir`"",
    "--checkpoint-interval", "$CheckpointInterval",
    "--target-cp", "$TargetCp",
    "--device", $Device
)
if ($null -ne $checkpointPath) {
    $arguments = $arguments[0..2] + @(
        "--resume", "`"$checkpointPath`""
    ) + $arguments[3..($arguments.Count - 1)]
}

$process = Start-Process `
    -FilePath $python `
    -ArgumentList $arguments `
    -WorkingDirectory $srcDir `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdoutPath `
    -RedirectStandardError $stderrPath `
    -PassThru

$state = [ordered]@{
    process_id = $process.Id
    started_at = (Get-Date).ToString("o")
    resume_checkpoint = $checkpointPath
    timesteps = $Timesteps
    target_cp = $TargetCp
    save_dir = $canonicalSaveDir
    stdout_log = $stdoutPath
    stderr_log = $stderrPath
    lua_script = (Join-Path $srcDir "state_reader.lua")
}
$state | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding utf8

Write-Host "Training started in background."
Write-Host "PID: $($process.Id)"
Write-Host "Output log: $stdoutPath"
Write-Host "Error log: $stderrPath"
Write-Host ""
Write-Host "After 'Listening on 127.0.0.1:8765' appears, load this file in mGBA:"
Write-Host (Join-Path $srcDir "state_reader.lua")
