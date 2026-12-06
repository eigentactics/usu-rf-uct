/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

__attribute__((aligned(4))) uint8_t g_lmac_cnt[192] = {0};

__attribute__((aligned(8))) uint8_t g_pm_cnt[72] = {0};

uint32_t s_t_old = 0;

uint32_t s_total = 0;

void (*s_wifi_gpio_debug_cb)(uint32_t, uint32_t) = NULL;
