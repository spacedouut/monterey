# SPDX-License-Identifier: Unlicense
"""Meta Quest 1's settings in .env (MONTEREY_ keys; env.example lists them).

What every Qualcomm Android headset names (serials, the EDL backup, the Firehose loader, the tools) is
overpressure's DeviceSettings; the headset adds only its own fields here. Its private files are in its own
folders, backup/monterey/ and assets/monterey/ (CODENAME), so that other headsets share the computer.
"""

from __future__ import annotations

from dataclasses import dataclass

from overpressure.api.v2 import localconfig as _base


@dataclass
class Settings(_base.DeviceSettings):
    """One headset's settings: its serials, its backup and the private files its workflow uses."""

    PREFIX = "MONTEREY_"
    CODENAME = "monterey"  #: its backups and private files in backup/monterey/ and assets/monterey/

    reader_image: str = "assets/reader.img"
    reader_sha256: str = ""
    captures: str = "backup/reader"
    extracted: str = "assets/headsets"

    def targets(self) -> dict[str, str]:
        """Use both tools by default, or only the explicitly selected serials."""
        tools = {"adb": self.adb_serial, "fastboot": self.fastboot_serial}
        return {tool: serial for tool, serial in tools.items() if serial} or tools


def load() -> Settings:
    """Return the settings from .env and the environment."""
    return _base.load(Settings)
