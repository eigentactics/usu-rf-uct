/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_is_root_fixed;
extern void *mesh_nvs_settings;

struct mesh_nvs_assoc_request {
    uint32_t operation;
    uint16_t assoc;
};

extern uint32_t esp_mesh_nvs_operate(struct mesh_nvs_assoc_request *);

_Static_assert(offsetof(struct mesh_nvs_assoc_request, assoc) == 4,
               "Unexpected association request layout");

uint32_t esp_mesh_nvs_set_assoc(uint32_t assoc)
{
    if (((const unsigned char *)&g_mesh_is_root)[0] == 0 ||
        g_is_root_fixed != 0) {
        assoc = 0;
    }

    if (((const unsigned char *)&mesh_nvs_settings)[2] == assoc) {
        return 0;
    }

    struct mesh_nvs_assoc_request request;
    request.operation = 2;
    request.assoc = (uint16_t)assoc;
    return esp_mesh_nvs_operate(&request);
}
