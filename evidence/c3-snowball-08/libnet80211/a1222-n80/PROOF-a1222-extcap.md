<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_add_extcap 0x7e: g_ic+572 bit 0 is clear in domain (for review; census residuals)

Author: claude/a1222-n80, 2026-12-22. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member
`ieee80211_output.o`.

## Site

0x76 `lw a5,572(s1)` (s1 = g_ic), `andi a5,a5,1`, then 0x7e `beqz a5,.L314`. The fall-through (bit 0
set: STA 20/40 coexistence enabled) is claimed infeasible. Case 3 sets the word to 1 and is labelled.
Its twin with the word 0 is appended (`twin_zero`) and reaches 0x6e's other arm in domain.

## Argument

1. **Writers by census.** I ran the anchor- and addend-aware `globflow.py` (`../globals/`) over
   libnet80211 with the C3 ROM linker-script names, for target g_ic:572-575. It reports:
   - **direct stores:** only `wifi_ioctl_ht2040_set` +0x32 and +0x64 (`sw …,572(s0)`);
   - **bulk writes:** `wifi_init_process` +0x4c memset(g_ic, 0, 760), which writes 0. The other bulk
     rows have constant destinations and lengths that do not reach +572, with two exceptions. One
     is `wifi_connect_process` +0x2b6, a 6-byte memcpy to g_ic + 720 + 6·index, which cannot reach
     +572 for a non-negative index (review 71). The other is the
     `scan_profile_check` +0x640 memcpy to g_ic+492, which the tool lists with an unknown length. Its
     a2 is the word at sp+56, constrained to 5 or 13 at +0x5d6/+0x612/+0x618, as in the approved 0x618
     proof (review 53). So it covers at most +492..+504;
   - **INDEXED rows:** 14, with a base and an unbounded or table-sized index, for example the node
     table at +320 and the TIM bitmap at +431;
   - **escape groups:** 97 ESC rows. These are the same residual classes as `../globals/CENSUS-g_ic.md`,
     and they are not triaged here.
2. **The direct writer is not reached in domain.** `wifi_ioctl_ht2040_set` is reached only through
   `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX, …)`. That is an esp_private API, outside
   the domain by the 12-18 domain sentence (`esp_private` headers are not public); fork n80b gives the
   path.
3. **Initial value.** g_ic is zeroed by `wifi_init_process` on every esp_wifi_init.

So bit 0 is clear in domain, given that none of the INDEXED or escape residuals writes +572.

**Review 71: CONDITIONAL**, on the same residuals. See also CENSUS-a1222-gic436.md, whose row
classes overlap.

**Dependency.** The residuals need index bounds. The node table at +320, for example, needs its
station count, and with a 4-byte stride +572 is slot 63. This is the same open item as the g_ic census
(CENSUS-g_ic.md, "not yet a closed writer set"). If the reviewer requires the residuals closed, 0x7e
stays one-way debt and the label stands.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a; L=$(mktemp -d)
riscv32-esp-elf-objdump -dr --no-show-raw-insn $A > $L/components_esp_wifi_lib_esp32c3_libnet80211.a.s
python3 -B evidence/c3-snowball-08/libnet80211/globals/globflow.py --lst $L --archives $A \
  --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld --target g_ic:572-575 --json /tmp/gic572.json
riscv32-esp-elf-objdump -dr --disassemble=ieee80211_add_extcap --disassemble=wifi_ioctl_ht2040_set $A
```
