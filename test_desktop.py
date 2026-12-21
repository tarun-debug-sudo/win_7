import os
import tempfile
import unittest

try:
    from desktop import DesktopConfig, DesktopSession
    import win7
except ImportError as error:
    raise unittest.SkipTest(f"Tkinter is unavailable: {error}")


class DesktopSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp_dir.name, "session.json")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_session_round_trip_and_clear(self):
        session = DesktopSession(self.path)
        session.save({"authenticated": True, "installed_apps": ["vscode"]})

        self.assertEqual(
            session.load(),
            {"authenticated": True, "installed_apps": ["vscode"]},
        )

        session.clear()
        self.assertFalse(os.path.exists(self.path))
        self.assertEqual(session.load(), {})
        self.assertFalse(session.enabled)

    def test_disabled_session_does_not_write(self):
        session = DesktopSession("")
        session.save({"authenticated": True})

        self.assertEqual(session.load(), {})
        self.assertFalse(os.path.exists(self.path))

    def test_entry_point_exports_reusable_api(self):
        self.assertEqual(win7.DesktopApplication.__module__, "desktop")
        self.assertIs(win7.DesktopConfig, DesktopConfig)


if __name__ == "__main__":
    unittest.main()
