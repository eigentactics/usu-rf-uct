/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(const void *);

uint32_t hci_le_rd_suggted_dft_data_len_cmd_handler(void)
{
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101, 0, 0x2023, 6);
    const uint8_t *env = p_llm_env;
    uint16_t tx_octets = *(const uint16_t *)(env + 156);
    uint16_t tx_time = *(const uint16_t *)(env + 158);

    event[0] = 0;
    *(uint16_t *)(event + 2) = tx_octets;
    *(uint16_t *)(event + 4) = tx_time;

    ((msg_send_fn)r_ip_funcs_p[35])(event);
    return 0;
}
