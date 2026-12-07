$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$appPath = Join-Path $projectRoot "app.py"
$iconPath = Join-Path $projectRoot "assets\minidb.ico"

if (-not (Test-Path -LiteralPath $appPath -PathType Leaf)) {
    throw "MiniDB app.py was not found at '$appPath'."
}
if (-not (Test-Path -LiteralPath $iconPath -PathType Leaf)) {
    throw "MiniDB icon was not found at '$iconPath'."
}

$pythonw = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if ($pythonw) {
    $pythonwPath = $pythonw.Source
}
else {
    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $python) {
        throw "Python was not found. Install Python and run this script again."
    }

    $pythonwPath = Join-Path (Split-Path -Parent $python.Source) "pythonw.exe"
    if (-not (Test-Path -LiteralPath $pythonwPath -PathType Leaf)) {
        throw "pythonw.exe was not found beside '$($python.Source)'."
    }
}

$desktopPath = [Environment]::GetFolderPath("Desktop")
if (-not $desktopPath) {
    throw "Could not locate the current user's Desktop folder."
}

$shortcutPath = Join-Path $desktopPath "MiniDB.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonwPath
$shortcut.Arguments = "`"$appPath`""
$shortcut.WorkingDirectory = $projectRoot
$shortcut.IconLocation = "$iconPath,0"
$shortcut.Description = "Open the MiniDB desktop database manager"
$shortcut.Save()

Write-Output "Created MiniDB shortcut: $shortcutPath"
