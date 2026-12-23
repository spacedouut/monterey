# SPDX-License-Identifier: Unlicense
"""A USB stream must match the read-only layout, byte count and device digest."""

from __future__ import annotations

import hashlib
import os
import socket
import tempfile
import unittest
from pathlib import Path

from devices.monterey.tooling.installer import reader


@unittest.skipUnless(os.name == "posix", "USB serial preparation requires a POSIX host")
class ReaderTests(unittest.TestCase):
    def test_binary_data_across_blocks_including_a_short_tail(self):
        data = bytes(range(256)) * 70 + b"\0\nEND\n"
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as temporary:
            host, device = socket.socketpair()
            with host, device:
                device.sendall(f"FILE boot_a.img {len(data)}\n".encode() + data + f"SHA256 {digest}\n".encode())
                path = Path(temporary) / "boot_a.img"
                result = reader.Reader(host.fileno()).copy(path, len(data))
                self.assertEqual(result, {"size": len(data), "sha256": digest})
                self.assertEqual(path.read_bytes(), data)
                self.assertEqual(device.recv(64), b"boot_a.img\n++")

    def test_corrupt_or_truncated_transfers_are_rejected(self):
        for reply in (b"FILE a 2\nx", b"FILE a 2\nxySHA256 wrong\n", b"FILE a 3\nxyz"):
            host, device = socket.socketpair()
            with self.subTest(reply=reply), host, device, tempfile.TemporaryDirectory() as temporary:
                device.sendall(reply)
                device.shutdown(socket.SHUT_WR)
                with self.assertRaises((ValueError, OSError)):
                    reader.Reader(host.fileno()).copy(Path(temporary) / "a", 2)

    def test_changed_layout_stops_before_any_file_request(self):
        host, device = socket.socketpair()
        with host, device:
            device.sendall(b"MONTEREY 2 RO\n" + b"sda1 wrong 1 2\n" * len(reader.LAYOUT))
            with self.assertRaisesRegex(ValueError, "layout"):
                reader.Reader(host.fileno()).inventory("b")
            self.assertEqual(device.recv(128), b"status\n")
