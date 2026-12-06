/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_push_to_nwk_queue(void *message, uint32_t flags);

/* Use a separate C identifier so the compiler retains the external call. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

struct mesh_connect_message {
    uint32_t event;
    uint8_t payload[180];
};

_Static_assert(offsetof(struct mesh_connect_message, payload) == 4,
               "unexpected mesh message layout");
_Static_assert(sizeof(struct mesh_connect_message) == 184,
               "unexpected mesh message size");

uint32_t esp_mesh_connect(void)
{
    if (g_is_mesh_started != 0) {
        struct mesh_connect_message message;

        mesh_memset(message.payload, 0, sizeof message.payload);
        message.event = 10;
        message.payload[0] = 1;
        return esp_mesh_push_to_nwk_queue(&message, 0);
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != NULL) {
                static const char tag[] = "mesh";
                mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                log(3, tag, "I (%d) %s: mesh is not started\n",
                    (int32_t)now, tag);
            }
        }
    }

    return UINT32_C(0x4004);
}
