# Monterey · SteamOS on Quest 1

**Current status** — Linux 7.2 runs from memory on the Samsung PVT test headset. The headset can start from fully off and return to Horizon. Both screens and the GPU work. Recovery still needs testing.

**Keep the Samsung PVT B as our reference.** It runs SteamOS on Linux 4.4. Both boot slots contain the same custom kernel. We haven’t verified a factory backup.

**Rule for the port** — The kernel and board description should work with other Linux distributions. Drivers handle hardware and faults. Test commands and pictures belong in the test image.

Keep each goal and its substeps together. Update progress in place and keep measurements and troubleshooting in the [hardware notes](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/README.md).

## 1. Boot Linux from memory

- [x] **Build a USB test image for the right headset.**
  - [x] Identify the Samsung board revision and match its memory layout.
  - [x] Boot Linux over USB without changing the installed system.

- [x] **Prove the test headset can start from fully off and get back to Horizon.**

## 2. Make installation reversible

- [ ] **Establish a way back if Linux freezes or fails to start.**
  - [ ] Boot a rescue system over USB independently of the installed system.

- [ ] **Back up and restore the test headset.**
  - [ ] Preserve each headset’s system and factory settings before installation.
  - [ ] Restore the headset from its own backup.

## 3. Get the hardware working

- [ ] **Monitor power and keep the headset cool.**
  - [x] Read the battery gauge and control the fan automatically.
  - [ ] Run on battery and manage charging in Linux. Linux can already pause charging.
  - [ ] Support sleep, wake, overheating protection and safe shutdown.

- [x] **Let Linux adjust CPU speed from boot.**

- [x] **Let Linux control both Samsung screens.**
  - [x] Show the correct image in each eye.
  - [x] Control power and brightness on both screens together.

- [x] **Draw with the Adreno 540 and adjust its speed automatically.**

- [x] **Check sustained performance, heat, fan speed and battery use.**

- [x] **Connect the headset and check sound and controls.**
  - [x] **Wi-Fi and Bluetooth** — Both work together and reconnect.
  - [x] **Power and volume buttons** — Linux detects presses and releases.
  - [x] **Speakers** — Audio starts automatically and the speakers play stereo.
  - [x] **Microphone** — Recording and mute work.
  - [x] **Headphones** — Both sockets detect headphones and play stereo.
  - [x] **Lens slider** — Linux reads lens spacing using the headset’s factory calibration.
  - [x] **Wear sensor** — Linux detects when the headset is put on or taken off.

- [ ] **Support the tracking sensors and Touch controllers.**
  - [x] **Head movement** — Linux reads the headset’s motion sensors.
  - [x] **[Cameras](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/cameras.md)** — All four stream together with exposure controls and timing matched to the motion sensors.
  - [ ] **[Controller inputs and vibration](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/peripherals.md#touch-controllers)** — Working on 4.4 and in simulation. Still unverified on 7.2 hardware.

## 4. Run Steam and SteamVR

Follow the [SteamOS and SteamVR plan](steamos-steamvr.md).

- [ ] **Make a repeatable SteamOS build.**
  - [x] Render a [Vulkan image](steamos-steamvr.md#1-from-one-frame-to-a-running-application) on both displays.
  - [ ] Run Steam, games and streaming on the headset.

- [ ] **Verify VR on each supported headset.**
  - [ ] **Headset tracking** — Follow head turns and movement around the room without a calibration target.
  - [ ] **Controller tracking** — Pair both Touch controllers and track each hand’s position and rotation.
  - [ ] Support room boundaries and the camera view in SteamVR.

## 5. Build and release the Overpressure installer

- [ ] **Support Quest 1 in the app and command line.**
  - [x] Register the headset and report its USB status.
  - [x] [Copy firmware and factory calibration](../use/README.md#copy-headset-files) using a temporary Linux image.
  - [ ] Verify the headset and storage layout before allowing changes.
  - [ ] Support installation, updates and restoration while protecting user data.

- [ ] **Test and publish the installer.**
  - [ ] Support installation on the listed operating systems.
  - [ ] Publish compatibility and recovery instructions.

[Original engineering plan](monterey-technical-notes.md)
