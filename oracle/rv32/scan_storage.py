# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pinned section anchors for candidate access to retail scan timing storage."""

# Symbol supplied to C, input section, stock anchor, and RV32 fixture offset.
SCAN_STORAGE = (
    ("app_scan_params", ".bss.app_scan_params", ".LANCHOR9", 0x3100),
    ("s_current_channel_duration", ".bss.s_current_channel_duration", ".LANCHOR14", 0x3110),
    ("s_current_max_scan_duration", ".bss.s_current_max_scan_duration", ".LANCHOR11", 0x3114),
    ("s_current_scan_duration", ".bss.s_current_scan_duration", ".LANCHOR12", 0x3118),
    ("s_max_scan_duration", ".data.s_max_scan_duration", ".LANCHOR13", 0x311c),
)

SCAN_IMPORTS = {
    "scan_set_current_scan_times": ("app_scan_params",),
    "scan_set_max_offchan_duration": ("s_current_max_scan_duration",),
    "scan_reset_offchan_duration": ("s_current_channel_duration", "s_current_max_scan_duration",
                                    "s_current_scan_duration", "s_max_scan_duration"),
}
