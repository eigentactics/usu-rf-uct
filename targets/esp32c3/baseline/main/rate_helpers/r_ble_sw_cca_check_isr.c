/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*cca_check_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_ble_sw_cca_check_isr(void)
{
    uint32_t status = *(volatile const uint32_t *)(uintptr_t)0x60031360u;
    cca_check_fn check = (cca_check_fn)r_ip_funcs_p[688u / sizeof(void *)];

    return check((status >> 12) & 0xffu,
                 (status >> 4) & 0x7fu,
                 (status >> 29) & 1u);
}
