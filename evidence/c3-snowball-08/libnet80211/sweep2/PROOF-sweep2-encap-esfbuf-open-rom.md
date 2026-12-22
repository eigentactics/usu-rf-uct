<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-sweep2-encap-esfbuf-open-rom: ieee80211_encap_esfbuf 0x36, with its slot and ROM readers counted

Author: n80-sweep2 (libnet80211 fan-out), 2026-12-22. **Approved by independent review 78** (2026-12-22, site 0x36; [REVIEW-78.md](REVIEW-78.md)). The entries are in
`tools/infeasible_sites.json`.

Method: the same as PROOF-refresh-decap-open-rom (review 66, approved), which follows
PROOF-ht-open-rom (review 56, approved). guardnn handles the flash callers. Review 56's own tools
handle the rest, unmodified: `infeasible-review-56/tools/taint56.py` for the `net80211_funcs` slot
readers in flash and ROM, and `romref56.py` for references to the ROM reader. Archive:
`libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`, member
`ieee80211_output.o`, section `.wifi0iram.20`.

## Site

| Body | Site | Test | Before it | Other one-way sites |
|---|---|---|---|---|
| `ieee80211_encap_esfbuf` | 0x36 | `s2` NULL (`beqz`) | prologue stores; `s2` is set from the entry `a0` at +0x1a and not written again before +0x36 (the instructions between set `s0`, `s3`, `s6` and branch on `a2`) | 0x3e (`ni->vap`, node points-to debt) |

The NULL arm calls `wifi_log` and then `j .` (an assert hang). The body stays `partial` because of
0x3e. In [census.json](census.json) the site is class "proof for review"; if this proof is
approved it becomes approved.

## Claim

In every in-domain execution, `ieee80211_encap_esfbuf` is entered with `a0` non-NULL.

## Argument

1. **Which code is linked.** `esp32c3.rom.ld:892` and `esp32c3.rom.eco7.ld:38` comment out
   `ieee80211_encap_esfbuf`, and no other C3 ROM script names it. So every image links the flash
   body, and the ROM's own copy at 0x4000185c is a different body.
2. **Every relocation naming the body.** guardnn `callers.py` over all 17 archives
   (`strength-ht/guardnn`, unmodified) finds:
   - two direct calls, both with `a0` NN, with and without `GUARDNN_NO_PLUS`:
     `ieee80211_output_process` (`.wifi0iram.8`) +0x234 and `ieee80211_encap_keep_alive_data` +0xea;
   - two `REF` lines, `net80211_funcs_init` +0xe6/+0xea (HI20/LO12 address formation). The address is
     stored at +0xee into slot 52 of the table `net80211_funcs` points to;
   - no `MID` line.

   No `[P-abort-PMP]` rule is needed.
3. **No flash code reads slot 52.** `taint56.py flash` over each of the 17 archives reads only slots
   132, 192, 196, 200, 204, 208 and 212. That is the same set review 56 F4 and refresh's
   rom-slot96.txt found ([rom-slots.txt](rom-slots.txt), last block).
4. **The only ROM slot-52 reads are in ROM `ieee80211_output_process`, which cannot run.**
   - `taint56.py rom` over rev0, rev3 and rev101, with objdump comments and comment-stripped with
     `LO12SEED=1`, finds exactly one slot-52 read per revision. It is in the ROM copy of
     `ieee80211_output_process`: rev0 0x400439c6, rev3 0x40044162, rev101 0x40046338.
   - `romref56.py` (review 56 F2's reference tool) finds every reference to that body's range and to
     its stub `__call_ieee80211_output_process` (0x40001868) in each ROM: direct jump and branch
     targets, lui/auipc constant formation, and 32-bit words at any 2-byte alignment in all loaded
     sections. The only reference in each revision is the stub's own jump to the body: 0 constant
     formations, 0 data words, and 0 references to the stub.
   - Flash and IDF side:
     - `esp32c3.rom.ld:895` comments out `ieee80211_output_process`, and no other C3 ROM script
       names it or the stub address.
     - The only undefined references to the name in the 17 archives are `ieee80211_api.o`'s.
       Because of that comment they bind to the flash `ieee80211_output_process`.
     - No pinned archive or ESP-IDF source names `rom_ieee80211_output_process`. The `grep -rlw` hits
       for `ieee80211_output_process` (over `components/`, `examples/`, `tools/`) are
       `esp32c3.rom.ld`, where it is commented out, and other chips' ROM scripts. The hits for
       `ieee80211_encap_esfbuf` are `esp32c3.rom.ld` and `esp32c3.rom.eco7.ld` (both commented out)
       and other chips' ROM scripts.
5. So every entry into the flash body is one of the two direct calls of step 2, and each passes a
   non-NULL `a0`.

## Domain points

- **Registers, not memory.** The guard tests the register that is passed. No task, ISR or app
  callback can change it, and only `s0`–`s11` are kept across calls.
- **Scope.** The claim is only that the entry argument is non-NULL. No frame contents are involved.
- **No faults-first, no retail UB window.**
- **Chip revision.** The ROM reference census covers rev0, rev3 and rev101. With rev101 (eco7, a
  non-default minimum revision) the body is still flash-linked, because eco7 also comments it out.

## Reproduction

From this directory, with riscv32-esp-elf binutils on `PATH`:

    T=../../infeasible-review-56/tools
    for r in rev0 rev3 rev101; do
      E=~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf
      riscv32-esp-elf-objdump -d $E > $r.dis            # not committed (ROM disassembly)
      python3 $T/taint56.py rom $r.dis | grep SLOT-READ
      sed 's/#.*$//' $r.dis > $r.nc.dis
      LO12SEED=1 python3 $T/taint56.py rom $r.nc.dis | grep SLOT-READ
      uv run --no-project --with pyelftools==0.32 python3 $T/romref56.py $E $r.dis ieee80211_output_process
    done
    while read h p; do riscv32-esp-elf-objdump -dr $IDF_PATH/$p > a.dis
      python3 $T/taint56.py flash a.dis | grep SLOT-READ; done < <(grep -v '^#' ../../../../sdk/c3-radio-archives.sha256)
    (cd ../strength-ht/guardnn && python3 callers.py ieee80211_encap_esfbuf a0 ARCHIVES...)

[rom-slots.txt](rom-slots.txt) holds the filtered outputs. In each `DIRECT` line, the ROM
instruction text is replaced by a description.
