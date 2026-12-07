import tempfile
import unittest
from pathlib import Path

from service.file_watcher import FileWatcher, WatcherConfig


class WatcherTests(unittest.TestCase):
    def make_watcher(self, root, callback):
        return FileWatcher(
            WatcherConfig(
                watch_folder=root / "inbox",
                check_interval_seconds=1,
                supported_extensions=(".xlsx",),
                state_database=root / "state" / "registry.sqlite3",
                processed_folder=root / "archive" / "processed",
                duplicates_folder=root / "archive" / "duplicates",
                failed_folder=root / "archive" / "failed",
                stable_scans=1,
            ),
            pipeline=callback,
        )

    def test_new_file_is_processed_once(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            calls = []
            watcher = self.make_watcher(root, lambda p: calls.append(p.name) or {"inserted": 2})
            source = watcher.config.watch_folder / "new.xlsx"
            source.write_bytes(b"sample-data")

            result = watcher.scan_once(force_stable=True)
            self.assertEqual(result["processed"], 1)
            self.assertEqual(calls, ["new.xlsx"])
            self.assertFalse(source.exists())
            self.assertTrue((watcher.config.processed_folder / "new.xlsx").exists())

    def test_same_content_is_not_processed_twice(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            calls = []
            watcher = self.make_watcher(root, lambda p: calls.append(p.name) or {"inserted": 1})
            first = watcher.config.watch_folder / "first.xlsx"
            first.write_bytes(b"identical-content")
            watcher.scan_once(force_stable=True)

            second = watcher.config.watch_folder / "renamed.xlsx"
            second.write_bytes(b"identical-content")
            result = watcher.scan_once(force_stable=True)

            self.assertEqual(result["duplicates"], 1)
            self.assertEqual(len(calls), 1)
            self.assertTrue((watcher.config.duplicates_folder / "renamed.xlsx").exists())

    def test_failed_file_is_recorded_and_moved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def fail(_):
                raise RuntimeError("test error")
            watcher = self.make_watcher(root, fail)
            source = watcher.config.watch_folder / "broken.xlsx"
            source.write_bytes(b"bad")
            result = watcher.scan_once(force_stable=True)
            self.assertEqual(result["failed"], 1)
            self.assertTrue((watcher.config.failed_folder / "broken.xlsx").exists())
            self.assertEqual(watcher.registry.rows()[0][2], "failed")


if __name__ == "__main__":
    unittest.main()
