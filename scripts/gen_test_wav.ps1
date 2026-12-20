# gen_test_wav.ps1
# Generate a 16 kHz mono 16-bit PCM WAV using Windows SAPI (System.Speech).
# Handy's headless `--transcribe-file` requires exactly: 16 kHz / mono / 16-bit int.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File gen_test_wav.ps1 -OutFile "D:\tmp\test-zh.wav" -Text "你好，这是一段中文语音输入测试。" -Voice "Microsoft Huihui Desktop"
#   powershell -NoProfile -ExecutionPolicy Bypass -File gen_test_wav.ps1 -OutFile "D:\tmp\test-en.wav" -Text "Hello, this is a voice input test." -Voice "Microsoft Zira Desktop"
#   (omit -Voice to use the first installed voice; list voices with: Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | % { $_.VoiceInfo.Name })

param(
    [Parameter(Mandatory = $true)][string]$OutFile,
    [Parameter(Mandatory = $true)][string]$Text,
    [string]$Voice = ""
)

Add-Type -AssemblyName System.Speech
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
    16000,
    [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono)

$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$names = @($s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name })
if ($Voice -ne "") {
    if ($names -notcontains $Voice) {
        Write-Output ("[warn] voice '{0}' not installed. Installed: {1}" -f $Voice, ($names -join ', '))
        $Voice = ""
    }
}
if ($Voice -eq "") {
    if ($names.Count -eq 0) { Write-Error "No SAPI voices installed."; exit 2 }
    # Prefer a voice that matches the text script when possible
    $Voice = $names[0]
    if ($Text -match '[\u4e00-\u9fff]') {
        $zh = $names | Where-Object { $_ -match 'Huihui|Kangkang|Yaoyao|Chinese|中文' }
        if ($zh) { $Voice = @($zh)[0] }
    } else {
        $en = $names | Where-Object { $_ -match 'Zira|David|Mark|English' }
        if ($en) { $Voice = @($en)[0] }
    }
}
$s.SelectVoice($Voice)
$dir = Split-Path -Parent $OutFile
if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
$s.SetOutputToWaveFile($OutFile, $fmt)
$s.Speak($Text)
$s.Dispose()
Write-Output ("[ok] wrote {0} (voice={1})" -f $OutFile, $Voice)
