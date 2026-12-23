# SPDX-License-Identifier: Unlicense
"""Meta Quest 1's checks for overpressure doctor: .env and the host tools, from overpressure's shared ones."""

from __future__ import annotations

from typing import TYPE_CHECKING

from overpressure.api.v2 import doctor

from . import localconfig

if TYPE_CHECKING:
    from collections.abc import Callable

    from overpressure.api.v2.doctor import Check, Host

NEEDED_FOR = "Meta Quest 1's commands"


def env(_host: Host) -> list[Check]:
    """Return whether .env is there."""
    return [doctor.env_check(needed_for=NEEDED_FOR)]


def tools(host: Host) -> list[Check]:
    """Return whether adb and fastboot are there."""
    return doctor.tool_checks(host, localconfig.load(), needed_for=NEEDED_FOR)


def probes() -> list[Callable[[Host], list[Check]]]:
    """Return the checks, in the order the doctor shows them."""
    return [env, tools]
