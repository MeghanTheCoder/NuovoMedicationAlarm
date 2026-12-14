import tempfile
import unittest
from pathlib import Path

from nuovoalarm.storage.database import Database


class DatabaseTests(unittest.TestCase):
    def test_medication_inventory_persists(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db = Database(Path(temp_dir) / "test.sqlite3")
            medication_id = db.add_medication("Example medication", "A1")
            rows = db.list_medications()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["id"], medication_id)
            self.assertEqual(rows[0]["name"], "Example medication")
            self.assertEqual(rows[0]["compartment"], "A1")

    def test_setting_round_trip(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db = Database(Path(temp_dir) / "test.sqlite3")
            db.set_setting("selected_sound", "/tmp/alarm.wav")
            self.assertEqual(db.get_setting("selected_sound"), "/tmp/alarm.wav")
            db.set_setting("selected_sound", None)
            self.assertIsNone(db.get_setting("selected_sound"))


if __name__ == "__main__":
    unittest.main()
