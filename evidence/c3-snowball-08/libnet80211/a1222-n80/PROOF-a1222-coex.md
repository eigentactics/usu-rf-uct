<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Coex status is 0 in the default Wi-Fi-only build: cnx_auth_done 0x266, cnx_sta_scan_cmd 0x280..0x2bc (for review)

Author: claude/a1222-n80, 2026-12-22. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member
`wl_cnx.o`.

## Sites

**cnx_auth_done.** +0x25c..+0x262 calls g_osi_funcs_p+400; 0x266 branches on the result. The non-zero
arm is claimed infeasible. Case 9 (coex 1) is labelled. Its twin (coex 0, `twin_zero`) now witnesses
the five other arms the audit found only on case 9.

**cnx_sta_scan_cmd.** +0x272..+0x27e calls g_osi_funcs_p+400, and 0x280 `beqz a0,.L129` skips the
block +0x282..+0x2d4 when the result is 0. The claims:
- 0x280's fall-through (non-zero) is infeasible;
- the seven sites inside the block are unreachable: 0x284, 0x288, 0x28c, 0x292, 0x2b0, 0x2b6, 0x2bc;
- the block's only entry is 0x280's fall-through, and nothing else targets +0x282..+0x2bc.

Cases 6, 7, 9, 10, 12, 13 and 14 (coex 1) are labelled. Their coex 0 twins were appended (wave28.py).

## Argument

1. **The slot.** g_osi_funcs_p+400 is `_coex_status_get` in ESP-IDF's `wifi_osi_funcs_t`, by
   offsetof (fork n80b). g_osi_funcs_p holds ESP-IDF's adapter `g_wifi_osi_funcs`: the domain's OS
   adapter, installed by esp_wifi_init (precedent review 46).
2. **The default build.** In ESP-IDF v6.1.1, `components/esp_wifi/esp32c3/esp_adapter.c:406`
   `coex_status_get_wrapper` returns `coex_status_get(...)` only under
   `CONFIG_SW_COEXIST_ENABLE || CONFIG_EXTERNAL_COEX_ENABLE`, and returns 0 otherwise.
   - SW coexistence needs Bluetooth or 802.15.4, both default n.
   - External coex defaults to n.
3. **Ruling.** The 2026-12-21 compiled-out-gate ruling, restated on 2026-12-22 (A-1222-full), puts
   non-default Kconfig values, including coex in a Wi-Fi-only default build, out of domain. So the
   call returns 0 in every in-domain execution.
4. **Precedent.** The same slot and the same argument were approved for pm_coex_tbtt_process 0x7c
   (infeasible review 46, `evidence/c3-snowball-08/libpp/strength/PROOF-started-lemmafree.md`).

No caller, task or callback fact is used beyond the adapter identity.

## Other twin fix in cnx_sta_scan_cmd

Case 12 also stubbed `scan_bitmap_to_channel_list` to 1. That function returns only 0 or −1 (its
`li a0,-1` and success paths), so the case is labelled. Its twin uses −1, which the real function
returns for case 12's inputs (empty 2.4 GHz bitmap; fork n80b), and coex 0.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=cnx_auth_done --disassemble=cnx_sta_scan_cmd $A
sed -n 404,414p $IDF_PATH/components/esp_wifi/esp32c3/esp_adapter.c
grep -n '_coex_status_get' $IDF_PATH/components/esp_wifi/include/esp_private/wifi_os_adapter.h
```
