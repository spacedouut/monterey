# Quest 1 commands and settings

Run these commands from the Overpressure checkout with this repository in `devices/monterey/`.

```sh
uv run overpressure --device monterey doctor
uv run overpressure --device monterey dev status
```

`doctor` checks the computer's tools. `dev status` runs the same check as **Status** in the app.
It exits with 0 when it identifies a Quest 1 and 1 when it cannot. Optional boot menu details can be missing
even when the model check succeeds.

## Selecting a headset

By default Status checks both ADB and fastboot and requires exactly one device. If either tool fails,
Status stops because it cannot tell how many devices are connected.

Set these optional values in the Overpressure checkout's private `.env` or in the environment.

| Setting | Purpose |
| --- | --- |
| `MONTEREY_PLATFORM_TOOLS` | Folder containing the Android platform tools. |
| `MONTEREY_ADB_SERIAL` | Select one device in Android by its ADB serial. |
| `MONTEREY_FASTBOOT_SERIAL` | Select one device at the boot menu by its fastboot serial. |

Setting just one serial limits the check to that mode. Setting both checks both lists for exact matches.
If zero or multiple devices match, Status stops. It never falls back to another device.
Keep serials out of issues and commits.

## Prepare and extract

`prepare` starts with one unlocked Quest in fastboot. It uses the fastboot serial when set,
otherwise the configured ADB serial if present. It never starts ADB or boots Horizon.
The only boot command is `fastboot boot`. See [how to build the reader](../develop/hardware.md#build-the-reader).

```sh
uv run overpressure --device monterey prepare
uv run overpressure --device monterey extract backup/monterey/reader/capture-EXAMPLE
```

The first command also extracts the files. Use the second to repeat that step with the folder
printed by the first command. Each run creates a new folder. The original files stay intact.

| Setting | Default or purpose |
| --- | --- |
| `MONTEREY_READER_IMAGE` | `assets/monterey/reader.img` |
| `MONTEREY_READER_SHA256` | Required checksum from the trusted build, checked before boot |
| `MONTEREY_CAPTURES` | `backup/monterey/reader` |
| `MONTEREY_EXTRACTED` | `assets/monterey/headsets` |

The extracted folder contains `calibration/`, `proximity/`, `wifi_mac`, `bt_mac` and `firmware/`.
New captures can also produce an `ipd/` folder containing `IPD_MIN`, `IPD_MAX`, `IAD_MIN` and `IAD_MAX`.
Older captures still work. If that folder is missing, use the updated reader for a fresh capture.
Never substitute files from another headset. Set `IPD_CAL` to that headset's extracted `ipd/` folder
when building the [lens slider RAM test](https://github.com/spacedouut/linux/blob/2acbeb1cc7cc8b9ea8bc18989a8c1bce39f84064/Documentation/arm64/qcom/monterey/peripherals.md#lens-spacing-ipd).

The updated reader adds `calibration/imu_calibration.json` when present. Older captures can supply the
tracking software but need a fresh capture for the missing motion sensor file. The computer copies
the tracking engine, its supporting libraries and the tracking service into `firmware/tracking/`.
That folder also holds the module that runs on the headset’s audio processor and the FastRPC
files it uses to communicate with the main CPU. Extraction does not run them or copy room maps.

The firmware folder has `audio/`, `gpu/`, `radio/` and a separate `reference/` folder for the four
Android camera and SyncBoss libraries. Linux does not run these libraries.
The Linux distribution still supplies the A530 microcode pair, ath10k firmware and regulatory database.
No public Horizon image is used.
