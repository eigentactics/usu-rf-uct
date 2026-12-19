<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasible review 37: g_change_ap and the sc_get_ssid_passwd crypto slot

Reviewer: independent Claude reviewer (not the author of either proof), 2026-12-19.
Subject: `libsmartconfig.a` sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`,
with the other 16 pinned C3 archives. All 17 hashes match `analysis/c3-radio-archives.sha256`.
Premise used: review 29, `g_wifi_nvs+1480` (band-mode word w) is in {0, 1} on the C3.

Procedure: I did the independent analysis first, under `reviewer/`, and wrote
`reviewer/verdicts-before-proofs.txt`. Only then did I read the two proofs (step 3). Members were
extracted with `ar x` into `reviewer/members*`. Disassembly used only
`riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=NAME`. Saved listings are
`reviewer/dis-*.txt`.

## Verdict

| Proof | Sites | Verdict |
|---|---|---|
| PROOF-g_change_ap | `sc_get_ssid_passwd` 0x474 (never falls through); 0x484, 0x4a2, 0x4bc, 0xf3a, 0xf56 (unreached) | APPROVE all |
| PROOF-g_change_ap | `sc_cmp_bssid_crc` 0x28 (never falls through); 0x15c, 0x16c, 0x178, 0x194, 0x198, 0x1a4, 0x1b4, 0x1d0, 0x1ec, 0x1f2, 0x1fe, 0x20e, 0x222 (unreached) | APPROVE all |
| PROOF-sc_get_ssid_passwd-crypto-slot | `sc_get_ssid_passwd` 0xc0e (NULL arm taken) | APPROVE |

21 sites are approved and none are rejected. My pre-proof verdicts match both proofs' site lists
exactly. I found no peer-reachable memory-safety path.

## A. g_change_ap

**Object.** `g_change_ap` is a GLOBAL 1-byte OBJECT in `sc_esptouch_v2.o` `.bss.g_change_ap`
(NOBITS, so it is zeroed at boot). `esp_wifi/linker.lf` gives smartconfig no special placement. Its
aliases in that member are `.LANCHOR3` and the section symbol. The brief's "sc_sniffer.o .LANCHOR3"
is a mislabel: in `sc_sniffer.o`, `.LANCHOR3` is the section of `pAPListHead`. The proof names the
member correctly.

**References.** I scanned all 17 pinned archives two ways. The first was `anchorrefs.py`
(`reviewer/anchorrefs.txt`). The second was an independent raw `objdump -r` filter for the name and
for both aliases in the defining member (`reviewer/rawscan-g_change_ap.txt`). Both found the same 7
relocations:

- `sc_recv_completed` 0x3c8/0x3ce: `sb s6,0(a5)` through `.LANCHOR3`, with s6 = `li s6,1` at 0x21e
  (cfgq). This is the only non-zero writer.
- `sc_get_ssid_passwd` 0x468/0x46c/0x470: a load at 0x46c, then `mv s6,s6`. Following s6 by reaching
  definitions (`reviewer/followuse.py`) shows its only use is 0x4ca `sb zero,0(s6)`. That is a second
  writer, but it stores 0.
- `sc_cmp_bssid_crc` 0x12/0x16: a load by name.

There are no data-section relocations (no address escape), no ESP-IDF C/H/LD references, and no C3
ROM linker-script symbol. The brief's "single writer" is literally false because of 0x4ca, but the
only writer of a non-zero value is 0x3ce.

**Writer condition.** 0x21a loads `g_wifi_nvs` and 0x220 loads w = `[+1480]`. 0x228
`bltu s6(=1), w-1` goes to `.L115` only when w is not in {1, 2}. 0x3ae `bne w,3` sends anything
else to `.L114`. cfgq confirms that a5 at 0x3ae is the 0x220 load, that `.L115`'s only predecessor
is 0x228, and that 0x3ce is unreachable while avoiding 0x3b2. So the store needs w = 3, which the
review-29 premise excludes.

**CFG** (`reviewer/cfgq-gsp.txt`, `reviewer/cfgq-cmp.txt`; the bundled cfgq with no indirect jumps):

- `sc_get_ssid_passwd`: 0x474's a5 is defined only by 0x46c. 0x484, 0x4a2, 0x4bc, 0x4ca, 0xf28,
  0xf3a, 0xf56 and 0xf5a are all unreachable while avoiding 0x476 (the fall-through).
- `sc_cmp_bssid_crc`: 0x28's a5 is defined only by 0x16. The block 0x150..0x226 is entered only by
  0x30 `j .L10`, and every listed site is unreachable while avoiding 0x2a. There are no `jr` jumps
  or label escapes in either function.

## B. wpa_crypto_funcs+20

**References.** `wpa_crypto_funcs` is 52 bytes in `libnet80211.a` `ieee80211_crypto.o`
`.bss.wpa_crypto_funcs` (aliases `.LANCHOR2` and the section symbol). Both scans find 34 relocations
in 17 functions (`reviewer/anchorrefs.txt`, `reviewer/rawscan-wpa_crypto_funcs.txt`). Each one is a
lui/addi address pair.

I followed every address register with `followuse.py` (`reviewer/followuse.txt`):

- Every use is a load base, except the `memcpy` destination in `wpa_crypto_funcs_init`.
- In a few places the register is still live at a call. Those callees are `memcpy`, `memcmp`,
  `strnlen`, `sc_cmp_bssid_crc` and `esp_mesh_set_ie_crypto_key_internal`. All take at most 3
  arguments, so a5 is not an argument. I checked by hand that the last two define a5 before reading
  it.

**Provenance** (`reviewer/provenance.py`, `reviewer/provenance.txt`): the chain is
`memcpy(&wpa_crypto_funcs, a0_in, 52)` ← `wifi_crypto_init` a0+4 ← `wifi_init_process` msg+12 ←
`esp_wifi_init_internal` msg+12 = config ← `esp_wifi_init(config)`.

- Layout: `offsetof(wifi_init_config_t, wpa_crypto_funcs)` = 4, the size is 52, and +20 is
  `aes_128_decrypt`.
- Under the pinned ruling, the source table is `g_wifi_default_wpa_crypto_funcs`.
  `crypto_ops.c:42` sets `.aes_128_decrypt = aes_128_cbc_decrypt` unconditionally, and both
  implementations are strong definitions.
- The all-zero WEAK definition in `esp_wifi/remote/esp_wifi_remote.c` is compiled only when
  `CONFIG_ESP_WIFI_ENABLED` is off, as `remote/CMakeLists.txt` shows. It is not in a C3 default
  build.

**After init.** Nothing clears the table. Deinit does not write it, so once copied the slot stays
non-NULL. A second `esp_wifi_init` copies the same pinned table again.

**Ordering.** The callers of `sc_get_ssid_passwd` are reached through the chain below, which I
checked by name, section symbol and `.L` label across all 17 archives (`reviewer/callgraph-refs.txt`):

- The live caller chain runs up from `sc_recv_callback_broadcast` through `sc_recv_callback`,
  `sc_sniffer_cb`, `sc_pack_handle` and `sc_PackCallback`.
- `sc_PackCallback`'s address is taken only in `sc_wifi_scan_done`.
- `sc_wifi_scan_done`'s address is taken only in `sc_system_init_done`. That passes it to
  `esp_wifi_promiscuous_scan_start`, which is gated by `wifi_init_completed` at +0xe.
- `sc_system_init_done` is called from `esp_smartconfig_start_local` (through the IPC, gated by
  `wifi_init_completed` → NOT_INIT 0x3001) and from `sc_wifi_scan_done`.
- `sc_recv_callback_ht40_ctrl`, the other caller, is unreferenced.

`wifi_init_completed` means `s_wifi_init_state == 3`. The initial value in `.data` is 1. State 3 is
written only in two places:

- by `esp_wifi_init_internal`, after the `wifi_init_process` ioctl returns 0. Every success path of
  `wifi_init_process` passes the `wifi_crypto_init` call at 0xd4.
- by the deinit-failure restore, which is entered only from state 3.

## Controls

These are mutant copies, built by `reviewer/controls/make_mutants.py` with `controls/patch.py`.
Each one is flagged.

- **M1, mutant flag writer.** A copy of `sc_esptouch_v2.o` where `sc_set_state` becomes
  `li a0,1; lui a5,%hi(.LANCHOR3); sb a0,%lo(.LANCHOR3)(a5)`. The relocations were retargeted to
  `.LANCHOR3`, so this is an anchor-only store of 1. In the mutant archive, `anchorrefs.py` reports
  `store … sc_set_state+0xa R_RISCV_LO12_S via .LANCHOR3` (`controls/M1/anchorrefs.txt`).
- **Known positive.** The same scan finds the real writer, `sc_recv_completed+0x3ce`.
- **M2, mutant memcpy source.** `wifi_crypto_init` uses `addi a0,a0,8`, which points at the wrong
  field. Result: `FLAG 2`.
- **M3, mutant memcpy source.** `wpa_crypto_funcs_init` uses `mv a1,sp` instead of the caller's
  pointer. Result: `FLAG 1`. The unmutated members return `OVERALL PASS`
  (`reviewer/provenance.txt`).
- **M4, mutant writer through an address register.** `mt_set_lmk` 0x6a is changed from `lw` to
  `sw s3,16(a5)`. `anchorrefs.py` alone lists only `addr` lines for it, so the name and anchor scan
  would miss this. `followuse.py` flags `STORE-BASE mt_set_lmk+0x6a`. This is why every `addr` line
  must be followed.

## Disagreements and corrections (non-blocking)

1. **The brief misnames the member and overstates the writer count.** The brief says
   "sc_sniffer.o .LANCHOR3" and "single writer". The object is in `sc_esptouch_v2.o`, and there is
   also a zero writer at `sc_get_ssid_passwd` 0x4ca. The proof states both correctly.
2. **PROOF-g_change_ap §1 says s6 still holds the flag address at 0xd72 and 0xf16. It does not.**
   It says those two sites pass the flag's address as an argument (`sc_decode_data`, `sc_printf`).
   Reaching definitions say otherwise:
   - at 0xd72, s6 comes from 0x26c (`mv s6,a0`) or 0x298 (`li s6,0`);
   - at 0xf16, s6 comes from 0x366, which is `%hi(.LC35)`.

   The flag address never reaches those calls. The error is a conservative over-approximation and
   does not change the conclusion, but the text should be fixed.
3. **PROOF-g_change_ap's count is off by one.** It says "Ten of the sc_cmp_bssid_crc sites" are
   already approved, but it lists 11.
4. **Both proofs cite tools that are not in the review bundle.** They are `tools/pinned_cfg.py`,
   `tools/backwalk.py` and review 29's `nvsscan.py`, so I could not rerun them. I replaced them with
   cfgq `--preds`/`--avoid`, my own relocation backwalk and `followuse.py`. Ship them with the
   evidence or cite the cfgq equivalents.
5. **Residual assumption, shared by both proofs.** Each step relies on `ieee80211_ioctl`'s
   synchronous path returning the handler's result:
   - `wifi_init_process` returns 0 only after it has called `wifi_crypto_init`.
   - `ieee80211_ioctl` then waits with timeout -1 and returns msg+12.

   I read `ieee80211_ioctl` but did not trace the Wi-Fi task loop that writes the result back. If
   that write-back did not happen, every init would return the config pointer as an error, which
   contradicts working retail firmware. I accept the step.
6. **Out-of-bounds writes into either object are not covered.** A neighbouring object's
   out-of-bounds write that lands in `.bss.g_change_ap` or `.bss.wpa_crypto_funcs` is not treated as
   a writer. PROOF-g_change_ap §5 states this assumption explicitly, and the same assumption applies
   to B. I found no such path.

## Files

- `reviewer/verdicts-before-proofs.txt`: verdicts written before reading the proofs.
- `reviewer/anchorrefs*.txt`, `reviewer/rawscan-*.txt`: the reference scans.
- `reviewer/cfgq-*.txt`: the CFG queries.
- `reviewer/followuse.{py,txt}`: the address-register follow.
- `reviewer/provenance.{py,txt}`: the memcpy-source check.
- `reviewer/callgraph-refs.txt`: the caller backwalk.
- `reviewer/controls/`: the mutants M1–M4 and their outputs.
- `approved-sites.txt`, `rejected-sites.txt` (none rejected).
