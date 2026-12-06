/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void rom1_tsens_temp_read(void);
extern int phy_printf(const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t esp_set_wifi_cali_data(void *data)
{
    const alias_u32 *words = data;
    const uint8_t mode = (uint8_t)(words[0] & 0x0fu);

    phy_param[516] = (uint8_t)((phy_param[516] & 0xf0u) | mode);
    phy_param[517] = (uint8_t)words[1];
    for (unsigned i = 0; i < 6; ++i)
        phy_param[518 + i] = (uint8_t)words[2 + i];

    if (mode == 1) {
        rom1_tsens_temp_read();
        *(alias_u16 *)(phy_param + 524) =
            *(const alias_u16 *)(phy_param + 146);
    }

    uint32_t result = 0;
    const uint8_t rate = phy_param[517];
    if ((rate & 0x0fu) > 13u || (rate >> 4) > 13) {
        phy_printf("err_code=%d,rate_index error \n!", 1);
        result = 1;
    }

    const volatile uint8_t *power = phy_param + 518;
    for (unsigned i = 0; i < 6; ++i) {
        if ((uint8_t)(power[i] + 100u) > 200u) {
            phy_printf("err_code=%d,power_index out or range\n!", 2);
            return 2;
        }
    }

    return result;
}
