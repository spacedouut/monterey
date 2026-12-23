# SPDX-License-Identifier: Unlicense
"""Host checks and USB status for the original Meta Quest."""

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

    info = Info("monterey", "Meta Quest 1", "Snapdragon 835 (APQ8998)", "Check the USB connection to your Quest 1.")

    def commands(self) -> dict[str, Command]:
        """Return the command line: overpressure --device monterey dev status."""
        return {
            "dev": Command("development.devloop", "identify a Quest 1 over USB with dev status", headset=("status",))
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
        )

    def assess(self) -> Found:
        """Identify one attached Quest without starting a workflow."""
        return status.assess(localconfig.load())

    def dependencies(self) -> Sequence[Callable[[Host], list[Check]]]:
        """Check the Android platform tools used for USB status."""
        return (doctor.tools,)


HEADSET = Monterey()
