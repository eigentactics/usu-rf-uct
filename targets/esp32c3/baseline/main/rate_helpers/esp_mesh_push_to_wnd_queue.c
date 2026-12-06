/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
_Alignas(uint32_t) extern uint8_t mesh_new_wnd_mbox[12];

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t (*queue_send_fn)(void *, const void *, uint32_t);
typedef uint32_t (*queue_pending_fn)(void *);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static void *wnd_queue_handle(void)
{
    return (void *)(uintptr_t)*(const alias_u32 *)mesh_new_wnd_mbox;
}

uint32_t esp_mesh_push_to_wnd_queue(uint32_t item)
{
    static const char tag[] = "mesh";
    static const char source[] = "mesh_schedule.c";
    static const char null_format[] = "I (%d) %s: %s %u null args\n";
    static const char fail_format[] =
        "I (%d) %s: %d[wnd]push to wnd q fail, pending:%d\n";

    void *queue = 0;

    if (item != 0)
        queue = wnd_queue_handle();

    if (queue == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_write_fn log_write = (log_write_fn)osi[83];
                if (log_write != 0) {
                    uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                    log_write(3u, tag, null_format, (int32_t)timestamp,
                              tag, source, item == 0 ? 1240u : 1241u);
                }
            }
        }
        return 0x4008u;
    }

    queue_send_fn send = (queue_send_fn)g_osi_funcs_p[27];
    if (send(queue, (const void *)(uintptr_t)item, 0u) == 1)
        return 0u;

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[83];
            if (log_write != 0) {
                uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                uint32_t pending = 0;

                queue = wnd_queue_handle();
                if (queue != 0)
                    pending = ((queue_pending_fn)g_osi_funcs_p[30])(queue);

                log_write(3u, tag, fail_format, (int32_t)timestamp,
                          tag, 1246, (int32_t)pending);
            }
        }
    }

    return 0x400cu;
}
