/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t force_iq_set(uint32_t force_en, uint32_t tx_en,
                      uint32_t iq_gain, uint32_t iq_phase)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6000607c);
    const int result = phy_printf(
        "force_en=%d, tx_en=%d, iq_gain=%d, iq_phase=%d\n",
        (int)force_en, (int)tx_en, (int)iq_gain, (int)iq_phase);
    const uint32_t disabled = (force_en == 0);
    uint32_t value;

    value = *reg;
    *reg = value | UINT32_C(0x00000800);

    value = *reg;
    *reg = value | UINT32_C(0x08000000);

    value = *reg;
    if (tx_en != 0) {
        *reg = (value & UINT32_C(0xffffefff)) | (disabled << 12);

        value = *reg;
        *reg = (value & UINT32_C(0xffffffe0)) |
               (iq_gain & UINT32_C(0x1f));

        value = *reg;
        *reg = (value & UINT32_C(0xfffff81f)) |
               ((iq_phase & UINT32_C(0x3f)) << 5);
    } else {
        *reg = (value & UINT32_C(0xefffffff)) | (disabled << 28);

        value = *reg;
        *reg = (value & UINT32_C(0xffe0ffff)) |
               ((iq_gain & UINT32_C(0x1f)) << 16);

        value = *reg;
        *reg = (value & UINT32_C(0xf81fffff)) |
               ((iq_phase & UINT32_C(0x3f)) << 21);
    }

    return (uint32_t)result;
}
