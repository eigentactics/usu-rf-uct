/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_quick_funcs[176];

int ieee80211_public_action_recv_mesh_awake(void *arg0, void *arg1,
                                          uint8_t *start, uint8_t *end)
{
    void (*callback)(uint8_t *, int);
    unsigned char *repr = (unsigned char *)&callback;

    (void)arg0;
    (void)arg1;

    _Static_assert(sizeof callback == 4, "RV32 function pointer required");
    repr[0] = esp_mesh_quick_funcs[172];
    repr[1] = esp_mesh_quick_funcs[173];
    repr[2] = esp_mesh_quick_funcs[174];
    repr[3] = esp_mesh_quick_funcs[175];

    if (callback == 0)
        return -1;

    callback(start + 5, (int)((uintptr_t)end - (uintptr_t)start - 5u));
    return 0;
}
