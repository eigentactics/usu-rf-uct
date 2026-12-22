<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Escape row `ieee80211_crypto_encap` 0x72: the cipher encap callees write only key+152..159 (COMPLETE, for review)

Author: pt-apply (claude/pt-apply), 2026-12-21. For review together with
[../proofs2/ESCAPES-gic.md](../proofs2/ESCAPES-gic.md), premise E of
[../proofs2/PROOF-wcp-gic116.md](../proofs2/PROOF-wcp-gic116.md) and §4 of
[../proofs2/PROOF-sta_rx_eapol.md](../proofs2/PROOF-sta_rx_eapol.md). It does not edit those files.

## The row

`ieee80211_crypto_encap` 0x72 is `jalr a5` with a0 = s0, the key pointer loaded from a key table
(0x5a), and a5 = word 16 of the cipher descriptor that the key's word 160 points to (0x62, 0x68). The
globflow census gives a0 the `g_ic` offset 420 (the row's `[420, 420]`; [census-gic16.txt](census-gic16.txt)
has the same row for the `g_ic:16-19` target). The row stayed open because its task context was not
settled ([../proofs2/CONTEXT-census.md](../proofs2/CONTEXT-census.md) §2).

This proof does not need the context. It bounds what the callee can write through a0.

## 1. The callees

The cipher descriptors are initialised data. In the 17 pinned archives exactly five data words name an
`*_encap` function, all at offset 0x10 (16) of a descriptor in `libnet80211.a`, next to the decap
function at 0x14 that ESCAPES-gic.md's decap row (`ieee80211_crypto_decap` 0x9e, class P) used:

| Descriptor section | +0x10 | +0x14 |
|---|---|---|
| `.data.ccmp` | `ccmp_encap` | `ccmp_decap` |
| `.data.tkip` | `tkip_encap` | `tkip_decap` |
| `.data.wep` | `wep_encap` | `wep_decap` |
| `.data.gcmp` | `gcmp_encap` | `gcmp_decap` |
| `.data.sms4` | `sms4_encap` | `sms4_decap` |

(`readelf -rW` R_RISCV_32 census over the 17 archives; none of the five names is bound to ROM by
`esp32c3.rom*.ld`.) Like the decap row, this takes the slot's fillers as the call's targets: the key's
descriptor word holds the address of one of these descriptors. That premise is the one the decap row
already rests on (premise C below); this proof adds nothing to it.

## 2. What each callee writes through a0

Each of the five is a leaf except `sms4_encap`, which calls `memcpy` once. Read in full
(`objdump --disassemble=<name>`):

| Callee | Stores whose base is derived from a0 | Other stores | Calls |
|---|---|---|---|
| `ccmp_encap` | `a0+128`: words +24, +28, i.e. key+152..159 | eb (a1) +22; the eb's data descriptor word +4; frame bytes at the new data pointer | none |
| `tkip_encap` | `a0+128`: words +24, +28 (key+152..159) | as ccmp | none |
| `wep_encap` | `a0+128`: words +24, +28 (key+152..159) | as ccmp | none |
| `gcmp_encap` | `a0+128`: words +24, +28 (key+152..159) | as ccmp | none |
| `sms4_encap` | `a0+128`: words +24, +28 (key+152..159) | as ccmp, frame bytes 0..9, `memcpy(frame+10, .LC0, 8)` | `memcpy` (destination the frame, source a constant) |

No callee stores a0 or a value derived from it anywhere, so none keeps a copy for later use. The
"other stores" go through a1 (the eb), through the word at eb+4 and through the data pointer derived
from it, none of which is the `g_ic`-derived register of this row (globflow reports one row per
`g_ic`-derived register at the call; only a0 is listed).

## 3. Result for the row

With a0 = `g_ic`+420, the only `g_ic` bytes the call can write are `g_ic`+572..579. That is disjoint
from +16..19 (PROOF-mbn-gic16.md), +116..119 (PROOF-wcp-gic116.md) and +509 (PROOF-sta_rx_eapol.md),
whichever task runs the call and whenever it runs. The row moves from **O** to an address-bounded class
like T and M ("writes `g_ic`+572..+579 only"); call it **W** (cipher write-back).

**Premise C (shared with the decap row, not new).** The descriptor reached through key+160 is one of
the five in §1. It is a content fact for the key's word 160, which the run-D slot table can state only
once the key object is tracked; the decap row was accepted on the same footing.

With this row and [PROOF-esc-free.md](PROOF-esc-free.md), all 81 rows of ESCAPES-gic.md have a class.

## Reproduce

```sh
for a in $(awk '{print $2}' tools/c3-radio-archives.sha256); do
  riscv32-esp-elf-readelf -rW $IDF_PATH/$a | grep R_RISCV_32 | grep -E '(ccmp|tkip|wep|gcmp|sms4)_(en|de)cap'
done
grep -E 'ccmp|tkip|wep|gcmp|sms4' $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom*.ld    # no match
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
for f in ieee80211_crypto_encap ccmp_encap tkip_encap wep_encap gcmp_encap sms4_encap; do
  riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $A; done     # not tracked
```
