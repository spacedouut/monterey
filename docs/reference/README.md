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
