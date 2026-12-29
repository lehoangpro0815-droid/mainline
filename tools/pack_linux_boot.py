#!/usr/bin/env python3
"""Pack a standalone mainline-Linux Android boot image for j2y18lte.

Uses the same Samsung boot-image layout as the Android bring-up packer, but
with a Linux command line and a generic initramfs (no Android init/ramdisk).
"""
import argparse
import hashlib
import os
import struct


def pad(data, page_size=2048):
    rem = len(data) % page_size
    return data + (b"\x00" * (page_size - rem) if rem else b"")


def pack_boot(kernel_path, ramdisk_path, dtb_path, out_path):
    page_size = 2048
    kernel_addr = 0x80080000
    ramdisk_addr = 0x82000000
    second_size = 0
    second_addr = 0x80f00000
    tags_addr = 0x81e00000
    os_version = 0x12000161
    board_name = b"SRPQH15A000KU\x00\x00\x00"
    cmdline = (
        "console=tty0 console=ttyMSM0,115200,n8 rdinit=/init "
        "panic=10 loglevel=7 printk.devkmsg=on "
        "androidboot.hardware=qcom androidboot.bootdevice=7824900.sdhci"
    )

    with open(kernel_path, "rb") as f:
        kernel = f.read()
    with open(ramdisk_path, "rb") as f:
        ramdisk = f.read()
    with open(dtb_path, "rb") as f:
        dtb = f.read()

    dt_size = len(dtb)
    sha = hashlib.sha1()
    sha.update(kernel)
    sha.update(struct.pack("<I", len(kernel)))
    sha.update(ramdisk)
    sha.update(struct.pack("<I", len(ramdisk)))
    if dt_size > 0:
        sha.update(dtb)
        sha.update(struct.pack("<I", dt_size))
    id_digest = sha.digest()

    header = bytearray(page_size)
    header[0:8] = b"ANDROID!"
    struct.pack_into(
        "<10I",
        header,
        8,
        len(kernel),
        kernel_addr,
        len(ramdisk),
        ramdisk_addr,
        second_size,
        second_addr,
        tags_addr,
        page_size,
        dt_size,
        os_version,
    )
    header[48:64] = board_name
    header[64 : 64 + len(cmdline)] = cmdline.encode("latin1")
    header[576 : 576 + len(id_digest)] = id_digest

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header)
        f.write(pad(kernel, page_size))
        f.write(pad(ramdisk, page_size))
        f.write(dtb)
        f.write(b"SEANDROIDENFORCE")

    print(f"Generated {out_path} ({os.path.getsize(out_path)} bytes)")
    print(f"  Kernel:  {len(kernel)} bytes")
    print(f"  Ramdisk: {len(ramdisk)} bytes")
    print(f"  DTB:     {dt_size} bytes")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", required=True)
    ap.add_argument("--ramdisk", required=True)
    ap.add_argument("--dtb", required=True)
    ap.add_argument("--boot-out", required=True)
    args = ap.parse_args()
    pack_boot(args.kernel, args.ramdisk, args.dtb, args.boot_out)


if __name__ == "__main__":
    main()
