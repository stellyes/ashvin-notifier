from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from run import APP_USER_MODEL_ID, fmt_time, matches, new_notifications, set_app_user_model_id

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
