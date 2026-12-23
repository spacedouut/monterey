# SPDX-License-Identifier: Unlicense
"""A USB stream must match the read-only layout, byte count and device digest."""

from __future__ import annotations

import hashlib
import os
import socket
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from devices.monterey.tooling.installer import reader


@unittest.skipUnless(os.name == "posix", "USB serial preparation requires a POSIX host")
class ReaderTests(unittest.TestCase):
    def connected_pair(self) -> tuple[socket.socket, socket.socket]:
        host, device = socket.socketpair()
        self.enterContext(host)
        self.enterContext(device)
        host.settimeout(0)
        device.settimeout(5)
        return host, device

    def test_binary_data_across_blocks_including_a_short_tail(self):
        host, device = self.connected_pair()
        data = bytes(range(256)) * 70 + b"\0\nEND\n"
        digest = hashlib.sha256(data).hexdigest()

        def serve() -> None:
            # A single block exceeds the default macOS socket buffer.
            with device, device.makefile("rb") as requests:
                self.assertEqual(requests.readline(), b"boot_a.img\n")
                device.sendall(f"FILE boot_a.img {len(data)}\n".encode())
                for offset in range(0, len(data), reader.BLOCK):
                    device.sendall(data[offset : offset + reader.BLOCK])
                    self.assertEqual(requests.read(1), b"+")
                device.sendall(f"SHA256 {digest}\n".encode())

        with tempfile.TemporaryDirectory() as temporary, ThreadPoolExecutor(max_workers=1) as pool:
            sender = pool.submit(serve)
            path = Path(temporary) / "boot_a.img"
            result = reader.Reader(host.fileno()).copy(path, len(data))
            sender.result()
            self.assertEqual(result, {"size": len(data), "sha256": digest})
            self.assertEqual(path.read_bytes(), data)

    def test_corrupt_or_truncated_transfers_are_rejected(self):
        for reply in (b"FILE a 2\nx", b"FILE a 2\nxySHA256 wrong\n", b"FILE a 3\nxyz"):
            host, device = self.connected_pair()
            with self.subTest(reply=reply), tempfile.TemporaryDirectory() as temporary:
                device.sendall(reply)
                device.shutdown(socket.SHUT_WR)
                with self.assertRaises((ValueError, OSError)):
                    reader.Reader(host.fileno()).copy(Path(temporary) / "a", 2)

    def test_changed_layout_stops_before_any_file_request(self):
        host, device = self.connected_pair()
        device.sendall(b"MONTEREY 2 RO\n" + b"sda1 wrong 1 2\n" * len(reader.LAYOUT))
        with self.assertRaisesRegex(ValueError, "layout"):
            reader.Reader(host.fileno()).inventory("b")
        self.assertEqual(device.recv(128), b"status\n")
