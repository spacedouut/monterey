# Monterey engineering plan

This is the original plan from before the first Linux 7.2 boot. See the [current checklist](monterey-checklist.md) for completed work and test results.

**Finish line** — An owner adds Quest 1 in Overpressure, backs up their headset, installs a pinned Steam Frame system on Valve Linux 7.2, uses SteamVR, upgrades without losing data and can restore their original supported system from another computer.

Mark an item complete with the commit, unit alias, test result and a link to sanitized evidence. Keep the installer and VR results separate. A working installer can ship as a developer preview while tracking is experimental.

## Starting point

- [x] Locate the [live FDT and vendor config](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/README.md) from one Quest 1 running SteamOS on 4.4.205-perf+ (linux a44a44b2c2df). The tree reports vs1 pvt b (SDC), qcom,apq8998, four Oculus camera nodes and SyncBoss.
- [x] Locate Valve 7.2 sources with msm8998.dtsi, the [layer map](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/.github/layers), [core](https://github.com/overpressure/overpressure/blob/main/docs/develop/adding-a-headset.md) and [template](../../TEMPLATE.md). The plugin still identifies as myheadset, API 2.0. No Monterey 7.2 boot confirmed.

## 1 · Establish the build and boot path

**2026-12-22** — 4.4 reference capture for one PVT B SDC unit. All 14 DTBs reproduced from Meta 6929f734ce. Entry 06 matches the running board. Both boot slots contain the downstream image. Second-unit comparison, temporary boot, recovery and 7.2 testing remain open.

- [ ] Assign A to bring-up and preserve B as the reference until A recovers reliably. Record each unit’s current OS, board/panel revision, storage capacity, bootloader state and available recovery modes privately. Determine whether either has a genuine stock backup. A downstream SteamOS snapshot alone cannot establish stock restore.
- [ ] Capture the working boot image layout, kernel offsets/compression, DTB selection and overlays, command line, initramfs, memory map, partitions and actual boot medium. Record which features already work under 4.4 with versions and logs. Compare both units.
- [ ] Identify the supported route to run a custom image and return to the existing OS independently of Linux. Test a known-good temporary boot if available. If persistent changes are necessary, first complete the backup and rescue prerequisites in §3. Exclude unsupported boot states from the installer.
- [ ] Pin the common/7.2 commit and toolchain. Propose common/7.2 → msm8998/7.2 → monterey/7.2 with core. Separate shared SoC fixes from board code. Check ancestry before building. Phoenix and Hollywood inherit SM8250.
- [ ] Write a minimal qcom/msm8998-oculus-monterey.dts using msm8998.dtsi and upstream bindings. Register the DTB and board compatible. Translate verified RAM carveouts, PMICs, regulators, clocks, pinctrl, console, USB PHY and power key. Keep uncertain peripherals disabled.
- [ ] Derive a 7.2 fragment from the project baseline. Build early storage, console, USB gadget, devtmpfs and initramfs support in. Run schema checks, build Image, DTB and matching modules, package to the measured boot format and verify size and contents.
- [ ] Boot a tiny RAM root with a unique build ID and early logs. Establish a console or USB shell, capture dmesg and fallback crash logs where available. Check CPU, RAM, interrupts, timers, watchdog, reboot and poweroff.

**Pass** — Three cold boots of A to an identifiable 7.2 shell with logs and a repeatable return path. No display dependency.

## 2 · Start these in parallel with kernel bring-up

- [ ] Move the development link from devices/myheadset to devices/monterey. Run the template naming script for monterey, "Meta Quest 1", "Snapdragon 835 (APQ8998)". Verify metadata, environment prefix, docs, tests and discovery from the core checkout.
- [ ] Implement read-only doctor, dev status and device matching across stock, bootloader, recovery and installed Linux. Correlate reconnects. Reject ambiguous devices, wrong model, unknown builds and unsupported partition layouts. Test with sanitized fixtures for A and B.
- [ ] On the working system record CPU features, ELF loader and library requirements, GPU extensions, runtime versions, memory pressure and existing adaptations. Test the intended Frame binaries on the 835 early. Track illegal instructions, missing ABI features and unavailable Vulkan extensions by component.
- [ ] Inventory firmware, calibration, panel data, controller services and tracking dependencies. Map each to an owner backup or redistributable package, version, consumer and validation test. Keep unique data private and per unit.
- [ ] Coordinate the tracking issue, headset and SoC teams, kernel layers, package folders, CI and repository ownership with Overpressure maintainers. Local development can proceed independently.

## 3 · Recovery, storage and rollback

- [ ] Bring up storage read-only. Compare capacity, GPT, partition names, offsets, filesystem types and any slots against the baseline. Check USB reconnects, reliable transfer, temperature, battery readings and safe power under load.
- [ ] Build the Overpressure Alpine recovery with matching modules, device identity, host transport, local logs and rescue commands. Test return to recovery with the installed root unavailable.
- [ ] Before writes, preserve partition metadata, boot and recovery images, all restorable stock partitions, firmware and per-unit calibration. Document encrypted data and factory-reset limits. Hash and verify a full backup off-device. Keep an independent copy and never overwrite the original on retries.
- [ ] Define the exact write set, protected regions, capacity checks, filesystem layout, boot selection, rollback order and interruption handling. Validate against disposable disk images. Derive sizes from Quest hardware. Do not assume a PICO super partition or A/B slots.
- [ ] Test backup import on a clean host. Reject damaged, incomplete and wrong-unit archives. Rehearse rescue on A, restore the known-good baseline and verify boot, radios, tracking calibration and controller pairing. Record separately whether stock restore was proven.

**Pass** — A can recover without the new root or original development computer. Keep B unchanged until this passes.

## 4 · Hardware needed for a usable headset

- [ ] Validate thermal sensors, cooling control, throttling, CPU frequency, battery gauge, charging limits and USB roles against stock. Verify safe shutdown before sustained workloads.
- [ ] Bring up Adreno 540 with MSM DRM, IOMMU, firmware and Mesa Freedreno/Turnip. Verify hardware rendering, Vulkan features, synchronization, buffer sharing and GPU stability under load.
- [ ] Identify the active OLED panels from runtime evidence. Port power/reset sequencing, DSI links, timings, brightness and blanking. Test independent left/right patterns at 1440 × 1600 per eye, 72 Hz, orientation, scanout timing and wake cycles on each revision.
- [ ] Validate firmware loading, remote processors and DSP services as needed. Test Wi-Fi, Bluetooth, audio routing, speakers, microphone, headphone jack, volume and power buttons. Exercise suspend/resume and proximity blanking.
- [ ] Validate SyncBoss transport, reset, interrupts and clock synchronization. Identify actual IMU and proximity data paths. Measure sample rate, axes, bias, jitter and dropped samples.
- [ ] Map all four tracking cameras, power rails, sensors, CSI paths and capture interfaces. Validate simultaneous frames, exposure, timestamps, camera-to-IMU alignment and per-headset intrinsics/extrinsics. Identify the controller radio and pairing path.

## 5 · Reproduce the Steam Frame system

- [ ] Add kernel.json with DTB, config fragment, hostname and a pinned monterey/7.2-N release once tagged. Verify the shared kernel builder and package matching modules and firmware for recovery and runtime.
- [ ] Define the monterey package layer and headsets/monterey/steamos image. Pin userspace/packages.json, build-host.json and prefetch.json. Include overpressure-base, shared runtime, recovery files and /etc/overpressure/headset.
- [ ] Implement userspace/build.sh hooks for snapshot, files, system and session plus build-on-headset-hook.sh. Extract validated local files, configure mounts, udev, permissions, networking and services. Audit Frame-specific units and ELF dependencies.
- [ ] Validate the container build and recovery-side build with measured RAM, storage, swap and time budgets. Verify a clean install boots to systemd, persists settings, exposes diagnostics and launches Steam without manual shell fixes.
- [ ] Test login, library, compositor and SteamVR startup. Validate x86 translation where required, a lightweight app and streaming separately. Record actual memory use, frame times and thermal limits.

## 6 · Make SteamVR usable

- [ ] Choose a compatible HMD driver and tracking stack based on available interfaces. Verify device registration, direct presentation, per-eye projection, distortion, physical IPD and refresh timing. Start with a stationary test pattern.
- [ ] Demonstrate calibrated rotational tracking, prediction and recentering. Then test visual-inertial 6DoF, scale, drift, tracking loss and relocalization. Verify room setup, floor height, boundary and passthrough before room-scale testing.
- [ ] Test both Touch controllers for pairing, pose, buttons, sticks, triggers, haptics, battery and wake. Check tracking after occlusion and reboot.
- [ ] Run a repeatable 30-minute session on each unit. Report dropped frames, latency, thermals, battery and crashes. At 72 Hz the frame interval is 13.9 ms. Document unsupported features and distinguish native, translated and streamed apps.

## 7 · Turn the proven procedure into the plugin

- [ ] Register HEADSET through the public v2 API. Expose CLI and window steps for status, recovery, backup, build, install, check and rescue. Offer RamBootTarget only if verified. Make dev recovery → dev install → dev check repeatable.
- [ ] Implement install_plan() with Stage and Task. Check host tools, free space, power, cable, device identity and supported source state. Explain data loss and obtain consent. Verify downloads, enter recovery, verify backup, build, write, read back, activate, reboot and check health.
- [ ] Persist progress through the core engine. Recheck unit identity and actual outputs in each done predicate. Handle disconnects, interrupted downloads, full disks, build failures and failed first boot. Never repeat destructive steps blindly.
- [ ] Implement workflows(), plan() and workflow_problem() for install, upgrade preserving user data, restore and a read-only check. Add backup_set() and adopt_backup() for portable export/import. Test wrong-device rejection before any write.
- [ ] Add after_install guidance, recovery instructions and support_files()/support_masks(). Inspect exported logs for personal data, identifiers and proprietary material. Provide actionable errors for unsupported states.

## 8 · Acceptance and distribution

- [ ] Run host unit tests, simulated failure/resume tests, formatting, lint, type checks, docs, privacy scans and shared headset CI. Test recovery logic in emulation where useful. Test real USB workflows on each advertised host OS.
- [ ] On A run clean install → check → upgrade with saved data → interrupted operation and resume → restore from an exported backup. Verify each result after cold boot. Use simulated faults first.
- [ ] On B independently verify backups and eligibility, then repeat from a clean host using only owner-facing instructions. Compare panel, calibration and storage differences. Publish the tested combinations and limits.
- [ ] Update README feature rows, prerequisites, supported builds, troubleshooting, recovery and release notes. Pin compatible core, kernel and package releases. Verify the update path and minimum API.
- [ ] Coordinate catalogue and core CI registration. Tag an annotated calendar beta matching headset.json. Verify the generated source archive and SHA-256. Test the released app’s + flow and headset add monterey without a development checkout.
- [ ] Promote only after reproducing install, upgrade and restore on the advertised configurations. Maintain regression tests for every kernel, package and Frame update.

## Working references

- [Linux layering](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/AGENTS.md) and [Quest hardware snapshot](https://github.com/spacedouut/linux/blob/5daac15c59d2d56dc35e6e9b9a0526b9bf8fa389/Documentation/arm64/qcom/monterey/live-fdt.dts)
- [Adding a headset](https://github.com/overpressure/overpressure/blob/main/docs/develop/adding-a-headset.md) and [installer engine](https://github.com/overpressure/overpressure/blob/main/docs/internals/installer.md)
- [Headset template](https://github.com/overpressure/headset-template) and [release guide](releasing.md)
- [Phoenix development loop](https://github.com/overpressure/phoenix/blob/main/docs/develop/development.md), [build](https://github.com/overpressure/phoenix/blob/main/docs/develop/building.md) and [installer](https://github.com/overpressure/phoenix/blob/main/tooling/installer/install.py)
