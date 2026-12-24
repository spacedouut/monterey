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
    def test_motion_calibration_must_match_the_camera_and_have_complete_offsets(self):
        with tempfile.TemporaryDirectory() as temporary:
            backup, output = _backup(Path(temporary))
            matrix = [1, 0, 0, 0, 1, 0, 0, 0, 1]
            imu = {
                "DeviceFromImu": json.loads(_calibration(SERIAL))["CameraCalibration"][0]["DeviceFromCamera"],
                "Gyroscope": {"RectificationMatrix": matrix, "Offset": {"ConstantOffset": [0, 0, 0]}},
                "Accelerometer": {"RectificationMatrix": matrix, "Offset": {"OffsetAtZeroDegC": [0, 0, 0]}},
            }
            data = {"Device": {"SerialNumber": SERIAL}, "ImuCalibration": imu}
            path = backup / "imu_calibration.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                extract(backup, output, SERIAL)
            imu["Accelerometer"]["Offset"]["OffsetTemperatureCoefficient"] = [0, 0, 0]
            data["Device"]["SerialNumber"] = "other"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                extract(backup, output, SERIAL)
            data["Device"]["SerialNumber"] = SERIAL
            path.write_text(json.dumps(data), encoding="utf-8")
            extract(backup, output, SERIAL)
            self.assertEqual((output / "calibration" / path.name).read_bytes(), path.read_bytes())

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

    def test_extracts_optional_ipd_calibration_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            backup, output = _backup(Path(temporary))
            ipd = {"IPD_MIN": b"510\n", "IPD_MAX": b"+1875\r\n", "IAD_MIN": b"2.5\n", "IAD_MAX": b"16.25"}
            for name, data in ipd.items():
                (backup / name).write_bytes(data)

            extract(backup, output, SERIAL)

            self.assertEqual({path.name: path.read_bytes() for path in (output / "ipd").iterdir()}, ipd)

    def test_rejects_partial_or_implausible_ipd_calibration_before_writing(self):
        complete = {"IPD_MIN": b"510", "IPD_MAX": b"1810", "IAD_MIN": b"2.5", "IAD_MAX": b"16.25"}
        cases = (
            {"IPD_MIN": b"510"},
            {**complete, "IAD_MAX": b"nan"},
            {**complete, "IPD_MIN": b"0.510", "IPD_MAX": b"1.810"},
            {**complete, "IPD_MAX": b"1876"},
            {**complete, "IPD_MIN": b"1810", "IPD_MAX": b"510"},
            {**complete, "IAD_MAX": b"25.1"},
        )
        for values in cases:
            with self.subTest(values=values), tempfile.TemporaryDirectory() as temporary:
                backup, output = _backup(Path(temporary))
                for name, data in values.items():
                    (backup / name).write_bytes(data)
                with self.assertRaises(ValueError):
                    extract(backup, output, SERIAL)
                self.assertEqual(list(output.iterdir()), [])

    def test_rejects_linked_ipd_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            backup, output = _backup(Path(temporary))
            for name, data in {"IPD_MIN": b"510", "IPD_MAX": b"1810", "IAD_MIN": b"2.5", "other": b"16"}.items():
                (backup / name).write_bytes(data)
            try:
                (backup / "IAD_MAX").symlink_to(backup / "other")
            except PermissionError:
                self.skipTest("Creating symbolic links requires extra privileges on this host")
            with self.assertRaises(ValueError):
                extract(backup, output, SERIAL)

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
