/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_plf_funcs_p;

typedef uint32_t (*platform_assert_fn)(const char *, const char *, int);

uint32_t r_hci_ble_adv_report_tx_check(void *message)
{
    const unsigned char *bytes = message;
    const unsigned int id = bytes[4] | ((unsigned int)bytes[5] << 8);

    if (id == 0x1104u) {
        const unsigned int type = bytes[12];

        if (type == 2u || (type & 0xfdu) == 13u) {
            const uint8_t count = hci_tl_env[24];

            if (count == 0) {
                platform_assert_fn handler =
                    (platform_assert_fn)r_plf_funcs_p[2];
                return handler(0, "hci_tl.c", 373);
            }

            hci_tl_env[24] = (uint8_t)(count - 1u);
        }
    }

    return (uint32_t)(uintptr_t)message;
}
