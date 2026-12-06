/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *mesh_memset(void *, int, size_t) __asm__("memset");
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

struct mesh_disconnect_request {
    uint32_t event;
    uint8_t payload[180];
};

uint32_t esp_mesh_disconnect(void)
{
    if (g_is_mesh_started == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332u / 4u];
                if (log != NULL) {
                    static const char tag[] = "mesh";
                    mesh_timestamp_fn timestamp =
                        (mesh_timestamp_fn)osi[340u / 4u];
                    uint32_t now = timestamp();
                    log(3u, tag, "I (%d) %s: mesh is not started\n",
                        (int32_t)now, tag);
                }
            }
        }
        return 0x4004u;
    }

    struct mesh_disconnect_request request;
    mesh_memset(request.payload, 0, sizeof request.payload);
    request.event = 10u;
    request.payload[0] = 2u;
    return esp_mesh_push_to_nwk_queue(&request, 0u);
}
