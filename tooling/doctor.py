# SPDX-License-Identifier: Unlicense
"""Check the platform tools used by Quest 1 status."""

from __future__ import annotations

from typing import TYPE_CHECKING

from overpressure.api.v2 import doctor

from . import localconfig

if TYPE_CHECKING:
    from overpressure.api.v2.doctor import Check, Host


def tools(host: Host) -> list[Check]:
    """Check only the tools used by the selected USB modes. A settings file is optional."""
    settings = localconfig.load()
    fix = "Run overpressure tools or set MONTEREY_PLATFORM_TOOLS to your platform-tools folder."
    return [
        doctor.version_check(
            host, name, [settings.tool(name), "version" if name == "adb" else "--version"], "Quest 1 USB status", fix
        )
        for name in settings.targets()
    ]
