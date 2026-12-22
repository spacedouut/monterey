# SPDX-License-Identifier: Unlicense
"""My Headset's host tooling: HEADSET, its commands, the window's steps and its doctor checks.

overpressure loads HEADSET from here (docs/develop/adding-a-headset.md in overpressure). The template's one command,
dev status (development/devloop.py), shows how a command and a window step reach the headset; the headset's own
workflow replaces it: its images, its installer (install_plan, workflows, questions), its look at the headset on USB
(assess), its backup (backup_set) and its logs (support_files), each in the folder of its role (development/,
installer/, stock/), as the PICO 4's are.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from overpressure.api.v2.headset import Command, Headset, Info, Step, tools_step

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from overpressure.api.v2.doctor import Check, Host


class MyHeadset(Headset):
    """My Headset: what overpressure's command line and window know of it."""

    info = Info("myheadset", "My Headset", "My SoC", "the approach in one line, for Advanced mode's header")

    def commands(self) -> dict[str, Command]:
        """Return the command line: overpressure --device myheadset dev status."""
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


HEADSET = MyHeadset()
