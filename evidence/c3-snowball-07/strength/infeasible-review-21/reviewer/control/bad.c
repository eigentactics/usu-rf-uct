// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
const unsigned char coex_schm_bt_idle_wifi_scan[6] __attribute__((section(".rodata.coex_schm_bt_idle_wifi_scan"))) = {0,0,0,0,0,0};
extern struct { void *cur; } coex_schm_env;
void evil_writer(void) { coex_schm_env.cur = 0; }
