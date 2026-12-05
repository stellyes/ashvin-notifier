from run import matches

# Verifies query format, not patient information 
doc = {"patients": [{"first_name": "Jane", "last_name": "Smith"}, {"first_name": None, "last_name": "Doe"}]}
assert matches(doc, [("jane", " SMITH ")]) == [("jane", " SMITH ")]
assert matches(doc, [("John", "Smith")]) == []
assert matches({"patients": None}, [("Jane", "Smith")]) == []
print("ok")

from run import new_notifications
# Verifies new notification detection logic
notes = [{"doc_id": "d1", "first": "Jane", "last": "Smith", "received": "2026-12-04T10:00:00Z", "read": True}]
hits = {("d1", "JANE", "smith", "2026-12-04T10:00:00Z"), ("d2", "Jane", "Smith", "2026-12-04T11:00:00Z"),
        ("d0", "John", "Doe", "2026-12-04T09:00:00Z")}
new = new_notifications(hits, notes)
assert [n["doc_id"] for n in new] == ["d0", "d2"] and not any(n["read"] for n in new)  # oldest first, d1 already known
assert new_notifications(hits, notes + new) == []
print("ok")
