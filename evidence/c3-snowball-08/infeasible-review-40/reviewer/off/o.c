/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
#include "esp_private/wifi_os_adapter.h"
_Static_assert(__builtin_offsetof(wifi_osi_funcs_t,_log_write)==332,"off");
int off_lw = __builtin_offsetof(wifi_osi_funcs_t,_log_write);
int off_magic = __builtin_offsetof(wifi_osi_funcs_t,_magic);
int off_lwv = __builtin_offsetof(wifi_osi_funcs_t,_log_writev);
