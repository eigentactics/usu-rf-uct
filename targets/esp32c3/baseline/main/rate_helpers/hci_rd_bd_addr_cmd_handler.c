/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;

/* Keep the copy as an external call rather than a compiler builtin. */
extern void *bd_addr_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_rd_bd_addr_cmd_handler(uint32_t unused, uint32_t opcode)
{
    (void)unused;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101u, 0u, opcode, 7u);

    bd_addr_copy(event + 1, (const uint8_t *)p_llm_env + 12, 6);
    event[0] = 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(event);

    return 0;
}
