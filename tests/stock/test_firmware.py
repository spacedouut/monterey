# SPDX-License-Identifier: Unlicense
"""Exercise the stock path mapping without any vendor files."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from devices.monterey.tooling.stock import firmware
from overpressure.api.v2 import assets


class FirmwareTests(unittest.TestCase):
    def test_active_images_and_board_file_rename(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(assets, "BackupFolder") as opened:
            root = Path(temporary)
            source = opened.return_value.__enter__.return_value
            source.firmware = None
            system = source.ext4.return_value
            modem = source.fat.return_value
            system.lookup.return_value = mock.Mock(is_file=True, size=5)
            modem.lookup.return_value = mock.Mock(is_dir=False, size=5)
            system.read.side_effect = modem.read.side_effect = str.encode

            firmware.extract(root, root, "b")

            opened.assert_called_once_with(root, {"system": ("system_b", None), "modem": ("modem_b", None)})
            self.assertEqual((root / "radio/ath10k/WCN3990/hw1.0/board.bin").read_bytes(), b"/image/bdwlan.bin")
            self.assertEqual((root / "radio/qca/crnv21.bin").read_bytes(), b"/system/vendor/firmware/crnv21.bin")
            self.assertEqual((root / "reference/libsyncboss.so").read_bytes(), b"/system/vendor/lib64/libsyncboss.so")
            self.assertEqual(
                (root / "tracking/lib64/libtrackingengines.so").read_bytes(), b"/system/lib64/libtrackingengines.so"
            )
            self.assertEqual((root / "tracking/bin/trackingservice").read_bytes(), b"/system/bin/trackingservice")
            for relative in (
                "lib/rfsa/adsp/libhexagon_skel.so",
                "vendor/dsp/fastrpc_shell_0",
                "vendor/lib64/libadsp_default_listener.so",
            ):
                self.assertEqual((root / "tracking" / relative).read_bytes(), f"/system/{relative}".encode())
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["files"], assets.manifest_files(root))
            self.assertEqual(manifest["sources"]["audio/CM710X.bin"], "system_b.img:/system/vendor/firmware/CM710X.bin")

    def test_no_bundle_when_modem_files_are_missing(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(assets, "BackupFolder") as opened:
            root = Path(temporary)
            source = opened.return_value.__enter__.return_value
            source.ext4.return_value.lookup.return_value = mock.Mock(is_file=True, size=5)
            source.fat.return_value.lookup.return_value = None
            with self.assertRaisesRegex(ValueError, "modem"):
                firmware.extract(root, root, "a")
            self.assertEqual(list(root.iterdir()), [])
