/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern int32_t ble_txpwr_set(uint32_t type, uint32_t handle, uint32_t level);

typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t hci_vs_ble_qa_set_txpwr_lvl_cmd_handler(
    uint32_t tag, uint32_t params_addr, uint32_t unused, uint32_t source)
{
    const uint8_t *params = (const uint8_t *)(uintptr_t)params_addr;
    const uint8_t selector = params[0];
    uint32_t type;
    uint8_t *response;
    uint32_t level;

    (void)unused;

    if (selector <= 8)
        type = 4;
    else if (selector == 9)
        type = 1;
    else if (selector == 10)
        type = 2;
    else if (selector == 11)
        type = 0;
    else
        type = 5;

    response = ((alloc_fn)r_modules_funcs_p[50])(0x1101u, source, 0xfd13u, 2u);
    response[0] = 0;

    level = (uint32_t)params[1]
          | ((uint32_t)params[2] << 8)
          | ((uint32_t)params[3] << 16)
          | ((uint32_t)params[4] << 24);

    if (ble_txpwr_set(type, 0xffffu, level) != 0)
        response[0] = 0x12;

    response[1] = (uint8_t)tag;
    ((send_fn)r_ip_funcs_p[35])(response);
    return 0;
}
