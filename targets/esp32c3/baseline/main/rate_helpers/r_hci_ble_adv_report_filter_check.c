/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_modules_funcs_p;

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

uint32_t r_hci_ble_adv_report_filter_check(void *msg)
{
    const uint8_t *p = msg;
    volatile uint8_t *env = hci_tl_env;

    if (load_le16(p + 4) != 0x1104u)
        return 0;

    switch (p[12]) {
    case 13: {
        unsigned active = ((load_le16(p + 14) >> 5) & 3u) == 1u;
        unsigned slot = p[23] == 1u ? 25u : 26u;
        uint8_t state = env[slot];
        unsigned drop = state == 2u || (state == 0u && env[24] > 3u);

        env[slot] = (uint8_t)(active << drop);
        if (drop)
            goto discard;
        break;
    }

    case 15: {
        unsigned slot = 27u + p[14];
        unsigned active = p[19] == 1u;
        uint8_t state = env[slot];
        unsigned drop = state == 2u;

        if (!drop) {
            uint8_t count = env[24];
            drop = state == 0u && count > 3u;
        }

        env[slot] = (uint8_t)(active << drop);
        if (drop)
            goto discard;
        break;
    }

    case 2:
        if (env[24] > 3u)
            goto discard;
        break;

    default:
        return 0;
    }

    env[24] = (uint8_t)(env[24] + 1u);
    return 0;

discard:
    ((void (*)(void *))r_modules_funcs_p[54])(msg);
    return 1;
}
