/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *s_michael_mic_failure_cb;

uint32_t pp_register_michael_mic_failure_cb(uint32_t callback)
{
    s_michael_mic_failure_cb = (void *)(uintptr_t)callback;
    return 0;
}
