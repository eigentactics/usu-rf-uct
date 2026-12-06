/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *bt_mesh_ext_config_get(void);

void *find_rpr_scan_by_uuid(uint8_t *srv, const uint8_t *uuid)
{
    uint32_t i = 0;
    while (1) {
        const uint8_t *cfg = (const uint8_t *)bt_mesh_ext_config_get();
        uint16_t max_items = *(const uint16_t *)(cfg + 32);
        if (i >= max_items) {
            return NULL;
        }
        uint8_t *devs = *(uint8_t **)(srv + 48);
        uint8_t *dev = devs + i * 24;
        if (memcmp(uuid, dev + 2, 16) == 0) {
            return dev;
        }
        i++;
    }
}
