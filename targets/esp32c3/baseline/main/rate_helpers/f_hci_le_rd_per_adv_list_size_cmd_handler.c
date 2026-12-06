/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t f_hci_le_rd_per_adv_list_size_cmd_handler(uint32_t unused,
                                                 uint32_t opcode)
{
    (void)unused;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    unsigned char *response = alloc(0x1101, 0, (uint16_t)opcode, 2);
    unsigned char *env = p_llm_env;
    unsigned char status = 12;

    if (env[215] != 1) {
        env[215] = 2;
        status = 0;
    }

    response[0] = status;
    response[1] = 12;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
