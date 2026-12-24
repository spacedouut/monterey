# Monterey · SteamOS on Quest 1

**Current status** — Linux 7.2 runs from memory on the Samsung PVT test headset. The headset can start from fully off and return to Horizon. Both screens and the GPU work. Recovery still needs testing.

**Keep the Samsung PVT B as our reference.** It runs SteamOS on Linux 4.4. Both boot slots contain the same custom kernel. We haven’t verified a factory backup.

**Rule for the port** — The kernel and board description should work with other Linux distributions. Drivers handle hardware and faults. Test commands and pictures belong in the test image.

Test results link to [Linux 7.2 at 5daac15c59d2](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/README.md). Boot images, vendor firmware and private captures stay local.

Each main checkbox is a goal. Put new steps under the goal they serve. When repeating a test, update its result and link to the detailed log.

## 1. Boot Linux from memory

- [x] **Build a USB test image for the right headset.**
  - [x] Identify the reference hardware and distinguish the two Samsung board IDs. Both use a Snapdragon 835.
  - [x] Rebuild all 14 hardware descriptions exactly. The reference uses entry 06.
  - [x] Build Linux 7.2 with all nine reserved memory regions. Check the USB prompt and shutdown in three simulated boots.
  - [x] Package the Samsung PVT image. [Boot twice from memory](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-boot.txt) with storage disabled and return to fastboot.

- [x] **Prove the test headset can start from fully off and get back to Horizon.**

## 2. Make installation reversible

- [ ] **Establish a way back if Linux freezes or fails to start.**
  - [ ] Verify the installed software and full storage layout without writing anything. Keep the serial number private.
  - [ ] Check that USB reconnects reliably. Start a rescue system independently of the installed system.
  - [ ] Boot a known working system temporarily and prove we can get back to the old one after a freeze.

- [ ] **Back up and restore the test headset.**
  - [ ] Before writing anything, make two verified copies of everything needed for recovery, including camera settings. Keep each headset’s backups separate.
  - [ ] Practise with disposable files. Try a broken download, a full disk, a disconnected cable and the wrong headset’s backup.
  - [ ] Restore from a second computer. Check both controllers, tracking and wireless connections. Record separately whether factory restoration works.

## 3. Get the hardware working

- [ ] **Monitor power and keep the headset cool.**
  - [x] Read the [battery gauge](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/README.md#battery-monitor) without changing charging settings. `check-battery` shows charge, voltage, temperature and current direction. [Results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-battery.txt)
  - [x] Connect six of the 21 temperature readings to [automatic fan control](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/fan.md). Use `check-cooling` to check fan speed. Simulation only for fan faults. Tests covered a stalled or slow fan and missing or faulty sensors.
  - [ ] Test unplugged operation, low charge and charging. The load tests used USB and a nearly full battery.
  - [ ] Check overheating protection, sleep and safe shutdown before long sessions.

- [x] **Let Linux adjust CPU speed from boot.**
  - [x] Measure all eight cores, remove temporary limits and [verify both top speeds](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-cpu-full.txt).
  - [x] Test slowdown and recovery by lowering a temperature threshold temporarily. CPU and fan control worked on two boots without startup scripts. The fan went from 2,050 to 3,929 RPM and back to 2,080. With a steady temperature it stayed fast for at least nine seconds after we restored the threshold. [Cooling results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-kernel-cooling.txt)

- [x] **Let Linux control both Samsung screens.**
  - [x] Compare both board revisions and port the [shared power driver](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/samsung-display.md). All 20 simulated checks passed. Only experimental Samsung PVT images enable it.
  - [x] [Test both screens in simulation](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/samsung-display.md#two-screens-in-qemu). Check startup commands, pixels, failed startup, retry and both shutdown orders. Both runs counted 360 frames per eye in five seconds. Left picture
  - [x] Verify both display connections, power and reset pins. With the bootloader’s setup, the 15-second `show-eyes` test showed an upright teal L and orange R at 72 Hz. [First picture](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/samsung-display.md#first-picture-on-the-headset)
  - [x] Keep USB working during takeover. Check the display settings with both screens off, then run `load-panels` and `cycle-panels`. Both pictures were sharp, upright and in the correct eyes. Each screen refreshed 360 times in five seconds on both runs. Power switched off between runs and at the end. [Results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/samsung-display.md#linux-control-of-both-screens)
  - [x] Change both screens’ brightness together and keep the setting across a power cycle. Use `set-brightness 128` after `load-panels` for 128 out of 255. [Results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/samsung-display.md#brightness)
  - [x] Fix the [display clock warning](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/samsung-display.md#display-clock-warning). Three boots and six display cycles passed. Test25 image

- [x] **Draw with the Adreno 540 and adjust its speed automatically.**
  - [x] Detect the [GPU, clocks and memory controller](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/gpu.md). Check the drawing code on the CPU with the screens off.
  - [x] Copy and verify all seven firmware files. For working hardware rendering, use five Quest files and the matching Ubuntu pair. Verify colors before and after GPU sleep.
  - [x] Check motion in both lenses with `gpu-eyes --show`. At 257 MHz, the moving ball was smooth, teal on the left and orange on the right. Linux drew 71.5–71.6 pairs per second at 1440 × 1600 per eye. [Test30 log](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-gpu.txt)
  - [x] Verify all eight speeds and voltages from 180 to 710 MHz. Both sensors slowed the GPU on request. All 30 samples respected the limits. The moving ball test completed 575 pairs in 8.014 seconds. Both thresholds are back at 75 °C. [Test33 log](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-gpu-speed.txt)

- [x] **Check sustained performance, heat, fan speed and battery use.**
  - [x] **CPU only** — `stress-cpu` ran all eight cores for three minutes with screens off. The two groups averaged 1.90 and 2.21 GHz. [Results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/cpu-speed.md#cpu-stress-test)
  - [x] **GPU and both screens** — `stress-gpu` held 710 MHz for four minutes without faults or throttling. The GPU peaked at 57.4 °C and cooled to 35.1 °C. The battery peaked at 29.4 °C. The heavy test drew 12 pairs per second while both screens refreshed at 72 Hz. [Results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/gpu.md#gpu-and-screen-stress-test) · [Log](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-gpu-stress.txt)
  - [x] **Combined load** — `stress-gpu --with-cpu` ran all eight cores and both screens for four minutes. The GPU held 710 MHz. The faster cores fell from 2.21 to 1.83 GHz and recovered after cooldown. The cause is still unknown. [Results](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/gpu.md#combined-cpu-and-gpu-test) · [Log](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/pvt-sdc-combined-stress.txt)

- [ ] **Connect the headset and check sound and controls.**
  - [x] **Wi-Fi and Bluetooth together** — Linux joined a 5 GHz network and reached the router while Bluetooth scanned and switched off and on. [Radio results](https://github.com/spacedouut/linux/blob/3b9f7228eddcc6977f18d5ede973590352464393/Documentation/arm64/qcom/monterey/peripherals.md#radio-results)
  - [x] **Wi-Fi reconnects** — with the [driver fix](https://github.com/spacedouut/linux/pull/6), all four reconnects and 20 router pings passed without a modem crash.
  - [x] **Wi-Fi address** — the private RAM image used this headset’s factory address on two boots, through both scans and after restarting Wi-Fi.
  - [x] **Bluetooth** — The MX Mechanical Mini paired and reconnected after switching Bluetooth off and on. Linux saw all three Space presses and releases after reconnecting. [Results](https://github.com/spacedouut/linux/blob/c722590356e7728ddcf34b1f7fd847df31435fb1/Documentation/arm64/qcom/monterey/peripherals.md#radio-results)
  - [x] **Volume buttons** — Linux recorded three taps on each volume button and one on Power. Every tap gave one press and one release. [Results](https://github.com/spacedouut/linux/blob/2726716585b80cae9ff4f606f3492392ba93e7d4/Documentation/arm64/qcom/monterey/peripherals.md#volume-buttons)
  - [x] **Speakers** — On Samsung PVT, the low tone played on the left and the higher tone on the right. The speaker amplifier switched off after playback. [Results](https://github.com/spacedouut/linux/blob/e11c086faff513226ce299634f7df8f50da3521a/Documentation/arm64/qcom/monterey/peripherals.md#speakers-microphone-and-headphones)
  - [x] **Microphone** — Linux picked up sound and mute worked. Both channels showed the same levels. [Results](https://github.com/spacedouut/linux/blob/3c1b14be190ce2efa4bb09da8ea405988cbf4354/Documentation/arm64/qcom/monterey/peripherals.md#microphone-and-headphones)
  - [x] **Headphones** — Linux detected each plug and unplug. The listener confirmed stereo through [both sockets](https://github.com/spacedouut/linux/blob/3c1b14be190ce2efa4bb09da8ea405988cbf4354/Documentation/arm64/qcom/monterey/peripherals.md#microphone-and-headphones), one at a time.
  - [ ] **[Lens slider](https://github.com/spacedouut/linux/blob/2acbeb1cc7cc8b9ea8bc18989a8c1bce39f84064/Documentation/arm64/qcom/monterey/peripherals.md#lens-spacing-ipd)**
    - [x] Overpressure copied all four factory settings. Linux reported about 59.1–69.9 mm across repeated sweeps and detected the Volume Up press and release.
    - [ ] Check the jumps during movement. Readings held steady at each stop.
  - [x] **Wear sensor** — Linux detected all three covers and uncovers. It also detected the wearer putting the headset on and taking it off. [Results](https://github.com/spacedouut/linux/blob/4a3f0345fcc45aaf304fa4866022a8a1ddd21c5f/Documentation/arm64/qcom/monterey/peripherals.md#wear-sensor)

- [ ] **Track the headset and both controllers.**
  - [x] **Head movement** — The dots stayed in place as the wearer looked around. Matching both screens’ refresh timing cleared the jitter and scanning effect. [Rotation test](https://github.com/spacedouut/linux/blob/0b9f017f23f899609763b022efd8261470834e2f/Documentation/arm64/qcom/monterey/peripherals.md#head-rotation)
  - [ ] **Cameras**
    - [x] [Stream all four cameras at 60 frames per second, adjust exposure and match frames to motion timing pulses.](https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/Documentation/arm64/qcom/monterey/cameras.md#camera-timing-and-exposure)
    - [x] Check the factory camera settings against a known scene. All 35 sampled views gave a headset position and rotation. Leaving one camera out predicted its marker corners within 2.3 pixels at the median.
    - [ ] Measure when each picture starts relative to its timing pulse.
    - [ ] Track movement live in a room without the screen target and recover after losing sight of the scene.
  - [ ] **Controller tracking** — Pair both controllers and check that each hand’s position and rotation follow its controller.
  - [ ] **[Controller inputs and vibration](https://github.com/spacedouut/linux/blob/0f769b7940b12744938283c6ef9fb2588240a4fb/Documentation/arm64/qcom/monterey/peripherals.md#touch-controllers)**
    - [x] On Linux 4.4, both controllers reported button presses, stick movement, trigger pulls and grip squeezes. Each motion sensor picked up its controller’s vibration.
    - [x] In simulation, Linux 7.2 replayed the inputs and sent vibration commands to each hand separately and both together. It retried a dropped stop command.
    - [ ] Check the controls and vibration on both controllers with a real headset running Linux 7.2.

## 4. Run Steam and SteamVR

Follow the [SteamOS and SteamVR test plan](steamos-steamvr.md).

- [ ] **Make a repeatable SteamOS build.**
  - [x] Draw a [Vulkan test picture](steamos-steamvr.md#1-from-one-frame-to-a-running-application) on the Adreno 540. All 3,869 pixels matched and both displays refreshed it 144 times.
  - [ ] Check which Steam Frame programs run on the Quest’s older processor and graphics chip. Record missing features and memory use.
  - [ ] Check login, the library, saved settings, a simple game and streaming.

- [ ] **Verify VR on each supported headset.**
  - [ ] Test head turns, movement, tracking loss and recovery, recentering and lens spacing.
  - [ ] Check boundaries and the camera view before walking around.
  - [ ] Run a 30-minute session. Record missed frames, delay, heat and battery use.

## 5. Build and release the Overpressure installer

- [ ] **Support Quest 1 in the app and command line.**
  - [x] Register Monterey and [check USB status](../reference/README.md) in the app and command line. Simulated Android and boot menu checks passed.
  - [ ] Try Status on a real Quest 1 in both modes. Confirm the model, board and current slot where available.
  - [x] [Copy headset files from the boot menu](../use/README.md#copy-headset-files). Verify the partition layout and file checksums, match factory calibration to the headset and return to the same slot. Keep the capture for offline extraction.
  - [ ] Check the software and storage layout before allowing changes. Stop if anything is uncertain.
  - [ ] Add backup, install, check, update and restore. Explain changes before asking permission and make retries safe.
  - [ ] Verify that updates preserve user data and support logs hide personal information.

- [ ] **Test and publish the installer.**
  - [ ] Test from a clean computer on every supported operating system. Use the reference headset only after recovery is proven and the owner agrees.
  - [ ] Publish tested combinations, known limits, recovery instructions and exact software versions. Report installer and VR results separately.

[Original engineering plan](monterey-technical-notes.md) · [Hardware evidence](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/README.md)
