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
