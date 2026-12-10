# Ashvin Notifier

Windows tray app. Alerts when Ashvin receives a fax for a monitored patient name.

## Requirements

- Windows 10 or 11
- Python 3.11+
- Ashvin API key and organization ID

## Setup

1. Install dependencies:
   ```
   python -m pip install -r requirements.txt
   ```
2. Create `.env` in the project folder:
   ```
   employee_key=YOUR_API_KEY
   manager_key=YOUR_API_KEY
   org_id=YOUR_ORG_ID
   ```
   `employee_key` is used. `manager_key` is used only if `employee_key` is absent.

## Run

```
pythonw run.py
```

Use `python run.py` to see errors in a console.

## Start at login

Create a shortcut in the Startup folder.

Windows uses the app's registered identity as the notification sender name. Create a matching shortcut in the Start Menu's Programs folder, named **Ashvin Notifier**, so notifications show that name instead of Python.

**PowerShell** (run from the project folder):
```
$programs = [Environment]::GetFolderPath('Programs')
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($programs + '\Ashvin Notifier.lnk')
$s.TargetPath = (Get-Command pythonw).Source
$s.Arguments = '"' + (Resolve-Path run.py) + '"'
$s.WorkingDirectory = (Get-Location).Path
$s.Save()

$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup') + '\Ashvin Notifier.lnk')
$s.TargetPath = (Get-Command pythonw).Source
$s.Arguments = '"' + (Resolve-Path run.py) + '"'
$s.WorkingDirectory = (Get-Location).Path
$s.Save()
```

**Manual**
1. Find `pythonw.exe`: run `where pythonw` in a terminal.
2. Press Win+R, enter `shell:startup`, press Enter.
3. Right-click in the folder > New > Shortcut.
4. Location: `"<path to pythonw.exe>" "<project folder>\run.py"`. Click Next.
5. Name: `Ashvin Notifier`. Click Finish.
6. Right-click the shortcut > Properties. Set Start in to `<project folder>`. Click OK.

Remove the shortcut to stop starting at login. Do not also start the app manually; a second instance duplicates the tray icon and notifications.

If creating shortcuts manually, also place a shortcut named `Ashvin Notifier` in the Start Menu's Programs folder (`shell:Programs`) with the same target, arguments, and Start in folder.

## Use

- Left-click tray icon: open or close the panel.
- Click outside the panel or press Esc: close.
- Right-click tray icon: Open, Quit.

**Names tab**
- Enter first and last name, click Add.
- Select a name, click Remove.

**Notifications tab**
- Lists faxes received for monitored names, newest first. Unread rows are bold.
- Mark read: select rows and click Mark read, or double-click a row.
- Mark all read: clears all unread.

**Red dot**: shown on the tray icon and the Notifications tab while any notification is unread.

## Behavior

- Checks Ashvin every 5 minutes, and once at launch.
- Scans documents created in the last 24 hours.
- Name matching ignores case and surrounding spaces.
- Alerts when Ashvin matches a patient to the document, a few minutes after receipt.
- Displays received times in the computer's local time zone; timestamps without an offset are treated as UTC.
- Windows notification text: `Ashvin: Incoming documents for "First Last"`.
- First check after launch adds missed faxes to the Notifications tab without Windows notifications.
- Faxes older than 24 hours at launch are not detected.
- Keeps the 200 most recent notifications.
- Check failures show in the panel status line. Checking continues.

## Limitations

- Clicking a notification does not open the fax in Ashvin.
- The panel opens at the bottom-right of the primary display only.

## Files

| File | Contents |
|------|----------|
| `run.py` | Application |
| `test_run.py` | Self-check: `python test_run.py` |
| `ashvin.png` | Tray icon |
| `.env` | API credentials |
| `names.json` | Monitored names |
| `notifications.json` | Notification history |

## Privacy

`.env`, `names.json` and `notifications.json` contain credentials or patient information (PHI). They are excluded from git. Do not share or commit them.
