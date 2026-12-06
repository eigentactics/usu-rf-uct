/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

static void set_pti_field(uint32_t shift, uint32_t pti)
{
    uint32_t value = COEX_REG(COEX_HW_EXT_PTI_REG);
    COEX_REG(COEX_HW_EXT_PTI_REG) = (value & ~(0xfu << shift)) | ((pti & 0xfu) << shift);
}

void hal_set_extern_pti(uint32_t pti0, uint32_t pti1, uint32_t pti2,
                        uint32_t pti3, uint32_t pti4, uint32_t pti5)
{
    hal_coex_set_wait_time(2, 2);

    set_pti_field(12, 0);
    set_pti_field(8, pti1);
    set_pti_field(4, pti0);
    set_pti_field(0, pti2);
    set_pti_field(24, pti3);
    set_pti_field(20, pti4);
    set_pti_field(16, pti5);
}
