# SPDX-License-Identifier: Unlicense
"""The headset as overpressure sees it: its identity, the interface it is made for, its commands and steps."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from devices.myheadset.tooling import HEADSET, localconfig
from overpressure.api.v2.headset import discover

ROOT = Path(__file__).resolve().parents[1]


class HeadsetTests(unittest.TestCase):
    def test_it_is_the_headset_its_headset_json_names(self):
        manifest = json.loads((ROOT / "headset.json").read_text(encoding="utf-8"))
        self.assertEqual(HEADSET.info.codename, manifest["codename"])
        self.assertEqual(HEADSET.info.name, manifest["name"])

    def test_its_install_builds_steamos_and_asks_nothing_about_it(self):
        self.assertEqual([f.key for f in HEADSET.flavours()], ["steamos"])  # headset.json's flavours

    def test_this_overpressure_runs_it(self):
        registry = discover()
        self.assertNotIn("myheadset", registry.refused)
        self.assertIn("myheadset", registry.headsets)

    def test_its_private_files_are_in_its_own_folders(self):
        settings = localconfig.Settings()
        for place in (settings.identity, settings.backup, settings.loader):
            self.assertTrue(place.startswith(("backup/myheadset/", "assets/myheadset/")), place)

    def test_every_command_and_step_has_its_module(self):
        commands = HEADSET.commands()
        for word, command in commands.items():
            module = ROOT / "tooling" / Path(*command.module.split("."))
            self.assertTrue(module.with_suffix(".py").is_file(), word)
        for step in HEADSET.steps():
            if not step.script:
                self.assertIn(step.argv[0], [*commands, "tools"], step.key)


if __name__ == "__main__":
    unittest.main()
