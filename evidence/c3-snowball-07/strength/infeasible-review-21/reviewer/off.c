// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include "esp_private/wifi_os_adapter.h"
#define O(f) int f##_off = offsetof(wifi_osi_funcs_t, f);
O(_coex_status_get) O(_coex_schm_curr_phase_get) O(_coex_schm_status_bit_set) O(_coex_schm_curr_period_get) O(_coex_schm_interval_get) O(_coex_init) O(_coex_schm_get_phase_by_idx) O(_coex_deinit)
int sz = sizeof(wifi_osi_funcs_t);
