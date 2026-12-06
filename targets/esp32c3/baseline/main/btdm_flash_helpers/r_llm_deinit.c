/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_llm_adv_set_all_release(uint32_t, uint32_t);
extern uint32_t r_ble_log_internal_x1(const char *, uint32_t);

uint32_t r_llm_deinit(uint32_t reason)
{
    if (reason == 2u) {
        /* The original call has reason in both a0 and a1. */
        r_llm_adv_set_all_release(reason, reason);
    }

    /* Forward the logger's a0 result, as the original tail call does. */
    return r_ble_log_internal_x1((const char *)(uintptr_t)0x400e0170u,
                                 reason);
}
