# SPDX-License-Identifier: Unlicense
"""Exercise USB identification through the plugin and its command without hardware."""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from devices.monterey.tooling import HEADSET, localconfig
from overpressure.api.v2 import doctor
from overpressure.api.v2.headset import ABSENT, BOOTLOADER, MAKER, UNKNOWN


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.settings = localconfig.Settings()
        self.enterContext(mock.patch.object(localconfig, "load", return_value=self.settings))
        self.run_tool = self.enterContext(mock.patch.object(doctor, "run_tool"))

    def test_fastboot_reads_only_known_fields_from_one_quest(self):
        self.run_tool.side_effect = [
            (0, "List of devices attached"),
            (0, "SERIAL1\tfastboot"),
            (0, "(bootloader) product:monterey\r\nFinished. Total time: 0.01s"),
            (0, "(bootloader) model-revision:Monterey (pvt-SDC)"),
            (0, "current-slot: b"),
        ]
        found = HEADSET.assess()
        self.assertEqual(found.state, BOOTLOADER)
        self.assertEqual(dict(found.facts)["Board"], "PVT (Samsung)")
        self.assertEqual(dict(found.facts)["Current slot"], "B")
        self.assertNotIn("SERIAL1", repr(found))
        self.assertEqual(
            [call.args[0][1:] for call in self.run_tool.call_args_list],
            [
                ["devices"],
                ["devices"],
                *[["-s", "SERIAL1", "getvar", key] for key in ("product", "model-revision", "current-slot")],
            ],
        )

    def test_ambiguous_lists_stop_before_any_device_query(self):
        for adb, fastboot in (
            ("ONE device", "TWO fastboot"),
            ("ONE device\nONE device", ""),
            ("ONE offline\nTWO device", ""),
        ):
            with self.subTest(adb=adb):
                self.run_tool.reset_mock()
                self.run_tool.side_effect = [(0, adb), (0, fastboot)]
                self.assertEqual(HEADSET.assess().state, UNKNOWN)
                self.assertEqual(self.run_tool.call_count, 2)

    def test_pinned_adb_selects_exactly_that_device_and_never_falls_back(self):
        self.settings.adb_serial = "SECOND"
        self.run_tool.side_effect = [(0, "FIRST device\nSECOND device"), (0, "monterey"), (0, "FIRST device")]
        self.assertEqual(HEADSET.assess().state, MAKER)
        self.assertEqual(self.run_tool.call_args.args[0][1:], ["-s", "SECOND", "shell", "getprop", "ro.product.device"])
        self.assertEqual(HEADSET.assess().state, ABSENT)

    def test_unreadable_and_wrong_devices_are_not_identified_as_quests(self):
        for state in ("unauthorized", "offline", "recovery", "no permissions"):
            with self.subTest(state=state):
                self.run_tool.side_effect = [(0, f"ONE {state}"), (0, "")]
                self.assertEqual(HEADSET.assess().state, UNKNOWN)
        self.run_tool.side_effect = [(0, "ONE device"), (0, ""), (0, "hollywood")]
        self.assertEqual(HEADSET.assess().state, UNKNOWN)
        for product in ("product:hollywood", "product:monterey\nproduct:other", "product:monterey\nFAILED"):
            with self.subTest(product=product):
                self.run_tool.side_effect = [(0, ""), (0, "ONE fastboot"), (0, product)]
                self.assertEqual(HEADSET.assess().state, UNKNOWN)

    def test_status_keeps_serials_private_even_on_tool_errors(self):
        self.settings.fastboot_serial = "SERIAL1"
        for code, expected in ((0, 0), (124, 1), (127, 1)):
            with self.subTest(code=code):
                self.run_tool.side_effect = [
                    (code, "SERIAL1 fastboot"),
                    (0, "product:monterey"),
                    (1, "SERIAL1 failed"),
                    (0, "current-slot: a"),
                ]
                out = io.StringIO()
                with redirect_stdout(out), redirect_stderr(out):
                    self.assertEqual(HEADSET.main(["dev", "status"]), expected)
                self.assertNotIn("SERIAL1", out.getvalue())
                if code == 0:
                    self.assertIn("Current slot: A", out.getvalue())

    def test_doctor_needs_only_the_selected_tool(self):
        self.settings.fastboot_serial = "ONE"
        host = doctor.Host(run=mock.Mock(return_value=(0, "fastboot version")))
        checks = [check for probe in HEADSET.dependencies() for check in probe(host)]
        self.assertEqual([check.name for check in doctor.owners(checks)], ["fastboot"])
