# Jedna klatka z kamery laptopa, bez dzwieku, zapis tylko lokalnie.
# -Check sprawdza typy i liste kamer, nie otwierajac kamery.
param([string]$Name = (Get-Date -Format 'yyyy-MM-dd_HHmmss'), [switch]$Check)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Capture.MediaCapture, Windows.Media.Capture, ContentType = WindowsRuntime]
[void][Windows.Media.Capture.MediaCaptureInitializationSettings, Windows.Media.Capture, ContentType = WindowsRuntime]
[void][Windows.Media.MediaProperties.ImageEncodingProperties, Windows.Media.MediaProperties, ContentType = WindowsRuntime]
[void][Windows.Media.Capture.MediaStreamType, Windows.Media.Capture, ContentType = WindowsRuntime]
[void][Windows.Storage.StorageFolder, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Devices.Enumeration.DeviceInformation, Windows.Devices.Enumeration, ContentType = WindowsRuntime]

$methods = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$asOperation = ($methods | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asAction = ($methods | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Wait-Operation($op, [type]$type) {
    $task = $asOperation.MakeGenericMethod($type).Invoke($null, @($op))
    if (-not $task.Wait(15000)) { throw 'Kamera nie odpowiada' }
    $task.Result
}
function Wait-Action($op) {
    $task = $asAction.Invoke($null, @($op))
    if (-not $task.Wait(15000)) { throw 'Kamera nie odpowiada' }
}

if ($Check) {
    $found = Wait-Operation ([Windows.Devices.Enumeration.DeviceInformation]::FindAllAsync([Windows.Devices.Enumeration.DeviceClass]::VideoCapture)) ([Windows.Devices.Enumeration.DeviceInformationCollection])
    foreach ($d in $found) { "Kamera: $($d.Name), wlaczona: $($d.IsEnabled)" }
    'CHECK_OK'
    exit 0
}

$folder = Wait-Operation ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($PSScriptRoot)) ([Windows.Storage.StorageFolder])
$file = Wait-Operation ($folder.CreateFileAsync("$Name.jpg", [Windows.Storage.CreationCollisionOption]::GenerateUniqueName)) ([Windows.Storage.StorageFile])
$capture = New-Object Windows.Media.Capture.MediaCapture
try {
    $settings = New-Object Windows.Media.Capture.MediaCaptureInitializationSettings
    $settings.StreamingCaptureMode = [Windows.Media.Capture.StreamingCaptureMode]::Video
    Wait-Action ($capture.InitializeAsync($settings))
    $photo = [Windows.Media.Capture.MediaStreamType]::Photo
    $best = $capture.VideoDeviceController.GetAvailableMediaStreamProperties($photo) | Sort-Object { $_.Width * $_.Height } | Select-Object -Last 1
    if ($best) { Wait-Action ($capture.VideoDeviceController.SetMediaStreamPropertiesAsync($photo, $best)); "Rozdzielczosc: $($best.Width)x$($best.Height)" }
    # Kamera potrzebuje chwili na ustawienie ekspozycji: kolejne ujecia nadpisuja ten sam plik, zostaje ostatnie.
    foreach ($i in 1..6) {
        $shot = Get-Date  # godzina ostatniego ujecia, czyli tego, ktore zostaje w pliku
        Wait-Action ($capture.CapturePhotoToStorageFileAsync([Windows.Media.MediaProperties.ImageEncodingProperties]::CreateJpeg(), $file))
        Start-Sleep -Milliseconds 400
    }
    "Ujecie: $($shot.ToString('HH:mm:ss.f'))"
    $file.Path
} finally {
    $capture.Dispose()
}
