// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
#include <stddef.h>
#include "esp_private/wifi_os_adapter.h"
int o_log = offsetof(wifi_osi_funcs_t, _log_write);
int o_logv = offsetof(wifi_osi_funcs_t, _log_writev);
int o_magic = offsetof(wifi_osi_funcs_t, _magic);
int sz = sizeof(wifi_osi_funcs_t);
