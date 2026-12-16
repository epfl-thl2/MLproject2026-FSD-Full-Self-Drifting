<#
.SYNOPSIS
Generate an English look-ahead cue from one recorded frame or rectified image.
.EXAMPLE
.\SupervisedLearning\future_voice_preview.ps1 -RunId run_09 -Row 40 -OutputWav preview.wav
#>
[CmdletBinding(DefaultParameterSetName = 'Run')]
param(
    [Parameter(ParameterSetName = 'Run')][string]$RunId = 'run_09',
    [Parameter(ParameterSetName = 'Run')][ValidateRange(0, 2147483647)][int]$Row = 0,
    [Parameter(Mandatory, ParameterSetName = 'Image')][string]$Image,
    [Parameter(Mandatory)][string]$OutputWav,
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'
$wavPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputWav)
if ([IO.Path]::GetExtension($wavPath) -ne '.wav' -or (Test-Path -LiteralPath $wavPath)) {
    throw "Choose a new .wav output path."
}
$inferenceArgs = @((Join-Path $PSScriptRoot 'future_infer.py'), '--json', '--device', 'cpu')
if ($PSCmdlet.ParameterSetName -eq 'Image') {
    $inferenceArgs += @('--image', (Resolve-Path -LiteralPath $Image).Path)
} else {
    $inferenceArgs += @('--run', $RunId, '--row', $Row)
}
$raw = & $Python @inferenceArgs
if ($LASTEXITCODE -ne 0) { throw "Frame inference failed." }
$result = ($raw -join [Environment]::NewLine) | ConvertFrom-Json
$phrases = @{ '1' = 'Acceleration ahead.'; '17' = 'Right turn ahead.'; '33' = 'Left turn ahead.' }
$phrase = $phrases[[string]$result.predicted_mask]
if (-not $phrase) { throw "Unsupported action mask: $($result.predicted_mask)" }
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice = $synth.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'en-US'
    } | Select-Object -First 1
    if (-not $voice) { throw "Install an en-US desktop voice to generate this preview." }
    $synth.SelectVoice($voice.VoiceInfo.Name)
    $synth.SetOutputToWaveFile($wavPath)
    $synth.Speak($phrase)
} finally {
    $synth.Dispose()
}
[pscustomobject]@{ Inference = $result; Phrase = $phrase; Voice = $voice.VoiceInfo.Name; Wav = $wavPath } | ConvertTo-Json -Depth 6
