# Working on the headset

Use the [USB status command](../reference/README.md) to check an attached Quest 1. Leave it in its current
mode. There is no need to select anything at the boot menu.

## Which headset was tested?

- **Samsung PVT** ran Linux 7.2 from memory. The boot menu reported `Monterey (pvt-SDC)`.
- **Samsung PVT B** is the Linux 4.4 reference headset. Both slots have a custom kernel. Leave it unchanged.

## What to verify on hardware

1. In Android with USB debugging approved, check that Status reports **Quest 1 Android**.
2. At the boot menu, check for **Quest 1 boot menu** and compare the board and slot with the device.
3. Confirm the report contains no serial numbers. Update the [checklist](monterey-checklist.md) only when a capability changes.

The Linux 7.2 test image exposes a USB serial console. It can be running even if Status finds no ADB or
fastboot device. Horizon boots normally. Recovery still needs verification. Keep these checks read-only.

## Build the reader

Build on Linux from the Overpressure root. Set `src` to the absolute path to the
[Monterey Linux source](https://github.com/spacedouut/linux/tree/86d0c41410fa43c05c95e7b7bcba4a7e30fea9bd)
and `busybox` to a static arm64 BusyBox with the standard disk, mount and checksum applets.
Use paths without spaces. Follow the [kernel build setup](https://github.com/spacedouut/linux/blob/86d0c41410fa43c05c95e7b7bcba4a7e30fea9bd/Documentation/arm64/qcom/monterey/README.md).
The packer also needs `mkbootimg`, `unpack_bootimg`, `magiskboot` and a compiler with Linux nolibc support.

```sh
set -eu
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
export KBUILD_OUTPUT="$PWD/out/monterey-reader"
mkdir -p "$KBUILD_OUTPUT" assets/monterey
grep -v '^CONFIG_LOCALVERSION=' "$src/arch/arm64/configs/monterey.config" > "$KBUILD_OUTPUT/fragment"
cat "$src/tools/testing/overpressure/monterey/reader.config" >> "$KBUILD_OUTPUT/fragment"
make -C "$src" KCONFIG_ALLCONFIG="$KBUILD_OUTPUT/fragment" alldefconfig
make -C "$src" -j4 Image.gz modules qcom/msm8998-oculus-monterey-pvt-sdc-reader.dtb
devices/monterey/reader/build.sh "$src" "$KBUILD_OUTPUT" "$busybox" assets/monterey/reader.img
```

Use a fresh output path each time. The packer checks the board, signs and verifies the boot image,
unpacks it and compares both parts. Record the SHA-256 it prints in `MONTEREY_READER_SHA256` in the
private Overpressure `.env`. On a Mac, copy the image to the same relative location and use the checksum
from the build computer. A checksum verifies the copy only when the build itself is trusted.

The reader boots without camera, graphics acceleration, wireless or audio firmware. It blanks the boot logo
and uses a dedicated USB serial connection. On Linux the current user needs access to both fastboot and
the newly created `/dev/ttyACM*` device. The Mac uses `/dev/cu.usbmodem*`.
