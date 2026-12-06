/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llm_local_le_states[8];

typedef void *(*message_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_le_rd_supp_states_cmd_handler(void)
{
    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101, 0, 0x201c, 9);

    memcpy(response + 1, llm_local_le_states, 8);
    response[0] = 0;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
