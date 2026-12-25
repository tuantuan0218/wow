param([string]$Path, [int]$X, [int]$Y, [int]$W, [int]$H, [double]$Gain = 3.0, [string]$Tag = 'c')
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Foundation, ContentType = WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
$src = [System.Drawing.Bitmap]::FromFile($Path)
$crop = New-Object System.Drawing.Bitmap($W, $H)
$g1 = [System.Drawing.Graphics]::FromImage($crop)
$g1.DrawImage($src, (New-Object System.Drawing.Rectangle(0,0,$W,$H)), (New-Object System.Drawing.Rectangle($X,$Y,$W,$H)), [System.Drawing.GraphicsUnit]::Pixel)
$g1.Dispose()
# upscale x3 + brighten
$big = New-Object System.Drawing.Bitmap(($W*3), ($H*3))
$g2 = [System.Drawing.Graphics]::FromImage($big)
$cm = New-Object System.Drawing.Imaging.ColorMatrix
$cm.Matrix00 = [float]$Gain; $cm.Matrix11 = [float]$Gain; $cm.Matrix22 = [float]$Gain
$ia = New-Object System.Drawing.Imaging.ImageAttributes
$ia.SetColorMatrix($cm)
$g2.DrawImage($crop, (New-Object System.Drawing.Rectangle(0,0,($W*3),($H*3))), 0, 0, $W, $H, [System.Drawing.GraphicsUnit]::Pixel, $ia)
$g2.Dispose()
$tmp = Join-Path $env:TEMP ("ocr_{0}.png" -f $Tag)
$big.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
$big.Dispose(); $crop.Dispose(); $src.Dispose()
$img = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
$stream = Await ($img.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $ocr) { Write-Output 'OCR engine unavailable'; exit 1 }
$result = Await ($ocr.RecognizeAsync($bmp)) ([Windows.Graphics.Imaging.OcrResult])
Write-Output $result.Text
Write-Output '---BOXES---'
foreach ($line in $result.Lines) {
    $r = $line.BoundingRect
    $ox = [int]($X + $r.X / 3); $oy = [int]($Y + $r.Y / 3)
    Write-Output ("{0} | ox={1} oy={2}" -f $line.Text, $ox, $oy)
}
