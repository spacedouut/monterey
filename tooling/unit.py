# SPDX-License-Identifier: Unlicense
"""Extract verified per-headset calibration and addresses from a backup."""

from __future__ import annotations

import json
import math
import re
from typing import TYPE_CHECKING, TypeGuard

if TYPE_CHECKING:
    from pathlib import Path

CALIBRATION = "camera_calibration_v2.json"
PROXIMITY = (
    "PROX_PS_CAL_VERSION",
    "PROX_PS_CANC",
    "PROX_PS_THDL",
    "PROX_PS_THDH",
)
OPTIONAL_MACS = ("wifi_mac", "bt_mac")
_CAMERA_IDS = {"0", "1", "2", "3"}
_CAMERA_WIDTH = 640
_CAMERA_HEIGHT = 480
_CALIBRATION_SIZE_LIMIT = 1024 * 1024
_PROXIMITY_FILE_LIMIT = 15
_U16_MAX = 65535
_VERSION_MAX = 255
_ROTATION_TOLERANCE = 1e-4


class _InvalidUnitDataError(ValueError):
    """A source backup or destination did not meet the unit data contract."""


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


def _check_calibration(data: bytes, serial: str) -> None:
    """Apply the validation used by the Monterey camera calibration fetcher."""
    if len(data) > _CALIBRATION_SIZE_LIMIT:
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


def _proximity_value(data: bytes) -> int:
    """Parse one decimal u16 exactly as the kernel's kstrtou16(base 10) path does."""
    if not data or len(data) > _PROXIMITY_FILE_LIMIT or b"\0" in data or re.fullmatch(rb"\+?[0-9]+\n?", data) is None:
        raise _InvalidUnitDataError
    value = int(data.removesuffix(b"\n"), 10)
    if value > _U16_MAX:
        raise _InvalidUnitDataError
    return value


def _optional_file(backup_dir: Path, name: str, limit: int) -> bytes | None:
    path = backup_dir / name
    try:
        path.lstat()
    except FileNotFoundError:
        return None
    except OSError:
        raise _InvalidUnitDataError from None
    return _read(backup_dir, name, limit)


def _check_mac(data: bytes) -> None:
    if re.fullmatch(rb"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?:\r?\n)?", data) is None:
        raise _InvalidUnitDataError


def extract(backup_dir: Path, output: Path, serial: str) -> None:
    """Copy validated per-device data into the caller's new private output directory.

    All required source files must be present. Camera calibration must match ``serial`` and be factory data;
    proximity values must satisfy the Monterey kernel's parser and range checks. ``wifi_mac`` and ``bt_mac`` are
    copied only when present and valid. Validation completes before any output is created.
    """
    if not serial:
        raise _InvalidUnitDataError

    calibration = _read(backup_dir, CALIBRATION, _CALIBRATION_SIZE_LIMIT)
    _check_calibration(calibration, serial)

    proximity: dict[str, bytes] = {}
    values: dict[str, int] = {}
    for name in PROXIMITY:
        data = _read(backup_dir, name, _PROXIMITY_FILE_LIMIT)
        proximity[name] = data
        values[name] = _proximity_value(data)
    if values["PROX_PS_CAL_VERSION"] > _VERSION_MAX or values["PROX_PS_THDH"] <= values["PROX_PS_THDL"]:
        raise _InvalidUnitDataError

    macs: dict[str, bytes] = {}
    for name in OPTIONAL_MACS:
        data = _optional_file(backup_dir, name, 19)
        if data is not None:
            _check_mac(data)
            macs[name] = data

    try:
        calibration_dir = output / "calibration"
        proximity_dir = output / "proximity"
        calibration_dir.mkdir(mode=0o700)
        proximity_dir.mkdir(mode=0o700)
        with (calibration_dir / CALIBRATION).open("xb") as destination:
            destination.write(calibration)
        for name, data in proximity.items():
            with (proximity_dir / name).open("xb") as destination:
                destination.write(data)
        for name, data in macs.items():
            with (output / name).open("xb") as destination:
                destination.write(data)
    except OSError:
        raise _InvalidUnitDataError from None
