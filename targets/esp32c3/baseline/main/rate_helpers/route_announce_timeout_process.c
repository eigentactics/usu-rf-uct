/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint32_t g_log_level;
extern uint8_t route_announce_timer[20];

extern uint32_t esp_mesh_send_add_announcement(void);
extern uint32_t route_announce_timer_start(void);

typedef void (*timer_disarm_fn)(void *);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t route_announce_timeout_process(void)
{
    static const char tag[] = "mesh";
    static const char source_file[] = "mesh_parent.c";
    static const char send_format[] =
        "I (%d) %s: send add announce, err:0x%x\n";
    static const char error_format[] =
        "E (%d) %s: [%s,%d] pandora\n\n";

    void **osi = g_osi_funcs_p;
    ((timer_disarm_fn)osi[228 / 4])(route_announce_timer);

    uint32_t status = esp_mesh_send_add_announcement();
    if (status == 0)
        return 0;

    uint32_t index = status - UINT32_C(0x4004);
    if (index <= 9 && ((UINT32_C(0x281) >> index) & 1u) != 0)
        return route_announce_timer_start();

    if (g_log_level > 2) {
        osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[332 / 4];
            if (log_write != 0) {
                uint32_t timestamp = ((log_timestamp_fn)osi[340 / 4])();
                log_write(3, tag, send_format, (int32_t)timestamp, tag,
                          (unsigned)status);
            }
        }
    }

    osi = g_osi_funcs_p;
    if (osi != 0) {
        log_write_fn log_write = (log_write_fn)osi[332 / 4];
        if (log_write != 0) {
            uint32_t timestamp = ((log_timestamp_fn)osi[340 / 4])();
            log_write(1, tag, error_format, (int32_t)timestamp, tag,
                      source_file, 1697);
        }
    }

    return route_announce_timer_start();
}
