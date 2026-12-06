/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_param.h"

/* Use the external memcpy symbol without compiler builtin substitution. */
extern void *rf_cal_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t rf_cal_halfword __attribute__((__may_alias__));

/* addr is an esp_phy_calibration_data_t; restore part of its phy_param image. */
uint32_t rf_cal_data_recovery(uint32_t addr)
{
    const uintptr_t image = (uintptr_t)addr + PHY_PARAM_CAL_DATA_OFFSET;
    void *result = rf_cal_memcpy(
        &phy_param.param_flag,
        (const void *)(image + offsetof(struct phy_param, param_flag)), 244u);

    uint16_t value = *(const volatile rf_cal_halfword *)(
        image + offsetof(struct phy_param, sar_dc_code));
    *(volatile uint16_t *)&phy_param.sar_dc_code = value;

    value = *(const volatile rf_cal_halfword *)(
        image + offsetof(struct phy_param, sar_ref_code));
    *(volatile uint16_t *)&phy_param.sar_ref_code = value;

    return (uint32_t)(uintptr_t)result;
}
