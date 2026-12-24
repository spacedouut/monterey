# SPDX-License-Identifier: Unlicense
"""Read the Quest files from the selected Horizon system and modem images."""

from __future__ import annotations

from typing import TYPE_CHECKING

from overpressure.api.v2 import assets

if TYPE_CHECKING:
    from pathlib import Path

# Horizon on PVT-SDC keeps both Bluetooth files in system. The partition
# labelled bluetooth is empty. Keep the Android camera libraries separate
# from Linux firmware. They are useful for reference and are never executed.
_SYSTEM = {
    **{f"audio/adsp.b{i:02}": f"firmware/adsp.b{i:02}" for i in (0, 1, 2, 3, 4, 5, 6, 8, 9, 11)},
    "audio/adsp.mdt": "firmware/adsp.mdt",
    "audio/CM710X.bin": "firmware/CM710X.bin",
    "gpu/a540_gpmu.fw2": "firmware/a540_gpmu.fw2",
    "radio/qca/crbtfw21.tlv": "firmware/crbtfw21.tlv",
    "radio/qca/crnv21.bin": "firmware/crnv21.bin",
    **{
        f"reference/{name}.so": f"lib64/{name}.so"
        for name in ("libsyncboss", "libqcameraoculushal", "libqcameradriver", "libqcamerahal")
    },
}
# These are userspace components. The tracking engine on Quest 1 is about 25 MiB.
_TRACKING = (
    "lib64/libtrackingengines.so",
    "lib64/libhexagon.so",
    "lib64/libtrackingutils.so",
    "lib64/libossdk.oculus.so",
    "bin/trackingservice",
    # libhexagon opens the tracking module on the audio DSP through FastRPC.
    "lib64/libadsprpc_system.so",
    "lib/rfsa/adsp/libhexagon_skel.so",
    "lib/rfsa/adsp/libc++.so.1",
    "lib/rfsa/adsp/libc++abi.so.1",
    "vendor/dsp/fastrpc_shell_0",
    "vendor/bin/adsprpcd",
    "vendor/lib64/libadsp_default_listener.so",
    "vendor/lib64/libadsprpc.so",
)
_SYSTEM_PATHS = {name: "/system/vendor/" + relative for name, relative in _SYSTEM.items()} | {
    "tracking/" + relative: "/system/" + relative for relative in _TRACKING
}
_MODEM = {
    **{f"gpu/a540_zap.{suffix}": f"a540_zap.{suffix}" for suffix in ("mdt", "b00", "b01", "b02")},
    **{f"radio/qcom/monterey/modem.b{i:02}": f"modem.b{i:02}" for i in range(23) if i not in (12, 16)},
    "radio/qcom/monterey/modem.mdt": "modem.mdt",
    "radio/qcom/monterey/mba.mbn": "mba.mbn",
    "radio/qcom/monterey/wlanmdsp.mbn": "wlanmdsp.mbn",
    "radio/ath10k/WCN3990/hw1.0/board.bin": "bdwlan.bin",
}
MAX_SIZE = 16 * 1024**2


def extract(backup_dir: Path, output: Path, slot: str) -> None:
    """Copy only known files from the verified active slot, recording each source."""
    if slot not in ("a", "b"):
        msg = "The Quest slot must be 'a' or 'b'."
        raise ValueError(msg)
    images = {name: (f"{name}_{slot}", None) for name in ("system", "modem")}
    sources = {}
    with assets.BackupFolder(backup_dir, images) as source:
        system = source.ext4("system")
        modem = source.fat("modem")
        for name, path in _SYSTEM_PATHS.items():
            limit = 32 * 1024**2 if path == "/system/lib64/libtrackingengines.so" else MAX_SIZE
            inode = system.lookup(path)
            if not inode.is_file or not 0 < inode.size <= limit:
                msg = f"Invalid Horizon file {path}."
                raise ValueError(msg)
            sources[name] = f"system_{slot}.img:{path}"
        for name, relative in _MODEM.items():
            path = "/image/" + relative
            entry = modem.lookup(path)
            if entry is None or entry.is_dir or not 0 < entry.size <= MAX_SIZE:
                msg = f"Missing or invalid modem file {path}."
                raise ValueError(msg)
            sources[name] = f"modem_{slot}.img:{path}"
        for name, origin in sources.items():
            dest = output / name
            dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path = origin.split(":", 1)[1]
            data = system.read(path) if name in _SYSTEM_PATHS else modem.read(path)
            with dest.open("xb") as stream:
                stream.write(data)
        assets.write_manifest(output, source.firmware, sources)
