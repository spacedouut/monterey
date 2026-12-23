# SPDX-License-Identifier: Unlicense
"""Unit extraction validates and copies only device-specific calibration data."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from devices.monterey.tooling.stock.unit import extract

SERIAL = "synthetic-device-serial"


def _calibration(serial: str) -> bytes:
    camera = {
        "SensorType": "OV7251",
        "ImageSize": [640, 480],
        "Projection": {"Model": "PinholeSymmetric", "Coefficients": [500.0, 320.0, 240.0]},
        "Distortion": {"Model": "Fisheye62", "Coefficients": [0.0] * 8},
        "DeviceFromCamera": [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0],
    }
    return json.dumps(
        {
            "Device": {"SerialNumber": serial},
            "Metadata": {"Source": "Factory"},
            "CameraCalibration": [{**camera, "Id": str(index)} for index in range(4)],
        }
    ).encode()


def _backup(root: Path) -> tuple[Path, Path]:
    backup = root / "backup"
    backup.mkdir()
    (backup / "camera_calibration_v2.json").write_bytes(_calibration(SERIAL))
    (backup / "PROX_PS_CAL_VERSION").write_bytes(b"4\n")
    (backup / "PROX_PS_CANC").write_bytes(b"300\n")
    (backup / "PROX_PS_THDL").write_bytes(b"10\n")
    (backup / "PROX_PS_THDH").write_bytes(b"100\n")
    (backup / "wlan_mac.bin").write_bytes(b"Intf0MacAddress=020000000001\nEND\n")
    (backup / "bt_nv.bin").write_bytes(bytes.fromhex("010106030000000002"))
    output = root / "output"
    output.mkdir(mode=0o700)
    return backup, output


class UnitTests(unittest.TestCase):
    def test_extracts_valid_device_data_and_radio_addresses(self):
        with tempfile.TemporaryDirectory() as temporary:
            backup, output = _backup(Path(temporary))
            wifi_mac = b"02:00:00:00:00:01\n"

            extract(backup, output, SERIAL)

            self.assertEqual(
                {path.name for path in output.iterdir()},
                {"calibration", "proximity", "wifi_mac", "bt_mac"},
            )
            self.assertEqual(
                (output / "calibration" / "camera_calibration_v2.json").read_bytes(),
                (backup / "camera_calibration_v2.json").read_bytes(),
            )
            for name in ("PROX_PS_CAL_VERSION", "PROX_PS_CANC", "PROX_PS_THDL", "PROX_PS_THDH"):
                self.assertEqual((output / "proximity" / name).read_bytes(), (backup / name).read_bytes())
            self.assertEqual((output / "wifi_mac").read_bytes(), wifi_mac)
            self.assertEqual((output / "bt_mac").read_bytes(), b"02:00:00:00:00:03\n")

    def test_rejects_invalid_or_incomplete_data_before_writing_output(self):
        cases = ("wrong_serial", "invalid_thresholds", "invalid_mac", "missing_proximity")
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                backup, output = _backup(Path(temporary))
                if case == "wrong_serial":
                    (backup / "camera_calibration_v2.json").write_bytes(_calibration("different-device"))
                elif case == "invalid_thresholds":
                    (backup / "PROX_PS_THDH").write_bytes(b"10\n")
                elif case == "invalid_mac":
                    (backup / "bt_nv.bin").write_bytes(b"not-a-mac\n")
                else:
                    (backup / "PROX_PS_CANC").unlink()

                with self.assertRaises(ValueError) as raised:
                    extract(backup, output, SERIAL)

                self.assertEqual(list(output.iterdir()), [])
                if case == "wrong_serial":
                    self.assertNotIn("different-device", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
