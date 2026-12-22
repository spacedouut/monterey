# SPDX-License-Identifier: Unlicense
"""The development commands: dev status."""

from __future__ import annotations

import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest import mock

from devices.myheadset.tooling.development import devloop


class StatusTests(unittest.TestCase):
    def test_status_lists_what_adb_sees(self):
        seen = subprocess.CompletedProcess(["adb", "devices"], 0, "List of devices attached\nSERIAL1\tdevice\n", "")
        out = io.StringIO()
        with mock.patch.object(devloop.subprocess, "run", return_value=seen) as run, redirect_stdout(out):
            self.assertEqual(devloop.main(["status"]), 0)
        self.assertEqual(run.call_args.args[0][-1], "devices")
        self.assertIn("SERIAL1\tdevice", out.getvalue())

    def test_status_says_when_adb_is_missing(self):
        with mock.patch.object(devloop.subprocess, "run", side_effect=FileNotFoundError("adb")):
            self.assertEqual(devloop.main(["status"]), 1)


if __name__ == "__main__":
    unittest.main()
