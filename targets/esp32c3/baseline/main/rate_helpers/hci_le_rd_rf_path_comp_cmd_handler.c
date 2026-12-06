/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef const uint8_t *(*plf_query_fn)(void *);
typedef void (*msg_send_fn)(void *);

uint32_t hci_le_rd_rf_path_comp_cmd_handler(void)
{
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *msg = alloc(0x1101, 0, 0x204c, 6);

    const uint8_t *env = p_llm_env;
    uint16_t comp200 = *(const volatile uint16_t *)(env + 200);
    uint16_t comp202 = *(const volatile uint16_t *)(env + 202);
    *(volatile uint16_t *)(msg + 4) = comp200;
    *(volatile uint16_t *)(msg + 2) = comp202;

    /* The indirect call enters with the allocated message pointer in a0. */
    plf_query_fn query = (plf_query_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *cfg = query(msg);
    msg[0] = cfg[24] == 0 ? 12 : 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[140 / 4];
    send(msg);
    return 0;
}
