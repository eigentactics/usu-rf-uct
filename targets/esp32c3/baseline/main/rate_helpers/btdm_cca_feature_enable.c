/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern uint8_t r_cca_funcs_ro[];

uint32_t btdm_cca_feature_enable(void)
{
    void *dest = (uint8_t *)r_ip_funcs_p + 0x944;
    return (uint32_t)(uintptr_t)memcpy(dest, r_cca_funcs_ro, 156);
}
