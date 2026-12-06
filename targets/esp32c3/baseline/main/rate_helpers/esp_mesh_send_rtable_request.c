/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_send_mgmt(uint32_t destination, uint32_t type,
                                  void *request, int32_t timeout,
                                  uint32_t flags);

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned level, const char *tag,
                                  const char *format, ...);

uint32_t esp_mesh_send_rtable_request(uint32_t destination)
{
    if (destination != 0) {
        _Alignas(uint32_t) uint8_t request[7] = {5, 0, 0, 0, 0, 0, 0};

        return esp_mesh_send_mgmt(destination, 2, request, -1, 0);
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];

            if (log_write != 0) {
                uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                static const char tag[] = "mesh";

                log_write(3, tag, "I (%d) %s: %s %u null args\n",
                          (int32_t)timestamp, tag, "mesh_route.c", 1832u);
            }
        }
    }

    return UINT32_C(0x4008);
}
