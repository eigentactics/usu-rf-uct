/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t em_base_reg_lut[];
extern void **r_plf_funcs_p;

typedef void (*emi_offset_check_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_emi_get_em_mapping_idx_by_offset(uint32_t offset)
{
    uint32_t index = (uint16_t)(offset >> 10);

    if (index > 50u) {
        emi_offset_check_fn check = (emi_offset_check_fn)r_plf_funcs_p[3];
        check(offset, index, "emi.c", 345u);
    }

    return em_base_reg_lut[index * 4u];
}
