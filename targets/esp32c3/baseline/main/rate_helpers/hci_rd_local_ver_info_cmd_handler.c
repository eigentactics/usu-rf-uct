/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void *sdk_cfg_priv_opts;

typedef void *(*alloc_fn_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn_t)(void *);

uint32_t hci_rd_local_ver_info_cmd_handler(uint32_t unused, uint32_t opcode)
{
    (void)unused;

    alloc_fn_t alloc = (alloc_fn_t)r_modules_funcs_p[50];
    volatile uint8_t *evt = alloc(0x1101u, 0u, opcode, 10u);
    uint16_t manufacturer = *(const volatile uint16_t *)
        ((uintptr_t)&sdk_cfg_priv_opts + 0x34u);

    *(volatile uint16_t *)(evt + 0) = 0x0900u;
    void **ip_funcs = *(void **volatile *)&r_ip_funcs_p;
    *(volatile uint16_t *)(evt + 8) = 22u;
    *(volatile uint16_t *)(evt + 2) = 22u;
    evt[4] = 9u;
    send_fn_t send = (send_fn_t)((void *volatile *)ip_funcs)[35];
    *(volatile uint16_t *)(evt + 6) = manufacturer;

    send((void *)evt);
    return 0u;
}
