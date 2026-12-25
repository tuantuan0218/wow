param([string]$Path, [int]$Boost = 0)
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
# brighten via GDI+ first
$src = [System.Drawing.Bitmap]::FromFile($Path)
$bmpG = New-Object System.Drawing.Bitmap($src.Width, $src.Height)
$g = [System.Drawing.Graphics]::FromImage($bmpG)
$cm = New-Object System.Drawing.Imaging.ColorMatrix
$cm.Matrix00 = 2.6; $cm.Matrix11 = 2.6; $cm.Matrix22 = 2.6
$ia = New-Object System.Drawing.Imaging.ImageAttributes
$ia.SetColorMatrix($cm)
$rect = New-Object System.Drawing.Rectangle(0, 0, $src.Width, $src.Height)
$g.DrawImage($src, $rect, 0, 0, $src.Width, $src.Height, [System.Drawing.GraphicsUnit]::Pixel, $ia)
$tmp = Join-Path $env:TEMP 'ocr_boost.png'
$bmpG.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $src.Dispose(); $bmpG.Dispose()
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
    Write-Output ("{0} | x={1} y={2} w={3} h={4}" -f $line.Text, [int]$r.X, [int]$r.Y, [int]$r.Width, [int]$r.Height)
}
