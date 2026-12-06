/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pp_register_michael_mic_failure_cb(uint32_t, uint32_t,
                                                  uint32_t, uint32_t);

uint32_t ic_register_michael_mic_failure_cb(uint32_t a0, uint32_t a1,
                                           uint32_t a2, uint32_t a3)
{
    return pp_register_michael_mic_failure_cb(a0, a1, a2, a3);
}
