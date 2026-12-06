/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void mesh_get_tx_pending(void *pending);

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static uint32_t tx_pending_impl(void *pending)
    __asm__("esp_mesh_get_tx_pending_impl") __attribute__((used, noinline));

static uint32_t tx_pending_impl(void *pending)
{
    static const char tag[] = "mesh";
    static const char format[] = "I (%d) %s: mesh is not started\n";

    if (g_is_mesh_started != 0) {
        mesh_get_tx_pending(pending);
        return 0;
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
            if (write_log != 0) {
                mesh_log_timestamp_fn timestamp = (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                write_log(3u, tag, format, (int)now, tag);
            }
        }
    }

    return UINT32_C(0x4004);
}

/* The original forwards the incoming a0 on the started path, despite the
   supplied void prototype. The tail jump preserves that register. */
__attribute__((naked))
uint32_t esp_mesh_get_tx_pending(void)
{
    __asm__("tail esp_mesh_get_tx_pending_impl");
}
