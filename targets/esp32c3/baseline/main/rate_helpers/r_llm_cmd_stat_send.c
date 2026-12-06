/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_llm_cmd_stat_send(uint32_t opcode, uint32_t status)
{
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(void *);

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *param = alloc(0x1102u, 0u, opcode, 1u);
    param[0] = (uint8_t)status;

    send_fn send = (send_fn)r_ip_funcs_p[140 / 4];
    return send(param);
}
