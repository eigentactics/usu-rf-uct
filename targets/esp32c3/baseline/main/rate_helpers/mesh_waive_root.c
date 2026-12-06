/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t MESH_BCAST_ADDR[6];
extern uint8_t g_mesh_cfg_attemps[16];
extern uint32_t g_mesh_cfg_vote_percent;

extern uint32_t esp_mesh_send_mgmt(const uint8_t *, uint32_t, void *,
                                  int32_t, uint32_t);

uint32_t mesh_waive_root(uint32_t unused, uint32_t config_addr, uint32_t mode)
{
    struct {
        uint8_t header[8];
        union {
            uint8_t bytes[16];
            uint32_t words[4];
        } config;
        uint32_t mode;
    } request;
    void *config_ptr;
    uint32_t encoded_ptr;

    (void)unused;

    if (config_addr != 0) {
        /* Keep the external call rather than letting the compiler inline it. */
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        config_ptr = copy(request.config.bytes,
                          (const void *)(uintptr_t)config_addr, 16);
    } else {
        uint32_t vote_percent = g_mesh_cfg_vote_percent;

        config_ptr = request.config.bytes;
        request.config.bytes[4] = 0;
        request.config.words[0] = vote_percent;

        if (mode == 1) {
            const uint8_t *p = g_mesh_cfg_attemps + 4;
            request.config.words[2] = (uint32_t)p[0]
                                    | ((uint32_t)p[1] << 8)
                                    | ((uint32_t)p[2] << 16)
                                    | ((uint32_t)p[3] << 24);
        } else {
            request.config.words[2] = 500;
        }
    }

    encoded_ptr = (uint32_t)(uintptr_t)config_ptr;
    request.header[0] = 2;
    request.header[1] = 24;
    request.header[2] = 0;
    request.header[3] = (uint8_t)encoded_ptr;
    request.header[4] = (uint8_t)(encoded_ptr >> 8);
    request.header[5] = (uint8_t)(encoded_ptr >> 16);
    request.header[6] = (uint8_t)(encoded_ptr >> 24);
    request.mode = mode;

    (void)esp_mesh_send_mgmt(MESH_BCAST_ADDR, 0, &request, -1, 0);
    return esp_mesh_send_mgmt(MESH_BCAST_ADDR, 0, &request, -1, 1);
}
