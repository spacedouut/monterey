# SPDX-License-Identifier: Unlicense
"""Read the headset from fastboot and prepare private Linux assets."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from devices.monterey.tooling import localconfig
from devices.monterey.tooling.stock import firmware, unit
from overpressure.api.v2 import assets, backup

from . import boot, reader

if TYPE_CHECKING:
    from collections.abc import Generator

FREE_SPACE = 3 * 1024**3


@contextmanager
def _stage(parent: Path) -> Generator[Path]:
    """Only publish complete sets. Keep earlier successful captures intact."""
    parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as temporary:
        stage = Path(temporary) / "files"
        stage.mkdir(mode=0o700)
        yield stage


def read_headset(settings: localconfig.Settings) -> Path:
    """Boot a private copy of the checked image and verify the capture back in fastboot."""
    if not settings.reader_sha256:
        msg = "Set MONTEREY_READER_SHA256 to the checksum printed by reader/build.sh before starting."
        raise ValueError(msg)
    image = settings.path("reader_image")
    root = settings.path("captures")
    with _stage(root) as stage:
        if shutil.disk_usage(stage).free < FREE_SPACE:
            msg = "Free at least 3 GiB on the backup drive before reading the headset."
            raise ValueError(msg)
        checked = stage.parent / "reader.img"
        shutil.copyfile(image, checked)
        if backup.digest(checked)["sha256"] != settings.reader_sha256.lower():
            msg = "The RAM reader does not match MONTEREY_READER_SHA256. Check the image and build log."
            raise ValueError(msg)
        target = boot.inspect(settings)
        previous = reader.ports()
        print("Starting the temporary reader. Keep the cable connected.", flush=True)
        boot.start(settings, target, checked)
        try:
            reader.capture(previous, target, stage)
        finally:
            boot.returned(settings, target)
        print("Back in fastboot with the same slot and boot counters. Verifying the files.", flush=True)
        backup.verified_backup(stage)
        result = root / ("capture-" + stage.parent.name)
        stage.rename(result)
    print(f"Saved the headset files in {result}", flush=True)
    return result


def extract(settings: localconfig.Settings, folder: Path) -> Path:
    """Rebuild from a complete, verified capture without using USB."""
    if folder.is_symlink() or not folder.is_dir():
        msg = "The capture is not a plain folder."
        raise ValueError(msg)
    if (folder / "manifest.json").is_symlink():
        msg = "The capture manifest must not be a link."
        raise ValueError(msg)
    record = backup.verified_backup(folder)
    slot = record.get("slot", "")
    serial = record.get("serial")
    expected = reader.partitions(slot)
    selected = settings.fastboot_serial or settings.adb_serial
    files = record["files"]
    required = expected.keys() | reader.LIMITS.keys()
    with_ipd = required | reader.IPD_LIMITS.keys()
    if (
        not isinstance(serial, str)
        or not serial
        or (selected and selected != serial)
        or files.keys() - {unit.IMU} not in (required, with_ipd)
        or any((folder / name).is_symlink() for name in files)
        or any(
            (folder / name).exists() or (folder / name).is_symlink()
            for name in reader.OPTIONAL_LIMITS.keys() - files.keys()
        )
        or any(files[name]["size"] != size for name, size in expected.items())
        or any(files[name]["size"] > limit for name, limit in reader.LIMITS.items())
        or any(files[name]["size"] > limit for name, limit in reader.OPTIONAL_LIMITS.items() if name in files)
    ):
        msg = "The capture is incomplete or belongs to another headset."
        raise ValueError(msg)
    root = settings.path("extracted")
    with _stage(root) as stage:
        unit.extract(folder, stage, serial)
        fw = stage / "firmware"
        fw.mkdir(mode=0o700)
        firmware.extract(folder, fw, slot)
        count = assets.write_manifest(stage, None, {"capture": backup.digest(folder / "manifest.json")["sha256"]})
        result = root / ("assets-" + stage.parent.name)
        stage.rename(result)
    print(f"Prepared {count} files in {result}")
    return result


def main(argv: list[str]) -> int:
    """Run the window's prepare step or extract a saved capture offline."""
    offline = argv[:1] == ["extract"]
    parser = argparse.ArgumentParser(prog="overpressure --device monterey " + ("extract" if offline else "prepare"))
    if offline:
        parser.add_argument("capture", type=Path)
    args = parser.parse_args(argv[1:] if offline else argv)
    try:
        settings = localconfig.load()
        folder = args.capture if offline else read_headset(settings)
        extract(settings, folder)
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Could not prepare Quest files. {exc}", file=sys.stderr)
        return 1
    return 0
