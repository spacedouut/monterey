# SPDX-License-Identifier: Unlicense
"""Extract verified per-headset calibration and addresses from a backup."""

from __future__ import annotations

import json
import math
import re
import stat
from typing import TYPE_CHECKING, TypeGuard

if TYPE_CHECKING:
    from pathlib import Path

CALIBRATION = "camera_calibration_v2.json"
IMU = "imu_calibration.json"
PROXIMITY = (
    "PROX_PS_CAL_VERSION",
    "PROX_PS_CANC",
    "PROX_PS_THDL",
    "PROX_PS_THDH",
)
IPD = ("IPD_MIN", "IPD_MAX", "IAD_MIN", "IAD_MAX")
IPD_FILE_LIMIT = 32
BT_SIZE = 9
_CAMERA_IDS = {"0", "1", "2", "3"}
_CAMERA_WIDTH = 640
_CAMERA_HEIGHT = 480
CALIBRATION_SIZE_LIMIT = 1024 * 1024
_PROXIMITY_FILE_LIMIT = 15
_U16_MAX = 65535
_VERSION_MAX = 255
_ROTATION_TOLERANCE = 1e-4
# The PM8998 input measures up to 1875 mV. IAD gives lens travel in mm.
_IPD_MV_MIN = 1
_IPD_MV_MAX = 1875
_IAD_MM_MIN = 0.1
_IAD_MM_MAX = 25
_IPD_NUMBER = re.compile(rb"\+?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\r?\n?\Z")


class _InvalidUnitDataError(ValueError):
    """A source backup or destination did not meet the unit data contract."""

    def __init__(self) -> None:
        """Give a safe explanation without including device values."""
        super().__init__(
            "Check that the factory calibration, optional IPD calibration and radio addresses are complete."
        )


def _read(backup_dir: Path, name: str, limit: int) -> bytes:
    """Read one bounded backup file without exposing its path or contents in errors."""
    try:
        with (backup_dir / name).open("rb") as source:
            data = source.read(limit + 1)
    except OSError:
        raise _InvalidUnitDataError from None
    if len(data) > limit:
        raise _InvalidUnitDataError
    return data


def _finite_number(value: object) -> bool:
    if type(value) is int:
        try:
            return math.isfinite(value)
        except OverflowError:
            return False
    return type(value) is float and math.isfinite(value)


def _numbers(values: object, count: int) -> TypeGuard[list[int | float]]:
    return isinstance(values, list) and len(values) == count and all(_finite_number(value) for value in values)


def _check_transform(matrix: object) -> None:
    if not _numbers(matrix, 16) or matrix[-4:] != [0, 0, 0, 1]:
        raise _InvalidUnitDataError
    rows = [matrix[index : index + 3] for index in (0, 4, 8)]
    for i, row in enumerate(rows):
        for j, other in enumerate(rows):
            dot = sum(x * y for x, y in zip(row, other, strict=True))
            if abs(dot - int(i == j)) > _ROTATION_TOLERANCE:
                raise _InvalidUnitDataError
    a, b, c = rows
    determinant = sum(a[i] * (b[i - 2] * c[i - 1] - b[i - 1] * c[i - 2]) for i in range(3))
    if abs(determinant - 1) > _ROTATION_TOLERANCE:
        raise _InvalidUnitDataError


def _check_camera(camera: object) -> None:
    if not isinstance(camera, dict):
        raise _InvalidUnitDataError
    projection = camera.get("Projection")
    lens = camera.get("Distortion")
    if not isinstance(projection, dict) or not isinstance(lens, dict):
        raise _InvalidUnitDataError
    params = projection.get("Coefficients")
    distortion = lens.get("Coefficients")
    if (
        camera.get("SensorType") != "OV7251"
        or camera.get("ImageSize") != [_CAMERA_WIDTH, _CAMERA_HEIGHT]
        or projection.get("Model") != "PinholeSymmetric"
        or not _numbers(params, 3)
        or params[0] <= 0
        or not 0 <= params[1] < _CAMERA_WIDTH
        or not 0 <= params[2] < _CAMERA_HEIGHT
        or lens.get("Model") != "Fisheye62"
        or not _numbers(distortion, 8)
    ):
        raise _InvalidUnitDataError
    _check_transform(camera.get("DeviceFromCamera"))


def check_calibration(data: bytes, serial: str) -> None:
    """Apply the validation used by the Monterey camera calibration fetcher."""
    if len(data) > CALIBRATION_SIZE_LIMIT:
        raise _InvalidUnitDataError
    try:
        document = json.loads(data)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise _InvalidUnitDataError from None

    if not isinstance(document, dict):
        raise _InvalidUnitDataError
    device = document.get("Device")
    metadata = document.get("Metadata")
    cameras = document.get("CameraCalibration")
    if (
        not isinstance(device, dict)
        or device.get("SerialNumber") != serial
        or not isinstance(metadata, dict)
        or metadata.get("Source") != "Factory"
        or not isinstance(cameras, list)
        or len(cameras) != len(_CAMERA_IDS)
    ):
        raise _InvalidUnitDataError
    camera_ids = [camera.get("Id") if isinstance(camera, dict) else None for camera in cameras]
    if not all(isinstance(camera_id, str) for camera_id in camera_ids) or set(camera_ids) != _CAMERA_IDS:
        raise _InvalidUnitDataError
    for camera in cameras:
        _check_camera(camera)


def check_imu(data: bytes, serial: str) -> None:
    """Require factory inertial measurements for this headset, allowing an empty sensor label."""
    if len(data) > CALIBRATION_SIZE_LIMIT:
        raise _InvalidUnitDataError
    try:
        document = json.loads(data)
        if document["Device"]["SerialNumber"] != serial:
            raise _InvalidUnitDataError
        imu = document["ImuCalibration"]
        _check_transform(imu["DeviceFromImu"])
        for sensor, fields in (
            ("Gyroscope", ("ConstantOffset",)),
            ("Accelerometer", ("OffsetAtZeroDegC", "OffsetTemperatureCoefficient")),
        ):
            measurement = imu[sensor]
            if not _numbers(measurement["RectificationMatrix"], 9):
                raise _InvalidUnitDataError
            if not all(_numbers(measurement["Offset"][key], 3) for key in fields):
                raise _InvalidUnitDataError
    except (KeyError, TypeError, ValueError, RecursionError):
        raise _InvalidUnitDataError from None


def _proximity_value(data: bytes) -> int:
    """Parse one decimal u16 exactly as the kernel's kstrtou16(base 10) path does."""
    if not data or len(data) > _PROXIMITY_FILE_LIMIT or b"\0" in data or re.fullmatch(rb"\+?[0-9]+\n?", data) is None:
        raise _InvalidUnitDataError
    value = int(data.removesuffix(b"\n"), 10)
    if value > _U16_MAX:
        raise _InvalidUnitDataError
    return value


def _addresses(folder: Path) -> dict[str, bytes]:
    """Decode Horizon's WLAN text file and the little-endian Bluetooth NV record."""
    wlan = _read(folder, "wlan_mac.bin", 1024)
    match = re.fullmatch(rb"Intf0MacAddress=([0-9A-Fa-f]{12})\r?\nEND\r?\n?", wlan)
    bt = _read(folder, "bt_nv.bin", BT_SIZE)
    if not match or len(bt) != BT_SIZE or not bt.startswith(b"\x01\x01\x06"):
        raise _InvalidUnitDataError
    wifi = bytes.fromhex(match[1].decode("ascii"))
    bluetooth = bt[3:][::-1]
    if wifi == bluetooth or any(addr[0] & 1 or not any(addr) for addr in (wifi, bluetooth)):
        raise _InvalidUnitDataError
    return {
        "wifi_mac": wifi.hex(":").encode("ascii") + b"\n",
        "bt_mac": bluetooth.hex(":").encode("ascii") + b"\n",
    }


def ipd_calibration(folder: Path) -> dict[str, bytes] | None:
    """Read an optional, complete set of plain files without following links."""
    present = {}
    for name in IPD:
        path = folder / name
        try:
            metadata = path.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            raise _InvalidUnitDataError from None
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise _InvalidUnitDataError
        present[name] = _read(folder, name, IPD_FILE_LIMIT)
    if not present:
        return None
    if set(present) != set(IPD):
        raise _InvalidUnitDataError
    if not all(_IPD_NUMBER.fullmatch(data) for data in present.values()):
        raise _InvalidUnitDataError
    values = {name: float(data) for name, data in present.items()}
    if not (
        _IPD_MV_MIN <= values["IPD_MIN"] < values["IPD_MAX"] <= _IPD_MV_MAX
        and _IAD_MM_MIN <= values["IAD_MIN"] < values["IAD_MAX"] <= _IAD_MM_MAX
    ):
        raise _InvalidUnitDataError
    return present


def _imu_calibration(folder: Path, serial: str) -> bytes | None:
    """Allow older captures without motion calibration, and validate new ones."""
    try:
        metadata = (folder / IMU).lstat()
    except FileNotFoundError:
        return None
    except OSError:
        raise _InvalidUnitDataError from None
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise _InvalidUnitDataError
    data = _read(folder, IMU, CALIBRATION_SIZE_LIMIT)
    check_imu(data, serial)
    return data


def extract(backup_dir: Path, output: Path, serial: str) -> None:
    """Check all per-device settings before writing any of them to the new private folder."""
    if not serial:
        raise _InvalidUnitDataError

    calibration = _read(backup_dir, CALIBRATION, CALIBRATION_SIZE_LIMIT)
    check_calibration(calibration, serial)

    imu = _imu_calibration(backup_dir, serial)

    proximity: dict[str, bytes] = {}
    values: dict[str, int] = {}
    for name in PROXIMITY:
        data = _read(backup_dir, name, _PROXIMITY_FILE_LIMIT)
        proximity[name] = data
        values[name] = _proximity_value(data)
    if values["PROX_PS_CAL_VERSION"] > _VERSION_MAX or values["PROX_PS_THDH"] <= values["PROX_PS_THDL"]:
        raise _InvalidUnitDataError

    macs = _addresses(backup_dir)
    ipd = ipd_calibration(backup_dir)

    try:
        calibration_dir = output / "calibration"
        proximity_dir = output / "proximity"
        calibration_dir.mkdir(mode=0o700)
        proximity_dir.mkdir(mode=0o700)
        with (calibration_dir / CALIBRATION).open("xb") as destination:
            destination.write(calibration)
        if imu is not None:
            with (calibration_dir / IMU).open("xb") as destination:
                destination.write(imu)
        for name, data in proximity.items():
            with (proximity_dir / name).open("xb") as destination:
                destination.write(data)
        if ipd is not None:
            ipd_dir = output / "ipd"
            ipd_dir.mkdir(mode=0o700)
            for name, data in ipd.items():
                with (ipd_dir / name).open("xb") as destination:
                    destination.write(data)
        for name, data in macs.items():
            with (output / name).open("xb") as destination:
                destination.write(data)
    except OSError:
        raise _InvalidUnitDataError from None
