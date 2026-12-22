<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# hal_crypto_set_key_entry: no GCMP algorithm byte in the default-sdkconfig domain (0x18a, 0x19a)

Status: for independent review (audit A-1222-full, WRONG `hal_crypto_set_key_entry`). Author:
a1222-wifi-small (Claude). Pinned archives: libpp.a (sha256 cc2a0cf5…), libnet80211.a (ce1d11b7…),
libwapi.a (75c66b36…), libespnow.a (5e122758…), ESP-IDF v6.1.1 sources.

## Claim

In the default-sdkconfig domain, the algorithm byte `hal_crypto_set_key_entry` reads at a3+1
(`lbu a4,1(s4)` at +0xc2) is in {0, 1, 2, 3, 4, 5} in the default build (7 only with 11R) and never 9 (`WIFI_WPA_ALG_GCMP`). Hence:

- site **0x18a** (`bne a4,a1(=9)` → +0x1a4) is one-way: only the "not 9" arm is feasible;
  0x18a → 0x18e (alg == 9) is infeasible;
- site **0x19a** (`bne s5,32`, reached only through 0x18e) is never executed: both arms infeasible.

Domain basis: coordinator ruling 2026-12-22 ("Non-default Kconfig values (GCMP support, ...) are out
of domain"). `CONFIG_ESP_WIFI_GCMP_SUPPORT` is `default n` (components/esp_wifi/Kconfig:442–444);
`CONFIG_GCMP` is defined for wpa_supplicant only `if(CONFIG_ESP_WIFI_GCMP_SUPPORT)`
(components/wpa_supplicant/CMakeLists.txt:339–340); `wpa_cipher_to_alg` returns
`WIFI_WPA_ALG_GCMP` only inside `#ifdef CONFIG_GCMP` (src/common/wpa_common.c:1602–1617) and otherwise
maps to {CCMP 3, TKIP 2, WEP104 5, WEP40 1, NONE 0}.

## 1. Caller chain (relocation census)

Method: `objdump -dr` and `objdump -r` over every `components/*/lib/esp32c3/*.a`, every relocation
type, symbol and `.text.<name>` section symbol; ROM linker scripts `components/esp_rom/esp32c3/ld/*.ld`.

| Callee | References (all pinned C3 archives) | Address taken / ROM binding |
|---|---|---|
| `hal_crypto_set_key_entry` | libpp `wDev_Insert_KeyEntry` +0x3c (CALL) only | none / none |
| `wDev_Insert_KeyEntry` | libpp `ic_set_key` +0x26 (tail CALL) only | none / none |
| `ic_set_key` | libespnow `mt_set_lmk` +0x110; libnet80211 `esp_wifi_set_key_internal` +0x44, `ppInstallKey` +0xbc, `esp_wifi_set_ap_key_internal` +0xf6 | none / none |

No ROM `*.ld` file names any of these, and none of them is address-taken (no HI20/LO12/32 relocation
outside the CALLs), so no ROM code or function table reaches them.

**Argument flow to the byte.** `ic_set_key` +0x6 `mv a0,a1`: its a1 becomes `wDev_Insert_KeyEntry`'s
a0, which +0x4 stores with `sb a0,5(sp)`; +0x34 passes `a3 = sp+4`, so info[1] = the low byte of
`ic_set_key`'s **a1**. Neither function alters it.

## 2. Sources of `ic_set_key`'s a1

| Caller | a1 | Value set |
|---|---|---|
| `mt_set_lmk` +0x108 | `li a1,3` | {3} (CCMP) |
| `esp_wifi_set_key_internal` | its own a1 (+0x4/+0x40) | no caller: no relocation to it in any pinned archive and no ESP-IDF reference; not address-taken. Unreachable |
| `esp_wifi_set_ap_key_internal` +0xee | `zext.b a1,s1`, s1 = its a0 (+0x14) | see 2a |
| `ppInstallKey` +0xb6 | `zext.b a1,s1`, s1 = its a0 (+0x18) | see 2b |

**2a. `esp_wifi_set_ap_key_internal(alg, ...)`.** No archive caller. Its only ESP-IDF caller is
`wpa_auth_set_key` (src/ap/wpa_auth.c:195–226), which diverts `WIFI_WPA_ALG_IGTK` to
`esp_wifi_set_igtk_internal` and passes every other alg through. Its callers pass:
`WIFI_WPA_ALG_NONE` (wpa_auth.c:1480), `wpa_cipher_to_alg(sm->pairwise)` (:2289–2291),
`wpa_cipher_to_alg(wpa_auth->conf.wpa_group)` (:2781–2783), `WIFI_WPA_ALG_IGTK` (:2789, diverted).
Value set: {0, 1, 2, 3, 5}.

**2b. `ppInstallKey(alg, ...)`.** Callers (relocation census): libnet80211 `cnx_connect_op` +0x14c,
+0x16a (`li a0,1` at +0x148, +0x168) and +0x19c (`li a0,5` at +0x198); libnet80211
`esp_wifi_set_sta_key_internal` +0x62 (tail call, a0 = s1 = its own a0, unchanged: +0xa, +0x5a);
libwapi `wapi_set_key` +0x60 (tail call, a0 = s2 = its own **a1**: +0xc, +0x56). No other reference.

- `esp_wifi_set_sta_key_internal(alg, ...)`: no archive caller; only ESP-IDF caller
  `wpa_install_key` (esp_supplicant/src/esp_wpa_main.c:56–60), called only by `wpa_sm_set_key`
  (src/rsn_supp/wpa.c:2926–2947). Its callers pass `alg = wpa_cipher_to_alg(sm->pairwise_cipher)`
  (wpa.c:850/858 and 1626/1639), `gd->alg = wpa_cipher_to_alg(group_cipher)` (wpa.c:885, used at
  973/981), and, in src/rsn_supp/wpa_ft.c (compiled only with `CONFIG_ESP_WIFI_11R_SUPPORT`, default n;
  CMakeLists.txt:199), `wpa_cipher_to_alg(...)` (:376, :651) and `WIFI_WPA_ALG_IGTK` (:749).
  Value set: {0, 1, 2, 3, 5} (∪ {7} only in an 11R build).
- `wapi_set_key(sm, alg, ...)`: not called directly; its address is stored only by `wapi_sm_init`
  (+0xce/+0xd2 HI20/LO12, `sw` to the ops table +4 at +0xd6). The ops +4 slot is loaded only at
  `wapi_txcb` +0x88 and `wapi_process_packet_type` +0x3fc, each followed by `jalr t1` with
  `a1 = (sm word == 1024) << 2` (`addi -1024; seqz; slli 2`: +0x8c..+0x96 on sm+376, +0x404..+0x418 on
  sm+372). Value set: {0, 4} (4 = `WIFI_WAPI_ALG_SMS4`).

Union over every source: {0, 1, 2, 3, 4, 5} (7 only in an 11R build). 9 is absent in the default
domain, which proves the claim. (In a build with `CONFIG_ESP_WIFI_GCMP_SUPPORT=y`, both
`wpa_cipher_to_alg` paths of 2a and 2b would yield 9: the gate is exactly that Kconfig option.)

## 3. Effect on the fixture

The wave31 cases with info[1] = 9 (cases 1 and 2: `(5, key_al, 32, 9, 3, 0)`, `(1, key_al, 16, 9, 1, 0)`)
lie outside the domain and are labelled by the caller-domain screen. Arms that lose their only
witness with them (audit fork ppphywapi):

- 0x18a → 0x18e and both arms of 0x19a: infeasible by this proof (0x18a one-way, 0x19a unexecuted);
- 0xe6 → 0xec (hw index > 3 with a type other than the WEP-40 mode): **feasible**, restored by an
  in-domain twin (CCMP, alg 3, index > 3, aligned key), not by this proof. `ic_set_key`'s index
  argument (a4) is not bounded here.

## Residuals

- 2b's `wapi_set_key` census of ops+4 loads is by displacement within libwapi (the only archive that
  references `wapi_set_key`); a load of the ops table through another base in another archive is not
  excluded beyond the absence of any `wapi_set_key` relocation outside `wapi_sm_init`.
- The ESP-IDF source census assumes the default sdkconfig of the domain (GCMP and 11R off). Neither
  residual can introduce 9: the only producer of 9 in all of ESP-IDF is `wpa_cipher_to_alg` under
  `CONFIG_GCMP` (repository-wide search for `WIFI_WPA_ALG_GCMP`: the enum at
  esp_supplicant/src/esp_wifi_driver.h:33 and wpa_common.c:1608 only).
