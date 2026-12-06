/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llm_local_supp_cmds[];

typedef uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

/* Use alternate C names so the compiler retains the external calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *zero_bytes(void *, int, size_t) __asm__("memset");

uint32_t hci_rd_local_supp_cmds_cmd_handler(uint32_t unused, uint32_t opcode)
{
    (void)unused;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101u, 0u, opcode, 65u);

    copy_bytes(event + 1, llm_local_supp_cmds, 40u);
    zero_bytes(event + 41, 0, 24u);
    event[0] = 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(event);
    return 0;
}
