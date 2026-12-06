/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

uint32_t hci_le_set_evt_mask_cmd_handler(uint32_t mask_addr, uint32_t opcode)
{
    typedef void (*set_event_mask_fn)(void *, uint32_t);
    typedef void (*send_completion_fn)(uint32_t, uint32_t);

    /* Keep the external memcpy call even when built with optimizations. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    copy(p_llm_env, (const void *)(uintptr_t)mask_addr, 8);

    ((set_event_mask_fn)r_ip_funcs_p[128 / 4])(p_llm_env, 4);
    ((send_completion_fn)r_ip_funcs_p[1208 / 4])(opcode, 0);

    return 0;
}
