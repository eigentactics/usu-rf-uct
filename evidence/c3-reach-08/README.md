<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 08: the trace route for bodies coverage cannot instrument

`C3_COVERAGE` uses `-finstrument-functions`, which inserts a call into each body. Two kinds of body
cannot take that call:
- **naked** bodies, which have no frame for it;
- **pass-through** bodies (`tools/coverage_unsafe.py`), whose retail code forwards argument registers
  the C does not declare. The hook call clobbers them.

Coverage left both kinds out. This fixture reaches them another way.

## Method

`tools/wrap_trace.py` gives each such body a linker `--wrap` trampoline:

    __wrap_F:  addi sp, sp, -16 ; sw t0, 12(sp)
               lui t0, %hi(slot_F) ; sw ra, %lo(slot_F)(t0)
               lw t0, 12(sp) ; addi sp, sp, 16
               j __real_F

It records the caller's return address and changes no register.
- **Placement.** Each trampoline sits in F's own region, IRAM or flash, taken from a prior build's ELF.
  That is what lets a direct `j` reach F.
- **Linking.** Each trampoline is in its own object. It is linked only when a caller references F,
  so wrapping adds no body to the image.
- **Dump.** At the end of the diagnostic, `probe.c` prints the slots in the `COVER` format.

`tools/wrap_trace_report.py` then keeps a caller only when the instruction ending at the return
address is a call that can reach F:
- a `jal` to F or `__wrap_F`;
- an `auipc` + `jalr` call to either;
- an indirect `jalr`.

For an indirect `jalr` the target is not known: the tool accepts any indirect `jalr` that ends at
the return address. So for those rows the named caller is the function that holds the return
address, and the record cannot rule out that the indirect call went to another function which then
tail-jumped into the body (the direct-call form of that pattern is what the tool rejects as a tail
entry). Entry into the body is certain in every case. This applies to 14 of the 215 receipts here.

For return addresses inside the mask ROM, it checks ESP-IDF's ROM ELF (`esp32c3_rev3_rom.elf`; the
board is revision v0.4). A body entered by a tail jump leaves its grand-caller's return address. It is
recorded as "caller unattributed" and does not count. These receipts carry method `trace`.

The coordinator approved the design with three checks, and all three hold:
1. **t0.** The trampoline saves and restores t0. The scan of every wrapped retail body for a t0 read
   on its entry path found none (271 scanned).
2. **Attribution.** Of 218 slots filled in the full round, 215 have an attributable caller: 175
   `jal`, 26 `call`, 6 indirect `jalr`, and 8 indirect `jalr` from mask-ROM function tables. 3 were
   tail entries and are not counted.
3. **Negative control.** `hal_set_sta_light_sleep_wake_ahead_time` is a linked body that the
   instrumented rounds of c3-reach-01 and 02 never reached; light sleep is never enabled. It was
   wrapped in both rounds, and its slot stayed empty in both.

## Rounds

Both are paired rounds on a C3 SuperMini against the host test AP on channel 1 (board 10 dBm, AP
0 dBm), with the extra, candidates-01, candidates-02 and reach phases. The retail image ran first,
then the traced archive-out source image. Both passed, and all 161 `CAND` lines matched retail in
both rounds. (The published files record the pass verdicts; the line match and the board's 10 dBm
cap are from the unpublished serial log and build records.)

| Round | Wrapped (linked) | Seen | Attributable |
|---|---:|---:|---:|
| `trace-libphy-naked-20261207T003806` (validation) | 21 | 20 | 20 |
| `trace-wifi-20261207T004428` | 272 | 218 | 215 |

The validation round wrapped libphy's naked bodies only. The full round wrapped every naked or
pass-through candidate of `libpp`, `libphy`, `libcoexist` and `libcore` that was linked.

## Images and audits

The images were built by `tools/check-wifi-workloads.sh` (`C3_WRAP_TRACE_DIR`) from branch
`claude/c3-reach` at 9ce5c24b, with the asm-label fix of the next commit. `audits-and-limits.json`
records both builds:
- 1,600 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail Wi-Fi code;
- every archive marked out is absent;
- graded-built, shadow and data audits: 0 findings.

## Result and limits

215 candidates become whole: libpp 120, libphy 84, libcoexist 9, libcore 2. Of the traced set, these
stay candidate, each listed in `audits-and-limits.json`:
- 68 bodies are not linked in this configuration;
- 53 were wrapped but never entered through the wrapper (not called by these workloads, or called
  only from mask-ROM tables or from inside their own object, which `--wrap` cannot redirect);
- 3 were entered only by tail jumps.
