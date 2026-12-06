/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t rwip_rf[];
extern void *p_llm_env;

typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint8_t (*power_index_fn)(int8_t, uint8_t);
typedef int8_t (*power_dbm_fn)(uint8_t, uint8_t);
typedef void (*send_fn)(void *);

static uintptr_t load_rv32_pointer(const uint8_t *p)
{
    return (uintptr_t)p[0]
         | ((uintptr_t)p[1] << 8)
         | ((uintptr_t)p[2] << 16)
         | ((uintptr_t)p[3] << 24);
}

uint32_t hci_le_rd_adv_ch_tx_pw_cmd_handler(void *unused, uint32_t src_id)
{
    (void)unused;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, 0u, src_id, 2u);

    power_dbm_fn power_dbm = (power_dbm_fn)load_rv32_pointer(rwip_rf + 20);
    power_index_fn power_index =
        (power_index_fn)load_rv32_pointer(rwip_rf + 28);
    uint8_t index = power_index(4, 13);
    response[1] = (uint8_t)power_dbm(index, 1);

    uint8_t *env = p_llm_env;
    uint8_t status = 12;
    if (env[215] != 2) {
        env[215] = 1;
        status = 0;
    }
    response[0] = status;

    send_fn send = (send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
