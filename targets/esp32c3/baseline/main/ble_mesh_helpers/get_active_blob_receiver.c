/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *bt_mesh_ext_config_get(void);

void *get_active_blob_receiver(void *cli_ptr, uint16_t addr)
{
    const uint8_t *cli = (const uint8_t *)cli_ptr;

    if ((int16_t)addr <= 0) {
        return NULL;
    }

    for (uint32_t i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        void **act = *(void ***)(cli + 60);
        void *rx = act[i];
        if (rx != NULL && *(const uint16_t *)rx == addr) {
            return &act[i];
        }
    }

    return NULL;
}
