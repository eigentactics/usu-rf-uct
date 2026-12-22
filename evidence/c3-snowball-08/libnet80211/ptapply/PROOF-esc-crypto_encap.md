<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Escape row `ieee80211_crypto_encap` 0x72: the cipher encap callees write only key+152..159 (APPROVED, infeasible review 68)

Author: pt-apply (claude/pt-apply), 2026-12-21. For review together with
[../proofs2/ESCAPES-gic.md](../proofs2/ESCAPES-gic.md) and premise E of
[../proofs2/PROOF-wcp-gic116.md](../proofs2/PROOF-wcp-gic116.md). It does not edit those files.

## The row, and the body that runs

**The default image runs the ROM body** (review 68). `esp32c3.rom.ld:907` binds
`ieee80211_crypto_encap = 0x40001898;` unconditionally (the decap line after it is commented out). In
the retail default image the symbol is absolute (`A 0x40001898`) and the flash
`.text.ieee80211_crypto_encap` is listed under "Discarded input sections". So the call that runs is the
`jalr a5` of the **ROM rev3 body** at 0x400458fa (rev101: 0x40047574, under the non-default rev-101
chip-revision Kconfig). The flash body's 0x72, which the ESCAPES-gic row names, is the same call in the
discarded copy; the row should be re-anchored to the ROM rev3 body (or supplemented by it).

Both ROM bodies, read in full (`objdump -d` of `esp32c3_rev{3,101}_rom.elf`), do what the flash body
does: load `g_ic` through `g_ic_ptr`, load `key = *(g_ic + 320 + 4·idx)` (`addi 80; slli 2; add`), then
`a5 = *(*(key + 160) + 16)` and `jalr a5` with a0 = key. Same slot, so the same callees (§1) and the
same lemma (§2). In rev101, a4 = `g_ic` is also live at the jalr (review 68's tracker; romflow.py's
rev101 row in [rom-gic16.txt](rom-gic16.txt)); all five callees write a4 before reading it
(`../proofs2/livein.py` with the ROM bodies: a4 dead in each), class NL.

The globflow census gives the flash call's a0 the `g_ic` offset 420 (the row's `[420, 420]`;
[census-gic16.txt](census-gic16.txt), regenerated with the order-independent globflow of 2026-12-22,
has the same row and offset for `g_ic:16-19` and `g_ic:116-119`; the escape sites that run adds are
classed in [ESCAPES-rom.md](ESCAPES-rom.md) and none of them concerns this call). The row stayed open because
its task context was not settled ([../proofs2/CONTEXT-census.md](../proofs2/CONTEXT-census.md) §2).
This proof does not need the context. It bounds what the callee can write through a0.

## 1. The callees

The cipher descriptors are initialised data. The addend-aware data-word census
([datawords.py](datawords.py), adopted from review 68; output [datawords-cipher.txt](datawords-cipher.txt))
resolves every R_RISCV_32 word in an allocated non-executable section of the 17 pinned archives (4,815
words), through symbol+addend and section-symbol+addend, to the function it points into. Exactly five
words resolve to an `*_encap` function, all at offset 0x10 (16) of a descriptor in `libnet80211.a`,
next to the decap function at 0x14 that ESCAPES-gic.md's decap row (`ieee80211_crypto_decap` 0x9e,
class P) used:

| Descriptor section | +0x10 | +0x14 |
|---|---|---|
| `.data.ccmp` | `ccmp_encap` | `ccmp_decap` |
| `.data.tkip` | `tkip_encap` | `tkip_decap` |
| `.data.wep` | `wep_encap` | `wep_decap` |
| `.data.gcmp` | `gcmp_encap` | `gcmp_decap` |
| `.data.sms4` | `sms4_encap` | `sms4_decap` |

None of the five names is bound to ROM by `esp32c3.rom*.ld`, and the ROM has no cipher descriptors
of its own: in rev3 and rev101 no ROM data word equals the address of a ROM function whose name
contains encap/decap/crypt/cipher (review 68, `romwords.py`; the only hits are BLE handler tables and
`s_encap_amsdu_func`). Control: [controls/run-datawords.sh](controls/run-datawords.sh) adds a
descriptor whose +0x10 word is `.word .text+4` to a copy of libnet80211.a; datawords.py reports it, a
`readelf -rW | grep` census does not.

Like the decap row, this takes the slot's fillers as the call's targets: the key's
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

No callee stores a0 or a value derived from it anywhere, so none keeps a copy for later use. Review 68
confirmed this with a flow-sensitive a0 tracker over the five bodies, and its mutant (an encap with
`sw a0,8(a1)` and `sw zero,-532(a0)`, i.e. key−404 = `g_ic`+16 for key = `g_ic`+420) was reported on
both counts. The
"other stores" go through a1 (the eb), through the word at eb+4 and through the data pointer derived
from it, none of which is the `g_ic`-derived register of this row (globflow reports one row per
`g_ic`-derived register at the call; only a0 is listed).

## 3. Result for the row

With a0 = `g_ic`+420, the only `g_ic` bytes the call can write are `g_ic`+572..579. That is disjoint
from +16..19 (PROOF-mbn-gic16.md), +116..119 (PROOF-wcp-gic116.md) and +509,
whichever task runs the call and whenever it runs. The row moves from **O** to an address-bounded class
like T and M ("writes `g_ic`+572..+579 only"); call it **W** (cipher write-back).

**Premise C (shared with the decap row, not new).** The descriptor reached through key+160 is one of
the five in §1. It is a content fact for the key's word 160, which the run-D slot table can state only
once the key object is tracked; the decap row was accepted on the same footing.

With this row and [PROOF-esc-free.md](PROOF-esc-free.md), all 81 rows of ESCAPES-gic.md have a class.

## Reproduce

```sh
python3 -B datawords.py 'encap|decap' $(awk -v i=$IDF_PATH '{print i"/"$2}' tools/c3-radio-archives.sha256)
controls/run-datawords.sh                       # the hidden-word control
grep -n 'ieee80211_crypto_encap\|ieee80211_crypto_decap' $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld
riscv32-esp-elf-nm local/cumulative-check/retail/c3_diagnostic.elf | grep ' ieee80211_crypto_encap$'   # A 40001898
riscv32-esp-elf-objdump -d --no-show-raw-insn ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf \
  | awk '/<ieee80211_crypto_encap>:/,/^$/'                                       # not tracked
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
for f in ccmp_encap tkip_encap wep_encap gcmp_encap sms4_encap; do
  riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $A; done     # not tracked
python3 -B ../proofs2/livein.py lst --rom ../proofs2/romnames.txt --rom-listing lst/rom_rev0.s \
  --rom-listing lst/rom_rev3.s --rom-listing lst/rom_rev101.s ccmp_encap:a4 tkip_encap:a4 wep_encap:a4 \
  gcmp_encap:a4 sms4_encap:a4
```
