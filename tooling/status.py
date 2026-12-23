# SPDX-License-Identifier: Unlicense
"""Identify one Quest 1 using read-only Android platform-tools queries."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from overpressure.api.v2 import android, doctor, usbaccess
from overpressure.api.v2.headset import ABSENT, BOOTLOADER, MAKER, UNKNOWN, Found

if TYPE_CHECKING:
    from .localconfig import Settings

TIMEOUT = 2
ADB_STATES = ("device", "unauthorized", "offline", "recovery", "sideload", "bootloader")
NO_ANSWER = "The device stopped responding. Check the USB connection and try again."
OTHER_MODEL = "The connected device did not identify itself as a Quest 1."


def _read(tool: str, *args: str) -> str:
    """Keep tool output and serials private, including on failure."""
    code, output = doctor.run_tool([android.executable(tool), *args], timeout=TIMEOUT)
    if code or re.search(r"\b(?:FAILED|ERROR)\b", output, re.IGNORECASE):
        raise ValueError(NO_ANSWER)
    return output


def _bootloader(tool: str, serial: str) -> Found:
    def getvar(name: str) -> str:
        return _read(tool, "-s", serial, "getvar", name)

    if android.fastboot_value(getvar("product"), "product") != "monterey":
        return Found(UNKNOWN, note=OTHER_MODEL)

    # Return only known labels. A bootloader can put arbitrary text in a variable.
    facts = [("Connection", "Fastboot")]
    note = ""
    try:
        revision = getvar("model-revision")
        models = re.findall(r"(?m)^[ \t]*(?:\(bootloader\)[ \t]*)?model-revision:[ \t]*([^\r\n]*)", revision)
        if len(models) == 1 and models[0].strip() == "Monterey (pvt-SDC)":
            facts.append(("Board", "PVT (Samsung)"))
    except ValueError:
        note = "Board revision unavailable."
    try:
        slot = android.fastboot_value(getvar("current-slot"), "current-slot")
        if slot in ("a", "b"):
            facts.append(("Current slot", slot.upper()))
    except ValueError:
        note = "Some details are unavailable."
    return Found(BOOTLOADER, system="Quest 1 boot menu", facts=tuple(facts), note=note)


def _android(tool: str, serial: str, state: str) -> Found:
    if state == "unauthorized":
        return Found(UNKNOWN, note="Check the USB debugging prompt inside the headset.")
    if state == "offline":
        return Found(UNKNOWN, note="ADB reports an offline device. Reconnect the cable and try again.")
    if state != "device":
        return Found(UNKNOWN, note="ADB cannot confirm the model in this mode. Try the boot menu.")
    product = _read(tool, "-s", serial, "shell", "getprop", "ro.product.device")
    if product != "monterey":
        return Found(UNKNOWN, note=OTHER_MODEL)
    return Found(MAKER, system="Quest 1 Android", facts=(("Connection", "ADB"),))


def _candidates(settings: Settings) -> list[tuple[str, str, str]]:
    candidates = []
    for name, wanted in settings.targets().items():
        states = ADB_STATES if name == "adb" else ("fastboot",)
        tool = settings.tool(name)
        try:
            output = _read(tool, "devices")
        except ValueError as exc:
            msg = f"Could not run {name} devices. Check platform-tools and the USB connection."
            raise ValueError(msg) from exc
        if usbaccess.listing_denied(output):
            msg = f"Check this computer's USB permissions for {name}."
            raise ValueError(msg)
        # Parse rows separately so duplicate serials still count as two devices.
        for line in output.splitlines():
            for serial, state in android.device_rows(line, states).items():
                if not wanted or wanted == serial:
                    candidates.append((tool, serial, state))

    return candidates


def assess(settings: Settings) -> Found:
    """Check both lists before asking a single, unambiguous device for its model."""
    try:
        candidates = _candidates(settings)
    except ValueError as exc:
        return Found(UNKNOWN, note=str(exc))
    if not candidates:
        selected = settings.adb_serial or settings.fastboot_serial
        note = "Check the configured serial and USB mode." if selected else "Check the cable and USB debugging."
        return Found(ABSENT, note=f"No matching ADB or fastboot device. {note}")
    if len(candidates) != 1:
        return Found(UNKNOWN, note="More than one device matches. Connect just one or select it in .env.")

    tool, serial, state = candidates[0]
    try:
        if state == "fastboot":
            return _bootloader(tool, serial)
        return _android(tool, serial, state)
    except ValueError:
        return Found(UNKNOWN, note=NO_ANSWER)
