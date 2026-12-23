# SPDX-License-Identifier: Unlicense
"""Check the RAM-boot gate and post-boot slot state without hardware."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import TYPE_CHECKING
from unittest import mock

from devices.monterey.tooling import localconfig
from devices.monterey.tooling.installer import boot
from overpressure.api.v2 import doctor

if TYPE_CHECKING:
    from collections.abc import Callable

SERIAL = "PRIVATE-SERIAL"
GOOD_DEVICE = f"{SERIAL}\tfastboot"


def variables(**changes: str) -> dict[str, str]:
    """Return one plausible PVT fastboot snapshot, with optional changed values."""
    values = {
        "model-revision": "(bootloader) model-revision: Monterey (pvt-SDC)",
        "unlocked": "(bootloader) unlocked: yes",
        "current-slot": "(bootloader) current-slot: b",
        "slot-retry-count:a": "(bootloader) slot-retry-count:a: 7",
        "slot-retry-count:b": "(bootloader) slot-retry-count:b: 6",
        "slot-successful:a": "(bootloader) slot-successful:a: yes",
        "slot-successful:b": "(bootloader) slot-successful:b: no",
        "battery-voltage": "(bootloader) battery-voltage: 4257",
    }
    values.update(changes)
    return values


def device_settings(**changes: str) -> localconfig.Settings:
    """Return settings pinned to a mocked fastboot executable and headset."""
    return localconfig.Settings(platform_tools="/tools", fastboot_serial=SERIAL, **changes)


class BootTests(unittest.TestCase):
    def setUp(self):
        self.settings = device_settings()

    def runner(
        self, listing: str = GOOD_DEVICE, values: dict[str, str] | None = None
    ) -> Callable[[list[str], float], tuple[int, str]]:
        reads = variables() if values is None else values

        def run(argv: list[str], timeout: float) -> tuple[int, str]:
            del timeout
            if argv[-1] == "devices":
                return 0, listing
            if argv[-2] == "getvar":
                return 0, reads[argv[-1]]
            if argv[-2] == "boot":
                return 0, "Starting boot..."
            raise AssertionError

        return run

    def test_inspect_returns_private_serial_and_slot_snapshot(self):
        with mock.patch.object(doctor, "run_tool", side_effect=self.runner()):
            found = boot.inspect(self.settings)

        self.assertEqual(found.slot, "b")
        self.assertEqual((found.retry_a, found.retry_b), (7, 6))
        self.assertEqual((found.successful_a, found.successful_b), (True, False))
        self.assertNotIn(SERIAL, repr(found))
        field_name = "slot"
        with self.assertRaises(FrozenInstanceError):
            setattr(found, field_name, "a")

    def test_inspect_requires_one_selected_fastboot_device(self):
        for listing in ("", f"{GOOD_DEVICE}\nOTHER\tfastboot", f"{GOOD_DEVICE}\n{GOOD_DEVICE}"):
            with self.subTest(listing=listing):
                runner = mock.Mock(return_value=(0, listing))
                with mock.patch.object(doctor, "run_tool", runner), self.assertRaises(ValueError):
                    boot.inspect(self.settings)
                self.assertEqual(runner.call_count, 1)

        runner = mock.Mock(return_value=(0, "OTHER\tfastboot"))
        with mock.patch.object(doctor, "run_tool", runner), self.assertRaises(ValueError) as caught:
            boot.inspect(self.settings)
        self.assertNotIn(SERIAL, str(caught.exception))
        self.assertEqual(runner.call_count, 1)

    def test_inspect_fails_closed_on_identity_unlock_slot_and_voltage(self):
        failures = (
            {"model-revision": "model-revision: Monterey (pvt-B)"},
            {"unlocked": "unlocked: no"},
            {"current-slot": "current-slot: recovery"},
            {"battery-voltage": "battery-voltage: 3599"},
            {"slot-retry-count:a": "slot-retry-count:a: unknown"},
            {"slot-successful:b": "slot-successful:b: unknown"},
            {"slot-successful:a": "FAILED (private output)"},
        )
        for changed in failures:
            with self.subTest(changed=changed):
                found = variables(**changed)
                with (
                    mock.patch.object(doctor, "run_tool", side_effect=self.runner(values=found)),
                    self.assertRaises(ValueError),
                ):
                    boot.inspect(self.settings)

    def test_start_rechecks_target_then_issues_only_fastboot_boot(self):
        calls = []

        def run(argv: list[str], timeout: float) -> tuple[int, str]:
            calls.append((argv, timeout))
            return self.runner()(argv, timeout)

        with mock.patch.object(doctor, "run_tool", side_effect=run):
            target = boot.inspect(self.settings)
            calls.clear()
            image = Path("verified-image.img")
            boot.start(self.settings, target, image)

        fastboot = str(Path(self.settings.tool("fastboot")).resolve())
        self.assertEqual(calls[-1], ([fastboot, "-s", SERIAL, "boot", str(image)], boot.BOOT_TIMEOUT))
        self.assertEqual(sum(argv[-2] == "boot" for argv, _ in calls), 1)

    def test_start_refuses_if_target_state_changes_before_boot(self):
        calls = []
        reads = variables(**{"current-slot": "current-slot: a"})

        def run(argv: list[str], timeout: float) -> tuple[int, str]:
            calls.append(argv)
            del timeout
            if argv[-1] == "devices":
                return 0, GOOD_DEVICE
            if argv[-2] == "getvar":
                return 0, reads[argv[-1]]
            return 0, "Starting boot..."

        with mock.patch.object(doctor, "run_tool", side_effect=self.runner()):
            target = boot.inspect(self.settings)
        with (
            mock.patch.object(doctor, "run_tool", side_effect=run),
            self.assertRaises(ValueError),
        ):
            boot.start(self.settings, target, Path("verified.img"))
        self.assertFalse(any(argv[-2] == "boot" for argv in calls))

    def test_returned_waits_for_same_device_and_checks_the_original_snapshot(self):
        listings = iter(("", GOOD_DEVICE, GOOD_DEVICE))
        base_runner = self.runner()

        def run(argv: list[str], timeout: float) -> tuple[int, str]:
            if argv[-1] == "devices":
                return 0, next(listings)
            return base_runner(argv, timeout)

        target = boot.Target(SERIAL, "b", 7, 6, successful_a=True, successful_b=False)
        with (
            mock.patch.object(doctor, "run_tool", side_effect=run),
            mock.patch.object(boot.time, "sleep"),
        ):
            boot.returned(self.settings, target)

    def test_returned_rejects_changed_slot_counters_or_success_state(self):
        target = boot.Target(SERIAL, "b", 7, 6, successful_a=True, successful_b=False)
        for changed in (
            {"current-slot": "current-slot: a"},
            {"slot-retry-count:a": "slot-retry-count:a: 6"},
            {"slot-successful:b": "slot-successful:b: yes"},
        ):
            with self.subTest(changed=changed):
                reads = variables(**changed)
                runner = mock.Mock(side_effect=self.runner(values=reads))
                with mock.patch.object(doctor, "run_tool", runner), self.assertRaises(ValueError):
                    boot.returned(self.settings, target)
                listings_seen = [call.args[0] for call in runner.call_args_list if call.args[0][-1] == "devices"]
                self.assertEqual(len(listings_seen), 2)

    def test_returned_is_bounded_and_rejects_a_different_device(self):
        target = boot.Target(SERIAL, "b", 7, 6, successful_a=True, successful_b=False)
        with (
            mock.patch.object(doctor, "run_tool", return_value=(0, "")),
            mock.patch.object(boot, "RETURN_TIMEOUT", 0),
            mock.patch.object(boot.time, "monotonic", return_value=10),
            self.assertRaisesRegex(ValueError, "did not return"),
        ):
            boot.returned(self.settings, target)

        with (
            mock.patch.object(doctor, "run_tool", return_value=(0, "OTHER\tfastboot")),
            self.assertRaisesRegex(ValueError, "different device"),
        ):
            boot.returned(self.settings, target)

    def test_command_failure_does_not_echo_private_output(self):
        with (
            mock.patch.object(doctor, "run_tool", return_value=(1, f"FAILED: {SERIAL}")),
            self.assertRaises(ValueError) as caught,
        ):
            boot.inspect(self.settings)
        self.assertNotIn(SERIAL, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
