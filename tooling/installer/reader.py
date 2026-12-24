# SPDX-License-Identifier: Unlicense
"""Read a bounded set of Monterey files over a temporary USB serial connection."""

from __future__ import annotations

import hashlib
import os
import select
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING

from devices.monterey.tooling.stock import unit
from overpressure.api.v2 import backup, doctor

if TYPE_CHECKING:
    from .boot import Target

LAYOUT = (Path(__file__).resolve().parents[2] / "reader" / "layout.txt").read_text(encoding="ascii").splitlines()
LIMITS = {
    unit.CALIBRATION: unit.CALIBRATION_SIZE_LIMIT,
    **dict.fromkeys(unit.PROXIMITY, 15),
    "wlan_mac.bin": 1024,
    "bt_nv.bin": 128,
}
IPD_LIMITS = dict.fromkeys(unit.IPD, unit.IPD_FILE_LIMIT)
OPTIONAL_LIMITS = IPD_LIMITS | {unit.IMU: unit.CALIBRATION_SIZE_LIMIT}
PRODUCT = "Monterey reader v2"
MAX_LINE = 256
BLOCK = 16384
RETRIES = 3
REPORT = 128 * 1024**2


def partitions(slot: str) -> dict[str, int]:
    """Limit the transfer to the two boot images and active firmware sources."""
    if slot not in ("a", "b"):
        msg = "Invalid capture slot."
        raise ValueError(msg)
    sectors = {label: int(count) for _, label, _, count in map(str.split, LAYOUT)}
    names = ("boot_a", "boot_b", f"modem_{slot}", f"system_{slot}")
    return {f"{name}.img": sectors[name] * 512 for name in names}


def ports() -> set[Path]:
    """Snapshot existing USB serial ports before booting the reader."""
    if sys.platform == "darwin":
        return set(Path("/dev").glob("cu.usbmodem*"))
    if sys.platform == "linux":
        return set(Path("/dev").glob("ttyACM*"))
    msg = "Use Linux or macOS to read the headset over USB."
    raise ValueError(msg)


def _matches(port: Path) -> bool:
    if sys.platform == "darwin":
        code, devices = doctor.run_tool(["/usr/sbin/ioreg", "-p", "IOUSB", "-w0", "-l"], timeout=5)
        return not code and PRODUCT in devices
    for parent in (Path("/sys/class/tty") / port.name).resolve().parents:
        product = parent / "product"
        if product.is_file():
            return product.read_text(encoding="ascii").strip() == PRODUCT
    return False


def _connect(previous: set[Path]) -> int:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        candidates = ports() - previous
        if len(candidates) == 1:
            port = candidates.pop()
            if _matches(port):
                return os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        time.sleep(0.4)
    msg = "No unique Monterey reader appeared over USB. Check the cable and return to fastboot."
    raise TimeoutError(msg)


class Reader:
    """One connection. Always retain bytes beyond the current record for the next one."""

    def __init__(self, fd: int) -> None:
        """Use the already opened USB port in raw mode."""
        self.fd = fd
        self.buffer = bytearray()

    def send(self, command: str) -> None:
        """Send one short command without any shell interpretation."""
        wire = command.encode("ascii") + b"\n"
        if os.write(self.fd, wire) != len(wire):
            msg = "Incomplete USB request."
            raise OSError(msg)

    def _receive(self, timeout: int) -> None:
        if not select.select([self.fd], [], [], timeout)[0]:
            msg = "The headset stopped responding."
            raise TimeoutError(msg)
        data = os.read(self.fd, BLOCK)
        if not data:
            msg = "The headset disconnected during the transfer."
            raise OSError(msg)
        self.buffer.extend(data)

    def _line(self, timeout: int = 15) -> str:
        while b"\n" not in self.buffer and len(self.buffer) <= MAX_LINE:
            self._receive(timeout)
        end = self.buffer.find(b"\n")
        if not 0 <= end <= MAX_LINE:
            msg = "Invalid reader response."
            raise ValueError(msg)
        line = self.buffer[:end].decode("ascii")
        del self.buffer[: end + 1]
        return line

    def inventory(self, slot: str) -> dict[str, int]:
        """Require the tested read-only partition map and bounded factory files."""
        self.send("status")
        if self._line() != "MONTEREY 2 RO" or [self._line() for _ in LAYOUT] != sorted(LAYOUT):
            msg = "The reader could not confirm the read-only Monterey partition layout."
            raise ValueError(msg)
        sizes = {}
        file_limits = LIMITS | OPTIONAL_LIMITS
        while (line := self._line()) != "END":
            kind, name, count = line.split()
            if kind != "file" or name in sizes or not 0 < int(count) <= file_limits.get(name, 0):
                msg = "Unexpected factory file or size."
                raise ValueError(msg)
            sizes[name] = int(count)
        if sizes.keys() - {unit.IMU} not in (LIMITS.keys(), LIMITS.keys() | IPD_LIMITS.keys()):
            msg = "The headset is missing factory files."
            raise ValueError(msg)
        sizes.update(partitions(slot))
        return sizes

    def copy(self, path: Path, size: int) -> dict[str, int | str]:
        """Stream one file, then compare its digest with a fresh read on the headset."""
        self.send(path.name)
        if self._line() != f"FILE {path.name} {size}":
            msg = f"Unexpected record for {path.name}."
            raise ValueError(msg)
        digest = hashlib.sha256()
        left = size
        with path.open("xb") as output:
            while left:
                length = min(left, BLOCK)
                for attempt in range(RETRIES + 1):
                    try:
                        while len(self.buffer) < length:
                            self._receive(2)
                    except TimeoutError:
                        if attempt == RETRIES:
                            raise
                        self.buffer.clear()
                        os.write(self.fd, b"-")
                    else:
                        break
                part = self.buffer[:length]
                del self.buffer[:length]
                os.write(self.fd, b"+")
                output.write(part)
                digest.update(part)
                left -= len(part)
                if left and (size - left) % REPORT == 0:
                    print(f"  {(size - left) // 1024**2} MiB copied", flush=True)
        if self._line(timeout=240) != "SHA256 " + digest.hexdigest():
            msg = f"USB transfer verification failed for {path.name}."
            raise ValueError(msg)
        return {"size": size, "sha256": digest.hexdigest()}


def capture(previous: set[Path], target: Target, folder: Path) -> None:
    """Read the selected headset, then request a return to fastboot on every exit."""
    import tty  # noqa: PLC0415 - POSIX hosts only, after checking the platform

    fd = _connect(previous)
    reader = Reader(fd)
    try:
        tty.setraw(fd)
        time.sleep(0.4)
        sizes = reader.inventory(target.slot)
        files = {}
        for name, size in sizes.items():
            print(f"Reading {name} ({size:,} bytes)", flush=True)
            files[name] = reader.copy(folder / name, size)
            if name == unit.CALIBRATION:
                unit.check_calibration((folder / name).read_bytes(), target.serial)
            if name == unit.IMU:
                unit.check_imu((folder / name).read_bytes(), target.serial)
        unit.ipd_calibration(folder)
        backup.save_new(
            folder / "manifest.json", {"schema": 1, "slot": target.slot, "serial": target.serial, "files": files}
        )
    finally:
        with suppress(OSError):
            reader.send("back")
            time.sleep(0.5)
        os.close(fd)
