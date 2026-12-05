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

Create a shortcut in `shell:startup`:

- Target: `"<path to pythonw.exe>" "<project folder>\run.py"`
- Start in: `<project folder>`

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
