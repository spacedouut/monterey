# How Status recognises a Quest 1

The app and command line share one check. It lists devices in the [selected modes](../reference/README.md)
before asking a single device for its model. Each command has a two-second timeout.

| Mode | Required answer | Optional details |
| --- | --- | --- |
| Android | `ro.product.device` equals `monterey` | None |
| Boot menu | `getvar product` returns `monterey` | `model-revision` and `current-slot` |

The [recorded boot menu output](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-boot.txt)
shows `Monterey (pvt-SDC)` on the Samsung PVT headset. Only this known revision gets a board label.
The only slot labels are A and B. Raw tool output stays out of the report, including error messages.

A model match says nothing about the software version, storage layout or whether a backup exists.
The Android property still needs a live test.

## How the read-only copy works

The plugin checks the board revision, unlock state and battery voltage (at least 3,600 mV).
It records the active slot, both retry counters and both boot success flags, then checks them again
before starting the reader and after the same device returns to fastboot.

The temporary Linux system marks the storage devices read-only. Both ends check all 57 partition
names, offsets and sizes against [the tested layout](../../reader/layout.txt). Another board revision
or storage layout needs its own checks. The reader mounts only the partition named `private`, read-only
with journal replay disabled. It copies seven required files and any motion sensor and lens slider calibration into
memory, checks the paths and unmounts the partition. It offers a fixed list of files over USB and
never opens a remote shell.

The four optional slider files live at the root of `private`. The reader accepts all four together
or none. The host checks the two voltages in millivolts and the two travel distances in millimetres.
It keeps the original bytes. A partial set, a link, an oversized file or a reversed range stops the copy.
Offline extraction checks that the manifest covers every slider file before using it.

The computer checks the camera and motion sensor calibration serials against fastboot before requesting the large images.
It acknowledges 16 KiB blocks so the Mac's serial queue can keep up. Each file must match the
headset's independent SHA-256 calculation. After fastboot returns, the host verifies the saved files
again and publishes the capture. A separate step reads ext4 and FAT directly from those files.
The headset's system image supplies Bluetooth firmware. The modem image supplies the Wi-Fi board file
as `bdwlan.bin`, which Linux expects as `board.bin`.

This capture has its own folder apart from Overpressure's recovery backups. It omits user data,
the inactive system and modem, and the rest of private storage. No command here writes a partition.
