# Set min. version and locate executable
$minimumPythonVersion = [version]'3.11'
$pythonCandidates = @()
$launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue

# If python exists (woo!) captures all possible PATH locations for pythonw.exe
if ($launcher) {
    $launcherOutput = & $launcher.Source --list-paths 2>$null
    foreach ($line in $launcherOutput) {
        if ($line -match '^\s*-V:(?<version>\d+\.\d+)(?:\[[^\]]+\])?\s+\*?\s+(?<path>[A-Za-z]:\\.*\\python\.exe)\s*$') {
            $version = [version]$Matches.version
            $pythonPath = $Matches.path.Trim()
            $pythonwPath = Join-Path (Split-Path -Parent $pythonPath) 'pythonw.exe'
            if ($version -ge $minimumPythonVersion -and (Test-Path -LiteralPath $pythonPath) -and
                (Test-Path -LiteralPath $pythonwPath)) {
                $pythonCandidates += [pscustomobject]@{
                    Version = $version
                    Python  = $pythonPath
                    Pythonw = $pythonwPath
                }
            }
        }
    }
}

# Fallback to capture python installations under Microsoft/WindowsApps
$pythonCommands = Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue
foreach ($command in $pythonCommands) {
    if ($command.Source -match '[\\/]Microsoft[\\/]WindowsApps[\\/]') {
        continue
    }

    $versionOutput = & $command.Source -c 'import sys; print("{}.{}".format(sys.version_info[0], sys.version_info[1]))' 2>$null
    if ($LASTEXITCODE -eq 0 -and $versionOutput -match '^(?<version>\d+\.\d+)$') {
        $version = [version]$Matches.version
        $pythonwPath = Join-Path (Split-Path -Parent $command.Source) 'pythonw.exe'
        if ($version -ge $minimumPythonVersion -and (Test-Path -LiteralPath $pythonwPath)) {
            $pythonCandidates += [pscustomobject]@{
                Version = $version
                Python  = $command.Source
                Pythonw = $pythonwPath
            }
        }
    }
}

# If no suitable python installation is found, prompt the user to install Python
if ($pythonCandidates.Count -eq 0) {
    Add-Type -AssemblyName System.Windows.Forms
    $answer = [System.Windows.Forms.MessageBox]::Show(
        'Ashvin Notifier requires Python 3.11 or newer with pythonw.exe. Install Python, then run this script again. Open the official Python downloads page to download the latest stable release?',
        'Python installation required',
        [System.Windows.Forms.MessageBoxButtons]::YesNo,
        [System.Windows.Forms.MessageBoxIcon]::Warning
    )
    if ($answer -eq [System.Windows.Forms.DialogResult]::Yes) {
        Start-Process 'https://www.python.org/downloads/windows/'
    }
    exit 1
}

$selectedPython = $pythonCandidates | Sort-Object Version -Descending | Select-Object -First 1
$python = $selectedPython.Python
$pythonw = $selectedPython.Pythonw
$runScript = Join-Path $PSScriptRoot 'run.py'
$workingDirectory = $PSScriptRoot

# Install application requirements using the selected interpreter
$requirementsFile = Join-Path $PSScriptRoot 'requirements.txt'
if (-not (Test-Path -LiteralPath $requirementsFile)) {
    throw "Requirements file not found: $requirementsFile. This came with the repo. Did you delete it? "
}

Write-Host "Installing requirements with Python $($selectedPython.Version)..."
& $python -m pip install -r $requirementsFile
if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed with exit code $LASTEXITCODE. Shortcuts were not created."
}

# Shortcut creation for Ashvin Notifier in Programs
$programs = [Environment]::GetFolderPath('Programs')
$programsShortcut = Join-Path $programs 'Ashvin Notifier.lnk'
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($programsShortcut)
$s.TargetPath = $pythonw
$s.Arguments = '"' + $runScript + '"'
$s.WorkingDirectory = $workingDirectory
$s.Save()

# Shortcut creation for Ashvin Notifier in Startup folder
$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup') + '\Ashvin Notifier.lnk')
$s.TargetPath = $pythonw
$s.Arguments = '"' + $runScript + '"'
$s.WorkingDirectory = $workingDirectory
$s.Save()

# Run the Ashvin Notifier
Start-Process -FilePath $programsShortcut