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

## no-c3-caller dispositions (proposal)

`dispositions.json` proposes `no-c3-caller` for the 93 bodies in the census's "no caller or
reference" group, in the format of `evidence/c3-snowball-05/dispositions.json`. Each was checked
three ways:
1. `caller_census.py` finds no relocation in any pinned C3 archive.
2. A separate `objdump -r` pass over every section of the seven Wi-Fi archives finds no relocation
   naming the body or its section symbol, so neither function-pointer tables in `.data`/`.rodata` nor
   section-relative calls refer to it.
3. No ESP-IDF source, header, ld or lf file mentions it, and the C3 ROM linker scripts don't bind it.

The coordinator decides how the ledger records them.
