/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdarg.h>

#include "esp_private/wifi_os_adapter.h"
int o360 = offsetof(wifi_osi_funcs_t, _malloc_internal);
int olog = offsetof(wifi_osi_funcs_t, _log_write);
int ots = offsetof(wifi_osi_funcs_t, _log_timestamp);
int ofree = offsetof(wifi_osi_funcs_t, _free);
