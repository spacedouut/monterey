# SPDX-License-Identifier: Unlicense
"""USB identification and read-only preparation for the original Quest."""

from __future__ import annotations

from typing import TYPE_CHECKING

from overpressure.api.v2.headset import Command, Headset, Info, Step, tools_step

from . import doctor, localconfig, status

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from overpressure.api.v2.doctor import Check, Host
    from overpressure.api.v2.headset import Found


class Monterey(Headset):
    """Meta Quest 1: what overpressure's command line and window know of it."""

    info = Info(
        "monterey",
        "Meta Quest 1",
        "Snapdragon 835 (APQ8998)",
        "Identify your Quest 1 and copy its factory files from the boot menu.",
    )

    def commands(self) -> dict[str, Command]:
        """Expose USB status, preparation and offline extraction."""
        return {
            "dev": Command("development.devloop", "identify a Quest 1 over USB with dev status", headset=("status",)),
            "prepare": Command("installer.prepare", "read and verify the headset files from fastboot", headset=True),
            "extract": Command("installer.prepare", "rebuild the assets from a verified capture", keep=True),
        }

    def steps(self) -> Sequence[Step]:
        """Return the window's steps, in order: the host tools, then what reaches the headset."""
        return (
            tools_step(),
            Step(
                "status",
                "Status",
                "Headset",
                ("dev", "status"),
                "Identify a Quest 1 over ADB or fastboot without changing it.",
            ),
            Step(
                "prepare",
                "Copy headset files",
                "Headset",
                ("prepare",),
                "Start in fastboot to copy firmware and factory settings to your computer.",
            ),
        )

    def assess(self) -> Found:
        """Identify one attached Quest without starting a workflow."""
        return status.assess(localconfig.load())

    def dependencies(self) -> Sequence[Callable[[Host], list[Check]]]:
        """Check the Android platform tools used for USB status."""
        return (doctor.tools,)


HEADSET = Monterey()
