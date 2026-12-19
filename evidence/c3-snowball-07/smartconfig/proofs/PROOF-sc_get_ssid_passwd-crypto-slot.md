<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_get_ssid_passwd 0xc0e: the crypto table's aes_128_decrypt is never NULL in domain

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archives: the pinned C3 `libsmartconfig.a`
and `libnet80211.a` (`sdk/c3-radio-archives.sha256`). Offsets are from the named function.
Approved in independent review 37 (`../infeasible-review-37/`); revision 2 adds its assumptions.

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| `sc_get_ssid_passwd` 0xc0e | `beqz a4,c28` (a4 = `lw 20(&wpa_crypto_funcs)`) | taken (slot NULL) |

**Domain basis (coordinator ruling).** Hand-written `wifi_init_config_t` fields are in domain, except
`osi_funcs` and `wpa_crypto_funcs`. Those two are pinned to ESP-IDF's defaults, `g_wifi_osi_funcs` and
`g_wifi_default_wpa_crypto_funcs`. The all-zero WEAK `g_wifi_default_wpa_crypto_funcs` in
`esp_wifi_remote.c` belongs to the hosted-Wi-Fi configuration, not the native C3 build. This is the
same kind of argument as review 26's OS-adapter log guards.

## 1. The slot

0xc04..0xc0c: `a5 = &wpa_crypto_funcs`; `lw a4,20(a5)`. `wpa_crypto_funcs` is a 52-byte
`wpa_crypto_funcs_t` in libnet80211 `ieee80211_crypto.o` `.bss.wpa_crypto_funcs`. In `esp_wifi_crypto_types.h`
the fields at +0 and +4 are `size` and `version`, followed by `hmac_sha256_vector`, `pbkdf2_sha1`,
`aes_128_encrypt` and `aes_128_decrypt`, so +20 is `aes_128_decrypt`.

## 2. Its only writer copies the pinned default table

- The anchor-aware scans (`../../anchor-audit/anchorrefs.py`, and review 29's `nvsscan.py` with
  `LO, HI = 0, 52` over every member of the 17 pinned archives, with `.LANCHOR2` aliased in
  `ieee80211_crypto.o`) find one write to the object: `wpa_crypto_funcs_init` 0x14..0x18,
  `memcpy(&wpa_crypto_funcs, a0, 52)`. It is skipped when a0 is NULL (0x4). All other references
  load the table to call through it.
- `wpa_crypto_funcs_init`'s only caller is `wifi_crypto_init`, which passes `a0 + 4` (0x0..0x2).
  `wifi_crypto_init`'s only caller is `wifi_init_process` 0xd4, with a0 = s1 = the request's +12
  word (0x4), which is the `wifi_init_config_t *` that `esp_wifi_init` passes through the IPC. So
  the copy source is `config + 4`, which is `wifi_init_config_t.wpa_crypto_funcs`
  (`esp_wifi.h`: the `osi_funcs` pointer, then the table).
- By the domain basis, that table is `g_wifi_default_wpa_crypto_funcs`. In
  `wpa_supplicant/src/crypto/crypto_ops.c` it sets `.aes_128_decrypt = aes_128_cbc_decrypt`
  unconditionally, with no preprocessor guard around the initializer. So after `esp_wifi_init`,
  +20 is a function address and non-zero.

## 3. sc_get_ssid_passwd runs only after esp_wifi_init

`tools/backwalk.py` walks direct calls back from `sc_get_ssid_passwd` over the 17 archives. It finds
two roots:
- `sc_PackCallback`, whose address only `sc_wifi_scan_done` takes, as the promiscuous RX callback;
- `sc_recv_callback_ht40_ctrl`, which nothing references in any pinned archive, ESP-IDF source or ld
  script. It is unreferenced in a linked image.
`sc_wifi_scan_done` is the callback of `esp_wifi_promiscuous_scan_start`. That function checks `wifi_init_completed` (+0xe) and sends its
request through `ieee80211_ioctl`. So no smartconfig scan, and hence no frame processing, happens
before `esp_wifi_init` has run `wifi_init_process` and copied the table. `esp_wifi_deinit` does not
write `wpa_crypto_funcs` (§2 lists every write), and a later `esp_wifi_init` copies the same pinned
table again.

## Assumptions

- `ieee80211_ioctl`'s synchronous path returns the handler's result: `wifi_init_process` returns 0
  only after its `wifi_crypto_init` call at 0xd4, and `esp_wifi_init_internal` marks init complete
  only when the ioctl returns 0. Review 37 read `ieee80211_ioctl` (it waits with timeout -1 and
  returns the message's result word) but not the Wi-Fi task loop that writes the result back;
  working retail firmware depends on it.
- The writer set is the anchor-aware relocation scan of §2, with every address register followed to
  its uses (review 37's `followuse.py`; its control M4 shows the scan alone misses a store through
  an address register). A write that reaches `wpa_crypto_funcs` only by running past the end of
  another object is not a writer here; that would be a defect of its own, outside this claim.
- The pinned default sdkconfig; `osi_funcs` and `wpa_crypto_funcs` pinned to ESP-IDF's defaults
  (coordinator ruling).

## Conclusion

In domain, `wpa_crypto_funcs.aes_128_decrypt` is non-NULL whenever `sc_get_ssid_passwd` runs, so
0xc0e's `beqz` is never taken.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_esptouch_v2.o
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a" ieee80211_ioctl.o ieee80211_crypto.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_get_ssid_passwd sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=wpa_crypto_funcs_init --disassemble=wifi_crypto_init \
        --disassemble=wifi_init_process ieee80211_ioctl.o
    python3 <repo>/evidence/c3-snowball-07/anchor-audit/anchorrefs.py wpa_crypto_funcs --archives <the 17 pinned archives>
    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py ieee80211_ioctl.o wifi_init_process d4:a0
    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/backwalk.py <the 17 pinned archives> sc_get_ssid_passwd

The tools are tracked: `proofs/tools/cfgq.py`, `proofs/tools/backwalk.py` (its docstring states its
limits), `anchor-audit/anchorrefs.py`; review 37's `followuse.py` and `provenance.py` are in
`../infeasible-review-37/reviewer/`.
