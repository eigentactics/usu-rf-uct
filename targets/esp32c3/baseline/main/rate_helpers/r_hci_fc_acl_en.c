/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t hci_env[];
extern uint8_t hci_fc_env[];

uint32_t r_hci_fc_acl_en(void *enable)
{
    typedef void *(*platform_fn)(void *);
    void *a0 = enable;
    uint8_t index = 0;

    for (;;) {
        /* The indirect call receives the current a0 and replaces it. */
        platform_fn get_config = (platform_fn)r_plf_funcs_p[14];
        a0 = get_config(a0);

        if (index >= ((const uint8_t *)a0)[13]) {
            hci_fc_env[0] = (uint8_t)(uintptr_t)enable;
            return 0;
        }

        if (hci_env[24u + index] != 0)
            return 12;

        index = (uint8_t)(index + 1u);
    }
}
