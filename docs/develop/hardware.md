# Working on the headset

Use the [USB status command](../reference/README.md) to check an attached Quest 1. Leave it in its current
mode. There is no need to select anything at the boot menu.

## Which headset was tested?

- **Samsung PVT** ran Linux 7.2 from memory. The boot menu reported `Monterey (pvt-SDC)`.
- **Samsung PVT B** is the Linux 4.4 reference headset. Both slots have a custom kernel. Leave it unchanged.

## What to verify on hardware

1. In Android with USB debugging approved, check that Status reports **Quest 1 Android**.
2. At the boot menu, check for **Quest 1 boot menu** and compare the board and slot with the device.
3. Confirm the report contains no serial numbers. Record the results in the [checklist](monterey-checklist.md).

The Linux 7.2 test image exposes a USB serial console. It can be running even if Status finds no ADB or
fastboot device. Recovery and a normal boot into Horizon still need verification. Keep these checks read-only.
