# Meta Quest 1

[![Newest release](https://img.shields.io/github/v/release/spacedouut/monterey?include_prereleases&label=release&color=2a66ec)](https://github.com/spacedouut/monterey/releases)
[![CI on main](https://github.com/spacedouut/monterey/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/spacedouut/monterey/actions/workflows/ci.yml?query=branch%3Amain)
[![Chat: the Overpressure help room on Matrix](https://img.shields.io/badge/chat-Overpressure%20help-2a66ec?logo=matrix&logoColor=white)](https://matrix.to/#/#overpressure-help:matrix.org)

**Copy your Quest 1's firmware and factory settings with [Overpressure](https://github.com/overpressure/overpressure).**
Start at the boot menu. A small Linux image runs in memory, reads the files over USB and returns the
headset to the boot menu. Horizon stays on the headset. You do not need an Android login or a public system image.

| | |
| --- | --- |
| **Status** | In development. Read-only preparation is available. Installing SteamOS is still pending. |
| **Newest release** | None yet |
| **Your headset** | Meta Quest 1 (Monterey) |
| **Your computer** | macOS for the USB test. Linux for building the reader and extracting saved files. Windows supports Status only. |
| **Tested on** | One unlocked Samsung PVT headset with the tested partition layout. |

## What works

✅ Works · 🟡 Works, with limits · ❌ Doesn't work yet · ❔ Not tested yet · ➖ Not on this headset

Unless noted, these results come from [running Linux 7.2 from memory](docs/develop/monterey-checklist.md) on the test headset.
SteamVR and games are still untested.

### Display and comfort

| Feature | | Notes |
| --- | --- | --- |
| Both displays | 🟡 | 1440 × 1600 per eye at 72 Hz. Both screens dim, switch off and wake up together. |
| Lens distance (IPD) | ✅ | Linux reads the lens slider using the headset’s factory calibration. |
| Standby when taken off | ❔ | |
| Cooling | 🟡 | The fan sped up automatically and slowed down again as the headset cooled. |
| Graphics | 🟡 | OpenGL motion worked in both eyes. A [Vulkan test](docs/develop/steamos-steamvr.md) showed one verified picture on both displays using the Quest’s Android driver. |

### Tracking

| Feature | | Notes |
| --- | --- | --- |
| Head tracking (6DoF) | 🟡 | Head rotation works. Position tracking has only been demonstrated against a calibration target. |
| Controller tracking | ❔ | |
| Hand tracking | ❔ | |
| Eye tracking | ➖ | |
| Room setup and boundary | ❔ | |
| Passthrough (room view) | ❔ | |

### Controllers

We [tested an already paired set of Touch controllers](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/peripherals.md#touch-controllers)
on the reference headset running Linux 4.4. On Linux 7.2, controls and vibration passed in simulation.
The status column shows what we’ve tested on a real headset running 7.2.

| Feature | | Notes |
| --- | --- | --- |
| Buttons, sticks and triggers | ❔ | On 4.4, both controllers reported button presses, stick movement, trigger pulls and grip squeezes. |
| Vibration | ❔ | On 4.4, each controller’s motion sensor picked up its own pulse. |
| Battery level | ❔ | |
| Pairing | ❔ | |

### Sound

| Feature | | Notes |
| --- | --- | --- |
| Speakers and volume | ✅ | Audio starts automatically on the Samsung PVT audio image. Stereo playback works and Linux detects both volume buttons. |
| Microphone | ✅ | The built-in array picked up sound and mute worked. Both channels showed the same levels. |
| Headphone jack | ✅ | Both sockets played stereo, tested one at a time. The speakers stayed off during headphone playback. |

### Connections and power

| Feature | | Notes |
| --- | --- | --- |
| Wi-Fi | 🟡 | Rejoined a 5 GHz network four times with the [driver fix](https://github.com/spacedouut/linux/pull/6). A private RAM image kept the factory Wi-Fi address across two boots. |
| Bluetooth | ✅ | The MX Mechanical Mini paired, reconnected after Bluetooth was switched off and on, and sent keystrokes. The RAM image forgets pairings on reboot. |
| Battery and charging | 🟡 | Linux reads the battery gauge and can pause charging. Firmware resumes charging after reboot. Linux-controlled charging still needs verification. |
| Sleep | ❔ | |
| Battery life | ❔ | |

### Games and apps

| Feature | | Notes |
| --- | --- | --- |
| Steam store and library | ❔ | |
| Linux games | ❔ | |
| Windows games (Proton) | ❔ | |
| Android apps | ❔ | |
| PC VR over Steam Link | ❔ | |
| Video playback | ❔ | |

### Installing

| Feature | | Notes |
| --- | --- | --- |
| Install | ❔ | |
| Upgrade to a new release | ❔ | |
| Back to the stock system | ❔ | |

## What you need

- An original Quest and a USB cable that carries data.
- An Overpressure development checkout with the Monterey plugin and Android platform-tools.
- For **Copy headset files**, an unlocked Samsung PVT headset at the boot menu, a [reader image](docs/develop/hardware.md#build-the-reader) and at least 3 GiB free.
- For **Status**, either the boot menu or Android with USB debugging enabled.

See [Check the USB connection](docs/use/README.md) for what to expect in each mode.

## Install

[Copy headset files](docs/use/README.md#copy-headset-files) is the first preparation step.
It saves a private set of files on your computer. You cannot install or restore a system yet.

## If something goes wrong

Start with the [USB checks](docs/use/README.md). If you [report a problem](https://github.com/spacedouut/monterey/issues/new/choose),
include the mode and the Status message. Leave out serial numbers and private settings.

## For developers

Start with [the contributor guide](AGENTS.md), [commands and settings](docs/reference/README.md)
and [the Quest 1 checklist](docs/develop/monterey-checklist.md). The [documentation index](docs/README.md)
links to the test results and hardware notes.
