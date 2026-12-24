# Monterey · SteamOS on Quest 1

Linux 7.2 boots from memory on the Samsung PVT headset. Horizon still works.
Keep the Samsung PVT B on Linux 4.4 as the reference until recovery is proven.

Keep drivers usable across Linux distributions. Test tools belong in the image.

Each checkbox represents a capability. Update it in place. Keep test steps,
measurements and troubleshooting in the [hardware notes](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/README.md).

## 1. Boot Linux from memory

- [x] Boot Linux over USB without changing the installed system.
- [x] Start from fully off and return to fastboot or Horizon.

## 2. Make installation reversible

- [ ] Recover a headset that can’t boot its installed system.
- [ ] Back up and restore each headset’s system and factory settings before installing SteamOS.

## 3. Get the hardware working

- [x] Read the battery gauge and control the fan automatically.
- [x] Adjust CPU and GPU speeds with load and temperature.
- [x] Render to both displays and control their power and brightness.
- [x] Connect and reconnect over Wi-Fi and Bluetooth.
- [x] Play stereo sound through the speakers and both headphone jacks.
- [x] Record and mute the microphone.
- [x] Read the power and volume buttons, lens slider and wear sensor.
- [x] Read headset movement from the motion sensors.
- [x] Stream all four [cameras](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/cameras.md) together with exposure control and timing matched to the motion sensors.
- [ ] Run on battery and manage charging in Linux. So far, Linux can pause charging.
- [ ] Support sleep, wake and safe shutdown, including protection against overheating.
- [ ] Use [Touch controller inputs and vibration](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/peripherals.md#touch-controllers) on Linux 7.2 hardware. So far, these work in simulation.

## 4. Run Steam and SteamVR

- [x] Render a [Vulkan image](steamos-steamvr.md#1-from-one-frame-to-a-running-application) on both displays.
- [ ] Build a repeatable SteamOS image that runs Steam, games and streaming.
- [ ] **Headset tracking** — Follow head turns and movement around the room without a calibration target.
- [ ] **Controller tracking** — Pair both Touch controllers and track each hand’s position and rotation.
- [ ] Support room boundaries and the camera view in SteamVR.

See the [SteamOS and SteamVR plan](steamos-steamvr.md).

## 5. Build and release the Overpressure installer

- [x] Add Quest 1 support to the app and command line.
- [x] [Copy firmware and factory calibration](../use/README.md#copy-headset-files) from the headset using a temporary Linux image.
- [ ] Verify the headset and storage layout before allowing changes.
- [ ] Support installation, updates and restoration while protecting user data.
- [ ] Release the installer with compatibility and recovery instructions.

[Original engineering plan](monterey-technical-notes.md)
