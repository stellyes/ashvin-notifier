from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from run import APP_USER_MODEL_ID, App, fmt_time, matches, new_notifications, set_app_user_model_id

# Verifies query format, not patient information 
doc = {"patients": [{"first_name": "Jane", "last_name": "Smith"}, {"first_name": None, "last_name": "Doe"}]}
assert matches(doc, [("jane", " SMITH ")]) == [("jane", " SMITH ")]
assert matches(doc, [("John", "Smith")]) == []
assert matches({"patients": None}, [("Jane", "Smith")]) == []
print("ok")

# Verifies the Windows notification sender identity.
with patch("run.ctypes.windll", create=True) as windll:
    setter = windll.shell32.SetCurrentProcessExplicitAppUserModelID
    setter.return_value = 0
    set_app_user_model_id()
    setter.assert_called_once_with(APP_USER_MODEL_ID)
print("ok")

class PacificDateTime(datetime):
    def astimezone(self, tz=None):
        return super().astimezone(tz or timezone(timedelta(hours=-8)))


with patch("run.datetime", PacificDateTime):
    assert fmt_time("2026-12-09T15:37:54.314358") == "Dec 09, 07:37 AM"
    assert fmt_time("2026-12-09T15:37:54Z") == "Dec 09, 07:37 AM"
    assert fmt_time("2026-12-09T17:37:54+02:00") == "Dec 09, 07:37 AM"
    assert fmt_time("invalid timestamp") == "invalid timestamp"
print("ok")

# Verifies new notification detection logic
notes = [{"doc_id": "d1", "first": "Jane", "last": "Smith", "received": "2026-12-04T10:00:00Z", "read": True}]
hits = {("d1", "JANE", "smith", "2026-12-04T10:00:00Z"), ("d2", "Jane", "Smith", "2026-12-04T11:00:00Z"),
        ("d0", "John", "Doe", "2026-12-04T09:00:00Z")}
new = new_notifications(hits, notes)
assert [n["doc_id"] for n in new] == ["d0", "d2"] and not any(n["read"] for n in new)  # oldest first, d1 already known
assert new_notifications(hits, notes + new) == []
print("ok")

# Double-click opens only the row under the pointer and marks it read.
app = App.__new__(App)
app.org_id = "org-id"
app.notes = [{"doc_id": "first-doc"}, {"doc_id": "second-doc"}]
app.notes_tree = Mock()
app.notes_tree.identify_row.return_value = "1"
app.mark_read = Mock()
app.root = Mock()
event = SimpleNamespace(y=42)
with patch("run.webbrowser.open", return_value=True) as open_browser, patch("run.messagebox.showerror") as showerror:
    app.open_notification(event)
    open_browser.assert_called_once_with("https://app.ashvin.ai/app/organizations/org-id/files/second-doc")
    app.mark_read.assert_called_once_with(("1",))
    showerror.assert_not_called()

app.notes_tree.identify_row.return_value = ""
app.mark_read.reset_mock()
with patch("run.webbrowser.open") as open_browser:
    app.open_notification(event)
    open_browser.assert_not_called()
    app.mark_read.assert_not_called()

app.notes_tree.identify_row.return_value = "0"
with patch("run.webbrowser.open", return_value=False), patch("run.messagebox.showerror") as showerror:
    app.open_notification(event)
    showerror.assert_called_once()

with patch("run.webbrowser.open", side_effect=OSError("browser failed")), patch("run.messagebox.showerror") as showerror:
    app.open_notification(event)
    showerror.assert_called_once_with("Could not open fax", "browser failed", parent=app.root)
print("ok")

app.notes_tree.selection.return_value = ("1",)
app.mark_read.reset_mock()
with patch("run.webbrowser.open", return_value=True) as open_browser:
    app.open_notification()
    open_browser.assert_called_once_with("https://app.ashvin.ai/app/organizations/org-id/files/second-doc")
    app.mark_read.assert_called_once_with(("1",))

for selected in ((), ("0", "1")):
    app.notes_tree.selection.return_value = selected
    app.mark_read.reset_mock()
    with patch("run.webbrowser.open") as open_browser, patch("run.messagebox.showinfo") as showinfo:
        app.open_notification()
        open_browser.assert_not_called()
        app.mark_read.assert_not_called()
        showinfo.assert_called_once_with("Open document", "You have to select a notification to open it.", parent=app.root)
print("ok")

app.open_document_button = Mock()
for selected, state in (((), "disabled"), (("0",), "!disabled"), (("0", "1"), "disabled")):
    app.notes_tree.selection.return_value = selected
    app.open_document_button.reset_mock()
    app.update_open_document_button()
    app.open_document_button.state.assert_called_once_with([state])
print("ok")
