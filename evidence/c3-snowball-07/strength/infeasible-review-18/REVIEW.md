<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review: libpp.a (cc2a0cf5) `hal_crypto_set_key_entry` 0x24, key-alignment claim

Reviewer: independent subagent, 2026-12-18. The independent pass is in
`reviewer/verdicts-before-proofs.txt`, written before I opened
`proofs/evidence/c3-snowball-07/strength/keyalign/PROOF-keyalign.md`.

**Verdict: APPROVED.** The not-4-aligned fall-through at 0x28 is infeasible in the stated domain:
default sdkconfig, WAPI and 11R off, public APIs, peer frames and concurrency.

## Method
- Disassembled with `riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=NAME`.
- Collected relocations of every kind for each function in the chain, over all 19 esp32c3 `.a`
  files. The only references are CALL relocations. There are no HI20/LO12 address references,
  so no function table holds these functions.
- Checked the ROM ELFs (rev0, rev3, rev101). None of them has a symbol for these functions.
- Built a pure-default ESP-IDF v6.1.1 project in `reviewer/defbuild`. It is the softAP example
  with no sdkconfig.defaults, so it builds at -Og.
  - Scanned the jal/j instructions in the linked ELF.
  - Scanned every allocated PROGBITS word for the chain's function addresses. Nothing matched.
  - Positive control for the word scan: it finds `wifi_malloc` in `g_wifi_osi_funcs`.
- Checked the `g_osi_funcs_p` offsets by compiling `offsetof` against `wifi_os_adapter.h`:
  360 is `_wifi_malloc`, which is `malloc`, and 176 is `_free`.

## Call chain to the key argument (a1 at 0x14/0x24)
`hal_crypto_set_key_entry` <- `wDev_Insert_KeyEntry` (key in a5) <- `ic_set_key` (tail call, a5) <- callers:

| Site | Key pointer | Alignment | Verdict |
|---|---|---|---|
| `mt_set_lmk` <- `mt_add_peer`/`mt_mod_peer` (esp_now_add_peer, esp_now_mod_peer) | `*(peer+20)+168`; `peer+20` holds a `_wifi_malloc(192)` result or 0. The app's `lmk` (peer_info+6) is memcpy'd in. | TLSF ALIGN_SIZE 4; 168%4=0 | aligned |
| `esp_wifi_set_ap_key_internal` (hostapd `wpa_auth.c`) | `sp+16` copy in a frame of 80, on both the TKIP and plain paths | 16 | aligned |
| `ppInstallKey` <- `cnx_connect_op` x3 (WEP) | `g_ic+0x1ec` | `.bss.g_ic` align 4 | aligned |
| `ppInstallKey` <- `esp_wifi_set_sta_key_internal` <- `wpa_install_key` <- `wpa_sm_set_key` (forwards the **caller's** key, not `key_sm->key`; confirmed in the ELF, a7->s4->a6) | `install_ptk`/`activate_ptk`: `sm+132` (`ptk.tk`); `install_gtk`: `&sm->gd + 16` or the TKIP `gtk_buf` at `sp+16` | struct wpa_sm align 4 (`gWpaSm` .bss align 4) | aligned |
| `esp_wifi_set_key_internal` | no caller in the archives, the IDF sources or the linked ELF | — | unreachable |
| `wapi_set_key`, `wpa_ft.c` | — | — | out of domain |

- **Peer-controlled input.** Every EAPOL GTK reaches `gd->gtk` by memcpy, rc4 or aes_unwrap
  (`wpa.c` 1070, 1750, 1795, 1814). No frame-offset pointer reaches the key argument.
- **IGTK.** `esp_wifi_set_igtk_internal` does not reach `ic_set_key` or `ppInstallKey`.
- **Concurrency.** Every pointer is a constant offset from a malloc result, a global, a
  `struct wpa_sm` or `sp`. A race on `peer+20` can only yield a malloc pointer or 0, and
  0+168 is still aligned.

## Controls
- **C1, real compiled code.** `mt_add_peer` and `mt_mod_peer` pass `a1 = peer_info+6`. That is
  the application's LMK, at 2 mod 4 when `esp_now_peer_info_t` is 4-aligned. My method flags
  it. It is safe only because `mt_set_lmk` memcpy's it into heap+168. A direct pass-through
  would have been a rejection.
- **C2, real source, out of domain.** `wpa_ft.c` passes `gtk_elem+3`, a frame offset, as the
  RSC/seq argument. My method flags it. It is not the key, and it never reaches
  `hal_crypto_set_key_entry` a1.
- **C3, hypothetical.** `install_gtk` passing `ie.gtk+2`, the peer KDE, straight through
  would be flagged.

## Comparison with PROOF-keyalign.md
The proof and my independent pass agree on:
- the test (a1);
- the call graph;
- every site;
- every offset: sp+16, +168, g_ic+0x1ec, sm+132, gd+16, gtk_buf sp+16.

I reproduced the supplicant offsets from a clean default build as well as the retail one.

Minor points, none of which changes the verdict:
1. **Retail g_ic address.** The proof cites retail `g_ic` at 0x3fc9a448.
   `local/cumulative-check/retail/c3_diagnostic.elf` has 0x3fc9a498. Both are 0 mod 4, and the
   alignment argument rests on `.bss.g_ic` align 4 anyway.
2. **ESP-NOW base pointer.** The proof calls it "a heap or static allocation". More precisely,
   `peer+20` is written only by `_wifi_malloc(192)` (g_osi_funcs+360) in `mt_add_peer` and
   `mt_mod_peer`, or set to 0.
3. **Topics the proof leaves out.** It does not discuss:
   - that peer EAPOL key material is always copied into `gd->gtk`;
   - that `wpa_sm_set_key` forwards the caller's pointer rather than `key_sm->key`;
   - `esp_wifi_set_igtk_internal`.

   I checked all three, and they hold.
4. **Scope boundary, agreed.** `esp_wifi_set_sta_key_internal` and `esp_wifi_set_key_internal`
   are global but declared only in the private `esp_wifi_driver.h`. If an application called
   them directly with an unaligned buffer, it would reach the branch. They are not public APIs,
   so this is out of domain, as the proof states.

No disagreements on alignment.
