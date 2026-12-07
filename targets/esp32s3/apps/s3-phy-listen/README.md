<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# s3-phy-listen

Receive-only ESP32-S3 listener for the libphy A/B (`targets/esp32s3/phy_ab/README.md`): Wi-Fi mode
NULL, promiscuous receive, channel hopping (never channel 11). It never transmits. It logs every
intact frame whose transmitter (addr2) is a listed board MAC, with RSSI, noise floor and rate, and a
per-dwell window line with all/FCS-failed frame counts. Output format is in the header of
`main/s3_phy_listen.c`; `bench/app-ab/phy_listen.py record` drives it and `join` matches frames
to run_ab.py runs and phases.

    source ~/esp/esp-idf/export.sh
    idf.py set-target esp32s3 build
    python -m esptool --chip esp32s3 --port PORT write-flash 0x0 build/bootloader/bootloader.bin \
        0x8000 build/partition_table/partition-table.bin 0x10000 build/s3_phy_listen.bin

Board: `s3-listener` on $BUILD_HOST (inventory role: listener).
