/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void rom1_tsens_temp_read(void);
extern int phy_printf(const char *, ...);

typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

uint32_t esp_set_bt_cali_data(void *data)
{
    const volatile u32_alias *words = data;
    volatile uint8_t *p = phy_param;

    uint32_t mode = words[0];
    uint8_t flags = (uint8_t)((p[516] & 0x0fu) | (mode << 4));
    p[516] = flags;

    p[380] = (uint8_t)words[1];
    p[377] = (uint8_t)words[2];
    p[378] = (uint8_t)words[3];
    p[379] = (uint8_t)words[4];

    if ((flags & 0xf0u) == 0x10u) {
        rom1_tsens_temp_read();
        uint16_t temp = *(const volatile u16_alias *)(p + 146);
        *(volatile u16_alias *)(p + 526) = temp;
    }

    if (p[377] > 40u || p[378] > 40u || p[379] > 40u) {
        phy_printf("err_code=%d,bt_atten out or range\n!", 1);
        return 1u;
    }

    return 0u;
}
