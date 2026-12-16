import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import run


class CredentialSetupTests(unittest.TestCase):
    def test_setup_saves_credentials_and_loads_them(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"
            root = Mock()
            with patch.object(run, "DATA_DIR", data_dir), patch("run.tk.Tk", return_value=root), \
                    patch("run.simpledialog.askstring", side_effect=["", "test=key", "org-id"]), \
                    patch("run.messagebox.showerror") as showerror:
                self.assertTrue(run.setup_credentials())
                self.assertEqual(run.load_env(), {"employee_key": "test=key", "org_id": "org-id"})
                showerror.assert_called_once()
                root.destroy.assert_called_once()

    def test_cancel_does_not_save_partial_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(run, "DATA_DIR", Path(directory)), patch("run.tk.Tk"), \
                    patch("run.simpledialog.askstring", side_effect=["test-key", None]):
                self.assertFalse(run.setup_credentials())
                self.assertFalse((Path(directory) / ".env").exists())

    def test_existing_credentials_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text("employee_key=existing\norg_id=existing-org\n", encoding="utf-8")
            with patch.object(run, "DATA_DIR", Path(directory)), patch("run.tk.Tk") as root:
                self.assertTrue(run.setup_credentials())
                root.assert_not_called()
                self.assertEqual(run.load_env()["employee_key"], "existing")


if __name__ == "__main__":
    unittest.main()
