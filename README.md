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

You shouldn't need to do this unless the startup script is not suitable for you. `get_started.ps1` should handle running the application and starting it on system boot.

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
| `test_run.py`        | Self-check: `python test_run.py`                     |
| `ashvin.png`         | Tray icon                                            |
| `.env`               | API credentials                                      |
| `names.json`         | Monitored names                                      |
| `notifications.json` | Notification history                                 |

## Privacy

`.env`, `names.json` and `notifications.json` contain credentials or patient information (PHI). They are excluded from git. Do not share or commit them.
