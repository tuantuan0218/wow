Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$langs = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages
Write-Output ("avail: " + (($langs | ForEach-Object { $_.LanguageTag }) -join ','))
$e1 = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage('zh-Hans-CN')
$e2 = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage('en-US')
Write-Output ("zh-Hans={0} en-US={1}" -f [bool]$e1, [bool]$e2)
if ($e2) { Write-Output ("en MaxImageDimension={0}" -f $e2.MaxImageDimension) }
