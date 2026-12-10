# Ashvin Notifier

Windows tray app. Alerts when Ashvin receives a fax for a monitored patient name.

## Requirements

- Windows 10 or 11
- Python 3.11+
- Ashvin API key and organization ID

## Setup

1. Install Python 3.11 or newer for Windows. If `get_started.ps1` cannot find a compatible installation, it offers to open the official Python downloads page.
2. Create `.env` in the project folder:
   ```
   employee_key=YOUR_API_KEY
   manager_key=YOUR_API_KEY
   org_id=YOUR_ORG_ID
   ```
   `employee_key` is used. `manager_key` is used only if `employee_key` is absent.
3. In File Explorer, right-click `get_started.ps1` and select **Run with PowerShell**. The script checks for Python 3.11+, installs the requirements, creates the Start Menu and Startup shortcuts, and starts the app. If it prompts you to install Python, install it, then run the script again.

## Run

```
pythonw run.py
```

Use `python run.py` to see errors in a console. `pythonw.exe` runs python applications without opening a console window, hence why it's preferred in this specific use case.

## Start at login

`get_started.ps1` creates an **Ashvin Notifier** shortcut in the Start Menu's Programs folder and a startup shortcut, then launches the app. The Start Menu shortcut provides the app identity used for the Windows notification sender name. Remove the Ashvin Notifier shortcut from the Startup folder to stop starting at login. Do not also start the app manually while it is already running; a second instance duplicates the tray icon and notifications.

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

| File                 | Contents                                             |
| -------------------- | ---------------------------------------------------- |
| `run.py`             | Application                                          |
| `get_started.ps1`    | Checks Python, creates shortcuts, and starts the app |
| `test_run.py`        | Self-check: `python test_run.py`                     |
| `ashvin.png`         | Tray icon                                            |
| `.env`               | API credentials                                      |
| `names.json`         | Monitored names                                      |
| `notifications.json` | Notification history                                 |

## Privacy

`.env`, `names.json` and `notifications.json` contain credentials or patient information (PHI). They are excluded from git. Do not share or commit them.
