#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy C-3: the developer-supplied PHY init data for CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION.

    phy-init-custom.py DEFAULT_BIN CUSTOM_BIN

DEFAULT_BIN is the phy_init_data.bin ESP-IDF builds from components/esp_phy/esp32c3/phy_init_data.c
(PHY_INIT_MAGIC "PHYINIT\\0", 128 params bytes, PHY_INIT_MAGIC). CUSTOM_BIN is the same file with
exactly three params bytes changed (coordinator ruling 2026-12-18): 73 and 74 (the 15-bit channel
frequency offset, kept 0) and 75 = 1, the byte register_chipv7_phy_init_param copies to the flag that
gates register_chipv7_phy's chip_v7_set_chan_offset(0) call (-> phy_freq_correct). Every TX-power,
channel and regulatory byte keeps ESP-IDF's default. Prints the sha256 of both files and every byte
that differs; refuses if the default already differs from what is expected or more would change."""
import hashlib
import sys
from pathlib import Path

MAGIC = b"PHYINIT\0"
PARAMS = 128
CHANGES = {73: 0x00, 74: 0x00, 75: 0x01}


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    default = Path(sys.argv[1]).read_bytes()
    if len(default) != 2 * len(MAGIC) + PARAMS or not (default.startswith(MAGIC) and default.endswith(MAGIC)):
        raise SystemExit(f"{sys.argv[1]}: not a {PARAMS}-byte PHY init data image with PHY_INIT_MAGIC at both ends")
    custom = bytearray(default)
    for index, value in CHANGES.items():
        custom[len(MAGIC) + index] = value
    diff = [(i, default[i], custom[i]) for i in range(len(default)) if default[i] != custom[i]]
    allowed = {len(MAGIC) + i for i in CHANGES}
    if any(i not in allowed for i, _, _ in diff):
        raise SystemExit("refusing: a byte outside params 73-75 would change")
    Path(sys.argv[2]).write_bytes(bytes(custom))
    print(f"default sha256 {hashlib.sha256(default).hexdigest()} ({len(default)} bytes)")
    print(f"custom  sha256 {hashlib.sha256(custom).hexdigest()} ({len(custom)} bytes)")
    print(f"changed bytes: {len(diff)} (file offset = params index + {len(MAGIC)})")
    for i, old, new in diff:
        print(f"  params[{i - len(MAGIC)}] (file offset {i}): 0x{old:02x} -> 0x{new:02x}")
    if not diff:
        print("  none: the default already has these values")


if __name__ == "__main__":
    main()
