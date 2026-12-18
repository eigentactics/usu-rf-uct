<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review: 18 one-way-in-domain sites in libwapi (C3 snowball 04)

Reviewer: independent Claude subagent, 2026-12-18. I worked from the retail archives alone and wrote my
verdicts (`reviewer/verdicts-before-proofs.txt`) before I opened `proofs/README.md`. The comparison with
the author is in the last section.

Pinned archives (sha256 checked against `blind/evidence/archives.sha256`): `libwapi.a` 75c66b36…,
`libnet80211.a` ce1d11b7…. Toolchain: `riscv32-esp-elf-objdump` esp-15.2.0_20251204. ROM ELFs:
`~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_{rev0,rev3,rev101}_rom.elf`.
Working files are in `reviewer/`:
- `ex/`: members of the 14 archives in the brief;
- `asm/`: whole-function dumps made with `--disassemble=NAME`;
- `relocs.tsv`: every relocation in every section of every member;
- `disall/`: full disassembly of every member;
- `rom_*.dis`: ROM disassembly.

## Verdict

| # | Body | Site | Never-taken arm (claimed) | Verdict |
|---|---|---|---|---|
| 1 | wapi_get_bssid | 0x4 | src NULL | **APPROVE** |
| 2 | wapi_get_bssid | 0x6 | dst NULL | **APPROVE** |
| 3 | wapi_set_bssid | 0xc | bssid NULL | **APPROVE** |
| 4 | wapi_parse_wapi_ie | 0x14 | out NULL | **APPROVE** |
| 5 | wapi_set_assoc_wapi_ie | 0x14 | ie NULL | **APPROVE** |
| 6 | wapi_mk_mic.constprop.0.isra.0 | 0x2c | hmac_sha256_vector NULL | **APPROVE** (domain clause) |
| 7 | wapi_sm_set_assoc_wapi_ie_default | 0x34 | capacity < 24 | **APPROVE** |
| 8 | wapi_sm_set_assoc_wapi_ie_default | 0x11e | written > capacity | **APPROVE** |
| 9 | wapi_sm_set_assoc_wapi_ie_default | 0x14a | written < 0 | **APPROVE** |
| 10 | wapi_sm_set_assoc_wapi_ie_default | 0x150 | written != 24 | **APPROVE** |
| 11 | wapi_sm_wpi_crypt.part.0 | 0x42 | "length >= 32" (taken arm on a later visit) | **REJECT** |
| 12 | wapi_derive_base_key | 0x2e | hex_mode non-NULL | **APPROVE** |
| 13 | wapi_derive_base_key | 0x7e | any (hex path only) | **APPROVE** |
| 14 | wapi_sm_set_param | 0x0 | sm NULL | **APPROVE** |
| 15 | wapi_sm_set_param | 0xc | id 0 | **APPROVE** |
| 16 | wapi_sm_set_param | 0x14 | id > 3 | **APPROVE** |
| 17 | wapi_sm_set_ap_wapi_ie | 0x3a | ie NULL | **APPROVE** |
| 18 | wapi_sm_set_ap_wapi_ie | 0x3e | len 0 | **APPROVE** |

Counts: **17 APPROVE, 1 REJECT, 0 CONDITIONAL.** `approved-sites.txt` lists the 17.

## 1. Caller search (my own)

**Relocations.**
- Scope: `readelf -rW` over every member of every `.a` in:
  - `esp_wifi/lib/esp32c3`;
  - `esp_phy/lib/esp32c3`;
  - `esp_coex/lib/esp32c3`;
  - `bt/controller/lib_esp32c3_family/esp32c3`.
- That is 14 archives. No archive has duplicate member names, so `ar x` lost nothing.
- I parsed every relocation section (`.rela.text.*`, `.rela.data*`, `.rela.rodata*`, `.rela.sdata*`, any init arrays) into `relocs.tsv`.
- I matched the symbol column against each body name and against `.text.<name>`.
- I also checked the two `libble_mesh.a` and `libopenthread_br.a`. None of them references `wapi*`, `g_ic` or `wpa_crypto_funcs`.

Results. Every hit is in `.text`; there are no data-table hits.
- `wapi_get_bssid`, `wapi_set_bssid`, `wapi_parse_wapi_ie`, `wapi_set_assoc_wapi_ie`, `wapi_set_ap_wapi_ie`, `wapi_derive_base_key`: the address is taken only in `.text.wapi_sm_init` (HI20/LO12 pairs).
- `wapi_sm_set_param`: 3 × CALL in `wapi_parse_wapi_ie` (+0x2e, +0x3c, +0x4a).
- `wapi_sm_set_assoc_wapi_ie_default`: 1 × CALL in `wapi_set_assoc_wapi_ie` +0x20.
- `wapi_sm_set_ap_wapi_ie`: 1 × tail CALL in `wapi_set_ap_wapi_ie` +0xc.
- `wapi_sm_wpi_crypt.part.0`:
  - CALL in `wapi_sm_wpi_encrypt` and in `wapi_sm_wpi_decrypt`;
  - `wapi_sm_wpi_encrypt` is called only by `wapi_process_packet_type` +0x54e;
  - `wapi_sm_wpi_decrypt` has **0** callers.
- `wapi_mk_mic…`: CALLs in `wapi_unicast_1_3` +0x294 and `wapi_process_packet_type` +0x5d0. Its site does not depend on the caller.
- `ieee80211_register_wapi_cb`: called only by `wapi_sm_init`. `esp_wifi_internal_wapi_init`/`_deinit` have no archive callers.
- ESP-IDF source calls them only from `esp_supplicant_init`/`_deinit`, under `CONFIG_ESP_WIFI_WAPI_PSK` (`esp_wpa_main.c:585,599`).
- No ESP-IDF source names any other `wapi_*` body.
- The C3 ROM `.ld` files name no wapi symbol.

**Known positives.** The search finds:
- `sms4_encap` in `ieee80211_crypto_sms4.o .rela.data.sms4` (R_RISCV_32);
- `recv_inval` in `ieee80211_action.o .rela.data.ba_recv_action` (R_RISCV_32);
- the local static `wapi_get_bssid` stored from `.text.wapi_sm_init`.

**The `g_ic+0x274` callback table.** `wapi_sm_init` +0x74..+0xb8 fills a 28-byte block, then passes it to `ieee80211_register_wapi_cb`, which stores it at `g_ic+0x274`. The slots are:

| Slot | Function |
|---|---|
| +0 | `wapi_sm_rx_pkt` |
| +4 | `wapi_parse_wapi_ie` |
| +8 | `wapi_set_assoc_wapi_ie` |
| +12 | `wapi_set_ap_wapi_ie` |
| +16 | `wapi_set_bssid` |
| +20 | `wapi_sm_notify_assoc` |
| +24 | `wapi_derive_base_key` |

I looked for every read of the slot in two ways:
- (a) `grep '\b628('` over the full disassembly of **every** member of all 14 archives;
- (b) every `g_ic` relocation with an addend near 0x274.

Results of (b): `g_ic+0x270` and `+0x272` are `lhu` loads (amsdu/spp fields), so they are unrelated. `g_ic+0x274` appears in `scan_add_ssid_do` and in `register_wapi_cb`.

Results of (a), outside net80211: the libmesh hits are `sw …,628(sp)`, and the libbtdm hits go through `r_ip_funcs_p`/`r_modules_funcs_p`. All are unrelated.

Every read of the slot, with the arguments at each call:

| Slot | Reader | Arguments |
|---|---|---|
| +0 | `sta_rx_eapol` +0x18e → +0x1ac | — |
| +4 | `ieee80211_parse_wapi` +0x30 → +0x46 | a2 = sp+4 |
| +4 | `scan_add_ssid_do.constprop.0` +0x1b8 → +0x1ce | a2 = sp+108 |
| +8 | `ieee80211_assoc_req_construct` +0x39e → +0x3aa | a0 = lw 4(sp) |
| +8 | `ieee80211_assoc_req_construct` +0x13c | non-NULL test for frame sizing only |
| +12 | `ieee80211_parse_wapi` +0x4a → +0x58 | a0 = lw 56(s1), a1 = s2 |
| +16 | `cnx_connect_op` +0xd0 → +0xde | a0 = s0+4 |
| +16 | `cnx_sta_leave` +0x144 → +0x156 | a0 = &ieee80211_ethbroadcast |
| +20 | `ieee80211_sta_new_state` +0xe7c → +0xe86 | — |
| +24 | `ieee80211_sta_new_state` +0xe88 → +0xea0 | a1 = `li 0` at +0xe9e |

`unregister_wapi_cb` reads the slot only to free the table. In every reader, the table pointer is used immediately and is never spilled or copied.

ROM: I grepped `628(` in the rev0, rev3 and rev101 disassembly. The only hits are `vnd_hci_command_handler_wrapper` and `pm_tbtt_process`. Both go through function-table pointers and immediately `jalr`; neither is `g_ic` (ROM reaches g_ic through `g_ic_ptr`). So ROM never reads the slot.

**The `sm->ops` block (`sm[0]`).** `wapi_sm_init` stores:
- `set_key` at +4;
- `get_bssid` at +8;
- `ether_send` at +12.

`gWapiSm` is a local `.LANCHOR0` with no global symbol, and the ops block is never passed outside libwapi. I listed every indirect `jalr` in the three libwapi objects. The calls through ops+8 are:
- `wapi_txcb` +0x42;
- `wapi_check_addid` +0x16;
- `wapi_unicast_1_3` +0x9a and +0x2a4;
- `wapi_process_packet_type` +0x394 and +0x5e0.

## 2. Per-site evidence

**1–2. `wapi_get_bssid` 0x4, 0x6.** The body does `mv a5,a0; mv a0,a1; beqz a5; beqz a1; memcpy(a1, a0+210, 6)`. At all six ops+8 call sites:
- **src:** the caller has just executed `lw a5,0(R)` with `a0 = R`. That is `lw a5,0(a0)` at check_addid +0 and unicast +0x94, and `lw a5,0(s0); mv a0,s0` elsewhere. A NULL src would have trapped (load access fault at address 0) before the call.
- **dst:** a1 is always `addi a1,sp,N`, with N = 32, 8, 152, 4, 40, 40.

No other path reaches the body, because its address is taken only into ops+8. **APPROVE both.**

**3. `wapi_set_bssid` 0xc.**
- The site is reached only after `beqz a0` on `gWapiSm` at +0xa. The code itself establishes that, so the proof does not assume it.
- Slot +16 has two callers:
  - `cnx_connect_op` passes a0 = s0+4. s0 is its own a0, already dereferenced at +0x86 (`lbu a0,308(s0)`), so neither s0 = 0 nor s0 = −4 survives to +0xda.
  - `cnx_sta_leave` passes `&ieee80211_ethbroadcast`.

A deinit race (`gWapiSm` freed but not yet zeroed, or the table freed) changes only what the callee touches, not a1. **APPROVE.**

**4. `wapi_parse_wapi_ie` 0x14 (`beqz a2`).** Slot +4 has two callers:
- `ieee80211_parse_wapi` passes a2 = sp+4;
- `scan_add_ssid_do` passes a2 = sp+108.

Both are stack addresses. The frame-derived IE and length go to a0/a1 and never to a2. **APPROVE.**

**5. `wapi_set_assoc_wapi_ie` 0x14.** The only caller passes a0 = `lw 4(sp)` of `ieee80211_assoc_req_construct`, which is the frame cursor:
- It is set by `ieee80211_getmgtframe(&frm)` at +0x186, and a NULL return exits at +0x192.
- It is written through at +0x1fc/+0x208/+0x22e.
- After that it is only advanced by IE writers or by IE lengths.

So it cannot be NULL. **APPROVE.**

**6. `wapi_mk_mic…` 0x2c.** a6 = `*(wpa_crypto_funcs+8)`, which is `hmac_sha256_vector` (`esp_wifi_crypto_types.h`: size, version, hmac_sha256_vector).

All 24 relocations against `wpa_crypto_funcs` are `lui`+`addi`/`lw` pairs in 10 functions. I read each relocated sequence, and every use is a field load. The sole writer is `wpa_crypto_funcs_init`:
- it does `memcpy(&wpa_crypto_funcs, cfg+4, 52)`;
- it is reached via `wifi_crypto_init` from `wifi_init_process` +0xd4;
- it is called unconditionally once config is non-NULL, and failure returns before ESP_OK.

No source file or ROM code names the variable. Nothing clears it on deinit. The domain fixes every copy source as `g_wifi_default_wpa_crypto_funcs`, whose `.hmac_sha256_vector = hmac_sha256_vector` is a defined function (`sha256.c:26`). The strong definition overrides the WEAK zero one in `esp_wifi_remote.c`.

A concurrent re-init memcpy rewrites identical bytes, so no torn value can appear. **APPROVE (relies on the crypto-table domain clause).**

**7–10. `wapi_sm_set_assoc_wapi_ie_default`.**
- **0x34:** the sole caller passes `&cap` with cap = 32 (`li a5,32; sw a5,12(sp)`), so `bgeu 23,cap` (cap < 24) never holds.
- **0x11e, 0x14a, 0x150:**
  - The only path to +0x112 goes through the AKM check (0x2000 or 0x1000), then `unicast == 1024`, then `group == unicast` (`.L82`). Any other value returns -1 before +0x112.
  - The bytes written are a fixed sequence:
    - 6 header bytes;
    - `wapi_put_be32` (+4; it advances the cursor by exactly 4, as I checked in its body);
    - 2 bytes;
    - be32 (+4);
    - be32 (+4);
    - 4 zero bytes.
  - So `a5 = cursor − start = 24` on every path.
  - At 0x11e, s5 ≥ 24 already holds from 0x34, so this site does not even need the caller argument.

**APPROVE all four.**

**11. `wapi_sm_wpi_crypt.part.0` 0x42 — REJECT.**
- The loop is top-tested: `0x40 mv s1,s3` falls into `0x42 bne s0,s5,.L12`, and `.L12` ends with `j 0x42`.
- The only live caller passes length 16 (`wapi_sm_wpi_encrypt` ← `wapi_process_packet_type` +0x54a `li a2,16`). So s5 = in+16 and s4 = 0.
- On each call, the first evaluation of 0x42 has s0 = in ≠ s5, so the **taken** arm executes (one block).
- The second evaluation, after s0 += 16, **falls through**.
- Both arms of 0x42 therefore run on every call. What is infeasible is a *second taken evaluation* (length ≥ 32). That is a path or iteration-count fact, not a never-taken arm.
- Counter-path: connect to a WAPI-PSK AP. `wapi_process_packet_type` reaches +0x54e, and 0x42 is taken once and not-taken once.
- If the coverage model really is per-edge, the not-taken edge out of 0x42 is the loop exit, and it too is taken. So no arm-level reading makes the claim true.

The site the author probably wanted is **0x48 `bne s4,a5,.L14`**: s4 = len & 15 = 0 and a5 = 0, so the taken arm (the byte tail) is never executed. The author did not list it.

**12–13. `wapi_derive_base_key` 0x2e, 0x7e.**
- The only caller is slot +24 at `ieee80211_sta_new_state` +0xea0. It passes a0 = `wifi_sta_get_prof_password()` and a1 = `li a1,0` (+0x9e), so s3 = 0.
- **0x2e:** `bnez s3` is never taken.
- **0x7e:** it is on the hex path (+0x5c…) and is never executed.

The password from NVS or the API reaches only a0. **APPROVE both.**

**14–16. `wapi_sm_set_param` 0x0, 0xc, 0x14.**
- The only caller is `wapi_parse_wapi_ie`. It loads `gWapiSm` once into s2 at +0xe and tests `beqz s2` at +0x24, so the local copy makes this race-proof.
- It passes ids 3, 1, 2 as literals.
- **0x0:** sm is never NULL.
- **0xc:** the id at this site is in {0, 1}, and only 1 occurs, so the id-0 fall-through never runs.
- **0x14:** the id at this site is > 2, and only 3 occurs, so the ≠3 fall-through never runs.

**APPROVE all three.**

**17–18. `wapi_sm_set_ap_wapi_ie` 0x3a, 0x3e.**
- The only caller is `wapi_set_ap_wapi_ie`. Its tail call maps (a0, a1) to (ie, len).
- Its only caller is slot +12 in `ieee80211_parse_wapi`.
- `ieee80211_parse_wapi` has one caller, `scan_profile_check` +0x4bc, passing s0. That is a1 of `scan_profile_check`, whose only caller is `scan_parse_beacon` +0xa4e. That in turn is a1 of `scan_parse_beacon`, whose only caller is `sta_recv_mgmt` +0x2a4 with `addi a1,sp,48`.
- So s1 in `ieee80211_parse_wapi` is a **stack-local parse object of the RX task**, and no other task can write its +56.
- The IE pointer is checked non-NULL at +0xe, and re-read unchanged at +0x54. The only intervening call is slot +4, which writes sp+4 and sm.
- The length is s2 = ie[1]+2 with ie[1] ≥ 20, so len is 22..257. a1 = s2 is the full word; only the slot-4 call got `zext.b`.

This also covers received-frame influence: the AP controls ie[1], but values ≤ 19 return early. **APPROVE both.**

## 3. Adversarial checks

- **Second callers.** No archive, ROM, or source caller beyond those listed. Each slot reader in the table above was checked for argument provenance.
- **Received frames / AP IE.** These affect only:
  - the IE pointer and length into slots +4 and +12 (sites 17–18 are bounded as shown);
  - frame-derived data in `process_packet_type`, but the encrypt length there is a literal 16.

  No approved site's tested value is frame-controlled.
- **Deinit race.** `wapi_sm_deinit` frees sm, zeroes `gWapiSm`, *then* unregisters the table. `unregister` frees the table before zeroing the slot. `wifi_init_process` also memsets `g_ic` (and the slot).

  This makes use-after-free windows real: a callback can run on a freed sm or a freed table. These windows change which memory the callee touches. They never change the argument registers set by the callers above, which are constants, stack addresses, or locally checked copies.

  The one theoretical exception is a freed table whose memory is reallocated so that another body's address appears at a different slot. That is heap corruption by type confusion, and I treat it as outside any infeasibility argument (as in review-02's "no memory corruption" residual).
- **Kconfig.** `CONFIG_ESP_WIFI_WAPI_PSK=n` makes every body unreachable, so the claims hold vacuously. `=y` is the case analysed above. No Kconfig or NVS setting reaches `derive_base_key`'s a1, the capacity, or the set_param ids.

Residual assumptions, which I accept and the author should state:
1. A load from address 0 (or 0x130) traps on the C3, so a NULL dereference never falls through to a later instruction. Sites 1, 3 and 5 rely on this.
2. psABI preservation of s-registers.
3. Retail objects are linked unmodified, and no out-of-tree code calls the undeclared global symbols `wapi_sm_set_param`, `wapi_sm_set_assoc_wapi_ie_default`, `wapi_sm_set_ap_wapi_ie` or `wapi_sm_wpi_encrypt`/`_decrypt`. No ESP-IDF header declares them.
4. No memory corruption.

## 4. Comparison with the author (`proofs/README.md`)

Conclusions agree on 17 of 18. Caller sets, slot map, ops+8 call sites and reloc hits match mine exactly. The author's `reloc-search.txt` agrees hit for hit with my `relocs.tsv` for every listed body.

Disagreements and proof defects:
1. **`wapi_sm_wpi_crypt.part.0` 0x42: the proof is wrong.** It says "0x42's back edge (off != full) is never taken". But 0x42 is the loop's *top* test, not its back edge: the back edge is the unconditional `j 0x42` at +0x92. With length 16, the taken arm of 0x42 executes once per call (the first block). The claim confuses "a second iteration" with "the taken arm". Reject; suggest 0x48 instead.
2. **`wapi_sm_set_ap_wapi_ie` 0x3a: right conclusion, incomplete proof.**
   - The author calls s1 "the profile". They argue the +56 field is unchanged because only the slot-4 call intervenes, which is a single-threaded argument.
   - The domain explicitly includes concurrency, so the proof must show that no other task can write +56 between +0xe and +0x54.
   - It holds because s1 is `sta_recv_mgmt`'s stack object `sp+48`, via `scan_parse_beacon` and `scan_profile_check`. The author never traces `ieee80211_parse_wapi`'s callers.
3. **`wapi_mk_mic` 0x2c: right, with small gaps.** The author does not show that `wpa_crypto_funcs_init` is on every ESP_OK path (`wifi_init_process` +0xd4, failure exits before OK). They also do not cover the concurrent re-init memcpy (benign, identical bytes) or ROM (no reference). None of these changes the result.
4. **`wapi_sm_set_assoc_wapi_ie_default` 0x11e:** the author derives it from capacity = 32. It is in fact caller-independent, because 0x34 already guarantees cap ≥ 24 = written. Their "(24 > 32)" wording is garbled but harmless.
5. **ROM not checked** for slot reads or for `wpa_crypto_funcs`. I checked all three revisions and found none, so there is no effect.
6. **Residual assumptions are not stated:** NULL-dereference trap, no out-of-tree callers of global internals, and no heap type confusion via the deinit UAF windows. The author correctly notes the "gWapiSm cleared but table registered" window, but not that `unregister_wapi_cb` frees the table before zeroing the slot, or that `wapi_sm_deinit` frees sm before zeroing `gWapiSm`. Both windows are real use-after-free races in retail. They do not affect any approved site.
