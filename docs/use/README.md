# Check the USB connection

With the Monterey plugin loaded in Overpressure, connect one Quest 1 with a USB data cable.
Open **Meta Quest 1** and choose **Status**. The check leaves the headset in its current mode.

| What you see | What it means |
| --- | --- |
| Quest 1 Android | Android answered through USB debugging (ADB). |
| Quest 1 boot menu | The boot menu answered through fastboot. You may also see the board type and the active boot slot, A or B. |
| USB debugging prompt | Look inside the headset. Only approve a computer you trust, then retry. |
| More than one device | Disconnect other phones or headsets and try again. |
| No matching device | Check the cable and the USB mode. The Linux test image uses a separate connection that Status cannot see. |
| Could not run a tool | Check that Overpressure can find both ADB and fastboot on your computer. |

If the model check fails, the plugin leaves the device unidentified. The status report omits serial numbers.

## Copy headset files

This step needs a Linux or Mac computer, a data cable, an unlocked Samsung PVT Quest 1 and
at least 3 GiB free. There is no release image yet. First [build the reader](../develop/hardware.md#build-the-reader)
and set its checksum on the computer that will run Overpressure.

1. With the headset off, hold **Volume Down + Power** until the boot menu appears. Release both buttons.
2. Connect the headset. Leave the menu open and choose **Copy headset files** in Overpressure.
3. Leave USB connected while the screens go dark. The large system file takes several minutes.
   The headset returns to the boot menu on its own.
4. Wait for Overpressure to finish checking the files. It prints the folder names for the capture
   and the extracted files. Keep both folders private. They contain headset identifiers and vendor software.

The capture includes both boot images, the active system and modem images, and factory settings.
The updated reader copies the motion sensor calibration when present. The computer extracts Meta’s
tracking software from the saved system image. No extra download is needed.
If the headset has lens slider calibration, the reader also copies its four settings.
The reader leaves your apps, accounts, photos and games alone. The copy is **incomplete for recovery**.
Do not erase Horizon or change boot slots based on it.

If the cable comes loose, wait for the boot menu. If necessary, hold Power to switch off and start again
with Volume Down + Power. An interrupted copy leaves earlier captures alone.
If Overpressure already printed a saved capture folder, [retry extraction offline](../reference/README.md#prepare-and-extract)
without reconnecting the headset.
