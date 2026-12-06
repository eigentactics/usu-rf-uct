<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Diagnostic firmware and a first disassembly

The diagnostic build flashed a second-stage bootloader at `0x0`, a partition
table at `0x8000`, and its app at `0x10000`. These are SPI-flash offsets.
Addresses such as `0x4204b53c` are CPU addresses from the linked ELF. The
bootloader maps flash-backed code and loads RAM-backed sections. The chip's
first-stage ROM is present before any of those writes.

## What the radio archives contributed

The diagnostic linker map lists nine precompiled radio archives as inputs.
Five contributed executable sections, from 73 object files. The measured
total was 238,842 bytes across `.flash.text` and `.iram0.text`, about 41%
of those output sections. This excludes data and ROM code.

| Archive | Linked code | Global code names in archive | Names also defined in app ELF |
|---|---:|---:|---:|
| net80211 | 138.0 KiB | 1,096 | 608 |
| pp | 60.7 KiB | 879 | 456 |
| phy | 34.3 KiB | 291 | 182 |
| core | 314 bytes | 4 | 3 |
| mesh | 60 bytes | 548 | 1 |
| ESP-NOW, SmartConfig, WAPI, BT baseband | 0 | 197 | 0 |
| **Total** | **238,842 bytes** | **3,015** | **1,250** |

The symbol count is unique defined global text and weak names from GNU
`nm`. Names can include internal helpers and aliases. The intersection
with the application ELF is by name. An archive is a collection of object
files, and the linker can discard individual sections.

Archive relocation records show that `sta_recv_mgmt` calls
`ieee80211_parse_beacon` and `scan_parse_beacon`. In a separate
instruction-RAM path, `pm_on_beacon_rx` calls `pm_parse_beacon` and
`pm_rx_beacon_process`. This establishes call sites. It leaves the branch
conditions and connected-station behavior to be verified. The diagnostic
only exercised unassociated scans. The WPA station handshake has source in
ESP-IDF's `components/wpa_supplicant`, including `wpa_sm_rx_eapol`.

## Start with the ELF

From the project root after sourcing ESP-IDF:

```sh
elf=local/diagnostic/c3_diagnostic.elf
riscv32-esp-elf-readelf -h -S "$elf"
riscv32-esp-elf-nm -S --defined-only "$elf" | rg 'scan_parse_beacon|pm_on_beacon_rx'
riscv32-esp-elf-objdump -d --disassemble=scan_parse_beacon "$elf"
```

This is little-endian RV32. At function entry `a0` is the first argument,
`a1` the second, `sp` the stack pointer, and `ra` the return address.
The leftmost address advances by either two or four bytes because the
instruction stream includes compressed encodings. The listing itself is not reproduced here; run objdump on your own
copy of the pinned archive (see sdk/).

Read that as a 32-bit load from the first argument plus 44, then a
160-byte stack allocation and a register save. At this point the field's
meaning is unknown. Record the observed offset, inspect the callers for what
they pass as `a0`, and name the field only when usage supports it. This is
the same discipline as recovering a C++ object layout from member offsets.

For a first decompiler exercise, import the platform milestone ELF into
Ghidra as a little-endian 32-bit RISC-V ELF and compare `app_main` with
`main/main.c`. Let ELF import provide the memory layout and symbols. Then
import the diagnostic ELF and repeat with `scan_parse_beacon`, using the
map to identify the archive member. An unlinked archive member may contain
unresolved calls. The linked ELF resolves many of them and preserves the
application addresses. Follow ROM calls using Espressif's revision-matched
ROM ELF where needed. Model peripheral register accesses separately from
ordinary RAM accesses.

The command-line disassembly above was checked against the preserved ELF.
The Ghidra walkthrough is a suggested exercise.

## Local evidence fingerprints

| File | SHA-256 |
|---|---|
| `local/original-flash.bin` | `9a4b8a001b605d24bac52dfb157656d1f16ef8a06726842cd546046466378daa` |
| `local/diagnostic/c3_diagnostic.elf` | `6d7134d97ad4cfea4f977021d11c2002dcbcdbee617898f85134ccd34e10aab9` |
| `local/diagnostic/c3_diagnostic.bin` | `baf824a99f48cd11f69d85260f95b1f6305e111eec53dd920b871bdb8812378e` |
