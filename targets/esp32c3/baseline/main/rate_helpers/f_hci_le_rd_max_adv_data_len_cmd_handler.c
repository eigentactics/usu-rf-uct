/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*alloc_cmd_complete_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_event_fn)(void *);

uint32_t f_hci_le_rd_max_adv_data_len_cmd_handler(void *unused, uint32_t opcode)
{
    (void)unused;

    alloc_cmd_complete_fn alloc =
        (alloc_cmd_complete_fn)r_modules_funcs_p[200 / 4];
    unsigned char *event = alloc(0x1101u, 0u, opcode, 4u);
    unsigned char *env = p_llm_env;

    unsigned char status = 0x0c;
    if (env[215] != 1u) {
        env[215] = 2u;
        status = 0;
    }

    event[0] = status;
    *(uint16_t *)(event + 2) = 1650u;

    send_event_fn send = (send_event_fn)r_ip_funcs_p[140 / 4];
    send(event);
    return 0u;
}
