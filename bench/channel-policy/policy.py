# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Emit a blind, register-level task for one C3 channel-eligibility function."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "leaf-campaign"))
from packet import DIGEST, sdk_archive, tool

FAMILY = "channel eligibility"
MEMBER = "ieee80211_regdomain.o"
PREFIX = "ieee80211_regdomain_"
RANGE = PREFIX + "chan_in_range"
CHECK = PREFIX + "check_channel"
AP = PREFIX + "check_ap_channel"
CALLEES = {
    RANGE: ("chm_get_band_from_chan", PREFIX + "max_chan", PREFIX + "min_chan"),
    CHECK: ("chm_check_channel_is_valid", RANGE),
    AP: ("chm_check_channel_is_valid", "chm_get_band_from_chan", PREFIX + "ap_max_chan", PREFIX + "ap_min_chan"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=CALLEES)
    args = parser.parse_args()
    name = args.target
    print(f"""Implement {name} for the pinned ESP32-C3 ESP-IDF RV32IMC firmware.
Return one standalone C translation unit as plain text. Include stdint.h.
Use the external symbol and register-level prototype shown here. Preserve its
observable calls, arguments and return value. The retail callers pass a channel
number zero-extended from a byte. The target returns its scalar result in a0.
The helpers use the same one-argument, one-register calling convention.

Archive: libnet80211.a SHA-256 {DIGEST}
Member: {MEMBER}
Prototype: uint32_t {name}(uint32_t channel);
Available external functions:""")
    for callee in CALLEES[name]:
        print(f"extern uint32_t {callee}(uint32_t);")
    with tempfile.TemporaryDirectory() as directory:
        obj = Path(directory, MEMBER)
        obj.write_bytes(subprocess.check_output(["ar", "p", sdk_archive(), MEMBER]))
        dis = subprocess.check_output([tool("objdump"), "-dr", "--no-show-raw-insn", "-j", ".text." + name, obj],
                                      text=True)
    print()
    print("\n".join(row for row in dis[dis.index("Disassembly of section"):].splitlines()
                    if "R_RISCV_RELAX" not in row))


if __name__ == "__main__":
    main()
