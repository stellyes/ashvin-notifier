# Ashvin Notifier

Windows tray app. Alerts when Ashvin receives a fax for a monitored patient name.

## Install on Windows

Requires 64-bit Windows 10 or 11.

1. Get `AshvinNotifierSetup.exe` from the person distributing the app and run it.
2. Follow the installer. It creates a Start Menu shortcut and, by default, starts the app when you sign in. A desktop shortcut is optional.
3. On the first launch, enter your Ashvin API key and organization ID. Contact the person distributing the app if you need these.

The installer includes Python and the app's dependencies; you do not need to install Python. The app runs in the notification area (system tray). Windows may warn about an unsigned installer.

Configuration and patient data are stored per Windows user in `%LOCALAPPDATA%\Ashvin Notifier`. To change credentials, quit the app, edit `.env` in that folder, and restart it. Reinstalling or uninstalling does not remove this folder; delete it manually if you want to remove the credentials and patient data.

If you previously used the Python version, it continues to use the project folder. To transfer its configuration and history, quit both versions, copy `.env`, `names.json`, and `notifications.json` from the project folder into `%LOCALAPPDATA%\Ashvin Notifier`, and restart the installed app. Remove the old Python-version Startup shortcut to avoid starting both versions.

## Build the installer

On a Windows build machine, install Python 3.11 or newer and [Inno Setup 6](https://jrsoftware.org/isinfo.php), then run:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\build_installer.ps1
```

Replace `-3.13` with an installed Python version if needed. The distributable is `installer-output\AshvinNotifierSetup.exe`; share that file, not the build folder or your configuration and patient data. The build script finds `ISCC.exe` in PATH or its standard Inno Setup 6 location.
The build also converts `ashvin.png` into the Windows icons used by the installer and application.

## Run from source

1. Install Python 3.11 or newer for Windows.
2. Create `.env` in the project folder:
   ```
   employee_key=YOUR_API_KEY
   manager_key=YOUR_API_KEY
   org_id=YOUR_ORG_ID
   ```
   `employee_key` is used. `manager_key` is used only if `employee_key` is absent.
3. In File Explorer, right-click `get_started.ps1` and select **Run with PowerShell**. The script checks for Python 3.11+, installs the requirements, creates the Start Menu and Startup shortcuts, and starts the app. If it prompts you to install Python, install it, then run the script again.

## Run

For source users, `get_started.ps1` normally handles launching and starting the application at sign-in.

```
pythonw run.py
```

Use `python run.py` to see errors in a console. `pythonw.exe` runs python applications without opening a console window, hence why it's preferred in this specific use case.

## Use

- Left-click tray icon: open or close the panel.
- Click outside the panel or press Esc: close.
- Right-click tray icon: Open, Quit.

**Names tab**

![Monitor patient documents based on name](./images/names.png)

- Enter first and last name, click Add.
- Select a name, click Remove.

**Notifications tab**

![Monitor incoming faxes and open them directly in browser](./images/notifications.png)

- Lists faxes received for monitored names, newest first. Unread rows are bold.
- Double-click a row or select one and click "Open document" to open the fax in your default browser and mark it read.
- Mark read: select rows and click Mark read.
- Mark all read: clears all unread.

**Red dot**: shown on the tray icon and the Notifications tab while any notification is unread.

## Files

| File                 | Contents                                             |
| -------------------- | ---------------------------------------------------- |
| `run.py`             | Application                                          |
| `get_started.ps1`    | Checks Python, creates shortcuts, and starts the app |
| `build_installer.ps1`, `installer.iss` | Build the Windows installer |
| `test_run.py`        | Self-check: `python test_run.py`                     |
| `ashvin.png`         | Tray icon                                            |
| `.env`               | API credentials                                      |
| `names.json`         | Monitored names                                      |
| `notifications.json` | Notification history                                 |

## Privacy

`.env`, `names.json` and `notifications.json` contain credentials or patient information (PHI). They are excluded from git. Do not share or commit them.
