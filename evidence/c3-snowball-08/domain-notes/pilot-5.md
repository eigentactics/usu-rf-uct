<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh domain notes, pilot (5 bodies), coordinator rule of 2026-12-18

Per-case outcomes are from regress.py --case-edges (regress.py --case-edges over the mesh pools). The arms are
the retail outcomes counted both ways.

## esp_mesh_connect, esp_mesh_disconnect (identical shape)
- 0x10 `bnez a5` (a5 = g_is_mesh_started, mesh.o .bss, reached through mesh.o's .LANCHOR0):
  - started arm (0x62): esp_mesh_start forms the address (+0xbc `mv s1,s1` LO12_I .LANCHOR0) and
    stores through it;
  - not-started arm (0x12): esp_mesh_stop +0x11e `sb zero,0(a5)` (LO12_S .LANCHOR0), and the
    zero-initialised .bss before esp_mesh_start.
  - Both are public APIs, so both arms are in domain.
- 0x1c `bgeu 2, g_log_level` (libcore misc_nvs.o .bss): esp_wifi_internal_set_log_level
  (libnet80211 +0xa `sw a0,0(g_log_level)`, accepting 0..7) is called by esp_wifi_init's
  esp_wifi_set_log_level from CONFIG_LOG_MAXIMUM_LEVEL. Level <= 2 takes 0x8a and level >= 3
  takes 0x20, so both arms are in domain (Kconfig choice).
- 0x2e: class A (`beqz` on g_osi_funcs_p). The NULL arm (0x58) was reached only by an
  out-of-domain case (connect: case 13). It needs the class-A proof, so this site joins the A/B
  batch.
- 0x34: class B, one-way, in the A/B batch.

## esp_mesh_get_attempts (0x8), esp_mesh_get_beacon_interval (0x0)
- 0x8 / 0x0 `bnez a0` (the out-pointer argument): these are public APIs, so the real callers are
  applications, and both NULL and non-NULL pointers are in domain.
- 0x14 / 0xc: g_log_level, as above.
- 0x26: class A with the NULL arm reached out of domain, so it joins the A/B batch.
- 0x2c: class B, one-way, in the batch.

## esp_mesh_channel_enable_jp
- 0x28 `beqz a0` (esp_wifi_set_country's return; the caller passes a fixed valid JP country):
  - fail arm (0x2a): esp_wifi_set_country can return ESP_ERR_WIFI_NOT_INIT (deinit race, in
    domain per the ruling); ESP_ERR_INVALID_ARG is excluded by the fixed argument;
  - success arm (0x6a): ESP_OK.
- 0x34: g_log_level, as above.
- 0x40: class A with the NULL arm reached out of domain (case 12), so it joins the A/B batch.
- 0x46: class B, one-way, in the batch.

## Result
All 5 bodies are promotable once the A/B review approves their A/B sites, including the 5 both-ways
class A sites listed above. Those 5 sites need adding to the review batch.
