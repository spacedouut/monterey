#!/bin/bash
# SPDX-License-Identifier: Unlicense
# Build a self-contained, storage-read-only USB reader. No headset access.
set -euo pipefail
if [[ $# != 4 ]]; then
	echo "Usage: $0 kernel-source reader-build arm64-busybox output.img" >&2
	exit 2
fi
src=$(realpath "$1")
out=$(realpath "$2")
busybox=$(realpath "$3")
here=$(dirname "$(realpath "$0")")
tools=$src/tools/testing/overpressure/monterey
boot=$out/arch/arm64/boot
dtb=$boot/dts/qcom/msm8998-oculus-monterey-pvt-sdc-reader.dtb
"$tools/check-board.py" --pvt-sdc --reader "$dtb"
file -Lb "$busybox" | grep -q 'ARM aarch64.*statically linked'
for option in SCSI_UFS_QCOM PHY_QCOM_QMP_UFS BLK_DEV_SD EFI_PARTITION EXT4_FS USB_CONFIGFS_ACM; do
	grep -qx "CONFIG_$option=y" "$out/.config"
done
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
"${CROSS_COMPILE:-aarch64-linux-gnu-}gcc" -Os -static -nostdlib -no-pie -s -I"$src/tools/include/nolibc" "$here/stream.c" -o "$work/stream"
for tool in return-to-fastboot display/show-eyes; do
	"${CROSS_COMPILE:-aarch64-linux-gnu-}gcc" -Os -static -nostdlib -no-pie -s \
		-fno-asynchronous-unwind-tables -fno-stack-protector \
		-I"$src/tools/include/nolibc" "$tools/$tool.c" -o "$work/${tool##*/}"
done
"$out/usr/gen_init_cpio" -t 0 - <<EOF_CPIO | gzip -n >"$work/ramdisk"
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
nod /dev/console 0600 0 0 c 5 1
file /bin/busybox $busybox 0755 0 0
slink /bin/sh busybox 0777 0 0
file /bin/return-to-fastboot $work/return-to-fastboot 0755 0 0
file /bin/show-eyes $work/show-eyes 0755 0 0
file /layout $here/layout.txt 0444 0 0
file /init $here/init 0755 0 0
file /bin/scan $here/scan 0755 0 0
file /bin/stream $work/stream 0755 0 0
file /bin/serve $here/serve 0755 0 0
EOF_CPIO
gzip -dc "$boot/Image.gz" | cmp - "$boot/Image"
cat "$boot/Image.gz" "$dtb" >"$work/kernel"
cmdline="androidboot.configfs=true androidboot.hardware=monterey bootver=1596585601"
cmdline+=" cursysver=1596585601 minsysver=1 buildvariant=user rdinit=/init"
cmdline+=" clk_ignore_unused pd_ignore_unused regulator_ignore_unused loglevel=7"
mkbootimg --header_version 0 --base 0 --pagesize 4096 \
	--kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0xf00000 --tags_offset 0x100 \
	--os_version 10.0.0 --os_patch_level 2024-07 --cmdline "$cmdline" \
	--kernel "$work/kernel" --ramdisk "$work/ramdisk" --output "$work/boot.img"
magiskboot sign "$work/boot.img"
magiskboot verify "$work/boot.img"
unpack_bootimg --boot_img "$work/boot.img" --out "$work/check" >/dev/null
cmp "$work/kernel" "$work/check/kernel"
cmp "$work/ramdisk" "$work/check/ramdisk"
(set -C; cat "$work/boot.img" >"$4")
sha256sum "$4"
