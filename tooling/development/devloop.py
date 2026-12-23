# SPDX-License-Identifier: Unlicense
"""Read-only developer commands for the Meta Quest 1."""

from __future__ import annotations

import argparse

from devices.monterey.tooling import HEADSET
from overpressure.api.v2.headset import BOOTLOADER, MAKER


def main(argv: list[str]) -> int:
    """Report the same USB assessment as the window, without raw device identifiers."""
    parser = argparse.ArgumentParser(prog="overpressure --device monterey dev")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="identify a Quest 1 over ADB or fastboot")
    parser.parse_args(argv)
    found = HEADSET.assess()
    if found.system:
        print(found.system)
    for label, value in found.facts:
        print(f"{label}: {value}")
    if found.note:
        print(found.note)
    return 0 if found.state in (MAKER, BOOTLOADER) else 1
