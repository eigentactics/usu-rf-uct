/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t ble_ext_funcs_list[];

uint32_t hci_vendor_ble_qa_test_cmd_handler(uint32_t arg0, uint32_t arg1,
                                           uint32_t arg2, uint32_t arg3)
{
    typedef const uint8_t *(*config_fn)(uint32_t, uint32_t,
                                        uint32_t, uint32_t);
    typedef uint32_t (*handler_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*fallback_fn)(uint32_t, uint32_t);

    const uint8_t *config =
        ((config_fn)r_plf_funcs_p[56 / 4])(arg0, arg1, arg2, arg3);

    if (config[23] == 1) {
        uint32_t selector = *(const uint8_t *)(uintptr_t)arg1;

        for (unsigned int i = 0; i < 38; ++i) {
            const uint8_t *entry = ble_ext_funcs_list + 8 * i;
            uint32_t key = (uint32_t)entry[0] | ((uint32_t)entry[1] << 8);

            if (key == selector) {
                uint32_t address = (uint32_t)entry[4]
                                 | ((uint32_t)entry[5] << 8)
                                 | ((uint32_t)entry[6] << 16)
                                 | ((uint32_t)entry[7] << 24);
                if (address != 0) {
                    return ((handler_fn)(uintptr_t)address)(
                        selector, arg1 + 1u, arg2, arg3);
                }
                break;
            }
        }
    }

    ((fallback_fn)r_ip_funcs_p[1208 / 4])(0xfd13u, 1u);
    return 0;
}
