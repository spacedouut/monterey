# SPDX-License-Identifier: Unlicense
"""Check that preparation fails safely before, during and after a read."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from devices.monterey.tooling import localconfig
from devices.monterey.tooling.installer import boot, prepare, reader
from overpressure.api.v2 import backup


class PrepareTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.image = self.root / "reader.img"
        self.image.write_bytes(b"reader")
        self.captures = self.root / "captures"
        self.settings = localconfig.Settings(
            reader_image=str(self.image),
            reader_sha256=hashlib.sha256(b"reader").hexdigest(),
            captures=str(self.captures),
            extracted=str(self.root / "assets"),
        )

    def test_changed_reader_cannot_start(self):
        self.image.write_bytes(b"other")
        with (
            mock.patch.object(prepare, "FREE_SPACE", 0),
            mock.patch.object(boot, "start") as start,
            self.assertRaisesRegex(ValueError, "SHA256"),
        ):
            prepare.read_headset(self.settings)
        start.assert_not_called()

    def test_interrupted_capture_checks_fastboot_and_keeps_previous_files(self):
        self.captures.mkdir()
        previous = self.captures / "earlier"
        previous.write_bytes(b"kept")
        target = boot.Target("example", "b", 7, 5, successful_a=False, successful_b=True)
        with (
            mock.patch.object(prepare, "FREE_SPACE", 0),
            mock.patch.object(boot, "inspect", return_value=target),
            mock.patch.object(boot, "start"),
            mock.patch.object(reader, "ports", return_value=set()),
            mock.patch.object(reader, "capture", side_effect=OSError("lost USB")),
            mock.patch.object(boot, "returned") as returned,
            self.assertRaisesRegex(OSError, "lost USB"),
        ):
            prepare.read_headset(self.settings)
        returned.assert_called_once_with(self.settings, target)
        self.assertEqual(list(self.captures.iterdir()), [previous])
        self.assertEqual(previous.read_bytes(), b"kept")

    def test_offline_extraction_rechecks_the_capture(self):
        manifest = {"schema": 1, "slot": "a", "serial": "example", "files": {"reader.img": backup.digest(self.image)}}
        backup.save_new(self.root / "manifest.json", manifest)
        self.image.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "integrity"):
            prepare.extract(self.settings, self.root)
        self.assertFalse(self.settings.path("extracted").exists())

    def test_offline_extraction_accepts_old_captures_and_complete_ipd_groups(self):
        partitions = {"boot_a.img": 2}
        folder = self.root / "capture"
        folder.mkdir()
        (folder / ".DS_Store").write_bytes(b"unrelated")
        names = set(partitions) | set(reader.LIMITS)
        for name in names:
            (folder / name).write_bytes(b"xx" if name in partitions else b"x")

        def write_manifest() -> None:
            files = {name: backup.digest(folder / name) for name in names}
            (folder / "manifest.json").unlink(missing_ok=True)
            backup.save_new(folder / "manifest.json", {"schema": 1, "slot": "a", "serial": "example", "files": files})

        with (
            mock.patch.object(reader, "partitions", return_value=partitions),
            mock.patch.object(prepare.unit, "extract"),
            mock.patch.object(prepare.firmware, "extract"),
        ):
            write_manifest()
            self.assertTrue(prepare.extract(self.settings, folder).is_dir())
            for name in reader.IPD_LIMITS:
                (folder / name).write_bytes(b"1")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                prepare.extract(self.settings, folder)
            names.update(reader.IPD_LIMITS)
            write_manifest()
            self.assertTrue(prepare.extract(self.settings, folder).is_dir())
            (folder / "imu_calibration.json").write_bytes(b"x")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                prepare.extract(self.settings, folder)
            names.add("imu_calibration.json")
            write_manifest()
            self.assertTrue(prepare.extract(self.settings, folder).is_dir())
