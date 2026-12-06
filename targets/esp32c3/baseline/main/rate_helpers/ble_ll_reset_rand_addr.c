/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern uint8_t co_null_bdaddr[];
extern uint32_t llm_is_non_con_legacy_act_ongoing_check(void);

uint32_t ble_ll_reset_rand_addr(void)
{
    if (llm_is_non_con_legacy_act_ongoing_check() != 0)
        return 12;

    /* Preserve the external call rather than letting the compiler inline it. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy((uint8_t *)p_llm_env + 18, co_null_bdaddr, 6);
    return 0;
}
