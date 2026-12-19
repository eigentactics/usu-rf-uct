<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# hal_crypto_set_key_entry: 0x5a fall-through infeasible (for review)

`libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`) `hal_crypto.o` `hal_crypto_set_key_entry`. Ledger: 5/9, partial.

**Site.** 0x56..0x5a compute `s0 & 3` and branch with `beqz`. The fall-through (0x5c, a `wifi_log`
warning) needs a key buffer s0 that is not 4-aligned. s0 has one of two values:
- On the aligned-key path (0x24 taken to 0x17e), s0 is the caller's key pointer, already found
  4-aligned at 0x14/0x24. The fall-through is impossible there by construction.
- On the unaligned-key path (0x24 falls through), s0 is the buffer allocated at 0x28..0x38,
  `g_osi_funcs_p->[+360](round_up(len, 4))`, checked non-NULL at 0x3a. Its allocation-failure arm
  (0x3a to 0x72) is held separately and is not part of this proof.

So 0x5c needs the allocator at `g_osi_funcs_p`+360 to return a pointer that is not 4-aligned.

## The allocator is `_wifi_malloc`, and it returns 4-aligned memory

- **Slot.** `wifi_osi_funcs_t`+360 is `_wifi_malloc`. Reviews 10, 11, 13 and 18 each established
  this independently, by compiling `offsetof` against `esp_private/wifi_os_adapter.h`:
  - `evidence/c3-snowball-07/strength/infeasible-review-1{0,1,3}/reviewer/osi-offsets.txt`;
  - `infeasible-review-18/reviewer/verdicts-before-proofs.txt`.
- **Default table.** `g_osi_funcs_p` points to the table that `esp_wifi_init` installs from
  `wifi_init_config_t.osi_funcs`. `WIFI_INIT_CONFIG_DEFAULT` uses `g_wifi_osi_funcs`
  (`components/esp_wifi/esp32c3/esp_adapter.c`), whose `._wifi_malloc = wifi_malloc`.
- **The call chain (ESP-IDF v6.1.1):**
  - `wifi_malloc(size)` returns `malloc(size)` (`esp_adapter.c:62`).
  - `malloc` returns `heap_caps_malloc_default(size)` (`components/esp_libc/src/heap.c:22`).
  - That calls `heap_caps_malloc_base(size, MALLOC_CAP_DEFAULT | MALLOC_CAP_INTERNAL)`.
    `MALLOC_CAP_SPIRAM` is used only above the always-internal limit, and the C3 has no external RAM.
  - The caps never include `MALLOC_CAP_EXEC`, so the DRAM-to-IRAM address conversion
    (`heap_caps_base.c`, `dram_alloc_to_iram_addr`) is not used.
- **Heap alignment.** The block comes from `multi_heap`, which is TLSF. TLSF aligns every allocation
  size and address to 4 bytes: `ALIGN_SIZE_LOG2 = 2`, "All allocation sizes and addresses are
  aligned to 4 bytes" (`components/heap/tlsf/tlsf_control_functions.h`).
- **Heap poisoning.** With heap poisoning enabled, the returned pointer follows an 8-byte
  `poison_head_t` (`multi_heap_poisoning.c`: `uint32_t head_canary; size_t alloc_size`), so it stays
  4-aligned.
- **A replaced osi table.** By the existing ruling (`COORDINATOR-NOTES.md`, "2026-12-18 ruling:
  hand-written wifi_init_config_t"), hand-written `wifi_init_config_t` fields are in
  domain except `osi_funcs` and the crypto table, which are pinned to their defaults. There is also
  a supporting point (review 34): `wifi_osi_funcs_t` is only forward-declared in the public
  `esp_wifi.h`, and its definition lives only in `esp_private/wifi_os_adapter.h`, which is not
  public API. So the only public value for `osi_funcs` is `&g_wifi_osi_funcs`, the value
  `WIFI_INIT_CONFIG_DEFAULT` gives.

**Conclusion.** s0 is 4-aligned on both paths, so 0x5a always branches to 0x94.

## Reproduce

    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=hal_crypto_set_key_entry \
      $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a
    grep -n "^360" evidence/c3-snowball-07/strength/infeasible-review-1{0,1}/reviewer/osi-offsets.txt
    grep -n -A3 "void \*wifi_malloc" $IDF_PATH/components/esp_wifi/esp32c3/esp_adapter.c
    grep -n -A3 "void\* malloc" $IDF_PATH/components/esp_libc/src/heap.c
    grep -n "ALIGN_SIZE_LOG2 =" $IDF_PATH/components/heap/tlsf/tlsf_control_functions.h
