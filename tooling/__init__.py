# SPDX-License-Identifier: Unlicense
"""Host checks and USB status for the original Meta Quest."""

from __future__ import annotations

from typing import TYPE_CHECKING

from overpressure.api.v2.headset import Command, Headset, Info, Step, tools_step

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from overpressure.api.v2.doctor import Check, Host


class Monterey(Headset):
    """Meta Quest 1: what overpressure's command line and window know of it."""

    info = Info("monterey", "Meta Quest 1", "Snapdragon 835 (APQ8998)", "Check the USB connection to your Quest 1.")

    def commands(self) -> dict[str, Command]:
        """Return the command line: overpressure --device monterey dev status."""
        return {"dev": Command("development.devloop", "the development commands: dev status")}

    def steps(self) -> Sequence[Step]:
        """Return the window's steps, in order: the host tools, then what reaches the headset."""
        return (
            tools_step(),
            Step("status", "Status", "Headset", ("dev", "status"), "What this computer sees of the headset on USB."),
        )

    def dependencies(self) -> Sequence[Callable[[Host], list[Check]]]:
        """Return the doctor's checks: .env and the host tools (tooling/doctor.py)."""
        from .doctor import probes  # noqa: PLC0415  # doctor imports this package: a top-level import is circular

        return probes()


HEADSET = Monterey()
