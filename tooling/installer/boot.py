# SPDX-License-Identifier: Unlicense
"""RAM-boot a verified Quest 1 image from fastboot and check its return."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from overpressure.api.v2 import android, doctor

if TYPE_CHECKING:
    from pathlib import Path

    from devices.monterey.tooling.localconfig import Settings

DEVICE_TIMEOUT = 5
GETVAR_TIMEOUT = 5
BOOT_TIMEOUT = 180
RETURN_TIMEOUT = 35
RETURN_INTERVAL = 1
MIN_BATTERY_MV = 3600

_GETVARS = (
    "model-revision",
    "unlocked",
    "current-slot",
    "slot-retry-count:a",
    "slot-retry-count:b",
    "slot-successful:a",
    "slot-successful:b",
    "battery-voltage",
)
_MODEL = "Monterey (pvt-SDC)"
_DEVICE_ROW_FIELDS = 2
_MODEL_LINE = re.compile(r"(?m)^[ \t]*(?:\(bootloader\)[ \t]*)?model-revision:[ \t]*(.*?)[ \t]*\r?$")
_FAILED = re.compile(r"\b(?:FAILED|ERROR)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Target:
    """The selected headset and its slot state before a RAM boot."""

    serial: str = field(repr=False)
    slot: str
    retry_a: int
    retry_b: int
    successful_a: bool
    successful_b: bool

    def __post_init__(self) -> None:
        """Keep manually constructed targets safe to use for a fastboot command."""
        if not self.serial:
            msg = "A fastboot serial is required."
            raise ValueError(msg)
        if self.slot not in ("a", "b"):
            msg = "The current fastboot slot must be a or b."
            raise ValueError(msg)
        if min(self.retry_a, self.retry_b) < 0:
            msg = "Fastboot slot retry counts must be nonnegative."
            raise ValueError(msg)


def _run(tool: str, argv: list[str], timeout: float) -> str:
    """Run one fastboot command without exposing its output or arguments on failure."""
    code, output = doctor.run_tool([android.executable(tool), *argv], timeout=timeout)
    if code or _FAILED.search(output):
        msg = "Fastboot did not answer reliably. Check the USB connection and try again."
        raise ValueError(msg)
    return output


def _device_rows(output: str) -> list[str]:
    """Return each fastboot serial in listing order, preserving duplicate rows."""
    rows = []
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= _DEVICE_ROW_FIELDS and fields[1] == "fastboot":
            rows.append(fields[0])
    return rows


def _selected_serial(settings: Settings, rows: list[str]) -> str:
    """Require one fastboot device and honor the configured selection, if present."""
    if len(rows) != 1:
        msg = "Connect exactly one headset in fastboot and try again."
        raise ValueError(msg)
    selected = settings.fastboot_serial or settings.adb_serial
    if selected and rows[0] != selected:
        msg = "The fastboot device does not match the configured serial. Check the USB connection."
        raise ValueError(msg)
    return rows[0]


def _getvar(tool: str, serial: str, name: str) -> str:
    """Read one variable from the selected device, keeping fastboot output private."""
    return _run(tool, ["-s", serial, "getvar", name], GETVAR_TIMEOUT)


def _single_value(output: str, name: str) -> str:
    """Parse one fastboot variable and turn malformed responses into a private error."""
    try:
        return android.fastboot_value(output, name)
    except ValueError as exc:
        msg = f"Fastboot did not return one valid {name} value."
        raise ValueError(msg) from exc


def _model_revision(output: str) -> str:
    """Read the entire model revision, which contains spaces."""
    values = _MODEL_LINE.findall(output)
    if len(values) != 1:
        msg = "Fastboot did not return one valid model revision."
        raise ValueError(msg)
    return values[0].strip()


def _boolean(output: str, name: str) -> bool:
    value = _single_value(output, name).lower()
    if value in ("yes", "true", "1"):
        return True
    if value in ("no", "false", "0"):
        return False
    msg = f"Fastboot returned an invalid {name} value."
    raise ValueError(msg)


def _count(output: str, name: str) -> int:
    value = _single_value(output, name)
    if not value.isdecimal():
        msg = f"Fastboot returned an invalid {name} value."
        raise ValueError(msg)
    return int(value)


def _battery_voltage(output: str) -> int:
    value = _single_value(output, "battery-voltage")
    if not value.isdecimal():
        msg = "Fastboot returned an invalid battery voltage."
        raise ValueError(msg)
    voltage = int(value)
    if voltage < MIN_BATTERY_MV:
        msg = f"The headset battery must be at least {MIN_BATTERY_MV} mV before RAM boot."
        raise ValueError(msg)
    return voltage


def _inspect(settings: Settings) -> Target:
    tool = settings.tool("fastboot")
    rows = _device_rows(_run(tool, ["devices"], DEVICE_TIMEOUT))
    serial = _selected_serial(settings, rows)
    values = {name: _getvar(tool, serial, name) for name in _GETVARS}

    if _model_revision(values["model-revision"]) != _MODEL:
        msg = "The selected device is not a Monterey PVT headset."
        raise ValueError(msg)
    if not _boolean(values["unlocked"], "unlocked"):
        msg = "The Monterey bootloader must be unlocked before RAM boot."
        raise ValueError(msg)

    slot = _single_value(values["current-slot"], "current-slot").lower()
    if slot not in ("a", "b"):
        msg = "Fastboot did not report a current slot of a or b."
        raise ValueError(msg)

    _battery_voltage(values["battery-voltage"])
    return Target(
        serial=serial,
        slot=slot,
        retry_a=_count(values["slot-retry-count:a"], "slot-retry-count:a"),
        retry_b=_count(values["slot-retry-count:b"], "slot-retry-count:b"),
        successful_a=_boolean(values["slot-successful:a"], "slot-successful:a"),
        successful_b=_boolean(values["slot-successful:b"], "slot-successful:b"),
    )


def inspect(settings: Settings) -> Target:
    """Identify one unlocked Monterey PVT headset and record its slot state."""
    return _inspect(settings)


def start(settings: Settings, target: Target, image: Path) -> None:
    """Recheck the selected headset, then ask fastboot to boot the verified image from RAM."""
    if _inspect(settings) != target:
        msg = "The selected headset or its slot state changed after inspection. Inspect it again before booting."
        raise ValueError(msg)

    _run(
        settings.tool("fastboot"),
        ["-s", target.serial, "boot", str(image)],
        BOOT_TIMEOUT,
    )


def _wait_for_device(settings: Settings, target: Target) -> None:
    tool = settings.tool("fastboot")
    deadline = time.monotonic() + RETURN_TIMEOUT
    while True:
        rows = _device_rows(_run(tool, ["devices"], DEVICE_TIMEOUT))
        if len(rows) > 1:
            msg = "More than one headset appeared in fastboot after the RAM boot."
            raise ValueError(msg)
        if rows:
            if rows[0] != target.serial:
                msg = "A different device appeared in fastboot after the RAM boot."
                raise ValueError(msg)
            return
        if time.monotonic() >= deadline:
            msg = "The headset did not return to fastboot in time."
            raise ValueError(msg)
        time.sleep(min(RETURN_INTERVAL, max(0, deadline - time.monotonic())))


def returned(settings: Settings, target: Target) -> None:
    """Wait for the same device to return, then verify its model, unlock and slot state."""
    _wait_for_device(settings, target)
    if _inspect(settings) != target:
        msg = "The headset's model, unlock state, current slot or slot counters changed during RAM boot."
        raise ValueError(msg)
