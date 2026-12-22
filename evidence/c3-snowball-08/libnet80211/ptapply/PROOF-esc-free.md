<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Escape row `free_bss_info` 0x54: `_free` never writes `g_ic` (COMPLETE, for review)

Author: pt-apply (claude/pt-apply), 2026-12-21. For review together with
[../proofs2/ESCAPES-gic.md](../proofs2/ESCAPES-gic.md), premise E of
[../proofs2/PROOF-wcp-gic116.md](../proofs2/PROOF-wcp-gic116.md) and §4 of
[../proofs2/PROOF-sta_rx_eapol.md](../proofs2/PROOF-sta_rx_eapol.md). It does not edit those files:
the owning lane applies the row change if the review accepts it.

## The row

`free_bss_info` 0x54 is a tail call through OS-adapter slot 176 (`_free`) with a0 = the function's
argument. The globflow census reports a0 as possibly `g_ic`-derived (offset 304), and the row stayed
open because the argument's provenance needs a heap points-to lemma. Premise E needs: the callee does
not write `g_ic`+116..119 (or +509) from another task, during the call or later through a retained
copy.

This proof uses neither the argument's provenance nor the callers of `free_bss_info`.

## Lemma F: in the default build, `_free(p)` writes no byte of `g_ic`, for any p

1. **What slot 176 is.** The default C3 adapter sets `._free = free`
   (`esp_wifi/esp32c3/esp_adapter.c:626`). `free` is `esp_libc/src/heap.c:32..35`:
   `heap_caps_free(ptr)`.
2. **heap_caps_free** (`heap/heap_caps_base.c:64..89`):
   - `ptr == NULL` returns.
   - The IRAM-alias branch (line 70) needs `!esp_dram_match_iram()` (true on the C3: SOC_DRAM_LOW
     0x3FC80000 ≠ SOC_IRAM_LOW 0x4037C000, `soc/esp32c3/include/soc/soc.h:149..152`) and
     `esp_ptr_in_diram_iram(ptr)`, an address in 0x40380000..0x403E0000. `g_ic` is a DRAM
     (0x3FC8xxxx) address, so this branch is not taken for any `g_ic`-derived pointer. For other
     pointers it only reads `ptr[-1]`.
   - `find_containing_heap(p)` (`heap/heap_private.h:73..83`) returns the registered heap whose
     `[start, end)` contains p, or NULL.
   - `assert(heap != NULL && ...)` (line 80). Assertions are enabled by default
     (`COMPILER_OPTIMIZATION_ASSERTIONS_ENABLE`, the default of the "Assertion level" choice in
     ESP-IDF's top-level Kconfig). A failed assert calls `abort()`.
   - `multi_heap_free(heap->heap, p)`; `CONFIG_HEAP_TASK_TRACKING` and heap tracing are off by default,
     so lines 82..84 and the trace hook compile to nothing.
3. **`g_ic` is in no registered heap.** `g_ic` is `.bss.g_ic` of `ieee80211.o`, mapped into
   `.dram0.bss`, which lies between `_data_start` and `_heap_start`
   (`esp_system/ld/ld.dram.sections`, `ld.heap.sections`). The C3 memory layout reserves exactly that
   range from every heap: `SOC_RESERVE_MEMORY_REGION(&_data_start, &_heap_start, dram_data)`
   (`heap/port/esp32c3/memory_layout.c:94`). So for p inside `g_ic`, `find_containing_heap` returns
   NULL and the assert aborts before any write. Abort is a defined terminal outcome
   (**[P-abort]**, 2026-12-21 rulings: n80-proofs2 questions; the 12-18 assert-hang precedent).
4. **p inside a registered heap.** `multi_heap_free` (TLSF) writes the freed block's header and
   free-list links, its physical neighbours' headers, and the pool's control structure, all inside
   `[heap->start, heap->end)`, plus the heap's lock and the critical-section nesting state of the
   FreeRTOS port. None of that memory is `g_ic`. An execution
   in which the heap metadata was already corrupted is past a retail memory-safety violation, i.e.
   UB, and is out of domain by the UB-window ruling: this proof names it **W-HEAP** ("executions after
   a heap metadata corruption").
5. **No retained copy.** `free` keeps no pointer for later use by other code. (Freed contents may be
   handed out again by a later allocation; that is heap memory, not `g_ic`.)

An application that registers a heap region over library static memory (`heap_caps_add_region`
over `.bss` it does not own) corrupts retail memory and is UB, not domain; it is part of W-HEAP.

## Result for the row

Whatever a0 holds at `free_bss_info` 0x54, the call writes nothing in `g_ic`, now or later.
The row moves from **O** to a new class **F** ("`_free`: writes only heap memory, or aborts on a
static pointer"). The same lemma also covers every other `_free` row of ESCAPES-gic.md (classes P and NS
there settle them already; F is an alternative that needs no context).

With this row settled, premise E of PROOF-wcp-gic116.md has one open row left,
`ieee80211_crypto_encap` 0x72. [PROOF-esc-crypto_encap.md](PROOF-esc-crypto_encap.md) addresses it.

## Reproduce

All references are to ESP-IDF v6.1.1 (`git -C $IDF_PATH describe --tags` = v6.1.1):

```sh
sed -n 620,630p $IDF_PATH/components/esp_wifi/esp32c3/esp_adapter.c
sed -n 28,36p   $IDF_PATH/components/esp_libc/src/heap.c
sed -n 64,89p   $IDF_PATH/components/heap/heap_caps_base.c
sed -n 73,83p   $IDF_PATH/components/heap/heap_private.h
sed -n 84,108p  $IDF_PATH/components/heap/port/esp32c3/memory_layout.c
grep -n '_data_start\|\.dram0\.bss\|_bss_end' $IDF_PATH/components/esp_system/ld/ld.dram.sections
grep -n '_heap_start' $IDF_PATH/components/esp_system/ld/ld.heap.sections
grep -n 'COMPILER_OPTIMIZATION_ASSERTION' -A3 $IDF_PATH/Kconfig
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=free_bss_info libnet80211.a   # not tracked
```
