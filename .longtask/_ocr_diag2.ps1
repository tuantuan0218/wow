$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
Write-Output ('UserLangs: ' + ([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag }) -join ',')
Write-Output ('TryCreate: ' + ([Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() -ne $null))
