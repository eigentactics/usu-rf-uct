<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 snowball 08: libnet80211 reach census (desk)

`census.json` summarises `tools/caller_census.py --archive libnet80211.a` for the libnet80211 ledger
bodies that have no reach receipt yet, grouped by how each could be reached:
- a public API, either through a caller or because the body is the API itself;
- an ESP-IDF internal (`esp_private`) caller;
- a table or dispatch entry only (timer and ioctl handlers);
- no caller or reference;
- a ROM linker-script binding.

It is a desk census only. No board round has used it yet.

`caller_census.py` now treats a ledger entry without an `archive` field as `libnet80211.a`, the
convention `tools/rom-override/rom_override.py` already uses.

Regenerate (then group as described in `census.json`'s note):

    . $IDF_PATH/export.sh
    python3 -B tools/caller_census.py --archive libnet80211.a --json census-full.json
