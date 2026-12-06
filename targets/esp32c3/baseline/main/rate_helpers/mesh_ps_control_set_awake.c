/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ie[58];

uint32_t mesh_ps_control_set_awake(void *arg0, void *arg1,
                                   void *arg2, void *arg3)
{
    volatile uint8_t *control = arg0;

    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (g_mesh_ie[17] != 0) {
        for (unsigned i = 0; i < 10; ++i) {
            volatile uint8_t *slot = control + 34u + 4u * i;

            if ((slot[3] & 1u) != 0) {
                slot[3] |= 2u;
                slot[2] = slot[0];
                slot[3] |= 4u;
            }
        }
    }

    control[33] = 1;
    control[27] = 1;
    return 0;
}
