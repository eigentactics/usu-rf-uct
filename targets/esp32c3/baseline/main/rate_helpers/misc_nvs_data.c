/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t g_log_level = 0;
uint32_t g_log_mod[6] = {0};
void *g_misc_nvs = 0;
uint8_t g_misc_nvs_init = 0;
const char *libcore_reversion_git = "c3-prime";
