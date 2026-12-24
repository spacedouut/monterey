# Getting SteamVR onto Quest 1

**The Quest 1 drew a Vulkan picture under Linux 7.2.** The next step is to run a regular
Linux Vulkan program and keep drawing new frames. We can build the SteamOS filesystem
alongside that work. Both experiments can leave Horizon in place.

## 1. From one frame to a running application

Our [GPU log][gpu] shows Mesa OpenGL ES 3.1 on the real Adreno 540. [SteamVR on Linux][valve]
uses Vulkan. Mesa's [Turnip driver][mesa] rejected the Quest's 540 at device discovery.
Nicolas Riera [used the Android Vulkan driver][vendor] on Linux 4.4 with Android's
[framebuffer driver][scanout]. Linux 7.2 uses the MSM graphics driver and DRM/KMS.

On a Samsung PVT headset, a private RAM test loaded the headset’s own Android Vulkan
driver and shader compiler. A small adapter translated the driver's requests into Linux
graphics operations. It ran once per picture. We checked the GPU completion signal, the
fault counter and every pixel. The 73 × 53 pattern matched all 3,869 pixels, including
after GPU sleep. A deliberately wrong shader failed on 2,915 pixels.

The adapter runs in userspace. The kernel's existing [KGSL code][kgsl] assumes a newer
GPU, [request routing][ioctl] expects a built-in MSM driver and the [memory mapping
hook][mmap] is disabled. The test left all three alone.

Both display controllers used the checked image. Each refreshed it 144 times in 2.003
seconds and switched off. We checked the display buffers and counters electronically.
Copying and scaling the picture on the CPU took 44 ms for one eye and 26 ms for the
other. That exceeds the 13.9 ms available for a new pair at 72 Hz.

Next, run several draws in the same process through the Linux Vulkan loader. Share the
finished buffers with both display controllers and wait for each draw before presenting
it. Count distinct pictures separately from screen refreshes. SteamVR is still untested.

## 2. Build a SteamOS system we can reproduce

The [plugin](../../tooling/__init__.py) can identify a headset, copy files and extract them.
It has no install step yet. Build and inspect the system on the host first.

1. Pin the kernel source, release commit, build environment and Samsung board description in
   `kernel.json`. Start with Valve's `gabe_defconfig` and a Monterey configuration fragment.
   Our small RAM test leaves out cgroups, loop devices and ext4. The [kernel builder][kernel]
   exports the kernel and device tree without a module directory. Build required drivers in or
   supply matching modules. Record the resulting configuration and hashes.
2. Add a [package definition][packages] for `headsets/monterey/steamos` with its layers,
   package sources, list and lock file. Pin it in `userspace/packages.json`. Use the
   [headset build hooks][builder] for files, services and session setup. Keep individual
   headset files in the private, verified assets folder. Reuse the [SteamOS build][flavour]
   for the ARM64 SteamVR session and its matching system packages.
3. Inspect the ARM64 executables with `readelf`. Check their loader, shared libraries and CPU
   requirements against the Snapdragon 835. Start the session and record missing services,
   memory use and startup failures separately for Steam, VR server and compositor. Test login
   and reopening the library before adding a game.

The [partition map](../../reader/layout.txt) has two 2.5 GiB system slots and no `super`
partition. Measure the finished image before choosing where it could live. Test the boot recipe
and restore procedure against disposable files. The [reader capture](../use/README.md#copy-headset-files)
is incomplete for recovery. Leave the real slots alone until backup and recovery are verified.

## 3. Show a fixed view, then add the slider and motion

Start with a stationary virtual headset. Register an ARM64 [OpenVR headset driver][driver].
Try `IVRDisplayComponent` if SteamVR can control both displays. If it cannot, test receiving
the finished frame through `IVRVirtualDisplay` and presenting it with DRM/KMS.

* Show an upright grid labelled L and R through SteamVR. Use the [tested panel orientation][display]
  and check the edges for distortion. Verify 1440 × 1600 per eye at 72 Hz, about 13.9 ms per
  frame pair. Count new frames as well as screen refreshes. Confirm both screens go dark on exit.
* Use [this headset's slider settings](../reference/README.md#prepare-and-extract) and check
  [the conversion][lens] against physical movement. The slider reports lens spacing. It cannot
  measure the wearer's pupils. Divide millimetres by 1,000 for OpenVR's
  [`Prop_UserIpdMeters_Float`][api]. Verify that applications get `VREvent_IpdChanged` and
  that the eye positions move apart correctly. If the driver sets the eye transforms itself,
  update both whenever the distance changes.
* Feed in [timed rotation samples][motion] and test a stationary scene while turning. Check
  drift, delay and recentering. For leaning or walking, first measure when each [camera][camera]
  starts exposing relative to the motion clock. Check the factory camera model against a known
  scene, then combine the images and motion readings. Test tracking loss and recovery while seated.

## 4. Test streaming and local games separately

For PC streaming the PC draws the game. The Quest still has to decode video and display it on time.
The [4.4 streaming work][streaming] uses a different video driver. Linux 7.2 describes the
[Venus decoder][venus] but leaves it disabled on Monterey. Check firmware and memory requirements,
then try hardware H.264 decoding through V4L2, followed by HEVC. Measure decode time, dropped frames
and the cost of sharing decoded buffers with the display before adding Wi-Fi to the test.

For local games, try a small native ARM64 program first. [Valve's compatibility notes][games]
describe the additional translation needed for x86 games and Windows software. Check those
separately from SteamVR startup. Record memory pressure, missed frames, heat and power use.

[gpu]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/Documentation/arm64/qcom/monterey/pvt-sdc-gpu.txt
[valve]: https://github.com/ValveSoftware/SteamVR-for-Linux
[mesa]: https://docs.mesa3d.org/drivers/freedreno.html
[vendor]: https://github.com/nicolas-riera/Quest1-SteamOS/blob/main/docs/steam-gpu.md
[scanout]: https://github.com/nicolas-riera/Quest1-SteamOS/blob/main/docs/direct-scanout.md
[kgsl]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/drivers/gpu/drm/msm/msm_kgsl.c#L406-L448
[ioctl]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/drivers/gpu/drm/drm_ioctl.c#L859
[mmap]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/drivers/gpu/drm/drm_gem.c#L1383-L1394
[kernel]: https://github.com/overpressure/overpressure/blob/a02545a41a1c06eed9cf39d11200d30c3414ed14/overpressure/build/build-kernel-tree.sh
[packages]: https://github.com/overpressure/packages/blob/main/docs/reference/image-definitions.md
[builder]: https://github.com/overpressure/overpressure/blob/a02545a41a1c06eed9cf39d11200d30c3414ed14/overpressure/build/build-userspace.sh
[flavour]: https://github.com/overpressure/overpressure/blob/a02545a41a1c06eed9cf39d11200d30c3414ed14/overpressure/build/flavours/steamos.sh
[driver]: https://github.com/ValveSoftware/openvr/blob/master/docs/Driver_API_Documentation.md#device-components
[display]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/Documentation/arm64/qcom/monterey/samsung-display.md
[lens]: https://github.com/nicolas-riera/Quest1-SteamOS/blob/main/docs/quest1-lens.md#ipd--iad-physical-slider
[api]: https://github.com/ValveSoftware/openvr/blob/master/headers/openvr.h
[motion]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/Documentation/arm64/qcom/monterey/peripherals.md#head-rotation
[camera]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/Documentation/arm64/qcom/monterey/cameras.md#matching-pictures-to-motion
[streaming]: https://github.com/nicolas-riera/Quest1-SteamOS/blob/main/docs/streaming.md
[venus]: https://github.com/spacedouut/linux/blob/9c213b0ca5d4943d4e2bd7c651c0331623f8369a/arch/arm64/boot/dts/qcom/msm8998.dtsi#L4103-L4134
[games]: https://partner.steamgames.com/doc/steamhardware/steamframe/compatibility
