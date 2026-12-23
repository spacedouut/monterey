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
The Android property and the complete plugin workflow still need checking on hardware.
